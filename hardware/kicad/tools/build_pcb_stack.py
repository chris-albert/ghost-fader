#!/usr/bin/env python3
"""Build the two-board stack: ghost-fader-stack-main.kicad_pcb and ghost-fader-stack-control.kicad_pcb.

Run with KiCad's bundled Python (it needs the pcbnew module), from the netlist of the stack schematic:
  kicad-cli sch export netlist --format kicadsexpr -o /tmp/gf-stack.net ghost-fader-stack.kicad_sch
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/build_pcb_stack.py /tmp/gf-stack.net

The narrow in-line board (ghost-fader-narrow) is 207 mm long because everything sits in one row. Here the USB island
and the power section leave the row and go on a second board above the first, so the main board is 150 x 38 mm:

  main board, 150 x 38 mm: jacks, RF caps, bulk caps, receivers, J5, PGA matrix, summer, drivers. All on the audio
    ground, one pour per layer, no split. Inputs on the right end, outputs on the left, like the narrow board.
  control board, 75 x 38 mm: XIAO, LED, DIP switch, ferrite, reservoir, isolator, DC-DC, 78L05, rail filters, J6.
    It carries the whole ground barrier: the USB island is its left 37.5 mm, the audio side its right part, with the
    2 mm gap at x 37.5-39.5 straddled by U8, PS1, C45 and R17 as on the other boards.

The control board sits on four M3 x 15 mm standoffs above the main board, rear edges flush, its left end 59 mm from the
main board's left (output) end, so the XIAO's USB-C comes out of the rear wall 80 mm from the output end. A 12-way
IDC ribbon (about 50 mm) joins J5 and J6 pin for pin. Hole pattern, main-board coordinates: (67, 3.8), (67, 34),
(119.25, 3.8), (119.25, 34) = control-board (8, 3.8), (8, 34), (60.25, 3.8), (60.25, 34). The holes are board-only footprints
(not in the schematic) inside a 3.4 mm radius copper keepout, so a metal standoff or screw head touches neither ground.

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

def mm(v): return pcbnew.FromMM(v)
def pt(x, y): return VECTOR2I(mm(x), mm(y))

# ---------------------------------------------------------------- main board
WM = 150.0
JY_L, JY_R = 10.0, 28.0                             # jack body centres across the board, 18 mm apart; the hole axis is 1.44 mm further from the T pad row
def jack_in(c): return (WM - 15.5, c - 5.79, 0)     # nose points +x (right end)
def jack_out(c): return (15.5, c + 5.79, 180)       # nose points -x (left end)
PLACE_MAIN = {
    'J1': jack_in(JY_L), 'J2': jack_in(JY_R), 'J3': jack_out(JY_L), 'J4': jack_out(JY_R),
    # RF caps at the jack pins, one vertical column per end
    'C9': (26.5, 2.5, 270), 'C10': (26.5, 11, 270), 'C15': (26.5, 19.5, 270), 'C16': (26.5, 28, 270),
    'C1': (124.4, 2.5, 270), 'C2': (124.4, 11, 270), 'C7': (124.4, 19.5, 270), 'C8': (124.4, 28, 270),
    # output drivers (pins 1-4 facing the jacks) with their sense caps stacked in one column
    'C17': (31.5, 4.1, 0), 'U6': (33, 10, 0), 'C18': (31.5, 16, 0),
    'C19': (31.5, 21.9, 0), 'U7': (33, 27.9, 0), 'C20': (31.5, 33.9, 0),
    # build-outs, driver and op-amp 100n, summing resistors R2/R3/R6
    'R10': (38.5, 2.5, 0), 'R11': (38.5, 6, 0), 'R12': (38.5, 9.5, 0), 'R13': (38.5, 13, 0),
    'C33': (38.5, 16.5, 0), 'C34': (46, 16.5, 0), 'C35': (38.5, 20, 0), 'C36': (46, 20, 0),
    'C31': (38.5, 23.5, 0), 'C32': (46, 23.5, 0),
    'R2': (38.5, 27.5, 0), 'R3': (38.5, 31, 0), 'R6': (38.5, 34.5, 0),
    # summer with its feedback resistors above, R9 and R7 below, +12 V bulk for the output stages in the front corner
    'R4': (51, 2.5, 0), 'R5': (51, 6, 0), 'R8': (51, 9.5, 0), 'U5': (54, 14, 0), 'R9': (52, 26.5, 0), 'R7': (52, 29.5, 0), 'C40': (52.5, 34.6, 0),
    # standoff column: hole, PGA +/-12 V 100n (vertical), coupling caps into the PGAs, hole
    'C25': (64.9, 8.45, 270), 'C28': (68, 8.45, 270), 'C26': (71.1, 8.45, 270), 'C29': (74.2, 8.45, 270),
    'C4': (65.1, 17.35, 0), 'C5': (65.1, 23.65, 0), 'C3': (71.9, 17.35, 0), 'C6': (71.9, 23.65, 0),
    # PGA2310s stacked across the board, digital rows (pins 1-8) facing each other at y 12.5 and 24.5; +5VA 100n and bulk between, mute pull-down under U4
    'U3': (77.3, 12.5, 90), 'U4': (95.6, 24.5, 270), 'C27': (78, 18.5, 0), 'C30': (86, 21.5, 90), 'C14': (90, 19, 0), 'R15': (78, 35.8, 0),
    # board link to the control board, plug-sense pull-ups under it (the sense lines run from the jacks through here to J5)
    'J5': (101.3, 7.1, 0), 'R14': (99.3, 26.6, 270), 'R1': (102.8, 26.6, 270),
    # input receivers (inputs facing the jacks) with 100n above and below
    'C22': (109.5, 3.5, 0), 'U1': (111.5, 10, 180), 'C21': (109.5, 16, 0),
    'C24': (109.5, 21, 0), 'U2': (111.5, 28, 180), 'C23': (109.5, 34.5, 0),
    # standoff column: hole, +/-12 V bulk, hole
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
WC = 75.0
X0 = 59.0                      # where the control board's left end sits on the main board (for the hole pattern)
ISLAND = [(0, 0), (37.5, 0), (37.5, H), (0, H)]
AUDIO = [(39.5, 0), (WC, 0), (WC, H), (39.5, H)]
GAP = [(37.5, 0), (39.5, 0), (39.5, H), (37.5, H)]
PLACE_CTRL = {
    # USB island: XIAO with its USB-C at the rear edge, LED beside it, DIP switch and LED resistor under it,
    # reservoir and ferrite in front of the switch, isolator bypass beside the XIAO's front corner
    'U9': (21, 11.3, 0), 'LED1': (32.9, 1.3, 270), 'R16': (3, 12, 270), 'SW1': (12.7, 25.5, 0),
    'C11': (24.5, 26.3, 0), 'FB1': (24, 31.8, 0), 'C39': (30.8, 23.7, 270),
    # across the gap (x 37.5-39.5): C45 at the rear edge, PS1 input pins at 33.4 / 36, outputs from 41; U8 side 1 pads at 33.85,
    # side 2 at 43.15; R17 at the front edge
    'C45': (36.5, 2.5, 0), 'PS1': (33.42, 9.2, 90), 'U8': (38.5, 22.2, 0), 'R17': (33.5, 35.6, 0),
    # audio side: U8 VCC2 100n, rail filters off PS1's output pins, 100u rail caps, 78L05 with its caps, J6 at the right end
    'C44': (46.5, 18.5, 270), 'L1': (52.5, 9.6, 0), 'L2': (52.5, 13.7, 0), 'C12': (52.2, 19.5, 0), 'C13': (59.2, 19.5, 0),
    'U10': (51, 27, 0), 'C37': (50, 31.5, 0), 'C38': (50, 35, 0), 'J6': (68, 7.2, 0),
}
HOLES_CTRL = [(x - X0, y) for x, y in HOLES_MAIN]
LABELS_CTRL = {
    'U9': (21, 11.3, 90), 'SW1': (18, 29.3, 0), 'PS1': (42.5, 13.6, 0), 'U8': (38.5, 22.2, 90), 'LED1': (32.9, 6.4, 0),
    'C39': (30.8, 26.2, 90), 'C44': (46.5, 21, 90), 'C45': (39, 2.5, 0), 'J6': (69.27, 4, 0),
}

def label_for(labels, ref, name, x, y, rot):
    if ref in labels: return labels[ref]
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
POWER_NETS = ['+5V', 'USB_5V', '+12V', '-12V', 'GND', 'GND_USB', '+5VA', 'Net-(PS1-+Vout)', 'Net-(PS1--Vout)']

def refsort(r): return (r.rstrip('0123456789'), int(r.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ') or 0))

def build(out, W, place, holes, labels, zones, gap, texts):
    """One board. zones: [(netname, polygon, zone name)], gap: polygon for the no-copper rule area or None."""
    board = pcbnew.NewBoard(out) if hasattr(pcbnew, 'NewBoard') else pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.2)
    ds.m_TrackMinWidth = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_CopperEdgeClearance = mm(0.3)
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

    outline = [(0, 0), (W, 0), (W, H), (0, H)]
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
build(os.path.join(PROJ, 'ghost-fader-stack-main.kicad_pcb'), WM, PLACE_MAIN, HOLES_MAIN, LABELS_MAIN,
      [('GND', [(0, 0), (WM, 0), (WM, H), (0, H)], 'GND')], None,
      [('GHOST FADER rev D  stack: main', 56.5, 36.8, 1.0, B), ('J5: to control board', 106.8, 17, 0.8, B, 90),
       ('IN L', WM - 12.3, JY_L + 2.5, 1.2, B), ('IN R', WM - 12.3, JY_R + 2.5, 1.2, B),
       ('OUT L', 12.3, JY_L - 2.5, 1.2, B), ('OUT R', 12.3, JY_R - 2.5, 1.2, B)])
build(os.path.join(PROJ, 'ghost-fader-stack-control.kicad_pcb'), WC, PLACE_CTRL, HOLES_CTRL, LABELS_CTRL,
      [('GND', AUDIO, 'GND'), ('GND_USB', ISLAND, 'GND_USB')], GAP,
      [('GHOST FADER rev D  stack: control', 62, 29.5, 1.0, B), ('USB', 21, 2.5, 1.0, B),
       ('USB GND', 21, 21, 1.0, B), ('AUDIO GND', 69.5, 24, 1.0, B), ('J6: to main board', 69.3, 33, 0.8, B)])
