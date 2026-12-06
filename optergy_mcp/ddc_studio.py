"""Read Optergy Studio / P442 `.ddc` programs (MessagePack).

Layout as observed in Optergy's published Application Support packages:
  n: file name; v: {ddcV, fv, dt, pchk, bchk}; p: pages [{n, d:[w,h], b:[blocks], l:[links]}];
  b: compiled execution list; c: IO config.
  block   = [typeId, label, seq, inputs[], outputs[], [x, y]]
  operand = [kind, negate, value]; kind 1 object [device(-1 = self), objType, instance, -1],
            2 branch number, 3 constant, 0 unused.

Read-only on purpose: pchk/bchk are checksums with an unknown algorithm, so writing a
.ddc is not supported. To make a P442 program, build a P864 project zip and convert it
in Studio.
"""

from __future__ import annotations

from pathlib import Path

import msgpack

from .ddc_p864 import CATALOGUE, OBJ_TYPES_REV

TYPE_BY_ID = {v["ddc"]: k for k, v in CATALOGUE.items() if v.get("ddc") is not None}


def operand(op) -> str | None:
    if not op:
        return None
    kind, neg, val = (list(op) + [None, None, None])[:3]
    bang = "!" if neg else ""
    if kind == 1 and val:
        dev, typ, inst = val[0], val[1], val[2]
        ref = f"{OBJ_TYPES_REV.get(typ, f'T{typ}')}-{inst}"
        return bang + (f"{dev}:{ref}" if dev not in (-1, None) else ref)
    if kind == 2:
        return f"{bang}BR-{val}"
    if kind == 3:
        return f"{bang}{val}"
    return None


def decode_block(b) -> dict:
    tid, label, seq, ins, outs = b[0], b[1], b[2], b[3], b[4]
    xy = b[5] if len(b) > 5 else None
    t = TYPE_BY_ID.get(tid, f"type{tid}")
    cat = CATALOGUE.get(t, {})
    in_names = cat.get("inputs") or []
    out_names = cat.get("outputs") or []
    if t == "Comment":
        return {"type": t, "text": label, "xy": xy}
    inputs = {}
    for i, op in enumerate(ins or []):
        name = in_names[i] if i < len(in_names) else f"Input {i + 1}"
        inputs[name] = operand(op)
    outputs = {}
    for i, op in enumerate(outs or []):
        name = out_names[i] if i < len(out_names) else ("Count" if t in ("DelayOnMake", "DelayOnBreak") else f"Output {i + 1}")
        v = operand(op)
        if v is not None:
            outputs[name] = v
    return {"type": t, "label": label, "seq": seq, "inputs": inputs, "outputs": outputs, "xy": xy}


def read(path: str | Path) -> dict:
    raw = msgpack.unpackb(Path(path).read_bytes(), raw=False, strict_map_key=False)
    return decode(raw)


def decode(raw: dict) -> dict:
    v = raw.get("v") or {}
    pages = []
    for pg in raw.get("p") or []:
        blocks = [decode_block(b) for b in pg.get("b") or []]
        pages.append({"name": pg.get("n"), "size": pg.get("d"), "blocks": blocks})
    return {"file": raw.get("n"), "ddc_version": v.get("ddcV"), "device_type": v.get("dt"),
            "saved_ms": v.get("fv"), "pages": pages, "io_config": raw.get("c"),
            "compiled_blocks": len(raw.get("b") or [])}


def points_used(prog: dict) -> dict[str, dict]:
    """Every object reference: which blocks read it and which write it."""
    out: dict[str, dict] = {}
    for pg in prog["pages"]:
        for b in pg["blocks"]:
            for direction, ports in (("read_by", b.get("inputs", {})), ("written_by", b.get("outputs", {}))):
                for port, ref in ports.items():
                    if not ref:
                        continue
                    r = ref.lstrip("!")
                    if r[:3] in {"AI-", "AO-", "AV-", "BI-", "BO-", "BV-"} or ":" in r:
                        out.setdefault(r, {"read_by": [], "written_by": []})[direction].append(
                            {"page": pg["name"], "seq": b.get("seq"), "type": b["type"], "port": port,
                             "label": b.get("label") or None})
    return out
