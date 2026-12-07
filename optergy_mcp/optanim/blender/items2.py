"""Batch 2: more equipment and variants. Same conventions as items.py."""
import math
from core import *
from items import item, REG


# ================================================================= AIR: variants and more
@item("vav_cooling", "air", "VAV box, cooling only", floor=False, anims=["flow:in", "flow:out", "led:led"])
def vav_cooling(P):
    box((0, 0, 0), (1.0, 0.5, 0.4), P["casing"])
    cyl((-0.85, 0, 0), 0.17, 0.7, P["duct"], axis="x")
    for i in (-0.9, -0.8):
        torus((i, 0, 0), 0.17, 0.012, P["steel"], "x")
    box((1.0, 0, 0), (0.5, 0.4, 0.3), P["duct"])
    box((0.0, -0.3, 0.05), (0.28, 0.12, 0.22), P["white"])
    box((0.0, -0.37, 0.07), (0.1, 0.01, 0.06), P["screen"])
    return dict(in_=seg((-1.5, 0, 0), (-0.7, 0, 0)), out=seg((1.3, 0, 0), (2.0, 0, 0)), led=pt((0, -0.38, 0.07)))


@item("vav_fan_series", "air", "Series fan-powered VAV box", floor=False, anims=["spin:fan", "flow:in", "flow:out", "glow:coil", "led:led"])
def vav_fan_series(P):
    box((0, 0, 0), (1.3, 0.7, 0.45), P["casing"])
    cyl((-1.05, 0, 0), 0.18, 0.7, P["duct"], axis="x")
    box((0.2, -0.36, 0), (0.45, 0.02, 0.3), P["dark"])
    cyl((0.2, -0.38, 0), 0.14, 0.02, P["steel"], axis="y")
    blades((0.2, -0.39, 0), 0.13, 5, P["fan"], axis="y")
    box((1.0, 0, 0), (0.4, 0.5, 0.35), P["red"])
    box((1.5, 0, 0), (0.6, 0.5, 0.35), P["duct"])
    box((-0.4, -0.38, 0.05), (0.26, 0.06, 0.2), P["white"])
    box((-0.4, -0.415, 0.07), (0.1, 0.01, 0.06), P["screen"])
    return dict(in_=seg((-1.7, 0, 0), (-0.9, 0, 0)), out=seg((1.8, 0, 0), (2.5, 0, 0)), fan=disc((0.2, -0.4, 0), (0, -1, 0), 0.13),
                coil=pt((1.0, -0.26, 0)), led=pt((-0.4, -0.42, 0.07)))


@item("ahu_vertical", "air", "Vertical air handler / furnace-style", anims=["spin:fan", "glow:coil"])
def ahu_vertical(P):
    box((0, 0, 0.9), (0.8, 0.7, 1.8), P["casing"])
    box((0, -0.36, 1.15), (0.6, 0.02, 0.4), P["dark"])
    cyl((0, -0.37, 1.15), 0.17, 0.02, P["steel"], axis="y")
    blades((0, -0.38, 1.15), 0.16, 8, P["fan"], axis="y")
    box((0, -0.36, 0.55), (0.6, 0.02, 0.4), P["red"])
    box((0, 0, 1.95), (0.6, 0.6, 0.3), P["duct"])
    return dict(fan=disc((0, -0.39, 1.15), (0, -1, 0), 0.16), coil=pt((0, -0.38, 0.55)))


@item("ahu_return_fan", "air", "AHU with return fan section", anims=["spin:fan", "spin:rfan", "glow:coil_h", "glow:coil_c"])
def ahu_return_fan(P):
    D, H = 1.5, 1.4
    secs = [("rfan", 1.3), ("mix", 0.9), ("filter", 0.7), ("heat", 0.6), ("cool", 0.8), ("fan", 1.3)]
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
        if n in ("fan", "rfan"):
            cyl((cx, -D / 2 - 0.05, H / 2), 0.5, 0.05, P["dark"], axis="y")
            blades((cx, -D / 2 - 0.09, H / 2), 0.45, 9, P["fan"], axis="y")
        if n == "heat":
            box((cx, -D / 2 - 0.04, H / 2), (b - a - 0.2, 0.06, H - 0.3), P["red"])
        if n == "cool":
            box((cx, -D / 2 - 0.04, H / 2), (b - a - 0.2, 0.06, H - 0.3), P["blue"])
        if n == "filter":
            for i in range(5):
                box((cx, -D / 2 - 0.03, 0.2 + i * 0.25), (b - a - 0.15, 0.04, 0.05), P["white"])
        if n == "mix":
            for i in range(5):
                box((cx, -D / 2 - 0.04, 0.2 + i * 0.22), (b - a - 0.15, 0.05, 0.12), P["steel"], rot=(0.5, 0, 0))
        box((b, 0, H / 2), (0.04, D + 0.02, H + 0.02), P["steel"])
    box((L / 2, 0, H + 0.03), (L + 0.06, D + 0.06, 0.06), P["steel"])
    box((L / 2, 0, -0.04), (L + 0.06, D + 0.06, 0.08), P["dark"])
    box((L + 0.4, 0.2, H * 0.6), (0.8, 0.8, 0.6), P["duct"])
    box((xs["mix"][0] + 0.45, 0.2, H + 0.5), (0.7, 0.7, 0.5), P["duct"])
    f = lambda n: (xs[n][0] + xs[n][1]) / 2
    return dict(fan=disc((f("fan"), -D / 2 - 0.12, H / 2), (0, -1, 0), 0.45), rfan=disc((f("rfan"), -D / 2 - 0.12, H / 2), (0, -1, 0), 0.45),
                coil_h=pt((f("heat"), -D / 2 - 0.07, H / 2)), coil_c=pt((f("cool"), -D / 2 - 0.07, H / 2)),
                sa_out=seg((L + 0.05, 0.2, H * 0.6), (L + 0.85, 0.2, H * 0.6)))


