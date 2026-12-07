#!/usr/bin/env python3
"""Rev5 Pass 5: the signal-circuit rules, written once and fed by two extractions.

pass5_pcb.py (method A: schematic netlist + pcbnew copper) and pass5_gerber.py
(method B: Gerber X2 pad nets and copper + BOM part numbers -> LCSC catalogue
values) each build a board model and call evaluate(). The cross-check compares
every row, so a disagreement means the two inputs differ, not the arithmetic.

Board model (a dict):
  pads    {(ref, pin): net}        net "" or "N/C" = no net
  func    {(ref, pin): pin function text}   ("" when the source has none)
  xy      {(ref, pin): (x, y) mm}  pad centre, pcbnew frame (Y down)
  val     {ref: float}             ohms or farads; missing = value not known
  power   {ref: watts}             resistor power rating; missing = not known
  tol     {ref: "±1%"}             tolerance text; missing = not known
  copper  {net: {"length", "vias", "wmin", "wmax", "segs", "F", "B"}}

Every threshold is cited in PASS5_SIGNALS.md; the documents are archived in
rev5/datasheets (MIDI CA-033, onsemi H11L1M, TI SLOS314B, Maxim MAX9814 rev 3,
Newhaven NHD-2.7-12864WDW3, Electrosmith Daisy Seed3 v2.1, ST DS12556,
USB Type-C R2.0 Table 4-25, YTL USBLC6-2P6, Hirose DM3).
"""
import math
import re

# ---------------------------------------------------------------- thresholds
V33 = 3.3                     # /+3V3_D and /+3V3_A nominal (Seed3 p7: +3V3 outputs)
# MIDI CA-033 (2014)
CA033_RA_33, CA033_RC_33 = 33.0, 10.0    # p2 table, 3.3 V transmitter
CA033_RC_POWER = 0.25                    # p2 table, RC 0.25 W
CA033_RA_POWER = 0.5                     # p2 table, RA 0.5 W
CA033_VF_RX = 1.9                        # p4, receiver LED max forward drop
CA033_RB = 220.0                         # p3 Figure 2 / p4: receiver series resistor
CA033_SENDER_5V = (5.0, 0.10, 220.0, 220.0)   # p2 table: VTX, tolerance, RA, RC
CA033_SENDER_33 = (3.3, 0.05, 33.0, 10.0)
# onsemi H11L1M rev 1.0.7
H11L1_IF_ON_MAX = 1.6e-3                 # p5, VCC = 5 V, RL = 270 ohm
H11L1_GUARD = 1.10                       # p5 note 2: 10 % guard band
H11L1_IF_MAX = 30e-3                     # p4 abs max / p5 note 2
H11L1_VF_MAX, H11L1_VF_MIN = 1.5, 0.75   # p5: 1.5 V max at 10 mA; 0.75 V min at 0.3 mA
H11L1_VCC = (3.0, 15.0)                  # p5 operating range
H11L1_IO_MAX = 50e-3                     # p4 abs max, I4 output current
# ST DS12556 (STM32H750) via Seed3
STM32_IIO_MAX = 20e-3                    # p94: output current sunk or sourced by any I/O
# TI SLOS314B (TPA6110A2)
TPA_RB_INT = 230e3                       # p15 eq. 6: C(B) fed from 230 kohm
TPA_SWING_33 = 2.3                       # p15: at 3.3 V clipping starts at VO(PP) = 2.3 V
TPA_BULK_MIN = 10e-6                     # p14: aluminium electrolytic >= 10 uF near the amp
SEED_OUT_FS_VPP = 2 * math.sqrt(2) * 1.0  # Seed3 p7: Audio_Out 0 dBFS @ 1 Vrms
SEED_IN_VPP = 3.6                        # Seed3 p4/p7: audio inputs 3.6 Vpp (+-1.8 V)
# Maxim MAX9814 rev 3
MAX_VMICBIAS = 2.0                       # p3 typ (1.84-2.18)
MAX_ZIN = 100e3                          # p2
MAX_ATTACK_K = 2400.0                    # p9: attack time constant 2400 x CCT
MAX_AR = {"GND": 500, "VDD": 2000, "open": 4000}   # p7 / p9 Table 1
MAX_GAIN = {"VDD": 40, "GND": 50, "open": 60}      # p7: GAIN trilevel
MAX_BIAS_CAP = 0.47e-6                   # p7/p10
MAX_VDD_CAP = 1e-6                       # p7: bypass VDD with 1 uF
# USB Type-C R2.0 Table 4-25
RD_NOM, RD_TOL = 5.1e3, 0.20
# Seed3 v2.1 p6 pin functions used here
SEED_AF = {1: "PB12 GPIO", 2: "PC11 SDMMC1_D3", 3: "PC10 SDMMC1_D2", 4: "PC9 SDMMC1_D1",
           5: "PC8 SDMMC1_D0", 6: "PD2 SDMMC1_CMD", 7: "PC12 SDMMC1_CK", 8: "PG10 SPI1_NSS",
           9: "PG11 SPI1_SCK", 11: "PB5 SPI1_MOSI", 14: "PB6 USART1_TX", 15: "PB7 USART1_RX",
           16: "Audio_In_1", 17: "Audio_In_2", 18: "Audio_Out_1", 19: "Audio_Out_2",
           28: "PC4 GPIO (3.3 V-only)", 36: "PB14 USB_HS_D-", 37: "PB15 USB_HS_D+"}
