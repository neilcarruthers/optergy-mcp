#!/usr/bin/env python3
"""Make PT project zips importable as Proton-hosted programs.

Zips built with G36_P864=1 carry "864":1 in project.json, which makes the Proton PT try
"Send to device" on publish and fail ("Failed to send input config file"). This rewrites a
copy of each zip with "864":0.

usage: proton_patch.py <src_dir> <dst_dir>
"""
import json, os, sys, zipfile

src, dst = sys.argv[1:3]
n = 0
for root, _, files in os.walk(src):
    for f in files:
        if not f.endswith(".zip"):
            continue
        sp = os.path.join(root, f)
        dp = os.path.join(dst, os.path.relpath(sp, src))
        os.makedirs(os.path.dirname(dp), exist_ok=True)
        zi = zipfile.ZipFile(sp)
        zo = zipfile.ZipFile(dp, "w", zipfile.ZIP_DEFLATED)
        for it in zi.infolist():
            data = zi.read(it.filename)
            if it.filename == "project.json":
                p = json.loads(data)
                p["864"] = 0
                data = json.dumps(p).encode()
            zo.writestr(it.filename, data)
        zo.close()
        n += 1
print(n, "zips written to", dst)
