# Ghost Fader

USB-MIDI-controlled volume and pan for two balanced 1/4" line channels. Balanced in, always-balanced out, one input becomes stereo automatically. Bus-powered Seeed XIAO RP2040 plus a 2x2 gain matrix of PGA2310 attenuators. Revision D: USB only, no DIN jack, no DC jack; the audio side is galvanically isolated from the computer. A TI ISO7762F carries the four control lines and two sense lines across a split in the ground pours, the DC-DC module is the only power path across it, and a 78L05 makes the PGA logic supply on the audio side. About $6 of parts on top of rev C (XIAO RP2040, Traco TBA 2-0522).

The full schematic package (block diagram, five sheets, level budget, USB power budget, MIDI map, build order) is published at https://chris-albert.github.io/ghost-fader/ (source: `docs/index.html`). This file is the short version.

## Signal chain

```
J1/J2 TRS in -> THAT 1246 (bal->SE, -6 dB) -> 2x PGA2310 (2x2 matrix, 4 gains)
             -> OPA1642 summers (non-inverting, x2) -> THAT 1646 (SE->bal, +6 dB) -> J3/J4 TRS out
```

- Net gain balanced-to-balanced is 0 dB at PGA code 192. PGA range is +31.5 to -95.5 dB in 0.5 dB steps, plus hard mute.
- A TS plug on an input grounds the ring, so unbalanced sources need no switch. A TS plug on an output is handled by the cross-coupled 1646.
- Plug sense: each input jack's ring-normal contact is pulled up to +5VA by 100 k and read by the XIAO (D0, D1) through the isolator. Tip-normal is grounded.
- Matrix: U3 carries the direct paths (L->L, R->R), U4 the cross paths (L->R, R->L). Mono mode pans the L input across both outputs with a constant-power law; stereo mode uses balance.

## Power

Everything runs from the USB cable. There is no external power supply, DC jack or wall adapter. The XIAO's 5V pin is USB VBUS straight through, so it exports the bus 5 V. That feeds PS1, a small isolated 5 V -> +/-12 V DC-DC converter soldered to the board (Traco TBA 2-0522, 2 W, SIP-7), for the analog stages. The PGA2310 logic supply and the audio side of the isolator run on +5VA, made from +12 V by U10, a 78L05, so nothing on the audio side references the USB ground.

PS1 is unregulated: the rails follow the USB voltage and the load, from about +/-11 V on a sagging port to about +/-14 V at 5.25 V and light load. Every part on the rails is rated for that (the PGA2310 absolute maximum is 16 V, which is why the +/-15 V TBA 2-0523 is not used). Headroom at +/-12 V is about 2 dB less than on +/-15 V: the output driver clips near +22 dBu instead of +24. Total rail capacitance, about 120 uF per rail, stays under the 220 uF the TBA 2 allows.

| Load | Current at 5 V |
|---|---|
| XIAO RP2040, isolator side 1 | ~35 mA |
| PS1 delivering ~55 mA on +12 V (analog ~40 mA plus U10 ~15 mA) and ~40 mA on -12 V, at ~80 % | ~230 mA |
| LED | ~2 mA |
| Total | ~265 mA typical, ~330 mA worst case |

USB 2.0 ports allow 500 mA; USB 3 / USB-C ports allow 900 mA or more. Use a real port or a powered hub and a data cable (not charge-only).

Ground: there are two. GND_USB is the XIAO, its USB-C shell, the DIP switch, the LED, the ferrite, the reservoir cap, the isolator's side 1 and the DC-DC input. GND is everything audio, the PGA logic, the isolator's side 2 and the DC-DC output. They meet only through C45, a 1 nF cap that gives the converter's switching noise a local return so it does not radiate as common mode, and R17, 1 M, which stops the audio side drifting when nothing is plugged in. So the audio ground follows whatever gear is plugged into the jacks, the way a transformer-isolated DI does, and the computer's ground noise never enters the box. The isolator is the F (fail-safe low) part: when the XIAO is unpowered its outputs sit low, so the PGAs stay muted until the firmware is up.

