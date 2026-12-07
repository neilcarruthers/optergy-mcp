"""
Tests for area ahu_b (G36-2021 5.16.2.3 damper legs, 5.16.3-5.16.16, 5.1.12/5.1.17/5.1.19).  Run: python3 tests/test_ahu_b.py

Two layers (CONFORMANCE_BRIEF.md item 4):
  * REF   - plain-Python reference functions written from the standard (clause + printed page in comments), independent of
            the block graph.
  * GRAPH - the programs from tools/prog_ahu_b.py executed by tools/ddcsim.py (a model of the documented block semantics,
            NOT the Optergy engine), compared against REF, plus explicit assertions of the standard's own numbers.
Plain asserts; every test_* function is also pytest-compatible.
"""
import itertools
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import prog_ahu_b as B               # noqa: E402
from ddcsim import Sim               # noqa: E402

OCC, WU, CD, SB, SU, UN = 1, 2, 3, 4, 5, 6


# =================================================================================================================
# rig
# =================================================================================================================
class Rig:
    """Build ahu_b programs (one shared registry, ahu_a interface pre-seeded) and wrap the chosen ones in a Sim."""

    def __init__(self, keys, dt=1.0, **kw):
        self.reg, self.progs = B.build(only=set(keys), **kw)
        tmp = tempfile.mkdtemp(prefix="ahub_test_")
        specs, pts = [], []
        for k in keys:
            base = self.progs[k].write(tmp)
            specs.append(base + ".spec.json")
            pts.append(base + ".points.json")
        self.sim = Sim(specs, pts, dt)
        self.dt = dt

    def pid(self, key, prog=None):
        """point id: shared key (e.g. 'ahu.sf_run') or local key in `prog`."""
        if prog is None:
            return self.reg.shared[key]["id"]
        return self.progs[prog].local[key]

    def set(self, key, val, prog=None):
        self.sim.put(self.pid(key, prog), val)

    def get(self, key, prog=None):
        return self.sim.get(self.pid(key, prog))

    def run(self, seconds):
        self.sim.run(seconds)

    def scans(self, n=1):
        self.sim.scans(n)


def approx(a, b, tol=1e-6, msg=""):
    assert abs(a - b) <= tol, f"{msg} {a} != {b} (tol {tol})"


# =================================================================================================================
# REF: 5.16.3 outdoor air setpoints, 5.16.4.1/.2 DP setpoints (p.115-117)
# =================================================================================================================
def ref_minoa_62(zones, desvou, desvot):
    """zones: list of dict(occ, vbza, vbzp, voz, vpz). 5.16.3.1.c-h."""
    occz = [z for z in zones if z["occ"]]
    vou = min(desvou, sum(z["vbza"] + z["vbzp"] for z in occz))                          # c.1
    vps = sum(z["vpz"] for z in occz)                                                    # d
    zp = max([z["voz"] / z["vpz"] for z in occz if z["vpz"] > 0] or [0.0])               # e, f
    ev = 1 + vou / vps - zp if vps > 0 else 1.0                                          # g
    return min(vou / ev, desvot), vou, vps, zp, ev                                       # h


def ref_mindp_62(minoasp, desvot, desmindp):
    """5.16.4.1.c (p.117): MinDPsp = DesMinDP * (MinOAsp/DesVot)^2."""
    return desmindp * (minoasp / desvot) ** 2


def ref_t24(zones, absoa, desoa, absdp, desdp, co2):
    """5.16.3.2.c, 5.16.4.2.d-f, 5.16.5.2.c (p.116-121)."""
    occz = [z for z in zones if z["occ"]]
    a_star = min(absoa, sum(z["abs"] for z in occz))
    d_star = min(desoa, sum(z["des"] for z in occz))
    adp = absdp * (a_star / absoa) ** 2
    ddp = desdp * (d_star / desoa) ** 2
    x = min(100.0, max(50.0, co2))
    f = (x - 50.0) / 50.0
    return a_star + f * (d_star - a_star), adp + f * (ddp - adp), a_star, d_star


# =================================================================================================================
# REF: 5.1.17 economizer high limits (p.53)
# =================================================================================================================
ASH_CODES = {"1a": 11, "1b": 12, "2a": 21, "2b": 22, "3a": 31, "3b": 32, "3c": 33, "4a": 41, "4b": 42, "4c": 43, "5a": 51,
             "5b": 52, "5c": 53, "6a": 61, "6b": 62, "7": 70, "8": 80}     # documented in interfaces/ahu_b.md (cz parameter)


def ref_econ_off(basis, cz, dev, toa, tra, hoa, hra):
    """True when the economizer must be OFF (high limit exceeded). None for an invalid selection ('Allowed only in
    these climate zones' column; differential enthalpy is a 90.1-only device). Written from the printed tables."""
    if basis == 1:                       # ASHRAE 90.1-2019, Table 5.1.17.2 (p.53); cz is the zone name e.g. '5b'
        if cz in ("1b", "2b", "3b", "3c", "4b", "4c", "5b", "5c", "6b", "7", "8"):
            fixed = 24
        elif cz in ("5a", "6a"):
            fixed = 21
        else:
            fixed = 18                    # 1a 2a 3a 4a
        diff_ok = cz in ("1b", "2b", "3b", "3c", "4b", "4c", "5a", "5b", "5c", "6a", "6b", "7", "8")
        if dev == 1:
            return toa > fixed
        if dev == 2:
            return None if not diff_ok else toa > tra
        if dev == 3:
            return None if not diff_ok else (toa > fixed or toa > tra)
        if dev == 4:
            return hoa > 66 or toa > 24
        if dev == 5:
            return hoa > hra or toa > 24
        return None
    # California Title 24-2019, Table 5.1.17.3 (p.53); cz is the number 1..16
    if cz in (1, 3, 5) or 11 <= cz <= 16:
        fx, off = 24, 0
    elif cz in (2, 4, 10):
        fx, off = 23, 1
    elif cz in (6, 8, 9):
        fx, off = 22, 2
    else:
        fx, off = 21, 3                   # zone 7
    if dev == 1:
        return toa > fx
    if dev == 2:
        return toa > tra - off
    if dev == 3:
        return toa > fx or toa > tra - off
    if dev == 4:
        return hoa > 66 or toa > 24
    return None                           # device 5 not offered by Title 24


# =================================================================================================================
# tests: vent / econ
# =================================================================================================================
def test_vent_62_1_and_dp():
    r = Rig(["vent"])
    nz = 8
    zones = []
    vals = [(1, 50, 120, 200, 600), (1, 80, 200, 350, 900), (1, 30, 0, 60, 120), (0, 99, 99, 99, 500),
            (1, 10, 40, 70, 150), (0, 0, 0, 0, 0), (1, 25, 25, 50, 400), (1, 45, 90, 135, 300)]
    for i, (o, a, pp, voz, vpz) in enumerate(vals, start=1):
        zones.append(dict(occ=o, vbza=a, vbzp=pp, voz=voz, vpz=vpz))
        r.set(f"z{i}_occ", o, "vent"); r.set(f"z{i}_vbza", a, "vent"); r.set(f"z{i}_vbzp", pp, "vent")
        r.set(f"z{i}_voz", voz, "vent"); r.set(f"z{i}_vpz", vpz, "vent")
    r.set("desvou", 400, "vent"); r.set("desvot", 800, "vent"); r.set("desmindp", 40, "vent")
    r.scans(3)
    sp, vou, vps, zp, ev = ref_minoa_62(zones, 400, 800)
    approx(r.get("ahu.minoa_sp"), sp, 1e-6, "MinOAsp")
    approx(r.get("ahu.ev"), ev, 1e-9, "Ev")
    approx(r.get("ahu.mindp_sp"), ref_mindp_62(sp, 800, 40), 1e-6, "MinDPsp")
    # hand-checked numbers: occupied zones 1,2,3,5,7,8
    assert abs(vou - 400.0) < 1e-9          # sum Vbz = 170+280+30+50+50+135 = 715 -> capped by DesVou 400
    # cap at DesVot: tiny Ev
    r.set("desvot", 300, "vent"); r.scans(2)
    approx(r.get("ahu.minoa_sp"), min(300.0, ref_minoa_62(zones, 400, 300)[0]), 1e-9, "DesVot cap")
    # nobody occupied -> setpoint 0 (5.16.3.1.c: only Occupied zones)
    for i in range(1, nz + 1):
        r.set(f"z{i}_occ", 0, "vent")
    r.scans(3)
    approx(r.get("ahu.minoa_sp"), 0.0, 1e-9)
    approx(r.get("ahu.frac_a"), 0.0, 1e-9)


def test_vent_title24():
    r = Rig(["vent"])
    zones = []
    vals = [(1, 20, 60), (1, 30, 90), (0, 40, 100), (1, 10, 30)]
    for i, (o, a, d) in enumerate(vals, start=1):
        zones.append(dict(occ=o, abs=a, des=d))
        r.set(f"z{i}_occ", o, "vent"); r.set(f"z{i}_abs", a, "vent"); r.set(f"z{i}_des", d, "vent")
    r.set("vent_t24", 1, "vent")
    r.set("absminoa", 100, "vent"); r.set("desminoa", 150, "vent"); r.set("absmindp", 5, "vent"); r.set("desmindp", 40, "vent")
    for co2, i in ((0, 1), (50, 2), (75, 3), (100, 4), (130, 5)):
        for j in range(1, 9):
            r.set(f"z{j}_co2", 0, "vent")
        r.set("z2_co2", co2, "vent")
        r.scans(3)
        sp, dp, a_s, d_s = ref_t24(zones, 100, 150, 5, 40, co2)
        approx(r.get("ahu.minoa_sp"), sp, 1e-6, f"T24 MinOAsp co2={co2}")
        approx(r.get("ahu.mindp_sp"), dp, 1e-6, f"T24 MinDPsp co2={co2}")
    assert abs(a_s - 60) < 1e-9 and abs(d_s - 150) < 1e-9     # sum Abs = 60 (<100), sum Des = 180 -> capped 150


def test_vent_srdiff_fractions():
    r = Rig(["vent"])
    for i, (o, a, v) in enumerate([(1, 10, 5), (0, 30, 15), (1, 20, 10)], start=1):
        r.set(f"z{i}_occ", o, "vent"); r.set(f"z{i}_vbza_n", a, "vent"); r.set(f"z{i}_varea", v, "vent")
    r.scans(3)
    approx(r.get("ahu.frac_a"), 30 / 60, 1e-9)        # 5.16.11.2.a
    approx(r.get("ahu.frac_v"), 15 / 30, 1e-9)        # 5.16.11.2.b


def test_econ_high_limit_all_tables():
    """Exhaustive: every climate zone x device x a grid of temperatures/enthalpies, both codes, against the printed tables."""
    r = Rig(["econ"])
    n = 0
    temps = [-5, 17.9, 18.1, 20.9, 21.1, 22.9, 23.1, 24.1]
    for basis, zones in ((1, list(ASH_CODES)), (2, list(range(1, 17)))):
        for czk in zones:
            cz = czk
            code = ASH_CODES[czk] if basis == 1 else czk
            for dev in (1, 2, 3, 4, 5):
                for toa in temps:
                    for tra in (22.0, 24.0):
                        for hoa, hra in (((60.0, 65.0), (70.0, 50.0)) if dev in (4, 5) else ((60.0, 65.0),)):
                            r.set("basis", basis, "econ"); r.set("cz", code, "econ"); r.set("dev", dev, "econ")
                            r.set("site.oat", toa)
                            r.set("ahu.rat", tra); r.set("site.oa_h", hoa); r.set("ahu.ra_h", hra)
                            r.scans(2)
                            ref = ref_econ_off(basis, cz, dev, toa, tra, hoa, hra)
                            got = r.get("ahu.econ_hl")
                            err = r.get("ahu.econ_cfg_err")
                            if ref is None:
                                assert err == 1 and got == 1, (basis, cz, dev)
                            else:
                                assert err == 0, (basis, cz, dev)
                                assert bool(got) == bool(ref), (basis, cz, dev, toa, tra, hoa, hra, got, ref)
                            n += 1
    assert n > 2000


def test_econ_spot_values_from_standard():
    """Spot checks quoted from Tables 5.1.17.2 / 5.1.17.3 (p.53)."""
    r = Rig(["econ"])
    def off(basis, cz, dev, toa, tra=30, hoa=0, hra=100):
        r.set("basis", basis, "econ"); r.set("cz", cz, "econ"); r.set("dev", dev, "econ")
        r.set("site.oat", toa); r.set("ahu.rat", tra); r.set("site.oa_h", hoa); r.set("ahu.ra_h", hra)
        r.scans(2)
        return r.get("ahu.econ_hl") == 1
    assert off(1, 11, 1, 18.5) and not off(1, 11, 1, 17.9)        # 1a: 18 C
    assert off(1, 51, 1, 21.5) and not off(1, 51, 1, 20.5)        # 5a: 21 C
    assert off(1, 52, 1, 24.5) and not off(1, 52, 1, 23.5)        # 5b: 24 C
    assert off(2, 7, 1, 21.5) and not off(2, 7, 1, 20.5)          # CA 7: 21 C
    assert off(2, 2, 1, 23.5) and not off(2, 2, 1, 22.5)          # CA 2: 23 C
    assert off(2, 6, 1, 22.5) and not off(2, 6, 1, 21.5)          # CA 6: 22 C
    assert off(2, 7, 2, 21.0, tra=23.0) and not off(2, 7, 2, 19.5, tra=23.0)   # CA 7 differential: TOA > TRA - 3
    assert off(1, 52, 4, 20.0, hoa=66.5) and not off(1, 52, 4, 20.0, hoa=65.5)  # fixed enthalpy 66 kJ/kg
    assert off(1, 52, 4, 24.5, hoa=10) and not off(1, 52, 4, 23.5, hoa=10)      # ... or TOA > 24 C
    # 5.1.5.1 OAT validity: fan proven ON and Occupied (or economizer-capable mode)
    r.set("ahu.sf_run", 1); r.set("ahu.mode", OCC); r.scans(2)
    assert r.get("ahu.oat_valid") == 1
    r.set("ahu.mode", WU); r.scans(2)
    assert r.get("ahu.oat_valid") == 0
    r.set("ahu.mode", OCC); r.set("ahu.sf_run", 0); r.scans(2)
    assert r.get("ahu.oat_valid") == 0