@item("doas", "air", "Dedicated outdoor air unit (DOAS)", anims=["spin:fan", "flow:oa_in", "flow:sa_out", "glow:coil_c"])
def doas(P):
    box((0, 0, 0.65), (3.0, 1.2, 1.1), P["white"])
    box((0, 0, 0.05), (3.0, 1.2, 0.1), P["dark"])
    box((-0.7, -0.61, 0.65), (0.8, 0.02, 0.9), P["inner"])
    box((0.3, -0.61, 0.65), (0.7, 0.02, 0.9), P["blue"])
    cyl((1.1, -0.62, 0.65), 0.38, 0.03, P["dark"], axis="y")
    blades((1.1, -0.65, 0.65), 0.34, 8, P["fan"], axis="y")
    cyl((-1.7, 0.2, 0.7), 0.3, 0.5, P["duct"], axis="x")
    cyl((1.75, 0.2, 0.7), 0.3, 0.5, P["duct"], axis="x")
    return dict(fan=disc((1.1, -0.67, 0.65), (0, -1, 0), 0.34), coil_c=pt((0.3, -0.63, 0.65)),
                oa_in=seg((-2.3, 0.2, 0.7), (-1.5, 0.2, 0.7)), sa_out=seg((2.0, 0.2, 0.7), (2.8, 0.2, 0.7)))


@item("makeup_air", "air", "Gas-fired makeup air unit (roof)", anims=["spin:fan", "glow:burner", "flow:sa_out"])
def makeup_air(P):
    box((0, 0, 0.15), (2.4, 1.0, 0.3), P["dark"])
    box((0, 0, 0.85), (2.6, 1.1, 1.1), P["casing"])
    box((-0.9, -0.56, 0.85), (0.7, 0.02, 0.9), P["inner"])
    for i in range(7):
        box((-0.9, -0.575, 0.5 + i * 0.1), (0.65, 0.01, 0.05), P["steel"])
    box((0.2, -0.56, 0.85), (0.6, 0.02, 0.7), P["orange"])
    cyl((1.0, -0.57, 0.85), 0.32, 0.02, P["dark"], axis="y")
    blades((1.0, -0.59, 0.85), 0.28, 6, P["fan"], axis="y")
    cyl((0.4, 0.3, 1.7), 0.1, 0.5, P["steel"])
    box((1.5, 0.0, 0.7), (0.5, 0.7, 0.6), P["duct"])
    return dict(fan=disc((1.0, -0.6, 0.85), (0, -1, 0), 0.28), burner=pt((0.2, -0.58, 0.85)), sa_out=seg((1.75, 0, 0.7), (2.4, 0, 0.7)))


@item("unit_heater", "air", "Hot water unit heater", floor=False, anims=["spin:fan", "glow:coil", "flow:air"])
def unit_heater(P):
    box((0, 0, 0), (0.8, 0.45, 0.6), P["casing"])
    cyl((0, -0.24, 0), 0.25, 0.03, P["dark"], axis="y")
    blades((0, -0.26, 0), 0.22, 5, P["fan"], axis="y")
    box((0, 0, -0.34), (0.7, 0.4, 0.08), P["red"])
    pipe((0.3, 0.1, 0.3), (0.3, 0.1, 0.8), 0.025, P["red"])
    pipe((0.4, 0.1, 0.3), (0.4, 0.1, 0.8), 0.025, P["blue"])
    return dict(fan=disc((0, -0.28, 0), (0, -1, 0), 0.22), coil=pt((0, -0.2, -0.34)), air=seg((0, -0.3, -0.4), (0.1, -0.7, -0.7)))


@item("radiant_panel", "air", "Radiant ceiling / wall panel", floor=False, anims=["glow:panel"])
def radiant_panel(P):
    box((0, 0, 0), (1.4, 0.04, 0.8), P["white"])
    for i in range(6):
        box((0, -0.025, -0.3 + i * 0.12), (1.3, 0.008, 0.02), P["copper"])
    return dict(panel=pt((0, -0.03, 0)))


@item("chilled_beam", "air", "Active chilled beam", floor=False, anims=["glow:coil", "flow:air"])
def chilled_beam(P):
    box((0, 0, 0), (1.8, 0.35, 0.18), P["white"])
    for i in range(12):
        box((-0.8 + i * 0.145, 0, -0.1), (0.1, 0.3, 0.01), P["steel"])
    box((0, 0, -0.095), (1.6, 0.2, 0.01), P["blue"])
    return dict(coil=pt((0, 0, -0.1)), air=seg((0, 0.1, -0.12), (0.2, 0.1, -0.55)))