For that to hold in the box, the XIAO's USB-C shell must not touch the enclosure: the enclosure belongs to the audio ground (bond it to the jack sleeves or to the PS1 Common pad with a wire, since the NRJ6HF bushings are plastic), so use a plastic bezel or a clearance cutout for the USB-C, not a metal-to-metal fit.

## XIAO RP2040 pins

| Pin | Signal |
|---|---|
| USB-C | MIDI in (class-compliant, TinyUSB) and 5 V in |
| 5V | USB 5 V out to FB1, PS1 |
| 3V3 | Isolator side 1 (U8 VCC1) |
| D0, D1 (GP26, GP27) | SENSE_L, SENSE_R through U8 (100 k pull-ups to +5VA on the audio side, internal pull-up off) |
| D2-D5 (GP28, GP29, GP6, GP7) | MIDI channel DIP, INPUT_PULLUP |
| D6 (GP0) | /MUTE to both PGA2310 through U8 (10 k pull-down on the PGA side mutes at boot) |
| D7 (GP1) | /CS through U8 |
| D8 (GP2, SCK) | SCLK through U8 |
| D9 (GP4, the MISO pin) | MIDI activity LED. Nothing comes back from the PGAs, so bit-bang the frame or leave SPI RX unassigned |
| D10 (GP3, MOSI) | SDI of U3 through U8; U3 SDO chains to U4 SDI |

The schematic symbol numbers the XIAO's 14 pins as Seeed's footprint does: 1-7 down the left row from the USB end (D0-D6), 8-14 up the right row (D7-D10, 3V3, GND, 5V).

SPI frame: 32 bits per update, U4's 16-bit word first, then U3's. Each word is the right-channel byte then the left. Code = 192 + 2 * dB, 0 = mute.

## MIDI map (proposed)

| CC | Function |
|---|---|
| 7 | Volume, 127 = 0 dB, 40*log10(v/127) dB |
| 10 | Pan (mono: constant power; stereo: balance) |
| 14, 15 | L / R input trim, +/-12 dB, 64 = 0 dB |
| 85 | Mono sum on/off |
| 120 | Hard mute |

## Parts list

Prices are approximate single-piece USD.