# =================================================================================================================
# REF: 5.16.12 freeze protection (p.130-132) - stepwise reference, 1 s steps, independent of the block graph
# =================================================================================================================
class FreezeRef:
    def __init__(self):
        self.t = 0
        self.c1on = self.c1off = self.c2 = self.c3a = self.c3b = 0     # seconds a condition has persisted
        self.s1 = False
        self.s2_until = None
        self.s3_latch = False
        self.s2 = False

    def step(self, sat, fz=False, reset=False):
        self.t += 1
        s3 = self.s3_latch or fz
        self.c1on = self.c1on + 1 if sat < 4.4 else 0                     # 5.16.12.1
        self.c1off = self.c1off + 1 if sat > 7.0 else 0
        if self.c1on >= 300:
            self.s1 = True
        if self.c1off >= 300:
            self.s1 = False
        s2 = self.s2_until is not None and self.t < self.s2_until
        self.c2 = self.c2 + 1 if (sat < 3.3 and not s2) else 0             # 5.16.12.2
        if self.c2 >= 300 and not s2:
            self.s2_until = self.t + 3600
            s2 = True
        self.c3a = self.c3a + 1 if (sat < 3.3 and not s3) else 0           # 5.16.12.3
        self.c3b = self.c3b + 1 if (sat < 1.0 and not s3) else 0
        if self.c3a >= 900 or self.c3b >= 300:
            self.s3_latch = True
        if reset:
            self.s3_latch = False
        s3 = self.s3_latch or fz
        self.s2 = s2
        return self.s1, s2, s3


def _frz_rig(**kw):
    r = Rig(["freeze"], **kw)
    r.set("ahu.sf_run", 1)
    return r


def _run_frz(r, ref, sat, secs, mat=15, fz=0, reset=0, log=None):
    r.set("ahu.sat", sat); r.set("ahu.mat", mat); r.set("ahu.fz_stat", fz); r.set("ahu.fz_reset", reset)
    for _ in range(secs):
        r.scans(1)
        e = ref.step(sat, bool(fz), bool(reset))
        got = (int(r.get("ahu.frz1")), int(r.get("ahu.frz2")), int(r.get("ahu.frz3")))
        if log is not None:
            log.append((ref.t, e, got))
        # block graph vs reference, allowing the intended one-scan lag of the self-referencing gates
        assert tuple(int(x) for x in e) == got, (ref.t, e, got)


def test_freeze_stage1_enter_exit_and_numbers():
    r = _frz_rig(); ref = FreezeRef()
    _run_frz(r, ref, 4.0, 299)
    assert r.get("ahu.frz1") == 0
    _run_frz(r, ref, 4.0, 2)
    assert r.get("ahu.frz1") == 1                              # SAT < 4.4 C for 5 min (p.131)
    assert r.get("ahu.frz_hw_req") == 2                        # two HW plant requests
    _run_frz(r, ref, 5.5, 900)                                 # between 4.4 and 7: stays in stage 1 indefinitely
    assert r.get("ahu.frz1") == 1
    _run_frz(r, ref, 7.5, 299)
    assert r.get("ahu.frz1") == 1
    _run_frz(r, ref, 7.5, 2)
    assert r.get("ahu.frz1") == 0                              # exit: SAT > 7 C for 5 min
    assert r.get("ahu.frz_hw_req") == 0


def test_freeze_stage1_coil_holds_6C():
    r = _frz_rig(); ref = FreezeRef()
    _run_frz(r, ref, 4.0, 301)
    assert r.get("ahu.frz_hw_cmd") > 0                         # SAT below 6 C: coil opens
    r.run(600)
    assert r.get("ahu.frz_hw_cmd") > 50
    r.set("ahu.sat", 9.0); r.set("ahu.mat", 15)
    r.run(1200)
    approx(r.get("ahu.frz_hw_cmd"), 0.0, 1e-9, "coil closes when SAT >= 6 C")


def test_freeze_stage2_one_hour_and_reentry():
    r = _frz_rig(); ref = FreezeRef()
    log = []
    _run_frz(r, ref, 3.0, 301, log=log)
    assert r.get("ahu.frz1") == 1 and r.get("ahu.frz2") == 1 and r.get("ahu.frz3") == 0
    t_on = ref.t
    # SAT recovers (OA closed): stay in stage 2 for exactly 1 hour, stage 1 persists
    _run_frz(r, ref, 5.0, 3600 - 2)
    assert r.get("ahu.frz2") == 1
    _run_frz(r, ref, 5.0, 3)
    assert r.get("ahu.frz2") == 0 and r.get("ahu.frz1") == 1   # resumes min OA, back in stage 1 (5.16.12.2)
    # still cold: re-enters stage 2 after another 5 minutes below 3.3 C
    _run_frz(r, ref, 3.0, 290)
    assert r.get("ahu.frz2") == 0
    _run_frz(r, ref, 3.0, 20)
    assert r.get("ahu.frz2") == 1


def test_freeze_stage3_conditions_latch_and_reset():
    # (b) SAT < 1 C for 5 min
    r = _frz_rig(); ref = FreezeRef()
    _run_frz(r, ref, 0.5, 299)
    assert r.get("ahu.frz3") == 0
    _run_frz(r, ref, 0.5, 2)
    assert r.get("ahu.frz3") == 1 and r.get("ahu.sf_lockout") == 1 and r.get("ahu.frz_chw") == 1
    _run_frz(r, ref, 20.0, 600)                                # warm again: stays tripped until software reset (5.16.12.3.a)
    assert r.get("ahu.frz3") == 1
    _run_frz(r, ref, 20.0, 3, reset=1)
    assert r.get("ahu.frz3") == 0 and r.get("ahu.sf_lockout") == 0
    # (a) SAT < 3.3 C for 15 min
    r = _frz_rig(); ref = FreezeRef()
    _run_frz(r, ref, 3.0, 899)
    assert r.get("ahu.frz3") == 0
    _run_frz(r, ref, 3.0, 3)
    assert r.get("ahu.frz3") == 1
    # (c) freeze-stat: immediate, no software reset
    r = _frz_rig(); ref = FreezeRef()
    _run_frz(r, ref, 15.0, 10, fz=1)
    assert r.get("ahu.frz3") == 1
    _run_frz(r, ref, 15.0, 5, fz=1, reset=1)
    assert r.get("ahu.frz3") == 1                              # software reset does not clear a freeze-stat trip
    _run_frz(r, ref, 15.0, 5, fz=0)
    assert r.get("ahu.frz3") == 0                              # physical reset


def test_freeze_stage3_coil_targets_higher_of_sat_mat_27C():
    r = _frz_rig(); ref = FreezeRef()
    _run_frz(r, ref, 15.0, 5, fz=1, mat=10)
    r.scans(30)
    assert r.get("ahu.frz_hw_cmd") > 0                          # max(SAT 15, MAT 10) = 15 < 27 -> heating
    r.set("ahu.sat", 15.0); r.set("ahu.mat", 30.0)
    r.run(1200)
    approx(r.get("ahu.frz_hw_cmd"), 0.0, 1e-9, "MAT >= 27 C satisfies the setpoint")


# =================================================================================================================
# minimum OA control (5.16.4-5.16.6) and damper map (5.16.2.3) - rig with minoa + map
# =================================================================================================================
def _oa_rig(bp_method, oa_ctl, dt=1.0):
    r = Rig(["minoa", "map"], dt=dt)
    r.set("bp_method", bp_method, "minoa"); r.set("oa_ctl", oa_ctl, "minoa")
    r.set("ahu.sf_run", 1); r.set("ahu.f_occ", 1)
    r.set("ahu.sf_speed", 100); r.set("ahu.min_fan_spd", 10)
    r.set("ahu.oat_valid", 1); r.set("ahu.econ_hl", 0)
    r.set("ahu.sat_loop", 45)                  # between X1 = 30 and X2 = 60 (ahu_a defaults)
    r.set("ahu.sat_x1", 30); r.set("ahu.sat_x2", 60)
    return r


def test_minoa_scaling_5_16_4_4():
    """MRA-P: 95 % at 100 % speed .. 20 % at minimum speed; MOA-P: 5 % .. 80 %; 100 % / 0 % when not calculated."""
    r = _oa_rig(3, 2)
    r.set("ahu.minoa_sp", 500)
    for spd in (10, 25, 55, 80, 100):
        r.set("ahu.sf_speed", spd); r.scans(3)
        f = (spd - 10) / 90.0
        approx(r.get("ahu.mra_p"), 20 + f * 75, 1e-9, f"MRA-P at {spd}")
        approx(r.get("ahu.moa_p"), 80 - f * 75, 1e-9, f"MOA-P at {spd}")
    r.set("ahu.sf_speed", 100); r.scans(3)
    approx(r.get("ahu.mra_p"), 95.0, 1e-9); approx(r.get("ahu.moa_p"), 5.0, 1e-9)       # p.118-119 end points
    assert r.get("ahu.minoa_open") == 1
    for k, v in (("ahu.f_occ", 0), ("ahu.sf_run", 0)):                                   # 5.16.5.3: Occupied and fan proven
        r.set(k, v); r.scans(3)
        assert r.get("ahu.minoa_open") == 0 and r.get("ahu.mra_p") == 100 and r.get("ahu.moa_p") == 0
        r.set(k, 1); r.scans(3)
    r.set("ahu.minoa_sp", 0); r.scans(3)                                                  # MinOAsp = 0: damper closed
    assert r.get("ahu.minoa_open") == 0
    # DP method uses MinDPsp > 0 (5.16.4.3)
    r.set("oa_ctl", 1, "minoa"); r.set("ahu.mindp_sp", 12); r.scans(3)
    assert r.get("ahu.minoa_open") == 1 and r.get("ahu.minoa_damper") == 100
    r.set("ahu.mindp_sp", 0); r.scans(3)
    assert r.get("ahu.minoa_open") == 0 and r.get("ahu.minoa_damper") == 0


def test_minoa_sequence_return_fan_high_limit():
    """5.16.5.4.a (return fan, separate damper, AFMS): enable after 10 min of high limit; return damper fully open, 15 s later
    economizer closes, 3 min later return released; MaxRA-P loop; disable after 10 min of not exceeded and 10 % below MRA-P."""
    r = _oa_rig(3, 2)
    r.set("ahu.minoa_sp", 500); r.set("ahu.oa_flow", 500)
    r.set("ahu.econ_hl", 1)
    r.run(599); assert r.get("ahu.mc_en") == 0
    r.run(2); assert r.get("ahu.mc_en") == 1                          # 10 minutes (5.16.5.4.a.2.i)
    assert r.get("ahu.mc_ret_open") == 1 and r.get("ahu.ret_damper") == 100          # 3.i fully open
    assert r.get("ahu.eco_damper") == 100                                              # return-fan unit: economizer open
    r.run(11); assert r.get("ahu.mc_eco_close") == 0 and r.get("ahu.eco_damper") == 100          # t = 612 s: 15 s not yet elapsed
    r.run(5); assert r.get("ahu.mc_eco_close") == 1 and r.get("ahu.eco_damper") == 0              # 3.ii after 15 s
    r.run(173); assert r.get("ahu.mc_ret_open") == 1                                              # t = 790 s: still held
    r.run(8); assert r.get("ahu.mc_ret_open") == 0                                                # 3.iii released after 3 minutes
    # MaxRA-P modulated: airflow below setpoint -> MaxRA-P falls (more OA), return damper limited by it
    r.set("ahu.oa_flow", 300)
    r.run(600)
    mx = r.get("ahu.maxra_p")
    assert mx < 100
    assert r.get("ahu.ret_damper") <= mx + 1e-9
    r.set("ahu.oa_flow", 800)
    r.run(1800)
    assert r.get("ahu.maxra_p") == 100                                  # airflow above setpoint: loop opens the limit
    # still exceeded -> stays enabled
    assert r.get("ahu.mc_en") == 1
    # disable: not exceeded AND (min damper closed OR return 10 % below MRA-P) for 10 min
    r.set("ahu.econ_hl", 0)
    r.set("ahu.sat_loop", 52)                                           # return damper leg = 100*(60-52)/30 = 26.7 % (< MRA-P - 10)
    r.run(540); assert r.get("ahu.mc_en") == 1
    r.run(70); assert r.get("ahu.mc_en") == 0
    assert r.get("ahu.maxra_p") == 100                                  # 5.ii
    assert r.get("ahu.eco_damper") == 100 and r.get("ahu.mc_eco_close") == 0     # 5.i economizer fully opened (return-fan unit)
    # not Occupied -> disabled immediately (4.)
    r.set("ahu.econ_hl", 1); r.run(610); assert r.get("ahu.mc_en") == 1
    r.set("ahu.f_occ", 0); r.scans(3)
    assert r.get("ahu.mc_en") == 0


