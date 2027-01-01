#!/bin/sh
# Every automated check on the looper, in one go:  hardware/kicad/tools/verify/run.sh
# Needs KiCad 9 and ngspice (brew install ngspice). The 3D check also needs cadquery; it builds its own venv in .cache on first use.
cd "$(dirname "$0")" || exit 1
K=/Applications/KiCad/KiCad.app/Contents; CLI=$K/MacOS/kicad-cli; KPY=$K/Frameworks/Python.framework/Versions/Current/bin/python3
C=$PWD/.cache; T=$PWD/..; mkdir -p "$C/parity"; bad=""
step() { echo; echo "=== $1"; shift; "$@" || bad="$bad\n  $name"; }

name="schematic rules"; step "$name (ERC)" sh -c "
  '$CLI' sch erc --severity-all --exit-code-violations -o '$C/erc.rpt' ../../ghost-fader-looper.kicad_sch >/dev/null 2>&1; r=\$?; grep 'ERC messages' '$C/erc.rpt'; exit \$r"
name="netlist"; step "$name against the hand-written table" sh -c "
  '$CLI' sch export netlist --format kicadxml -o '$C/looper.xml' ../../ghost-fader-looper.kicad_sch >/dev/null 2>&1 && python3 '$T/check_looper.py' '$C/looper.xml'"
for b in main control; do
  name="board rules, $b"; step "$name (DRC and schematic parity)" sh -c "
    cp ../../ghost-fader-looper.kicad_sch ../../looper-*.kicad_sch ../../GhostFader.kicad_sym ../../sym-lib-table ../../fp-lib-table '$C/parity/' && cp -R ../../GhostFader.pretty '$C/parity/' &&
    cp ../../ghost-fader-looper-$b.kicad_pcb '$C/parity/ghost-fader-looper.kicad_pcb' && cp ../../ghost-fader-looper-$b.kicad_pro '$C/parity/ghost-fader-looper.kicad_pro' &&
    '$CLI' pcb drc --severity-all --schematic-parity -o '$C/drc-$b.rpt' '$C/parity/ghost-fader-looper.kicad_pcb' >/dev/null 2>&1
    grep '^\*\* Found' '$C/drc-$b.rpt'; grep -oE '^\[[a-z_]+\]' '$C/drc-$b.rpt' | sort | uniq -c
    ! grep -qE '^\[(unconnected_items|clearance|shorting_items|tracks_crossing|hole_clearance|copper_edge_clearance|net_conflict|extra_footprint|duplicate_footprints)\]' '$C/drc-$b.rpt' &&
    grep -q 'Found 0 unconnected' '$C/drc-$b.rpt'"
done
name="isolation gap"; step "$name on the control board" sh -c "'$KPY' '$T/check_gap.py' ../../ghost-fader-looper-control.kicad_pcb 106.5 108.5 right 2>/dev/null"
name="gerbers"; step "$name match the boards" python3 check_gerbers.py
name="5 V supply"; step "$name estimate" sh -c "'$KPY' power_5v.py 2>/dev/null"
name="audio simulation"; step "$name (a few minutes)" python3 sim_looper.py
[ -x "$C/venv/bin/python" ] || { python3 -m venv "$C/venv" && "$C/venv/bin/pip" -q install cadquery; }
name="3D stack"; step "$name" "$C/venv/bin/python" check_stack_3d.py
echo; if [ -n "$bad" ]; then printf "FAILED:$bad\n"; exit 1; else echo "Every check passed."; fi