| Ref | Qty | Part | Description | ~$ ea | Notes |
|---|---|---|---|---|---|
| U1, U2 | 2 | THAT 1246S08 | Balanced line receiver, -6 dB | 5.50 | Alt: TI INA137 |
| U3, U4 | 2 | TI PGA2310PA | Stereo volume control, +/-15 V, SPI, DIP-16 | 11.00 | PGA2310UA for SOIC. Not PGA2311 |
| U5 | 1 | TI OPA2134PA | Dual JFET op-amp, DIP-8 | 4.00 | Alt: NE5532P |
| U6, U7 | 2 | THAT 1646S08 | Cross-coupled balanced driver, +6 dB | 5.50 | Alt: TI DRV134 |
| U8 | 1 | TI ISO7762FDW | 6-channel digital isolator, 4 forward / 2 reverse, fail-safe low, SOIC-16W | 4.50 | Not the plain ISO7762 (defaults high, which would unmute the PGAs while the XIAO boots) |
| U9 | 1 | Seeed XIAO RP2040 | MCU with USB-C, class-compliant USB MIDI via TinyUSB | 5.00 | On header pins. Its 5V pin is USB VBUS and feeds the board |
| U10 | 1 | L78L05 | 5 V 100 mA regulator, TO-92, from +12 V | 0.30 | Makes +5VA on the audio side for the PGA logic and U8 side 2, about 15 mA |
| PS1 | 1 | Traco TBA 2-0522 | Board-mounted isolated DC-DC, 4.5-5.5 V in, +/-12 V 80 mA, 2 W, unregulated, SIP-7 | 5.00 | Fed from USB 5 V, not an external supply. Any industry-standard SIP-7 2 W +/-12 V module (Mornsun B0512, RECOM RB-0512D) has the same pinout. Not a +/-15 V part: unregulated rails would pass the PGA2310's 16 V maximum at light load |
| FB1 | 1 | Ferrite bead 600 R @ 100 MHz, >=1 A | Keeps switching noise off USB | 0.20 | |
| J1-J4 | 4 | Neutrik NRJ6HF | 1/4" TRS PCB jack, T and R switching | 3.00 | Switch contacts used on J1, J2 only |
| L1, L2 | 2 | 10 uH, >=300 mA | Rail filters | 0.40 | |
| SW1 | 1 | 4-way DIP | MIDI channel | 0.80 | |
| LED1 | 1 | 3 mm LED | Activity | 0.15 | |
| C3-C6, C17-C20 | 8 | 10 uF non-polar | C3-C6 coupling into PGA inputs, C17-C20 THAT 1646 sense caps | 0.40 | Nichicon UES |
| C1, C2, C7-C10, C15, C16 | 8 | 100 pF C0G | RF caps at every jack tip and ring | 0.10 | |
| C11 | 1 | 47 uF 10 V low-ESR | USB-side reservoir | 0.25 | |
| C12, C13 | 2 | 100 uF 25 V | Rail filters | 0.25 | |
| C14 | 1 | 10 uF | +5VA logic rail | 0.10 | |
| C21-C39, C44 | 20 | 100 nF X7R | One per supply pin; C37/C38 at U10, C39/C44 at U8 | 0.05 | |
| C45 | 1 | 1 nF 1 kV ceramic | Ground barrier cap, GND to GND_USB | 0.15 | Straddles the pour gap at PS1 |
| C40-C43 | 4 | 10 uF 25 V | +/-12 V bulk, input end and output end | 0.10 | |
| R2-R9 | 8 | 10 k 1% | Summing and feedback | 0.05 | |
| R10-R13 | 4 | 10 R | Output build-out | 0.05 | |
| R1, R14 | 2 | 100 k | Plug-sense pull-ups to +5VA | 0.05 | 100 k, not 1 M: U8's inputs leak up to 10 uA |
| R15, R16 | 2 | 10 k, 1 k | Mute pull-down, LED | 0.05 | |
| R17 | 1 | 1 M | Ground barrier bleed, GND to GND_USB | 0.05 | Straddles the pour gap |
| CABLE | 1 | USB A/C to USB-C data cable | Short and thick | 3.00 | |
| ENC | 1 | Hammond 1590BB | Die-cast enclosure | 12.00 | |
| PCB | 1 | 2-layer 108 x 80 mm | Gerbers in `hardware/gerbers/` | 10.00 | Corner notches clear the 1590BB lid-screw bosses |
| J5, J6 | 2 | 2x6 shrouded box header, 2.54 mm | Two-board stack only: board link | 0.30 | Stock IDC-Header_2x06 footprint |
| RIBBON | 1 | 12-way IDC ribbon, 2x6 sockets both ends, ~50 mm | Two-board stack only: J5 to J6, pin for pin | 1.50 | |
| STANDOFF | 4 | M3 x 15 mm standoff, 8 M3 screws | Two-board stack only: control board above the main board | 1.50 | 15 mm clears the 11 mm radial caps under it |

Estimated total: about $116 per unit, or about $106 with the narrow board in a printed box instead of the 1590BB, about $112 for the two-board stack (two small boards and the link parts). Cost-down variant with one PGA2310 and a DG419 routing switch instead of the matrix: about $90, loses cross-feed and mono-sum.

## Full schematic

