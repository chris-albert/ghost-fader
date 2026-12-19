#!/usr/bin/env python3
"""Are the committed gerbers and zips what the committed boards export to? (python3 check_gerbers.py)

Written after the looper main board's zip turned out to be an export from before routing: no tracks, no vias.
Re-exports every board and compares each file, dates aside, with the gerbers folder and with the zip."""
import os, re, shutil, zipfile
from common import *
LAYERS = 'F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'
DATES = re.compile(r'CreationDate|G04 Created|^; DRILL')
def body(text): return [l for l in text.splitlines() if not DATES.search(l)]
for v in ('', '-narrow', '-stack-main', '-stack-control', '-looper-main', '-looper-control'):
    board, out = f'{KICAD}/ghost-fader{v}.kicad_pcb', f'{CACHE}/gerbers{v}'
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    cli('pcb', 'export', 'gerbers', '--no-protel-ext', '--layers', LAYERS, '-o', out + '/', board)
    cli('pcb', 'export', 'drill', '--generate-map', '--map-format', 'gerberx2', '-o', out + '/', board)
    names = sorted(os.listdir(out)); bad = []
    z = zipfile.ZipFile(f'{HARDWARE}/ghost-fader{v}-gerbers.zip')
    zipped = {os.path.basename(n): z.read(n).decode() for n in z.namelist() if not n.endswith('/')}
    for n in names:
        want = body(open(f'{out}/{n}').read()); p = f'{HARDWARE}/gerbers{v}/{n}'
        if not os.path.exists(p) or body(open(p).read()) != want: bad.append(n)
        if n not in zipped or body(zipped[n]) != want: bad.append('zip:' + n)
    bad += ['extra in zip:' + n for n in sorted(set(zipped) - set(names))]
    check(not bad, f'ghost-fader{v}: {len(names)} files match the board' + (f'; differ: {bad}' if bad else ''))
finish()
