"""Equipment builders. Each builder(P) draws at the origin and returns anchors (core.pt/seg/disc).
Anchor names are the contract with the animation library: fan*, wheel*, coil*, in/out*, port*, stack, led, etc.
A trailing underscore in a key (in_, return_) is stripped by render.py."""
import math
from core import *

REG = {}


def item(id_, cat, title, floor=True, anims=()):
    def d(fn):
        REG[id_] = dict(id=id_, cat=cat, title=title, floor=floor, fn=fn, anims=list(anims))
        return fn
    return d


# ---------------------------------------------------------------- AIR SIDE
@item("ahu", "air", "Air handling unit (draw-through)", anims=["spin:fan", "flow:oa_in", "flow:sa_out", "glow:coil_h", "glow:coil_c"])
def ahu(P):
    D, H = 1.5, 1.4
    secs = [("damper", 0.6), ("filter", 0.8), ("heat", 0.7), ("cool", 0.9), ("fan", 1.5)]
    x = 0.0
    xs = {}
    for n, w in secs:
        xs[n] = (x, x + w)
        x += w
    L = x
    box((L / 2, 0, H / 2), (L, D, H), P["casing"])
    box((L / 2, -D / 2 - 0.02, H / 2), (L - 0.1, 0.03, H - 0.12), P["inner"])
    for n, (a, b) in xs.items():
        cx = (a + b) / 2
        if n == "filter":
            for i in range(5):
                box((cx, -D / 2 - 0.03, 0.2 + i * 0.25), (b - a - 0.15, 0.04, 0.05), P["white"])
        if n == "heat":
            box((cx, -D / 2 - 0.04, H / 2), (b - a - 0.2, 0.06, H - 0.3), P["red"])
        if n == "cool":
            box((cx, -D / 2 - 0.04, H / 2), (b - a - 0.2, 0.06, H - 0.3), P["blue"])
        if n == "fan":
            cyl((cx, -D / 2 - 0.05, H / 2), 0.55, 0.05, P["dark"], axis="y")
            blades((cx, -D / 2 - 0.09, H / 2), 0.5, 9, P["fan"], axis="y")
        if n == "damper":
            for i in range(6):
                box((cx, -D / 2 - 0.04, 0.2 + i * 0.2), (b - a - 0.15, 0.05, 0.12), P["steel"], rot=(0.5, 0, 0))
        box((b, 0, H / 2), (0.04, D + 0.02, H + 0.02), P["steel"])
    box((L / 2, 0, H + 0.03), (L + 0.06, D + 0.06, 0.06), P["steel"])
    box((L / 2, 0, -0.04), (L + 0.06, D + 0.06, 0.08), P["dark"])
    box((-0.45, 0.2, H * 0.55), (0.9, 0.9, 0.7), P["duct"])
    box((L + 0.4, 0.2, H * 0.6), (0.8, 0.8, 0.6), P["duct"])
    fx = (xs["fan"][0] + xs["fan"][1]) / 2
    return dict(
        fan=disc((fx, -D / 2 - 0.12, H / 2), (0, -1, 0), 0.5),
        coil_h=pt(((xs["heat"][0] + xs["heat"][1]) / 2, -D / 2 - 0.07, H / 2)),
        coil_c=pt(((xs["cool"][0] + xs["cool"][1]) / 2, -D / 2 - 0.07, H / 2)),
        oa_in=seg((-0.95, 0.2, H * 0.55), (-0.1, 0.2, H * 0.55)),
        sa_out=seg((L + 0.05, 0.2, H * 0.6), (L + 0.85, 0.2, H * 0.6)),
        damper=pt(((xs["damper"][0] + xs["damper"][1]) / 2, -D / 2 - 0.06, H / 2)),
    )