def test_minoa_enable_by_return_damper_above_mra():
    """5.16.5.4.a.2.ii: min OA damper open and return damper position > MRA-P for 10 min (return-fan unit)."""
    r = _oa_rig(3, 2)
    r.set("ahu.minoa_sp", 500); r.set("ahu.oa_flow", 500)
    r.set("ahu.sat_loop", 30)                       # return damper at MaxRA-P = 100 % > MRA-P 95 %
    r.run(599); assert r.get("ahu.mc_en") == 0
    r.run(3); assert r.get("ahu.mc_en") == 1
    r.set("ahu.sat_loop", 45)
    # speed lowers MRA-P: at minimum speed MRA-P = 20 %; return damper 50 % > 20 % keeps it enabled; condition irrelevant for disable
    r2 = _oa_rig(3, 2)
    r2.set("ahu.minoa_sp", 500); r2.set("ahu.sf_speed", 10); r2.set("ahu.sat_loop", 45)        # return 50 % > MRA-P 20 %
    r2.run(603); assert r2.get("ahu.mc_en") == 1


def test_minoa_dp_method_loop_5_16_4_4():
    """5.16.4 (DP): MaxRA-P modulated 100 -> 0 % to hold the DP across the minimum OA damper at MinDPsp."""
    r = _oa_rig(3, 1)
    r.set("ahu.mindp_sp", 20.0); r.set("ahu.oa_dp", 20.0); r.set("ahu.econ_hl", 1)
    r.run(1000)
    assert r.get("ahu.mc_en") == 1 and r.get("ahu.mc_ret_open") == 0 and r.get("ahu.maxra_p") == 100
    r.set("ahu.oa_dp", 8.0); r.run(300)                    # DP below setpoint: not enough outdoor air -> MaxRA-P falls
    assert r.get("ahu.maxra_p") < 100
    low = r.get("ahu.maxra_p")
    r.set("ahu.oa_dp", 40.0); r.run(900)                   # DP above setpoint: MaxRA-P rises back to 100 %
    assert r.get("ahu.maxra_p") > low and r.get("ahu.maxra_p") == 100


def test_minoa_sequence_relief_units():
    """5.16.5.4.b: relief unit: enable when min damper open and economizer position < MOA-P for 10 min."""
    r = _oa_rig(1, 2)
    r.set("ahu.minoa_sp", 500); r.set("ahu.oa_flow", 500)
    r.set("ahu.sat_loop", 30)                       # economizer at MinOA-P = 0 % < MOA-P (5 %)
    r.run(599); assert r.get("ahu.mc_en") == 0
    r.run(3); assert r.get("ahu.mc_en") == 1
    assert r.get("ahu.mc_ret_open") == 1 and r.get("ahu.ret_damper") == 100
    r.run(17); assert r.get("ahu.eco_damper") == 0
    r.run(200); assert r.get("ahu.mc_ret_open") == 0
    # economizer above MOA-P (sat_loop high) keeps it from enabling
    r = _oa_rig(1, 2)
    r.set("ahu.minoa_sp", 500); r.set("ahu.sat_loop", 55); r.run(1300)
    assert r.get("ahu.mc_en") == 0 and r.get("ahu.eco_damper") == 100


def test_minoa_common_damper_figure_5_16_6_3():
    # relief unit, reverse-acting loop (P-only via Ki = 0): output = Kp*(MinOAsp - flow); MinOA-P 0 -> 100 over 0..50, MaxRA-P 100 -> 0 over 50..100
    r = _oa_rig(1, 3)
    r.set("kp6", 1.0, "minoa"); r.set("ki6", 0.0, "minoa")
    r.set("ahu.minoa_sp", 500)
    for out, minp, maxr in ((0, 0, 100), (25, 50, 100), (50, 100, 100), (75, 100, 50), (100, 100, 0)):
        r.set("ahu.oa_flow", 500 - out); r.scans(4)
        approx(r.get("ahu.minoa_p"), minp, 1e-9, f"MinOA-P at {out}")
        approx(r.get("ahu.maxra_p"), maxr, 1e-9, f"MaxRA-P at {out}")
    # return-fan unit, direct-acting loop -> MaxRA-P (Ki = 0 -> output = 100 + Kp*(flow - setpoint))
    r = _oa_rig(3, 3)
    r.set("kp6", 1.0, "minoa"); r.set("ki6", 0.0, "minoa"); r.set("ahu.minoa_sp", 500)
    for fl, mx in ((500, 100), (470, 70), (420, 20), (300, 0), (600, 100)):
        r.set("ahu.oa_flow", fl); r.scans(4)
        approx(r.get("ahu.maxra_p"), mx, 1e-9, f"MaxRA-P at flow {fl}")
    assert r.get("ahu.minoa_p") == 0
    # loop disabled (not Occupied): MaxRA-P = 100, MinOA-P = 0
    r.set("ahu.f_occ", 0); r.scans(4)
    assert r.get("ahu.maxra_p") == 100 and r.get("ahu.minoa_p") == 0


def test_minoa_common_damper_high_limit_sequences():
    # return-fan unit: after 10 min exceeded the return damper is driven directly to MaxRA-P, economizer stays open
    r = _oa_rig(3, 3)
    r.set("kp6", 1.0, "minoa"); r.set("ki6", 0.0, "minoa"); r.set("ahu.minoa_sp", 500); r.set("ahu.oa_flow", 450)   # MaxRA-P = 50
    r.set("ahu.econ_hl", 1)
    r.run(599); assert r.get("ahu.mc_ret_direct") == 0
    r.run(3)
    assert r.get("ahu.mc_ret_direct") == 1 and r.get("ahu.ret_damper") == 50 and r.get("ahu.eco_damper") == 100
    r.set("ahu.econ_hl", 0); r.run(590); assert r.get("ahu.mc_ret_direct") == 1
    r.run(20); assert r.get("ahu.mc_ret_direct") == 0                  # released after 10 min not exceeded
    assert r.get("ahu.ret_damper") <= 50                               # limited by MaxRA-P but SAT loop controls
    # relief unit: return open, +15 s MaxOA-P = MinOA-P, +3 min return = MaxRA-P
    r = _oa_rig(1, 3)
    r.set("kp6", 1.0, "minoa"); r.set("ki6", 0.0, "minoa"); r.set("ahu.minoa_sp", 500)
    r.set("ahu.oa_flow", 475)                                          # loop output 25: MinOA-P 50 %, MaxRA-P 100 % (Figure 5.16.6.3)
    r.set("ahu.sat_loop", 55)                                          # economizer would be fully open
    r.run(300)
    approx(r.get("ahu.eco_damper"), 100.0, 1e-9)
    r.set("ahu.econ_hl", 1)
    r.run(602)
    assert r.get("ahu.mc_ret_open") == 1 and r.get("ahu.ret_damper") == 100           # i. fully open the return air damper
    approx(r.get("ahu.maxoa_p"), 100.0, 1e-9)                                           # 15 s not elapsed
    r.run(20)
    approx(r.get("ahu.maxoa_p"), 50.0, 1e-9)                                            # ii. MaxOA-P = MinOA-P
    approx(r.get("ahu.eco_damper"), 50.0, 1e-9)
    r.run(150)
    assert r.get("ahu.mc_ret_open") == 1 and r.get("ahu.mc_ret_direct") == 0
    r.run(40)
    assert r.get("ahu.mc_ret_open") == 0 and r.get("ahu.mc_ret_direct") == 1           # iii. after 3 min modulate return = MaxRA-P
    approx(r.get("ahu.ret_damper"), r.get("ahu.maxra_p"), 1e-9)
    r.set("ahu.econ_hl", 0); r.run(620)                                                 # 3. released: MaxOA-P = 100 %
    approx(r.get("ahu.maxoa_p"), 100.0, 1e-9)
    assert r.get("ahu.mc_ret_direct") == 0


def test_map_damper_legs_relief_and_return_fan():
    # relief unit (Figure 5.16.2.3-1): X1 = 30, X2 = 60 -> economizer leg 30..50.4, return leg 45..60
    r = _oa_rig(1, 2)
    r.set("ahu.minoa_sp", 0)                                            # no min OA control interference
    for x in (0, 30, 35, 40.2, 50.4, 52, 45, 52.5, 60, 80):
        r.set("ahu.sat_loop", x); r.scans(3)
        eco = min(100.0, max(0.0, (x - 30) / 20.4 * 100)) if x >= 30 else 0.0
        ret = 100.0 if x <= 45 else max(0.0, 100.0 * (60 - x) / 15)
        approx(r.get("ahu.eco_damper"), eco, 1e-6, f"eco x={x}")
        approx(r.get("ahu.ret_damper"), ret, 1e-6, f"ret x={x}")
    # return-fan unit (Figures -2/-3): economizer fully open, return falls across X1..X2
    r = _oa_rig(3, 2)
    r.set("ahu.minoa_sp", 0)
    for x in (0, 30, 40, 45, 60, 90):
        r.set("ahu.sat_loop", x); r.scans(3)
        approx(r.get("ahu.eco_damper"), 100.0, 1e-9)
        approx(r.get("ahu.ret_damper"), min(100.0, max(0.0, 100.0 * (60 - x) / 30)), 1e-6, f"RF ret x={x}")
    r.set("ahu.sf_run", 0); r.scans(3)
    assert r.get("ahu.eco_damper") == 0                                 # AHU off: economizer closed


def test_freeze1_return_fan_overrides_oa_to_minimum_5_16_12_1():
    """5.16.12.1 (p.131): stage 1 overrides the outdoor air damper to the minimum position - also for return-fan units
    (methods 3/4), whose economizer leg is otherwise 100 % open whenever the AHU is on (5.16.2.3.a)."""
    for method in (1, 2, 3, 4):
        r = Rig(["map"])
        r.set("bp_method", method, "map"); r.set("ahu.sf_run", 1); r.set("ahu.oat_valid", 1)
        r.set("ahu.sat_x1", 30); r.set("ahu.sat_x2", 60); r.set("ahu.sat_loop", 45)
        r.set("ahu.maxra_p", 100); r.set("ahu.maxoa_p", 100); r.set("ahu.minoa_p", 30); r.scans(3)
        if method >= 3:
            assert r.get("ahu.eco_damper") == 100                      # 5.16.2.3.a baseline
        r.set("ahu.frz1", 1); r.scans(3)
        assert r.get("ahu.eco_damper") == 30, method                   # minimum position, not 100 %
        r.set("ahu.frz1", 0); r.scans(3)
        if method >= 3:
            assert r.get("ahu.eco_damper") == 100


def test_map_overrides_and_arbitration():
    r = _oa_rig(1, 2)
    r.set("ahu.minoa_sp", 500); r.set("ahu.sat_loop", 55); r.scans(3)
    assert r.get("ahu.eco_damper") == 100
    r.set("ahu.econ_hl", 1); r.scans(3)                                   # 5.1.17.1: economizer disabled -> minimum, return at MaxRA-P
    assert r.get("ahu.eco_damper") == 0 and r.get("ahu.ret_damper") == 100
    r.set("ahu.econ_hl", 0); r.set("ahu.oat_valid", 0); r.scans(3)        # OAT invalid
    assert r.get("ahu.eco_damper") == 0
    r.set("ahu.oat_valid", 1); r.set("ahu.frz1", 1); r.scans(3)           # 5.16.12.1 locks out the economizer
    assert r.get("ahu.eco_damper") == 0
    assert r.get("ahu.minoa_damper") == 100                                # min OA damper keeps its minimum-OA role
    r.set("ahu.frz1", 0); r.set("ahu.frz2", 1); r.scans(3)                 # 5.16.12.2 closes BOTH
    assert r.get("ahu.eco_damper") == 0 and r.get("ahu.minoa_damper") == 0
    r.set("ahu.frz2", 0); r.set("ahu.frz3", 1); r.scans(3)                 # 5.16.12.3
    assert r.get("ahu.eco_damper") == 0 and r.get("ahu.minoa_damper") == 0 and r.get("ahu.chw_valve") == 100
    r.set("ahu.frz3", 0); r.scans(3)
    assert r.get("ahu.eco_damper") == 100 and r.get("ahu.minoa_damper") == 100
    # coil valves: SAT-loop legs from ahu_a, commissioning forcing 5.16.15, freeze adds heat
    r.set("ahu.htg_coil_loop", 40); r.set("ahu.clg_coil_loop", 30); r.scans(3)
    assert r.get("ahu.hw_valve") == 40 and r.get("ahu.chw_valve") == 30
    r.set("cx_hw_open", 1, "map"); r.set("cx_chw_closed", 1, "map"); r.scans(3)
    assert r.get("ahu.hw_valve") == 100 and r.get("ahu.chw_valve") == 0
    r.set("cx_hw_open", 0, "map"); r.set("cx_hw_closed", 1, "map"); r.set("cx_chw_closed", 0, "map"); r.set("cx_chw_open", 1, "map"); r.scans(3)
    assert r.get("ahu.hw_valve") == 0 and r.get("ahu.chw_valve") == 100
    r.set("ahu.frz_hw_cmd", 65); r.scans(3)
    assert r.get("ahu.hw_valve") == 65                                      # freeze protection wins over forced closed
    # min OA control overrides
    r2 = Rig(["map"])
    r2.set("bp_method", 1, "map"); r2.set("ahu.sf_run", 1); r2.set("ahu.oat_valid", 1); r2.set("ahu.sat_x1", 30); r2.set("ahu.sat_x2", 60)
    r2.set("ahu.maxra_p", 100); r2.set("ahu.maxoa_p", 100)
    r2.set("ahu.sat_loop", 40); r2.set("ahu.mc_ret_open", 1); r2.set("ahu.mc_eco_close", 1); r2.scans(3)
    assert r2.get("ahu.ret_damper") == 100 and r2.get("ahu.eco_damper") == 0
    r2.set("ahu.mc_ret_open", 0); r2.set("ahu.mc_ret_direct", 1); r2.set("ahu.maxra_p", 35); r2.scans(3)
    assert r2.get("ahu.ret_damper") == 35


