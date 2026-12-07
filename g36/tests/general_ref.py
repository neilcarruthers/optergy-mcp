"""
general_ref.py - plain-Python reference model of Guideline 36-2021 5.1 and 5.4, written directly from the standard's text
(independent of the block graph). Clause numbers in the docstrings.
"""


# ---- 5.1.14.4 Trim & Respond ---------------------------------------------------------------------
class TrimRespond:
    """State machine of one T&R loop. step(dt, cmd, sts, R) advances time by dt seconds."""

    def __init__(self, sp0, spmin, spmax, td, t, ign, trim, res, resmax):
        self.sp0, self.spmin, self.spmax, self.td, self.t, self.ign = sp0, spmin, spmax, td, t, ign
        self.trim, self.res, self.resmax = trim, res, resmax
        self.sp = sp0
        self.since_cmd = 0.0
        self.since_active = 0.0

    def respond_amount(self, R):
        amt = self.res * (R - self.ign)
        # SPres-max has the same sign as SPres: limit the magnitude
        if self.res >= 0:
            return min(amt, self.resmax)
        return max(amt, self.resmax)

    def step(self, dt, cmd, sts, R):
        if not cmd:                                   # 5.1.14.4: device OFF -> SP0
            self.sp = self.sp0
            self.since_cmd = 0.0
            self.since_active = 0.0
            return self.sp
        self.since_cmd += dt
        if sts and self.since_cmd >= self.td:         # active while proven ON, starting Td after the start command
            self.since_active += dt
            if self.since_active >= self.t:
                self.since_active -= self.t
                delta = self.trim if R <= self.ign else self.respond_amount(R)
                self.sp = min(max(self.sp + delta, self.spmin), self.spmax)
        else:
            self.since_active = 0.0
        return self.sp


# Informative Table 5.1.14.4 and the worked example (p.46-47), SI
EXAMPLE = dict(sp0=120, spmin=37, spmax=370, td=300, t=120, ign=2, trim=-10, res=15, resmax=37)
EXAMPLE_RS = [(2, 1), (4, 2), (6, 3), (8, 4), (10, 6), (12, 3), (14, 0)]   # (minutes after reset begins, R)
EXAMPLE_SP = [110, 100, 115, 145, 182, 197, 187]                             # expected SP after each step


# ---- 5.1.12 alarm conventions -------------------------------------------------------------------
LATCH_DEFAULT = {1: True, 2: True, 3: False, 4: False}
POST_EXIT_MIN = {1: 0, 2: 5, 3: 24 * 60, 4: 7 * 24 * 60}


# ---- 5.1.20 time-based suppression ---------------------------------------------------------------
def suppression_minutes(pv, new_sp, per_k, max_min):
    return min(abs(pv - new_sp) * per_k, max_min)


# ---- 5.1.5.2 global OAT --------------------------------------------------------------------------
def global_oat(vals):
    v = sorted(vals)
    if len(v) >= 4:
        v = v[1:-1]
    return sum(v) / len(v) if v else None


# ---- 5.1.15.3 / 5.1.15.4.a staging order -----------------------------------------------------------
def stage_order(hours, on, alarm_seq=None, hand=None, alarm_order="oldest_first"):
    """Return the list of device indices in staging order (lead first). hours: staging runtimes; on: commanded-on flags;
    alarm_seq: dict idx -> chronological number for devices in alarm; hand: set of devices ON in hand."""
    alarm_seq = alarm_seq or {}
    hand = hand or set()
    n = len(hours)

    def key(i):
        if i in hand:
            return (0, 0, 0, i)
        if i in alarm_seq:
            s = alarm_seq[i]
            return (2, s if alarm_order == "oldest_first" else -s, 0, i)
        return (1, 0 if on[i] else 1, hours[i], i)
    return sorted(range(n), key=key)


# ---- 5.4.6 zone group modes --------------------------------------------------------------------------
def setback_trigger(tz, uh, nz=5):
    """5.4.6.4: any nz zones (all if fewer) below unoccupied heating SP, or average Tz below average unoccupied htg SP."""
    below = sum(1 for t, h in zip(tz, uh) if t < h)
    need = min(nz, len(tz))
    return (len(tz) > 0 and below >= need) or (len(tz) > 0 and sum(tz) / len(tz) < sum(uh) / len(uh))