@item("vav", "air", "VAV box with hot-water reheat", floor=False, anims=["flow:in", "flow:out", "glow:coil", "led:led"])
def vav(P):
    box((0, 0, 0), (1.0, 0.5, 0.4), P["casing"])
    cyl((-0.85, 0, 0), 0.17, 0.7, P["duct"], axis="x")
    for i in (-0.9, -0.8):
        torus((i, 0, 0), 0.17, 0.012, P["steel"], "x")
    box((0.75, 0, 0), (0.5, 0.4, 0.3), P["red"])
    box((1.3, 0, 0), (0.6, 0.4, 0.3), P["duct"])
    box((0.0, -0.3, 0.05), (0.28, 0.12, 0.22), P["white"])
    box((0.0, -0.37, 0.07), (0.1, 0.01, 0.06), P["screen"])
    pipe((0.7, -0.05, 0.15), (0.7, -0.05, 0.5), 0.02, P["red"])
    pipe((0.8, -0.05, 0.15), (0.8, -0.05, 0.5), 0.02, P["blue"])
    return dict(
        in_=seg((-1.5, 0, 0), (-0.7, 0, 0)), out=seg((1.6, 0, 0), (2.3, 0, 0)),
        coil=pt((0.75, -0.21, 0)), led=pt((0, -0.38, 0.07)),
    )


@item("fcu", "air", "Fan coil unit (ceiling)", floor=False, anims=["spin:fan", "glow:coil"])
def fcu(P):
    box((0, 0, 0), (1.3, 0.55, 0.3), P["casing"])
    box((0, -0.28, 0), (1.2, 0.02, 0.22), P["dark"])
    for i in range(7):
        box((-0.5 + i * 0.17, -0.295, 0), (0.12, 0.012, 0.2), P["steel"])
    cyl((-0.35, 0, 0), 0.12, 0.35, P["fan"], axis="y")
    pipe((0.5, 0.3, -0.05), (0.5, 0.3, 0.3), 0.02, P["blue"])
    pipe((0.6, 0.3, -0.05), (0.6, 0.3, 0.3), 0.02, P["red"])
    return dict(fan=disc((-0.35, -0.2, 0), (0, -1, 0), 0.13), coil=pt((0.4, -0.29, 0)))


@item("rtu", "air", "Rooftop unit (packaged)", anims=["spin:fan1", "spin:fan2", "flow:sa_out"])
def rtu(P):
    box((0, 0, 0.15), (2.0, 1.1, 0.3), P["dark"])
    box((0, 0, 0.8), (2.2, 1.2, 1.0), P["casing"])
    box((0, -0.61, 0.8), (1.8, 0.02, 0.8), P["inner"])
    for i in range(3):
        box((-0.6 + i * 0.6, -0.625, 0.8), (0.5, 0.01, 0.6), P["steel"])
    for sx in (-0.55, 0.55):
        cyl((sx, 0, 1.31), 0.38, 0.06, P["dark"])
        torus((sx, 0, 1.33), 0.38, 0.02, P["steel"])
        blades((sx, 0, 1.36), 0.34, 5, P["fan"], axis="z")
    box((1.2, -0.2, 0.6), (0.3, 0.6, 0.5), P["duct"])
    return dict(fan1=disc((-0.55, 0, 1.4), (0, 0, 1), 0.34), fan2=disc((0.55, 0, 1.4), (0, 0, 1), 0.34),
                sa_out=seg((1.35, -0.2, 0.6), (1.9, -0.2, 0.6)))


@item("erv", "air", "Energy recovery ventilator", floor=False, anims=["flow:oa_in", "flow:ea_out", "flow:sa_out", "flow:ra_in", "spin:wheel"])
def erv(P):
    box((0, 0, 0), (1.5, 0.9, 0.5), P["casing"])
    cyl((0, -0.46, 0), 0.22, 0.04, P["steel"], axis="y")
    for i in range(4):
        a = i * math.pi / 4
        o = box((0, -0.48, 0), (0.42, 0.01, 0.012), P["dark"])
        o.rotation_euler = (0, -a, 0)
    for x in (-0.95, 0.95):
        for y in (0.22, -0.22):
            cyl((x, y, 0.0), 0.12, 0.4, P["duct"], axis="x")
    return dict(wheel=disc((0, -0.5, 0), (0, -1, 0), 0.22),
                oa_in=seg((-1.45, 0.22, 0), (-1.1, 0.22, 0)), ra_in=seg((-1.45, -0.22, 0), (-1.1, -0.22, 0)),
                sa_out=seg((1.1, 0.22, 0), (1.45, 0.22, 0)), ea_out=seg((1.1, -0.22, 0), (1.45, -0.22, 0)))