`hardware/kicad/` is a KiCad 9 project: root sheet plus input, matrix, output, control and power sheets (a second root, `ghost-fader-stack.kicad_sch`, shares those five sheets and adds sheet 6, the board-link connector pair for the two-board stack below), with a project symbol library (THAT 1246/1646, PGA2310, OPA2134, XIAO RP2040, TBA 2, ISO7762F, 78L05, the GND_USB power symbol) and a footprint for the XIAO on header pins; the TBA 2, the isolator and the regulator use KiCad's stock footprints. ERC passes with zero violations on both roots and the netlist (61 nets, 263 pins; 287 with the link connectors) has been checked pin-for-pin against `hardware/kicad/tools/check.py`. `bom.csv` is the KiCad BOM export. Rendered sheets and a PDF are in `docs/schematic/` and on the published page.

Every part has a footprint; the jacks use KiCad's stock Neutrik NRJ6HF horizontal footprint, whose pad names match the symbol. The schematic is generated by `hardware/kicad/tools/gen.py`; edit it in KiCad directly from here on, or edit the generator and rerun it (it needs KiCad's stock symbol libraries at the macOS install path).

## PCB

`hardware/kicad/ghost-fader.kicad_pcb` is a routed 2-layer board, 108 x 80 mm, DRC clean against the schematic (the only warnings are the jack noses' and the USB-C shell's silkscreen crossing the board edge, which is inherent to the footprints). Gerbers, Excellon drill file and drill map are in `hardware/gerbers/` and zipped as `hardware/ghost-fader-gerbers.zip`; upload the zip as-is to JLCPCB, PCBWay or OSH Park (2 layers, 1.6 mm, any finish). Renders are in `docs/pcb/` and on the published page.

Layout, rear edge at the top:

- The four jacks sit along one long edge, IN L, IN R, OUT L, OUT R, with their hole centres 20.44, 40.44, 69.44 and 91.44 mm from the left edge and 6.5 mm above the top of the board. Their threaded noses stick 1.5 mm past the board edge so the panel nuts have thread to bite. Drill the enclosure wall on those centres.
- Signal flows down and around: jacks -> RF caps -> THAT 1246 receivers (rotated so the inputs face the jacks) -> coupling caps -> the two PGA2310s side by side, analog pins facing up and SPI pins facing the XIAO -> OPA2134 summer and its resistors on the right -> THAT 1646 drivers under the output jacks with their sense caps and build-outs.
- The front-left corner is the USB ground island: the XIAO with its USB-C face flush with the front edge (cut a slot in the front wall for the plug, and keep the shell off the metal), the DIP switch to its right, the LED and its resistor in the left column, the ferrite and reservoir cap, and the input end of the DC-DC. The isolator U8 lies across the top edge of the island with its USB row inside and its audio row outside; PS1 lies across the island's right edge the same way. The barrier parts C45 and R17 straddle the gap in the left column. The 78L05, rail filters and the rest of the power section are front-centre on the audio side, the far corner from the input receivers.
- Every decoupling cap is within a few mm of its supply pin. The +/-12 V bulk pairs are at the input end (C40/C41, between J2 and J3) and the output end (C42/C43, right edge).
- Two ground pours on both layers, audio and USB, separated by a 2 mm gap with no copper. A rule area over the gap keeps the router out, and only U8, PS1, C45 and R17 cross it; a script check confirms no track or via enters the gap. Each pour is stitched by the ground tracks the router laid first, so the schematic's "star at PS1 COM" becomes a plane on the audio side. Power nets are 0.6 mm tracks, signals 0.3 mm, 0.25 mm clearance; anyone can fab it.
- The board is held by the four jack nuts. The corners are notched 7.5 x 6.5 mm to clear the 1590BB lid-screw bosses. Check fit against the actual box before ordering: the inside is about 112 x 86 mm at the base, so there is 2 to 3 mm each way.

The LED is a through-hole 3 mm on the left edge near the front corner; bend it out through a hole in the left wall, or toward the front panel, or fit a light pipe. To regenerate the board from the schematic (placement is a table in `tools/build_pcb.py`, routing is Freerouting):