@item("crac", "air", "Computer room air conditioner (CRAC/CRAH)", anims=["spin:fan", "led:led", "glow:coil"])
def crac(P):
    box((0, 0, 0.9), (1.4, 0.8, 1.8), P["white"])
    box((0, -0.41, 1.3), (1.2, 0.01, 0.8), P["inner"])
    box((0.4, -0.415, 0.5), (0.3, 0.01, 0.2), P["screen"])
    box((-0.2, -0.415, 0.5), (0.6, 0.01, 0.2), P["blue"])
    cyl((-0.2, -0.42, 1.3), 0.22, 0.02, P["dark"], axis="y")
    blades((-0.2, -0.43, 1.3), 0.2, 6, P["fan"], axis="y")
    return dict(fan=disc((-0.2, -0.44, 1.3), (0, -1, 0), 0.2), led=pt((0.4, -0.42, 0.5)), coil=pt((-0.2, -0.42, 0.5)))


@item("ptac", "air", "PTAC / through-wall unit", floor=False, anims=["spin:fan", "led:led"])
def ptac(P):
    box((0, 0, 0), (1.0, 0.45, 0.4), P["white"])
    box((-0.1, -0.23, -0.02), (0.6, 0.01, 0.2), P["dark"])
    cyl((-0.3, -0.235, -0.02), 0.08, 0.01, P["steel"], axis="y")
    blades((-0.3, -0.24, -0.02), 0.07, 5, P["fan"], axis="y")
    box((0.35, -0.23, 0.05), (0.15, 0.01, 0.08), P["screen"])
    return dict(fan=disc((-0.3, -0.245, -0.02), (0, -1, 0), 0.07), led=pt((0.35, -0.24, 0.05)))


@item("vrf_outdoor", "air", "VRF outdoor unit (multi-fan)", anims=["spin:fan1", "spin:fan2"])
def vrf_outdoor(P):
    box((0, 0, 0.8), (1.9, 0.8, 1.6), P["casing"])
    for x, nm in ((-0.45, "f1"), (0.45, "f2")):
        cyl((x, 0, 1.62), 0.38, 0.03, P["dark"])
        torus((x, 0, 1.62), 0.38, 0.015, P["steel"])
        blades((x, 0, 1.65), 0.34, 4, P["fan"], axis="z", w=0.5)
    for i in range(10):
        box((0, -0.41, 0.2 + i * 0.13), (1.7, 0.01, 0.07), P["dark"])
    pipe((0.8, 0, 0.3), (1.3, 0, 0.3), 0.04, P["copper"])
    return dict(fan1=disc((-0.45, 0, 1.68), (0, 0, 1), 0.34), fan2=disc((0.45, 0, 1.68), (0, 0, 1), 0.34))


@item("vrf_cassette", "air", "Ceiling cassette indoor unit", floor=False, anims=["spin:fan", "flow:air", "led:led"])
def vrf_cassette(P):
    box((0, 0, 0), (0.9, 0.9, 0.04), P["white"])
    box((0, 0, -0.03), (0.7, 0.7, 0.03), P["casing"])
    box((0, 0, -0.05), (0.3, 0.3, 0.02), P["dark"])
    box((0.35, -0.35, -0.03), (0.06, 0.06, 0.01), P["screen"])
    return dict(fan=disc((0, 0, -0.065), (0, 0, -1), 0.14), air=seg((0, 0, -0.08), (0, 0, -0.6)), led=pt((0.35, -0.35, -0.04)))


@item("exhaust_fan_inline", "air", "In-line duct fan", floor=False, anims=["flow:in", "flow:out", "led:led"])
def exhaust_fan_inline(P):
    cyl((0, 0, 0), 0.28, 0.8, P["casing"], axis="x")
    cyl((-0.7, 0, 0), 0.2, 0.6, P["duct"], axis="x")
    cyl((0.7, 0, 0), 0.2, 0.6, P["duct"], axis="x")
    box((0, 0, 0.35), (0.25, 0.25, 0.15), P["dark"])
    box((0, -0.13, 0.35), (0.06, 0.01, 0.03), P["screen"])
    return dict(in_=seg((-1.3, 0, 0), (-0.9, 0, 0)), out=seg((0.9, 0, 0), (1.3, 0, 0)), led=pt((0, -0.135, 0.35)))


@item("humidifier", "air", "Steam humidifier", anims=["vapor:plume", "led:led"])
def humidifier(P):
    box((0, 0, 0.5), (0.7, 0.4, 1.0), P["white"])
    box((0, -0.21, 0.8), (0.3, 0.01, 0.15), P["screen"])
    cyl((0.2, 0.0, 1.15), 0.04, 0.3, P["steel"])
    return dict(plume=pt((0.2, 0, 1.3)), led=pt((0, -0.22, 0.8)))


@item("dehumidifier", "air", "Dehumidifier", anims=["spin:fan", "led:led"])
def dehumidifier(P):
    box((0, 0, 0.45), (0.8, 0.5, 0.9), P["casing"])
    cyl((0, -0.26, 0.55), 0.22, 0.02, P["dark"], axis="y")
    blades((0, -0.27, 0.55), 0.2, 5, P["fan"], axis="y")
    box((0, -0.26, 0.15), (0.2, 0.01, 0.08), P["screen"])
    return dict(fan=disc((0, -0.28, 0.55), (0, -1, 0), 0.2), led=pt((0, -0.27, 0.15)))


@item("louver", "air", "Intake / exhaust louver", floor=False, anims=["flow:air"])
def louver(P):
    box((0, 0, 0), (1.0, 0.1, 0.8), P["steel"])
    for i in range(8):
        box((0, -0.06, -0.33 + i * 0.095), (0.9, 0.05, 0.035), P["dark"], rot=(0.5, 0, 0))
    return dict(air=seg((0, -0.4, 0), (0, 0.5, 0)))