@item("split_indoor", "air", "Split system indoor wall unit", floor=False, anims=["led:led", "flow:air"])
def split_indoor(P):
    box((0, 0, 0), (1.0, 0.25, 0.3), P["white"])
    box((0, -0.13, -0.1), (0.9, 0.02, 0.06), P["dark"])
    box((0.38, -0.131, 0.05), (0.08, 0.005, 0.03), P["screen"])
    return dict(led=pt((0.38, -0.14, 0.05)), air=seg((0, -0.2, -0.16), (0.1, -0.55, -0.45)))


@item("split_outdoor", "air", "Split system outdoor condenser", anims=["spin:fan"])
def split_outdoor(P):
    box((0, 0, 0.35), (0.9, 0.35, 0.7), P["casing"])
    cyl((0, -0.18, 0.37), 0.28, 0.02, P["dark"], axis="y")
    torus((0, -0.19, 0.37), 0.28, 0.012, P["steel"], "y")
    blades((0, -0.2, 0.37), 0.25, 3, P["fan"], axis="y", w=0.5)
    box((0.6, 0.0, 0.2), (0.1, 0.1, 0.25), P["steel"])
    pipe((0.6, 0.0, 0.3), (0.9, 0.0, 0.3), 0.02, P["copper"])
    return dict(fan=disc((0, -0.21, 0.37), (0, -1, 0), 0.25))


@item("heatpump", "air", "Air-source heat pump (outdoor)", anims=["spin:fan1", "spin:fan2"])
def heatpump(P):
    box((0, 0, 0.7), (1.6, 0.8, 1.4), P["casing"])
    for z in (1.0, 0.4):
        cyl((0, -0.41, z), 0.26, 0.02, P["dark"], axis="y")
        torus((0, -0.42, z), 0.26, 0.012, P["steel"], "y")
        blades((0, -0.43, z), 0.23, 4, P["fan"], axis="y", w=0.45)
    box((0.66, -0.41, 0.7), (0.2, 0.01, 1.2), P["dark"])
    return dict(fan1=disc((0, -0.44, 1.0), (0, -1, 0), 0.23), fan2=disc((0, -0.44, 0.4), (0, -1, 0), 0.23))


@item("diffuser", "air", "Ceiling supply diffuser", floor=False, anims=["flow:air"])
def diffuser(P):
    box((0, 0, 0), (0.6, 0.6, 0.02), P["white"])
    for s in (0.45, 0.3, 0.15):
        box((0, 0, -0.02), (s, s, 0.02), P["casing"] if s != 0.15 else P["dark"])
    return dict(air=seg((0, 0, -0.05), (0, 0, -0.7)))


# ---------------------------------------------------------------- PLANT
@item("boiler", "plant", "Hot water boiler (gas)", anims=["glow:burner", "flow:supply", "flow:return", "smoke:stack"])
def boiler(P):
    cyl((0, 0, 0.7), 0.5, 1.2, P["red"], verts=64)
    cyl((0, 0, 0.12), 0.52, 0.12, P["dark"])
    box((0, -0.45, 0.75), (0.7, 0.25, 0.9), P["casing"])
    box((0.0, -0.58, 0.95), (0.3, 0.01, 0.15), P["screen"])
    cyl((0, -0.58, 0.45), 0.1, 0.02, P["orange"], axis="y")
    cyl((0.2, 0.2, 1.7), 0.1, 1.0, P["steel"])
    # connections on the right side, facing the viewer (they were behind the casing on the left)
    pipe((0.35, -0.15, 0.3), (0.9, -0.15, 0.3), 0.06, P["blue"])
    pipe((0.35, -0.15, 1.0), (0.9, -0.15, 1.0), 0.06, P["red"])
    return dict(burner=pt((0, -0.6, 0.45)), stack=pt((0.2, 0.2, 2.25)),
                supply=seg((0.9, -0.15, 1.0), (1.3, -0.15, 1.0)), return_=seg((1.3, -0.15, 0.3), (0.9, -0.15, 0.3)))