# =================================================================================================================
# building pressure / relief / return fan (5.16.8-5.16.11)
# =================================================================================================================
def _bp_rig(method, bp=12.0, **kw):
    r = Rig(["bp"], **kw)
    r.set("bp_method", method, "bp")
    r.set("ahu.sf_run", 0); r.set("ahu.bldg_dp1", bp); r.set("ahu.bldg_dp2", bp)
    r.scans(3)                                  # preload the 5-minute window while the supply fan is off
    r.set("ahu.sf_run", 1)
    r.scans(2)
    return r


def test_bp_time_average_5min_15s():
    """5.16.9.5 / 5.16.10.4: 20 samples at 15 s (5-minute sliding window); highest of the averaged sensors."""
    r = _bp_rig(1, 10.0)
    approx(r.get("ahu.bldg_dp"), 10.0, 1e-9)
    r.set("ahu.bldg_dp1", 30.0)
    pulse = r.pid("p15", "bp")
    last, k = 0, 0
    for _ in range(400):
        r.scans(1)
        v = r.sim.get(pulse)
        if v and not last:
            k += 1
            approx(r.get("ahu.bldg_dp"), 10.0 + 20.0 * min(k, 20) / 20.0, 1e-9, f"after {k} samples")
        last = v
    assert k >= 20                                   # window fully replaced
    approx(r.get("ahu.bldg_dp"), 30.0, 1e-9)
    # second sensor: highest of the averages (5.16.9.5.a)
    r.set("use_bp2", 1, "bp"); r.set("ahu.bldg_dp2", 50.0)
    r.run(400)
    approx(r.get("ahu.bldg_dp"), 50.0, 1e-9)
    r.set("ahu.bldg_dp2", 5.0); r.run(400)
    approx(r.get("ahu.bldg_dp"), 30.0, 1e-9)
    # sampling period: pulse spacing is 15 s + one scan (1 scan = PT cycle, ~0.2 s on the Proton) - recorded in the matrix
    spacing = []
    last = 0; t0 = None
    for i in range(80):
        r.scans(1)
        v = r.sim.get(pulse)
        if v and not last:
            if t0 is not None:
                spacing.append(i - t0)
            t0 = i
        last = v
    assert spacing and all(s == 16 for s in spacing), spacing


def test_bp_relief_damper_without_fan_5_16_8():
    kp, bias = 5.0, 0.0
    for bp, exp in ((10, 0), (12, 0), (14, 10), (20, 40), (40, 100)):
        r = _bp_rig(1, bp)
        approx(r.get("ahu.exh_damper"), min(100.0, max(0.0, bias + kp * (bp - 12))), 1e-9, f"bp {bp}")
        approx(r.get("ahu.exh_damper"), exp, 1e-9)
    r = _bp_rig(1, 40)
    r.set("ahu.sf_run", 0); r.scans(2)
    assert r.get("ahu.exh_damper") == 0                          # 5.16.8.1/.2: disabled and closed when the supply fan is not proven
    # setpoint 12 Pa (0.05 in. wc) is the default
    assert r.sim.get(r.pid("bldg_sp", "bp")) == 12


def test_bp_return_fan_direct_building_pressure_5_16_10():
    # exhaust dampers 0..50 % loop -> 0..100 % open; 51..100 % resets RFDSP RFDSPmin@50 -> RFDSPmax@100
    for bp, loop_out in ((12, 0), (17, 25), (22, 50), (27, 75), (32, 100), (60, 100)):
        r = _bp_rig(3, bp)
        r.set("ahu.rf_status", 1); r.set("ahu.minoa_open", 1); r.scans(3)
        approx(r.get("ahu.bp_loop"), min(100.0, loop_out), 1e-9, f"loop at {bp}")
        approx(r.get("ahu.exh_damper"), min(100.0, loop_out * 2.0), 1e-9)
        approx(r.get("ahu.rfdsp_sp"), 50 + (max(50.0, min(100.0, loop_out)) - 50) / 50.0 * (250 - 50), 1e-9)
    # RFDSPmin shall be no less than 2.4 Pa (3.2.1.4.a)
    r = _bp_rig(3, 12)
    r.set("rfdsp_min", 1.0, "bp"); r.set("ahu.rf_status", 1); r.set("ahu.minoa_open", 1); r.scans(3)
    approx(r.get("ahu.rfdsp_sp"), 2.4, 1e-9)
    # enable: supply and return fans proven ON and minimum OA damper open (else exhaust closed, loop 0)
    r = _bp_rig(3, 40)
    r.scans(3); assert r.get("ahu.exh_damper") == 0 and r.get("ahu.bp_loop") == 0
    r.set("ahu.rf_status", 1); r.scans(3); assert r.get("ahu.exh_damper") == 0         # min OA damper still closed
    r.set("ahu.minoa_open", 1); r.scans(3); assert r.get("ahu.exh_damper") == 100
    # return fan runs whenever the supply fan is proven ON; speed holds the discharge static pressure (5.16.10.2/.3)
    assert r.get("ahu.rf_cmd") == 1
    r.set("ahu.rf_dsp", 0.0); r.run(600)
    assert r.get("ahu.rf_speed") == 100                          # below setpoint: speed up
    r.set("ahu.rf_dsp", 900.0); r.run(1200)
    approx(r.get("ahu.rf_speed"), 10.0, 1e-9)                    # above setpoint: down to minimum speed
    r.set("ahu.sf_run", 0); r.scans(2)
    assert r.get("ahu.rf_cmd") == 0 and r.get("ahu.rf_speed") == 0


def test_bp_return_fan_airflow_tracking_5_16_11():
    r = _bp_rig(4, 12)
    r.set("ahu.frac_a", 0.5); r.set("ahu.vent_t24", 0); r.set("ahu.rf_status", 1)
    r.scans(3)
    approx(r.get("ahu.srdiff_star"), 100 * 0.5, 1e-9)            # 5.16.11.2.a  S-R-DIFF x occupied area fraction
    r.set("vent_t24", 1, "bp"); r.set("ahu.frac_v", 0.2); r.scans(3)
    approx(r.get("ahu.srdiff_star"), 100 * 0.2, 1e-9)            # 5.16.11.2.b  Title 24 variant
    r.set("ahu.frac_v", 0.0); r.scans(3)
    approx(r.get("ahu.srdiff_star"), 0.0, 1e-9)                  # zero when no zone is Occupied
    r.set("vent_t24", 0, "bp"); r.set("ahu.frac_a", 0.5); r.scans(3)
    # 5.16.11.3: return flow = supply - S-R-DIFF*  (target 950 - 50 = 900)
    r.set("ahu.vps", 950); r.set("ahu.rf_flow", 700); r.run(900)
    assert r.get("ahu.rf_speed") == 100
    r.set("ahu.rf_flow", 1200); r.run(1800)
    approx(r.get("ahu.rf_speed"), 10.0, 1e-9)
    # 5.16.11.4: reverse-acting P-only limit on supply fan speed, setpoint Vrf-max + S-R-DIFF*
    r.set("ahu.vps", 1050); r.scans(3); approx(r.get("ahu.sf_speed_max"), 100.0, 1e-9)     # at setpoint 1000+50
    r.set("ahu.vps", 1250); r.scans(3); approx(r.get("ahu.sf_speed_max"), 100 - 0.1 * 200, 1e-9)
    r.set("ahu.vps", 3000); r.scans(3); approx(r.get("ahu.sf_speed_max"), 0.0, 1e-9)
    r.set("ahu.sf_speed", 80); r.set("ahu.vps", 1250); r.scans(3)
    approx(r.get("ahu.sf_speed_lim"), 80.0, 1e-9)                                  # command below the limit passes
    r.set("ahu.sf_speed", 95); r.scans(3)
    approx(r.get("ahu.sf_speed_lim"), 80.0, 1e-9)                                  # 5.16.11.4 limit applied (100 - 0.1 x 200)
    # 5.16.11.5: exhaust enabled with supply and return fans proven, inverse of the return damper
    r.set("ahu.ret_damper", 30); r.scans(3); approx(r.get("ahu.exh_damper"), 70.0, 1e-9)
    r.set("ahu.rf_status", 0); r.scans(3); assert r.get("ahu.exh_damper") == 0
    r.set("ahu.rf_status", 1); r.set("ahu.sf_run", 0); r.scans(3); assert r.get("ahu.exh_damper") == 0


class ReliefRef:
    """5.16.9.7 staging reference (2 fans), stepwise, written from the text. loop = P-only loop output (0..100)."""
    def __init__(self, rmin=20.0, up=15.0, t_up=420, t_dn=300, t_s0=300, shared=True):
        self.rmin, self.up, self.t_up, self.t_dn, self.t_s0, self.shared = rmin, up, t_up, t_dn, t_s0, shared
        self.stage = 0
        self.tu = self.td = self.t0 = 0
        self.s0_open = False
        self.lead_b = False
        self.hours = [0.0, 0.0]
        self.on = [False, False]

    def step(self, loop, sf, alarm=(0, 0), status=(1, 1)):
        if not sf:
            self.stage = 0; self.tu = self.td = self.t0 = 0; self.s0_open = False
            self.on = [False, False]
            return dict(stage=0, cmd=(0, 0), dmp=(0, 0), speed=0.0)
        # stage 0 (barometric): open above 5 %, close after loop at 0 % for 5 minutes (a)
        self.t0 = self.t0 + 1 if loop <= 0 else 0
        if loop > 5:
            self.s0_open = True
        if self.t0 >= self.t_s0:
            self.s0_open = False
        # stage up (b)
        if loop > self.rmin + self.up and self.stage < 2:
            self.tu += 1
        else:
            self.tu = 0
        # stage down (c)
        if loop < self.rmin and self.stage > 0:
            self.td += 1
        else:
            self.td = 0
        new = self.stage
        if self.tu >= self.t_up:
            new += 1; self.tu = 0
        if self.td >= self.t_dn:
            new -= 1; self.td = 0
        self.stage = max(0, min(2, new))
        # fan i is stage >= position in staging order; lead/lag by Staging Runtime when both on or both off (5.1.15.3)
        both_same = self.on[0] == self.on[1]
        if both_same:
            if self.hours[0] > self.hours[1]:
                self.lead_b = True
            elif self.hours[1] > self.hours[0]:
                self.lead_b = False
        pos = (2 if self.lead_b else 1, 1 if self.lead_b else 2)
        cmd = tuple(int(self.stage >= p) for p in pos)
        self.on = [bool(c) for c in cmd]
        for i in (0, 1):
            if cmd[i]:
                self.hours[i] += 1 / 3600.0
        dmp = []
        for i in (0, 1):
            o = (self.stage == 0 and self.s0_open) or cmd[i] or (not self.shared and self.stage >= 1)
            if alarm[i] and not status[i] and self.stage > 0:
                o = False
            dmp.append(int(bool(o)))
        spd = max(loop, self.rmin) if any(cmd) else 0.0
        return dict(stage=self.stage, cmd=cmd, dmp=tuple(dmp), speed=spd)


def _relief_run(r, ref, bp, secs, alarm=(0, 0), status=(1, 1), check=True):
    r.set("ahu.bldg_dp1", bp); r.set("ahu.bldg_dp2", bp)
    r.set("ahu.rlf_alarm1", alarm[0]); r.set("ahu.rlf_alarm2", alarm[1])
    r.set("ahu.rlf_status1", status[0]); r.set("ahu.rlf_status2", status[1])
    prev = None
    for _ in range(secs):
        r.scans(1)
        loop = r.get("ahu.bp_loop")
        cur = ref.step(loop, True, alarm, status)
        got = dict(stage=int(r.get("ahu.rlf_stage")), cmd=(int(r.get("ahu.rlf_cmd1")), int(r.get("ahu.rlf_cmd2"))),
                   dmp=(int(r.get("ahu.rlf_damper1")), int(r.get("ahu.rlf_damper2"))))
        if check:
            ok = lambda e: e["stage"] == got["stage"] and e["cmd"] == got["cmd"] and e["dmp"] == got["dmp"]
            assert ok(cur) or (prev is not None and ok(prev)), (cur, prev, got, loop)
        prev = cur
    return prev