@item("fire_damper", "air", "Fire / smoke damper", floor=False, anims=["led:led"])
def fire_damper(P):
    box((0, 0, 0), (0.9, 0.14, 0.7), P["duct"])
    for i in range(5):
        box((0, -0.05, -0.27 + i * 0.135), (0.8, 0.02, 0.11), P["steel"], rot=(0.5, 0, 0))
    box((0.5, -0.06, 0.0), (0.12, 0.14, 0.2), P["red"])
    box((0.5, -0.135, 0.0), (0.04, 0.01, 0.04), P["screen"])
    return dict(led=pt((0.5, -0.14, 0)))


@item("duct_smoke_detector", "air", "Duct smoke detector", floor=False, anims=["led:alarm"])
def duct_smoke_detector(P):
    box((0, 0, 0.1), (0.28, 0.12, 0.2), P["white"])
    box((0, -0.061, 0.14), (0.04, 0.005, 0.04), P["red"])
    cyl((0, 0, -0.2), 0.02, 0.6, P["steel"])
    return dict(alarm=pt((0, -0.07, 0.14)))


# ================================================================= PLANT: more
@item("boiler_condensing", "plant", "Condensing boiler (wall-hung)", floor=False, anims=["glow:burner", "flow:supply", "flow:return", "led:led"])
def boiler_condensing(P):
    box((0, 0, 0), (0.55, 0.35, 0.8), P["white"])
    box((0, -0.18, 0.2), (0.3, 0.01, 0.15), P["screen"])
    cyl((0, -0.19, -0.15), 0.07, 0.01, P["orange"], axis="y")
    cyl((0.15, 0.0, 0.55), 0.06, 0.45, P["white"])
    for i, (x, m) in enumerate(((-0.15, P["red"]), (-0.05, P["blue"]))):
        pipe((x, 0, -0.4), (x, 0, -0.75), 0.03, m)
    return dict(burner=pt((0, -0.2, -0.15)), led=pt((0, -0.19, 0.2)), supply=seg((-0.15, 0, -0.75), (-0.15, 0, -1.0)),
                return_=seg((-0.05, 0, -1.0), (-0.05, 0, -0.75)))


@item("boiler_firetube", "plant", "Firetube boiler (horizontal)", anims=["glow:burner", "smoke:stack", "flow:supply", "flow:return", "led:led"])
def boiler_firetube(P):
    box((0, 0, 0.1), (2.6, 1.0, 0.2), P["dark"])
    cyl((0, 0, 0.75), 0.6, 2.2, P["red"], axis="x", verts=64)
    cyl((-1.2, 0, 0.75), 0.55, 0.2, P["steel"], axis="x")
    box((-1.5, 0, 0.75), (0.5, 0.5, 0.5), P["casing"])
    cyl((-1.12, 0, 0.75), 0.15, 0.05, P["orange"], axis="x")
    cyl((1.0, 0, 1.9), 0.14, 1.1, P["steel"])
    box((-1.5, -0.3, 1.05), (0.25, 0.01, 0.2), P["screen"])
    pipe((0.3, 0, 1.35), (0.3, 0, 1.8), 0.08, P["red"])
    pipe((0.3, -0.5, 0.4), (0.3, -0.95, 0.4), 0.08, P["blue"])   # return on the front (was behind the shell)
    return dict(burner=pt((-1.0, 0, 0.75)), stack=pt((1.0, 0, 2.5)), led=pt((-1.5, -0.31, 1.05)),
                supply=seg((0.3, 0, 1.8), (0.3, 0, 2.2)), return_=seg((0.3, -1.3, 0.4), (0.3, -0.95, 0.4)))


@item("chiller_air", "plant", "Air-cooled chiller", anims=["spin:fan1", "spin:fan2", "spin:fan3", "flow:chw_in", "flow:chw_out", "led:panel"])
def chiller_air(P):
    box((0, 0, 0.9), (3.2, 1.3, 1.5), P["casing"])
    box((0, 0, 0.1), (3.3, 1.4, 0.2), P["dark"])
    for i, x in enumerate((-1.0, 0, 1.0)):
        cyl((x, 0, 1.68), 0.46, 0.03, P["dark"])
        torus((x, 0, 1.69), 0.46, 0.02, P["steel"])
        blades((x, 0, 1.72), 0.42, 5, P["fan"], axis="z")
    for i in range(10):
        box((0, -0.66, 0.3 + i * 0.12), (3.0, 0.01, 0.06), P["dark"])
    box((1.5, -0.7, 0.9), (0.02, 0.4, 0.5), P["inner"])
    box((1.5, -0.9, 1.1), (0.02, 0.12, 0.1), P["screen"])
    # chilled water on the right-hand end, facing the viewer (was on the back)
    pipe((1.55, 0.2, 0.35), (2.0, 0.2, 0.35), 0.08, P["blue"])
    pipe((1.55, 0.2, 0.75), (2.0, 0.2, 0.75), 0.08, P["blue"])
    return dict(fan1=disc((-1.0, 0, 1.76), (0, 0, 1), 0.42), fan2=disc((0, 0, 1.76), (0, 0, 1), 0.42), fan3=disc((1.0, 0, 1.76), (0, 0, 1), 0.42),
                chw_in=seg((2.4, 0.2, 0.35), (2.0, 0.2, 0.35)), chw_out=seg((2.0, 0.2, 0.75), (2.4, 0.2, 0.75)), panel=pt((1.5, -0.92, 1.1)))