@item("chiller", "plant", "Water-cooled chiller", anims=["glow:evap", "flow:chw_out", "flow:chw_in", "flow:cw_out", "flow:cw_in", "led:panel"])
def chiller(P):
    box((0, 0, 0.1), (3.0, 1.2, 0.2), P["dark"])
    cyl((0, -0.3, 0.65), 0.32, 2.7, P["blue"], axis="x")
    cyl((0, 0.3, 0.65), 0.32, 2.7, P["orange"], axis="x")
    cyl((0, 0, 1.15), 0.2, 2.2, P["steel"], axis="x")
    box((1.2, 0, 0.6), (0.5, 0.5, 0.9), P["casing"])
    box((-1.5, -0.65, 0.9), (0.15, 0.5, 0.7), P["casing"])
    box((-1.5, -0.91, 0.95), (0.1, 0.02, 0.2), P["screen"])
    # chilled water out at x 0.6 so it clears the starter box; condenser water up and out of the top
    for x in (-1.1, 0.6):
        pipe((x, -0.3, 0.65), (x, -0.9, 0.65), 0.07, P["blue"])
    for x in (-0.9, 0.4):
        pipe((x, 0.3, 0.9), (x, 0.3, 1.5), 0.07, P["orange"])
    return dict(evap=pt((0, -0.62, 0.65)), chw_in=seg((-1.1, -1.2, 0.65), (-1.1, -0.9, 0.65)),
                chw_out=seg((0.6, -0.9, 0.65), (0.6, -1.2, 0.65)), cw_in=seg((-0.9, 0.3, 1.8), (-0.9, 0.3, 1.5)),
                cw_out=seg((0.4, 0.3, 1.5), (0.4, 0.3, 1.8)), panel=pt((-1.5, -0.93, 0.95)),
                # explicit connection points: the stub ends (their flow lines cross the plinth in the 2D image)
                port_chw_in=pt((-1.1, -0.9, 0.65)), port_chw_out=pt((0.6, -0.9, 0.65)))


@item("cooling_tower", "plant", "Cooling tower (induced draft)", anims=["spin:fan", "flow:water_in", "vapor:plume"])
def cooling_tower(P):
    box((0, 0, 0.9), (1.8, 1.8, 1.8), P["casing"])
    for i in range(8):
        box((0, -0.91, 0.25 + i * 0.2), (1.6, 0.02, 0.1), P["dark"])
    cyl((0, 0, 2.0), 0.7, 0.4, P["steel"], r2=0.6)
    cyl((0, 0, 2.2), 0.62, 0.02, P["dark"])
    blades((0, 0, 2.15), 0.55, 6, P["fan"], axis="z")
    pipe((0.9, 0, 0.3), (1.5, 0, 0.3), 0.07, P["blue"])
    pipe((0.9, 0.5, 0.3), (1.5, 0.5, 0.3), 0.07, P["orange"])
    return dict(fan=disc((0, 0, 2.22), (0, 0, 1), 0.55), plume=pt((0, 0, 2.5)),
                water_in=seg((1.5, 0.5, 0.3), (0.9, 0.5, 0.3)))


