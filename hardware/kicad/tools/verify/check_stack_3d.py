#!/usr/bin/env python3
"""Does the looper's two-board stack fit together? Needs cadquery:  python3 -m venv v && v/bin/pip install cadquery && v/bin/python check_stack_3d.py

Both boards come from KiCad's STEP export. The parts KiCad has no model for are added: the NRJ6HF, Seed3 and XIAO from their makers'
STEP files, the two TBA 2 converters as boxes from the Traco drawing. Assumed, not from a drawing: sockets 8.5 mm tall, header
spacers 2.54 mm, ribbon connectors 15 mm from board to top when mated, leads trimmed to 2 mm, 6.4 mm standoffs, 6 x 2.5 mm screw heads.
Parts are compared as their bounding boxes (all sit square to
the board), so a clash is never missed but a near miss can be reported. Writes .cache/looper-stack.step to look at. x and y are the board's own (y from the rear edge), z is up from the main board's underside."""
import glob, math, os
import cadquery as cq
from common import *
from sexp import parse
STANDOFF, SOCKET, SPACER, MATED, LEAD = 20.0, 8.5, 2.54, 15.0, 2.0
JACK = fetch('nrj6hf.stp', 'https://www.neutrik.com/media/16242/download/nrj6hf.stp?v=1')
SEED = glob.glob(fetch('seed3.zip', 'https://daisy.nyc3.cdn.digitaloceanspaces.com/products/seed3/Seed3-models.zip') + '/**/*.step', recursive=True)[0]
XIAO = glob.glob(fetch('xiao.zip', 'https://files.seeedstudio.com/wiki/XIAO-RP2040/res/seeed-studio-xiao-rp2040-3d-model.zip') + '/**/*.step', recursive=True)[0]
V = cq.Vector
BB = {}
def bbox(s):
    if id(s) not in BB: BB[id(s)] = s.BoundingBox()
    return BB[id(s)]
def span(solids):   # overall box: x0, x1, y0, y1, z0, z1 in CAD axes
    b = [bbox(s) for s in solids]
    return min(q.xmin for q in b), max(q.xmax for q in b), min(q.ymin for q in b), max(q.ymax for q in b), min(q.zmin for q in b), max(q.zmax for q in b)
def load(path): return cq.importers.importStep(path).solids().vals()
def box(x0, x1, y0, y1, z0, z1): return cq.Workplane('XY').box(x1-x0, y1-y0, z1-z0, centered=False).translate((x0, -y1, z0)).val()
def cyl(x, y, r, z0, z1): return cq.Solid.makeCylinder(r, z1-z0, V(x, -y, z0))
def frame(solids, origin, xdir, up):   # move solids so that the model's x axis points along xdir and its z axis along up
    loc = cq.Plane(origin=origin, xDir=xdir, normal=up).location
    return [s.moved(loc) for s in solids]

def board(name, z):
    """Solids of one board lifted to z, its footprints {ref: {pad: (x, y)}}, through-hole pads [(ref, x, y)] and the board's top."""
    step = f'{CACHE}/{name}.step'
    pcb = f'{KICAD}/ghost-fader-looper-{name}.kicad_pcb'
    cli('pcb', 'export', 'step', '--subst-models', '--force', '-o', step, pcb)
    solids = [s.moved(cq.Location(V(0, 0, z))) for s in load(step)]
    solids.sort(key=lambda s: -bbox(s).xlen)
    pads, tht = {}, []
    for f in parse(open(pcb).read())[0]:
        if not (isinstance(f, list) and f[0] == 'footprint'): continue
        at = [float(v) for v in next(e for e in f if e[0] == 'at')[1:]] + [0]
        ref = next(e[2] for e in f if e[0] == 'property' and e[1] == 'Reference'); a = math.radians(at[2])
        for p in (e for e in f if isinstance(e, list) and e[0] == 'pad'):
            px, py = [float(v) for v in next(e for e in p if isinstance(e, list) and e[0] == 'at')[1:3]]
            xy = (at[0] + px*math.cos(a) + py*math.sin(a), at[1] - px*math.sin(a) + py*math.cos(a))
            pads.setdefault(str(ref), {})[str(p[1])] = xy
            if p[2] == 'thru_hole': tht.append((str(ref), *xy))
    return solids[0], solids[1:], pads, tht, solids[0].BoundingBox().zmax