@item("dry_cooler", "plant", "Dry cooler / fluid cooler", anims=["spin:fan1", "spin:fan2", "flow:in", "flow:out"])
def dry_cooler(P):
    box((0, 0, 0.8), (2.2, 0.9, 0.3), P["steel"])
    for i in range(14):
        box((-1.0 + i * 0.155, 0, 0.8), (0.04, 0.8, 0.28), P["copper"] if i % 2 else P["steel"])
    box((0, 0, 0.3), (2.2, 0.9, 0.05), P["dark"])
    for x in (-1.05, 1.05):
        box((x, 0, 0.3), (0.08, 0.08, 0.6), P["dark"])
    for x in (-0.55, 0.55):
        cyl((x, 0, 1.0), 0.42, 0.03, P["dark"])
        torus((x, 0, 1.01), 0.42, 0.02, P["steel"])
        blades((x, 0, 1.04), 0.38, 5, P["fan"], axis="z")
    pipe((-1.1, 0.3, 0.8), (-1.5, 0.3, 0.8), 0.06, P["red"])
    pipe((-1.1, -0.3, 0.8), (-1.5, -0.3, 0.8), 0.06, P["blue"])
    return dict(fan1=disc((-0.55, 0, 1.08), (0, 0, 1), 0.38), fan2=disc((0.55, 0, 1.08), (0, 0, 1), 0.38),
                in_=seg((-1.9, 0.3, 0.8), (-1.2, 0.3, 0.8)), out=seg((-1.2, -0.3, 0.8), (-1.9, -0.3, 0.8)))


@item("pump_duplex", "plant", "Duplex pump set (lead/standby)", anims=["spin:wheel1", "spin:wheel2", "led:motor1", "led:motor2"])
def pump_duplex(P):
    box((0, 0, 0.05), (1.6, 1.3, 0.1), P["dark"])
    for y in (-0.35, 0.35):
        cyl((0.3, y, 0.35), 0.2, 0.3, P["blue"], axis="y")
        cyl((-0.25, y, 0.35), 0.15, 0.6, P["green"], axis="x")
        pipe((0.3, y, 0.35), (0.3, y, 0.8), 0.07, P["steel"])
    pipe((0.3, -0.35, 0.8), (0.3, 0.35, 0.8), 0.09, P["steel"])
    pipe((0.3, 0, 0.8), (0.3, 0, 1.2), 0.09, P["steel"])
    return dict(wheel1=disc((0.3, -0.52, 0.35), (0, -1, 0), 0.13), wheel2=disc((0.3, 0.2, 0.35), (0, -1, 0), 0.13),
                motor1=pt((-0.25, -0.5, 0.35)), motor2=pt((-0.25, 0.2, 0.35)))


@item("air_separator", "plant", "Air separator", floor=False, anims=["flow:in", "flow:out"])
def air_separator(P):
    cyl((0, 0, 0), 0.22, 0.7, P["steel"])
    sphere((0, 0, 0.35), 0.22, P["steel"], (1, 1, 0.4))
    sphere((0, 0, -0.35), 0.22, P["steel"], (1, 1, 0.4))
    pipe((-0.6, 0, -0.05), (0, 0, -0.05), 0.06, P["steel"])
    pipe((0, 0, -0.05), (0.6, 0, -0.05), 0.06, P["steel"])
    cyl((0, 0, 0.55), 0.04, 0.1, P["copper"])
    return dict(in_=seg((-1.0, 0, -0.05), (-0.6, 0, -0.05)), out=seg((0.6, 0, -0.05), (1.0, 0, -0.05)))


@item("strainer", "plant", "Y-strainer", floor=False, anims=["flow:in", "flow:out"])
def strainer(P):
    pipe((-0.5, 0, 0), (0.5, 0, 0), 0.07, P["steel"])
    box((0, 0, 0), (0.3, 0.2, 0.2), P["steel"])
    pipe((0, 0, 0), (0.15, 0.0, -0.3), 0.07, P["steel"])
    cyl((0.15, 0, -0.35), 0.08, 0.05, P["dark"])
    return dict(in_=seg((-0.9, 0, 0), (-0.5, 0, 0)), out=seg((0.5, 0, 0), (0.9, 0, 0)))


@item("flow_meter", "plant", "Flow / BTU meter (inline)", floor=False, anims=["flow:in", "flow:out", "led:led"])
def flow_meter(P):
    pipe((-0.55, 0, 0), (0.55, 0, 0), 0.07, P["steel"])
    cyl((0, 0, 0), 0.12, 0.35, P["steel"], axis="x")
    box((0, 0, 0.3), (0.28, 0.14, 0.2), P["white"])
    box((0, -0.075, 0.32), (0.18, 0.005, 0.07), P["screen"])
    return dict(in_=seg((-0.95, 0, 0), (-0.55, 0, 0)), out=seg((0.55, 0, 0), (0.95, 0, 0)), led=pt((0, -0.08, 0.32)))


