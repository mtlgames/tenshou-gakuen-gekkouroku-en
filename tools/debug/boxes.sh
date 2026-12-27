# Every box of docs/boxes.tsv in the marker build (tools/marker.py): bash tools/debug/boxes.sh   (~15 min, 8 emulators)
# Shots go to work/qa/boxes/<run>/f<frame>.png, the paths docs/boxes.tsv names. Prints the runs that failed.
# The same screens of another build (its text must be script/ as it is now): bash tools/debug/boxes.sh ISO OUTDIR
cd "$(dirname "$0")/../.." || exit 1
O=${2:-work/qa/boxes}; mkdir -p $O
M=--marker; [ -n "$1" ] && M=
E="python -X utf8 tools/skill.py emu.py ${1:-build/marker.iso} --timeout 1800"
WARP="--script tools/debug/warp.lua"
emu() { local n=$1; shift; rm -rf "${O:?}/$n"; $E --out $O/$n "$@" > $O/$n.log 2>&1; }
run() { # name, state it starts from, scene, frames, frames between shots, presses, more options
  local n=$1 st=$2 sc=$3 f=$4 ev=$5 af=$6; shift 6
  emu $n --state-in $O/$st.p2s $WARP --var FROM_MENU=1 --var "SCENE='$sc'" --var "AFTER='$af'" --frames $f --shot-every $ev --state-out $O/$n.p2s "$@"
}
at() {  # scene of an offset in the original script; build/original.iso (the identity build) holds that script itself
  [ "$ISO" = build/original.iso ] && echo "str_$1" || python -X utf8 tools/debug/offset.py $M $1 | tr -d ' '
}
ISO=$1

emu menu $WARP --var "SCENE='titlemenu'" --frames 2900 --shot-every 100 --state-out $O/menu.p2s
( run b0502 menu $(at s0505_170) 4000 60 '600 circle*16/100'
  emu win --state-in $O/b0502.p2s --script tools/debug/battle.lua --var MODE=11 --frames 1900 --shot-every 30 &
  emu lose --state-in $O/b0502.p2s --script tools/debug/battle.lua --var MODE=12 --frames 500 --shot-every 50 &
  wait ) &
( run battle menu $(at s0104_28c1) 3600 60 '300 circle*16/100 100 circle 100 down 40 circle 200'
  run bt battle titlemenu 2200 60 '20 circle*7/100 60 down*3/30 circle 160 circle 100 circle 100 circle 100 circle 60'
  emu msg --state-in $O/bt.p2s --script tools/debug/battle.lua --frames 350 --shot-every 15 &
  run item bt titlemenu 600 60 'cross 60 cross 60 down 20 down 20 down 20 circle 100 circle 60' &
  run turn bt titlemenu 500 30 'cross 60 cross 60 down*5/20 circle 150' &
  run skill bt titlemenu 600 60 'cross 60 cross 60 circle 60 cross 60 down 20 down 20 circle 100 circle 60' &
  wait ) &
( run eye menu sc_eye_01 2600 60 '600 circle 200 circle 200 up circle 300 circle 200'
  run sv eye titlemenu 1600 60 '20 up 40 circle 400 circle 200 circle 200 circle 100 up 40 circle 300'
  run sv3 eye titlemenu 2600 60 '20 up 40 circle 400 circle 200 up 40 circle 240 up 40 circle 240 up 40 circle 240 up 40 circle 300 circle 200' ) &
( run name menu $(at s0102_a50) 1800 60 '300 circle 100'
  run nm name titlemenu 900 30 '20 square 20 cross*10/16 60 start 100 circle 60 down 30 circle 60 up*2/30 circle 60 up 30 circle 60' ) &
( run free menu sc_freebattle 1800 40 '200 circle 200 circle 200'
  run sq1 free titlemenu 700 30 '30 circle 60 circle 100 circle 100 triangle 60 start 100' &
  run sq2 free titlemenu 700 30 '30 circle 60 down 20 circle 150 right 60 down 60 circle 100' &
  run sq3 free titlemenu 700 30 '30 circle 60 down 20 down 20 circle 150 circle 100 down 60 circle 100' &
  run sq4 free titlemenu 700 30 '30 circle 60 down*3/20 circle 150 circle 100 down 60' &
  run likes free titlemenu 500 30 '30 circle 60 circle 100 circle 100' --script tools/debug/boxes.lua --var PANEL=32 &
  wait ) &
run end menu $(at s0119_ac2) 1800 60 '300 circle 200' &
run gg menu sc_mini_gg 3000 60 '600 circle 200 circle 200 circle*8/150' &
run shop menu sc_shop_s01 2800 60 '600 down circle 200 circle 200 circle 200' &
run config menu titlemenu 700 60 '20 down down circle 300' &
run place menu $(at mini_gg_117) 1500 60 '500' --script tools/debug/boxes.lua --var KIND=5 &
run address menu $(at s0101a_17e) 1500 60 '600' &
( emu extras $WARP --var "SCENE='extras'" --var "AFTER='300'" --frames 3700 --shot-every 60 --state-out $O/extras.p2s
  D="8 down;30 -" C="8 circle;120 -"
  go() { emu $1 --state-in $O/extras.p2s --route-str "30 -;$2" --shot-every 40 & }
  go album "$C;$C;$C;$C"
  go person "$D;$C;$C;$C;$C"
  go term "$D;$D;$C;$C;$C;$C"
  go bgm "$D;$D;$D;$C;$C;$C"
  go prizes "$D;$D;$D;$D;$D;$C;$D;$C;$D;$C;$C;$D"
  emu lock1 --state-in $O/extras.p2s --script tools/debug/boxes.lua --var "HIDE='gg'" --var "PRESSES='down down down down down circle down circle down circle circle down right'" --frames 1300 --shot-every 40 &
  wait ) &
wait
grep -L '^exit 0' $O/*.log
