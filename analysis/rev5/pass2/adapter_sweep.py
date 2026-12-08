#!/usr/bin/env python3
"""R5-021: LED anode resistor power against the voltage at the barrel jack.

Reads led_drive.csv (written by pass2_power.py from the schematic netlist) for
each die's colour and anode resistor value, then asks two questions:

  1. at a given adapter voltage, how hard does each resistor work against its
     rating, with the LED colour held fully on (100 % duty)?
  2. at what adapter voltage does each resistor reach its rating?
  3. (added 2026-12-08) the same at a sustained PWM duty below 100 %: the user
     reports the LEDs "never run at full brightness nonstop" and "are typically
     running at 1/4 brightness when constantly on". The transistors are
     switched fully on or off (pass2_power.py: forced beta <= 7.6), so dimming
     is the LED on for a fraction of the time: average P_R = duty x P_R(on).
     Dimming by a lower current instead (pin 30 / PA4 is also DAC1_OUT1,
     Seed3 v2.1 p6) would cut P_R faster, as current squared.
     Brief full-on peaks of 1.7-2x the rating sit far inside the maker's
     short-time overload test, 2.5 x RCWV = 6.25 x rated power for 5 s
     [UNI-ROYAL p7]; the rating applies to the sustained average.

Model (an upper bound on the resistor's power, like pass2_power.py's IF_high):
  /+9V_FLAG = V_plug - bridge drop (two 1N5817W conduct; ferrite and copper
              drops are ignored, which only raises /+9V_FLAG)
  P_R       = (/+9V_FLAG - VF_typ)^2 / R, with VCE(sat) taken as 0

Sources:
  [DS Wurth 150505M173300 rev 003.000 p2] VF typ at 20 mA: R 2.0, G 3.2, B 3.2 V.
  [DS Jingdao 1N5817W 2016.01 p1] VF <= 0.45 V per diode at 1 A -> 0.9 V for two (max).
  [DS Jingdao 1N5817W p2 Fig. 3, 20 V curve, read off the graph] about 0.35-0.39 V per
      diode at 0.1-1 A -> 0.7 V for two is used as "typical" (the low end, so
      /+9V_FLAG and the resistor power come out high, not low).
      The board draws about 0.37-0.77 A (input_budget.csv).
  A bridge drop of 0 V is also reported: no real part gets there, so it is a hard bound.
  [DS UNI-ROYAL Chip Series SMD-SP-001 V.11 p5] power rating 0603 1/10 W, 0805 1/8 W,
      1206 1/4 W; [p6] constant to 70 C ambient, derated to zero at 155 C.
  BOM C23193 (0603WAF5100T5E, 510 ohm) and C23151 (0603WAF3900T5E, 390 ohm): WA = 1/10 W [p2].

Usage: adapter_sweep.py LED_DRIVE_CSV OUT_DIR
"""
import csv
import math
import os
import sys

VF_TYP = {"R": 2.0, "G": 3.2, "B": 3.2}
DROP = {"bound_0V": 0.0, "typical_0.7V": 0.7, "max_0.9V": 0.9}
RATING_MW = {"0603": 100.0, "0805": 125.0, "1206": 250.0}
PLUGS = [9.0, 9.5, 10.0, 10.5, 11.0, 12.0, 13.0, 15.0]
# Alternative values that stay in 0603 (BOM change only): the smallest E12/E24
# values that keep P_R <= 100 mW at /+9V_FLAG = 10.0 V.
ALT_OHM = {"R": 680.0, "G": 470.0, "B": 470.0}
DUTIES = [1.0, 0.5, 0.25]


def p_mw(v_flag, vf, ohm):
    return max(v_flag - vf, 0.0) ** 2 / ohm * 1e3


def v_flag_at(rating_mw, vf, ohm):
    return vf + math.sqrt(rating_mw / 1e3 * ohm)