@item("butterfly_valve", "component", "Butterfly valve with actuator", anims=["glow:body", "led:led"])
def butterfly_valve(P):
    pipe((-0.5, 0, 0.3), (0.5, 0, 0.3), 0.1, P["steel"])
    cyl((0, 0, 0.3), 0.17, 0.12, P["blue"], axis="x")
    cyl((0, 0, 0.55), 0.03, 0.3, P["steel"])
    box((0, 0, 0.75), (0.2, 0.2, 0.2), P["dark"])
    box((0, -0.101, 0.78), (0.05, 0.005, 0.05), P["screen"])
    return dict(body=pt((0, 0, 0.3)), led=pt((0, -0.11, 0.78)), in_=seg((-0.9, 0, 0.3), (-0.5, 0, 0.3)), out=seg((0.5, 0, 0.3), (0.9, 0, 0.3)))


@item("check_valve", "component", "Check valve", floor=False)
def check_valve(P):
    pipe((-0.45, 0, 0), (0.45, 0, 0), 0.06, P["steel"])
    sphere((0, 0, 0), 0.13, P["copper"])
    return dict(body=pt((0, 0, 0)))


@item("balancing_valve", "component", "Balancing valve", floor=False)
def balancing_valve(P):
    pipe((-0.45, 0, 0), (0.45, 0, 0), 0.06, P["steel"])
    sphere((0, 0, 0), 0.12, P["steel"])
    cyl((0, 0, 0.2), 0.04, 0.2, P["red"])
    cyl((0, 0, 0.32), 0.07, 0.04, P["dark"])
    return dict(body=pt((0, 0, 0)))


@item("prv", "component", "Pressure relief / safety valve", floor=False)
def prv(P):
    pipe((-0.3, 0, 0), (0.3, 0, 0), 0.05, P["steel"])
    cyl((0, 0, 0.2), 0.08, 0.3, P["yellow"])
    cyl((0, 0, 0.4), 0.05, 0.12, P["steel"])
    pipe((0.1, 0, 0.25), (0.35, 0, 0.1), 0.03, P["steel"])
    return dict(body=pt((0, 0, 0.2)))


@item("solar_thermal", "plant", "Solar thermal collector", anims=["glow:panel", "flow:in", "flow:out"])
def solar_thermal(P):
    box((0, 0, 0.3), (1.8, 1.1, 0.12), P["steel"], rot=(0.5, 0, 0))
    box((0, 0, 0.3), (1.7, 1.0, 0.13), P["glass"], rot=(0.5, 0, 0))
    for i in range(7):
        box((-0.75 + i * 0.25, 0, 0.3), (0.02, 1.0, 0.14), P["dark"], rot=(0.5, 0, 0))
    for x in (-0.7, 0.7):
        box((x, 0.3, 0.1), (0.08, 0.08, 0.3), P["steel"])
    return dict(panel=pt((0, 0, 0.35)), in_=seg((-1.3, 0.1, 0.2), (-0.9, 0.1, 0.25)), out=seg((0.9, 0.1, 0.25), (1.3, 0.1, 0.2)))


@item("ice_tank", "plant", "Ice thermal storage tank", anims=["level:tank", "glow:tank"])
def ice_tank(P):
    box((0, 0, 0.6), (1.5, 1.5, 1.2), P["white"])
    box((0, 0, 1.23), (1.4, 1.4, 0.04), P["steel"])
    for x in (-0.3, 0.3):
        cyl((x, 0, 1.3), 0.08, 0.1, P["dark"])
    pipe((0.75, 0.3, 0.4), (1.3, 0.3, 0.4), 0.06, P["blue"])
    return dict(tank=pt((0, -0.76, 0.6)))


@item("water_softener", "plant", "Water softener / treatment", anims=["led:led"])
def water_softener(P):
    cyl((-0.25, 0, 0.55), 0.22, 1.0, P["blue"])
    sphere((-0.25, 0, 1.05), 0.22, P["blue"], (1, 1, 0.4))
    box((0.35, 0, 0.3), (0.4, 0.4, 0.6), P["dark"])
    box((-0.25, -0.23, 1.0), (0.12, 0.01, 0.08), P["screen"])
    return dict(led=pt((-0.25, -0.24, 1.0)))


# ================================================================= COMPONENTS: sensors/controls
@item("sensor_humidity", "component", "Humidity / RH sensor", floor=False, anims=["led:led"])
def sensor_humidity(P):
    box((0, 0, 0), (0.16, 0.04, 0.12), P["white"])
    for i in range(3):
        box((0, -0.021, -0.03 + i * 0.03), (0.1, 0.004, 0.012), P["steel"])
    box((0.05, -0.021, 0.04), (0.02, 0.004, 0.02), P["screen"])
    return dict(led=pt((0.05, -0.025, 0.04)))


@item("sensor_co2", "component", "CO2 sensor", floor=False, anims=["led:led"])
def sensor_co2(P):
    box((0, 0, 0), (0.16, 0.04, 0.12), P["white"])
    box((0, -0.021, 0.015), (0.08, 0.005, 0.045), P["screen"])
    return dict(led=pt((0, -0.026, 0.015)))


@item("sensor_occupancy", "component", "Occupancy sensor", floor=False, anims=["led:led"])
def sensor_occupancy(P):
    cyl((0, 0, 0), 0.1, 0.03, P["white"])
    sphere((0, 0, -0.02), 0.055, P["cream"], (1, 1, 0.6))
    return dict(led=pt((0.07, 0, -0.01)))


@item("sensor_oat", "component", "Outdoor air temperature sensor (shielded)", floor=False, anims=["led:led"])
def sensor_oat(P):
    for i in range(4):
        cyl((0, 0, 0.1 - i * 0.05), 0.07 - i * 0.004, 0.025, P["white"])
    cyl((0, 0, 0.18), 0.015, 0.1, P["steel"])
    return dict(led=pt((0, -0.07, 0.0)))


