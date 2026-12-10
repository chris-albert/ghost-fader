#!/usr/bin/env python3
"""Generate the Ghost Fader looper variant: ghost-fader-looper.kicad_sch and its seven looper-*.kicad_sch sheets.

  python3 tools/gen_looper.py .        (from hardware/kicad; needs KiCad's stock symbol libraries, like gen.py)

The looper is the two-board stack with a Daisy Seed3 added on the control board. The analog pass-through
(receivers -> PGA2310 matrix -> summers -> drivers) is the rev D circuit; the Seed3 records from a tap after the input
receivers and plays back into a third input on each summer, through a relay that grounds the loop return until the
firmware is up. The Seed3 also takes over the PGA2310 SPI and the plug-sense lines; the XIAO only bridges USB MIDI
to a UART that crosses the ground barrier through a two-channel isolator.

Nothing here touches the rev D files: this writes its own root and sheets (the unchanged sheets are built by gen.py's
functions and saved under looper-* names), appends its symbols to GhostFader.kicad_sym if they are missing and adds
one footprint, GhostFader.pretty/Daisy_Seed3_THT.kicad_mod."""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import gen
from gen import Sheet, FOOTPRINTS, U
from sexp import parse, dump, pins as sympins, Q

OUT = gen.OUT
PROJECT = 'ghost-fader-looper'
gen.DATE = '2026-12-09'
gen.REV = 'D-L1'

# ---------------------------------------------------------------- symbols
def register(lib_id, sym, project_lib=False):
    gen.LIBSYMS[lib_id] = sym
    d = {}; lst = []
    for unit, num, name, et, x, y, rot, ln in sympins(sym):
        d[(int(unit), num)] = (x, y)
        d.setdefault((0, num), (x, y))
        lst.append((int(unit), num, x, y))
    gen.PINPOS[lib_id] = d; gen.PINLIST[lib_id] = lst; gen.PINUNITS[lib_id] = len({u for u, *_ in lst if u != 0})
    if project_lib: NEWSYMS[lib_id.split(':')[1]] = sym

NEWSYMS = {}   # name -> sexp, appended to GhostFader.kicad_sym

# Daisy Seed3: 40 pins, DIP numbering seen from above with the USB-C at the top (1-20 down the left, 21-40 up the right)
SEED_L = ['D0', 'D1/SD_D3', 'D2/SD_D2', 'D3/SD_D1', 'D4/SD_D0', 'D5/SD_CMD', 'D6/SD_CK', 'D7/SPI1_CS', 'D8/SPI1_SCK', 'D9/SPI1_MISO',
          'D10/SPI1_MOSI', 'D11', 'D12', 'D13/USART1_TX', 'D14/USART1_RX', 'AUDIO_IN_L', 'AUDIO_IN_R', 'AUDIO_OUT_L', 'AUDIO_OUT_R', 'AGND']
SEED_R = ['DGND', 'VIN', '+3V3D', 'D30/USART1_RX', 'D29/USART1_TX', 'D28/A11', 'D27', 'D26', 'D25/A10', 'D24/A9', 'D23/A8', 'D22/A7', 'D21/A6', 'D20/A5',
          'D19/A4', 'D18/A3', 'D17/A2', 'D16/A1', 'D15/A0', '+3V3A']      # pins 40 down to 21
SEED_TYPE = {'AUDIO_IN_L': 'input', 'AUDIO_IN_R': 'input', 'AUDIO_OUT_L': 'output', 'AUDIO_OUT_R': 'output', 'AGND': 'power_in',
             'DGND': 'power_in', 'VIN': 'power_in', '+3V3D': 'power_out', '+3V3A': 'power_out'}
spins = [(str(i + 1), n, 'L', 24.13 - i * 2.54, SEED_TYPE.get(n, 'bidirectional')) for i, n in enumerate(SEED_L)]
spins += [(str(40 - i), n, 'R', 24.13 - i * 2.54, SEED_TYPE.get(n, 'bidirectional')) for i, n in enumerate(SEED_R)]
register('GhostFader:Daisy_Seed3', gen.boxsym('Daisy_Seed3', 'U', 40.64, 53.34, spins,
         'Electrosmith Daisy Seed3: STM32H750, 64 MB SDRAM, TAC5242 stereo codec. 40 pins, DIP numbering from above with the USB-C at the pin 1 / pin 40 end.'), True)
register('GhostFader:TBA2_Single', gen.boxsym('TBA2_Single', 'PS', 20.32, 15.24, [
    ('1', '+Vin', 'L', 5.08, 'power_in'), ('2', '-Vin', 'L', -5.08, 'power_in'),
    ('6', '+Vout', 'R', 5.08, 'power_out'), ('4', '-Vout', 'R', -5.08, 'passive')],
    'TRACO TBA 2 series isolated 2 W unregulated DC-DC, single output, SIP-7 (pins 3, 5, 7 absent)'), True)

