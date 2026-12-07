"""Equipment library, part 3: hydronic radiant, steam, snow-melt, lighting and DHW items.
Same conventions as items.py: metres, +x right, -y toward the viewer, +z up. Connections face +x or -y so they
are visible from the library's camera (front-right, above). Registered through items.item()."""
import math

from core import box, cyl, pipe, pt, seg, sphere, torus
from items import item


# ---------------------------------------------------------------- hydronic radiant (in-floor)
@item("radiant_manifold", "plant", "In-floor radiant manifold (6 loops, zone actuators)", floor=False,
      anims=["flow:supply", "flow:return", "led:led", "glow:loops"])
def radiant_manifold(P):
    # back plate + two headers (supply top, return bottom), six loop tails, actuator heads on the return header
    box((0, 0.06, 0.0), (1.6, 0.04, 1.1), P["casing"])
    cyl((0, -0.05, 0.3), 0.045, 1.3, P["copper"], axis="x")    # supply header
    cyl((0, -0.05, -0.2), 0.045, 1.3, P["copper"], axis="x")   # return header
    for i in range(6):
        x = -0.5 + i * 0.2
        pipe((x, -0.05, 0.3), (x, -0.25, 0.3), 0.018, P["steel"])
        cyl((x, -0.27, 0.36), 0.03, 0.08, P["blue"])           # flow meter / balancing cap (supply)
        pipe((x, -0.05, -0.2), (x, -0.25, -0.2), 0.018, P["steel"])
        box((x, -0.27, -0.12), (0.07, 0.07, 0.1), P["white"])  # zone actuator head (return)
        pipe((x - 0.03, -0.25, -0.3), (x - 0.03, -0.25, -0.62), 0.02, P["red"])   # PEX loop tails down to the slab
        pipe((x + 0.03, -0.25, -0.3), (x + 0.03, -0.25, -0.62), 0.02, P["blue"])
    box((0.62, -0.08, 0.05), (0.18, 0.06, 0.24), P["white"])   # wiring centre
    box((0.62, -0.115, 0.1), (0.05, 0.01, 0.03), P["screen"])
    pipe((0.65, -0.05, 0.3), (0.95, -0.05, 0.3), 0.045, P["red"])
    pipe((0.65, -0.05, -0.2), (0.95, -0.05, -0.2), 0.045, P["blue"])
    return dict(supply=seg((1.3, -0.05, 0.3), (0.95, -0.05, 0.3)), return_=seg((0.95, -0.05, -0.2), (1.3, -0.05, -0.2)),
                led=pt((0.62, -0.12, 0.1)), loops=pt((0, -0.25, -0.5)))


@item("zone_valve", "component", "Zone valve with actuator", floor=False, anims=["flow:in", "flow:out", "led:led", "glow:body"])
def zone_valve(P):
    pipe((-0.45, 0, 0), (0.45, 0, 0), 0.06, P["copper"])
    sphere((0, 0, 0), 0.13, P["copper"], (1.2, 1, 1))
    cyl((0, 0, 0.16), 0.03, 0.12, P["steel"])
    box((0, 0, 0.32), (0.24, 0.2, 0.22), P["white"])            # actuator head
    box((0, -0.101, 0.36), (0.05, 0.005, 0.03), P["screen"])
    box((0.1, -0.06, 0.24), (0.04, 0.06, 0.05), P["dark"])      # manual lever
    return dict(in_=seg((-0.8, 0, 0), (-0.45, 0, 0)), out=seg((0.45, 0, 0), (0.8, 0, 0)),
                led=pt((0, -0.105, 0.36)), body=pt((0, -0.13, 0)))


@item("mixing_valve", "component", "Thermostatic / motorised mixing valve (3-way)", floor=False,
      anims=["flow:hot", "flow:cold", "flow:mixed", "glow:body"])
def mixing_valve(P):
    pipe((-0.45, 0, 0), (0.45, 0, 0), 0.055, P["copper"])
    pipe((0, 0, 0), (0, -0.45, 0), 0.055, P["copper"])
    sphere((0, 0, 0), 0.14, P["yellow"], (1, 1, 1))
    cyl((0, 0, 0.22), 0.09, 0.2, P["red"])                      # setting knob / motor
    torus((0, 0, 0.32), 0.07, 0.015, P["dark"])
    return dict(hot=seg((-0.8, 0, 0), (-0.45, 0, 0)), cold=seg((0, -0.8, 0), (0, -0.45, 0)),
                mixed=seg((0.45, 0, 0), (0.8, 0, 0)), body=pt((0, -0.14, 0)))


# ---------------------------------------------------------------- steam
@item("steam_boiler", "plant", "Steam boiler (firetube, sight glass)",
      anims=["glow:burner", "smoke:stack", "flow:steam", "flow:feed", "level:glass", "led:led"])