```
cd hardware/kicad
kicad-cli sch export netlist --format kicadsexpr -o /tmp/gf.net ghost-fader.kicad_sch
<KiCad python3> tools/build_pcb.py /tmp/gf.net          # placement, outline, pours, rules
<KiCad python3> tools/route.py ghost-fader.kicad_pcb <freerouting launcher or jar>
kicad-cli pcb drc --severity-all --schematic-parity -o /tmp/drc.rpt ghost-fader.kicad_pcb
```

`<KiCad python3>` is the interpreter bundled with KiCad (on macOS `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3`), which has the `pcbnew` module. Freerouting 1.9 was used; 2.4 routes the same board but writes an empty session file from the command line.

## Narrow in-line PCB

`hardware/kicad/ghost-fader-narrow.kicad_pcb` is the same schematic on a second, independent board shaped for a signal chain: 207 x 38 mm, inputs on the right end, outputs on the left, the XIAO's USB-C out of the middle of the rear long edge, so the box sits in-line like a pedal. It is as narrow as two side-by-side jacks allow: the NRJ6HF jacks sit on an 18 mm pitch (34.8 mm) plus edge clearance. The XIAO (21 mm long) lies across the board with its USB-C at the rear edge. It needs a 3D-printed box: about 40 x 210 mm inside, a ledge under the long board edges, two jack holes in each end wall on the jack centres (inputs 11.44 and 29.44 mm from the rear edge of the board, outputs 8.56 and 26.56 mm, all 6.5 mm above the top of the board), a USB-C slot and a 3 mm LED hole in the rear wall. No mounting holes; the four jack nuts hold the board. Routed, DRC clean against the schematic (the same jack-nose silkscreen warnings as the main board), 0.6 mm power tracks, 0.3 mm signals, split ground pours both sides. The USB ground island is a pocket on the rear edge, x 104 to 141 mm by 28 mm deep, holding the XIAO, LED, DIP switch, ferrite and reservoir; the audio ground wraps under it so the rails and audio pass from the input end to the output end. U8 straddles the pocket's left wall, PS1 its right wall. Gerbers in `hardware/gerbers-narrow/` and `hardware/ghost-fader-narrow-gerbers.zip`; renders in `docs/pcb-narrow/`. The 1590BB board above is unchanged.

Everything runs in columns along the length, left to right: output jacks, RF caps, drivers with their sense caps stacked, build-outs and 100n, summer with its resistors, coupling caps, the two PGA2310s stacked across the board with their SPI rows facing each other, the isolator, the LED and XIAO, DIP switch, ferrite and reservoir over the barrier parts and +/-12 V bulk caps, DC-DC, 78L05 and rail filters, receivers with the sense pull-ups, bulk caps, RF caps, input jacks. The LED sits at the rear edge just left of the XIAO, about 107 mm from the left end. Most reference labels sit on the part bodies because there is no room beside them; they read on the bare board. Parts come within 1 mm of the long edges, so give the printed walls clearance above the board edge.

To regenerate: same steps as above with `tools/build_pcb_narrow.py` in place of `tools/build_pcb.py` and `ghost-fader-narrow.kicad_pcb` as the board.

## Two-board stack

The narrow board is long because everything sits in one row. `hardware/kicad/ghost-fader-stack-main.kicad_pcb` and `ghost-fader-stack-control.kicad_pcb` split the same circuit over two boards, one above the other, so the in-line box drops from 207 to 150 mm long and the jacks are 57 mm closer together. Both boards are 38 mm wide like the narrow one; the box is about 40 x 153 mm inside and about 32 mm tall instead of 20.

