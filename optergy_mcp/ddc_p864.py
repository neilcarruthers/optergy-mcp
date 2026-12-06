#!/usr/bin/env python3
"""
build_p864_project.py - Optergy P864 / legacy Programming Tool project generator.

STATUS: UNTESTED-ON-HARDWARE. The file format is reconstructed from the decoded Optergy
Application Support packages (reverse-engineered from Optergy's published Application Support packages). It has only been
round-tripped against the documented FCU_A001 sample, never imported into a real
Programming Tool. Import into a bench Proton via Programming Tool > Import, Validate,
and do NOT Publish / Send to Controller without the owner's OK.

Turns a program spec (JSON, or the spec-template block table as CSV) into an importable
Programming Tool project .zip (project.json + one <page>.json per workspace).

Sub-commands
  build     spec(.json|.csv) -> project .zip   (runs validate first; refuses on errors)
  validate  spec or .zip     -> errors / warnings (exit 1 on errors)
  decode    .zip             -> spec JSON (use on a real export to learn / diff)
  selftest                   -> FCU_A001 round-trip test against the documented sample

Python 3.8+ standard library only.
"""
import argparse
import copy
import csv
import json
import os
import random
import re
import sys
import time
import zipfile

APP_VERSION = "3.1.0"          # Programming Tool app version in all 3.1.0 samples (D.2)
MAX_BLOCKS_PER_PAGE = 500      # page JSON max_number_of_blocks (D.2)
SEQ_INCREMENT = 10             # page JSON increment_sequence_number_amount (D.2)
SEQ_MAX = 1_999_999_999        # Help Guide 15.2
CANVAS_DEFAULT = 4000          # Help Guide 15.2 (min 300, max 10,000)
CANVAS_MAX = 10000
DEVICE_INSTANCE_MAX = 4194302  # > this bricks a P864 (v6.2.0 known issue); IO limit 4194303

# BACnet object type ids as stored in object_type_id and the value pipe-string (D.2)
OBJ_TYPES = {"AI": 0, "AO": 1, "AV": 2, "BI": 3, "BO": 4, "BV": 5}
OBJ_TYPES_REV = {v: k for k, v in OBJ_TYPES.items()}
# Multistate keys are valid PT parameters (Help Guide 15.3, keys MI/MO/MV) but never seen in a
# sample file, so their stored ids are unverified (BACnet standard ids shown).
OBJ_TYPES_UNVERIFIED = {"MI": 13, "MO": 14, "MV": 19}
PRESENT_VALUE = 85

# ---------------------------------------------------------------------------------------
# Block catalogue: every block type found in the 11 P864 sample projects, port names exactly
# as stored (src: decode notes. Nothing outside this table is generated.
#   inputs/outputs: ordered port names; multi: (min, max) variable "Input N" ports;
#   optional: input ports that may stay unused; size: canvas w x h (75x75 unless documented)
# ---------------------------------------------------------------------------------------
CATALOGUE = {
    "Input":       {"display": "Input", "ddc": 103, "inputs": [], "outputs": ["Output"], "tag": True},
    "Output":      {"display": "Output", "ddc": 102, "inputs": ["Input"], "outputs": [], "tag": True},
    "Comment":     {"display": "Comment", "ddc": 110, "inputs": [], "outputs": [], "tag": True},
    "Addition":    {"display": "Addition", "ddc": 1, "inputs": ["Input 1", "Input 2"], "outputs": ["Output"], "multi": (2, 16)},
    "Division":    {"display": "Division", "ddc": 2, "inputs": ["Input", "Divisor"], "outputs": ["Output"]},
    "Multiplication": {"display": "Multiplication", "ddc": 3, "inputs": ["Input", "Multiplier"], "outputs": ["Output"]},
    "Subtraction": {"display": "Subtraction", "ddc": 4, "inputs": ["Input 1", "Input 2"], "outputs": ["Output"]},
    "AndGate":     {"display": "And", "ddc": 5, "inputs": ["Input 1", "Input 2"], "outputs": ["Output"], "multi": (2, 16)},
    "OrGate":      {"display": "Or", "ddc": 6, "inputs": ["Input 1", "Input 2"], "outputs": ["Output"], "multi": (2, 16)},
    "ExclusiveOr": {"display": "Exclusive Or", "ddc": 7, "inputs": ["Input 1", "Input 2"], "outputs": ["Output"]},
    "AntiShortCycle": {"display": "Anti-Short-Cycle", "ddc": 8, "inputs": ["On", "In", "Off"], "outputs": ["Output"]},
    "Comparator":  {"display": "Comparator", "ddc": 10, "inputs": ["Trigger DB", "Plus Input", "Minus Input", "Reset DB"], "outputs": ["Output"], "size": (150, 150)},
    "DelayOnBreak": {"display": "Delay on Break", "ddc": 12, "inputs": ["Delay (sec)", "Input", "Count"], "outputs": ["Output"], "optional": ["Count"]},
    "DelayOnMake": {"display": "Delay on Make", "ddc": 13, "inputs": ["Delay (sec)", "Input", "Count"], "outputs": ["Output"], "optional": ["Count"]},
    "FMC":         {"display": "Floating Motor", "ddc": 15, "inputs": ["Dead Band", "Input", "Motor Time"], "outputs": ["Drive Open", "Open", "Drive Closed"], "size": (150, 150)},
    "HighLowLimiter": {"display": "High/Low Limiter", "ddc": 17, "inputs": ["High Limit", "Input", "Low Limit"], "outputs": ["Output"]},
    "LatchGate":   {"display": "Latch Gate", "ddc": 21, "inputs": ["SET", "RESET"], "outputs": ["Output"]},
    "LinearConverter": {"display": "Linear Converter", "ddc": 22, "inputs": ["Input", "Slope", "Zero"], "outputs": ["Output"]},
    "PID":         {"display": "PID", "ddc": 23, "inputs": ["Kp", "Ki", "Kd", "SP", "FB", "I max", "I lim", "STUP", "Reset"], "outputs": ["Output"], "size": (200, 200)},
    "RestrictorBlock": {"display": "Restrictor", "ddc": 25, "inputs": ["Analog Data Input", "Binary Reset Input", "Maximum Up Count", "Maximum Down Count"], "outputs": ["Output"]},
    "Switch":      {"display": "Switch", "ddc": 27, "inputs": ["Control", "ON", "OFF"], "outputs": ["Output"]},
    "Runtime":     {"display": "Runtime", "ddc": 28, "inputs": ["Input"], "outputs": ["Output"]},
    "TransferData": {"display": "Transfer", "ddc": 29, "inputs": ["Input"], "outputs": ["Output"]},
    "TwoPointLinearConverter": {"display": "Two-Point Linear Converter", "ddc": 30, "inputs": ["Input", "OUT1", "IN1", "OUT2", "IN2"], "outputs": ["Output"], "size": (150, 150)},
    "Within":      {"display": "Within", "ddc": 32, "inputs": ["High Limit", "Input", "Low Limit"], "outputs": ["Output"]},
    "SingleShot":  {"display": "Single Shot", "ddc": None, "inputs": ["Input"], "outputs": ["Output"]},
    "IncrementDecrement": {"display": "Increment", "ddc": None, "inputs": ["Upper Limit", "+Amount", "+In", "-In", "-Amount", "Lower Limit"], "outputs": ["Output"]},
}
# Blocks in the PT palette whose stored type/port names were never seen in a sample file.
# Not generated (would be guesses): High/Low Selector, Gated Transfer, Power Of, PWM,
# Enthalpy (Basic/Advanced), Floating-point Velocity, Change of State Detector, Subroutine
# caller, custom blocks.
NOT_IN_SAMPLES = ["HighSelector", "LowSelector", "GatedTransfer", "PowerOf", "PulseWidthModulation",
                  "Enthalpy", "EnthalpyAdvanced", "Velocity", "StateDetector", "Subroutine", "CustomBlock"]