@item("sensor_airflow", "component", "Airflow measuring station", floor=False, anims=["led:led"])
def sensor_airflow(P):
    box((0, 0, 0), (0.9, 0.2, 0.7), P["duct"])
    for i in range(3):
        box((0, -0.11, -0.2 + i * 0.2), (0.8, 0.02, 0.04), P["steel"])
    box((0.55, -0.05, 0.0), (0.14, 0.1, 0.18), P["white"])
    box((0.55, -0.101, 0.02), (0.07, 0.005, 0.04), P["screen"])
    return dict(led=pt((0.55, -0.105, 0.02)))


@item("sensor_pitot", "component", "Static pressure probe (duct)", floor=False)
def sensor_pitot(P):
    box((0, 0, 0.12), (0.16, 0.08, 0.14), P["white"])
    cyl((0, 0, -0.12), 0.012, 0.4, P["steel"])
    cyl((0, 0, -0.32), 0.02, 0.04, P["dark"])
    return dict(led=pt((0, -0.045, 0.12)))


@item("sensor_well", "component", "Water temperature sensor (thermowell)", floor=False, anims=["led:led"])
def sensor_well(P):
    pipe((-0.4, 0, 0), (0.4, 0, 0), 0.06, P["steel"])
    cyl((0, 0, 0.15), 0.03, 0.2, P["steel"])
    box((0, 0, 0.3), (0.12, 0.08, 0.1), P["white"])
    box((0, -0.041, 0.31), (0.04, 0.005, 0.03), P["screen"])
    return dict(led=pt((0, -0.045, 0.31)))


@item("freezestat", "component", "Freezestat", floor=False, anims=["led:alarm"])
def freezestat(P):
    box((0, 0, 0.1), (0.2, 0.1, 0.16), P["blue"])
    box((0, -0.051, 0.12), (0.04, 0.005, 0.04), P["red"])
    for i in range(6):
        torus((0, 0, -0.02 - i * 0.04), 0.02, 0.004, P["copper"])
    return dict(alarm=pt((0, -0.056, 0.12)))


@item("current_switch", "component", "Current switch / status sensor", floor=False, anims=["led:led"])
def current_switch(P):
    box((0, 0, 0), (0.14, 0.08, 0.1), P["dark"])
    torus((0, 0, 0.05), 0.04, 0.012, P["dark"], "y")
    box((0.04, -0.041, 0.0), (0.02, 0.005, 0.02), P["screen"])
    return dict(led=pt((0.04, -0.046, 0.0)))


@item("controller", "component", "DDC controller enclosure", floor=False, anims=["led:led"])
def controller(P):
    box((0, 0, 0), (0.5, 0.12, 0.4), P["casing"])
    box((0, -0.065, 0.05), (0.42, 0.01, 0.2), P["inner"])
    for i in range(5):
        box((-0.16 + i * 0.08, -0.07, -0.1), (0.03, 0.005, 0.03), P["green"] if i % 2 == 0 else P["yellow"])
    box((0.18, -0.07, 0.15), (0.05, 0.005, 0.03), P["screen"])
    return dict(led=pt((0.18, -0.075, 0.15)))


@item("actuator", "component", "Damper / valve actuator", floor=False, anims=["led:led"])
def actuator(P):
    box((0, 0, 0), (0.24, 0.14, 0.16), P["dark"])
    cyl((0.15, 0, 0), 0.03, 0.1, P["steel"], axis="x")
    box((0.02, -0.075, 0.03), (0.04, 0.005, 0.03), P["screen"])
    return dict(led=pt((0.02, -0.08, 0.03)))


@item("thermostat_digital", "component", "Digital thermostat (large display)", floor=False, anims=["led:led"])
def thermostat_digital(P):
    box((0, 0, 0), (0.24, 0.04, 0.18), P["white"])
    box((0, -0.021, 0.02), (0.18, 0.004, 0.11), P["dark"])
    box((0, -0.025, 0.02), (0.14, 0.003, 0.07), P["screen"])
    return dict(led=pt((0, -0.03, 0.02)))


@item("vfd_wall", "component", "VFD (wall-mount, small)", floor=False, anims=["led:led"])
def vfd_wall(P):
    box((0, 0, 0), (0.3, 0.2, 0.45), P["casing"])
    box((0, -0.101, 0.1), (0.2, 0.01, 0.12), P["dark"])
    box((0, -0.107, 0.1), (0.15, 0.004, 0.05), P["screen"])
    return dict(led=pt((0, -0.11, 0.1)))


# ================================================================= ELECTRICAL: more
@item("switchgear", "electrical", "Switchgear lineup (3 sections)", anims=["led:led"])
def switchgear(P):
    for i, x in enumerate((-0.8, 0, 0.8)):
        box((x, 0, 0.95), (0.78, 0.8, 1.9), P["casing"])
        box((x, -0.405, 1.3), (0.6, 0.01, 0.5), P["inner"])
        box((x, -0.41, 0.7), (0.6, 0.01, 0.6), P["inner"])
        cyl((x + 0.2, -0.415, 1.0), 0.03, 0.02, P["yellow"], axis="y")
        cyl((x - 0.2, -0.415, 1.55), 0.03, 0.02, P["green"] if i != 1 else P["red"], axis="y")
    return dict(led=pt((-0.6, -0.43, 1.55)))