def renamed(sym, old, new, value, desc=None):
    s = parse(dump(sym))[0]
    for e in s:
        if isinstance(e, list) and e[0] == 'symbol' and str(e[1]).startswith(old + '_'): e[1] = Q(new + str(e[1])[len(old):])
        if isinstance(e, list) and e[0] == 'property' and e[1] == 'Value': e[2] = Q(value)
        if desc and isinstance(e, list) and e[0] == 'property' and e[1] == 'Description': e[2] = Q(desc)
    s[1] = Q(new)
    return s
register('GhostFader:OPA1642', renamed(gen.CUSTOM['OPA2134'], 'OPA2134', 'OPA1642', 'OPA1642',
         'TI OPA1642 dual JFET-input audio op-amp, 1.8 mA per amplifier, SOIC-8'), True)
gen.OPAMPS.add('GhostFader:OPA1642')
register('GhostFader:2N3904', gen.copysym('Transistor_BJT', 'Q_NPN_EBC', newname='2N3904', value='2N3904')[2], True)
register('GhostFader:1N4148', gen.copysym('Diode', '1N4001', newname='1N4148', value='1N4148')[2], True)
for lib, name in [('Isolator', 'ISO7721D'), ('Relay', 'G6K-2'), ('Connector_Generic', 'Conn_02x10_Odd_Even'), ('Connector_Generic', 'Conn_01x08')]:
    register(f'{lib}:{name}', gen.copysym(lib, name)[2])

FP = dict(FOOTPRINTS, SEED3='GhostFader:Daisy_Seed3_THT', TBA2S='Converter_DCDC:Converter_DCDC_TRACO_TBA2-xxxx_Single_THT',
          RELAY='Relay_THT:Relay_DPDT_Omron_G6K-2P', DIODE='Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal',
          RV='Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical', R7='Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal',
          CS='Capacitor_THT:C_Disc_D3.0mm_W1.6mm_P2.50mm',
          IDC20='Connector_IDC:IDC-Header_2x10_P2.54mm_Vertical', HDR8='Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical')

def retitle(s, fname, n, name, comment=None):
    s.fname = fname; s.title = f'Ghost Fader Looper - Sheet {n}: {name}'
    if comment: s.comment = comment
    return s
def retext(s, old, new):
    hit = [i for i, it in enumerate(s.items) if old in it]
    assert len(hit) == 1, (old, len(hit))
    s.items[hit[0]] = s.items[hit[0]].replace(old, new)
def part(s, ref): return [p for p in s.parts if p.ref == ref][0]
def cap_to_gnd(s, x, y, ref, val, net, kind='C'):
    """Vertical cap from a global-label net (top) to GND."""
    s.glabel(net, x, y, 90)
    c = s.place({'C': 'Device:C', 'CP': 'Device:C_Polarized'}[kind], ref, val, x, y + 3.81, fp=FP[kind])
    assert c.p('1') == (x, y)
    s.pwr('GND', *c.p('2'), 0)

# ---------------------------------------------------------------- sheets 1-3: the rev D audio path
def build_input():
    s = retitle(gen.build_input(), 'looper-input.kicad_sch', 1, 'Balanced inputs', 'THAT 1246 receivers, plug sense, record tap')
    old = '100k, not 1M: the ISO7762 input leaks up to 10 uA, and the pin must reach 0.7 x 5 V.'
    assert sum(old in it for it in s.items) == 2
    s.items = [it.replace(old, 'Read by the Seed3 on D11 / D12, which are 5 V tolerant. The pull-up sits on the control board.') for it in s.items]
    s.text('L_SE and R_SE (the receiver outputs) also leave the board on J5 pins 14 and 16: they are the record tap for the Seed3 (sheet 6).\n'
           'The tap is before the PGA2310s, so a loop is recorded at full level whatever the fader is doing.', 33.02, 180.34, 1.1)
    return s

def build_matrix():
    s = retitle(gen.build_matrix(), 'looper-matrix.kicad_sch', 2, '2x2 gain matrix and summers', 'PGA2310 pair, OPA2134 summers with a third input for the loop return')
    part(s, 'R5').value = '20k'; part(s, 'R9').value = '20k'
    for ref, y, side in (('R18', 185.42, 'L'), ('R19', 195.58, 'R')):
        r = s.place('Device:R', ref, '10k', 177.8, y, 90, fp=FP['RV'])
        s.stub_glabel(r.p('1'), 'L', f'LOOP_{side}', 3); s.stub_label(r.p('2'), 'R', f'{side}_SUM', 3)
    s.text('Loop return. LOOP_L / LOOP_R come from the control board (J5 pins 18, 20): the Seed3 playback, or 0 V while the relay K1 is released.\n'
           'Each is a third 10k into the summing node, so the node is a passive 1/3 mix and R5 / R9 are 20k for a gain of 3: every input is back at unity.\n'
           'The live signal never leaves this sheet: receivers -> PGA2310 -> summers. Nothing digital is in its path.', 33.02, 208.28, 1.1)
    retext(s, 'Summers: two 10k resistors into the + input make a passive 1/2 mix; the non-inverting x2 stage restores unity.',
           'Summers: three 10k resistors into the + input (two PGA paths and the loop return) make a passive 1/3 mix; the non-inverting x3 stage restores unity.')
    retext(s, 'SPI chain: XIAO MOSI (D10) -> U8 isolator -> U3 SDI', 'SPI chain: Seed3 D10 (SPI1 MOSI) -> J6 / J5 -> U3 SDI')
    retext(s, 'Logic supply is +5VA from U10 (sheet 5), on the audio ground; SDO stays on this side.',
           'Logic supply is +5VA from U10 (sheet 5); the Seed3 drives the inputs at 3.3 V, above the 2.0 V the PGA2310 needs for a high.')
    return s