BLOCK_ALIASES = {
    "input": "Input", "input tag": "Input", "output": "Output", "output tag": "Output",
    "comment": "Comment", "text": "Comment",
    "addition": "Addition", "add": "Addition", "+": "Addition",
    "division": "Division", "div": "Division", "÷": "Division",
    "multiplication": "Multiplication", "mul": "Multiplication", "×": "Multiplication",
    "subtraction": "Subtraction", "sub": "Subtraction", "−": "Subtraction",
    "and": "AndGate", "and gate": "AndGate", "andgate": "AndGate",
    "or": "OrGate", "or gate": "OrGate", "orgate": "OrGate",
    "xor": "ExclusiveOr", "exclusive or": "ExclusiveOr", "exclusive or gate": "ExclusiveOr", "exclusiveor": "ExclusiveOr",
    "asc": "AntiShortCycle", "anti-short-cycle": "AntiShortCycle", "anti short cycle": "AntiShortCycle", "antishortcycle": "AntiShortCycle",
    "comparator": "Comparator", "comp": "Comparator", "comparator / hysteresis": "Comparator",
    "dob": "DelayOnBreak", "delay on break": "DelayOnBreak", "delayonbreak": "DelayOnBreak",
    "dom": "DelayOnMake", "delay on make": "DelayOnMake", "delayonmake": "DelayOnMake",
    "fmc": "FMC", "floating motor": "FMC", "floating motor controller": "FMC",
    "hll": "HighLowLimiter", "high/low limiter": "HighLowLimiter", "high low limiter": "HighLowLimiter", "highlowlimiter": "HighLowLimiter",
    "latch": "LatchGate", "latch gate": "LatchGate", "lg": "LatchGate", "latchgate": "LatchGate",
    "lc": "LinearConverter", "linear converter": "LinearConverter", "linearconverter": "LinearConverter",
    "pid": "PID", "pid controller": "PID",
    "restrictor": "RestrictorBlock", "restrictorblock": "RestrictorBlock",
    "switch": "Switch",
    "runtime": "Runtime",
    "transfer": "TransferData", "transfer data": "TransferData", "transferdata": "TransferData",
    "2p-lc": "TwoPointLinearConverter", "two-point lc": "TwoPointLinearConverter",
    "two-point linear converter": "TwoPointLinearConverter", "two input linear converter": "TwoPointLinearConverter",
    "twopointlinearconverter": "TwoPointLinearConverter",
    "within": "Within", "wtn": "Within",
    "single shot": "SingleShot", "ss": "SingleShot", "singleshot": "SingleShot",
    "increment": "IncrementDecrement", "increment/decrement": "IncrementDecrement", "cntr": "IncrementDecrement",
    "incrementdecrement": "IncrementDecrement",
}

# Pin aliases (lower-case) -> stored port name, per block type. Generic aliases apply to all.
GENERIC_PIN_ALIASES = {"out": "Output", "output": "Output", "in": "Input", "input": "Input"}
PIN_ALIASES = {
    "Comparator": {"tdb": "Trigger DB", "trigger deadband": "Trigger DB", "trigger": "Trigger DB",
                   "+": "Plus Input", "plus": "Plus Input", "input": "Plus Input", "in": "Plus Input",
                   "-": "Minus Input", "−": "Minus Input", "minus": "Minus Input", "setpoint": "Minus Input",
                   "rdb": "Reset DB", "reset deadband": "Reset DB", "reset": "Reset DB"},
    "Within": {"max": "High Limit", "high": "High Limit", "min": "Low Limit", "low": "Low Limit"},
    "HighLowLimiter": {"max": "High Limit", "high": "High Limit", "min": "Low Limit", "low": "Low Limit"},
    "PID": {"imax": "I max", "i-max": "I max", "ilim": "I lim", "i-lim": "I lim", "i limit": "I lim",
            "i-min": "I lim", "setpoint": "SP", "feedback": "FB", "out": "Output"},
    "DelayOnMake": {"delay": "Delay (sec)", "in": "Input"},
    "DelayOnBreak": {"delay": "Delay (sec)", "in": "Input"},
    "IncrementDecrement": {"max": "Upper Limit", "up value": "+Amount", "up trig": "+In", "up trigger": "+In",
                           "down trig": "-In", "down trigger": "-In", "down value": "-Amount", "min": "Lower Limit"},
    "LatchGate": {"s": "SET", "set": "SET", "r": "RESET", "reset": "RESET"},
    "AntiShortCycle": {"min on": "On", "minimum on": "On", "input": "In", "in": "In", "min off": "Off", "minimum off": "Off"},
    "FMC": {"deadband": "Dead Band", "db": "Dead Band", "desired": "Input", "desired position": "Input",
            "drive time": "Motor Time", "opening": "Drive Open", "position": "Open", "current position": "Open",
            "closing": "Drive Closed"},
    "RestrictorBlock": {"input": "Analog Data Input", "in": "Analog Data Input", "reset": "Binary Reset Input",
                        "max up": "Maximum Up Count", "maximum up": "Maximum Up Count",
                        "max down": "Maximum Down Count", "maximum down": "Maximum Down Count"},
    "Subtraction": {"+": "Input 1", "-": "Input 2", "−": "Input 2", "minuend": "Input 1", "subtrahend": "Input 2"},
    "Division": {"dividend": "Input", "in": "Input"},
    "Multiplication": {"in": "Input", "in1": "Input", "in2": "Multiplier", "input 1": "Input", "input 2": "Multiplier"},
}

POINT_RE = re.compile(r"^(?:(\d+):)?(AI|AO|AV|BI|BO|BV|MI|MO|MV)-(\d+)(?:-(\d+))?$", re.I)
BRANCH_RE = re.compile(r"^BR-(\d+)$", re.I)
NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")
NAME_RE = re.compile(r"^[a-z0-9_]+$")


class SpecError(Exception):
    pass


