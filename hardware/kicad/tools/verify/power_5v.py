#!/usr/bin/env python3
"""How much of the USB 5 V reaches the looper's two converters? Run with KiCad's python (it needs pcbnew).

The track lengths are measured on the control board; the cable, connector and ferrite resistances and the load are assumptions,
listed below. The Traco TBA 2 is specified from 4.5 V. An estimate to bound the risk, not a measurement."""
import heapq, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from common import *
OHM_PER_SQUARE = 0.0005            # 1 oz copper
FERRITE, CONNECTOR = 0.10, 0.05    # FB1's DC resistance; USB-C contacts, both ends, out and back
CABLES = {'1 m, 24 AWG power wires': 0.17, '2 m, 28 AWG power wires': 0.85}   # out and back
LOADS = {'estimate, low': 0.60, 'estimate, high': 0.65, 'if the Seed3 draws 100 mA more': 0.78}
board = pcbnew.LoadBoard(f'{KICAD}/ghost-fader-looper-control.kicad_pcb')
def pad(ref, n): return next(p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber() == n)
def track_ohms(a, b):
    """Resistance of the shortest run of track between two pads on the same net."""
    net, pts, edges = pad(*a).GetNetname(), [], {}
    def node(v):
        for i, q in enumerate(pts):
            if abs(q[0] - v.x) < 3e5 and abs(q[1] - v.y) < 3e5: return i
        pts.append((v.x, v.y)); return len(pts) - 1
    start, end = node(pad(*a).GetPosition()), node(pad(*b).GetPosition())
    for t in board.GetTracks():
        if t.GetNetname() != net or t.GetClass() != 'PCB_TRACK': continue
        i, j, r = node(t.GetStart()), node(t.GetEnd()), t.GetLength() / t.GetWidth() * OHM_PER_SQUARE
        edges.setdefault(i, []).append((j, r)); edges.setdefault(j, []).append((i, r))
    heap, seen = [(0, start)], set()
    while heap:
        d, i = heapq.heappop(heap)
        if i == end: return d
        if i in seen: continue
        seen.add(i)
        for j, r in edges.get(i, []): heapq.heappush(heap, (d + r, j))
    sys.exit(f'no track from {a} to {b}')
fb = next(n for n in ('1', '2') if pad('FB1', n).GetNetname() == pad('U9', '14').GetNetname())
tracks = track_ohms(('U9', '14'), ('FB1', fb)) + max(track_ohms(('FB1', '2' if fb == '1' else '1'), (ps, '1')) for ps in ('PS1', 'PS2'))
print(f'Board tracks, XIAO 5V pin to the further converter: {tracks*1000:.0f} mohm (the return is the ground pour, not counted)\n')
print('Volts at the converters (the TBA 2 needs 4.5):')
for cable, rc in CABLES.items():
    for port in (5.0, 4.75):
        for load, amps in LOADS.items():
            v = port - amps * (rc + CONNECTOR + FERRITE + tracks)
            print(f'  {"ok  " if v >= 4.5 else "LOW "} {v:.2f} V   {port:.2f} V port, {cable}, {amps:.2f} A ({load})')
ref = 5.0 - LOADS['estimate, high'] * (CABLES['1 m, 24 AWG power wires'] + CONNECTOR + FERRITE + tracks)
print(); check(ref >= 4.6, f'a 5.00 V port and a short thick cable leave {ref - 4.5:.2f} V of margin at the high estimate')
finish()