def build_output():
    return retitle(gen.build_output(), 'looper-output.kicad_sch', 3, 'Balanced outputs')

# ---------------------------------------------------------------- sheet 4: USB MIDI bridge
def build_control():
    s = Sheet('looper-control.kicad_sch', 'Ghost Fader Looper - Sheet 4: USB MIDI bridge', 'XIAO RP2040 USB MIDI to UART, ISO7721 isolator, mute pull-down')
    t = s.place('GhostFader:XIAO_RP2040', 'U9', 'XIAO RP2040', 101.6, 101.6, fp=FP['XIAO'])
    s.nc(t.p('1')); s.nc(t.p('2'))
    sw = s.place('Switch:SW_DIP_x04', 'SW1', 'MIDI channel', 45.72, 104.14, fp=FP['DIP4'])
    for tp, sp in (('3', '8'), ('4', '7'), ('5', '6'), ('6', '5')):
        assert t.p(tp)[1] == sw.p(sp)[1]
        s.wire(sw.p(sp), t.p(tp))
    for sp in ('1', '2', '3', '4'):
        s.wire(sw.p(sp), (33.02, sw.p(sp)[1]))
    s.wire((33.02, sw.p('1')[1]), (33.02, sw.p('4')[1] + 5.08))
    s.pwr('GND_USB', 33.02, sw.p('4')[1] + 5.08, 0)
    s.stub_label(t.p('7'), 'L', 'XIAO_TX', 4)
    s.stub_label(t.p('8'), 'R', 'XIAO_RX', 4)
    s.nc(t.p('9'))
    s.stub_glabel(t.p('10'), 'R', 'LED', 4, 'output')
    s.nc(t.p('11'))
    v33 = t.p('12'); s.wire(v33, (132.08, v33[1])); s.pwr('+3V3', 132.08, v33[1], 0)
    gnd = t.p('13'); s.wire(gnd, (127, gnd[1]), (127, gnd[1] - 5.08)); s.pwr('GND_USB', 127, gnd[1] - 5.08, 180)
    vin = t.p('14'); s.wire(vin, (124.46, vin[1]), (124.46, vin[1] - 5.08)); s.glabel('USB_5V', 124.46, vin[1] - 5.08, 90, 'output')
    # isolator: pins 1-4 on the USB ground, 5-8 on the audio ground
    u = s.place('Isolator:ISO7721D', 'U8', 'ISO7721D', 182.88, 101.6, fp=FP['SO8'])
    s.stub_pwr(u.p('1'), 'L', '+3V3', 2)
    s.stub_label(u.p('2'), 'L', 'XIAO_RX', 4)
    s.stub_label(u.p('3'), 'L', 'XIAO_TX', 4)
    s.stub_pwr(u.p('4'), 'L', 'GND_USB', 2)
    s.stub_glabel(u.p('8'), 'R', '3V3D', 4)
    s.stub_glabel(u.p('7'), 'R', 'MIDI_TX', 4)
    s.stub_glabel(u.p('6'), 'R', 'MIDI_RX', 4, 'output')
    s.stub_pwr(u.p('5'), 'R', 'GND', 2)
    s.text('U8 ISO7721: one channel each way. XIAO TX (D6) -> INB -> OUTB -> MIDI_RX, the Seed3 USART1 RX (D30);\nSeed3 USART1 TX (D29) -> MIDI_TX -> INA -> OUTA -> XIAO RX (D7), for LED feedback to a controller.\n'
           'Side 1 runs from the XIAO 3V3 pin, side 2 from the Seed3 +3V3D pin. The plain (not F) part idles high, as a UART wants.\nIt is the only signal path across the ground barrier.', 152.4, 124.46, 1.0)
    s.text('Bypass at U8: C39 on VCC1 (USB side), C44 on VCC2 (audio side).', 215.9, 88.9, 1.0)
    s.decap(220.98, 96.52, 'C39', '100n', '+3V3', 'C', gnd='GND_USB')
    cap_to_gnd(s, 233.68, 96.52, 'C44', '100n', '3V3D')
    ly = 149.86
    s.glabel('LED', 48.26, ly, 180)
    r16 = s.place('Device:R', 'R16', '1k', 57.15, ly, 90, fp=FP['R']); s.wire((48.26, ly), r16.p('1'))
    led = s.place('Device:LED', 'LED1', 'MIDI act', 68.58, ly, 180, fp=FP['LED'])
    s.wire(r16.p('2'), led.p('2'))
    s.wire(led.p('1'), (76.2, ly), (76.2, ly + 5.08)); s.pwr('GND_USB', 76.2, ly + 5.08, 0)
    s.text('MIDI activity LED on D9 (GP4), about 2 mA. USB side.', 86.36, ly + 1.27, 1.0)
    s.glabel('~{MUTE}', 48.26, 137.16, 180)
    r15 = s.place('Device:R', 'R15', '10k', 57.15, 137.16, 90, fp=FP['R'])
    s.wire((48.26, 137.16), r15.p('1')); s.wire(r15.p('2'), (63.5, 137.16), (63.5, 139.7)); s.pwr('GND', 63.5, 139.7, 0)
    s.text('R15 holds both PGA2310s muted while the Seed3 pin is still high-impedance after power-up: no thump. On the main board, at the PGAs.', 73.66, 138.43, 1.0)
    s.text('U9 is the same Seeed XIAO RP2040 as rev D, but here it is only a bridge: class-compliant USB MIDI in (TinyUSB), forwarded as a UART to the Seed3,\n'
           'which runs the looper and the PGA2310s. Its 5V pin (USB VBUS) still feeds the whole board. UART0: D6 (GP0) TX, D7 (GP1) RX.\n'
           'D0, D1, D8, D10 are free. DIP switch on D2-D5 (GP28, GP29, GP6, GP7), closed = 0, internal pull-ups on: the XIAO filters on the MIDI channel.\n'
           'Nothing on the XIAO touches the audio ground: two UART lines cross U8, power crosses PS1 and PS2. GND_USB is the USB-side ground.', 33.02, 45.72, 1.1)
    return s