# ---------------------------------------------------------------------------------------
# Parameter parsing
# ---------------------------------------------------------------------------------------
def parse_param(raw, allow_unverified=False):
    """Return dict(kind=point|const|branch|unused, ...). Raises SpecError on bad syntax."""
    if raw is None:
        return {"kind": "unused", "negate": False}
    if isinstance(raw, dict):
        neg = bool(raw.get("negate", False))
        raw = raw.get("p", raw.get("param", raw.get("parameter", "")))
    else:
        neg = False
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        raw = repr(raw) if isinstance(raw, float) else str(raw)
    s = str(raw).strip()
    if s.startswith("!") or s.startswith("~"):
        neg = True
        s = s[1:].strip()
    if s.upper() in ("NOT",):
        raise SpecError("bare NOT")
    if s == "" or s.upper() == "(UNUSED)":
        return {"kind": "unused", "negate": neg}
    if s.startswith("#"):
        s = s[1:]
    m = POINT_RE.match(s)
    if m:
        dev, typ, inst, prio = m.groups()
        typ = typ.upper()
        if typ in OBJ_TYPES_UNVERIFIED and not allow_unverified:
            raise SpecError(f"{s}: multistate ({typ}) parameters are valid in PT but their stored type id was never "
                            f"seen in a sample file - rerun with --allow-unverified to emit BACnet id {OBJ_TYPES_UNVERIFIED[typ]}")
        prio_i = int(prio) if prio else -1
        if prio and not 1 <= prio_i <= 16:
            raise SpecError(f"{s}: priority suffix must be 1..16")
        return {"kind": "point", "negate": neg, "device": int(dev) if dev else -1, "type": typ,
                "instance": int(inst), "priority": prio_i}
    m = BRANCH_RE.match(s)
    if m:
        n = int(m.group(1))
        if n > 999:
            raise SpecError(f"{s}: branch points are BR-0..BR-999")
        return {"kind": "branch", "negate": neg, "branch": n}
    if s.upper() == "NULL":
        raise SpecError("NULL constant (relinquish via Switch, FAQ pattern) - storage form never seen in a sample "
                        "file; enter it by hand in the tool")
    if s.startswith(".") or s.startswith("-."):
        raise SpecError(f"{s}: constants need a leading 0 (0.1, not .1) - PT >= 3.0.0 validation rule")
    if NUM_RE.match(s):
        return {"kind": "const", "negate": neg, "value": s}
    raise SpecError(f"unrecognised parameter '{s}' (expected AV-10, 1000:AV-10, BV-0-8, BR-3, or a number)")


def param_to_str(p):
    if p["kind"] == "unused":
        s = ""
    elif p["kind"] == "const":
        s = p["value"]
    elif p["kind"] == "branch":
        s = f"BR-{p['branch']}"
    else:
        s = (f"{p['device']}:" if p["device"] != -1 else "") + f"{p['type']}-{p['instance']}"
        if p["priority"] != -1:
            s += f"-{p['priority']}"
    return ("!" + s) if (p.get("negate") and s) else s


def point_key(p):
    """Identity of the referenced object/branch (priority ignored)."""
    if p["kind"] == "point":
        return f"{p['device']}|{p['type']}|{p['instance']}"
    if p["kind"] == "branch":
        return f"BR|{p['branch']}"
    return None


# ---------------------------------------------------------------------------------------
# Spec loading (JSON or CSV) -> normalised spec
#   spec = {project:{name,title,p864,units}, pages:[{name,title,blocks:[block]}]}
#   block = {type, name, seq, x?, y?, content?, inputs:[(port, param_str)], outputs:[(port, param_str)]}
# ---------------------------------------------------------------------------------------
def resolve_type(t):
    if t in CATALOGUE:
        return t
    key = str(t).strip().lower()
    if key in BLOCK_ALIASES:
        return BLOCK_ALIASES[key]
    raise SpecError(f"unknown block type '{t}' - only the {len(CATALOGUE)} types seen in Optergy sample files are "
                    f"supported (not: {', '.join(NOT_IN_SAMPLES)})")


def port_names_for(btype, n_inputs=None):
    cat = CATALOGUE[btype]
    ins = list(cat["inputs"])
    if "multi" in cat and n_inputs:
        ins = [f"Input {i}" for i in range(1, n_inputs + 1)]
    return ins, list(cat["outputs"])


def resolve_pin(btype, pin, direction):
    cat = CATALOGUE[btype]
    names = cat["inputs"] if direction == "in" else cat["outputs"]
    p = str(pin).strip()
    for n in names:
        if n.lower() == p.lower():
            return n
    low = p.lower()
    if "multi" in cat and direction == "in":
        m = re.match(r"^(?:input|in)\s*(\d+)$", low)
        if m:
            return f"Input {int(m.group(1))}"
    al = PIN_ALIASES.get(btype, {})
    if low in al:
        cand = al[low]
        if cand in names:
            return cand
    if low in GENERIC_PIN_ALIASES and GENERIC_PIN_ALIASES[low] in names:
        return GENERIC_PIN_ALIASES[low]
    m = re.match(r"^in\s*(\d+)$", low)
    if m and f"Input {m.group(1)}" in names:
        return f"Input {m.group(1)}"
    raise SpecError(f"{btype}: unknown {'input' if direction == 'in' else 'output'} pin '{pin}' "
                    f"(valid: {', '.join(names) if names else 'none'})")


def _pairs(obj):
    if obj is None:
        return []
    if isinstance(obj, dict):
        return list(obj.items())
    return [tuple(x) for x in obj]


def normalise_block(b):
    btype = resolve_type(b.get("type") or b.get("block"))
    cat = CATALOGUE[btype]
    nb = {"type": btype, "name": b.get("name", b.get("label")), "seq": b.get("seq", b.get("sequence_number")),
          "x": b.get("x"), "y": b.get("y"), "content": b.get("content", ""), "inputs": [], "outputs": [],
          "note": b.get("note", "")}
    if btype == "Input":
        pt = b.get("point", b.get("parameter"))
        outs = _pairs(b.get("outputs", b.get("out")))
        nb["outputs"] = [("Output", pt if pt is not None else (outs[0][1] if outs else ""))]
    elif btype == "Output":
        pt = b.get("point", b.get("parameter"))
        ins = _pairs(b.get("inputs", b.get("in")))
        nb["inputs"] = [("Input", pt if pt is not None else (ins[0][1] if ins else ""))]
    elif btype == "Comment":
        nb["content"] = b.get("content", b.get("text", nb["name"] or ""))
    else:
        nb["inputs"] = [(resolve_pin(btype, k, "in"), v) for k, v in _pairs(b.get("inputs", b.get("in")))]
        nb["outputs"] = [(resolve_pin(btype, k, "out"), v) for k, v in _pairs(b.get("outputs", b.get("out")))]
    if nb["name"] is None:
        nb["name"] = cat["display"] if not cat.get("tag") else ""
    if cat.get("tag"):
        nb["seq"] = 0 if nb["seq"] in (None, "", "—", "-") else nb["seq"]
    return nb


def load_json_spec(path):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    proj = raw.get("project", {})
    spec = {"project": {"name": proj.get("name"), "title": proj.get("title"),
                        "p864": proj.get("p864", True), "units": proj.get("units", "metric"),
                        "c": proj.get("c"), "cE": proj.get("cE")},
            "pages": []}
    for pg in raw.get("pages", []):
        spec["pages"].append({"name": pg["name"], "title": pg.get("title", pg["name"].replace("_", " ").title()),
                              "blocks": [normalise_block(b) for b in pg.get("blocks", [])]})
    return spec


def _truthy(v):
    return str(v).strip().lower() in ("✓", "y", "yes", "1", "true", "x", "negate", "not")