def steam_boiler(P):
    box((0, 0, 0.1), (2.4, 1.0, 0.2), P["dark"])
    cyl((0, 0, 0.8), 0.62, 2.0, P["white"], axis="x", verts=64)
    for x in (-0.8, 0, 0.8):
        torus((x, 0, 0.8), 0.62, 0.025, P["steel"], "x")
    box((-1.25, 0, 0.8), (0.45, 0.6, 0.6), P["casing"])          # burner housing
    cyl((-1.03, 0, 0.8), 0.14, 0.04, P["orange"], axis="x")
    box((-1.25, -0.31, 1.0), (0.22, 0.01, 0.16), P["screen"])
    cyl((0.85, 0, 1.95), 0.13, 1.0, P["steel"])                   # stack
    pipe((0.0, 0, 1.4), (0.0, 0, 1.85), 0.07, P["steel"])         # steam outlet + header stub
    cyl((0.0, 0, 1.6), 0.09, 0.18, P["dark"])                     # steam valve
    torus((0.0, 0, 1.75), 0.11, 0.02, P["red"])                   # hand wheel
    cyl((-0.55, -0.66, 0.85), 0.04, 0.5, P["glass"])              # sight glass
    box((-0.55, -0.64, 0.85), (0.1, 0.02, 0.56), P["steel"])
    pipe((0.55, -0.55, 0.35), (0.55, -0.95, 0.35), 0.06, P["blue"])   # feedwater in, front
    return dict(burner=pt((-1.0, -0.1, 0.8)), stack=pt((0.85, 0, 2.5)), led=pt((-1.25, -0.32, 1.0)),
                steam=seg((0.0, 0, 1.85), (0.0, 0, 2.3)), feed=seg((0.55, -1.3, 0.35), (0.55, -0.95, 0.35)),
                glass=pt((-0.55, -0.7, 0.85)))


@item("prv_station", "component", "Steam PRV station (with bypass)", floor=False, anims=["flow:in", "flow:out", "flow:bypass"])
def prv_station(P):
    pipe((-0.9, 0, 0), (0.9, 0, 0), 0.05, P["steel"])
    for x in (-0.65, 0.65):                                      # isolation valves
        cyl((x, 0, 0), 0.08, 0.12, P["dark"], axis="x")
        cyl((x, 0, 0.14), 0.02, 0.12, P["steel"])
        torus((x, 0, 0.21), 0.06, 0.012, P["red"])
    sphere((0, 0, 0), 0.12, P["steel"], (1.1, 1, 1))              # PRV body
    cyl((0, 0, 0.2), 0.03, 0.15, P["steel"])
    cyl((0, 0, 0.36), 0.14, 0.18, P["blue"], r2=0.1)              # spring bonnet / diaphragm
    for x in (-0.35, 0.35):                                      # gauges
        pipe((x, 0, 0), (x, 0, 0.22), 0.012, P["steel"])
        cyl((x, -0.01, 0.3), 0.07, 0.03, P["white"], axis="y")
    pipe((-0.8, 0, 0), (-0.8, 0, -0.35), 0.035, P["steel"])        # bypass loop
    pipe((-0.8, 0, -0.35), (0.8, 0, -0.35), 0.035, P["steel"])
    pipe((0.8, 0, -0.35), (0.8, 0, 0), 0.035, P["steel"])
    cyl((0, 0, -0.35), 0.06, 0.1, P["dark"], axis="x")
    return dict(in_=seg((-1.3, 0, 0), (-0.9, 0, 0)), out=seg((0.9, 0, 0), (1.3, 0, 0)),
                bypass=seg((-0.6, 0, -0.35), (0.6, 0, -0.35)))


@item("condensate_pump", "plant", "Condensate return unit (receiver + duplex pumps)",
      anims=["level:tank", "flow:in", "flow:out", "led:led", "spin:pump1", "spin:pump2"])
def condensate_pump(P):
    box((0, 0, 0.05), (1.3, 0.7, 0.1), P["dark"])
    box((0, 0.05, 0.62), (1.1, 0.5, 0.65), P["green"])            # receiver
    box((0.48, -0.21, 0.8), (0.12, 0.02, 0.36), P["glass"])        # gauge glass
    for i, x in enumerate((-0.3, 0.2)):                           # pumps under the receiver, motors to the front
        cyl((x, -0.15, 0.22), 0.11, 0.16, P["blue"], axis="y")
        cyl((x, -0.34, 0.22), 0.09, 0.26, P["blue"], axis="y")
    box((-0.42, -0.21, 0.82), (0.22, 0.03, 0.24), P["casing"])     # control box
    box((-0.42, -0.23, 0.87), (0.07, 0.01, 0.04), P["screen"])
    pipe((0.0, 0.05, 0.95), (0.0, 0.05, 1.25), 0.05, P["steel"])   # condensate in, top
    pipe((0.55, -0.15, 0.22), (0.95, -0.15, 0.22), 0.04, P["steel"])  # pumped return out, right
    return dict(tank=pt((0.48, -0.23, 0.8)), in_=seg((0.0, 0.05, 1.6), (0.0, 0.05, 1.25)),
                out=seg((0.95, -0.15, 0.22), (1.3, -0.15, 0.22)), led=pt((-0.42, -0.24, 0.87)),
                pump1=__import__("core").disc((-0.3, -0.48, 0.22), (0, -1, 0), 0.07),
                pump2=__import__("core").disc((0.2, -0.48, 0.22), (0, -1, 0), 0.07))