- Main board, 150 x 38 mm: the jacks and the whole audio path. Output jacks on the left end, then RF caps, THAT 1646 drivers with their sense caps, build-outs and summer, the PGA2310 coupling caps, the two PGA2310s stacked across the board, J5 (the link header) with the plug-sense pull-ups under it, the THAT 1246 receivers, the +/-12 V bulk caps, RF caps and the input jacks on the right end. It is all audio ground: one pour per layer, no split. Four 3.2 mm standoff holes at (67, 3.8), (67, 34), (119.25, 3.8) and (119.25, 34) mm from the left (output) end and the rear edge, each inside a 3.4 mm radius copper keepout so a metal standoff touches no ground.
- Control board, 75 x 38 mm: the XIAO with its USB-C at the rear edge, LED, DIP switch, ferrite, reservoir, the isolator U8, the DC-DC PS1, the 78L05, rail filters and J6. It carries the whole ground barrier: its left 37.5 mm is the USB ground island, the rest the audio side, with the 2 mm gap straddled by U8, PS1, C45 and R17 exactly as on the other boards; the same script check confirms no copper crosses the gap. Holes at (8, 3.8), (8, 34), (60.25, 3.8) and (60.25, 34).
- Mounting: the control board sits on four M3 x 15 mm standoffs with its rear edge flush with the main board's, its left end 59 mm from the output end, so the hole patterns coincide and the XIAO's USB-C comes out of the rear wall 80 mm from the output end. 15 mm clears the 11 mm radial caps under it. A 12-way IDC ribbon about 50 mm long joins J5 and J6 pin for pin: 1 +12V, 2 GND, 3 -12V, 4 GND, 5 +5VA, 6 GND, 7 SCLK, 8 SDI, 9 /CS, 10 /MUTE, 11 SENSE_L, 12 SENSE_R (sheet 6). Everything that crosses is on the audio side of the barrier.
- Box: like the narrow one but shorter, with the rear-wall USB-C slot and LED hole 15 + 1.6 mm higher (the LED is on the control board, 32.9 mm from its left end), the DIP switch under the lid, and the four jack holes in the end walls as before. The main board hangs on the four jack nuts; the control board on the standoffs.

Both boards are routed and DRC clean (0 unconnected, the usual jack-nose and USB-shell silkscreen warnings), 0.6 mm power tracks, 0.3 mm signals. Schematic parity is checked against `ghost-fader-stack.kicad_sch`; since each board holds half the parts, the parity report lists the other board's footprints as missing and nothing else, and no pad disagrees with the schematic. Note that `kicad-cli pcb drc --schematic-parity` only finds the schematic when the board file has the schematic's name, so to check parity copy a board next to the schematic as `ghost-fader-stack.kicad_pcb` first (the narrow board was re-checked the same way against `ghost-fader.kicad_sch` and is clean). Gerbers in `hardware/gerbers-stack-main/` and `hardware/gerbers-stack-control/` with zips beside them; renders and copper SVGs in `docs/pcb-stack/`.

To regenerate both boards from the stack schematic (placement for both is in `tools/build_pcb_stack.py`):

```
cd hardware/kicad
kicad-cli sch export netlist --format kicadsexpr -o /tmp/gf-stack.net ghost-fader-stack.kicad_sch
<KiCad python3> tools/build_pcb_stack.py /tmp/gf-stack.net    # writes both boards
<KiCad python3> tools/route.py ghost-fader-stack-main.kicad_pcb <freerouting>
<KiCad python3> tools/route.py ghost-fader-stack-control.kicad_pcb <freerouting>
```

## Looper variant (D-L1, not built)

A separate schematic and pair of boards that add a Daisy Seed3 looper to the two-board stack; rev D is unchanged. Page: `docs/looper.html`.