# ---------------------------------------------------------------- sheet 5: power
def build_power():
    s = retitle(gen.build_power(), 'looper-power.kicad_sch', 5, 'Power', 'USB 5 V in, isolated +/-12 V, +5VA and a second isolated 5 V for the Seed3')
    y = 147.32
    s.pwr('+5V', 71.12, y - 5.08, 0)
    ps = s.place('GhostFader:TBA2_Single', 'PS2', 'TBA 2-0511', 91.44, y + 5.08, fp=FP['TBA2S'])
    vinp, vinm, vop, vom = ps.p('1'), ps.p('2'), ps.p('6'), ps.p('4')
    assert vinp[1] == y and vop[1] == y
    s.wire((71.12, y - 5.08), (71.12, y), vinp)
    s.wire(vinm, (73.66, vinm[1]), (73.66, vinm[1] + 5.08)); s.pwr('GND_USB', 73.66, vinm[1] + 5.08, 0)
    l3 = s.place('Device:L', 'L3', '10uH 300mA', 113.03, y, 90, fp=FP['L'])
    s.wire(vop, l3.p('1')); s.wire(l3.p('2'), (144.78, y)); s.glabel('VIN_5V', 144.78, y, 0, 'output'); s.junc(121.92, y)
    c46 = s.place('Device:C_Polarized', 'C46', '100u 25V', 121.92, y + 3.81, fp=FP['CP']); s.pwr('GND', *c46.p('2'), 0)
    s.flag(132.08, y, 0); s.junc(132.08, y)
    s.wire(vom, (106.68, vom[1]), (106.68, vom[1] + 5.08)); s.pwr('GND', 106.68, vom[1] + 5.08, 0)
    s.text('PS2 TBA 2-0511: a second isolated converter, 5 V in, 5 V 400 mA out, only for the Seed3 VIN pin and the relay coil (VIN_5V).\n'
           'The Seed3 regulates its own 3.3 V from 4 to 17 V in, linearly, so the lowest input wastes the least; +12 V could not supply it anyway.\n'
           'Unregulated: about 5.5 V at this load. No series resistor in the filter: the Seed3 has a diode behind VIN and needs 4 V after it.', 152.4, y + 6.35, 1.0)
    i = [k for k, it in enumerate(s.items) if 'Rails: +12 V ~55 mA' in it][0]
    s.items[i] = re.sub(r'Rails: \+12 V ~55 mA.*?USB 2\.0 allows 500 mA\.',
                        'Rails: +12 V ~62 mA (analog ~40, U10 ~15, U12 / U13 ~7), -12 V ~47 mA; the TBA 2 gives 80 mA per rail. Budget at 5 V, estimated: XIAO ~35 mA, PS1 ~330 mA (1.3 W out at 80 %),\\\\n'
                        'PS2 ~230 to 290 mA (Seed3 ~150 to 200 mA, not in its datasheet, plus 21 mA of relay coil): about 600 to 650 mA. Over the 500 mA of USB 2.0: use a USB 3 / USB-C port or a powered hub. Measure it.',
                        s.items[i])
    retext(s, 'No external power supply. Everything runs from the USB 5 V that the XIAO passes out on its 5V pin (sheet 4).',
           'No external power supply. Everything runs from the USB 5 V that the XIAO passes out on its 5V pin (sheet 4): check the XIAO passes 0.65 A.')
    retext(s, 'GND_USB (XIAO, USB-C shell, U8 side 1, PS1 input) and GND (everything audio, U8 side 2,\\nPS1 output)',
           'GND_USB (XIAO, USB-C shell, U8 side 1, PS1 / PS2 inputs) and GND (everything audio, the Seed3, U8 side 2,\\nPS1 / PS2 outputs)')
    return s

