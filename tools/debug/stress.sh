# Shop, gear, dialogue and save screens of a game with everything at its fullest (stress.lua): bash tools/debug/stress.sh ISO OUTDIR
# OUTDIR: that of tools/debug/boxes.sh for the same ISO, run before (its states menu, eye, free). Prints the runs that failed.
cd "$(dirname "$0")/../.." || exit 1
ISO=$1 O=$2
E="python -X utf8 tools/skill.py emu.py $ISO --timeout 1800"
S="--script tools/debug/stress.lua"
emu() { local n=$1; shift; rm -rf "${O:?}/$n"; $E --out $O/$n "$@" > $O/$n.log 2>&1; }
run() { # name, state, presses, more options
  local n=$1 st=$2 r=$3; shift 3
  emu $n --state-in $O/$st.p2s $S --route-str "$r" --shot-every 30 "$@"
}
D="6 down;24 -" C="6 circle;150 -" R="6 r1;60 -" P="$D;$D;$D;$D;$D;$D;$D;$D;$D;$D;$D;$D"
at=str_s0101a_17e
[ "$ISO" = build/original.iso ] || at=$(python -X utf8 tools/debug/offset.py s0101a_17e | tr -d ' ')
( emu st_shop --state-in $O/menu.p2s $S --script tools/debug/warp.lua --var FROM_MENU=1 --var "SCENE='sc_shop_s01'" --frames 900 --shot-every 100 --state-out $O/st_shop.p2s
  run st_sell st_shop "30 -;$D;$D;$C;$C;$P;$R;$P;$R;$P;$R;$P;$R;$P" &
  run st_buy st_shop "30 -;$D;$C;$C;$D;$D;$D;$C;$R;$C;6 start;150 -" &
  run st_trade st_shop "30 -;$D;$D;$D;$C;$P;$C;$C" &
  run st_equip st_shop "30 -;$C;$C;$P;$C;$R;$P;$R;$P" &
  wait ) &
run st_gear free "30 -;$C;$D;$D;$C;$C;$P;$R;$P;$R;$P" &
emu st_name --state-in $O/menu.p2s $S --script tools/debug/warp.lua --var FROM_MENU=1 --var "SCENE='$at'" --frames 1500 --shot-every 60 &
run st_save eye "20 -;6 up;40 -;6 circle;400 -;6 circle;200 -;6 up;40 -;6 circle;240 -;6 up;40 -;6 circle;240 -;6 up;40 -;6 circle;300 -" &
wait
grep -L '^exit 0' $O/st_*.log