def setback_release(tz, uh, margin=1.0):
    """5.4.6.4: until all spaces are 1 C above their unoccupied setpoints."""
    return all(t > h + margin for t, h in zip(tz, uh))


def freeze_trigger(tz, limit=4.0):
    return any(t < limit for t in tz)


def freeze_release(tz, limit=7.0):
    return all(t > limit for t in tz)


def setup_trigger(tz, uc, win, nz=5):
    z = [(t, c) for t, c, w in zip(tz, uc, win) if not w]
    if not z:
        return False
    above = sum(1 for t, c in z if t > c)
    return above >= min(nz, len(z)) or sum(t for t, _ in z) / len(z) > sum(c for _, c in z) / len(z)


def setup_release(tz, uc, win, margin=1.0):
    return all(t < c - margin for t, c, w in zip(tz, uc, win) if not w)


class ZoneGroupRef:
    """Zone-group mode logic (5.4.3-5.4.6) written from the text. Mode strings: occ, wu, cd, sb, su, un (sb includes the freeze
    protection setback). Choices where the standard is silent: warm-up vs cooldown if both are due -> the larger required time
    (tie: warm-up); setback beats setup."""

    def __init__(self, pre_max=180, nz=5, rel=1.0, fz_on=4.0, fz_off=7.0):
        self.pre_max, self.nz, self.rel, self.fz_on, self.fz_off = pre_max, nz, rel, fz_on, fz_off
        self.wu = self.cd = self.sb = self.fz = self.su = False

    def step(self, sched, occovr, timers, t_next, zones):
        """zones: list of dicts en, tz, uh, uc, win, wu, cd."""
        occ = bool(sched or occovr or any(timers))
        z = [q for q in zones if q["en"]]
        wu_max = max([q["wu"] for q in z if not q["win"]] + [0])
        cd_max = max([q["cd"] for q in z if not q["win"]] + [0])
        inwin = t_next <= self.pre_max
        wu_go = inwin and wu_max > 0 and t_next <= wu_max
        cd_go = inwin and cd_max > 0 and t_next <= cd_max
        wu_pref = wu_max >= cd_max
        wu_set = (not occ) and wu_go and (not cd_go or wu_pref) and not self.cd
        cd_set = (not occ) and cd_go and (not wu_go or not wu_pref) and not self.wu
        if occ:
            self.wu = self.cd = False
        else:
            self.wu = self.wu or wu_set
            self.cd = self.cd or cd_set
        base = (not occ) and not self.wu and not self.cd
        tz = [q["tz"] for q in z]
        uh = [q["uh"] for q in z]
        sb_set = base and bool(z) and setback_trigger(tz, uh, self.nz)
        sb_clear = setback_release(tz, uh, self.rel)
        self.sb = (self.sb or sb_set) and not sb_clear and base
        fz_set = base and bool(z) and freeze_trigger(tz, self.fz_on)
        self.fz = (self.fz or fz_set) and not freeze_release(tz, self.fz_off) and base
        sbact = self.sb or self.fz
        zs = [q for q in z if not q["win"]]
        su_set = base and not sbact and bool(zs) and setup_trigger([q["tz"] for q in zs], [q["uc"] for q in zs], [0] * len(zs), self.nz)
        su_clear = setup_release([q["tz"] for q in zs], [q["uc"] for q in zs], [0] * len(zs), self.rel)
        self.su = (self.su or su_set) and not su_clear and base
        if occ:
            return "occ"
        if self.wu:
            return "wu"
        if self.cd:
            return "cd"
        if base and sbact:
            return "sb"
        if base and self.su:
            return "su"
        return "un"


def opt_start_minutes(m, deficit, oat, setpoint, dt_ref=20.0, fmin=0.5, fmax=2.0):
    """Implementation model used by the member program (G36 gives no formula): t = M x deficit x clamp(|SP - OAT|/dTref)."""
    f = min(max((setpoint - oat) / dt_ref, fmin), fmax)
    return m * max(deficit, 0.0) * f