def load_csv_spec(path, project_name=None, title=None, default_page="main"):
    """CSV of the spec-template block table:
    [Page,] Seq, Block, Label, Pin → Parameter  (or separate Pin, Parameter), Negate, Notes.
    A row with Block filled starts a new block; following rows with blank Seq+Block add pins to it."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise SpecError("empty CSV")
    hdr = [h.strip().lower() for h in rows[0]]

    def col(*names):
        for n in names:
            for i, h in enumerate(hdr):
                if h == n:
                    return i
        return None
    c_page, c_seq, c_blk, c_lbl = col("page"), col("seq"), col("block"), col("label", "name")
    c_pp = col("pin → parameter", "pin -> parameter", "pin→parameter")
    c_pin, c_par = col("pin"), col("parameter")
    c_neg, c_note = col("negate"), col("notes", "note")
    if c_blk is None or (c_pp is None and (c_pin is None or c_par is None)):
        raise SpecError("CSV needs columns Block and 'Pin → Parameter' (or Pin + Parameter)")
    pages, order, cur, cur_page = {}, [], None, default_page

    def cell(r, i):
        return r[i].strip() if (i is not None and i < len(r)) else ""
    for ln, r in enumerate(rows[1:], start=2):
        if not any(x.strip() for x in r):
            continue
        pg = cell(r, c_page) or cur_page
        blk, seq = cell(r, c_blk), cell(r, c_seq)
        if c_pp is not None:
            pp = cell(r, c_pp)
            if pp:
                parts = re.split(r"\s*(?:→|->)\s*", pp, maxsplit=1)
                if len(parts) != 2:
                    raise SpecError(f"CSV line {ln}: 'Pin → Parameter' cell '{pp}' has no arrow")
                pin, par = parts
            else:
                pin, par = "", ""
        else:
            pin, par = cell(r, c_pin), cell(r, c_par)
        neg = _truthy(cell(r, c_neg)) if c_neg is not None and cell(r, c_neg) else False
        if blk:
            cur_page = pg
            if pg not in pages:
                pages[pg] = []
                order.append(pg)
            cur = {"type": blk, "name": cell(r, c_lbl) or None, "seq": None if seq in ("", "—", "-") else int(seq),
                   "pins": [], "line": ln, "note": cell(r, c_note)}
            pages[pg].append(cur)
        elif cur is None:
            raise SpecError(f"CSV line {ln}: pin row before any block row")
        if pin:
            cur["pins"].append((pin, ("!" if neg else "") + par, ln))
    spec = {"project": {"name": project_name or os.path.splitext(os.path.basename(path))[0].lower().replace(" ", "_").replace("-", "_"),
                        "title": title, "p864": True, "units": "metric"}, "pages": []}
    for pg in order:
        blocks = []
        for b in pages[pg]:
            try:
                btype = resolve_type(b["type"])
                raw = {"type": btype, "name": b["name"], "seq": b["seq"], "note": b["note"]}
                if btype == "Input":
                    raw["point"] = b["pins"][0][1] if b["pins"] else ""
                elif btype == "Output":
                    raw["point"] = b["pins"][0][1] if b["pins"] else ""
                elif btype == "Comment":
                    raw["content"] = b["name"] or ""
                else:
                    ins, outs = [], []
                    for pin, par, _ln in b["pins"]:
                        try:
                            ins.append((resolve_pin(btype, pin, "in"), par))
                        except SpecError:
                            outs.append((resolve_pin(btype, pin, "out"), par))
                    raw["inputs"], raw["outputs"] = ins, outs
                blocks.append(normalise_block(raw))
            except SpecError as e:
                raise SpecError(f"CSV line {b['line']}: {e}") from None
        spec["pages"].append({"name": pg, "title": pg.replace("_", " ").title(), "blocks": blocks})
    if spec["project"]["title"] is None:
        spec["project"]["title"] = spec["project"]["name"].replace("_", " ").capitalize()
    return spec


def load_spec(path, **kw):
    if path.lower().endswith(".csv"):
        return load_csv_spec(path, **kw)
    if path.lower().endswith(".zip"):
        return decode_zip(path)
    return load_json_spec(path)


# ---------------------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------------------
BINARY_IN = {("AndGate", None), ("OrGate", None), ("ExclusiveOr", None), ("LatchGate", None), ("SingleShot", None),
             ("Runtime", None), ("Switch", "Control"), ("DelayOnMake", "Input"), ("DelayOnBreak", "Input"),
             ("IncrementDecrement", "+In"), ("IncrementDecrement", "-In"), ("RestrictorBlock", "Binary Reset Input"),
             ("AntiShortCycle", "In")}


def validate(spec, allow_unverified=False, allow_branches=False):
    errors, warnings = [], []
    proj = spec["project"]
    pname = proj.get("name") or ""
    if not NAME_RE.match(pname):
        errors.append(f"project name '{pname}': use lower-case letters, digits, underscores (PT derives file names this way)")
    if pname.isdigit():
        errors.append("project name is a plain number - breaks the PT project list (v6.2.0 known issue)")
    if not spec["pages"]:
        errors.append("no pages")
    seen_pages, seq_owner = set(), {}
    writers, readers = {}, []
    for pg in spec["pages"]:
        where = f"page '{pg['name']}'"
        if not NAME_RE.match(pg["name"]):
            errors.append(f"{where}: page name must be lower-case letters, digits, underscores")
        if pg["name"] in seen_pages:
            errors.append(f"{where}: duplicate page name")
        seen_pages.add(pg["name"])
        if len(pg["blocks"]) > MAX_BLOCKS_PER_PAGE:
            errors.append(f"{where}: {len(pg['blocks'])} blocks > max_number_of_blocks {MAX_BLOCKS_PER_PAGE}")
        for b in pg["blocks"]:
            t = b["type"]
            cat = CATALOGUE.get(t)
            label = f"{where} {t} seq {b.get('seq')} '{b.get('name') or ''}'"
            if cat is None:
                errors.append(f"{label}: unknown block type")
                continue
            # sequence numbers
            seq = b.get("seq")
            if cat.get("tag"):
                if seq not in (0, None):
                    errors.append(f"{label}: Input/Output/Comment tags have no sequence number (must be 0)")
            else:
                if not isinstance(seq, int) or seq <= 0:
                    errors.append(f"{label}: logic block needs a positive integer sequence number")
                elif seq > SEQ_MAX:
                    errors.append(f"{label}: sequence number > {SEQ_MAX}")
                else:
                    if seq in seq_owner:
                        errors.append(f"{label}: sequence number {seq} already used by {seq_owner[seq]} "
                                      f"(must be unique across the program)")
                    else:
                        seq_owner[seq] = f"{pg['name']}/{t}"
                    if seq % SEQ_INCREMENT:
                        warnings.append(f"{label}: sequence number not on the {SEQ_INCREMENT}-step grid")
            if t == "Comment":
                continue
            # ports
            in_names = [p for p, _ in b["inputs"]]
            out_names = [p for p, _ in b["outputs"]]
            if len(set(in_names)) != len(in_names) or len(set(out_names)) != len(out_names):
                errors.append(f"{label}: a pin is given twice")
            if "multi" in cat:
                lo, hi = cat["multi"]
                n = len(in_names)
                if not lo <= n <= hi:
                    errors.append(f"{label}: {n} inputs - this block takes {lo}..{hi}")
                expected_in = [f"Input {i}" for i in range(1, n + 1)]
                if set(in_names) != set(expected_in):
                    errors.append(f"{label}: inputs must be Input 1..Input {n} with no gaps (got {in_names})")
            else:
                expected_in = cat["inputs"]
                for p in in_names:
                    if p not in expected_in:
                        errors.append(f"{label}: unknown input pin '{p}'")
            for p in out_names:
                if p not in cat["outputs"]:
                    errors.append(f"{label}: unknown output pin '{p}'")
            given_in = dict(b["inputs"])
            for p in (expected_in if "multi" not in cat else in_names):
                raw = given_in.get(p)
                try:
                    pp = parse_param(raw, allow_unverified)
                except SpecError as e:
                    errors.append(f"{label} pin '{p}': {e}")
                    continue
                if pp["kind"] == "unused":
                    if p not in cat.get("optional", []):
                        errors.append(f"{label}: input pin '{p}' is empty (PT: 'Input parameter is empty in {t} module. "
                                      f"Sequence no.: {seq}')")
                    continue
                if pp["kind"] == "branch" and not allow_branches:
                    warnings.append(f"{label} pin '{p}': BR branch stored as parameter_type_id 2 - only seen in the old "
                                    f"1.2.0-H format; 3.1.0 samples bind every wire to an AV/BV. Prefer a scratch AV/BV.")
                if pp["kind"] == "point":
                    _check_point(pp, f"{label} pin '{p}'", errors, warnings, write=False)
                    if t != "Output":
                        readers.append((point_key(pp), seq if not cat.get("tag") else None, label))
                kind_ok = (t, p) in BINARY_IN or (t, None) in BINARY_IN
                if kind_ok and pp["kind"] == "point" and pp["type"] in ("AI", "AO", "AV"):
                    warnings.append(f"{label} pin '{p}': binary input fed from analog {pp['type']}-{pp['instance']}")
            given_out = dict(b["outputs"])
            for p in cat["outputs"]:
                raw = given_out.get(p)
                try:
                    pp = parse_param(raw, allow_unverified)
                except SpecError as e:
                    errors.append(f"{label} output '{p}': {e}")
                    continue
                if pp["kind"] == "unused":
                    errors.append(f"{label}: output '{p}' unbound - in 3.1.0 projects every block output is bound to a "
                                  f"BACnet object (scratch AV/BV)")
                    continue
                if pp["kind"] == "const":
                    errors.append(f"{label}: output '{p}' cannot be a constant")
                    continue
                if pp["kind"] == "branch" and not allow_branches:
                    warnings.append(f"{label} output '{p}': BR branch output - see branch warning above")
                if pp["kind"] == "point":
                    _check_point(pp, f"{label} output '{p}'", errors, warnings, write=(t != "Input"))
                    if t != "Input":
                        writers.setdefault(point_key(pp), []).append((seq, label))
    # cross-block checks
    for k, ws in writers.items():
        if len(ws) > 1:
            warnings.append(f"{k.replace('|', ' ')} written by {len(ws)} blocks ({'; '.join(w[1] for w in ws)}) - last in sequence wins")
    for k, seq, label in readers:
        if seq is None or k not in writers:
            continue
        if all(ws_seq > seq for ws_seq, _ in writers[k]):
            warnings.append(f"{label} reads {k.replace('|', ' ')} which is only written later in sequence - one-scan lag")
    return errors, warnings


def _check_point(pp, label, errors, warnings, write):
    if pp["device"] != -1:
        if pp["device"] > DEVICE_INSTANCE_MAX:
            errors.append(f"{label}: device instance {pp['device']} > {DEVICE_INSTANCE_MAX}")
        warnings.append(f"{label}: remote reference {param_to_str(pp)} - no cross-device reference exists in any sample "
                        f"file; device-field encoding unverified")
    if pp["priority"] != -1:
        warnings.append(f"{label}: explicit write priority -{pp['priority']} (PT default is 9) - no sample sets a priority; "
                        f"storage in value/priority_array unverified")
    if write and pp["type"] in ("AI", "BI"):
        errors.append(f"{label}: a block output cannot write an input object {pp['type']}-{pp['instance']}")
    inst = pp["instance"]
    if write and pp["device"] == -1:
        if 20000 <= inst < 21000:
            warnings.append(f"{label}: {pp['type']}-{inst} is in the P864 diagnostic range (20xxx)")
        if 26000 <= inst < 28000:
            warnings.append(f"{label}: {pp['type']}-{inst} is in the wireless/calibration range (26xxx/27xxx)")
        if pp["type"] in ("AV", "BV") and 5000 <= inst <= 5087:
            warnings.append(f"{label}: {pp['type']}-{inst} overlaps the P864 built-in VAV application range")
        if pp["type"] == "AV" and inst > 5000:
            warnings.append(f"{label}: AV-{inst} outside AV-1..5000 (reserved for DDC on P864 v7)")


# ---------------------------------------------------------------------------------------
# JSON emission
# ---------------------------------------------------------------------------------------
class IdGen:
    """Module ids look like 'G' + 19 digits (e.g. G1664834243887774651: epoch-ms + 6 digits)."""
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.base = int(time.time() * 1000) if seed is None else 1664834243000
        self.used = set()

    def next(self):
        while True:
            i = f"G{self.base:013d}{self.rng.randrange(10**6):06d}"
            if i not in self.used:
                self.used.add(i)
                return i


def port_json(module_id, direction, idx, name, raw, allow_unverified):
    pp = parse_param(raw, allow_unverified)
    port = {"id": f"{module_id}-{'input' if direction == 'in' else 'output'}-{idx}",
            "type": "input" if direction == "in" else "output", "name": name, "connected_to": [],
            "object_type": "", "parameter_type": "", "parameter_type_id": -1, "object_type_id": -1,
            "value": "", "negate": 1 if pp.get("negate") else 0, "parameter": "", "device": "",
            "object_instance": "", "priority_array": "", "number": "", "metric": "0"}
    if pp["kind"] == "point":
        tid = OBJ_TYPES.get(pp["type"], OBJ_TYPES_UNVERIFIED.get(pp["type"]))
        port.update({"object_type": pp["type"], "parameter_type": "Point", "parameter_type_id": 1,
                     "object_type_id": tid,
                     "value": f"{pp['device']}|{tid}|{pp['instance']}|{PRESENT_VALUE}|{pp['priority']}",
                     "parameter": f"{pp['type']}-{pp['instance']}" + (f"-{pp['priority']}" if pp["priority"] != -1 else ""),
                     "device": str(pp["device"]), "object_instance": str(pp["instance"]),
                     "priority_array": str(pp["priority"]) if pp["priority"] != -1 else ""})
    elif pp["kind"] == "const":
        port.update({"parameter_type": "Manual Input", "parameter_type_id": 3, "value": pp["value"],
                     "parameter": pp["value"], "number": pp["value"]})
    elif pp["kind"] == "branch":
        port.update({"parameter_type": "Branch", "parameter_type_id": 2, "value": str(pp["branch"]),
                     "parameter": f"BR-{pp['branch']}"})
    return port, pp


def layout(page):
    """Assign x/y to blocks without coordinates: Input tags left, logic by sequence, Output tags right."""
    ins = [b for b in page["blocks"] if b["type"] in ("Input", "Comment") and b.get("x") is None]
    logic = sorted([b for b in page["blocks"] if not CATALOGUE[b["type"]].get("tag") and b.get("x") is None],
                   key=lambda b: b["seq"] or 0)
    outs = [b for b in page["blocks"] if b["type"] == "Output" and b.get("x") is None]
    rows_tag, rows_logic = 30, 13
    for i, b in enumerate(ins):
        b["x"], b["y"] = 150 + (i // rows_tag) * 250, 150 + (i % rows_tag) * 120
    x0 = 150 + (max(1, (len(ins) + rows_tag - 1) // rows_tag)) * 250 + 150
    for i, b in enumerate(logic):
        b["x"], b["y"] = x0 + (i // rows_logic) * 300, 150 + (i % rows_logic) * 270
    x1 = x0 + max(1, (len(logic) + rows_logic - 1) // rows_logic) * 300 + 100
    for i, b in enumerate(outs):
        b["x"], b["y"] = x1 + (i // rows_tag) * 250, 150 + (i % rows_tag) * 120
    max_x = max([b["x"] + 250 for b in page["blocks"]] + [CANVAS_DEFAULT])
    max_y = max([b["y"] + 250 for b in page["blocks"]] + [CANVAS_DEFAULT])
    return min(max_x, CANVAS_MAX), min(max_y, CANVAS_MAX)


def build_page_json(page, ids, allow_unverified, wire=True):
    page = copy.deepcopy(page)
    sx, sy = layout(page)
    modules, out_index, tag_index = [], {}, {}
    pending_inputs = []
    for b in page["blocks"]:
        cat = CATALOGUE[b["type"]]
        mid = ids.next()
        w, h = cat.get("size", (75, 75))
        m = {"id": mid, "type": b["type"], "x": int(b["x"]), "y": int(b["y"]), "width": w, "height": h,
             "name": b.get("name") or "", "inputs": [], "outputs": [], "internal_variables": {},
             "sequence_number": int(b.get("seq") or 0), "content": b.get("content", "") if b["type"] == "Comment" else "",
             "moduleIsCustomBlock": False, "moduleIsSubroutine": False}
        if b["type"] != "Comment":
            given = dict(b["inputs"])
            names = [p for p, _ in b["inputs"]] if "multi" in cat else cat["inputs"]
            if "multi" in cat:
                names = sorted(names, key=lambda s: int(s.split()[-1]))
            for i, pn in enumerate(names):
                port, pp = port_json(mid, "in", i, pn, given.get(pn), allow_unverified)
                m["inputs"].append(port)
                if point_key(pp):
                    pending_inputs.append((port, pp, m))
            given_o = dict(b["outputs"])
            for i, pn in enumerate(cat["outputs"]):
                port, pp = port_json(mid, "out", i, pn, given_o.get(pn), allow_unverified)
                m["outputs"].append(port)
                k = point_key(pp)
                if k:
                    if b["type"] == "Input":
                        tag_index.setdefault(k, port)
                    else:
                        out_index.setdefault(k, []).append((m["sequence_number"], port))
        modules.append(m)
    if wire:
        # Wires are stored on the output side (connected_to). Data flow is carried by the shared
        # parameter; wires are graphical. Producer = block output with the same object (latest one
        # earlier in sequence, else any), else an Input tag with the same object.
        for port, pp, m in pending_inputs:
            k = point_key(pp)
            src = None
            if k in out_index:
                cands = out_index[k]
                if m["type"] == "Output":
                    src = cands[-1][1]
                else:
                    before = [c for c in cands if c[0] < m["sequence_number"]]
                    src = (max(before, key=lambda c: c[0]) if before else cands[0])[1]
                    if src["id"].startswith(m["id"] + "-"):
                        src = None
            if src is None and k in tag_index and m["type"] != "Output":
                src = tag_index[k]
            if src is not None:
                src["connected_to"].append({"id": port["id"]})
    return {"name": page["name"], "title": page["title"],
            "customBlockSettings": {"inputNumber": 0, "outputNumber": 0, "colour": "#00A996", "acronym": "",
                                    "description": "", "inputVariableNames": [], "outputVariableNames": []},
            "size_x": sx, "size_y": sy, "app_version": APP_VERSION, "max_number_of_blocks": MAX_BLOCKS_PER_PAGE,
            "increment_sequence_number_amount": SEQ_INCREMENT, "modules": modules, "midpoints": []}


def default_io_config(units):
    """Controller IO block 'c' and expansion 'cE' as documented for FCU_A001 (D.2). Input-type codes
    (iT) are undocumented: 0 is written for every input here. Prefer --project-template."""
    return ({"units": 1 if str(units).lower().startswith("us") else 0,
             "in": [{"eU": "95", "i": i, "iT": "0", "iV": {}} for i in range(1, 9)],
             "ou": [{"oV": "1"} for _ in range(4)]},
            {f"exp{n}": {"iT": {"in": [{"name": "", "eIS": {"i": i, "iT": "0", "eU": "95", "iV": {}}} for i in range(1, 9)],
                                "ou": [{} for _ in range(4)]},
                         "daO": [{"daOV": "n"} for _ in range(4)],
                         "oT": [{"oV": "1"} for _ in range(4)],
                         "dbO": [{"dbOV": "n"} for _ in range(6)]} for n in range(1, 8)})


def build_project_json(spec, template=None):
    proj = spec["project"]
    if template:
        pj = copy.deepcopy(template)
    else:
        c, ce = default_io_config(proj.get("units", "metric"))
        pj = {"864": 1 if proj.get("p864", True) else 0, "n": None, "t": None, "wn": [], "av": APP_VERSION,
              "p": "", "e": 0, "c": proj.get("c") or c, "cE": proj.get("cE") or ce}
    pj["n"] = proj["name"]
    pj["t"] = proj.get("title") or proj["name"].replace("_", " ").capitalize()
    pj["wn"] = [p["name"] for p in spec["pages"]]
    return pj


def load_template(path):
    if path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if os.path.basename(n) == "project.json"]
            if not names:
                raise SpecError(f"{path}: no project.json inside")
            return json.loads(z.read(names[0]).decode("utf-8"))
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_zip(spec, out_path, template=None, allow_unverified=False, seed=None, wire=True):
    ids = IdGen(seed)
    files = {"project.json": build_project_json(spec, template)}
    for pg in spec["pages"]:
        files[f"{pg['name']}.json"] = build_page_json(pg, ids, allow_unverified, wire)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, obj in files.items():
            z.writestr(name, json.dumps(obj, separators=(",", ":"), ensure_ascii=False))
    return files


# ---------------------------------------------------------------------------------------
# Decoding a real or generated project zip back to a spec
# ---------------------------------------------------------------------------------------
def port_to_param(port):
    tid = port.get("parameter_type_id", -1)
    neg = "!" if str(port.get("negate", 0)) in ("1", "True", "true") else ""
    if tid == 1:
        v = str(port.get("value", ""))
        parts = v.split("|")
        if len(parts) == 5:
            dev, typ, inst, _prop, prio = parts
            tname = OBJ_TYPES_REV.get(int(typ)) or {13: "MI", 14: "MO", 19: "MV"}.get(int(typ), f"T{typ}")
            s = (f"{dev}:" if dev not in ("-1", "") else "") + f"{tname}-{inst}" + (f"-{prio}" if prio not in ("-1", "") else "")
        else:
            s = port.get("parameter", v)
        return neg + s
    if tid == 3:
        return neg + str(port.get("value", port.get("number", "")))
    if tid == 2:
        return neg + f"BR-{port.get('value', '')}"
    return ""


def decode_zip(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        pj_name = next(n for n in names if os.path.basename(n) == "project.json")
        prefix = pj_name[: -len("project.json")]
        pj = json.loads(z.read(pj_name).decode("utf-8"))
        spec = {"project": {"name": pj.get("n"), "title": pj.get("t"), "p864": bool(pj.get("864", 0)),
                            "units": "us" if pj.get("c", {}).get("units") == 1 else "metric",
                            "app_version": pj.get("av")}, "pages": []}
        for wn in pj.get("wn", []):
            page = json.loads(z.read(f"{prefix}{wn}.json").decode("utf-8"))
            blocks = []
            for m in page.get("modules", []):
                b = {"type": m["type"], "name": m.get("name", ""), "seq": m.get("sequence_number", 0),
                     "x": m.get("x"), "y": m.get("y"), "content": m.get("content", ""),
                     "inputs": [(p["name"], port_to_param(p)) for p in m.get("inputs", [])],
                     "outputs": [(p["name"], port_to_param(p)) for p in m.get("outputs", [])],
                     "wires_out": sum(len(p.get("connected_to", [])) for p in m.get("outputs", []))}
                blocks.append(b)
            spec["pages"].append({"name": page.get("name", wn), "title": page.get("title", wn), "blocks": blocks,
                                  "page_keys": sorted(page.keys())})
        spec["project_json"] = pj
    return spec


def spec_to_json(spec):
    """Serialise a normalised/decoded spec in the input JSON format."""
    out = {"project": {k: v for k, v in spec["project"].items() if v is not None}, "pages": []}
    for pg in spec["pages"]:
        bl = []
        for b in pg["blocks"]:
            d = {"type": b["type"], "name": b.get("name", "")}
            if b["type"] == "Input":
                d["point"] = b["outputs"][0][1] if b["outputs"] else ""
            elif b["type"] == "Output":
                d["point"] = b["inputs"][0][1] if b["inputs"] else ""
            elif b["type"] == "Comment":
                d["content"] = b.get("content", "")
            else:
                d["seq"] = b.get("seq")
                d["inputs"] = {k: v for k, v in b["inputs"] if v != ""}
                d["outputs"] = {k: v for k, v in b["outputs"]}
            bl.append(d)
        out["pages"].append({"name": pg["name"], "title": pg.get("title"), "blocks": bl})
    return out


# ---------------------------------------------------------------------------------------
# Self-test: FCU_A001 round trip against the documented sample
# ---------------------------------------------------------------------------------------
def _canon(b):
    ins = [(p, v) for p, v in b["inputs"] if v != ""]
    return (b["type"], b.get("seq") or 0, tuple(ins), tuple(b["outputs"]))


def selftest(here=None):
    here = here or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests", "fixtures")
    ex = tests = here
    import tempfile
    out_dir = tempfile.mkdtemp(prefix="p864_selftest_")
    failures = []

    def check(cond, msg):
        print(("  PASS  " if cond else "  FAIL  ") + msg)
        if not cond:
            failures.append(msg)

    print("1. Load + validate FCU_A001 spec (JSON)")
    spec = load_json_spec(os.path.join(ex, "fcu_a001_spec.json"))
    errs, warns = validate(spec)
    for e in errs:
        print("     error:", e)
    check(not errs, f"FCU_A001 spec validates ({len(warns)} warnings)")

    print("2. Build zip, decode it, compare with the spec (lossless round trip)")
    zpath = os.path.join(out_dir, "fcu_a001.zip")
    build_zip(spec, zpath, seed=1)
    dec = decode_zip(zpath)
    check([p["name"] for p in dec["pages"]] == ["setup", "fcu_enable", "fcu_temp"], "project.json wn = setup, fcu_enable, fcu_temp")
    pj = dec["project_json"]
    check(set(pj.keys()) >= {"864", "n", "t", "wn", "av", "p", "e", "c", "cE"} and pj["av"] == "3.1.0" and pj["864"] == 1,
          "project.json carries documented keys 864/n/t/wn/av/p/e/c/cE, av 3.1.0")
    check(len(pj["c"]["in"]) == 8 and len(pj["c"]["ou"]) == 4 and len(pj["cE"]) == 7, "IO config: 8 inputs, 4 outputs, exp1..exp7")
    want_keys = sorted(["name", "title", "customBlockSettings", "size_x", "size_y", "app_version", "max_number_of_blocks",
                        "increment_sequence_number_amount", "modules", "midpoints"])
    check(all(p["page_keys"] == want_keys for p in dec["pages"]), "page JSON keys match D.2")
    for sp, dp in zip(spec["pages"], dec["pages"]):
        a = [_canon(b) for b in sp["blocks"]]
        b_ = [_canon(b) for b in dp["blocks"]]
        check(a == b_, f"page {sp['name']}: {len(a)} modules identical after round trip")
    errs2, _ = validate(dec)
    check(not errs2, "decoded zip re-validates clean")
    with zipfile.ZipFile(zpath) as z:
        setup_raw = json.loads(z.read("setup.json"))
    mod0 = next(m for m in setup_raw["modules"] if m["type"] == "Comparator")
    check(set(mod0.keys()) == {"id", "type", "x", "y", "width", "height", "name", "inputs", "outputs", "internal_variables",
                               "sequence_number", "content", "moduleIsCustomBlock", "moduleIsSubroutine"},
          "module object keys match D.2")
    check((mod0["width"], mod0["height"]) == (150, 150) and re.match(r"^G\d{19}$", mod0["id"]) is not None,
          "Comparator 150x150, id = G + 19 digits")
    port = mod0["inputs"][1]
    check(set(port.keys()) == {"id", "type", "name", "connected_to", "object_type", "parameter_type", "parameter_type_id",
                               "object_type_id", "value", "negate", "parameter", "device", "object_instance",
                               "priority_array", "number", "metric"}, "port object keys match D.2")
    tr = next(m for m in setup_raw["modules"] if m["type"] == "TransferData")
    check(tr["inputs"][0]["value"] == "-1|0|2|85|-1", "Transfer input AI-2 encodes as '-1|0|2|85|-1' (documented example)")
    check(tr["outputs"][0]["value"] == "-1|2|1|85|-1", "Transfer output AV-1 encodes as '-1|2|1|85|-1'")
    check(mod0["inputs"][0]["parameter_type_id"] == 3 and mod0["inputs"][0]["value"] == "0.1", "constant 0.1 = Manual Input id 3")

    print("3. Diff setup page against the transcribed D.2 table decode notes")
    with open(os.path.join(tests, "fcu_a001_setup_expected.json"), encoding="utf-8") as f:
        exp = json.load(f)
    got = {(b["type"], b["seq"]): b for b in dec["pages"][0]["blocks"] if b["type"] not in ("Input", "Output", "Comment")}
    for e in exp["logic"]:
        g = got.get((e["type"], e["seq"]))
        if g is None:
            check(False, f"seq {e['seq']} {e['type']} present")
            continue
        g_in = [[p, v] for p, v in g["inputs"]]
        g_out = [[p, v] for p, v in g["outputs"]]
        check(g_in == e["inputs"] and g_out == e["outputs"],
              f"seq {e['seq']:>2} {e['type']:<12} ports/order/values match"
              + ("" if (g_in == e["inputs"] and g_out == e["outputs"]) else f"  got {g_in} -> {g_out}"))
    check(len(got) == len(exp["logic"]), f"setup has exactly {len(exp['logic'])} logic blocks")
    tags = {(b["type"], b["name"], (b["outputs"] or b["inputs"])[0][1]) for b in dec["pages"][0]["blocks"] if b["type"] in ("Input", "Output")}
    for t in exp["tags"]:
        check(tuple(t) in tags, f"tag {t[0]} '{t[1]}' = {t[2]}")

    print("4. Cross-format check vs the decoded Studio .ddc of the same page (D.5)")
    with open(os.path.join(tests, "fcu_a001_setup_ddc.json"), encoding="utf-8") as f:
        ddc = json.load(f)
    id2type = {v["ddc"]: k for k, v in CATALOGUE.items() if v["ddc"] is not None}
    ddc_logic = [(id2type[b[0]], b[2]) for b in ddc["blocks"] if b[0] not in (102, 103, 110)]
    json_logic = sorted([(b["type"], b["seq"]) for b in dec["pages"][0]["blocks"] if not CATALOGUE[b["type"]].get("tag")],
                        key=lambda x: x[1])
    check(sorted(ddc_logic, key=lambda x: x[1]) == json_logic, "same block types at the same sequence numbers in both formats")
    ddc_ptags = sorted(_ddc_ref(b[4][0][2]) for b in ddc["blocks"] if b[0] == 103)
    json_ptags = sorted(b["outputs"][0][1] for b in dec["pages"][0]["blocks"] if b["type"] == "Input" and not b["outputs"][0][1].startswith("AI-260"))
    check(ddc_ptags == json_ptags, "Input tags reference the same objects as the .ddc (calibration tags are JSON-only)")
    for b in ddc["blocks"]:
        if b[0] in (102, 103, 110):
            continue
        g = next(x for x in dec["pages"][0]["blocks"] if x.get("seq") == b[2])
        pairs = list(zip([v for _, v in g["inputs"] if v != ""], b[3]))
        ok = all((op[0] != 1 or _ddc_ref(op[2]) == v) and (op[0] != 3 or float(op[2]) == float(v)) for v, op in pairs)
        check(ok, f"seq {b[2]:>2}: point/constant operands agree with .ddc (branches there = scratch AV/BV here)")

    print("5. CSV (spec-template table) input gives the same setup page")
    csv_spec = load_csv_spec(os.path.join(ex, "fcu_a001_setup.csv"), project_name="fcu_a001", default_page="setup")
    a = sorted(_canon(b) for b in csv_spec["pages"][0]["blocks"] if not CATALOGUE[b["type"]].get("tag"))
    b_ = sorted(_canon(b) for b in spec["pages"][0]["blocks"] if not CATALOGUE[b["type"]].get("tag"))
    check(a == b_, "CSV-built setup logic == JSON-built setup logic")

    print("6. Validator rejects known-bad input")
    bad = copy.deepcopy(spec)
    blk = next(b for b in bad["pages"][0]["blocks"] if b["type"] == "Comparator")
    blk["inputs"] = [(p, v) for p, v in blk["inputs"] if p != "Reset DB"]
    e, _ = validate(bad)
    check(any("Reset DB" in x and "empty" in x for x in e), "empty pin -> error")
    bad = copy.deepcopy(spec)
    nonzero = [b for b in bad["pages"][0]["blocks"] if b.get("seq")]
    last_logic = [b for b in bad["pages"][1]["blocks"] if b.get("seq")][-1]
    last_logic["seq"] = nonzero[0]["seq"]
    e, _ = validate(bad)
    check(any("already used" in x for x in e), "duplicate sequence number across pages -> error")
    bad = copy.deepcopy(spec)
    bad["pages"][0]["blocks"].extend([normalise_block({"type": "Input", "name": f"x{i}", "point": f"AV-{1000 + i}"}) for i in range(500)])
    e, _ = validate(bad)
    check(any("max_number_of_blocks" in x for x in e), ">500 blocks on a page -> error")
    for raw, what in (("HighSelector", "unknown type"),):
        try:
            resolve_type(raw)
            check(False, f"{what} -> error")
        except SpecError:
            check(True, f"{what} '{raw}' (not in samples) -> error")
    try:
        normalise_block({"type": "PID", "seq": 10, "inputs": {"Gain": "1"}})
        check(False, "unknown pin -> error")
    except SpecError:
        check(True, "unknown pin name -> error")
    for raw in (".1", "NULL", "AV-1-17", "BR-1000"):
        try:
            parse_param(raw)
            check(False, f"parameter '{raw}' rejected")
        except SpecError:
            check(True, f"parameter '{raw}' rejected")
    bad = copy.deepcopy(spec)
    tr_b = next(b for b in bad["pages"][0]["blocks"] if b["type"] == "TransferData")
    tr_b["outputs"] = [("Output", "AI-5")]
    e, _ = validate(bad)
    check(any("cannot write an input object" in x for x in e), "block output to AI -> error")

    print()
    print("SELFTEST " + ("PASSED" if not failures else f"FAILED ({len(failures)})"))
    return 0 if not failures else 1


def _ddc_ref(v):
    dev, typ, inst, _ = v
    return (f"{dev}:" if dev != -1 else "") + f"{OBJ_TYPES_REV[typ]}-{inst}"


# ---------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--name", help="project name for CSV input (lower_case)")
    common.add_argument("--title", help="project title for CSV input")
    common.add_argument("--page", default="main", help="page name for a CSV without a Page column")
    common.add_argument("--allow-unverified", action="store_true", help="emit MI/MO/MV with BACnet standard ids")
    common.add_argument("--allow-branches", action="store_true", help="silence BR-n branch warnings")
    b = sub.add_parser("build", parents=[common])
    b.add_argument("spec")
    b.add_argument("-o", "--out", required=True)
    b.add_argument("--project-template", help="project.json or exported .zip whose IO config ('c','cE') is kept")
    b.add_argument("--no-wires", action="store_true", help="omit graphical connected_to wires")
    b.add_argument("--seed", type=int, help="deterministic module ids")
    v = sub.add_parser("validate", parents=[common])
    v.add_argument("spec")
    d = sub.add_parser("decode")
    d.add_argument("zip")
    d.add_argument("-o", "--out")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "selftest":
            return selftest()
        if a.cmd == "decode":
            spec = decode_zip(a.zip)
            txt = json.dumps(spec_to_json(spec), indent=1, ensure_ascii=False)
            if a.out:
                with open(a.out, "w", encoding="utf-8") as f:
                    f.write(txt)
            else:
                print(txt)
            return 0
        spec = load_spec(a.spec, project_name=a.name, title=a.title, default_page=a.page) if a.spec.lower().endswith(".csv") else load_spec(a.spec)
        if a.cmd == "build" and a.name:
            spec["project"]["name"] = a.name
        errs, warns = validate(spec, a.allow_unverified, a.allow_branches)
        for w in warns:
            print("WARNING:", w)
        for e in errs:
            print("ERROR:  ", e)
        n_blocks = sum(len(p["blocks"]) for p in spec["pages"])
        print(f"{len(spec['pages'])} page(s), {n_blocks} module(s): {len(errs)} error(s), {len(warns)} warning(s)")
        if errs:
            return 1
        if a.cmd == "build":
            tpl = load_template(a.project_template) if a.project_template else None
            if not tpl and not spec["project"].get("c"):
                print("WARNING: no --project-template: IO config written with input type code 0 on every input "
                      "(undocumented codes). Import may change 864 Configuration - check it before any Send.")
            build_zip(spec, a.out, tpl, a.allow_unverified, a.seed, wire=not a.no_wires)
            print(f"wrote {a.out}  [UNTESTED-ON-HARDWARE: Import + Validate in the Programming Tool; do not Publish/Send "
                  f"without the owner's OK]")
        return 0
    except SpecError as e:
        print("ERROR:", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
