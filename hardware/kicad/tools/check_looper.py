#!/usr/bin/env python3
"""Compare the KiCad-exported netlist of ghost-fader-looper.kicad_sch with the intended connectivity.

  kicad-cli sch export netlist --format kicadxml -o /tmp/gf-looper.xml ghost-fader-looper.kicad_sch
  python3 tools/check_looper.py /tmp/gf-looper.xml

Same method as check.py: the table is hand-written from the design, independent of gen_looper.py's geometry. IC, jack,
module, relay, transistor, diode and connector pins are exact ("U1.3"); 2-terminal R / C / L / FB parts are listed by
ref ("C1"), meaning one of their pins. A net with no exact pin is found by its set of passives."""
import sys, xml.etree.ElementTree as ET
from collections import defaultdict

LINK = lambda *pins: [f'{j}.{n}' for j in ('J5', 'J6') for n in pins]
DEC_P12 = ['C21', 'C23', 'C25', 'C28', 'C31', 'C33', 'C35', 'C40', 'C42', 'C53', 'C55']
DEC_M12 = ['C22', 'C24', 'C26', 'C29', 'C32', 'C34', 'C36', 'C41', 'C43', 'C54', 'C56']
DEC_P5 = ['C27', 'C30', 'C14']
EXPECTED = [
    ('GND', ['J1.S', 'J1.TN', 'J2.S', 'J2.TN', 'J3.S', 'J4.S', 'U1.1', 'U2.1', 'U3.5', 'U3.10', 'U3.15', 'U4.5', 'U4.10', 'U4.15',
             'U6.3', 'U7.3', 'U8.5', 'U10.2', 'PS1.5', 'PS2.4', 'U11.20', 'U11.40', 'U12.3', 'U12.5', 'U13.3', 'U13.5',
             'K1.2', 'K1.7', 'Q1.1', 'J7.2'] + LINK(3, 7, 11, 13, 15, 17, 19),
     ['C1', 'C2', 'C7', 'C8', 'C9', 'C10', 'C15', 'C16', 'R4', 'R8', 'R15', 'C12', 'C13', 'C37', 'C38', 'C44', 'C45', 'R17', 'C46'] + DEC_P12 + DEC_M12 + DEC_P5),
    ('GND_USB', ['U9.13', 'U8.4', 'SW1.1', 'SW1.2', 'SW1.3', 'SW1.4', 'LED1.1', 'PS1.2', 'PS2.2'], ['C11', 'C39', 'C45', 'R17']),
    ('+12V', ['U1.7', 'U2.7', 'U3.12', 'U4.12', 'U5.8', 'U6.6', 'U7.6', 'U10.3', 'U12.8', 'U13.8'] + LINK(1), ['L1', 'C12', 'C37'] + DEC_P12),
    ('-12V', ['U1.4', 'U2.4', 'U3.13', 'U4.13', 'U5.4', 'U6.5', 'U7.5', 'U12.4', 'U13.4'] + LINK(5), ['L2', 'C13'] + DEC_M12),
    ('+5V', ['PS1.1', 'PS2.1'], ['FB1', 'C11']),
    ('+5VA', ['U3.1', 'U3.4', 'U4.1', 'U4.4', 'U10.1'] + LINK(9), ['R1', 'R14', 'C38'] + DEC_P5),
    ('+3V3', ['U9.12', 'U8.1'], ['C39']),
    ('3V3D', ['U11.38', 'U8.8', 'J7.1'], ['C44']),
    ('VIN_5V', ['U11.39', 'K1.1', 'D1.1'], ['L3', 'C46']),
    ('USB_5V', ['U9.14'], ['FB1']),
    ('L tip', ['J1.T', 'U1.3'], ['C1']), ('L ring', ['J1.R', 'U1.2'], ['C2']),
    ('R tip', ['J2.T', 'U2.3'], ['C7']), ('R ring', ['J2.R', 'U2.2'], ['C8']),
    ('SENSE_L', ['J1.RN', 'U11.12'] + LINK(10), ['R1']), ('SENSE_R', ['J2.RN', 'U11.13'] + LINK(12), ['R14']),
    ('L_SE', ['U1.5', 'U1.6'] + LINK(14), ['C3', 'C5', 'R20']), ('R_SE', ['U2.5', 'U2.6'] + LINK(16), ['C4', 'C6', 'R23']),
    ('U3 inL', ['U3.16'], ['C3']), ('U3 inR', ['U3.9'], ['C4']), ('U4 inL', ['U4.16'], ['C5']), ('U4 inR', ['U4.9'], ['C6']),
    ('SCLK', ['U11.9', 'U3.6', 'U4.6'] + LINK(2), []), ('SDI', ['U11.11', 'U3.3'] + LINK(4), []), ('U3_SDO', ['U3.7', 'U4.3'], []),
    ('/CS', ['U11.8', 'U3.2', 'U4.2'] + LINK(6), []), ('/MUTE', ['U11.10', 'U3.8', 'U4.8'] + LINK(8), ['R15']),
    ('U3 outL', ['U3.14'], ['R2']), ('U4 outR', ['U4.11'], ['R3']), ('L_SUM', ['U5.3'], ['R2', 'R3', 'R18']),
    ('U3 outR', ['U3.11'], ['R6']), ('U4 outL', ['U4.14'], ['R7']), ('R_SUM', ['U5.5'], ['R6', 'R7', 'R19']),
    ('L fb', ['U5.2'], ['R4', 'R5']), ('L_OUT_SE', ['U5.1', 'U6.4'], ['R5']),
    ('R fb', ['U5.6'], ['R8', 'R9']), ('R_OUT_SE', ['U5.7', 'U7.4'], ['R9']),
    ('U6 out+', ['U6.8'], ['C17', 'R10']), ('U6 sns+', ['U6.7'], ['C17']), ('U6 out-', ['U6.1'], ['C18', 'R11']), ('U6 sns-', ['U6.2'], ['C18']),
    ('J3 tip', ['J3.T'], ['R10', 'C9']), ('J3 ring', ['J3.R'], ['R11', 'C10']),
    ('U7 out+', ['U7.8'], ['C19', 'R12']), ('U7 sns+', ['U7.7'], ['C19']), ('U7 out-', ['U7.1'], ['C20', 'R13']), ('U7 sns-', ['U7.2'], ['C20']),
    ('J4 tip', ['J4.T'], ['R12', 'C15']), ('J4 ring', ['J4.R'], ['R13', 'C16']),
    ('DIP0', ['U9.3', 'SW1.8'], []), ('DIP1', ['U9.4', 'SW1.7'], []), ('DIP2', ['U9.5', 'SW1.6'], []), ('DIP3', ['U9.6', 'SW1.5'], []),
    ('LED drive', ['U9.10'], ['R16']), ('LED anode', ['LED1.2'], ['R16']),
    ('PS1 +out', ['PS1.6'], ['L1']), ('PS1 -out', ['PS1.4'], ['L2']), ('PS2 +out', ['PS2.6'], ['L3']),
    # USB MIDI bridge: XIAO UART across the isolator to the Seed3 USART1
    ('XIAO_TX', ['U9.7', 'U8.3'], []), ('XIAO_RX', ['U9.8', 'U8.2'], []),
    ('MIDI_RX', ['U8.6', 'U11.37'], []), ('MIDI_TX', ['U8.7', 'U11.36'], []),
    # record buffers (U12), inverting, gain 3k6 / 20k
    ('rec L -in', ['U12.2'], ['R20', 'R21', 'C47']), ('rec L out', ['U12.1'], ['R21', 'C47', 'R22']), ('AIN_L', ['U11.16'], ['R22']),
    ('rec R -in', ['U12.6'], ['R23', 'R24', 'C48']), ('rec R out', ['U12.7'], ['R24', 'C48', 'R25']), ('AIN_R', ['U11.17'], ['R25']),
    # playback buffers (U13), inverting, gain 56k / 10k, into the relay's normally open contacts
    ('AOUT_L', ['U11.18'], ['C49']), ('play L cap', [], ['C49', 'R26']), ('play L -in', ['U13.2'], ['R26', 'R27', 'C50']), ('DAC_L', ['U13.1', 'K1.4'], ['R27', 'C50']),
    ('AOUT_R', ['U11.19'], ['C51']), ('play R cap', [], ['C51', 'R28']), ('play R -in', ['U13.6'], ['R28', 'R29', 'C52']), ('DAC_R', ['U13.7', 'K1.5'], ['R29', 'C52']),
    ('LOOP_L', ['K1.3'] + LINK(18), ['R18']), ('LOOP_R', ['K1.6'] + LINK(20), ['R19']),
    ('LOOP_EN', ['U11.1'], ['R30']), ('Q1 base', ['Q1.2'], ['R30']), ('coil low', ['K1.8', 'Q1.3', 'D1.2'], []),
    ('SD_CK', ['U11.7', 'J7.3'], []), ('SD_CMD', ['U11.6', 'J7.4'], []), ('SD_D0', ['U11.5', 'J7.5'], []),
    ('SD_D1', ['U11.4', 'J7.6'], []), ('SD_D2', ['U11.3', 'J7.7'], []), ('SD_D3', ['U11.2', 'J7.8'], []),
]
NC = ['U1.8', 'U2.8', 'U4.7', 'J3.RN', 'J3.TN', 'J4.RN', 'J4.TN', 'U9.1', 'U9.2', 'U9.9', 'U9.11', 'U11.14', 'U11.15'] + [f'U11.{n}' for n in range(21, 36)]

