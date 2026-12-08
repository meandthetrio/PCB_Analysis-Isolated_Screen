#!/usr/bin/env python3
"""V6 change 1: move TAC_SHIFT_L1 and TAC_SHIFT_R1 5 mm outward (user request, 2026-12-08).

Edits v6/WavetableController.kicad_pcb in place (a copy of rev5/, which is never edited):
  - TAC_SHIFT_L1: x -5.000 mm; TAC_SHIFT_R1: x +5.000 mm (y, rotation and side unchanged)
  - reroutes the one F.Cu stub of each switch net to the moved pad 2; nothing else is moved
  - refills the GND zone so pad 1 (GND) reconnects through the pour
Track width 0.3 mm (as the stubs it replaces), net class clearance 0.2 mm.

Usage: cp rev5/WavetableController.kicad_pcb v6/ && tools/v6_move_shift_buttons.py v6/WavetableController.kicad_pcb
(run it on a fresh copy of the Rev5 board: it asserts that the old stubs are there)
"""
import sys

import pcbnew

MM = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
DX = {"TAC_SHIFT_L1": -5.0, "TAC_SHIFT_R1": +5.0}
# old stub (start -> end at the old pad 2), replaced by the new path
REROUTE = {
    "/TAC_SHIFT_L": {"remove": [((106.25, 70.25), (106.25, 68.925)), ((106.25, 68.925), (104.0, 66.675))],
                     # via at (106.25, 70.25) stays; jog right, go up past the moved peg, over pad 1,
                     # down into pad 2.
                     # x 107.25, not 106.25: straight up from the via passes the moved peg (104.75,
                     # 69.175, Ø2.2) at 0.25 mm; the jog gives 1.25 mm (the via itself stays 0.45 mm
                     # from it, as planned). The room is free since the switch left it.
                     # y 64.0, not lower: the GND zone (local clearance 0.5, thermal gap 0.5, min width
                     # 0.25) then still fills between this track and pad 1 (GND), so pad 1 keeps its
                     # upward thermal spoke on F.Cu. At y 65.25 the first trial left it one spoke
                     # (DRC starved_thermal), a warning V5 does not have for this pad.
                     "path": [(106.25, 70.25), (107.25, 69.25), (107.25, 64.0), (101.675, 64.0), (99.0, 66.675)]},
    "/TAC_SHIFT_R": {"remove": [((242.5, 72.925), (236.25, 66.675))],
                     "path": [(242.5, 72.925), (242.5, 67.925), (241.25, 66.675)]},
}


def same(a, b):
    return abs(a.x - b.x) < MM(0.001) and abs(a.y - b.y) < MM(0.001)


def main(path):
    # fixed seed, so the new tracks get the same UUIDs on every run and the build is
    # byte-for-byte reproducible (KiCad sorts tracks by UUID when it saves)
    pcbnew.KIID.SeedGenerator(20261208)
    b = pcbnew.LoadBoard(path)
    for fp in b.GetFootprints():
        if fp.GetReference() in DX:
            fp.Move(P(DX[fp.GetReference()], 0.0))
    for net, r in REROUTE.items():
        tracks = [t for t in b.GetTracks() if t.GetNetname() == net and t.GetClass() == "PCB_TRACK"]
        for (s, e) in r["remove"]:
            hit = [t for t in tracks if same(t.GetStart(), P(*s)) and same(t.GetEnd(), P(*e))]
            assert len(hit) == 1, (net, s, e, len(hit))
            layer, width, netcode = hit[0].GetLayer(), hit[0].GetWidth(), hit[0].GetNetCode()
            b.Remove(hit[0])
        for a, c in zip(r["path"], r["path"][1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(P(*a))
            t.SetEnd(P(*c))
            t.SetLayer(layer)
            t.SetWidth(width)
            t.SetNetCode(netcode)
            b.Add(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    for fp in b.GetFootprints():
        if fp.GetReference() in DX:
            print(fp.GetReference(), "now at", pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y),
                  [(p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(p.GetPosition().x), 3)) for p in fp.Pads()])


if __name__ == "__main__":
    main(sys.argv[1])
