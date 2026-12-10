#!/usr/bin/env python3
"""Check that no track or via on a board enters the isolation gap, and that each ground stays on its own side.
  <KiCad python3> tools/check_gap.py <board.kicad_pcb> <gap x0> <gap x1> <usb side: left|right>"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); x0, x1, usb = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
bad = 0
for t in b.GetTracks():
    xs = [pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetEnd().x)]
    w = pcbnew.ToMM(t.GetWidth()) / 2
    lo, hi = min(xs) - w, max(xs) + w
    net = t.GetNetname()
    if lo < x1 and hi > x0: bad += 1; print('IN GAP', net, xs)
    side = 'left' if hi <= x0 else 'right'
    if net in ('GND', 'GND_USB') and lo >= x1 or hi <= x0:
        if (net == 'GND_USB') != (side == usb) and net in ('GND', 'GND_USB'): bad += 1; print('WRONG SIDE', net, xs)
for fp in b.GetFootprints():
    for p in fp.Pads():
        x = pcbnew.ToMM(p.GetPosition().x); net = p.GetNetname()
        if net in ('GND', 'GND_USB') and (net == 'GND_USB') != (('left' if x < x0 else 'right') == usb):
            bad += 1; print('PAD ON WRONG SIDE', fp.GetReference(), p.GetNumber(), net, x)
print('gap check:', 'OK' if not bad else f'{bad} problems'); sys.exit(1 if bad else 0)
