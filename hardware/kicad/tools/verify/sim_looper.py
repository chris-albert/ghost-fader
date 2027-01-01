#!/usr/bin/env python3
"""Simulate the looper's audio path in ngspice, from the KiCad schematic. (python3 sim_looper.py)   needs: brew install ngspice

The wiring and the R / C values come from the exported netlist, so this tests the schematic as drawn. The THAT1246, THAT1646,
OPA2134 and OPA1642 are the manufacturers' own models, downloaded on first use. TI publishes none for the PGA2310: it is a gain
with the datasheet's 10k input, 1.5 MHz bandwidth, 9.5 uV noise and 1.5 V headroom. The Seed3 codec is ideal: 3.6 Vpp in and 1 Vrms
out at full scale, 10k input, no noise. Not modelled: distortion in the PGA2310, converter ripple, anything that depends on the layout."""
import math, re, subprocess, xml.etree.ElementTree as ET
from common import *
TI = 'https://www.ti.com/lit/zip/'
OPA164, OPA134 = fetch('opa164x.zip', TI + 'sbom627') + '/OPA164x.LIB', fetch('opax134.zip', TI + 'sbom042') + '/OPAx134.LIB'
THAT = fetch('that.zip', 'https://thatcorp.com/wp-content/uploads/2020/11/THATMacroModels-Rev05.zip')
SUB134 = re.search(r'(?im)^\.subckt\s+(OPA\S*134\S*)\s+(.*)$', open(OPA134, errors='ignore').read())
assert SUB134 and SUB134[2].split()[:5] == ['IN+', 'IN-', 'VCC', 'VEE', 'OUT'], 'OPA134 model pin order changed'
open(f'{CACHE}/.spiceinit', 'w').write('set ngbehavior=psa\n')
cli('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', f'{CACHE}/looper.xml', f'{KICAD}/ghost-fader-looper.kicad_sch')
root = ET.parse(f'{CACHE}/looper.xml').getroot()
VAL = {c.get('ref'): c.findtext('value') for c in root.iter('comp')}
NET = {}
for i, n in enumerate(root.iter('net')):
    for nd in n.findall('node'): NET[nd.get('ref'), nd.get('pin')] = '0' if n.get('name') == 'GND' else f'n{i}'
def p(ref, pin): return NET[ref, str(pin)]
def num(v):   # 10k, 3k6, 100p, 10R
    a, unit, b = re.match(r'([\d.]+)([pnukRM]?)(\d*)', v).groups()
    return float(a + ('.' + b if b else '')) * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'k': 1e3, 'M': 1e6, 'R': 1, '': 1}[unit]

