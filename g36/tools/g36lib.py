"""
g36lib - tiny DSL that builds Optergy Programming Tool programs out of ONLY the block types the
plugin generator (vendor/build_p864_project.py) knows. Emits: spec JSON (generator input), point
schedule (with default/initial values), block table (spec-template format) and a points sidecar the
offline simulator uses for initial values.

OFFLINE ONLY. Nothing here talks to a controller.
"""
import json
import zlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor"))
import build_p864_project as gen  # noqa: E402  (vendored copy of the plugin generator)

BINARY_OUT = {"Comparator", "AndGate", "OrGate", "ExclusiveOr", "DelayOnMake", "DelayOnBreak",
              "LatchGate", "Within", "SingleShot", "AntiShortCycle"}
SHORT = {"Comparator": "Comparator", "AndGate": "And", "OrGate": "Or", "ExclusiveOr": "Xor",
         "DelayOnMake": "DOM", "DelayOnBreak": "DOB", "LatchGate": "Latch", "HighLowLimiter": "HLL",
         "TwoPointLinearConverter": "2P-LC", "LinearConverter": "LC", "TransferData": "Transfer",
         "AntiShortCycle": "ASC", "SingleShot": "SingleShot", "RestrictorBlock": "Restrictor"}


class Registry:
    """Allocates AV/BV instances (library band) and shares points between programs by key."""

    def __init__(self, av_base=100, bv_base=100):
        self.next = {"AV": av_base, "BV": bv_base}
        self.shared = {}      # key -> point dict

    def alloc(self, kind):
        n = self.next[kind]
        self.next[kind] += 1
        if kind == "AV" and n > 1999:
            raise RuntimeError("AV instance > 1999 (Proton create dialog clamp)")
        return n