def test_bp_relief_fan_staging_5_16_9():
    r = _bp_rig(2, 12.0)
    ref = ReliefRef()
    r.set("ahu.rlf_status1", 1); r.set("ahu.rlf_status2", 1)
    # loop 0: stage 0, dampers closed
    _relief_run(r, ref, 12.0, 20)
    assert r.get("ahu.rlf_stage") == 0 and r.get("ahu.rlf_damper1") == 0
    # loop above 5 %: barometric relief (stage 0) dampers open, no fans, until 7 min at > min + 15 %
    bp_for = lambda out: 12.0 + out / 5.0                         # loop = Kp (5 %/Pa) x (bp - 12)
    _relief_run(r, ref, bp_for(30), 330)                          # average settles to 30 %: above 5 % but below 35 %
    assert r.get("ahu.rlf_stage") == 0 and r.get("ahu.rlf_damper1") == 1 and r.get("ahu.rlf_damper2") == 1
    assert r.get("ahu.rlf_cmd1") == 0
    # loop 60 % (> 20 + 15): first fan after 7 minutes, second after another 7 minutes
    _relief_run(r, ref, bp_for(60), 330)
    st = _relief_run(r, ref, bp_for(60), 1200)
    assert r.get("ahu.rlf_stage") == 2 and r.get("ahu.rlf_cmd1") == 1 and r.get("ahu.rlf_cmd2") == 1
    approx(r.get("ahu.rlf_speed"), 60.0, 1e-6, "same speed signal for all operating fans")
    # loop 10 % (below the 20 % minimum speed): one fan off after 5 min, the lag first, then the other
    _relief_run(r, ref, bp_for(10), 330)
    _relief_run(r, ref, bp_for(10), 700)
    assert r.get("ahu.rlf_stage") == 0
    assert r.get("ahu.rlf_cmd1") == 0 and r.get("ahu.rlf_cmd2") == 0
    approx(r.get("ahu.rlf_speed"), 0.0, 1e-9)
    # loop to 0 % for 5 minutes closes the stage 0 dampers
    _relief_run(r, ref, 12.0, 330)
    _relief_run(r, ref, 12.0, 330)
    assert r.get("ahu.rlf_damper1") == 0 and r.get("ahu.rlf_damper2") == 0


def test_bp_relief_fan_exact_timers_and_leadlag():
    # exact timer behaviour: preloaded average (supply fan off first), loop = 60 %
    r = _bp_rig(2, 24.0)                                           # loop = 5 x (24 - 12) = 60 %
    r.set("ahu.rlf_status1", 1); r.set("ahu.rlf_status2", 1)
    r.run(414); assert r.get("ahu.rlf_stage") == 0                  # 7 minutes = 420 s
    r.run(8); assert r.get("ahu.rlf_stage") == 1
    assert r.get("ahu.rlf_cmd1") == 1 and r.get("ahu.rlf_cmd2") == 0 # fan 1 is lead initially
    r.run(410); assert r.get("ahu.rlf_stage") == 1
    r.run(12); assert r.get("ahu.rlf_stage") == 2
    # shared inlet plenum: with one fan running the non-operating fan's damper is closed (5.16.9.7.b.1)
    r2 = _bp_rig(2, 24.0)
    r2.set("ahu.rlf_status1", 1); r2.set("ahu.rlf_status2", 1)
    r2.run(425)
    assert r2.get("ahu.rlf_stage") == 1 and r2.get("ahu.rlf_damper1") == 1 and r2.get("ahu.rlf_damper2") == 0
    # no common plenum: non-operating fan's damper stays open while the supply fan is proven ON (5.16.9.7.b.2)
    r3 = _bp_rig(2, 24.0)
    r3.set("shared_plenum", 0, "bp"); r3.set("ahu.rlf_status1", 1); r3.set("ahu.rlf_status2", 1)
    r3.run(425)
    assert r3.get("ahu.rlf_stage") == 1 and r3.get("ahu.rlf_damper2") == 1
    # 5.16.9.8: fan in Level 2 alarm with status OFF: discharge damper closed above stage 0
    r3.set("ahu.rlf_alarm1", 1); r3.set("ahu.rlf_status1", 0); r3.scans(3)
    assert r3.get("ahu.rlf_damper1") == 0
    # lead/lag (5.16.9.2 / 5.1.15.3): fan 1 ran more hours; after both are off the order flips so fan 2 leads
    r4 = _bp_rig(2, 24.0)
    r4.set("ahu.rlf_status1", 1); r4.set("ahu.rlf_status2", 1)
    r4.run(500)                                                     # stage 1 (fan 1 only, ~80 s)
    assert r4.get("ahu.rlf_cmd1") == 1 and r4.get("ahu.rlf_cmd2") == 0
    r4.set("ahu.bldg_dp1", 12.0); r4.set("ahu.bldg_dp2", 12.0)
    r4.run(330 + 330)                                               # loop -> 0 %: stage down after 5 min below minimum speed
    assert r4.get("ahu.rlf_stage") == 0
    r4.set("ahu.bldg_dp1", 24.0); r4.set("ahu.bldg_dp2", 24.0)
    r4.run(330 + 430)
    assert r4.get("ahu.rlf_stage") == 1 and r4.get("ahu.rlf_cmd2") == 1 and r4.get("ahu.rlf_cmd1") == 0   # fan 2 is now lead
    # staging runtime reset (5.1.15.2.b operator reset) is accepted
    r4.set("ahu.rlf_rt_reset", 1); r4.scans(2); r4.set("ahu.rlf_rt_reset", 0)


# =================================================================================================================
# plant requests (5.16.16) and request-hours (5.1.14.2)
# =================================================================================================================
def _req_rig(**kw):
    r = Rig(["req"], **kw)
    r.set("ahu.sf_run", 1); r.set("ahu.f_un", 0); r.set("ahu.has_htg", 1); r.set("ahu.system_ok", 1)
    r.set("ahu.sat_sp", 13.0); r.set("ahu.sat", 13.0)
    return r


class ReqRef:
    """5.16.16 reference (1 s steps). Else-if chains with the valve hysteresis (95 % on, 85 % off) and plant requests (95 / 10)."""
    def __init__(self):
        self.c3 = self.c2 = self.h3 = self.h2 = 0
        self.vc = self.vh = self.pc = self.ph = False

    def step(self, sat, sp, cv, hv):
        e = sat - sp
        self.c3 = self.c3 + 1 if e > 3 else 0
        self.c2 = self.c2 + 1 if e > 2 else 0
        self.h3 = self.h3 + 1 if (sp - sat) > 17 else 0
        self.h2 = self.h2 + 1 if (sp - sat) > 8 else 0
        if cv > 95: self.vc = True
        elif cv < 85: self.vc = False
        if hv > 95: self.vh = True
        elif hv < 85: self.vh = False
        if cv > 95: self.pc = True
        elif cv < 10: self.pc = False
        if hv > 95: self.ph = True
        elif hv < 10: self.ph = False
        chw = 3 if self.c3 >= 120 else 2 if self.c2 >= 120 else 1 if self.vc else 0
        hw = 3 if self.h3 >= 300 else 2 if self.h2 >= 300 else 1 if self.vh else 0
        return chw, hw, int(self.pc), int(self.ph)


def test_requests_5_16_16_timelines():
    r = _req_rig(); ref = ReqRef()
    script = [(13 + 1.0, 0, 0, 100), (13 + 3.5, 0, 0, 130), (13 + 2.5, 0, 0, 130), (13 + 0.5, 96, 0, 30), (13, 90, 0, 30),
              (13, 84, 0, 30), (13, 50, 96, 30), (13, 50, 90, 30), (13, 50, 84, 30), (13, 5, 5, 30),
              (13 - 18, 0, 0, 330), (13 - 9, 0, 0, 330), (13, 0, 97, 30), (13, 0, 88, 30), (13, 0, 8, 30)]
    for sat, cv, hv, secs in script:
        r.set("ahu.sat", sat); r.set("ahu.chw_valve", cv); r.set("ahu.hw_valve", hv)
        for _ in range(secs):
            r.scans(1)
            e = ref.step(sat, 13.0, cv, hv)
            got = (int(r.get("ahu.r_chw")), int(r.get("ahu.r_hw")), int(r.get("ahu.r_chw_plant")), int(r.get("ahu.r_hw_plant")))
            assert got == e, (sat, cv, hv, got, e)
    # explicit numbers from the standard: 3 K / 2 K for 2 min; 17 K / 8 K for 5 min; 95 % / 85 %; plant 95 % / 10 %
    r = _req_rig()
    r.set("ahu.sat", 16.1); r.run(118); assert r.get("ahu.r_chw") == 0
    r.run(4); assert r.get("ahu.r_chw") == 3
    r.set("ahu.sat", 15.5); r.scans(2); assert r.get("ahu.r_chw") == 2
    r.set("ahu.sat", 13); r.scans(2); assert r.get("ahu.r_chw") == 0
    r.set("ahu.sat", 13 - 17.5); r.run(298); assert r.get("ahu.r_hw") == 0
    r.run(4); assert r.get("ahu.r_hw") == 3
    # importance multiplier (5.1.14.2.c), fan gate, no heating coil
    r.set("mult_hw", 2, "req"); r.scans(2); assert r.get("ahu.r_hw") == 6
    r.set("mult_hw", 0, "req"); r.scans(2); assert r.get("ahu.r_hw") == 0
    r.set("mult_hw", 1, "req"); r.set("ahu.sf_run", 0); r.scans(2)
    assert r.get("ahu.r_hw") == 3                         # literal reading: no fan condition in 5.16.16 (gate_fan = 0 default)
    r.set("gate_fan", 1, "req"); r.scans(2); assert r.get("ahu.r_hw") == 0 and r.get("ahu.r_chw") == 0
    r.set("gate_fan", 0, "req")
    r.set("ahu.sf_run", 1); r.set("ahu.has_htg", 0); r.run(400); assert r.get("ahu.r_hw") == 0
    # freeze protection: two or more HW plant requests and an active plant (5.16.12.1/.3)
    r.set("ahu.has_htg", 1); r.set("ahu.sat", 13.0); r.set("ahu.frz_hw_req", 2); r.set("ahu.frz1", 1); r.scans(3)
    assert r.get("ahu.r_hw") == 2 and r.get("ahu.r_hw_plant") == 1
    # stage 3 alone (freeze-stat trip with warm SAT, stage 1 inactive) must also raise the plant request (5.16.12.3 / 5.16.16.4)
    r.set("ahu.frz1", 0); r.scans(3)
    assert r.get("ahu.r_hw_plant") == 0
    r.set("ahu.frz3", 1); r.scans(3)
    assert r.get("ahu.r_hw") == 2 and r.get("ahu.r_hw_plant") == 1
    r.set("ahu.frz3", 0); r.set("ahu.frz_hw_req", 0); r.scans(3)


def test_request_hours_5_1_14_2():
    r = _req_rig(dt=5.0)
    r.set("ahu.sat", 16.1)                              # CHW: 3 requests after 2 min
    r.run(3600)
    # accumulate x/60 h per x = 5 min tick while SystemOK: 3 requests * (5/60) h * ticks (after the first 2 minutes)
    acc = r.get("ahu.rh_chw")
    ticks = round(acc / (3 * 5 / 60.0))
    assert 10 <= ticks <= 12, (acc, ticks)
    run_h = 1.0
    approx(r.get("ahu.cum_chw"), acc / run_h * 100.0, 1.0, "Cum%-Request-Hours")
    # SystemOK FALSE stops accumulation
    r.set("ahu.system_ok", 0); a0 = r.get("ahu.rh_chw"); r.run(900)
    approx(r.get("ahu.rh_chw"), a0, 1e-9)
    r.set("ahu.system_ok", 1)
    # Level 4 condition: multiplier > 0, Cum% > 70 and run-hours > 40 (force the runtime counter)
    assert r.get("ahu.rh_cond_chw") == 0                # run-hours still ~1.3 h
    for (pn, seq), st in r.sim.state.items():
        if "h" in st:
            st["h"] = 50.0
    r.scans(3)
    assert r.get("ahu.rh_cond_chw") == 0                # Cum% only ~5 %
    r.set("ahu.rh_chw", 40.0); r.scans(3)               # 40 request-hours / 50 run-hours = 80 % > 70 %
    assert r.get("ahu.rh_cond_chw") == 1
    r.set("mult_chw", 0, "req"); r.scans(3); assert r.get("ahu.rh_cond_chw") == 0
    r.set("mult_chw", 1, "req"); r.scans(3)
    # reset: automatic above 400 run-hours, or by the operator
    for (pn, seq), st in r.sim.state.items():
        if "h" in st:
            st["h"] = 401.0
    r.scans(3)
    assert r.get("ahu.rh_chw") < 0.3 and r.get("ahu.rh_cond_chw") == 0      # accumulator restarted (at most one tick since reset)
    r.run(900); assert r.get("ahu.rh_chw") > 0.3
    r.set("ahu.rh_reset", 1); r.scans(1); r.set("ahu.rh_reset", 0)
    assert r.get("ahu.rh_chw") == 0