def _pump(P, base):
    if base:
        box((0, 0, 0.05), (1.4, 0.5, 0.1), P["dark"])
        cyl((0.45, 0, 0.35), 0.22, 0.6, P["blue"], axis="y")
        cyl((-0.3, 0, 0.35), 0.17, 0.7, P["green"], axis="x")
        cyl((0.05, 0, 0.35), 0.06, 0.2, P["yellow"], axis="x")
        pipe((0.45, 0, 0.35), (0.45, 0, 0.9), 0.08, P["steel"])
        pipe((0.45, 0, 0.35), (1.0, 0, 0.35), 0.08, P["steel"])
        return dict(wheel=disc((0.45, -0.31, 0.35), (0, -1, 0), 0.15), in_=seg((1.3, 0, 0.35), (0.75, 0, 0.35)),
                    out=seg((0.45, 0, 0.9), (0.45, 0, 1.4)), motor=pt((-0.3, -0.18, 0.35)))
    cyl((0, 0, 0.35), 0.2, 0.4, P["blue"], axis="x")
    cyl((0, 0, 0.62), 0.14, 0.4, P["green"], axis="z")
    pipe((-0.5, 0, 0.35), (0.5, 0, 0.35), 0.07, P["steel"])
    torus((-0.28, 0, 0.35), 0.1, 0.02, P["steel"], "x")
    torus((0.28, 0, 0.35), 0.1, 0.02, P["steel"], "x")
    return dict(in_=seg((-0.9, 0, 0.35), (-0.4, 0, 0.35)),
                out=seg((0.4, 0, 0.35), (0.9, 0, 0.35)), motor=pt((0, -0.15, 0.62)))


@item("pump_base", "plant", "Base-mounted pump", anims=["spin:wheel", "flow:in", "flow:out", "led:motor"])
def pump_base(P): return _pump(P, True)


@item("pump_inline", "plant", "In-line circulator pump", anims=["flow:in", "flow:out", "led:motor"])
def pump_inline(P): return _pump(P, False)


@item("expansion_tank", "plant", "Expansion tank", anims=["level:tank"])
def expansion_tank(P):
    cyl((0, 0, 0.5), 0.3, 0.7, P["red"], verts=48)
    sphere((0, 0, 0.85), 0.3, P["red"], (1, 1, 0.5))
    sphere((0, 0, 0.15), 0.3, P["red"], (1, 1, 0.5))
    return dict(tank=pt((0, 0, 0.5)))


@item("buffer_tank", "plant", "Buffer / storage tank", anims=["level:tank", "glow:tank"])
def buffer_tank(P):
    for a in (0, 2.1, 4.2):
        box((0.5 * math.cos(a), 0.5 * math.sin(a), 0.1), (0.1, 0.1, 0.2), P["dark"])
    cyl((0, 0, 1.0), 0.55, 1.6, P["cream"], verts=64)
    sphere((0, 0, 1.8), 0.55, P["cream"], (1, 1, 0.3))
    sphere((0, 0, 0.2), 0.55, P["cream"], (1, 1, 0.3))
    for z, m in ((1.6, P["red"]), (0.5, P["blue"])):
        pipe((0.5, 0, z), (0.95, 0, z), 0.05, m)
    return dict(tank=pt((0, -0.55, 1.0)), tank_top=pt((0, 0, 1.8)), tank_bot=pt((0, 0, 0.3)))


@item("dhw_tank", "plant", "Domestic hot water heater", anims=["glow:tank"])
def dhw_tank(P):
    cyl((0, 0, 0.8), 0.35, 1.5, P["white"], verts=48)
    sphere((0, 0, 1.55), 0.35, P["white"], (1, 1, 0.3))
    box((0.05, -0.36, 0.5), (0.18, 0.04, 0.2), P["dark"])
    pipe((0.1, 0, 1.7), (0.1, 0, 2.0), 0.03, P["red"])
    pipe((-0.1, 0, 1.7), (-0.1, 0, 2.0), 0.03, P["blue"])
    return dict(tank=pt((0, -0.35, 0.8)))