- Pass-through stays analog: receiver, PGA2310 matrix, summer, driver. No converter is in the live path.
- Record tap before the faders: L_SE / R_SE go up the ribbon to U12 (OPA1642, inverting, 3k6 / 20k = 0.18) and into the Seed3 codec, so receiver clipping lands on codec full scale.
- Loop return after the faders: codec out, U13 (OPA1642, inverting, 56k / 10k = 5.6), relay K1, then LOOP_L / LOOP_R into a third 10k input on each summer (R18, R19). R5 / R9 become 20k (summer gain 3). K1 released grounds the loop inputs, so the codec cannot reach the outputs until the Seed3 raises LOOP_EN (D0).
- The Seed3 is on the audio ground and drives the PGA2310s (SPI1 on D7 / D8 / D10, /MUTE on D9) and reads plug sense (D11, D12). The XIAO stays on the USB ground as a USB-MIDI to serial bridge (D6 TX, D7 RX) through U8, now an ISO7721D, to the Seed3's USART1 (D29 TX / D30 RX).
- PS2 (Traco TBA 2-0511) makes an isolated 5 V for the Seed3 and the relay. Estimated total draw 0.6 to 0.65 A at 5 V: over a USB 2.0 port's 500 mA, and the Seed3's share is a guess (its datasheet gives no current).
- The Seed3's own USB-C is on the audio ground: bench flashing only, never connected in use.
- J7 is a header for a microSD breakout on SDMMC1 (optional).

Boards: `ghost-fader-looper-main.kicad_pcb` and `ghost-fader-looper-control.kicad_pcb`, both 150 x 38 mm, stacked edge to edge on M3 x 20 mm standoffs at the stack's hole pattern. 20 mm because the control board now reaches over the jacks and the jacks are 12.7 mm tall (Neutrik's drawing), which leaves 5 mm under its trimmed leads. A 20-way ribbon joins J5 and J6 through a slot in the control board: odd pins are rails and grounds (1 +12V, 5 -12V, 9 +5VA, the other seven ground), even pins the signals (2 SCLK, 4 SDI, 6 /CS, 8 /MUTE, 10 SENSE_L, 12 SENSE_R, 14 L_SE, 16 R_SE, 18 LOOP_L, 20 LOOP_R). The Seed3 must sit on 8.5 mm sockets: K1, D1, R30, R1 and R14 are on the board under it.

Both boards: 0 unconnected, no copper violations, parity against `ghost-fader-looper.kicad_sch` lists only the other board's footprints. The control board is tight around the ribbon slot: Freerouting is not repeatable on it and usually leaves one connection open, which `tools/finish_route.py` (a small maze router) completes; the committed board was finished that way (R_SE). Its silkscreen has cosmetic overlaps among the small parts at the left end.

MIDI (proposed): the rev D map is unchanged and acts on the live signal only. Two more controllers set the loop, as gains in the Seed3 firmware before its DAC, so no hardware is involved and the loop and live levels are independent:

| CC | Function |
|---|---|
| 20 | Loop volume, 127 = 0 dB (level as recorded), 40*log10(v/127) dB |
| 21 | Loop pan (mono loop: constant power; stereo loop: balance) |

They act on the whole loop mix. Per-loop controls and the transport (record, play, stop, erase, overdub) are not assigned yet. A loop turned far down has less signal-to-noise than the live path, because the playback path's noise does not fall with it; not measured.

Cost: the looper adds about $57 of parts to the two-board stack (Seed3 34.99, two OPA1642 5.00, TBA 2-0511 4.50, G6K-2P 3.50, ISO7721D 2.50, sockets, headers, ribbon and small parts) and drops about $7 (ISO7762F, 2x6 headers, 12-way ribbon), so about $163 per unit against the stack's $112. Board cost is assumed unchanged although the control board is twice as long. The priced list is on `docs/looper.html`.

No firmware exists for either processor. Nothing has been built or measured.

```
cd hardware/kicad
<KiCad python3> tools/gen_looper.py .                          # schematic, Seed3 symbol and footprint
kicad-cli sch export netlist --format kicadxml -o /tmp/gf-looper.xml ghost-fader-looper.kicad_sch
python3 tools/check_looper.py /tmp/gf-looper.xml                # netlist against a hand-written table
kicad-cli sch export netlist --format kicadsexpr -o /tmp/gf-looper.net ghost-fader-looper.kicad_sch
<KiCad python3> tools/build_pcb_looper.py /tmp/gf-looper.net   # writes both boards
<KiCad python3> tools/route.py ghost-fader-looper-main.kicad_pcb <freerouting>
<KiCad python3> tools/route.py ghost-fader-looper-control.kicad_pcb <freerouting>    # about 15 minutes
<KiCad python3> tools/finish_route.py ghost-fader-looper-control.kicad_pcb R_SE J6.16 R23.1   # whatever the DRC lists as unconnected
<KiCad python3> tools/check_gap.py ghost-fader-looper-control.kicad_pcb 106.5 108.5 right
```

