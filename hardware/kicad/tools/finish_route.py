#!/usr/bin/env python3
"""Route one connection the autorouter left open, with a plain two-layer maze search, then refill the pours.

  <KiCad python3> tools/finish_route.py <board.kicad_pcb> <net> <ref.pad> <ref.pad>

A 0.1 mm grid over the board; everything that is not on the net (tracks, vias, pads, board edges and slots, keepout
areas) is blocked out to its clearance plus half the new track, a little generously. 0.3 mm track, 0.8 / 0.4 mm vias.
It knows nothing about the design rules beyond that: run the DRC afterwards, it is the judge.
"""
import sys, heapq, math
import pcbnew

path, netname, a_ref, b_ref = sys.argv[1:5]
R, W, CLR, VIA, DRILL = 0.1, 0.3, 0.25, 0.8, 0.4
SLOP = 0.08                                   # grid rounding
board = pcbnew.LoadBoard(path)
mm, to = pcbnew.FromMM, pcbnew.ToMM
bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = to(bb.GetLeft()), to(bb.GetTop())
NX, NY = int(to(bb.GetWidth()) / R) + 1, int(to(bb.GetHeight()) / R) + 1
LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu]
blk = [bytearray(NX * NY), bytearray(NX * NY)]   # no track centre here
vblk = bytearray(NX * NY)                        # no via centre here
TR, VR = W / 2 + CLR + SLOP, VIA / 2 + CLR + SLOP

def cells(x0, y0, x1, y1):
    for iy in range(max(0, int((y0 - Y0) / R)), min(NY, int((y1 - Y0) / R) + 2)):
        for ix in range(max(0, int((x0 - X0) / R)), min(NX, int((x1 - X0) / R) + 2)):
            yield ix, iy, X0 + ix * R, Y0 + iy * R

def seg(layers, ax, ay, bx, by, half):
    """Block a stadium of half-width `half` (the obstacle's own) around a segment."""
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    m = half + VR
    for ix, iy, x, y in cells(min(ax, bx) - m, min(ay, by) - m, max(ax, bx) + m, max(ay, by) + m):
        t = 0 if L2 == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L2))
        d = math.hypot(x - ax - t * dx, y - ay - t * dy) - half
        if d < VR:
            vblk[iy * NX + ix] = 1
            if d < TR:
                for l in layers: blk[l][iy * NX + ix] = 1

def rect(layers, x0, y0, x1, y1):
    for ix, iy, x, y in cells(x0 - VR, y0 - VR, x1 + VR, y1 + VR):
        d = max(x0 - x, x - x1, y0 - y, y - y1)
        if d < VR:
            vblk[iy * NX + ix] = 1
            if d < TR:
                for l in layers: blk[l][iy * NX + ix] = 1

for t in board.GetTracks():
    if t.GetNetname() == netname: continue
    s, e = t.GetStart(), t.GetEnd()
    if t.GetClass() == 'PCB_VIA': seg([0, 1], to(s.x), to(s.y), to(s.x), to(s.y), to(t.GetWidth(pcbnew.F_Cu)) / 2)
    else: seg([LAYERS.index(t.GetLayer())], to(s.x), to(s.y), to(e.x), to(e.y), to(t.GetWidth()) / 2)
ends = {}
for fp in board.GetFootprints():
    for p in fp.Pads():
        key = f'{fp.GetReference()}.{p.GetNumber()}'
        ls = [i for i, l in enumerate(LAYERS) if p.IsOnLayer(l)] or [0, 1]        # unplated holes block both layers
        if key in (a_ref, b_ref): ends[key] = (to(p.GetPosition().x), to(p.GetPosition().y), ls)
        if p.GetNetname() == netname: continue
        b = p.GetBoundingBox()
        rect(ls, to(b.GetLeft()), to(b.GetTop()), to(b.GetRight()), to(b.GetBottom()))
for d in board.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == 'PCB_SHAPE':
        seg([0, 1], to(d.GetStart().x), to(d.GetStart().y), to(d.GetEnd().x), to(d.GetEnd().y), 0.05)