# =================================================================================================================
# alarms (5.16.13), alarm rules (5.1.12), suppression (5.1.19)
# =================================================================================================================
class AlarmRef:
    """5.1.12 reference for one alarm: entry delay -> exit hysteresis (default 5 s) -> post-exit suppression
    (L1 0, L2 5 min, L3 24 h, L4 7 d) ; maintenance mode and hierarchical suppression gate the announcement;
    L1/L2 latch until acknowledged. Written from the text of 5.1.12.2-5.1.12.5 and 5.1.19.5."""
    POST = {1: 0, 2: 300, 3: 86400, 4: 604800}

    def __init__(self, level, entry, exit_=5, dt=1):
        self.level, self.entry, self.exit_, self.dt = level, entry, exit_, dt
        self.on = self.latched = False
        self.t_entry = self.t_exit = self.t_post = 0.0
        self.in_post = False

    def step(self, cond, ack=False, maint=False, hier=False):
        dt = self.dt
        if self.in_post:
            self.t_post -= dt
            if self.t_post <= 0:
                self.in_post = False
        armed = cond and not self.in_post
        self.t_entry = self.t_entry + dt if armed else 0.0
        if self.t_entry >= self.entry:
            self.t_exit = 0.0
            if not self.on:
                self.on = True
        elif self.on:
            self.t_exit += dt
            if self.t_exit >= self.exit_:
                self.on = False
                self.in_post = self.POST[self.level] > 0
                self.t_post = self.POST[self.level]
        ann = self.on and not (maint and self.level != 1) and not hier
        if ann:
            self.latched = True
        elif ack and not ann:
            self.latched = False
        out = self.latched if self.level in (1, 2) else ann
        return out, self.on


def _alarm_rig(**kw):
    r = Rig(["alarm"], **kw)
    r.set("ahu.sf_run", 1); r.set("ahu.sf_cmd", 1); r.set("ahu.sf_status", 1)
    r.set("ahu.sat", 13); r.set("ahu.sat_sp", 13); r.set("ahu.dsp", 120); r.set("ahu.dsp_sp", 120)
    r.set("bp_method", 1, "alarm"); r.set("ahu.bldg_dp", 12)
    r.set("ahu.system_ok", 1)
    return r


def test_alarm_rules_5_1_12_fan_alarm_5_16_13_2():
    r = _alarm_rig()
    ref = AlarmRef(2, 15)
    script = [(1, 0, 14, 0, 0), (1, 1, 5, 0, 0), (1, 0, 20, 0, 0), (1, 0, 3, 0, 0), (1, 1, 2, 0, 0), (1, 0, 6, 0, 0), (1, 1, 20, 0, 0),
              (1, 1, 5, 1, 0), (1, 1, 5, 0, 0), (1, 0, 20, 0, 0), (1, 1, 6, 0, 0), (1, 1, 20, 0, 0), (1, 0, 20, 0, 0), (1, 1, 280, 0, 0),
              (1, 0, 20, 0, 0), (1, 1, 10, 0, 0), (1, 0, 20, 0, 0), (1, 0, 20, 0, 1), (1, 1, 10, 0, 1), (1, 1, 10, 1, 0)]
    prev = None
    for cmd, st, secs, ack, maint in script:
        r.set("ahu.sf_cmd", cmd); r.set("ahu.sf_status", st); r.set("ahu.alm_ack", ack); r.set("ahu.maint", maint)
        r.set("ahu.sf_run", 1 if (cmd and st) else 0)
        cond = bool(cmd and not st)
        for _ in range(secs):
            r.scans(1)
            e = ref.step(cond, bool(ack), bool(maint))
            got = (int(r.get("alarm.ahu_a_fan_start")), int(r.get("alarm.ahu_a_fan_start_log")))
            assert got == (int(e[0]), int(e[1])) or (prev is not None and got == (int(prev[0]), int(prev[1]))), (cmd, st, ack, maint, got, e)
            prev = e


def test_alarm_defaults_5_1_12_levels_latching_suppression():
    r = _alarm_rig()
    P = lambda k: r.sim.get(r.pid(k, "alarm"))
    # Level 2: latching, 5-minute post-exit suppression; Level 3: non-latching, 24 h; Level 4: non-latching, 7 d; exit hysteresis 5 s
    for key, lat, post in (("a_fan_start", 1, 300), ("a_frz3", 1, 300), ("a_rf_start", 1, 300), ("a_bp_hi", 0, 86400), ("a_frz2", 0, 86400),
                           ("a_fan_stop", 0, 604800), ("a_maint", 0, 604800), ("a_filter", 0, 604800), ("a_bp_lo", 0, 604800),
                           ("a_rh_chw", 0, 604800), ("a_rh_hw", 0, 604800)):
        assert P(key + "_lat") == lat, key
        assert P(key + "_post") == post, key
        assert P(key + "_exit") == 5, key
    # entry delays: fan 15 s, filter 10 min, building pressure 5 min, maintenance interval 1500 h
    assert P("a_fan_start_entry") == 15 and P("a_fan_stop_entry") == 15 and P("a_filter_entry") == 600
    assert P("a_bp_hi_entry") == 300 and P("a_bp_lo_entry") == 300 and P("maint_h") == 1500


def test_alarm_fan_stop_level4_and_maintenance_mode():
    r = _alarm_rig()
    r.set("ahu.sf_cmd", 0); r.set("ahu.sf_status", 1); r.set("ahu.sf_run", 0)
    r.run(14); assert r.get("alarm.ahu_a_fan_stop") == 0
    r.run(3); assert r.get("alarm.ahu_a_fan_stop") == 1                       # commanded off, status on: Level 4 after 15 s
    r.set("ahu.sf_status", 0); r.run(10); assert r.get("alarm.ahu_a_fan_stop") == 0     # non-latching
    # maintenance mode suppresses the announcement (5.1.12.2.a); the alarm is still logged
    r = _alarm_rig(); r.set("ahu.maint", 1)
    r.set("ahu.sf_cmd", 1); r.set("ahu.sf_status", 0); r.set("ahu.sf_run", 0); r.run(20)
    assert r.get("alarm.ahu_a_fan_start") == 0 and r.get("alarm.ahu_a_fan_start_log") == 1
    # daily reminder (5.1.12.2.b): Level 3 while still in maintenance mode, at the scheduled trigger
    r.set("ahu.maint_daily", 1); r.scans(2); assert r.get("alarm.ahu_a_maint_daily") == 1
    r.set("ahu.maint", 0); r.scans(2); assert r.get("alarm.ahu_a_maint_daily") == 0


def test_alarm_post_exit_suppression_l3_24h():
    r = _alarm_rig(dt=600.0)                                  # 10-minute scans so 24 h = 144 scans
    r.set("ahu.bldg_dp", 30.0)
    r.run(1200); assert r.get("alarm.ahu_a_bp_hi") == 1            # > 25 Pa for 5 minutes: Level 3
    r.set("ahu.bldg_dp", 12.0); r.run(1200); assert r.get("alarm.ahu_a_bp_hi") == 0      # non-latching, exits after the 5 s hysteresis
    r.set("ahu.bldg_dp", 30.0)
    r.run(600 * 100); assert r.get("alarm.ahu_a_bp_hi") == 0       # inside the 24 h suppression window
    r.run(600 * 60); assert r.get("alarm.ahu_a_bp_hi") == 1        # window expired


def test_alarm_building_pressure_filter_freeze_maintenance_interval():
    r = _alarm_rig()
    r.set("ahu.bldg_dp", 25.5); r.run(298); assert r.get("alarm.ahu_a_bp_hi") == 0
    r.run(4); assert r.get("alarm.ahu_a_bp_hi") == 1
    r.set("ahu.bldg_dp", 25.0); r.run(8); assert r.get("alarm.ahu_a_bp_hi") == 0           # not MORE than 25 Pa
    r2 = _alarm_rig(); r2.set("ahu.bldg_dp", -1.0); r2.run(298); assert r2.get("alarm.ahu_a_bp_lo") == 0
    r2.run(4); assert r2.get("alarm.ahu_a_bp_lo") == 1                                     # < 0 Pa for 5 min: Level 4
    r2.set("bp_method", 4, "alarm"); r2.run(20); assert r2.get("alarm.ahu_a_bp_lo") == 0   # no building pressure sensor in method 4 -> not evaluated
    # filter: larger of DP100*x^1.4 and 12.5 Pa, only above 20 % airflow, 10 minutes
    r = _alarm_rig()
    r.set("des_flow", 1000, "alarm"); r.set("dp100", 250, "alarm")
    for x in (0.5, 1.0):
        r.set("ahu.vps", 1000 * x); r.scans(3)
        approx(r.get("ahu.filter_lim"), 250 * x ** 1.4, 1e-6, f"limit at x={x}")           # exact at the breakpoints
    r.set("ahu.vps", 1000 * 0.2); r.scans(3)
    approx(r.get("ahu.filter_lim"), max(250 * 0.2 ** 1.4, 12.5), 1e-6)
    worst = 0.0
    xx = 0.2
    while xx <= 1.2 + 1e-9:
        r.set("ahu.vps", 1000 * xx); r.scans(3)
        exact = 250 * xx ** 1.4
        worst = max(worst, abs(r.get("ahu.filter_lim") - exact) / exact)
        xx += 0.013
    assert worst < 0.005, worst                                                          # piecewise-linear x^1.4: < 0.5 % (matrix: PARTIAL)
    r.set("ahu.vps", 500); r.scans(3)
    lim = r.get("ahu.filter_lim")
    r.set("ahu.filter_dp", lim + 1); r.run(598); assert r.get("alarm.ahu_a_filter") == 0
    r.run(4); assert r.get("alarm.ahu_a_filter") == 1
    r.set("ahu.filter_dp", lim - 1); r.run(8); assert r.get("alarm.ahu_a_filter") == 0
    r.set("ahu.filter_dp", 1000); r.set("ahu.vps", 150); r.run(800); assert r.get("alarm.ahu_a_filter") == 0   # airflow below 20 %
    r.set("use_speed", 1, "alarm"); r.set("ahu.sf_speed", 50); r.scans(3)
    approx(r.get("ahu.filter_lim"), 250 * 0.5 ** 1.4, 1e-6, "fan speed used when airflow is not known")
    # 12.5 Pa floor
    r = _alarm_rig(); r.set("dp100", 20, "alarm"); r.set("ahu.vps", 250); r.scans(3)
    approx(r.get("ahu.filter_lim"), 12.5, 1e-9)
    # freeze alarms: stage 2 Level 3 (non-latching), stage 3 Level 2 (latching)
    r = _alarm_rig(); r.set("ahu.frz2", 1); r.scans(3); assert r.get("alarm.ahu_a_frz2") == 1
    r.set("ahu.frz2", 0); r.run(8); assert r.get("alarm.ahu_a_frz2") == 0
    r.set("ahu.frz3", 1); r.scans(3); assert r.get("alarm.ahu_a_frz3") == 1
    r.set("ahu.frz3", 0); r.run(10); assert r.get("alarm.ahu_a_frz3") == 1                      # latched
    r.set("ahu.alm_ack", 1); r.scans(3); assert r.get("alarm.ahu_a_frz3") == 0
    # maintenance interval: 1500 h; the count restarts when the alarm is acknowledged
    r = _alarm_rig()
    for (pn, seq), st in r.sim.state.items():
        pass
    r.scans(2)
    for (pn, seq), st in list(r.sim.state.items()):
        if "h" in st:
            st["h"] = 1499.9
    r.scans(1)
    assert r.get("alarm.ahu_a_maint") == 0
    for (pn, seq), st in list(r.sim.state.items()):
        if "h" in st:
            st["h"] = 1500.5
    r.scans(2); assert r.get("alarm.ahu_a_maint") == 1
    r.set("ahu.alm_ack", 1); r.scans(3); r.set("ahu.alm_ack", 0); r.run(10)
    assert r.get("alarm.ahu_a_maint") == 0


def test_system_ok_5_1_19():
    r = _alarm_rig()
    r.run(299); assert r.get("ahu.system_ok") == 0                 # starting up: not yet achieving setpoints for 5 minutes
    r.run(4); assert r.get("ahu.system_ok") == 1
    r.set("ahu.sat", 15.0); r.scans(2); assert r.get("ahu.system_ok") == 0       # outside tolerance
    r.set("ahu.sat", 13.5); r.run(299); assert r.get("ahu.system_ok") == 0
    r.run(4); assert r.get("ahu.system_ok") == 1
    # Level 1-3 component alarms inhibit by default (5.1.19.4.a); Level 4 alarms do not
    r.set("ahu.frz2", 1); r.scans(3); assert r.get("ahu.system_ok") == 0           # Level 3
    r.set("ahu.frz2", 0); r.run(10); assert r.get("ahu.system_ok") == 1
    r.set("ahu.bldg_dp", -2.0); r.run(310); assert r.get("alarm.ahu_a_bp_lo") == 1 and r.get("ahu.system_ok") == 1   # Level 4
    r.set("inh_bp_lo", 1, "alarm"); r.scans(3); assert r.get("ahu.system_ok") == 0   # operator chooses (5.1.19.4.b)
    # fan not proven ON
    r2 = _alarm_rig(); r2.run(400); assert r2.get("ahu.system_ok") == 1
    r2.set("ahu.sf_run", 0); r2.scans(3); assert r2.get("ahu.system_ok") == 0


# =================================================================================================================
# AFDD (5.16.14)
# =================================================================================================================
TSF, TMIN, ESAT, ERAT, EMAT, EOAT, EF, EVFD, EDSP, OSMAX = 1.0, 6.0, 1.0, 1.0, 3.0, 1.0, 30.0, 5.0, 25.0, 7     # Table 5.16.14.7 (p.137-138)
ECCET, ECCLT, EHCET, EHCLT = 3.0, 1.0, 3.0, 1.0


def ref_os_relief_sep(hc, cc, eco):
    """Table 5.16.14.3 (p.134): relief dampers/fans with a separate minimum OA damper."""
    if hc > 0 and cc == 0 and eco == 0: return 1
    if hc == 0 and cc == 0 and 0 < eco < 100: return 2
    if hc == 0 and cc > 0 and eco == 100: return 3
    if hc == 0 and cc > 0 and eco == 0: return 4
    return 5