# ---------------------------------------------------------------- sheet 6: Seed3, record and playback buffers, loop mute
def build_seed():
    s = Sheet('looper-seed.kicad_sch', 'Ghost Fader Looper - Sheet 6: Looper', 'Daisy Seed3, record and playback buffers, loop-return relay, SD header')
    u = s.place('GhostFader:Daisy_Seed3', 'U11', 'Daisy Seed3', 203.2, 127, fp=FP['SEED3'])
    s.stub_label(u.p('1'), 'L', 'LOOP_EN', 4)
    for n, name in (('2', 'SD_D3'), ('3', 'SD_D2'), ('4', 'SD_D1'), ('5', 'SD_D0'), ('6', 'SD_CMD'), ('7', 'SD_CK')):
        s.stub_label(u.p(n), 'L', name, 4)
    for n, name, shape in (('8', '~{CS}', 'output'), ('9', 'SCLK', 'output'), ('10', '~{MUTE}', 'output'), ('11', 'SDI', 'output'),
                           ('12', 'SENSE_L', 'input'), ('13', 'SENSE_R', 'input')):
        s.stub_glabel(u.p(n), 'L', name, 4, shape)
    s.nc(u.p('14')); s.nc(u.p('15'))
    s.stub_glabel(u.p('36'), 'R', 'MIDI_TX', 4, 'output'); s.stub_glabel(u.p('37'), 'R', 'MIDI_RX', 4, 'input')
    for n, name in (('16', 'AIN_L'), ('17', 'AIN_R'), ('18', 'AOUT_L'), ('19', 'AOUT_R')):
        s.stub_label(u.p(n), 'L', name, 4)
    s.stub_pwr(u.p('20'), 'L', 'GND', 2)
    e = s.stub(u.p('40'), 'R', 2); s.wire(e, (e[0], e[1] - 5.08)); s.pwr('GND', e[0], e[1] - 5.08, 180)
    s.stub_glabel(u.p('39'), 'R', 'VIN_5V', 4)
    s.stub_glabel(u.p('38'), 'R', '3V3D', 4, 'output')
    for n in range(21, 36): s.nc(u.p(str(n)))

    def inv(x, y, lib_ref, unit, rin, rf, cf):
        """Inverting stage, - input on top. Returns (input end of Rin, output node)."""
        a = s.place('GhostFader:OPA1642', lib_ref, 'OPA1642AID', x, y, 0, 'x', unit, fp=FP['SO8'])
        inp, inm, out = a.p({1: '3', 2: '5'}[unit]), a.p({1: '2', 2: '6'}[unit]), a.p({1: '1', 2: '7'}[unit])
        assert abs(inm[0] - (x - 7.62)) < 1e-6 and abs(inm[1] - (y - 2.54)) < 1e-6 and abs(out[0] - (x + 7.62)) < 1e-6, (inm, out)
        s.wire(inp, (x - 10.16, inp[1]), (x - 10.16, y + 7.62)); s.pwr('GND', x - 10.16, y + 7.62, 0)
        r1 = s.place('Device:R', rin[0], rin[1], x - 21.59, inm[1], 90, fp=FP['R7'])
        s.wire(r1.p('2'), inm)
        top, top2 = y - 10.16, y - 17.78
        r2 = s.place('Device:R', rf[0], rf[1], x, top, 90, fp=FP['R7'])
        c = s.place('Device:C', cf[0], cf[1], x, top2, 90, fp=FP['CS'])
        s.wire((x - 12.7, inm[1]), (x - 12.7, top), r2.p('1')); s.wire((x - 12.7, top), (x - 12.7, top2), c.p('1'))
        s.wire(r2.p('2'), (x + 12.7, top), (x + 12.7, y)); s.wire(c.p('2'), (x + 12.7, top2), (x + 12.7, top))
        s.wire(out, (x + 12.7, y))
        return r1.p('1'), (x + 12.7, y)
    # record: L_SE / R_SE -> x0.18 inverting -> 1k -> Seed3 audio in
    for y, side, unit, (ra, rb, rc, ca) in ((76.2, 'L', 1, ('R20', 'R21', 'R22', 'C47')), (127, 'R', 2, ('R23', 'R24', 'R25', 'C48'))):
        i, o = inv(88.9, y, 'U12', unit, (ra, '20k'), (rb, '3k6'), (ca, '1n C0G'))
        s.stub_glabel(i, 'L', f'{side}_SE', 2)
        rs = s.place('Device:R', rc, '1k', 109.22, y, 90, fp=FP['R7'])
        s.wire(o, rs.p('1')); s.stub_label(rs.p('2'), 'R', f'AIN_{side}', 2)
    # playback: Seed3 audio out -> 10u -> x5.6 inverting -> relay
    for y, side, unit, (cc, ra, rb, ca) in ((76.2, 'L', 1, ('C49', 'R26', 'R27', 'C50')), (127, 'R', 2, ('C51', 'R28', 'R29', 'C52'))):
        i, o = inv(304.8, y, 'U13', unit, (ra, '10k'), (rb, '56k'), (ca, '68p C0G'))
        c = s.place('Device:C', cc, '10u NP', 273.05, i[1], 90, fp=FP['CNP'])
        s.wire(c.p('2'), i); s.stub_label(c.p('1'), 'L', f'AOUT_{side}', 2)
        s.stub_label(o, 'R', f'DAC_{side}', 3)
    for x, ref in ((88.9, 'U12'), (304.8, 'U13')):
        pu = s.place('GhostFader:OPA1642', ref, 'OPA1642AID', x, 172.72, 0, None, 3, fp=FP['SO8'])
        s.stub_pwr(pu.p('8'), 'U', '+12V', 1); s.stub_pwr(pu.p('4'), 'D', '-12V', 1)
    for x0, refs in ((104.14, ('C53', 'C54')), (320.04, ('C55', 'C56'))):
        for i, (ref, rail) in enumerate(zip(refs, ('+12V', '-12V'))):
            s.decap(x0 + i * 12.7, 167.64, ref, '100n', rail)
            part(s, ref).fp = FP['CS']

    # loop-return relay: released = LOOP_L / LOOP_R grounded, energised = playback
    k = s.place('Relay:G6K-2', 'K1', 'G6K-2P 5V', 304.8, 215.9, fp=FP['RELAY'])
    s.stub_pwr(k.p('2'), 'U', 'GND', 2); s.stub_label(k.p('4'), 'U', 'DAC_L', 6)
    s.stub_pwr(k.p('7'), 'U', 'GND', 2); s.stub_label(k.p('5'), 'U', 'DAC_R', 6)
    s.stub_glabel(k.p('3'), 'D', 'LOOP_L', 2, 'output'); s.stub_glabel(k.p('6'), 'D', 'LOOP_R', 2, 'output')
    c1, c8 = k.p('1'), k.p('8')
    assert c1 == (294.64, 208.28) and c8 == (294.64, 223.52), (c1, c8)
    s.wire(c1, (294.64, 200.66), (281.94, 200.66)); s.glabel('VIN_5V', 281.94, 200.66, 180)
    q = s.place('GhostFader:2N3904', 'Q1', '2N3904', 292.1, 236.22, fp=FP['TO92'])
    assert q.p('3') == (294.64, 231.14), q.p('3')
    s.wire(c8, q.p('3'))
    s.stub_pwr(q.p('1'), 'D', 'GND', 1)
    d = s.place('GhostFader:1N4148', 'D1', '1N4148', 284.48, 215.9, 270, fp=FP['DIODE'])
    assert d.p('1') == (284.48, 212.09), d.p('1')
    s.wire(d.p('1'), (284.48, 200.66)); s.wire(d.p('2'), (284.48, 227.33), (294.64, 227.33))
    rb = s.place('Device:R', 'R30', '4k7', 278.13, 236.22, 90, fp=FP['R7'])
    s.wire(rb.p('2'), q.p('2')); s.stub_label(rb.p('1'), 'L', 'LOOP_EN', 2)

    # SD card header
    j = s.place('Connector_Generic:Conn_01x08', 'J7', 'SD card', 88.9, 215.9, fp=FP['HDR8'])
    s.stub_glabel(j.p('1'), 'L', '3V3D', 4)
    e = s.stub(j.p('2'), 'L', 8); s.wire(e, (e[0], e[1] + 20.32)); s.pwr('GND', e[0], e[1] + 20.32, 0)
    for n, name in (('3', 'SD_CK'), ('4', 'SD_CMD'), ('5', 'SD_D0'), ('6', 'SD_D1'), ('7', 'SD_D2'), ('8', 'SD_D3')):
        s.stub_label(j.p(n), 'L', name, 4)

    s.text('Daisy Seed3 on the audio ground: the looper, and the controller for the PGA2310s (SPI1 on D7, D8, D10; /MUTE on D9) and the plug sense (D11, D12).\n'
           'MIDI arrives on USART1 (D29 TX, D30 RX, at the USB end of the module) from the XIAO through U8. The Seed3 USB-C must stay unplugged in use: it sits on the audio ground,\n'
           'so a computer on it would bridge the isolation barrier. It is for flashing on the bench only. AGND and DGND both go to the audio ground.', 33.02, 33.02, 1.1)
    s.text('Record. U12 scales the receiver outputs by 3k6 / 20k = 0.18 (-14.9 dB), so receiver clipping (about 7 Vrms on 12 V rails) lands on the\n'
           'codec full scale (3.6 Vpp) and +4 dBu sits near -20 dBFS. 1n across the feedback: 44 kHz corner. The Seed3 inputs are AC coupled on the module.\n'
           'Inverting; the firmware flips the polarity back.', 33.02, 48.26, 1.0)
    s.text('Playback. C49 / C51 block the codec bias. U13 has a gain of 56k / 10k = 5.6 (+15 dB), the inverse of the record stage:\n'
           'a loop comes back at the level it went in, and 0 dBFS (1 Vrms) is +23 dBu at the output jacks. 68p: 42 kHz corner.', 250.19, 48.26, 1.0)
    s.text('K1 loop-return relay. Released (no power, Seed3 booting, LOOP_EN low or floating): LOOP_L / LOOP_R are grounded on the normally closed\n'
           'contacts, so the codec start-up thump cannot reach the outputs and the summers still see three 10k. LOOP_EN high (D0): playback is connected.\n'
           'A relay, not a switch IC: nothing non-linear touches the audio. Coil 5 V 21 mA from VIN_5V, D1 catches the turn-off spike.', 250.19, 255.27, 1.0)
    s.text('J7: SDMMC1 on a header for a microSD breakout (3.3 V, with its own pull-ups), for saving loops and long takes.\nPin 1 +3V3D, 2 GND, 3 CK (D6), 4 CMD (D5), 5 D0 (D4), 6 D1 (D3), 7 D2 (D2), 8 D3 (D1). Optional: leave it empty for RAM-only looping.', 33.02, 250.19, 1.0)
    return s