SEED_33_ONLY = (24, 25, 28, 29, 30)      # Seed3 p4
# NHD-2.7-12864WDW3 serial-interface pin table (p5) and interface select (p6)
NHD_GND = {1, 5, 6, 10, 11, 12, 13, 14, 19, 20}   # VSS, and BS1 = BS0 = 0 -> 4-wire SPI
NHD_OPEN = {3, 9, 15, 18}                          # NC, NC, NC, /SHDN (internally pulled high)
NHD_SUPPLY = {2}
NHD_SIGNALS = {4: ("D/C", "GPIO"), 7: ("SCLK", "SPI1_SCK"), 8: ("SDIN", "SPI1_MOSI"),
               16: ("/RES", "GPIO"), 17: ("/CS", "SPI1_NSS or GPIO")}


# ---------------------------------------------------------------- formatting
def fr(v):
    if v is None:
        return "?"
    for d, u in ((1e6, "MΩ"), (1e3, "kΩ"), (1, "Ω")):
        if v >= d or d == 1:
            return f"{v / d:g} {u}"


def fc(v):
    if v is None:
        return "?"
    for d, u in ((1e-6, "µF"), (1e-9, "nF"), (1e-12, "pF")):
        if v >= d * 0.999 or d == 1e-12:
            return f"{round(v / d, 3):g} {u}"


def nat(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


class Board:
    def __init__(self, m):
        self.m = m
        self.pads = m["pads"]
        self.by_net = {}
        for (r, p), n in self.pads.items():
            if n and n != "N/C":
                self.by_net.setdefault(n, []).append(f"{r}.{p}")
        for n in self.by_net:
            self.by_net[n].sort(key=nat)
        self.refpins = {}
        for (r, p) in self.pads:
            self.refpins.setdefault(r, []).append(p)

    def net(self, rp):
        r, p = rp.split(".", 1)
        n = self.pads.get((r, p))
        if n is None:
            return None
        return "" if n in ("", "N/C") else n

    def members(self, net):
        return self.by_net.get(net, [])

    def is_open(self, rp):
        n = self.net(rp)
        return n == "" or self.members(n) == [rp]

    def state(self, rp):
        """What a pin is tied to: 'open', 'GND', or the net name."""
        if self.net(rp) is None:
            return "absent"
        return "open" if self.is_open(rp) else self.net(rp)

    def other(self, ref, rp):
        ps = [p for p in self.refpins.get(ref, []) if f"{ref}.{p}" != rp]
        if len(ps) != 1:
            return None
        return f"{ref}.{ps[0]}"

    def between(self, ref):
        """Nets of a two-pin part, sorted."""
        ps = sorted(self.refpins.get(ref, []), key=nat)
        return [self.net(f"{ref}.{p}") for p in ps]

    def path(self, start, through):
        """Walk from pad `start` through two-pin parts `through`, in order.
        Returns (ok, end_net, end_members, text)."""
        cur, txt = start, [start]
        for r in through:
            n = self.net(cur)
            hit = [x for x in self.members(n) if x.split(".")[0] == r]
            if len(hit) != 1:
                txt.append(f"[{n}: {r} NOT FOUND]")
                return False, n, self.members(n), " → ".join(txt)
            extra = [x for x in self.members(n) if x not in (cur, hit[0])]
            txt.append(f"[{n}{' +' + ','.join(extra) if extra else ''}] {r}")
            cur = self.other(r, hit[0])
        n = self.net(cur)
        ms = [x for x in self.members(n) if x != cur]
        shown = ", ".join(ms) if len(ms) <= 4 else f"{len(ms)} pads"
        txt.append(f"[{n}] {shown if ms else '(nothing)'}")
        return True, n, ms, " → ".join(txt)

    def v(self, ref):
        return self.m["val"].get(ref)

    def dist(self, a, b):
        pa, pb = self.m["xy"].get(tuple(a.split(".", 1))), self.m["xy"].get(tuple(b.split(".", 1)))
        if pa is None or pb is None:
            return None
        return math.hypot(pa[0] - pb[0], pa[1] - pb[1])

    def ref_centre(self, ref):
        ps = [self.m["xy"][(ref, p)] for p in self.refpins.get(ref, []) if (ref, p) in self.m["xy"]]
        if not ps:
            return None
        return (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps))

    def caps_to_gnd(self, net):
        """Two-pin C parts with one pad on `net` and the other on GND."""
        out = []
        for rp in self.members(net):
            r = rp.split(".")[0]
            if r.startswith("C") and len(self.refpins.get(r, [])) == 2:
                o = self.other(r, rp)
                if o and self.net(o) == "GND":
                    out.append((r, rp))
        return out