class Prog:
    def __init__(self, reg, name, title, desc="", av_base=None, bv_base=None):
        self.reg, self.name, self.title, self.desc = reg, name, title, desc
        self.points = []          # dicts: id, role, name, unit, default, kind, key, note
        self.blocks = []          # (page, blockdict)
        self.page = "main"
        self.pages = ["main"]
        self.seq = 0
        self.local = {}
        if av_base is not None:
            reg.next["AV"] = av_base
        if bv_base is not None:
            reg.next["BV"] = bv_base

    # -- points ------------------------------------------------------------------------------
    def _pt(self, role, key, name, unit="", default=None, kind="AV", share=None, note=""):
        if share and share in self.reg.shared:
            p = self.reg.shared[share]
            entry = dict(p, key=key, role=role + "*", note=note or p.get("note", ""), shared_from=p["program"])
            self.points.append(entry)
            self.local[key] = p["id"]
            return p["id"]
        inst = self.reg.alloc(kind)
        pid = f"{kind}-{inst}"
        p = dict(id=pid, role=role, key=key, name=name, unit=unit, default=default, kind=kind, note=note,
                 program=self.name)
        self.points.append(p)
        self.local[key] = pid
        if share:
            self.reg.shared[share] = p
        return pid

    def inp(self, key, name, unit="", kind="AV", default=0, share=None, note=""):
        """Input point (read-only here). Bind to a physical AI/BI (or leave as AV/BV fed by another program)."""
        pid = self._pt("in", key, name, unit, default, kind, share, note)
        self._tag("Input", name, pid)
        return pid

    def par(self, key, name, unit, default, kind="AV", note="", share=None):
        pid = self._pt("par", key, f"{name} (Default Value - {default}{(' ' + unit) if unit else ''})", unit, default,
                       kind, share, note)
        self._tag("Input", f"{name} (Default Value - {default})", pid)
        return pid

    def out(self, key, name, unit="", kind="AV", share=None, note="", default=0):
        pid = self._pt("out", key, name, unit, default, kind, share, note)
        self._tag("Output", name, pid)
        return pid

    def _tag(self, typ, name, pid):
        self.blocks.append((self.page, {"type": typ, "name": name, "point": pid}))

    def new_page(self, name):
        self.page = name
        if name not in self.pages:
            self.pages.append(name)

    # -- blocks ------------------------------------------------------------------------------
    def blk(self, btype, ins, out=None, label=None, note="", kind=None, unit=""):
        """Add a logic block. ins = list in the stored pin order (or dict pin->param). Returns output point."""
        self.seq += 10
        cat = gen.CATALOGUE[btype]
        if isinstance(ins, dict):
            pins = list(ins.items())
        else:
            names = cat["inputs"] if "multi" not in cat else [f"Input {i}" for i in range(1, len(ins) + 1)]
            pins = list(zip(names, ins))
        if out is None:
            k = kind or ("BV" if btype in BINARY_OUT else "AV")
            out = self._pt("scr", f"s{self.seq}", label or f"{SHORT.get(btype, btype)} {self.seq}", unit, 0, k,
                           note=note)
        outs = {cat["outputs"][0]: out}
        b = {"type": btype, "seq": self.seq, "name": label or "", "inputs": {p: str(v) for p, v in pins},
             "outputs": outs, "note": note}
        self.blocks.append((self.page, b))
        return out

    # convenience wrappers --------------------------------------------------------------------
    def add(self, *a, **k):  return self.blk("Addition", list(a), **k)
    def sub(self, a, b, **k): return self.blk("Subtraction", [a, b], **k)
    def mul(self, a, b, **k): return self.blk("Multiplication", [a, b], **k)
    def div(self, a, b, **k): return self.blk("Division", [a, b], **k)
    def and_(self, *a, **k): return self.blk("AndGate", list(a), **k)
    def or_(self, *a, **k):  return self.blk("OrGate", list(a), **k)
    def xor(self, a, b, **k): return self.blk("ExclusiveOr", [a, b], **k)
    def sw(self, ctl, on, off, **k): return self.blk("Switch", [ctl, on, off], **k)
    def hll(self, hi, x, lo, **k):   return self.blk("HighLowLimiter", [hi, x, lo], **k)
    def mx(self, x, floor, **k):     return self.blk("HighLowLimiter", ["9999", x, floor], **k)   # max(x, floor)
    def mn(self, x, ceil, **k):      return self.blk("HighLowLimiter", [ceil, x, "-9999"], **k)  # min(x, ceil)
    def lc2(self, x, o1, i1, o2, i2, **k): return self.blk("TwoPointLinearConverter", [x, o1, i1, o2, i2], **k)
    def cmp(self, plus, minus, tdb="0", rdb="0", **k): return self.blk("Comparator", [tdb, plus, minus, rdb], **k)
    def dom(self, delay, x, **k): return self.blk("DelayOnMake", {"Delay (sec)": delay, "Input": x}, **k)
    def dob(self, delay, x, **k): return self.blk("DelayOnBreak", {"Delay (sec)": delay, "Input": x}, **k)
    def latch(self, s, r, **k): return self.blk("LatchGate", [s, r], **k)
    def xfer(self, x, out=None, **k): return self.blk("TransferData", [x], out=out, **k)
    def pid(self, kp, ki, sp, fb, ilim="50", imax="50", stup="0", reset="0", kd="0", **k):
        return self.blk("PID", [kp, ki, kd, sp, fb, imax, ilim, stup, reset], **k)

    # -- output -----------------------------------------------------------------------------
    def spec(self):
        pages = []
        for pg in self.pages:
            pages.append({"name": pg, "title": pg.replace("_", " ").title(),
                          "blocks": [b for p, b in self.blocks if p == pg]})
        return {"project": {"name": self.name, "title": self.title, "p864": os.environ.get("G36_P864", "0") == "1", "units": "metric"}, "pages": pages}

    def validate(self):
        tmp = os.path.join(HERE, "_tmp_spec.json")
        with open(tmp, "w") as f:
            json.dump(self.spec(), f)
        try:
            sp = gen.load_spec(tmp)
        finally:
            os.remove(tmp)
        return gen.validate(sp)

    def write(self, outdir):
        os.makedirs(outdir, exist_ok=True)
        base = os.path.join(outdir, self.name)
        with open(base + ".spec.json", "w") as f:
            json.dump(self.spec(), f, indent=1)
        with open(base + ".points.json", "w") as f:
            json.dump(self.points, f, indent=1)
        return base

    def build_zip(self, outdir):
        base = self.write(outdir)
        sp = gen.load_spec(base + ".spec.json")
        errs, warns = gen.validate(sp)
        if errs:
            raise RuntimeError(f"{self.name}: validator errors: {errs}")
        gen.build_zip(sp, base + ".zip", None, False, seed=zlib.crc32(self.name.encode()) % 100000)
        return errs, warns

    # -- documentation tables ---------------------------------------------------------------
    def point_table(self):
        rows = ["| Point | Role | Name | Units | Default | Notes |", "|---|---|---|---|---|---|"]
        order = {"in": 0, "in*": 0, "par": 1, "par*": 1, "out": 2, "out*": 2, "scr": 3}
        for p in sorted(self.points, key=lambda p: (order.get(p["role"], 9), p["kind"], int(p["id"].split("-")[1]))):
            role = {"in": "IN", "in*": "IN (shared)", "par": "PAR", "par*": "PAR (shared)", "out": "OUT",
                    "out*": "OUT (shared)", "scr": "scratch"}[p["role"]]
            d = p["default"] if (p["default"] is not None and p["role"] in ("in", "in*", "par", "par*")) else ""
            rows.append(f"| {p['id']} | {role} | {p['name']} | {p['unit']} | {d} | {p['note']} |")
        return "\n".join(rows)

    def block_table(self):
        rows = ["| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |", "|---|---|---|---|---|---|---|"]
        for pg, b in self.blocks:
            t = b["type"]
            cat = gen.CATALOGUE[t]
            disp = SHORT.get(t, cat["display"])
            if cat.get("tag"):
                pin = "Output → " + b["point"] if t == "Input" else "In → " + b["point"]
                rows.append(f"| {pg} | — | {t} | {b['name']} | {pin} | | |")
                continue
            first = True
            ins = list(b["inputs"].items())
            outs = list(b["outputs"].items())
            for pin, val in ins + outs:
                neg = ""
                v = val
                if v.startswith("!"):
                    neg, v = "✓", v[1:]
                arrow = "→"
                pname = pin if (pin, val) in ins else pin
                rows.append("| %s | %s | %s | %s | %s %s %s | %s | %s |" % (
                    pg if first else "", b["seq"] if first else "", disp if first else "", (b["name"] if first else ""),
                    pname, arrow, v, neg, (b.get("note", "") if first else "")))
                first = False
        return "\n".join(rows)