def run(ctl, live=1.0, cross=0.0, relay=0, inl='0', inr='0', dacl='0', dacr='0', rail=12.0, cable=0.0):
    """One ngspice run; returns {name: value} for every 'name = number' it prints. inl / inr are the two legs' source, half the input."""
    o = ['* looper', f'.include "{OPA164}"', f'.include "{OPA134}"', f'.include "{THAT}/1646_Macro_02.lib"', f'.include "{THAT}/124x_Macro_01.lib"',
         f'VP vp 0 {rail}', f'VN vn 0 -{rail}']
    for pos in [q for q, n in NET.items() if n == p('U5', 8)][:1]: o.append(f'Vrp {p("U5", 8)} vp 0')
    o.append(f'Vrn {p("U5", 4)} vn 0')
    for r, v in VAL.items():
        a, b = (p(r, 1), p(r, 2)) if re.match(r'[RC]\d+$', r) else (0, 0)
        if a != b and r not in ('C45', 'R17', 'C11', 'C39'): o.append(f'{r} {a} {b} {num(v):g}')   # those four are on the USB side
    for u in ('U1', 'U2'): o.append(f'X{u} {p(u,3)} {p(u,2)} {p(u,7)} {p(u,4)} {p(u,6)} {p(u,1)} {p(u,5)} THAT1246')
    for u in ('U6', 'U7'): o.append(f'X{u} {p(u,1)} {p(u,2)} 0 {p(u,4)} {p(u,5)} {p(u,6)} {p(u,7)} {p(u,8)} THAT1646')
    for u, m in (('U5', SUB134[1]), ('U12', 'OPA164x'), ('U13', 'OPA164x')):
        for k, (a, b, q) in enumerate(((3, 2, 1), (5, 6, 7))): o.append(f'X{u}{k} {p(u,a)} {p(u,b)} {p(u,8)} {p(u,4)} {p(u,q)} {m}')
    lim = rail - 1.5
    for u, g in (('U3', live), ('U4', cross)):
        for a, q in ((16, 14), (9, 11)):
            k = f'{u}{q}'   # the 272k resistor's thermal noise is 9.5 uV in 20 kHz; its bandwidth is set by the cap across it
            o += [f'Ri{k} {p(u,a)} 0 10k noisy=0', f'Rn{k} na{k} 0 272k', f'B{k} a{k} 0 V=max(-{lim},min({lim},{g}*V({p(u,a)})+V(na{k})))',
                  f'Rp{k} a{k} b{k} 1k noisy=0', f'Cp{k} b{k} 0 106p', f'E{k} c{k} 0 b{k} 0 1', f'Ro{k} c{k} {p(u,q)} 1']
    for c, nc, no in ((3, 2, 4), (6, 7, 5)):   # K1: commons 3 and 6, at rest on 2 and 7
        a, b = (no, nc) if relay else (nc, no)
        o += [f'Rk{c} {p("K1",c)} {p("K1",a)} 0.1', f'Ck{c} {p("K1",c)} {p("K1",b)} 2p']
    for q in (16, 17): o += [f'Cs{q} {p("U11",q)} ad{q} 10u', f'Rs{q} ad{q} 0 10k']
    for q, v in ((18, dacl), (19, dacr)): o += [f'{"B" if "V=" in v else "V"}d{q} dac{q} 0 {v}', f'Rd{q} dac{q} {p("U11",q)} 100']
    for j, l in (('J3', 'l'), ('J4', 'r')):
        o += [f'Rl{l} {p(j,"T")} {p(j,"R")} 10k', f'Eo{l} out{l} 0 {p(j,"T")} {p(j,"R")} 1']
        if cable: o += [f'Cc{l}t {p(j,"T")} 0 {cable}', f'Cc{l}r {p(j,"R")} 0 {cable}']
    for j, v, l in (('J1', inl, 'l'), ('J2', inr, 'r')):
        o += [f'Vi{l} in{l} 0 {v}', f'Ei{l} inn{l} 0 in{l} 0 -1', f'Rt{l} in{l} {p(j,"T")} 50', f'Rr{l} inn{l} {p(j,"R")} 50']
    # the op-amp models do not always find an operating point; try looser solver settings in turn, which do not move the results
    for opt in ('rshunt=1e12', 'rshunt=1e11 itl1=2000 gmin=1e-11', 'rshunt=1e10 itl1=2000 gmin=1e-10', 'rshunt=1e10 itl1=5000 gmin=1e-9 reltol=3e-3', 'rshunt=1e9 itl1=5000 method=gear'):
        open(f'{CACHE}/looper.cir', 'w').write('\n'.join(o + ['.options ' + opt, '.control', ctl, '.endc', '.end']))
        r = subprocess.run(['ngspice', '-b', 'looper.cir'], cwd=CACHE, capture_output=True, text=True)
        if not re.search(r'could not be simulated|aborted|failed!', r.stdout + r.stderr): break
    else: sys.exit('ngspice did not converge\n' + ctl + '\n' + (r.stdout + r.stderr)[-2500:])
    got = {k: float(v) for k, v in re.findall(r'(?m)^(\w+)\s*=\s*([-+]?[\d.]+(?:e[-+]?\d+)?)', r.stdout)}
    thd = re.search(r'THD:\s*([\d.e+-]+)', r.stdout)
    if thd: got['thd'] = float(thd[1])
    if not got: sys.exit('ngspice gave no result\n' + (r.stdout + r.stderr)[-3000:])
    return got
FREQ = (20, 1000, 20000)
def ac(*nodes, **k):
    c = ['ac dec 20 10 10meg'] + [f'let d{i}=db(mag(v({n}))+1e-15)\n' + '\n'.join(f'meas ac g{i}_{f} find d{i} at={f}' for f in FREQ) + f'\nmeas ac pk{i} max d{i}' for i, n in enumerate(nodes)]
    g = run('\n'.join(c), **k); return [[g[f'g{i}_{f}'] for f in FREQ] + [g[f'pk{i}']] for i in range(len(nodes))]
def volts(dbu): return 0.7746 * 10 ** (dbu / 20) * math.sqrt(2)   # peak
def dbu(v): return 20 * math.log10(v / math.sqrt(2) / 0.7746)
def tone(node, level=None, **k):
    if level is not None: k['inl'] = f'sin(0 {volts(level)/2} 1k)'
    return run(f'tran 1u 24m 14m 1u\nmeas tran hi max v({node})\nmeas tran lo min v({node})\nmeas tran at find v({node}) at=20.25m\nfourier 1000 v({node})', **k)
def s(r): return ' / '.join(f'{x:.2f}' for x in r[:3]) + ' dB'
IN = 'ac 0.5'; AD_L, AD_R = p('U11', 16), p('U11', 17)