@item("hx_plate", "plant", "Plate heat exchanger", anims=["flow:hot_in", "flow:hot_out", "flow:cold_in", "flow:cold_out"])
def hx_plate(P):
    box((0, 0, 0.1), (1.3, 0.5, 0.2), P["dark"])
    box((0, 0, 0.7), (1.0, 0.36, 1.0), P["steel"])
    for i in range(14):
        box((0, -0.17 + i * 0.026, 0.7), (0.95, 0.008, 0.95), P["copper"] if i % 2 else P["steel"])
    box((-0.52, 0, 0.7), (0.06, 0.45, 1.1), P["blue"])
    box((0.52, 0, 0.7), (0.06, 0.45, 1.1), P["blue"])
    # connections on the front plate, facing the viewer (they were on the back)
    for x, z, m in ((-0.35, 1.0, P["red"]), (0.35, 1.0, P["red"]), (-0.35, 0.4, P["blue"]), (0.35, 0.4, P["blue"])):
        pipe((x, 0, z), (x, -0.6, z), 0.04, m)
    return dict(hot_in=seg((-0.35, -1.0, 1.0), (-0.35, -0.6, 1.0)), hot_out=seg((-0.35, -0.6, 0.4), (-0.35, -1.0, 0.4)),
                cold_in=seg((0.35, -1.0, 0.4), (0.35, -0.6, 0.4)), cold_out=seg((0.35, -0.6, 1.0), (0.35, -1.0, 1.0)),
                port_hot_in=pt((-0.35, -0.6, 1.0)), port_hot_out=pt((-0.35, -0.6, 0.4)),
                port_cold_in=pt((0.35, -0.6, 0.4)), port_cold_out=pt((0.35, -0.6, 1.0)))


# ---------------------------------------------------------------- COMPONENTS
@item("fan_axial", "component", "Axial fan", floor=False, anims=["spin:fan"])
def fan_axial(P):
    cyl((0, 0, 0), 0.5, 0.5, P["steel"], axis="y", verts=64)
    cyl((0, -0.01, 0), 0.44, 0.52, P["dark"], axis="y", verts=64)
    blades((0, -0.1, 0), 0.43, 7, P["fan"], axis="y")
    return dict(fan=disc((0, -0.16, 0), (0, -1, 0), 0.43))


@item("fan_centrifugal", "component", "Centrifugal (scroll) fan", anims=["spin:wheel", "flow:out"])
def fan_centrifugal(P):
    cyl((0, 0, 0.7), 0.6, 0.55, P["casing"], axis="y", verts=64)
    box((0.6, 0, 1.0), (0.5, 0.55, 0.5), P["casing"])
    cyl((0, -0.3, 0.7), 0.3, 0.06, P["dark"], axis="y")
    blades((0, -0.36, 0.7), 0.28, 10, P["fan"], axis="y")
    cyl((0, 0.55, 0.7), 0.15, 0.5, P["green"], axis="y")
    box((0, 0, 0.05), (1.3, 1.0, 0.1), P["dark"])
    return dict(wheel=disc((0, -0.4, 0.7), (0, -1, 0), 0.28), out=seg((0.85, 0, 1.0), (1.5, 0, 1.0)))


@item("fan_roof", "component", "Roof exhaust fan", anims=["flow:out"])
def fan_roof(P):
    box((0, 0, 0.15), (0.9, 0.9, 0.3), P["dark"])
    cyl((0, 0, 0.5), 0.35, 0.4, P["casing"])
    sphere((0, 0, 0.7), 0.4, P["casing"], (1, 1, 0.5))
    cyl((0, 0, 0.85), 0.18, 0.1, P["steel"])
    return dict(out=seg((0, 0, 0.95), (0, 0, 1.6)))