@item("ups", "electrical", "UPS cabinet", anims=["led:led"])
def ups(P):
    box((0, 0, 0.6), (0.7, 0.9, 1.2), P["dark"])
    box((0, -0.455, 0.95), (0.4, 0.01, 0.15), P["screen"])
    for i in range(4):
        box((0, -0.455, 0.45 - i * 0.07), (0.5, 0.01, 0.04), P["steel"])
    return dict(led=pt((0, -0.465, 0.95)))


@item("battery_bank", "electrical", "Battery rack", anims=["led:led", "level:bank"])
def battery_bank(P):
    box((0, 0, 0.9), (1.4, 0.5, 1.8), P["inner"])
    for r in range(4):
        for c in range(3):
            box((-0.42 + c * 0.42, -0.02, 0.3 + r * 0.45), (0.38, 0.42, 0.3), P["green"])
            box((-0.42 + c * 0.42, -0.24, 0.3 + r * 0.45), (0.2, 0.01, 0.06), P["screen"])
    return dict(led=pt((0, -0.26, 1.7)), bank=pt((0, -0.26, 0.9)))


@item("solar_pv", "electrical", "Solar PV array (2x3)", anims=["glow:panel"])
def solar_pv(P):
    for ix in range(3):
        for iz in range(2):
            x, z = -1.0 + ix * 1.0, 0.35 + iz * 0.5
            box((x, 0, z), (0.95, 0.05, 0.48), P["blue"], rot=(-0.4, 0, 0))
            for k in range(1, 4):
                box((x - 0.5 + k * 0.25, -0.01, z), (0.01, 0.052, 0.47), P["steel"], rot=(-0.4, 0, 0))
    for x in (-1.2, 0, 1.2):
        box((x, 0.2, 0.2), (0.05, 0.05, 0.45), P["steel"])
    return dict(panel=pt((0, -0.05, 0.6)))


@item("inverter", "electrical", "PV / battery inverter", floor=False, anims=["led:led"])
def inverter(P):
    box((0, 0, 0), (0.5, 0.2, 0.6), P["white"])
    box((0, -0.101, 0.1), (0.28, 0.005, 0.12), P["screen"])
    for i in range(4):
        box((-0.15 + i * 0.1, -0.101, -0.15), (0.03, 0.005, 0.03), P["green"])
    return dict(led=pt((0, -0.105, 0.1)))


@item("ev_charger", "electrical", "EV charger", anims=["led:led"])
def ev_charger(P):
    box((0, 0, 0.7), (0.35, 0.25, 1.4), P["white"])
    box((0, -0.126, 1.0), (0.25, 0.01, 0.3), P["dark"])
    box((0, -0.131, 1.0), (0.2, 0.004, 0.2), P["screen"])
    pipe((0.17, -0.05, 0.9), (0.4, -0.2, 0.5), 0.025, P["dark"])
    box((0, 0, 0.05), (0.5, 0.4, 0.1), P["dark"])
    return dict(led=pt((0, -0.135, 1.0)))


@item("ats", "electrical", "Automatic transfer switch", anims=["led:led"])
def ats(P):
    box((0, 0, 0.6), (0.6, 0.35, 1.2), P["casing"])
    box((0, -0.18, 0.95), (0.4, 0.01, 0.2), P["screen"])
    box((-0.1, -0.18, 0.55), (0.12, 0.01, 0.12), P["green"])
    box((0.1, -0.18, 0.55), (0.12, 0.01, 0.12), P["red"])
    return dict(led=pt((0, -0.19, 0.95)))


@item("disconnect", "electrical", "Safety disconnect switch", floor=False, anims=["led:led"])
def disconnect(P):
    box((0, 0, 0), (0.25, 0.12, 0.4), P["yellow"])
    box((0.0, -0.065, 0.05), (0.06, 0.02, 0.18), P["red"])
    box((0, -0.065, -0.14), (0.04, 0.005, 0.03), P["screen"])
    return dict(led=pt((0, -0.07, -0.14)))


@item("motor", "electrical", "Electric motor", anims=["spin:fan", "led:led"])
def motor(P):
    cyl((0, 0, 0.3), 0.2, 0.6, P["green"], axis="x")
    for i in range(8):
        box((-0.2 + i * 0.06, 0, 0.3), (0.012, 0.4, 0.4), P["green"]) if False else None
    box((0, 0, 0.55), (0.2, 0.2, 0.1), P["dark"])
    cyl((0.4, 0, 0.3), 0.04, 0.2, P["steel"], axis="x")
    box((0, 0, 0.05), (0.5, 0.35, 0.1), P["dark"])
    return dict(fan=disc((0.5, 0, 0.3), (1, 0, 0), 0.06), led=pt((0, -0.1, 0.56)))


@item("weather_station", "component", "Weather station mast", anims=["spin:cups"])
def weather_station(P):
    cyl((0, 0, 0.9), 0.025, 1.8, P["steel"])
    box((0, 0, 1.8), (0.04, 0.04, 0.04), P["dark"])
    for i in range(3):
        a = i * 2 * math.pi / 3
        sphere((0.12 * math.cos(a), 0.12 * math.sin(a), 1.85), 0.04, P["white"], (1, 1, 1))
    box((0, 0, 1.4), (0.2, 0.2, 0.15), P["white"])
    return dict(cups=disc((0, 0, 1.86), (0, 0, 1), 0.12), led=pt((0, -0.11, 1.4)))