for z in board.Zones():
    if not z.GetIsRuleArea(): continue
    b, poly = z.GetBoundingBox(), z.Outline()
    for ix, iy, x, y in cells(to(b.GetLeft()) - VR, to(b.GetTop()) - VR, to(b.GetRight()) + VR, to(b.GetBottom()) + VR):
        if poly.Contains(pcbnew.VECTOR2I(mm(x), mm(y)), -1, mm(VIA / 2 + SLOP)):
            vblk[iy * NX + ix] = 1
            if poly.Contains(pcbnew.VECTOR2I(mm(x), mm(y)), -1, mm(W / 2 + SLOP)): blk[0][iy * NX + ix] = blk[1][iy * NX + ix] = 1

(ax, ay, al), (bx, by, bl) = ends[a_ref], ends[b_ref]
cell = lambda x, y: (round((x - X0) / R), round((y - Y0) / R))
(sx, sy), (gx, gy) = cell(ax, ay), cell(bx, by)
MOVES = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
h = lambda x, y: max(abs(x - gx), abs(y - gy)) + 0.4142 * min(abs(x - gx), abs(y - gy))
best, came, heap = {}, {}, []
for l in al:
    best[(l, sx, sy)] = 0; heapq.heappush(heap, (h(sx, sy), 0, (l, sx, sy), None))
goal = None
while heap:
    f, g, s, prev = heapq.heappop(heap)
    if s in came: continue
    came[s] = prev
    l, x, y = s
    if (x, y) == (gx, gy) and l in bl: goal = s; break
    nxt = [((l, x + dx, y + dy), c) for dx, dy, c in MOVES]
    if not vblk[y * NX + x]: nxt.append(((1 - l, x, y), 30))                      # a via costs 3 mm of track
    for n, c in nxt:
        nl, nx_, ny_ = n
        if not (0 <= nx_ < NX and 0 <= ny_ < NY) or n in came: continue
        if blk[nl][ny_ * NX + nx_] and (nx_, ny_) not in ((gx, gy), (sx, sy)): continue
        if g + c < best.get(n, 1e18):
            best[n] = g + c; heapq.heappush(heap, (g + c + h(nx_, ny_), g + c, n, s))
assert goal, f'no path for {netname} from {a_ref} to {b_ref}'
pts = []
s = goal
while s: pts.append(s); s = came[s]
pts.reverse()

net = board.FindNet(netname)
def track(l, p, q):
    if p == q: return
    t = pcbnew.PCB_TRACK(board); t.SetStart(pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(q[0]), mm(q[1])))
    t.SetLayer(LAYERS[l]); t.SetWidth(mm(W)); t.SetNet(net); board.Add(t)
xy = lambda s: (round(X0 + s[1] * R, 4), round(Y0 + s[2] * R, 4))
track(pts[0][0], (ax, ay), xy(pts[0])); track(pts[-1][0], xy(pts[-1]), (bx, by))
start, nvia = pts[0], 0
for i in range(1, len(pts)):
    p, q = pts[i - 1], pts[i]
    if q[0] != p[0]:                                                              # layer change: close the run, drop a via
        track(p[0], xy(start), xy(p)); start = q; nvia += 1
        v = pcbnew.PCB_VIA(board); v.SetPosition(pcbnew.VECTOR2I(mm(xy(p)[0]), mm(xy(p)[1])))
        v.SetWidth(pcbnew.F_Cu, mm(VIA)); v.SetDrill(mm(DRILL)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net); board.Add(v)
    elif i + 1 == len(pts) or pts[i + 1][0] != q[0] or (pts[i + 1][1] - q[1], pts[i + 1][2] - q[2]) != (q[1] - p[1], q[2] - p[2]):
        track(q[0], xy(start), xy(q)); start = q                                  # direction changes after q
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(path, board)
print(f'{netname}: {a_ref} -> {b_ref}, {best[goal] * R:.1f} mm, {nvia} vias')