@item("damper", "component", "Control damper with actuator", floor=False, anims=["led:led"])
def damper(P):
    box((0, 0, 0), (0.9, 0.12, 0.7), P["duct"])
    for i in range(5):
        box((0, -0.04, -0.27 + i * 0.135), (0.8, 0.02, 0.11), P["steel"], rot=(0.5, 0, 0))
    box((0.5, -0.05, 0.0), (0.12, 0.14, 0.2), P["dark"])
    cyl((0.62, -0.05, 0.0), 0.02, 0.1, P["steel"], axis="x")
    return dict(blades=pt((0, -0.06, 0)), led=pt((0.5, -0.13, 0)))


@item("valve_2way", "component", "2-way control valve with actuator", anims=["glow:body", "led:led"])
def valve_2way(P):
    pipe((-0.5, 0, 0.2), (0.5, 0, 0.2), 0.06, P["steel"])
    sphere((0, 0, 0.2), 0.15, P["blue"])
    cyl((0, 0, 0.42), 0.04, 0.3, P["steel"])
    box((0, 0, 0.62), (0.16, 0.16, 0.2), P["dark"])
    cyl((0, 0, 0.76), 0.06, 0.06, P["screen"])
    return dict(body=pt((0, 0, 0.2)), led=pt((0, 0, 0.8)), in_=seg((-0.8, 0, 0.2), (-0.2, 0, 0.2)), out=seg((0.2, 0, 0.2), (0.8, 0, 0.2)))


@item("valve_3way", "component", "3-way mixing valve with actuator", anims=["glow:body"])
def valve_3way(P):
    pipe((-0.5, 0, 0.2), (0.5, 0, 0.2), 0.06, P["steel"])
    pipe((0, 0, 0.2), (0, 0, -0.3), 0.06, P["steel"])
    sphere((0, 0, 0.2), 0.16, P["blue"])
    cyl((0, 0, 0.42), 0.04, 0.3, P["steel"])
    box((0, 0, 0.62), (0.16, 0.16, 0.2), P["dark"])
    return dict(body=pt((0, 0, 0.2)), a=seg((-0.8, 0, 0.2), (-0.2, 0, 0.2)), b=seg((0.2, 0, 0.2), (0.8, 0, 0.2)),
                ab=seg((0, 0, -0.1), (0, 0, -0.6)))


@item("coil", "component", "Heating / cooling coil", floor=False, anims=["glow:coil"])
def coil(P):
    box((0, 0, 0), (0.9, 0.18, 0.7), P["steel"])
    for i in range(24):
        box((-0.42 + i * 0.036, -0.1, 0), (0.012, 0.01, 0.62), P["copper"])
    pipe((-0.5, 0.05, -0.2), (-0.5, 0.05, 0.2), 0.04, P["copper"])
    pipe((0.5, 0.05, -0.2), (0.5, 0.05, 0.2), 0.04, P["copper"])
    return dict(coil=pt((0, -0.1, 0)))


@item("filter", "component", "Pleated filter bank", floor=False, anims=["glow:media"])
def filter_(P):
    box((0, 0, 0), (0.9, 0.2, 0.7), P["steel"])
    for i in range(14):
        box((-0.4 + i * 0.062, -0.1, 0), (0.03, 0.02, 0.62), P["white"])
    return dict(media=pt((0, -0.12, 0)))


@item("sensor_temp", "component", "Duct temperature sensor", floor=False, anims=["led:led"])
def sensor_temp(P):
    box((0, 0, 0.1), (0.2, 0.1, 0.14), P["white"])
    cyl((0, 0, -0.22), 0.012, 0.6, P["steel"])
    box((0, -0.051, 0.1), (0.05, 0.005, 0.03), P["screen"])
    return dict(led=pt((0, -0.06, 0.1)))


@item("sensor_pressure", "component", "Differential pressure sensor", floor=False, anims=["led:led"])
def sensor_pressure(P):
    box((0, 0, 0), (0.2, 0.08, 0.16), P["white"])
    pipe((-0.05, 0.04, -0.08), (-0.05, 0.3, -0.2), 0.012, P["dark"])
    pipe((0.05, 0.04, -0.08), (0.05, 0.3, -0.2), 0.012, P["dark"])
    box((0, -0.041, 0.02), (0.07, 0.005, 0.04), P["screen"])
    return dict(led=pt((0, -0.05, 0.02)))


