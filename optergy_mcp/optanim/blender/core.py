"""Shared Blender helpers for the Optergy 3D equipment library.
Run through render.py:  blender -b -P render.py -- <outdir> [px] [samples] [ids...]
Conventions: metres, +x right, -y toward viewer, +z up, floor at z=0."""
import bpy, math, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sc = bpy.context.scene
_M = {}


def mat(name, rgb, metal=0.0, rough=0.5, emit=None, strength=2.0, alpha=None):
    k = (name,)
    if k in _M:
        return _M[k]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    if alpha is not None:
        b.inputs["Alpha"].default_value = alpha
    _M[k] = m
    return m


def palette():
    return dict(
        casing=mat("casing", (0.62, 0.66, 0.70), 0.6, 0.35),
        inner=mat("inner", (0.22, 0.25, 0.29), 0.4, 0.5),
        dark=mat("dark", (0.08, 0.09, 0.11), 0.3, 0.5),
        blue=mat("blue", (0.05, 0.35, 0.95), 0.5, 0.3),
        red=mat("red", (0.85, 0.12, 0.08), 0.5, 0.3),
        orange=mat("orange", (1.0, 0.38, 0.05), 0.5, 0.3),
        copper=mat("copper", (0.85, 0.45, 0.25), 0.9, 0.3),
        white=mat("white", (0.92, 0.94, 0.96), 0.0, 0.6),
        steel=mat("steel", (0.75, 0.78, 0.82), 0.9, 0.25),
        green=mat("green", (0.10, 0.55, 0.30), 0.3, 0.4),
        yellow=mat("yellow", (0.95, 0.75, 0.10), 0.3, 0.4),
        fan=mat("fan", (0.20, 0.55, 0.95), 0.3, 0.35),
        glass=mat("glass", (0.3, 0.5, 0.6), 0.2, 0.1, alpha=0.5),
        screen=mat("screen", (0.1, 0.9, 0.5), 0, 0.3, emit=(0.1, 0.9, 0.5)),
        duct=mat("duct", (0.70, 0.74, 0.78), 0.7, 0.3),
        water=mat("water", (0.15, 0.55, 0.9), 0.0, 0.2),
        cream=mat("cream", (0.86, 0.84, 0.78), 0.1, 0.5),
    )


def _fin(o, m):
    o.data.materials.append(m)
    return o