def ref_os_return_fan(hc, cc, ret, maxra):
    """Table 5.16.14.2 (p.133): units with return fans."""
    if hc > 0 and cc == 0 and ret == maxra: return 1
    if hc == 0 and cc == 0 and maxra > ret > 0: return 2
    if hc == 0 and cc > 0 and ret == 0: return 3
    if hc == 0 and cc > 0 and ret == maxra: return 4
    return 5


def ref_os_relief_common(hc, cc, eco, minoa_p):
    """Table 5.16.14.4 (p.135): single common damper."""
    if hc > 0 and cc == 0 and eco == minoa_p: return 1
    if hc == 0 and cc == 0 and minoa_p < eco < 100: return 2
    if hc == 0 and cc > 0 and eco == 100: return 3
    if hc == 0 and cc > 0 and eco == minoa_p: return 4
    return 5


APPLIES = {1: (1, 2, 3, 4, 5), 2: (1, 2, 3, 4, 5), 3: (1, 2, 3, 4, 5), 4: (1, 2, 3, 4, 5), 5: (1,), 6: (1, 4), 7: (1,), 8: (2,),
           9: (2,), 10: (3,), 11: (3,), 12: (2, 3, 4), 13: (3, 4), 14: (1, 2), 15: (2, 3, 4)}      # Table 5.16.14.8 "Applies to OS" / 5.16.14.9


def ref_fc(v, os_, os_changes=0, has_mat=True, has_htg=True):
    """Table 5.16.14.8 (p.138-141) fault equations. v: dict of averaged/current values."""
    sat, mat, rat, oat, dsp = v["sat"], v["mat"], v["rat"], v["oat"], v["dsp"]
    ssp, dspsp, fs, hc, cc = v["ssp"], v["dspsp"], v["fs"], v["hc"], v["cc"]
    ccet, cclt, hcet, hclt = mat, sat, mat, sat                       # default sensors: MAT / SAT
    pct_oa = (mat - rat) / (oat - rat) * 100.0
    pct_min = v["minoa_sp"] / max(v["vps"], 1.0) * 100.0
    f = {}
    f[1] = dsp < dspsp - EDSP and fs >= 99 - EVFD
    f[2] = mat + EMAT < min(rat - ERAT, oat - EOAT)
    f[3] = mat - EMAT > max(rat + ERAT, oat + EOAT)
    f[4] = os_changes > OSMAX
    f[5] = sat + ESAT <= mat - EMAT + TSF
    f[6] = abs(rat - oat) >= TMIN and abs(pct_oa - pct_min) > EF
    f[7] = sat < ssp - ESAT and hc >= 99
    f[8] = abs(sat - TSF - mat) > math.sqrt(ESAT ** 2 + EMAT ** 2)
    f[9] = oat - EOAT > ssp - TSF + ESAT
    f[10] = abs(mat - oat) > math.sqrt(EMAT ** 2 + EOAT ** 2)
    f[11] = oat + EOAT < ssp - TSF - ESAT
    f[12] = sat - ESAT - TSF >= mat + EMAT
    f[13] = sat > ssp + ESAT and cc >= 99
    f[14] = ccet - cclt >= math.sqrt(ECCET ** 2 + ECCLT ** 2) + TSF
    f[15] = hclt - hcet >= math.sqrt(EHCET ** 2 + EHCLT ** 2) + TSF
    out = {}
    for k, val in f.items():
        ok = os_ in APPLIES[k]
        if k in (2, 3, 5, 8, 10, 12) and not has_mat: ok = False
        if k == 7 and not has_htg: ok = False
        out[k] = bool(val and ok)
    return out


def _afdd_rig(bp_method=1, oa_ctl=2, **kw):
    r = Rig(["afdd"], **kw)
    r.set("bp_method", bp_method, "afdd"); r.set("oa_ctl", oa_ctl, "afdd")
    r.set("ahu.has_htg", 1)
    return r


def _afdd_apply(r, v, eco, ret=100, maxra=100, minp=0, test=True):
    r.set("ahu.sf_run", 0)
    for k, key in (("sat", "ahu.sat"), ("mat", "ahu.mat"), ("rat", "ahu.rat"), ("oat", "site.oat"), ("dsp", "ahu.dsp"), ("ssp", "ahu.sat_sp"),
                   ("dspsp", "ahu.dsp_sp"), ("fs", "ahu.sf_speed"), ("hc", "ahu.hw_valve"), ("cc", "ahu.chw_valve"),
                   ("minoa_sp", "ahu.minoa_sp"), ("vps", "ahu.vps")):
        r.set(key, v[k])
    r.set("ahu.eco_damper", eco); r.set("ahu.ret_damper", ret); r.set("ahu.maxra_p", maxra); r.set("ahu.minoa_p", minp)
    r.scans(3)                                     # AHU off: rolling averages preload to the present values
    r.set("ahu.sf_run", 1)
    if test:
        r.set("ahu.fdd_test", 1)                   # 5.16.14.14: ModeDelay and AlarmDelay = 0
    r.scans(4)


def _fc_got(r):
    return {k: bool(r.get(f"alarm.ahu_fc{k:02d}_log")) for k in range(1, 16)}


def test_afdd_operating_states_three_configurations():
    r = _afdd_rig(1, 2)
    cases = [(10, 0, 0, 1), (0, 0, 40, 2), (0, 50, 100, 3), (0, 50, 0, 4), (0, 0, 0, 5), (10, 10, 50, 5), (0, 0, 100, 5), (10, 0, 30, 5)]
    for hc, cc, eco, os_ in cases:
        r.set("ahu.hw_valve", hc); r.set("ahu.chw_valve", cc); r.set("ahu.eco_damper", eco); r.scans(3)
        assert r.get("ahu.os") == os_ == ref_os_relief_sep(hc, cc, eco), (hc, cc, eco)
    r = _afdd_rig(3, 2)                         # return fan (Table 5.16.14.2) with MaxRA-P = 80
    r.set("ahu.maxra_p", 80)
    for hc, cc, ret, os_ in [(10, 0, 80, 1), (0, 0, 40, 2), (0, 50, 0, 3), (0, 50, 80, 4), (0, 0, 80, 5), (0, 50, 40, 5), (10, 0, 79, 5)]:
        r.set("ahu.hw_valve", hc); r.set("ahu.chw_valve", cc); r.set("ahu.ret_damper", ret); r.scans(3)
        assert r.get("ahu.os") == os_ == ref_os_return_fan(hc, cc, ret, 80), (hc, cc, ret)
    r = _afdd_rig(1, 3)                         # single common damper (Table 5.16.14.4) with MinOA-P = 20
    r.set("ahu.minoa_p", 20)
    for hc, cc, eco, os_ in [(10, 0, 20, 1), (0, 0, 60, 2), (0, 50, 100, 3), (0, 50, 20, 4), (0, 0, 20, 5), (0, 0, 10, 5)]:
        r.set("ahu.hw_valve", hc); r.set("ahu.chw_valve", cc); r.set("ahu.eco_damper", eco); r.scans(3)
        assert r.get("ahu.os") == os_ == ref_os_relief_common(hc, cc, eco, 20), (hc, cc, eco)


def test_afdd_fault_equations_property_based():
    import random
    rnd = random.Random(36)
    r = _afdd_rig(1, 2)
    for k in range(1, 16):                          # isolate the equations: no exit hysteresis / post-exit suppression between trials
        r.set(f"fc{k:02d}_exit", 0, "afdd"); r.set(f"fc{k:02d}_post", 0, "afdd")
    seen = {k: [0, 0] for k in range(1, 16)}
    for trial in range(260):
        oat = rnd.choice([-5, 5, 12, 20, 28, 35]) + rnd.uniform(-1, 1)
        rat = rnd.choice([21.0, 23.0, 25.0]) + rnd.uniform(-0.5, 0.5)
        if abs(oat - rat) < 1.0:
            oat += 3
        mat = min(oat, rat) - 3 + (abs(oat - rat) + 6) * rnd.random() * rnd.choice([0.5, 1, 1.5]) + rnd.uniform(-3, 3) if rnd.random() < 0.3 else \
              oat + (rat - oat) * rnd.random() + rnd.uniform(-1, 1)
        ssp = rnd.choice([12.0, 14.0, 16.0, 18.0, 35.0])
        v = dict(sat=ssp + rnd.uniform(-5, 5), mat=mat, rat=rat, oat=oat, dsp=rnd.choice([100, 120, 150]) + rnd.uniform(-60, 30),
                 ssp=ssp, dspsp=120.0, fs=rnd.choice([40, 80, 95.5, 96.5, 99, 100]), hc=rnd.choice([0, 0, 10, 98.5, 99, 100]),
                 cc=rnd.choice([0, 0, 10, 98.5, 99, 100]), minoa_sp=rnd.choice([100, 300, 500]), vps=rnd.choice([400, 800, 1000]))
        if v["hc"] > 0 and v["cc"] > 0:
            v["cc"] = 0
        eco = rnd.choice([0, 0, 100, 100, 35])
        _afdd_apply(r, v, eco)
        os_ = ref_os_relief_sep(v["hc"], v["cc"], eco)
        assert r.get("ahu.os") == os_
        exp = ref_fc(v, os_, 0)
        got = _fc_got(r)
        for k in range(1, 16):
            if k == 4:
                continue
            assert got[k] == exp[k], (trial, k, v, eco, os_, got[k], exp[k])
            seen[k][int(exp[k])] += 1
    # every fault condition was exercised both TRUE and FALSE (FC#4 has its own test)
    for k in range(1, 16):
        if k != 4:
            assert seen[k][0] > 0 and seen[k][1] > 0, (k, seen[k])


def test_afdd_threshold_boundaries_table_5_16_14_7():
    """Spot values on both sides of the Table 5.16.14.7 thresholds (hand-computed from Table 5.16.14.8)."""
    r = _afdd_rig(1, 2)
    for k in range(1, 16):
        r.set(f"fc{k:02d}_exit", 0, "afdd"); r.set(f"fc{k:02d}_post", 0, "afdd")
    base = dict(sat=14.0, mat=18.0, rat=22.0, oat=15.0, dsp=120.0, ssp=14.0, dspsp=120.0, fs=50.0, hc=0.0, cc=0.0, minoa_sp=300, vps=1000)

    def fcs(eco=35, **ch):
        v = dict(base); v.update(ch)
        _afdd_apply(r, v, eco)
        return _fc_got(r)
    assert fcs(dsp=94.9, fs=94.0)[1] and not fcs(dsp=95.1, fs=94.0)[1] and not fcs(dsp=94.9, fs=93.9)[1]   # FC#1: 120-25 Pa, 99-5 %
    assert fcs(mat=10.99)[2] and not fcs(mat=11.01)[2]                                                      # FC#2: MAT < min(RAT-1, OAT-1) - 3 = 11
    assert fcs(mat=26.01)[3] and not fcs(mat=25.99)[3]                                                      # FC#3: MAT > max(RAT+1, OAT+1) + 3 = 26
    assert fcs(eco=0, hc=50, mat=18.0, sat=15.0)[5] and not fcs(eco=0, hc=50, mat=18.0, sat=15.01)[5]      # FC#5 (<=): SAT <= MAT - 3
    assert fcs(eco=0, hc=99, sat=12.99)[7] and not fcs(eco=0, hc=98.99, sat=12.99)[7] and not fcs(eco=0, hc=99, sat=13.01)[7]   # FC#7
    assert fcs(mat=16.2)[8] and not fcs(mat=16.1)[8]                                                        # FC#8: |SAT-TSF-MAT| > sqrt(1+9) = 3.162
    assert fcs(oat=15.01)[9] and not fcs(oat=14.99)[9]                                                      # FC#9: OAT - 1 > SATSP - 1 + 1
    assert fcs(eco=100, cc=50, oat=10.99, mat=11.0)[11] and not fcs(eco=100, cc=50, oat=11.01, mat=11.0)[11]      # FC#11: OAT < SATSP - 3
    assert fcs(sat=23.0, mat=18.0)[12] and not fcs(sat=22.99, mat=18.0)[12]                                  # FC#12 (>=): SAT >= MAT + 5
    assert fcs(eco=100, cc=99, sat=15.01)[13] and not fcs(eco=100, cc=98.99, sat=15.01)[13] and not fcs(eco=100, cc=99, sat=14.99)[13]   # FC#13
    assert fcs(mat=18.17, sat=14.0)[14] and not fcs(mat=18.15, sat=14.0)[14]                                 # FC#14: MAT - SAT >= sqrt(9+1) + TSF
    assert fcs(mat=10.0, sat=14.17, oat=8.0, rat=22.0)[15] and not fcs(mat=10.0, sat=14.15, oat=8.0, rat=22.0)[15]  # FC#15
    # FC#6 (OS#4): |RAT-OAT| >= 6 K and |%OA - %OAmin| > 30 % ; %OA = (MAT-RAT)/(OAT-RAT), %OAmin = MinOAsp / airflow
    base6 = dict(rat=22.0, oat=10.0, minoa_sp=300, vps=1000, cc=50.0)
    assert fcs(eco=0, mat=14.7, **base6)[6] and not fcs(eco=0, mat=14.85, **base6)[6] and not fcs(eco=0, mat=16.0, **base6)[6]
    assert fcs(eco=0, mat=20.2, **dict(base6, oat=16.0))[6] is False                                         # |RAT-OAT| = 6 (>= TMIN) evaluated; %OA = %OAmin
    assert fcs(eco=0, mat=15.9, **dict(base6, oat=16.0, minoa_sp=700))[6] is True                            # 101.7 % vs 70 %: deviation 31.7 > 30 %
    assert fcs(eco=0, mat=16.0, **dict(base6, oat=16.01, minoa_sp=700))[6] is False                          # |RAT-OAT| = 5.99 < TMIN: not evaluated
    # FC#2/3/5/8/10/12 omitted without a MAT sensor; FC#7 omitted without a heating coil (5.16.14.8 table notes)
    r.set("has_mat", 0, "afdd")
    g = fcs(mat=10.0)
    assert not g[2] and not g[8] and not g[5]
    r.set("has_mat", 1, "afdd"); r.set("ahu.has_htg", 0)
    assert not fcs(eco=0, hc=99, sat=12.0)[7]