def main(led_csv, out):
    os.makedirs(out, exist_ok=True)
    dies = []
    for r in csv.DictReader(open(led_csv)):
        dies.append((r["led"], r["colour"], r["anode_R"], float(r["anode_R_value"].rstrip("Rr"))))
    # one row per distinct (colour, ohm): LED1 and LED2 are the same circuit
    kinds = sorted({(c, ohm) for _, c, _, ohm in dies}, key=lambda k: (-k[1], k[0]))
    refs = {k: sorted(ref for _, c, ref, ohm in dies if (c, ohm) == k) for k in kinds}

    rows = []
    for c, ohm in kinds:
        for vp in PLUGS:
            row = [c, int(ohm), " ".join(refs[(c, ohm)]), vp]
            for d in DROP.values():
                p = p_mw(vp - d, VF_TYP[c], ohm)
                row += [round(p, 1), round(p / RATING_MW["0603"], 2)]
            p_alt = p_mw(vp - DROP["typical_0.7V"], VF_TYP[c], ALT_OHM[c])
            i_now = max(vp - DROP["typical_0.7V"] - VF_TYP[c], 0) / ohm * 1e3
            i_alt = max(vp - DROP["typical_0.7V"] - VF_TYP[c], 0) / ALT_OHM[c] * 1e3
            row += [round(i_now, 1), int(ALT_OHM[c]), round(p_alt, 1), round(i_alt, 1)]
            rows.append(row)
    hdr = ["colour", "R_ohm", "refs", "V_plug"]
    for k in DROP:
        hdr += [f"P_R_mW_drop_{k}", f"x_0603_rating_drop_{k}"]
    hdr += ["IF_mA_typical", "alt_R_ohm", "alt_P_R_mW_typical", "alt_IF_mA_typical"]
    with open(os.path.join(out, "adapter_sweep.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        w.writerows(rows)

    th = []
    for c, ohm in kinds + [(c, ALT_OHM[c]) for c in ("R", "B")]:
        for pkg, rating in RATING_MW.items():
            vf = v_flag_at(rating, VF_TYP[c], ohm)
            th.append([c, int(ohm), pkg, rating, round(vf, 2)] + [round(vf + d, 2) for d in DROP.values()])
    with open(os.path.join(out, "adapter_thresholds.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["colour", "R_ohm", "package", "rating_mW", "V_9VFLAG_at_rating"]
                   + [f"V_plug_at_rating_drop_{k}" for k in DROP])
        w.writerows(th)

    du = []
    for c, ohm in kinds:
        for d in DUTIES:
            vf_at = v_flag_at(RATING_MW["0603"] / d, VF_TYP[c], ohm)
            row = [c, int(ohm), " ".join(refs[(c, ohm)]), d, round(vf_at, 2),
                   round(vf_at + DROP["typical_0.7V"], 2), round(vf_at + DROP["bound_0V"], 2)]
            for vp in (9.0, 12.0):
                pt = p_mw(vp - DROP["typical_0.7V"], VF_TYP[c], ohm) * d
                pb = p_mw(vp - DROP["bound_0V"], VF_TYP[c], ohm) * d
                row += [round(pt, 1), round(pb, 1)]
            pk12t = p_mw(12.0 - DROP["typical_0.7V"], VF_TYP[c], ohm)
            pk12b = p_mw(12.0 - DROP["bound_0V"], VF_TYP[c], ohm)
            row += [round(min(1.0, RATING_MW["0603"] / pk12t), 2), round(min(1.0, RATING_MW["0603"] / pk12b), 2)]
            du.append(row)
    with open(os.path.join(out, "adapter_duty.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["colour", "R_ohm", "refs", "duty", "V_9VFLAG_at_100mW_avg", "V_plug_at_100mW_avg_typical",
                    "V_plug_at_100mW_avg_bound", "P_avg_mW_9V_typical", "P_avg_mW_9V_bound",
                    "P_avg_mW_12V_typical", "P_avg_mW_12V_bound", "max_duty_12V_typical", "max_duty_12V_bound"])
        w.writerows(du)

    for r in du:
        print(f"{r[0]} {r[1]} ohm duty {r[3]:.2f}: 100 mW average at plug {r[5]:.2f} V typical ({r[6]:.2f} bound); "
              f"9 V {r[7]} ({r[8]}) mW, 12 V {r[9]} ({r[10]}) mW; max duty at 12 V {r[11]} ({r[12]})")
    for r in th:
        print(f"{r[0]} {r[1]:4d} ohm {r[2]} ({r[3]:.0f} mW): rating reached at /+9V_FLAG {r[4]:.2f} V = plug "
              f"{r[5]:.2f} V (0 V drop) / {r[6]:.2f} V (typical) / {r[7]:.2f} V (max drop)")
    for r in rows:
        print(f"{r[0]} {r[1]} ohm @ {r[3]:4.1f} V plug: {r[4]:6.1f} mW ({r[5]:.2f}x) bound, {r[6]:6.1f} mW "
              f"({r[7]:.2f}x) typical, {r[8]:6.1f} mW max drop; IF {r[10]} mA; alt {r[11]} ohm {r[12]} mW")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
