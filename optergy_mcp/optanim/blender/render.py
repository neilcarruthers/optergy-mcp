import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import core
core.sc = bpy.context.scene
import items, items2, items3

A = sys.argv[sys.argv.index("--") + 1:]
out, px, samples = A[0], int(A[1]), int(A[2])
only = A[3:]
P = core.palette()
for id_, it in items.REG.items():
    if only and id_ not in only:
        continue
    os.makedirs(os.path.join(out, it["cat"]), exist_ok=True)
    core.clear()
    anchors = {k.rstrip("_"): v for k, v in it["fn"](P).items()}
    core.render(None, anchors, os.path.join(out, it["cat"], id_), px, samples, floor=it["floor"])
    meta = dict(id=id_, cat=it["cat"], title=it["title"], anims=it["anims"])
    json.dump(meta, open(os.path.join(out, it["cat"], id_ + ".meta.json"), "w"))
    print("DONE", id_, flush=True)
