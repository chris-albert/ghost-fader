#!/usr/bin/env python3
"""Build the looper's two boards: ghost-fader-looper-main.kicad_pcb and ghost-fader-looper-control.kicad_pcb.

Run with KiCad's bundled Python (it needs the pcbnew module), from the netlist of the looper schematic:
  kicad-cli sch export netlist --format kicadsexpr -o /tmp/gf-looper.net ghost-fader-looper.kicad_sch
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/build_pcb_looper.py /tmp/gf-looper.net

Both boards are 150 x 38 mm and sit one above the other with all four edges flush.

  main board: the rev D stack main board (jacks and the whole analog path, one audio ground pour per layer) with a
    20-way link header J5 in place of the 12-way one and two more summing resistors, R18 / R19, standing upright
    beside the summer. Its four standoff holes have not moved.
  control board: the USB ground island is the right 41.5 mm (XIAO with its USB-C at the rear edge, LED, DIP switch,
    ferrite, reservoir); the 2 mm gap at x 106.5-108.5 is straddled by C45, PS1, PS2, U8 and R17. Left of it, all on the
    audio ground: rail filters and the 78L05, the ribbon slot, J6, and the Daisy Seed3 on sockets along the front edge (loop
    relay and a few low parts on the board under it) with its
    USB-C pointing right and its audio pins at the left end, where the record (U12) and playback (U13) buffers are,
    as far from the two DC-DC converters as the board allows.

The control board stands on four M3 x 20 mm standoffs: 20, not 15, because here it reaches over the jack bodies at both
ends. A 20-way IDC ribbon joins J5 and J6 pin for pin. Hole pattern, both boards: (67, 3.8), (67, 34), (119.25, 3.8),
(119.25, 34). The holes are board-only footprints inside a 3.4 mm radius copper keepout.

Coordinates are mm, origin top-left of each board, y down, rear edge (USB-C, jack bodies centred at 10 and 28 mm) at y = 0.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse
import pcbnew
from pcbnew import VECTOR2I, EDA_ANGLE, DEGREES_T

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
NETFILE = sys.argv[1]
FPDIR = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
H = 38.0
WM = WC = 150.0

def mm(v): return pcbnew.FromMM(v)
def pt(x, y): return VECTOR2I(mm(x), mm(y))

# ---------------------------------------------------------------- main board (the rev D stack main board, see build_pcb_stack.py)
JY_L, JY_R = 10.0, 28.0                             # jack body centres across the board, 18 mm apart; the hole axis is 1.44 mm further from the T pad row
def jack_in(c): return (WM - 15.5, c - 5.79, 0)     # nose points +x (right end)
def jack_out(c): return (15.5, c + 5.79, 180)       # nose points -x (left end)
PLACE_MAIN = {
    'J1': jack_in(JY_L), 'J2': jack_in(JY_R), 'J3': jack_out(JY_L), 'J4': jack_out(JY_R),
    'C9': (26.5, 2.5, 270), 'C10': (26.5, 11, 270), 'C15': (26.5, 19.5, 270), 'C16': (26.5, 28, 270),
    'C1': (124.4, 2.5, 270), 'C2': (124.4, 11, 270), 'C7': (124.4, 19.5, 270), 'C8': (124.4, 28, 270),
    'C17': (31.5, 4.1, 0), 'U6': (33, 10, 0), 'C18': (31.5, 16, 0),
    'C19': (31.5, 21.9, 0), 'U7': (33, 27.9, 0), 'C20': (31.5, 33.9, 0),
    'R10': (38.5, 2.5, 0), 'R11': (38.5, 6, 0), 'R12': (38.5, 9.5, 0), 'R13': (38.5, 13, 0),
    'C33': (38.5, 16.5, 0), 'C34': (46, 16.5, 0), 'C35': (38.5, 20, 0), 'C36': (46, 20, 0),
    'C31': (38.5, 23.5, 0), 'C32': (46, 23.5, 0),
    'R2': (38.5, 27.5, 0), 'R3': (38.5, 31, 0), 'R6': (38.5, 34.5, 0),
    'R4': (51, 2.5, 0), 'R5': (51, 6, 0), 'R8': (51, 9.5, 0), 'U5': (54, 14, 0), 'R9': (52, 26.5, 0), 'R7': (52, 29.5, 0), 'C40': (52.5, 34.6, 0),
    'C25': (64.9, 8.45, 270), 'C28': (68, 8.45, 270), 'C26': (71.1, 8.45, 270), 'C29': (74.2, 8.45, 270),
    'C4': (65.1, 17.35, 0), 'C5': (65.1, 23.65, 0), 'C3': (71.9, 17.35, 0), 'C6': (71.9, 23.65, 0),
    # loop-return summing resistors, upright, in the gap between the coupling caps and the front standoff
    'R18': (67.44, 28.8, 180), 'R19': (73.34, 28.8, 180),
    'U3': (77.3, 12.5, 90), 'U4': (95.6, 24.5, 270), 'C27': (78, 18.5, 0), 'C30': (86, 21.5, 90), 'C14': (90, 19, 0), 'R15': (78, 35.8, 0),
    # 20-way board link in the column the 12-way one used; the plug-sense pull-ups that sat under it are on the control board
    'J5': (103.84, 29.96, 180),
    'C22': (109.5, 3.5, 0), 'U1': (111.5, 10, 180), 'C21': (109.5, 16, 0),
    'C24': (109.5, 21, 0), 'U2': (111.5, 28, 180), 'C23': (109.5, 34.5, 0),
    'C42': (118, 11.5, 0), 'C41': (118, 18.5, 0), 'C43': (118, 25.5, 0),
}
HOLES_MAIN = [(67, 3.8), (67, 34), (119.25, 3.8), (119.25, 34)]
LABELS_MAIN = {
    'C4': (69.75, 17.35, 90), 'C3': (69.75, 20.5, 90), 'C5': (69.75, 23.65, 90), 'C6': (69.75, 26.3, 90),
    'U5': (57.8, 17.8, 90), 'U3': (86.2, 8.7, 0), 'U4': (86.7, 28.3, 0), 'C30': (86, 19, 90), 'J5': (102.57, 3.9, 0),
    'U1': (111.5, 10, 0), 'U2': (111.5, 28, 0), 'U6': (33, 10, 0), 'U7': (33, 27.9, 0),
    'C17': (29.0, 4.1, 90), 'C18': (29.0, 16, 90), 'C19': (29.0, 21.9, 90), 'C20': (29.0, 33.9, 90),
}

# ---------------------------------------------------------------- control board
AUDIO = [(0, 0), (106.5, 0), (106.5, H), (0, H)]
GAP = [(106.5, 0), (108.5, 0), (108.5, H), (106.5, H)]
ISLAND = [(108.5, 0), (WC, 0), (WC, H), (108.5, H)]
PLACE_CTRL = {
    # USB island (x > 108.5): XIAO with its USB-C at the rear edge, LED left of it, LED resistor, DIP switch under it,
    # reservoir, ferrite down the right edge, isolator side 1 bypass
    'U9': (137, 11.3, 0), 'LED1': (125.4, 1.3, 270), 'R16': (124.5, 8.5, 270), 'SW1': (133.2, 25.5, 0),
    'C11': (125.5, 26, 0), 'FB1': (147.8, 23.6, 270), 'C39': (113.7, 23.2, 270),
    # across the gap (x 106.5-108.5), rear to front: C45, PS1, PS2 (input pins at 112.58 / 110.04, outputs from 104.96),
    # U8 (pins 1-4 on the USB side at 109.98, 5-8 at 105.02), R17
    'C45': (110, 2.5, 180), 'PS1': (112.58, 11.15, 270), 'PS2': (112.58, 19.65, 270), 'U8': (107.5, 25.5, 180), 'R17': (112.56, 31.5, 180),
    'C44': (101, 23.2, 270),
    # power, x 84-95, right of the ribbon slot: rail filters off PS1, 100u rail caps, 78L05 with its caps, Seed3 supply filter off PS2
    'L1': (85.1, 2.3, 0), 'L2': (85.9, 6.5, 270), 'C12': (90.15, 8.4, 0), 'C13': (90.15, 15.3, 0),
    'U10': (85.1, 21.5, 0), 'C37': (93.2, 19.9, 270), 'C38': (85.1, 25.3, 0), 'L3': (85.1, 28.9, 0), 'C46': (86.3, 34.3, 0),
    # board link, beside the ribbon slot. Keep x 61-73 clear between the standoffs: it is the only way to the left half
    'J6': (77.04, 29.96, 180),
    # Seed3 along the front edge, USB-C to the right. Rear row (y 18.88): pin 1 at x 59.63 ... pin 20 at 11.37; front row: 40 ... 21
    'U11': (35.5, 26.5, 270),
    # SD header in line with the SDMMC pins
    'J7': (42.5, 14.5, 90),
    # on the board under the socketed Seed3 (y 21-32), all under 6 mm tall: loop relay, its diode and base resistor, plug-sense pull-ups
    'K1': (51.5, 22.7, 0), 'R30': (40.5, 23.2, 0), 'D1': (40.5, 27.5, 0), 'R1': (26, 23.2, 0), 'R14': (26, 27.5, 0),
    'Q1': (67.9, 21, 270),
    # record buffer U12 behind the Seed3 audio-in pins (x 21.5, 19)
    'R20': (21.6, 1.9, 0), 'R23': (31.4, 1.9, 0), 'R21': (21.6, 5, 0), 'R24': (31.4, 5, 0), 'U12': (30.3, 10.6, 0),
    'C47': (21.6, 8.6, 0), 'C53': (21.6, 11.8, 0), 'C48': (35.3, 8.6, 0), 'C54': (35.3, 11.8, 0), 'R22': (21.6, 15, 0), 'R25': (31.4, 15, 0),
    # playback buffer U13 at the left end, coupling caps beside the Seed3 audio-out pins (x 16.5, 13.9)
    'R26': (1.6, 1.9, 0), 'R28': (11.4, 1.9, 0), 'R27': (1.6, 5, 0), 'R29': (11.4, 5, 0), 'U13': (9.8, 10.6, 0),
    'C50': (1.6, 8.6, 0), 'C55': (1.6, 11.8, 0), 'C52': (14.8, 8.6, 0), 'C56': (14.8, 11.8, 0),
    'C49': (2.3, 20.6, 0), 'C51': (2.3, 27.2, 0),
}
HOLES_CTRL = list(HOLES_MAIN)
# slot for the ribbon: it leaves J5 on the main board toward the output end, comes up through here and folds left into J6
SLOT_CTRL = [(81.1, 5.3), (83.6, 5.3), (83.6, 31.8), (81.1, 31.8)]   # 26.5 mm for the 25.4 mm ribbon, centred on J6
LABELS_CTRL = {}

def label_for(labels, ref, name, x, y, rot):
    if ref in labels: return labels[ref]
    if 'P7.62mm_Horizontal' in name: return (x, y + 3.81, 90) if rot == 270 else (x + 3.81, y, 0)   # on the body
    if 'P2.54mm_Vertical' in name or name.startswith('C_Disc_D3.0'): return None
    if name.startswith('CP_Radial_D6.3'): return (x - 1.3, y + 0.3, 90, 0.65)         # inside the can on the + side, clear of the stripe
    if name.startswith('R_Axial') or name.startswith('L_Axial'):
        return (x, y + 5.08, 90) if rot == 270 else (x + 5.08, y, 0)                  # on the body
    if name.startswith('C_Disc'):
        if rot == 270 and x < 28: return (x - 2.2, y + 2.5, 90)                        # output RF caps: label toward the jack
        return (x, y + 2.5, 90) if rot == 270 else (x + 2.5, y, 0)                     # on the body
    return None   # library default

# ---------------------------------------------------------------- netlist
net = parse(open(NETFILE).read())[0]
def kids(n, tag): return [e for e in n if isinstance(e, list) and e[0] == tag]
def one(n, tag): return kids(n, tag)[0]
def s(v): return str(v).strip('"')
comps = {}
for c in kids(one(net, 'components'), 'comp'):
    comps[s(one(c, 'ref')[1])] = (s(one(c, 'footprint')[1]), s(one(c, 'value')[1]))
nets = {}
for n in kids(one(net, 'nets'), 'net'):
    nets[s(one(n, 'name')[1])] = [(s(one(nd, 'ref')[1]), s(one(nd, 'pin')[1])) for nd in kids(n, 'node')]
placed = set(PLACE_MAIN) | set(PLACE_CTRL)
assert not (set(comps) - placed), f'no placement for {sorted(set(comps) - placed)}'
assert not (placed - set(comps)), f'placed but not in the netlist: {sorted(placed - set(comps))}'
assert not (set(PLACE_MAIN) & set(PLACE_CTRL))
POWER_NETS = ['+5V', 'USB_5V', '+12V', '-12V', 'GND', 'GND_USB', '+5VA', '+3V3', 'VIN_5V', 'Net-(PS1-+Vout)', 'Net-(PS1--Vout)', 'Net-(PS2-+Vout)']

def refsort(r): return (r.rstrip('0123456789'), int(r.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ') or 0))

def build(out, W, place, holes, labels, zones, gap, texts, slot=None):
    """One board. zones: [(netname, polygon, zone name)], gap: polygon for the no-copper rule area or None."""
    board = pcbnew.NewBoard(out) if hasattr(pcbnew, 'NewBoard') else pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.2)
    ds.m_TrackMinWidth = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_CopperEdgeClearance = mm(0.25)   # the autorouter keeps the 0.25 mm track clearance from the ribbon slot, not 0.3
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.25)
    ds.m_MinResolvedSpokes = 1
    ds.m_SolderMaskExpansion = mm(0.05)
    ds.m_MinSilkTextHeight = mm(0.6)   # the radial caps' labels are 0.65 mm, inside the can
    nc = ds.m_NetSettings
    default = nc.GetDefaultNetclass()
    default.SetClearance(mm(0.25)); default.SetTrackWidth(mm(0.3)); default.SetViaDiameter(mm(0.8)); default.SetViaDrill(mm(0.4))
    power = pcbnew.NETCLASS('Power')
    power.SetClearance(mm(0.25)); power.SetTrackWidth(mm(0.6)); power.SetViaDiameter(mm(0.9)); power.SetViaDrill(mm(0.5))
    nc.SetNetclass('Power', power)
    for pn in POWER_NETS:
        nc.SetNetclassPatternAssignment(pn, 'Power')

    # only the nets with a pad on this board
    pad_net = {}
    netinfo = {}
    for name, nodes in nets.items():
        here = [(ref, pin) for ref, pin in nodes if ref in place]
        if not here: continue
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
        for ref, pin in here: pad_net[(ref, pin)] = name

    for ref in sorted(place, key=refsort):
        fpname, value = comps[ref]
        lib, name = fpname.split(':')
        path = os.path.join(PROJ, 'GhostFader.pretty') if lib == 'GhostFader' else f'{FPDIR}/{lib}.pretty'
        fp = pcbnew.FootprintLoad(path, name)
        assert fp, f'footprint {fpname} not found'
        fp.SetReference(ref); fp.SetValue(value)
        fp.SetFPIDAsString(fpname)
        fp.Reference().SetVisible(True)
        x, y, rot = place[ref]
        fp.SetPosition(pt(x, y))
        fp.SetOrientation(EDA_ANGLE(rot, DEGREES_T))
        lbl = label_for(labels, ref, name, x, y, rot)
        size = lbl[3] if lbl and len(lbl) > 3 else 0.8
        fp.Reference().SetTextSize(VECTOR2I(mm(size), mm(size))); fp.Reference().SetTextThickness(mm(0.15))
        if lbl:
            fp.Reference().SetPosition(pt(lbl[0], lbl[1]))
            fp.Reference().SetTextAngle(EDA_ANGLE(lbl[2], DEGREES_T))   # absolute angle
        for pad in fp.Pads():
            n = pad_net.get((ref, pad.GetNumber()))
            if n: pad.SetNet(netinfo[n])
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                pad.SetLocalClearance(mm(0.3))   # keep the ground pour off the jack locating holes
        board.Add(fp)
    # standoff holes: board-only (not in the schematic), with a round copper keepout so a metal standoff touches no pour
    for i, (x, y) in enumerate(holes):
        fp = pcbnew.FootprintLoad(f'{FPDIR}/MountingHole.pretty', 'MountingHole_3.2mm_M3')
        fp.SetReference(f'H{i + 1}'); fp.SetValue('M3 standoff')
        fp.SetFPIDAsString('MountingHole:MountingHole_3.2mm_M3')
        fp.SetBoardOnly(True); fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(True)
        fp.Reference().SetVisible(False)
        fp.SetPosition(pt(x, y))
        board.Add(fp)
        k = pcbnew.ZONE(board)
        k.SetIsRuleArea(True)
        k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowCopperPour(True)
        k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
        k.SetLayerSet(pcbnew.LSET.AllCuMask(2))
        k.SetZoneName(f'STANDOFF_H{i + 1}')
        poly = k.Outline(); poly.NewOutline()
        for j in range(24):
            a = 2 * math.pi * j / 24
            poly.Append(mm(x + 3.4 * math.cos(a)), mm(y + 3.4 * math.sin(a)))
        board.Add(k)

    for outline in [[(0, 0), (W, 0), (W, H), (0, H)]] + ([slot] if slot else []):
        for i in range(len(outline)):
            a, b = outline[i], outline[(i + 1) % len(outline)]
            seg = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
            seg.SetStart(pt(*a)); seg.SetEnd(pt(*b))
            seg.SetLayer(pcbnew.Edge_Cuts); seg.SetWidth(mm(0.1))
            board.Add(seg)

    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        for netname, points, zname in zones:
            z = pcbnew.ZONE(board)
            z.SetLayer(layer); z.SetNet(netinfo[netname])
            z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.5))
            z.SetZoneName(zname + '_' + ('F' if layer == pcbnew.F_Cu else 'B'))
            z.SetAssignedPriority(0)
            poly = z.Outline(); poly.NewOutline()
            for x, y in points: poly.Append(mm(x), mm(y))
            board.Add(z)
    if gap:   # no tracks, vias or pour on either layer. Footprints and pads may straddle it (U8, PS1, C45, R17).
        g = pcbnew.ZONE(board)
        g.SetIsRuleArea(True)
        g.SetDoNotAllowTracks(True); g.SetDoNotAllowVias(True); g.SetDoNotAllowCopperPour(True)
        g.SetDoNotAllowPads(False); g.SetDoNotAllowFootprints(False)
        g.SetLayerSet(pcbnew.LSET.AllCuMask(2))
        g.SetZoneName('ISOLATION_GAP')
        poly = g.Outline(); poly.NewOutline()
        for x, y in gap: poly.Append(mm(x), mm(y))
        board.Add(g)

    for txt, x, y, size, layer, *rot in texts:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(txt); t.SetPosition(pt(x, y)); t.SetLayer(layer)
        t.SetTextSize(VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(0.2))
        if rot: t.SetTextAngle(EDA_ANGLE(rot[0], DEGREES_T))
        if layer == pcbnew.B_SilkS: t.SetMirrored(True)
        board.Add(t)

    board.BuildListOfNets()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(out, board)
    print('wrote', out, len(place), 'footprints,', len(holes), 'holes,', len(netinfo), 'nets')

B, F = pcbnew.B_SilkS, pcbnew.F_SilkS
build(os.path.join(PROJ, 'ghost-fader-looper-main.kicad_pcb'), WM, PLACE_MAIN, HOLES_MAIN, LABELS_MAIN,
      [('GND', [(0, 0), (WM, 0), (WM, H), (0, H)], 'GND')], None,
      [('GHOST FADER looper D-L1  main', 56.5, 36.8, 1.0, B), ('J5: to control board', 106.8, 19, 0.8, B, 90),
       ('IN L', WM - 12.3, JY_L + 2.5, 1.2, B), ('IN R', WM - 12.3, JY_R + 2.5, 1.2, B),
       ('OUT L', 12.3, JY_L - 2.5, 1.2, B), ('OUT R', 12.3, JY_R - 2.5, 1.2, B)])
build(os.path.join(PROJ, 'ghost-fader-looper-control.kicad_pcb'), WC, PLACE_CTRL, HOLES_CTRL, LABELS_CTRL,
      [('GND', AUDIO, 'GND'), ('GND_USB', ISLAND, 'GND_USB')], GAP,
      [('GHOST FADER looper D-L1  control', 40, 36.9, 1.0, B), ('USB', 137, 2.5, 1.0, B),
       ('USB GND', 137, 30, 1.0, B), ('AUDIO GND', 98, 35.5, 1.0, B), ('J6: to main board', 72, 3, 0.8, B), ('RIBBON SLOT', 85.2, 19, 0.8, B, 90),
       ('SEED3: KEEP ITS USB UNPLUGGED IN USE', 35.5, 26.5, 0.9, B), ('SD', 51, 12, 0.8, B)], SLOT_CTRL)