## Looper verification

`hardware/kicad/tools/verify/run.sh` runs every automated check on the looper in about three minutes: ERC, the netlist table, DRC and schematic parity on both boards, the isolation gap, and the four below. It needs KiCad 9 and ngspice (`brew install ngspice`); manufacturer models are downloaded into `tools/verify/.cache` on first use and are not in the repository.

- `check_gerbers.py` re-exports all six boards and compares every file with the gerbers folder and the zip. It exists because the looper main board's zip was once an export from before routing, with no tracks or vias.
- `sim_looper.py` simulates the audio path in ngspice from the exported netlist, with the manufacturers' models for the THAT1246, THAT1646, OPA2134 and OPA1642. The PGA2310 has no published model and is a gain block with its datasheet limits; the codec is ideal. Results: live path -0.15 dB and flat; record tap -21.8 dB, so +22 dBu in is 2.25 Vpp on a 3.6 Vpp input; codec full scale comes out at +23 dBu; a loop returns in phase about 3 dB below the live signal; live path clips at about +25 dBu on +/-12 V rails and +24 dBu on +/-11 V; output noise about -88 dBu (20 Hz to 20 kHz), -86 dBu with the relay in, codec noise not included; no ringing with up to 5 nF of cable on each output leg.
- `check_stack_3d.py` puts both boards, the jacks, the Seed3, the XIAO and the converters together from KiCad's STEP export and the makers' 3D models and looks for clashes. Nothing touches on 20 mm standoffs: 3 mm between the J5 ribbon connector and the leads under the control board, 5.3 mm over the jacks (12.7 mm tall per Neutrik's drawing), 3.7 mm between the Seed3's underside and the parts beneath it on 8.5 mm sockets.
- `power_5v.py` estimates the voltage at the converters from the measured track lengths and assumed cable, connector and ferrite resistances. At 0.65 A a 5.0 V port and a 1 m, 24 AWG cable leave 4.75 V against the TBA 2's 4.5 V minimum; a 4.75 V port leaves none, and a 2 m, 28 AWG cable is under 4.5 V on any port. Use a short, thick cable.

What the 3D check found for the build:

- The ribbon slot is 2.5 x 26.5 mm and a 20-way connector is about 6 x 30 mm, so a ready-made cable cannot be fitted. Thread the bare ribbon through the slot, then crimp the second connector.
- With the ribbon plugged into J6 there are about 10 mm in front of the Seed3's USB-C. Flash the Seed3 out of its sockets or with the ribbon off.
- Jack hole centres, from the board's rear edge: IN L 11.44, IN R 29.44, OUT L 8.56, OUT R 26.56 mm, 6.5 mm above the top of the main board. The jack's axis is 7.23 mm from its T / R / S pin row, not at the middle of its body, so the centres are not the 10 and 28 mm the placement scripts use for the middle of the jack bodies.
- The jack flanges are 152.9 mm apart: that is the inside length of the box. Inside height about 41 mm.

None of this replaces a build: converter ripple, hum, crosstalk through the layout, the real supply current and the firmware are not modelled.

## Notes

- The overview sheets label IC pins by function. The KiCad schematic in `hardware/kicad/` has the real pin numbers and is the one to lay out from.
- The PGAs are driven at 5 V by the isolator's outputs. Never route a PGA SDO (5 V) back toward the XIAO: the RP2040 is not 5 V tolerant, and nothing crosses U8 in that direction except the two sense lines.
- Ground is two pours on both layers with a 2 mm gap; the DC-DC is at the far end of the board from the input receivers.