print('Gains at 20 Hz / 1 kHz / 20 kHz')
l, r = ac('outl', 'outr', inl=IN); check(max(map(abs, l[:3])) < 0.5 and max(r[:3]) < -80, f'live L -> L out {s(l)}; into R out {r[1]:.0f}')
l2, r2 = ac('outl', 'outr', inr=IN); check(max(map(abs, r2[:3])) < 0.5 and max(l2[:3]) < -80, f'live R -> R out {s(r2)}; into L out {l2[1]:.0f}')
check(max(l[3], r2[3]) < 3, f'no resonant peak up to 10 MHz (highest {max(l[3], r2[3]):.2f} dB)')
a, b = ac('outl', 'outr', live=0, cross=1, inl=IN); check(max(map(abs, b[:3])) < 0.5 and max(a[:3]) < -80, f'cross path L -> R out {s(b)}')
a, b = ac(AD_L, AD_R, inl=IN); check(-23.5 < a[1] < -20 and max(b[:3]) < -80, f'record tap L -> codec L {s(a)}; into codec R {b[1]:.0f}')
a, b = ac('outl', 'outr', relay=1, dacl='ac 1'); check(19 < a[1] < 22 and max(b[:3]) < -80, f'loop codec L -> L out {s(a)}; into R out {b[1]:.0f}')
a, b = ac('outl', 'outr', relay=1, dacr='ac 1'); check(19 < b[1] < 22 and max(a[:3]) < -80, f'loop codec R -> R out {s(b)}; into L out {a[1]:.0f}')
off = ac('outl', dacl='ac 1')[0]; check(max(off[:3]) < -90, f'relay released: codec to output {s(off)} (contacts only; the layout will be worse)')

print('\nPolarity and level, recorded then played back through an ideal codec')
codec = f'V={math.sqrt(2)/1.8}*V(ad16)'
t = {n: tone('outl', 4, **k) for n, k in (('live', {}), ('loop', dict(live=0, relay=1, dacl=codec)), ('both', dict(relay=1, dacl=codec)))}
check(t['live']['at'] > 0 and t['loop']['at'] > 0, f'the loop comes back in phase, {dbu(t["loop"]["hi"]) - dbu(t["live"]["hi"]):+.1f} dB from live')
check(abs(t['both']['hi'] - t['live']['hi'] - t['loop']['hi']) < 0.02 * t['both']['hi'], 'live and loop add')

print('\nOverload')
for rail in (12, 11):
    top = None
    for lv in (18, 20, 22, 23, 24, 25, 26, 27, 28):
        g = tone('outl', lv, rail=rail)
        if g['thd'] < 1: top = lv
        if lv >= 22: print(f'      in {lv:+} dBu at +/-{rail} V: out {dbu((g["hi"]-g["lo"])/2):+.1f} dBu, THD {g["thd"]:.2f} %')
        if g['thd'] > 1: break
    check(top is not None and top >= 18, f'live path stays under 1 % THD up to {top:+} dBu at +/-{rail} V rails')
g = tone(AD_L, 22); check(g['hi'] - g['lo'] < 3.6, f'+22 dBu in puts {g["hi"]-g["lo"]:.2f} Vpp on the codec input (full scale 3.6)')
g = tone(AD_L, 30); check(g['hi'] - g['lo'] < 10, f'+30 dBu in, receiver clipping: {g["hi"]-g["lo"]:.2f} Vpp on the codec input')

print('\nNoise, 20 Hz to 20 kHz, inputs shorted through 50 ohm')
def noise(**k): return run('noise v(outl) Vil dec 20 20 20k\nsetplot noise2\nprint onoise_total', inl='dc 0 ac 1', **k)['onoise_total']
n0, n1 = noise(), noise(relay=1)
check(dbu(n0 * math.sqrt(2)) < -85, f'output noise {n0*1e6:.1f} uV = {dbu(n0*math.sqrt(2)):.1f} dBu with the loop off')
check(dbu(n1 * math.sqrt(2)) < -80, f'output noise {n1*1e6:.1f} uV = {dbu(n1*math.sqrt(2)):.1f} dBu with the relay in (codec noise not included)')

print('\nStability: 1 V step at the input, ringing after it')
for c in (0, 1e-9, 5e-9):
    g = run('tran 20n 120u 0 20n\nmeas tran hi max v(outl) from=20u to=60u\nmeas tran end find v(outl) at=59u\nmeas tran a max v(outl) from=50u to=59u\nmeas tran b min v(outl) from=50u to=59u',
            inl='pulse(0 0.5 20u 100n 100n 40u 1)', cable=c)
    check(g['a'] - g['b'] < 0.02 and g['hi'] < 1.6 * g['end'], f'{c*1e9:.0f} nF of cable per leg: overshoot {100*(g["hi"]/g["end"]-1):.0f} %, settled after 30 us')
for n, k in (('record stage', dict(inl='pulse(0 0.5 20u 100n 100n 40u 1)', node=p('U12', 1))), ('playback stage', dict(relay=1, dacl='pulse(0 0.5 20u 100n 100n 40u 1)', node=p('U13', 1)))):
    node = k.pop('node')
    g = run(f'tran 20n 120u 0 20n\nlet y=abs(v({node})-v({node})[0])\nmeas tran hi max y from=20u to=60u\nmeas tran end find y at=59u', **k)
    check(g['hi'] < 1.1 * g['end'], f'{n}: overshoot {100*(g["hi"]/g["end"]-1):.0f} %')
finish()