@item("thermostat", "component", "Wall thermostat / room sensor", floor=False, anims=["led:led"])
def thermostat(P):
    box((0, 0, 0), (0.18, 0.04, 0.12), P["white"])
    box((0, -0.021, 0.015), (0.1, 0.005, 0.06), P["screen"])
    return dict(led=pt((0, -0.03, 0.015)))


@item("vfd", "component", "Variable frequency drive", anims=["led:led"])
def vfd(P):
    box((0, 0, 0.5), (0.5, 0.3, 1.0), P["casing"])
    box((0, -0.151, 0.8), (0.3, 0.01, 0.2), P["dark"])
    box((0, -0.157, 0.8), (0.22, 0.005, 0.07), P["screen"])
    for i in range(3):
        cyl((-0.12 + i * 0.12, -0.16, 0.6), 0.03, 0.02, P["green"] if i != 1 else P["red"], axis="y")
    return dict(led=pt((0, -0.16, 0.8)))


# ---------------------------------------------------------------- ELECTRICAL
@item("panel", "electrical", "Electrical distribution panel", anims=["led:led"])
def panel(P):
    box((0, 0, 0.9), (0.8, 0.3, 1.8), P["casing"])
    box((-0.2, -0.152, 0.95), (0.34, 0.01, 1.6), P["inner"])
    box((0.2, -0.152, 0.95), (0.34, 0.01, 1.6), P["inner"])
    cyl((-0.02, -0.16, 0.9), 0.025, 0.02, P["yellow"], axis="y")
    cyl((0.02, -0.16, 0.9), 0.025, 0.02, P["yellow"], axis="y")
    cyl((0.0, -0.16, 1.5), 0.03, 0.02, P["green"], axis="y")
    return dict(led=pt((0, -0.17, 1.5)))


@item("transformer", "electrical", "Dry-type transformer", anims=["led:led", "glow:core"])
def transformer(P):
    box((0, 0, 0.1), (0.9, 0.7, 0.2), P["dark"])
    box((0, 0, 0.65), (0.8, 0.6, 0.9), P["green"])
    for i in range(8):
        box((-0.35 + i * 0.1, -0.31, 0.65), (0.04, 0.02, 0.8), P["dark"])
    for x in (-0.25, 0, 0.25):
        cyl((x, 0, 1.15), 0.05, 0.12, P["steel"])
    return dict(core=pt((0, -0.32, 0.65)), led=pt((0.3, -0.31, 0.95)))


@item("generator", "electrical", "Standby generator", anims=["smoke:stack", "led:led"])
def generator(P):
    box((0, 0, 0.1), (2.4, 0.95, 0.2), P["dark"])
    box((0, 0, 0.75), (2.2, 0.9, 1.1), P["yellow"])
    for i in range(6):
        box((-0.8 + i * 0.3, -0.455, 0.5), (0.2, 0.01, 0.3), P["dark"])
    cyl((0.9, 0.2, 1.7), 0.08, 0.9, P["steel"])
    box((-0.85, -0.455, 1.0), (0.3, 0.01, 0.22), P["screen"])
    return dict(stack=pt((0.9, 0.2, 2.2)), led=pt((-0.85, -0.47, 1.0)))


@item("meter", "electrical", "Energy meter", floor=False, anims=["led:led"])
def meter(P):
    box((0, 0, 0), (0.3, 0.12, 0.4), P["white"])
    box((0, -0.061, 0.08), (0.2, 0.005, 0.1), P["screen"])
    cyl((0, -0.07, -0.1), 0.06, 0.02, P["dark"], axis="y")
    return dict(led=pt((0, -0.07, 0.08)))