main_pcb, main_parts, mp, mt, m_top = board('main', 0)
ctrl_z = m_top + STANDOFF
ctrl_pcb, ctrl_parts, cp, ct, c_top = board('control', ctrl_z)
M, C = [('main part', s) for s in main_parts], [('control part', s) for s in ctrl_parts]

# jacks: the model's z is the nose direction, y is up, underside at y = -6.5. The T row is 7.23 mm from the axis (Neutrik drawing).
axes = {}
for ref in ('J1', 'J2', 'J3', 'J4'):
    (x, y), (_, yn) = mp[ref]['T'], mp[ref]['TN']; d = 1 if ref in ('J1', 'J2') else -1
    ax = y + math.copysign(7.23, yn - y); axes[ref] = ax; flange = x + d * 16.95
    body = frame(load(JACK), (flange, -ax, m_top + 6.5), (0, d, 0), (d, 0, 0))
    M += [(ref, s) for s in body]
noses = {r: [bbox(s) for n, s in M if n == r] for r in axes}
for ref in ('PS1', 'PS2'):   # body 19.55 x 7.6 mm, 10.2 high with its 0.5 mm feet; pin 1 is 2.4 from the end, pin row 1.45 +/- 0.35 from one face
    x, y = cp[ref]['1']; C.append((ref, box(x + 2.4 - 19.55, x + 2.4, y - 7.6 + 1.45, y + 1.45, c_top + .5, c_top + 10.2)))
sx = sum(v[0] for v in cp['U11'].values()) / 40; sy = sum(v[1] for v in cp['U11'].values()) / 40
seed = load(SEED); seed_z = c_top + SOCKET + SPACER
pins = [s for s in seed if bbox(s).zmin < -7]                              # the two header strips stand in the sockets
# model: pcb 18 x 51.15 in x / y from its corner, USB-C at y = 0. On the board the USB-C end points to +x.
C += [('Seed3', s) for s in frame([s.moved(cq.Location(V(-9, -25.56, 0))) for s in seed if s not in pins], (sx, -sy, seed_z), (0, 1, 0), (0, 0, 1))]
assert min(v[0] for k, v in cp['U11'].items() if k in ('1', '40')) > sx
sb = span([s for n, s in C if n == 'Seed3'])
if sb[1] - sx < sx - sb[0]: sys.exit('Seed3 model is the wrong way round')
for row in (['1', '20'], ['21', '40']):
    xs, y = sorted(cp['U11'][k][0] for k in row), cp['U11'][row[0]][1]
    C.append(('Seed3 socket', box(xs[0] - 1.3, xs[1] + 1.3, y - 1.27, y + 1.27, c_top, seed_z)))
ux = sum(v[0] for v in cp['U9'].values()) / 14; uy = sum(v[1] for v in cp['U9'].values()) / 14
C += [('XIAO', s) for s in frame(load(XIAO), (ux, -uy, c_top + SPACER), (1, 0, 0), (0, 0, 1))]
def plug(ref, pads, top):
    xs, ys = [v[0] for v in pads[ref].values()], [v[1] for v in pads[ref].values()]
    return box(min(xs) - 1.9, max(xs) + 1.9, min(ys) - 3.6, max(ys) + 3.6, top + 9.5, top + MATED)
M.append(('J5 ribbon connector', plug('J5', mp, m_top))); C.append(('J6 ribbon connector', plug('J6', cp, c_top)))
leads = [(f'{r} leads', cyl(x, y, 1.0, ctrl_z - LEAD, ctrl_z - .01)) for r, x, y in ct]
holes = [(67, 3.8), (67, 34), (119.25, 3.8), (119.25, 34)]
posts = [(f'standoff {h}', cyl(*h, 3.2, m_top, ctrl_z)) for h in holes]
heads = [(f'screw {h}', cyl(*h, 3.0, c_top, c_top + 2.5)) for h in holes]

def hits(A, B, skip=lambda a, b: False):
    out = {}
    for na, a in A:
        p = bbox(a)
        for nb, b in B:
            if na == nb or skip(na, nb): continue
            q = bbox(b); d = [min(p.xmax, q.xmax) - max(p.xmin, q.xmin), min(p.ymax, q.ymax) - max(p.ymin, q.ymin), min(p.zmax, q.zmax) - max(p.zmin, q.zmin)]
            if min(d) < .02: continue
            c = q.center; old = out.get((na, nb), ([0, 0, 0], None))
            if min(d) > min(old[0]): out[na, nb] = (d, (round(c.x, 1), round(-c.y, 1), round(c.z, 1)))
    return out
