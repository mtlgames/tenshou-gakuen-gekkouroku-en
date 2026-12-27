#!/bin/sh
# Playtest start states, one per chapter and mode, on the build under test (docs/playtester-brief.md).
#   sh tools/debug/playstates.sh [ISO] [OUTDIR]
iso=${1:-build/gekkouroku_en.iso}
out=${2:-work/play/start}
mkdir -p "$out"
run() {
  python -X utf8 tools/skill.py emu.py "$iso" --out "$out/$1" --script tools/debug/warp.lua --var "SCENE='$2'" \
    --frames "$3" --state-out "$out/$1.p2s" --timeout 2400 >"$out/$1.log" 2>&1
  echo "$1 exit $?"
}
for n in 01 02 03 04 05 06 07 08 09 11 12 13 14 15 16 18; do run "ch$n" "sc_s${n}01" 4600 & done
run ch10 sc_s1002 4600 &
run ch17 sc_s1702 4600 &
run battle battle 9000 &
run shop sc_shop_s01 4600 &
run free sc_freebattle 4600 &
run help sc_help 4600 &
run extras extras 4600 &
run eye sc_eye_01 5800 &
wait