# ---------------------------------------------------------------- sheet 7: board link
LINK_PINS = [('1', '+12V'), ('3', 'GND'), ('5', '-12V'), ('7', 'GND'), ('9', '+5VA')] + [(str(n), 'GND') for n in range(11, 20, 2)] + \
            [('2', 'SCLK'), ('4', 'SDI'), ('6', '~{CS}'), ('8', '~{MUTE}'), ('10', 'SENSE_L'), ('12', 'SENSE_R'),
             ('14', 'L_SE'), ('16', 'R_SE'), ('18', 'LOOP_L'), ('20', 'LOOP_R')]

def build_link():
    s = Sheet('looper-link.kicad_sch', 'Ghost Fader Looper - Sheet 7: Board link', 'J5 on the main board, J6 on the control board, 20-way ribbon')
    def conn(ref, x, value):
        j = s.place('Connector_Generic:Conn_02x10_Odd_Even', ref, value, x, 101.6, fp=FP['IDC20'])
        for num, name in LINK_PINS:
            if num in ('1', '5', '9'):
                end = s.stub(j.p(num), 'L', {'1': 6, '5': 9, '9': 12}[num]); top = s.stub(end, 'U', 3)
                s.pwr(name, *top, 0)
            elif name == 'GND': s.stub(j.p(num), 'L', 3)
            elif name.startswith('SENSE') or name.endswith('_SE'): s.stub_glabel(j.p(num), 'R', name, 4, 'output')
            else: s.stub_glabel(j.p(num), 'R', name, 4)
        bx = j.p('3')[0] - 3 * 2.54
        s.wire((bx, j.p('3')[1]), (bx, j.p('19')[1] + 5.08)); s.pwr('GND', bx, j.p('19')[1] + 5.08, 0)
    conn('J5', 76.2, 'main board')
    conn('J6', 177.8, 'control board')
    s.text('J5 sits on the main board, J6 on the control board above it; a 20-way IDC ribbon joins them pin for pin, so electrically they are the same\n'
           'twenty nets. Odd pins (one row of each header) are the rails and seven grounds, even pins the ten signals, so in the ribbon every signal\n'
           'wire lies between two ground or rail wires. All four audio lines are driven from a low impedance (a receiver or an op-amp output,\n'
           'or the relay to ground), so the ribbon does not pick up the SPI lines; those only move while a gain is changing.', 33.02, 45.72, 1.1)
    s.text('Pinout: 1 +12V, 5 -12V, 9 +5VA, 3 7 11 13 15 17 19 GND;\n'
           '2 SCLK, 4 SDI, 6 /CS, 8 /MUTE, 10 SENSE_L, 12 SENSE_R, 14 L_SE (record L), 16 R_SE (record R), 18 LOOP_L, 20 LOOP_R.', 33.02, 147.32, 1.1)
    return s

