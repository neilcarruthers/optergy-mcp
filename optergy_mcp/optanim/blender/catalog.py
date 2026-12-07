#!/usr/bin/env python3
"""Build sprites/catalog.html (contact sheet) + catalog.json (id, category, title, anchors, suggested anims)."""
import json, os, glob
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sprites")
items = []
for m in sorted(glob.glob(R + "/*/*.meta.json")):
    meta = json.load(open(m))
    meta["anchors"] = json.load(open(m.replace(".meta.json", ".json")))
    meta["png"] = f'{meta["cat"]}/{meta["id"]}.png'
    items.append(meta)
json.dump(items, open(R + "/catalog.json", "w"), indent=1)
cats = {}
for i in items:
    cats.setdefault(i["cat"], []).append(i)
h = ["<!doctype html><meta charset=utf-8><title>Optergy 3D equipment library</title><style>body{background:#0b1626;color:#dbe6f3;font:14px Arial;margin:24px}"
     "h2{text-transform:capitalize;border-bottom:1px solid #284;padding-bottom:4px}.g{display:flex;flex-wrap:wrap;gap:14px}"
     ".c{width:230px;background:#12233b;border-radius:8px;padding:8px}.c img{width:214px;height:214px;object-fit:contain}"
     ".c b{display:block}.c small{color:#8fa6c2}</style><h1>Optergy 3D equipment library</h1>"]
for c, L in cats.items():
    h.append(f"<h2>{c} ({len(L)})</h2><div class=g>")
    for i in L:
        h.append(f'<div class=c><img src="{i["png"]}"><b>{i["title"]}</b><small>{i["id"]}<br>anchors: {", ".join(i["anchors"])}</small></div>')
    h.append("</div>")
open(R + "/catalog.html", "w").write("".join(h))
print(len(items), "items")