def box(loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    return _fin(o, m)


def cyl(loc, r, d, m, axis="z", verts=48, r2=None):
    rot = {"z": (0, 0, 0), "x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0)}[axis]
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    return _fin(bpy.context.active_object, m)


def sphere(loc, r, m, sc_=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    o = bpy.context.active_object
    o.scale = sc_
    return _fin(o, m)


def pipe(a, b, r, m):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.active_object
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return _fin(o, m)


def torus(loc, R, r, m, axis="z"):
    rot = {"z": (0, 0, 0), "x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0)}[axis]
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=48, minor_segments=12)
    return _fin(bpy.context.active_object, m)


def blades(loc, R, n, m, axis="y", w=0.22, t=0.015, hub=0.12):
    """n flat blades around an axis; returns hub."""
    for i in range(n):
        a = 2 * math.pi * i / n
        r = R * 0.5 + hub * 0.5
        if axis == "y":
            p = (loc[0] + r * math.cos(a), loc[1], loc[2] + r * math.sin(a))
            o = box(p, (R - hub, t, w * R), m, rot=(a, 0, 0)) if False else box(p, (R - hub, t, w * R), m)
            o.rotation_euler = (0, -a, 0)
        elif axis == "z":
            p = (loc[0] + r * math.cos(a), loc[1] + r * math.sin(a), loc[2])
            o = box(p, (R - hub, w * R, t), m)
            o.rotation_euler = (0, 0, a)
        else:
            p = (loc[0], loc[1] + r * math.cos(a), loc[2] + r * math.sin(a))
            o = box(p, (t, R - hub, w * R), m)
            o.rotation_euler = (a, 0, 0)
    ax = {"x": "x", "y": "y", "z": "z"}[axis]
    return cyl(loc, hub, 0.06, m, axis=ax, verts=24)


def disc(c, normal, r, n=None):
    """Anchor describing a circle in 3D: centre, two perpendicular radius vectors."""
    nv = Vector(normal).normalized()
    a = Vector((0, 0, 1)) if abs(nv.z) < 0.9 else Vector((1, 0, 0))
    u = nv.cross(a).normalized() * r
    v = nv.cross(u).normalized() * r
    return {"disc": [list(c), list(u), list(v)]}


def pt(p):
    return {"pt": list(p)}


def seg(a, b):
    return {"seg": [list(a), list(b)]}


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for d in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
        for b in list(d):
            d.remove(b)


def render(meshes_floor, anchors, out, px, samples, floor=True, view=(1.0, -1.15, 0.78)):
    """Fit an ortho camera to every mesh, render transparent PNG, write anchors json in 0..1 image coords."""
    bpy.context.view_layer.update()   # last-added object has a stale matrix_world until this
    objs = [o for o in sc.objects if o.type == "MESH"]
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.35, 0.42, 0.52, 1)
    bg.inputs["Strength"].default_value = 0.8
    if floor:
        bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.001))
        f = bpy.context.active_object
        f.is_shadow_catcher = True
    pts = [o.matrix_world @ Vector(v) for o in objs if not (floor and o is sc.objects[-1]) for v in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (lo + hi) / 2
    dirv = Vector(view).normalized()

    def light(name, off, energy, size, col=(1, 1, 1)):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.size, d.color = energy, size, col
        o = bpy.data.objects.new(name, d)
        o.location = c + Vector(off)
        sc.collection.objects.link(o)
        o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()

    sz = max((hi - lo).length, 0.5)
    light("key", (-3 * sz, -4 * sz, 5 * sz), 700 * sz * sz / 4, 4)
    light("fill", (5 * sz, -3 * sz, 2 * sz), 300 * sz * sz / 4, 5, (0.8, 0.88, 1.0))
    light("rim", (0, 5 * sz, 4 * sz), 300 * sz * sz / 4, 4, (0.7, 0.85, 1.0))
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    co.location = c + dirv * 30
    co.rotation_euler = (c - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    sc.render.resolution_x = sc.render.resolution_y = px
    cam.ortho_scale = 10
    bpy.context.view_layer.update()
    # fit: project corners at scale 10, then rescale
    cs = []
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                cs.append(world_to_camera_view(sc, co, Vector((x, y, z))))
    mnx, mxx = min(v.x for v in cs), max(v.x for v in cs)
    mny, mxy = min(v.y for v in cs), max(v.y for v in cs)
    span = max(mxx - mnx, mxy - mny)
    cam.ortho_scale = 10 * span / 0.88      # 6% margin each side
    cam.shift_x = ((mnx + mxx) / 2 - 0.5) * (span / 0.88) * 0 + ((mnx + mxx) / 2 - 0.5) * (10 / cam.ortho_scale) * 0
    # simpler & exact: shift in ortho units = (centre offset) * old_scale / new_scale
    k = 10 / cam.ortho_scale
    cam.shift_x = ((mnx + mxx) / 2 - 0.5) * k
    cam.shift_y = ((mny + mxy) / 2 - 0.5) * k
    bpy.context.view_layer.update()

    def P(p):
        v = world_to_camera_view(sc, co, Vector(p))
        return [round(v.x, 4), round(1 - v.y, 4)]

    res = {}
    for k_, a in anchors.items():
        if "pt" in a:
            res[k_] = {"pt": P(a["pt"])}
        elif "seg" in a:
            res[k_] = {"seg": [P(a["seg"][0]), P(a["seg"][1])]}
        elif "disc" in a:
            cc, u, v = [Vector(x) for x in a["disc"]]
            c0, cu, cv = P(cc), P(cc + u), P(cc + v)
            res[k_] = {"disc": [c0, [cu[0] - c0[0], cu[1] - c0[1]], [cv[0] - c0[0], cv[1] - c0[1]]]}
    json.dump(res, open(out + ".json", "w"))
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = out + ".png"
    bpy.ops.render.render(write_still=True)
    return res