t = ET.parse(sys.argv[1]).getroot()
nets = {}
for n in t.iter('net'):
    nodes = {f"{nd.get('ref')}.{nd.get('pin')}" for nd in n.findall('node') if not nd.get('ref').startswith('#')}
    if nodes and not n.get('name').startswith('unconnected-'): nets[n.get('name')] = nodes
pin2net = {p: name for name, ps in nets.items() for p in ps}
allpins = set(pin2net)
ok = True
def fail(msg):
    global ok; ok = False; print('FAIL', msg)
def is_passive(p): r = p.split('.')[0]; return (r[0] in 'RCL' and not r.startswith('LED')) or r.startswith('FB')
passive_count = defaultdict(int)
covered = set()
for name, exact, passives in EXPECTED:
    if exact:
        if exact[0] not in pin2net: fail(f'{name}: {exact[0]} not in any net'); continue
        kn = pin2net[exact[0]]
    else:
        hits = [k for k, m in nets.items() if all(is_passive(p) for p in m) and sorted(p.split('.')[0] for p in m) == sorted(passives)]
        if len(hits) != 1: fail(f'{name}: {len(hits)} nets made of exactly {sorted(passives)}'); continue
        kn = hits[0]
    members = nets[kn]
    got_exact = {p for p in members if not is_passive(p)}
    got_pass = sorted(p.split('.')[0] for p in members if is_passive(p))
    if got_exact != set(exact): fail(f'{name} ({kn}): exact pins {sorted(got_exact)} != expected {sorted(exact)}')
    if got_pass != sorted(passives): fail(f'{name} ({kn}): passives {got_pass} != expected {sorted(passives)}')
    for p in got_pass: passive_count[p] += 1
    covered |= members
for p, c in passive_count.items():
    if c != 2: fail(f'passive {p} appears in {c} nets, expected 2')
for p in NC:
    if p in pin2net: fail(f'{p} should be unconnected but is on {pin2net[p]}')
extra = allpins - covered
if extra: fail(f'pins on nets not covered by the spec: {sorted(extra)}')
print('nets in netlist:', len(nets), '| spec nets:', len(EXPECTED), '| pins checked:', len(covered))
print('NETLIST OK' if ok else 'NETLIST MISMATCH')
sys.exit(0 if ok else 1)