# ---------------------------------------------------------------- snow melt
@item("snow_melt", "plant", "Snow-melt slab (embedded tubing)", anims=["glow:slab", "flow:supply", "flow:return", "led:sensor"])
def snow_melt(P):
    box((0, 0, 0.08), (2.4, 1.6, 0.16), P["casing"])               # concrete slab
    for i in range(7):                                             # serpentine tubing just under the surface
        y = -0.6 + i * 0.2
        pipe((-1.0, y, 0.17), (1.0, y, 0.17), 0.025, P["red"])
        if i < 6:
            xe = 1.0 if i % 2 == 0 else -1.0
            pipe((xe, y, 0.17), (xe, y + 0.2, 0.17), 0.025, P["red"])
    pipe((-1.0, -0.6, 0.17), (-1.0, -0.95, 0.17), 0.03, P["red"])
    pipe((-1.0, 0.6, 0.17), (-1.25, 0.6, 0.17), 0.03, P["blue"])
    cyl((0.95, -0.55, 0.2), 0.08, 0.06, P["yellow"])                # pavement snow/ice sensor
    cyl((0.95, -0.55, 0.24), 0.04, 0.02, P["screen"])
    return dict(slab=pt((0, -0.2, 0.17)), supply=seg((-1.0, -1.3, 0.17), (-1.0, -0.95, 0.17)),
                return_=seg((-1.25, 0.6, 0.17), (-1.6, 0.6, 0.17)), sensor=pt((0.95, -0.55, 0.26)))


# ---------------------------------------------------------------- electrical / lighting
@item("lighting_panel", "electrical", "Lighting control panel (relays, 8 circuits)", floor=False,
      anims=["led:led", "led:led1", "led:led2", "led:led3", "led:led4", "led:led5", "led:led6", "led:led7", "led:led8"])
def lighting_panel(P):
    box((0, 0, 0), (0.9, 0.18, 1.2), P["casing"])
    box((0, -0.092, 0), (0.8, 0.01, 1.1), P["inner"])
    box((0, -0.1, 0.42), (0.5, 0.01, 0.14), P["screen"])           # controller display
    out = {"led": pt((0, -0.105, 0.42))}
    for i in range(8):                                             # relay modules in two rows
        r, c = divmod(i, 4)
        x, z = -0.27 + c * 0.18, 0.1 - r * 0.32
        box((x, -0.11, z), (0.12, 0.04, 0.22), P["dark"])
        box((x, -0.132, z + 0.07), (0.035, 0.005, 0.035), P["green"])
        out[f"led{i + 1}"] = pt((x, -0.135, z + 0.07))
    return out


@item("occupancy_lighting", "electrical", "Ceiling occupancy sensor (lighting)", floor=False, anims=["led:led", "glow:cone"])
def occupancy_lighting(P):
    cyl((0, 0, 0.5), 0.6, 0.02, P["white"])                        # ceiling tile section
    sphere((0, 0, 0.42), 0.12, P["white"], (1, 1, 0.55))           # PIR dome
    cyl((0, 0, 0.47), 0.15, 0.03, P["white"])
    sphere((0.05, -0.08, 0.38), 0.015, P["screen"])
    return dict(led=pt((0.05, -0.09, 0.38)), cone=pt((0, -0.05, 0.1)))


# ---------------------------------------------------------------- domestic hot water
@item("dhw_recirc_pump", "plant", "DHW recirculation pump (bronze, with timer)", floor=False,
      anims=["flow:in", "flow:out", "led:led", "spin:wheel"])
def dhw_recirc_pump(P):
    pipe((-0.45, 0, 0), (0.45, 0, 0), 0.05, P["copper"])
    cyl((0, 0, 0), 0.15, 0.24, P["copper"], axis="x")               # bronze volute
    cyl((0, -0.12, 0), 0.12, 0.2, P["green"], axis="y")              # motor toward the viewer
    box((0, -0.12, 0.2), (0.18, 0.12, 0.12), P["dark"])              # timer / control box
    box((0, -0.181, 0.21), (0.06, 0.005, 0.03), P["screen"])
    for x in (-0.25, 0.25):
        torus((x, 0, 0), 0.07, 0.015, P["steel"], "x")
    return dict(in_=seg((-0.8, 0, 0), (-0.45, 0, 0)), out=seg((0.45, 0, 0), (0.8, 0, 0)),
                led=pt((0, -0.185, 0.21)), wheel=__import__("core").disc((0, -0.23, 0), (0, -1, 0), 0.08))