INTRO = ('The two-board stack with a looper: a Daisy Seed3 records from the input receivers and plays back into the summers.\n'
         'The live signal stays analog end to end (receivers, PGA2310 matrix, summers, drivers), exactly as in rev D.\n'
         'Sheets 1-3 are the rev D audio path with a record tap and a third summer input; 4 USB MIDI bridge, 5 power, 6 looper, 7 board link.')
FLOW = ('Live:      J1/J2 -> U1/U2 THAT1246 (-6 dB) -> U3/U4 PGA2310 2x2 matrix -> U5 summers (1/3 mix, x3) -> U6/U7 THAT1646 (+6 dB) -> J3/J4. All analog.\n'
        'Record:    L_SE/R_SE (after U1/U2, before the PGAs) -> J5/J6 -> U12 (x0.18) -> Seed3 audio in.\n'
        'Playback:  Seed3 audio out -> U13 (x5.6) -> K1 relay -> J6/J5 -> R18/R19 -> summers.  K1 released = loop return grounded.\n'
        'Control:   USB MIDI -> XIAO RP2040 -> UART -> U8 ISO7721 -> Seed3 -> SPI + /MUTE -> PGA2310s.  Plug sense straight to the Seed3.\n'
        'Power:     USB 5 V -> PS1 -> +/-12 V -> U10 -> +5VA;  USB 5 V -> PS2 -> 5 V for the Seed3 and the relay.  Two grounds, GND_USB and GND.')