def report(what, h): check(not h, what + ''.join(f'\n        {a} into {b}: overlap {v[0]:.1f} x {v[1]:.1f} x {v[2]:.1f} mm, at {c}' for (a, b), (v, c) in h.items()))
def top(items): return max(items, key=lambda i: bbox(i[1]).zmax)

import sys; sys.stdout.reconfigure(line_buffering=True)
print(f'Main board 0 to {m_top:.1f} mm, control board {ctrl_z:.1f} to {c_top:.1f} mm, {len(M) + len(C)} solids\n')
report('main board and its parts clear the control board', hits(M, C + [('control board', ctrl_pcb)]))
report('main board parts clear the leads under the control board', hits(M, leads))
extra = ('J1', 'J2', 'J3', 'J4')
report('jacks clear each other and their neighbours', hits([i for i in M if i[0] in extra], M))
mods = ('PS1', 'PS2', 'Seed3', 'Seed3 socket', 'XIAO', 'J6 ribbon connector')
pair = lambda a, b: {a, b} == {'Seed3', 'Seed3 socket'}
report('Seed3, XIAO, converters and ribbon connector clear the rest of the control board', hits([i for i in C if i[0] in mods], C, pair))
report('standoffs clear the main board parts and the leads above', hits(posts, M + leads))
report('screw heads clear the control board parts', hits(heads, C))
n, s = top(M); z = bbox(s).zmax
check(ctrl_z - LEAD - z > 1, f'tallest thing under the control board: {n}, {ctrl_z - LEAD - z:.1f} mm below its trimmed leads')
jt = max(b.zmax for v in noses.values() for b in v); check(ctrl_z - LEAD - jt > 1, f'jacks: {ctrl_z - LEAD - jt:.1f} mm below the trimmed leads')
under = min(bbox(s).zmin for n, s in C if n == 'Seed3')
covered = [s for n, s in C if n == 'control part' and bbox(s).xmin > sx - 25 and bbox(s).xmax < sx + 25 and -bbox(s).ymax > sy - 6.3 and -bbox(s).ymin < sy + 6.3]
check(covered and max(bbox(s).zmax for s in covered) + .5 < under, f'parts under the Seed3: {under - max(bbox(s).zmax for s in covered):.1f} mm spare')

print('\nAssembly')
slot = [(81.1, 5.3), (83.6, 31.8)]; w = plug('J5', mp, 0).BoundingBox()
print(f'  Ribbon slot {slot[1][0]-slot[0][0]:.1f} x {slot[1][1]-slot[0][1]:.1f} mm; a 20-way connector is about {w.xlen:.0f} x {w.ylen:.0f} mm and will not go through it:\n  thread the bare ribbon, then crimp the second connector.')
usb = [sb[1]]; j6 = plug('J6', cp, c_top).BoundingBox()
print(f'  Seed3 USB-C mouth at x {usb[0]:.1f}; the plugged-in J6 connector starts at x {j6.xmin:.1f}: {j6.xmin - usb[0]:.1f} mm for a USB plug. Flash it out of its sockets or with the ribbon off.')
high = span([s for _, s in M + C])[5]
print('\nFor the box (mm from the rear edge / from the main board\'s underside)')
for r, name in (('J1', 'IN L'), ('J2', 'IN R'), ('J3', 'OUT L'), ('J4', 'OUT R')): print(f'  {name} hole centre: {axes[r]:.2f} / {m_top + 6.5:.2f}')
f1, f3 = mp['J1']['T'][0] + 16.95, mp['J3']['T'][0] - 16.95
print(f'  Jack flange to jack flange (inside length): {f1 - f3:.1f}')
mouth = -span([s for n, s in C if n == 'XIAO'])[3]
print(f'  XIAO USB-C: x {ux:.1f}, centre height {c_top + SPACER + 2.3:.1f}, mouth {mouth:+.1f} from the rear edge')
print(f'  Height: {high:.1f} above the underside, plus {LEAD:.0f} for leads below = {high + LEAD:.0f} inside')
asm = cq.Compound.makeCompound([s for _, s in M + C + posts + heads] + [main_pcb, ctrl_pcb]); cq.exporters.export(cq.Workplane(obj=asm), f'{CACHE}/looper-stack.step')
finish()