def test_afdd_fc4_and_os_changes_5_16_14_6_d():
    r = _afdd_rig(1, 2, dt=5.0)
    r.set("ahu.sf_run", 1); r.set("ahu.fdd_test", 1)
    for k in (4,):
        r.set(f"fc{k:02d}_exit", 0, "afdd")
    r.set("ahu.chw_valve", 50); r.set("ahu.eco_damper", 100)
    r.set("ahu.sat", 13); r.set("ahu.mat", 18); r.set("ahu.rat", 23); r.set("site.oat", 12); r.set("ahu.sat_sp", 13)
    r.set("ahu.dsp", 120); r.set("ahu.dsp_sp", 120); r.set("ahu.sf_speed", 50)
    r.run(125)
    assert r.get("ahu.os") == 3
    base = r.get("ahu.os_changes")
    assert base <= 3 and bool(r.get("alarm.ahu_fc04_log")) is False
    eco = 100
    for i in range(1, 9):                                         # alternate OS#3 <-> OS#4 every 2 minutes
        eco = 0 if eco == 100 else 100
        r.set("ahu.eco_damper", eco)
        r.run(120)
        assert r.get("ahu.os") == (4 if eco == 0 else 3)
        assert r.get("ahu.os_changes") == base + i, (i, r.get("ahu.os_changes"))
        assert bool(r.get("alarm.ahu_fc04_log")) == (base + i > OSMAX), (i, base)       # FC#4: more than OSMAX (= 7) changes in 60 min
    # moving window: the oldest changes drop out of the 60-minute window and the fault clears
    r.run(3000)
    assert r.get("ahu.os_changes") <= OSMAX
    r.run(900)
    assert r.get("ahu.os_changes") == 0
    assert bool(r.get("alarm.ahu_fc04_log")) is False


def test_afdd_delays_suspension_suppression_5_16_14_10_to_15():
    # 5.16.14.13: a fault must persist AlarmDelay (30 min) before it is reported; 5.16.14.15: Level 3
    r = _afdd_rig(1, 2, dt=10.0)
    v = dict(sat=14.0, mat=18.0, rat=22.0, oat=15.0, dsp=60.0, ssp=14.0, dspsp=120.0, fs=100.0, hc=0.0, cc=0.0, minoa_sp=0, vps=1000)
    _afdd_apply(r, v, 35, test=False)                              # FC#1 true (DSP 60 < 95, speed 100 %)
    # first scan counts as a mode change (previous mode unknown): evaluation suspended for ModeDelay (30 min), then the fault must
    # persist AlarmDelay (30 min) before it is reported (5.16.14.11.b, .13)
    r.run(3400); assert r.get("alarm.ahu_fc01_log") == 0
    r.run(200); assert r.get("alarm.ahu_fc01_log") == 1
    assert r.sim.get(r.pid("fc01_post", "afdd")) == 86400          # Level 3 default post-exit suppression
    # 5.16.14.10 operator suppression of one fault condition (announcement); still logged
    r.set("ahu.maint", 0)
    r.set("sup_fc1", 1, "afdd"); r.scans(3)
    assert r.get("alarm.ahu_fc01") == 0 and r.get("alarm.ahu_fc01_log") == 1
    r.set("sup_fc1", 0, "afdd"); r.scans(3)
    assert r.get("alarm.ahu_fc01") == 1
    # 5.16.14.11.b: a mode change of any Zone Group suspends evaluation for ModeDelay (30 min)
    r = _afdd_rig(1, 2, dt=10.0)
    _afdd_apply(r, v, 35, test=False)
    r.run(60 * 100)                                                # alarm raised
    assert r.get("alarm.ahu_fc01_log") == 1
    r.set("zone.mode1", 1); r.run(60)                               # Unoccupied -> Occupied: evaluation suspended, alarm exits after its 5 s hysteresis
    assert r.get("alarm.ahu_fc01_log") == 0
    r.run(1700); assert r.get("alarm.ahu_fc01_log") == 0            # still within ModeDelay, then AlarmDelay must elapse again
    r.set("fc01_post", 0, "afdd"); r.run(2000); assert r.get("alarm.ahu_fc01_log") == 1
    # AHU not operating suspends evaluation (5.16.14.11.a)
    r = _afdd_rig(1, 2); _afdd_apply(r, v, 35, test=True); assert r.get("alarm.ahu_fc01_log") == 1
    r.set("ahu.sf_run", 0); r.run(10); assert r.get("alarm.ahu_fc01_log") == 0
    # hierarchical suppression 5.1.19.5: low-temperature faults (FC#5/#7) follow the HW system, high-temperature (FC#12/#13) the CHW system
    r = _afdd_rig(1, 2)
    v5 = dict(sat=10.0, mat=15.0, rat=22.0, oat=5.0, dsp=120.0, ssp=14.0, dspsp=120.0, fs=50.0, hc=100.0, cc=0.0, minoa_sp=0, vps=1000)
    _afdd_apply(r, v5, 0)                                          # OS#1, FC#5 and FC#7 true
    got = _fc_got(r)
    assert got[5] and got[7] and r.get("alarm.ahu_fc05") == 1 and r.get("alarm.ahu_fc07") == 1
    r.set("hw.system_ok", 0); r.scans(3)
    assert r.get("alarm.ahu_fc05") == 0 and r.get("alarm.ahu_fc07") == 0 and r.get("alarm.ahu_fc05_log") == 1
    r.set("hw.system_ok", 1); r.set("chw.system_ok", 0); r.scans(3)
    assert r.get("alarm.ahu_fc05") == 1                            # CHW state irrelevant to low-temperature alarms
    r = _afdd_rig(1, 2)
    v12 = dict(sat=20.0, mat=14.0, rat=22.0, oat=5.0, dsp=120.0, ssp=14.0, dspsp=120.0, fs=50.0, hc=0.0, cc=100.0, minoa_sp=0, vps=1000)
    _afdd_apply(r, v12, 100)                                       # OS#3: FC#12, FC#13 true
    assert _fc_got(r)[12] and _fc_got(r)[13] and r.get("alarm.ahu_fc12") == 1
    r.set("chw.system_ok", 0); r.scans(3)
    assert r.get("alarm.ahu_fc12") == 0 and r.get("alarm.ahu_fc13") == 0 and r.get("alarm.ahu_fc12_log") == 1
    # maintenance mode suppresses everything but is logged (5.1.12.2.a)
    r.set("chw.system_ok", 1); r.set("ahu.maint", 1); r.scans(3)
    assert r.get("alarm.ahu_fc12") == 0 and r.get("alarm.ahu_fc12_log") == 1


def _find(r, prog, name):
    for p in r.progs[prog].points:
        if p["name"] == name:
            return p["id"]
    raise KeyError(name)


def test_afdd_rolling_average_5_samples_1_minute():
    """5.16.14.6.a: 5-minute rolling average with 1-minute sampling."""
    r = _afdd_rig(1, 2)
    r.set("ahu.sf_run", 0); r.set("ahu.sat", 10.0); r.scans(3)
    r.set("ahu.sf_run", 1)
    avg = _find(r, "afdd", "SATavg average")
    pulse = r.pid("pl_sat", "afdd")
    approx(r.sim.get(avg), 10.0, 1e-9)
    r.set("ahu.sat", 20.0)
    last, k = 0, 0
    for _ in range(61 * 8):
        r.scans(1)
        v = r.sim.get(pulse)
        if v and not last:
            k += 1
            approx(r.sim.get(avg), 10.0 + 2.0 * min(k, 5), 1e-9, f"after {k} samples")   # window of 5 samples
        last = v
    assert k >= 7
    approx(r.sim.get(avg), 20.0, 1e-9)
    # AHU off: window preloads with the present value (no stale history)
    r.set("ahu.sf_run", 0); r.set("ahu.sat", 5.0); r.scans(2)
    approx(r.sim.get(avg), 5.0, 1e-9)


def test_afdd_oa_fraction_5_16_14_6():
    r = _afdd_rig(1, 2)
    v = dict(sat=13.0, mat=16.0, rat=22.0, oat=10.0, dsp=120.0, ssp=13.0, dspsp=120.0, fs=50.0, hc=0.0, cc=0.0, minoa_sp=250, vps=1000)
    _afdd_apply(r, v, 35)
    approx(r.get("ahu.pct_oa"), (16 - 22) / (10 - 22) * 100, 1e-9)          # (MAT - RAT)/(OAT - RAT)
    approx(r.get("ahu.pct_oamin"), 25.0, 1e-9)                              # MinOAsp / total airflow
    r.set("use_afms", 1, "afdd"); r.set("ahu.oa_flow", 400); r.scans(3)
    approx(r.get("ahu.pct_oa"), 40.0, 1e-9)                                 # per airflow measurement station if available


def test_all_programs_run_together_without_arithmetic_faults():
    """Smoke: all nine programs in recommended order, default inputs, then a plausible occupied-cooling scenario. The simulator raises on
    a zero divisor or a degenerate Two-Point converter, so a clean run shows every division/converter is guarded."""
    r = Rig(list(B.build()[1].keys()))
    r.set("ahu.f_occ", 1); r.set("ahu.mode", 1); r.set("ahu.sf_cmd", 1); r.set("ahu.sf_status", 1); r.set("ahu.sf_run", 1)
    r.set("ahu.sf_speed", 60); r.set("ahu.min_fan_spd", 10); r.set("ahu.sat", 13); r.set("ahu.sat_sp", 13); r.set("ahu.sat_loop", 45)
    r.set("ahu.sat_x1", 30); r.set("ahu.sat_x2", 60); r.set("site.oat", 12); r.set("ahu.rat", 23); r.set("ahu.mat", 17)
    r.set("ahu.dsp", 120); r.set("ahu.dsp_sp", 120); r.set("ahu.vps", 800)
    r.run(300)
    for k in ("ahu.eco_damper", "ahu.ret_damper", "ahu.hw_valve", "ahu.chw_valve", "ahu.exh_damper", "ahu.minoa_sp", "ahu.mindp_sp"):
        v = r.get(k)
        assert v == v and abs(v) < 1e6, k
    # zero-airflow / zero-population edge cases do not divide by zero
    r.set("ahu.vps", 0); r.set("ahu.sf_speed", 0); r.set("ahu.sf_run", 0); r.run(30)


def test_shared_points_match_ahu_a_interface():
    """Every key shared with ahu_a resolves to ahu_a's FIXED instance number; ahu_b only drives the two points ahu_a lists as
    produced by ahu_b (ahu.sf_lockout, ahu.system_ok)."""
    import prog_ahu_a as A
    reg, progs = B.build()
    for key, m in A.IFACE.items():
        assert reg.shared[key]["id"] == f"{m['kind']}-{m['inst']}", key
    driven = set()
    for n, p in progs.items():
        for pt in p.points:
            if pt["role"] in ("out", "out*"):
                for key, v in reg.shared.items():
                    if v["id"] == pt["id"] and key in A.IFACE:
                        driven.add(key)
    assert driven == {"ahu.sf_lockout", "ahu.system_ok"}, driven
    # no instance number is used twice by different keys inside the ahu_b band
    ids = {}
    for n, p in progs.items():
        for pt in p.points:
            if pt["role"] in ("scr", "out", "par", "in"):
                assert ids.setdefault(pt["id"], (pt["key"], n)) == (pt["key"], n) or pt["role"] == "scr" and False, (pt["id"], pt["key"], n, ids[pt["id"]])


def test_generated_zips_round_trip_and_stay_in_catalogue():
    """Every program builds a PT project zip, the validator reports no errors, and the decoded zip validates again."""
    import prog_ahu_b
    import g36lib
    gen = g36lib.gen
    tmp = tempfile.mkdtemp(prefix="ahub_zip_")
    reg, progs = B.build()
    allowed = set(gen.CATALOGUE)
    for k, p in progs.items():
        errs, warns = p.build_zip(tmp)
        assert not errs, (k, errs)
        dec = gen.decode_zip(os.path.join(tmp, p.name + ".zip"))
        derrs, _ = gen.validate(dec)
        assert not derrs, (k, derrs)
        used = {b["type"] for _, b in p.blocks}
        assert used <= allowed, used - allowed
        # only known intentional-lag warnings
        assert all("one-scan lag" in w for w in warns), [w for w in warns if "one-scan lag" not in w][:3]
    assert reg.next["AV"] < 5000 and reg.next["BV"] < 5000          # inside the P864 DDC object range


if __name__ == "__main__":
    import traceback
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except Exception:
                fails += 1
                print("FAIL", name)
                traceback.print_exc()
    print("FAILED" if fails else "ALL PASSED", fails)
    sys.exit(1 if fails else 0)