def write_footprint():
    """Daisy Seed3 on 2 x 20 header pins, 0.6 in row spacing. Origin at the body centre, USB-C at the top (-y); pad 1 top left."""
    name = 'Daisy_Seed3_THT'
    desc = 'Electrosmith Daisy Seed3 on 2 x 20 header pins, 15.24 mm row spacing, 2.54 mm pitch, DIP numbering (1-20 down the left row from the USB end, 21-40 up the right row). Board 18 x 51 mm; the USB-C overhangs the top edge by 1.55 mm.'
    x0, y0, x1, y1 = -9, -25.5, 9, 25.5
    o = [f'(footprint "{name}" (version 20241229) (generator "ghost-fader-gen") (generator_version "9.0") (layer "F.Cu")',
         f'  (descr "{desc}")', '  (attr through_hole)',
         f'  (property "Reference" "REF**" (at 0 {y0 - 3.5:g} 0) (layer "F.SilkS") (uuid "{U()}") (effects (font (size 1 1) (thickness 0.15))))',
         f'  (property "Value" "{name}" (at 0 {y1 + 2:g} 0) (layer "F.Fab") (uuid "{U()}") (effects (font (size 1 1) (thickness 0.15))))',
         f'  (property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{U()}") (effects (font (size 1 1) (thickness 0.15))))',
         f'  (property "Description" "{desc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{U()}") (effects (font (size 1 1) (thickness 0.15))))']
    lines = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)),
             ((-4.47, y0), (-4.47, y0 - 1.55)), ((-4.47, y0 - 1.55), (4.47, y0 - 1.55)), ((4.47, y0 - 1.55), (4.47, y0))]
    for layer in ('F.SilkS', 'F.Fab'):
        for a, b in lines:
            o.append(f'  (fp_line (start {a[0]:g} {a[1]:g}) (end {b[0]:g} {b[1]:g}) (stroke (width 0.12) (type solid)) (layer "{layer}") (uuid "{U()}"))')
    # courtyard: the two socket strips only. The module stands on 8.5 mm sockets, and low parts go on the board under it
    for xa, xb in ((x0 - 0.5, -6.1), (6.1, x1 + 0.5)):
        o.append(f'  (fp_rect (start {xa:g} {y0 - 0.5:g}) (end {xb:g} {y1 + 0.5:g}) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd") (uuid "{U()}"))')
    for i in range(20):
        y = -24.13 + i * 2.54
        o.append(f'  (pad "{i + 1}" thru_hole {"rect" if i == 0 else "circle"} (at -7.62 {y:g}) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask") (uuid "{U()}"))')
        o.append(f'  (pad "{40 - i}" thru_hole circle (at 7.62 {y:g}) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask") (uuid "{U()}"))')
    o.append(')')
    open(os.path.join(OUT, 'GhostFader.pretty', f'{name}.kicad_mod'), 'w').write('\n'.join(o) + '\n')

def append_symbols():
    path = os.path.join(OUT, 'GhostFader.kicad_sym')
    text = open(path).read().rstrip()
    assert text.endswith(')')
    add = [dump(sym, 1) for name, sym in NEWSYMS.items() if f'(symbol "{name}"' not in text]
    if add: open(path, 'w').write(text[:-1].rstrip() + '\n' + '\n'.join(add) + '\n)\n')

if __name__ == '__main__':
    sheets = [build_input(), build_matrix(), build_output(), build_control(), build_power(), build_seed(), build_link()]
    root = gen.build_root(sheets, PROJECT, 'Ghost Fader Looper - Rev D-L1, two-board stack with Daisy Seed3', INTRO, FLOW)
    for sh in sheets: sh.write([(PROJECT, root)])
    gen.write_project(PROJECT); write_footprint(); append_symbols()
    print('wrote', PROJECT, 'to', OUT)