# ---------------------------------------------------------------- rules
def evaluate(m):
    b = Board(m)
    rows, M = [], {}

    def row(key, group, item, measured, verdict, rule="", extra=""):
        """measured: what both methods can see; extra: ratings and tolerances, which only the
        catalogue (method B) carries."""
        rows.append(dict(key=key, group=group, item=item, measured=measured, verdict=verdict, rule=rule,
                         extra=extra))

    def known(*vals):
        return all(x is not None for x in vals)

    # ============ display: J8 NHD-2.7-12864WDW3 on SPI
    for pin, (sig, need) in NHD_SIGNALS.items():
        rp = f"J8.{pin}"
        n = b.net(rp)
        ms = b.members(n) if n else []
        seed = [x for x in ms if x.startswith("A1.")]
        others = [x for x in ms if x != rp and not x.startswith("A1.")]
        af = SEED_AF.get(int(seed[0].split(".")[1]), "?") if len(seed) == 1 else "-"
        ok = len(seed) == 1 and not others and (need == "GPIO" or need.split()[0] in af)
        row(f"spi.J8.{pin}", "display", f"J8.{pin} {sig}",
            f"{n}: {', '.join(ms)}; Seed pin = {af}", "ok" if ok else "NO",
            f"one Seed pin and J8.{pin}, nothing else; needs {need}")
    st = {p: b.state(f"J8.{p}") for p in range(1, 21)}
    gnd = sorted(p for p, s in st.items() if s == "GND")
    opn = sorted(p for p, s in st.items() if s == "open")
    sup = {p: s for p, s in st.items() if p in NHD_SUPPLY}
    ok = set(gnd) == NHD_GND and set(opn) == NHD_OPEN and all(s.startswith("/+3V3") for s in sup.values())
    row("spi.straps", "display", "J8 straps vs the NHD serial pin table",
        f"GND: {','.join(map(str, gnd))}; open: {','.join(map(str, opn))}; "
        + "; ".join(f"pin {p}: {s}" for p, s in sup.items()), "ok" if ok else "NO",
        "NHD p5 serial table, p6 BS1 = BS0 = 0 for 4-wire SPI")

    # ============ MIDI OUT: J3
    ok1, n1, e1, t1 = b.path("J3.T", ["R1"])
    ok2, n2, e2, t2 = b.path("J3.R", ["R4"])
    ok = ok1 and ok2 and "A1.14" in e1 and n2 == "/+3V3_D" and b.net("J3.S") == "GND"
    row("midi_out.path", "midi", "MIDI OUT J3 (TRS type A: T = DIN 5, R = DIN 4, S = DIN 2)",
        f"{t1}; {t2}; J3.S = {b.state('J3.S')}", "ok" if ok else "NO",
        "CA-033 Fig. 1: pin 5 via RC to the UART TX, pin 4 via RA to +3.3 V, pin 2 to ground")
    RA, RC = b.v("R4"), b.v("R1")
    if known(RA, RC):
        vt, tol = 3.3, 0.05
        i_nom = (vt - 1.4) / (RA + RC + CA033_RB)
        i_min = (vt * (1 - tol) - CA033_VF_RX) / ((RA + RC + CA033_RB) * 1.05)
        row("midi_out.values", "midi", "MIDI OUT resistors (RA = R4, RC = R1) and loop current",
            f"RA {fr(RA)}, RC {fr(RC)}; into a CA-033 receiver {i_nom * 1e3:.2f} mA nominal (VF 1.4 V), "
            f"{i_min * 1e3:.3f} mA worst case", "ok" if (RA, RC) == (CA033_RA_33, CA033_RC_33) else "NO",
            "CA-033 p2 table (3.3 V: 33 Ω, 10 Ω); p5 worst case 4.472 mA")
        i_sc = 3.3 * 1.05 / (RA * 0.95)
        p_sc = 3.3 * 1.05 * i_sc
        pr = m["power"].get("R4")
        row("midi_out.RA_short", "midi", "R4 (RA) with DIN 4 shorted to ground",
            f"{i_sc * 1e3:.0f} mA, {p_sc:.3f} W in R4",
            "ok" if pr is not None and pr >= p_sc else ("n/a" if pr is None else "NO"),
            "CA-033 p5: 0.111 A, 0.383 W, needs 0.5 W", f"R4 rated {pr:g} W" if pr is not None else "")
        p1 = m["power"].get("R1")
        row("midi_out.RC_rating", "midi", "R1 (RC) power rating",
            f"RC = R1 {fr(RC)}",
            "n/a" if p1 is None else ("ok" if p1 >= CA033_RC_POWER else "JUDGMENT"),
            "CA-033 p2 table: RC 10 Ω 5 % 0.25 W", f"R1 rated {p1:g} W" if p1 is not None else "")
        i_tr = 3.3 * 1.05 / ((RA + RC) * 0.95)
        i_ts = 3.3 * 1.05 / (RC * 0.95)
        row("midi_out.pin_fault", "midi", "Seed pin 14 (TX) under a cable fault, RC driven straight from the pin",
            f"tip-ring short, TX low: {i_tr * 1e3:.0f} mA into the pin; tip-sleeve short, TX high: up to "
            f"{i_ts * 1e3:.0f} mA (limited only by the pin driver); pin limit {STM32_IIO_MAX * 1e3:.0f} mA",
            "JUDGMENT" if max(i_tr, i_ts) > STM32_IIO_MAX else "ok",
            "CA-033 p5: buffer short-circuit current; DS12556 p94 IIO 20 mA")
        M["midi_out_i_nom_mA"], M["midi_out_i_worst_mA"] = round(i_nom * 1e3, 3), round(i_min * 1e3, 3)
    else:
        row("midi_out.values", "midi", "MIDI OUT resistors (RA = R4, RC = R1) and loop current",
            "values not known", "n/a")

    # ============ MIDI IN: J6 -> U1 H11L1
    ok1, n1, e1, t1 = b.path("J6.R", ["R2", "R5"])
    ok2, n2, e2, t2 = b.path("J6.T", ["R3"])
    ok = ok1 and ok2 and {"U1.1", "D1.1"} <= set(e1) and {"U1.2", "D1.2"} <= set(e2)
    row("midi_in.path", "midi", "MIDI IN J6 → U1 LED (pin 1 anode, pin 2 cathode)",
        f"{t1}; {t2}", "ok" if ok else "NO",
        "CA-033 Fig. 2: pin 4 via RB 220 Ω to the opto anode, pin 5 to the cathode")
    d1k, d1a = b.net("D1.1"), b.net("D1.2")
    row("midi_in.diode", "midi", "D1 across the opto LED",
        f"D1.1 ({m['func'].get(('D1', '1'), '') or 'pin 1'}) on {d1k} with U1.1; D1.2 "
        f"({m['func'].get(('D1', '2'), '') or 'pin 2'}) on {d1a} with U1.2",
        "ok" if d1k == b.net("U1.1") and d1a == b.net("U1.2") else "NO",
        "cathode on the anode side: reverse protection (CA-033 Fig. 2 D1)")
    s = b.state("J6.S")
    row("midi_in.sleeve", "midi", "J6 sleeve (DIN pin 2) on the receiver",
        f"J6.S = {s}",
        "VIOLATION" if s == "GND" else "ok",
        "CA-033 p3: no DC path from MIDI IN pin 2 or shield to the receiver's ground (0.1 µF optional)")
    vcc = b.net("U1.6")
    row("midi_in.supply", "midi", "U1 VCC (pin 6), GND (pin 5), pin 3",
        f"U1.6 = {vcc}; U1.5 = {b.state('U1.5')}; U1.3 = {b.state('U1.3')}",
        "ok" if vcc == "/+3V3_D" and b.net("U1.5") == "GND" else "NO",
        f"onsemi p5 VCC {H11L1_VCC[0]:g}–{H11L1_VCC[1]:g} V: 3.3 V is {V33 - H11L1_VCC[0]:.1f} V above the minimum")
    n4 = b.net("U1.4")
    pu = [x.split(".")[0] for x in b.members(n4) if x.startswith("R")]
    pu_rail = [b.net(b.other(r, f"{r}.{[p for p in b.refpins[r] if b.net(f'{r}.{p}') == n4][0]}")) for r in pu]
    row("midi_in.output", "midi", "U1 output (pin 4)",
        f"{n4}: {', '.join(b.members(n4))}; pull-up {', '.join(f'{r} to {x}' for r, x in zip(pu, pu_rail))}",
        "ok" if "A1.15" in b.members(n4) and pu_rail == ["/+3V3_D"] else "NO",
        "Seed pin 15 = PB7 USART1_RX (Seed3 p6); Seed3 Fig. 7.1 270 Ω pull-up")
    R5, R2, R3, R6 = b.v("R5"), b.v("R2"), b.v("R3"), b.v("R6")
    if known(R5, R2, R3):
        rrx = R5 + R2 + R3
        need = H11L1_IF_ON_MAX * H11L1_GUARD
        res = {}
        for name, (vt, tol, ra, rc) in (("5 V", CA033_SENDER_5V), ("3.3 V", CA033_SENDER_33)):
            res[name] = (vt * (1 - tol) - H11L1_VF_MAX) / ((ra + rc + rrx) * 1.05)
        imax = (5.5 - H11L1_VF_MIN) / (rrx * 0.95)
        worst = min(res.values())
        row("midi_in.current", "midi", "U1 LED current from CA-033 senders",
            f"receiver series {fr(rrx)}; worst case {res['5 V'] * 1e3:.2f} mA (5 V sender), "
            f"{res['3.3 V'] * 1e3:.2f} mA (3.3 V sender); need {need * 1e3:.2f} mA; "
            f"5.5 V with no sender resistance {imax * 1e3:.1f} mA (limit {H11L1_IF_MAX * 1e3:.0f} mA)",
            "ok" if worst >= need and imax <= H11L1_IF_MAX else "NO",
            "onsemi p5 IF(on) max 1.6 mA + 10 % guard band, 30 mA max drive; CA-033 p2 RA/RC tables")
        M["midi_in_if_worst_mA"] = round(worst * 1e3, 3)
    if R6 is not None:
        io = V33 / R6
        row("midi_in.pullup", "midi", "U1 output current through R6",
            f"R6 {fr(R6)}: {io * 1e3:.1f} mA when low", "ok" if io <= H11L1_IO_MAX else "NO",
            "onsemi p4 IO 50 mA abs max; p5 VOL 0.4 V at RL 270 Ω")
    cs = b.caps_to_gnd(vcc) if vcc else []
    dd = sorted((round(b.dist(rp, "U1.6"), 2), r) for r, rp in cs if b.dist(rp, "U1.6") is not None)
    row("midi_in.decoupling", "midi", "Nearest capacitor on U1 VCC's net to U1.6",
        f"{dd[0][1]} {fc(b.v(dd[0][1]))} at {dd[0][0]:.2f} mm (pad centres)" if dd else "none",
        "info", "onsemi p7 Fig. 9 and Seed3 Fig. 7.1 show 0.1 µF at VCC")

    # ============ audio out: A1.18/19 -> C2/C3 -> R12/R13 -> U3 -> C6/C7 -> jack
    hp = None
    for ch, (seed, ci, ri, rf, cc, rl, inm, vo) in {
            "L": ("A1.18", "C2", "R12", "R14", "C6", "R22", "U3.8", "U3.7"),
            "R": ("A1.19", "C3", "R13", "R15", "C7", "R23", "U3.4", "U3.5")}.items():
        ok1, n1, e1, t1 = b.path(seed, [ci, ri])
        fb = sorted(x for x in b.between(rf))
        ok2, n2, e2, t2 = b.path(vo, [cc])
        jack = [x for x in e2 if re.match(r"J\d+\.[TR]$", x)]
        load = [x.split(".")[0] for x in e2 if x.startswith("R")]
        load_ok = load == [rl] and sorted(b.between(rl)) == sorted([n2, "GND"])
        ok = ok1 and inm in e1 and fb == sorted([b.net(inm), b.net(vo)]) and ok2 and len(jack) == 1 and load_ok
        hp = jack[0].split(".")[0] if jack else hp
        row(f"aout.{ch}.path", "audio out", f"Audio out {ch}: Seed → {ci} → {ri} → U3 → {cc} → jack",
            f"{t1}; {rf} between {fb[0]} and {fb[1]}; {t2}", "ok" if ok else "NO",
            "SLOS314B Fig. 25-style SE: Ci, Ri into IN−, Rf IN−→VO, C(C) to the load")
        cpin = [p for p in b.refpins.get(cc, []) if b.net(f"{cc}.{p}") == b.net(vo)]
        row(f"aout.{ch}.polarity", "audio out", f"{cc} polarity",
            f"{cc} pad {cpin[0] if cpin else '?'} on {b.net(vo)} (U3 output, DC at VDD/2); other pad to the jack at 0 V",
            "ok" if cpin == ["1"] else "NO", "KiCad CP footprints: pad 1 = +")
        Ci, Ri, Rf, Cc, Cb = b.v(ci), b.v(ri), b.v(rf), b.v(cc), b.v("C4")
        if known(Ci, Ri, Rf, Cc, Cb):
            g = Rf / Ri
            fin = 1 / (2 * math.pi * Ri * Ci)
            f16, f32 = 1 / (2 * math.pi * 16 * Cc), 1 / (2 * math.pi * 32 * Cc)
            e6l, e6r = Cb * TPA_RB_INT, Ci * Ri
            r32 = e6r / (32 * Cc)
            row(f"aout.{ch}.values", "audio out", f"Audio out {ch}: gain, corners, start-up rule",
                f"gain −{g:g}; input corner {fin:.1f} Hz; output corner {f16:.1f} Hz (16 Ω), {f32:.1f} Hz (32 Ω); "
                f"C4·230 kΩ = {e6l * 1e3:.1f} ms vs Ci·Ri = {e6r * 1e3:.2f} ms; Ci·Ri / (RL·C(C)) = "
                f"{e6r / (16 * Cc):.2f} (16 Ω), {r32:.2f} (32 Ω)",
                "ok" if e6l >= e6r else "NO", "SLOS314B p15 eq. 6 C(B)·230 kΩ ≥ Ci·Ri; eq. 8 asks Ci·Ri ≫ RL·C(C)")
            vpp = SEED_OUT_FS_VPP * g
            clip = 20 * math.log10(TPA_SWING_33 / vpp)
            row(f"aout.{ch}.headroom", "audio out", f"Audio out {ch}: U3 swing at full scale",
                f"Seed full scale {SEED_OUT_FS_VPP:.2f} Vpp × {g:g} = {vpp:.2f} Vpp vs {TPA_SWING_33} Vpp: "
                f"clips above {clip:+.1f} dBFS", "JUDGMENT" if clip < 0 else "ok",
                "Seed3 p7 0 dBFS = 1 Vrms; SLOS314B p15 VO(PP) 2.3 V at 3.3 V")
            M[f"aout_{ch}_clip_dBFS"] = round(clip, 2)
            M[f"aout_{ch}_eq8_ratio_32ohm"] = round(r32, 2)
    M["headphone_jack"] = hp
    row("aout.bypass", "audio out", "U3 BYPASS (pin 1)",
        f"{b.net('U3.1')}: {', '.join(b.members(b.net('U3.1')))}; C4 between {' and '.join(b.between('C4'))}",
        "ok" if sorted(b.between("C4")) == sorted([b.net("U3.1"), "GND"]) else "NO",
        "SLOS314B p2/p15: 0.1–1 µF from BYPASS to ground (pad nets only; R5-003 is the copper)")
    vdd = b.net("U3.6")
    cs = b.caps_to_gnd(vdd)
    lst = sorted((b.dist(rp, "U3.6"), r) for r, rp in cs)
    bulk = [(d, r) for d, r in lst if b.v(r) is not None and b.v(r) >= TPA_BULK_MIN]
    row("aout.supply", "audio out", f"Capacitors on U3 VDD ({vdd}) to GND (F-031)",
        "; ".join(f"{r} {fc(b.v(r))} at {d:.2f} mm" for d, r in lst) or "none",
        "n/a" if any(b.v(r) is None for _, r in lst) else ("ok" if bulk else "JUDGMENT"),
        "SLOS314B p14: 0.1 µF as close as possible and ≥ 10 µF aluminium electrolytic near the amp")
    M["u3_bulk"] = [r for _, r in bulk]

    # ============ audio in: J4
    nt = b.net("J4.T")
    row("ain.path", "audio in", "Audio in J4",
        f"J4.T {nt}: {', '.join(b.members(nt))}; J4.R = {b.state('J4.R')}; J4.S = {b.state('J4.S')}",
        "ok" if set(b.members(nt)) == {"J4.T", "A1.16"} else "NO",
        "Seed3 p4: Audio_In AC-coupled, ±1.8 V abs max")
    row("ain.ring", "audio in", "J4 ring", f"J4.R = {b.state('J4.R')}",
        "JUDGMENT" if b.state("J4.R") == "GND" else "ok",
        "a stereo plug's ring (right channel) is shorted to ground")

    # ============ microphone: MK1 -> U4 MAX9814 -> A1.17
    ok1, n1, e1, t1 = b.path("MK1.2", ["C11"])
    ok2, n2, e2, t2 = b.path("U4.13", ["R20"])
    ok3, n3, e3, t3 = b.path("U4.6", ["C12"])
    ok = ok1 and "U4.8" in e1 and ok2 and "MK1.2" in e2 and ok3 and e3 == ["A1.17"] \
        and b.net("MK1.1") == "GND"
    row("mic.path", "mic", "Mic capsule → U4 → Seed pin 17",
        f"{t1}; {t2}; {t3}; MK1.1 = {b.state('MK1.1')}", "ok" if ok else "NO", "Maxim p11 typical application")
    straps = {"A/R (9)": b.state("U4.9"), "GAIN (10)": b.state("U4.10"), "SHDN (2)": b.state("U4.2"),
              "VDD (5)": b.state("U4.5")}
    vnet = b.net("U4.5")
    def lvl(s):
        return "GND" if s == "GND" else ("open" if s == "open" else ("VDD" if s.startswith("/+3V3") or s == vnet else s))
    ar, gn = lvl(straps["A/R (9)"]), lvl(straps["GAIN (10)"])
    row("mic.straps", "mic", "U4 A/R, GAIN, SHDN",
        "; ".join(f"{k} = {v}" for k, v in straps.items())
        + f" → A/R 1:{MAX_AR.get(ar, '?')}, gain {MAX_GAIN.get(gn, '?')} dB, "
        + ("enabled" if b.net("U4.2") == vnet else "SHDN not on VDD"),
        "ok" if b.net("U4.2") == vnet and ar in MAX_AR and gn in MAX_GAIN else "NO", "Maxim p7 pin functions")
    th = sorted(b.between("R19")), sorted(b.between("R18"))
    R18, R19, R20, C8, C9, C10, C11, C12, C13 = (b.v(x) for x in "R18 R19 R20 C8 C9 C10 C11 C12 C13".split())
    topo = th[0] == sorted([b.net("U4.13"), b.net("U4.14")]) and th[1] == sorted([b.net("U4.14"), "GND"])
    caps = {"C8": "U4.1", "C9": "U4.3", "C10": "U4.12", "C13": "U4.5"}
    ctopo = all(sorted(b.between(c)) == sorted([b.net(p), "GND"]) for c, p in caps.items())
    row("mic.parts", "mic", "U4 TH divider and CT, CG, BIAS, VDD capacitors",
        f"R19 {' – '.join(th[0])}; R18 {' – '.join(th[1])}; "
        + "; ".join(f"{c} {b.net(p)}–GND" for c, p in caps.items()), "ok" if topo and ctopo else "NO",
        "Maxim p11")
    if known(R18, R19, C8, C10, C11, C13):
        vth = MAX_VMICBIAS * R18 / (R18 + R19)
        att = MAX_ATTACK_K * C8
        rel = att * MAX_AR.get(ar, float("nan"))
        fin = 1 / (2 * math.pi * MAX_ZIN * C11)
        row("mic.values", "mic", "U4 threshold, timing, input corner",
            f"VTH {vth:.2f} V → output clamp {2 * vth:.2f} Vpp (Seed input {SEED_IN_VPP} Vpp); attack {att * 1e3:.2f} ms, "
            f"release {rel * 1e3:.0f} ms; input corner {fin:.1f} Hz; BIAS cap {fc(C10)}, VDD cap {fc(C13)}, "
            f"CG {fc(C9)}, output cap {fc(C12)}, R20 {fr(R20)}",
            "ok" if 2 * vth <= SEED_IN_VPP and C10 >= MAX_BIAS_CAP * 0.99 and C13 >= MAX_VDD_CAP else "NO",
            "Maxim p3 VMICBIAS 2.0 V; p9 attack 2400·CCT, Table 1; p10 clamp 2·VTH; p2 ZIN 100 kΩ; p7 0.47 µF, 1 µF")
        M["mic_vth_V"], M["mic_attack_ms"], M["mic_release_ms"] = round(vth, 3), round(att * 1e3, 3), round(rel * 1e3, 1)
    fbn = sorted(b.between("FB2"))
    row("mic.supply", "mic", "U4 supply", f"FB2 between {fbn[0]} and {fbn[1]}; "
        + "; ".join(f"{r} {fc(b.v(r))} at {b.dist(rp, 'U4.5'):.2f} mm" for r, rp in b.caps_to_gnd(vnet)),
        "ok" if b.net("U4.5") in fbn and "/+3V3_A" in fbn else "NO", "Maxim p7 VDD bypass 1 µF")

    # ============ USB: P2 -> U2 USBLC6-2P6 -> A1.36/37
    for sig, conn, esd_c, esd_m, seed in (("D+", ("P2.A6", "P2.B6"), "U2.3", "U2.4", "A1.37"),
                                         ("D−", ("P2.A7", "P2.B7"), "U2.1", "U2.6", "A1.36")):
        nc, nm = b.net(conn[0]), b.net(esd_m)
        okc = set(b.members(nc)) == {*conn, esd_c}
        okm = set(b.members(nm)) == {esd_m, seed}
        fn = (m["func"].get(tuple(esd_c.split(".")), ""), m["func"].get(tuple(esd_m.split(".")), ""))
        dmin = min(b.dist(c, esd_c) for c in conn)
        row(f"usb.{'p' if sig == 'D+' else 'n'}", "usb", f"USB {sig}: P2 → U2 → Seed",
            f"{nc}: {', '.join(b.members(nc))}; {nm}: {', '.join(b.members(nm))}; U2 pins "
            f"{esd_c.split('.')[1]}/{esd_m.split('.')[1]} = {fn[0] or '?'}/{fn[1] or '?'}; Seed pin = "
            f"{SEED_AF[int(seed.split('.')[1])]}; P2 pad → U2 pad {dmin:.2f} mm",
            "ok" if okc and okm else "NO",
            "YTL p1: pins 1–6 and 3–4 are joined (flow-through); Seed3 p6; AN4879 p14–16 ESD close to the connector")
        M[f"usb_{'p' if sig == 'D+' else 'n'}_p2_to_u2_mm"] = round(dmin, 3)
    vb = b.net("U2.5")
    row("usb.vbus", "usb", "U2 VBUS (pin 5), GND (pin 2)",
        f"{vb}: {', '.join(b.members(vb))}; U2.2 = {b.state('U2.2')}",
        "ok" if b.net("U2.2") == "GND" and all(x.startswith(("P2.", "U2.")) for x in b.members(vb)) else "NO",
        "YTL p1")
    R16, R17 = b.v("R16"), b.v("R17")
    cc = [sorted(b.between(r)) for r in ("R16", "R17")]
    okt = cc[0] == sorted([b.net("P2.A5"), "GND"]) and cc[1] == sorted([b.net("P2.B5"), "GND"])
    tol = [m["tol"].get(r) for r in ("R16", "R17")]
    okv = known(R16, R17) and all(abs(x - RD_NOM) <= RD_NOM * RD_TOL for x in (R16, R17))
    row("usb.cc", "usb", "CC1/CC2 Rd",
        f"R16 {fr(R16)} P2.A5→GND; R17 {fr(R17)} P2.B5→GND",
        "ok" if okt and okv else ("n/a" if okt and not known(R16, R17) else "NO"),
        "USB Type-C R2.0 Table 4-25: Rd 5.1 kΩ ±20 %",
        f"tolerance R16 {tol[0]}, R17 {tol[1]}" if all(tol) else "")

    # ============ SD: P1 -> Seed SDMMC1
    sd = []
    oksd = True
    for pin, sig, seed in (("7", "D0", 5), ("8", "D1", 4), ("1", "D2", 3), ("2", "D3", 2), ("3", "CMD", 6),
                           ("5", "CLK", 7)):
        n = b.net(f"P1.{pin}")
        ms = b.members(n)
        pu = [x.split(".")[0] for x in ms if x.startswith("R")]
        rails = [b.net(b.other(r, [x for x in ms if x.startswith(r + ".")][0])) for r in pu]
        vals = [fr(b.v(r)) for r in pu]
        sd.append(f"{sig} P1.{pin}→A1.{seed}" + (f" +{pu[0]} {vals[0]}→{rails[0]}" if pu else ""))
        oksd &= f"A1.{seed}" in ms and (sig == "CLK") == (not pu)
    row("sd.map", "sd", "microSD P1 → Seed SDMMC1",
        "; ".join(sd) + f"; VDD P1.4 = {b.state('P1.4')}", "ok" if oksd else "NO",
        "Seed3 p6 SDMMC1 pins, p33 47 kΩ pull-ups on CMD/D0–D3")
    row("sd.detect", "sd", "Card-detect switch (F-022)",
        f"P1.10 DET_A = {b.state('P1.10')}; P1.9 DET_B = {b.state('P1.9')}",
        "JUDGMENT" if b.is_open("P1.10") else "ok",
        "Hirose DM3 p1/p3: switch between (A) and (B), closed with a card in")

    # ============ control inputs
    pulls, nopull = [], []
    for k in range(1, 41):
        n = b.net(f"A1.{k}")
        if not n or n == "GND" or n.startswith("/+"):
            continue
        ms = b.members(n)
        if not any(x.startswith(("ENC", "TAC")) for x in ms):
            continue
        rs = [x.split(".")[0] for x in ms if re.match(r"R\d", x)]
        cs = [x.split(".")[0] for x in ms if re.match(r"C\d", x)]
        if rs:
            r, c = rs[0], (cs[0] if cs else None)
            tau = b.v(r) * b.v(c) if c and known(b.v(r), b.v(c)) else None
            pulls.append(f"{n} {r} {fr(b.v(r))}" + (f" {c} {fc(b.v(c))} τ {tau * 1e6:.0f} µs" if tau else ""))
        else:
            nopull.append(f"{n} (A1.{k})")
    row("inputs.pullups", "inputs", "Encoder and switch inputs with external pull-ups", "; ".join(pulls), "info")
    row("inputs.internal", "inputs", "Switch inputs with no external pull-up (firmware must enable one)",
        "; ".join(nopull), "info", "DS12556 p127: internal pull-up 30–50 kΩ")
    i2c = sorted(n for n in b.by_net if re.search(r"(?i)i2c|sda|scl(?!k)", n))
    row("i2c.none", "inputs", "I2C nets (F-027)", f"{len(i2c)} nets: {', '.join(i2c) or 'none'}; "
        f"Seed pins 12/13 (I2C1) carry {b.net('A1.12')}, {b.net('A1.13')}", "ok" if not i2c else "NO")
    t = []
    for k in SEED_33_ONLY:
        n = b.net(f"A1.{k}")
        t.append(f"A1.{k} {n}: " + ",".join(x for x in b.members(n) if x != f"A1.{k}"))
    row("seed.3v3only", "inputs", "Seed 3.3 V-only pins (24, 25, 28, 29, 30)", "; ".join(t), "info", "Seed3 p4")

    return rows, M


def chains():
    """Signal chains whose copper is summed for F-030 (net lists)."""
    return {
        "audio out L (Seed → U3 → jack)": ["AUDIO_OUT_L", "Net-(C2-Pad2)", "Net-(U3-IN1-)", "Net-(U3-VO1)",
                                           "HEADPHONE_OUT_L"],
        "audio out R (Seed → U3 → jack)": ["AUDIO_OUT_R", "Net-(C3-Pad2)", "Net-(U3-IN2-)", "Net-(U3-VO2)",
                                           "HEADPHONE_OUT_R"],
        "audio in (J4 → Seed)": ["AUDIO_IN_L"],
        "mic (MK1 → U4 → Seed)": ["/MIC_HOT", "Net-(U4-MICIN)", "Net-(U4-MICOUT)", "AUDIO_MIC_IN_R"],
        "USB D+ (P2 → U2 → Seed)": ["/USB_IN_P", "/USB_IN_MCU_P"],
        "USB D− (P2 → U2 → Seed)": ["/USB_IN_N", "/USB_IN_MCU_N"],
    }
