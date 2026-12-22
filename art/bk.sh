# usage: bk.sh <job>...   job = b:<part>:<size>:<samples>  or  s:<far|mid>:<width>:<samples>  or  z:zari. Retries when the shared GPU is short of memory or Blender crashes.
cd "$(dirname "$0")"; O=${OUT:?set OUT to a work folder}
export CYCLES_CONCURRENT_STATES_FACTOR=0.2
for j in "$@"; do
  IFS=: read k p a b <<< "$j"; ok=0
  for t in 1 2 3 4 5; do
    f=bake.py; [ $k = s ] && f=skyline.py; L=$O/$p.log; A="$p $a $b $O"; [ $k = z ] && f=zari.py && A=$O/zari.glb
    blender -b --factory-startup -P $f -- $A > $L 2>&1
    if grep -q STATS $L && ! grep -qE "Insufficient Memory|Traceback|BLACK|crash.txt" $L; then ok=1; break; fi
    grep -qE "Insufficient Memory|crash.txt" $L || { grep -A8 Traceback $L | cut -c1-200; break; }
    echo "$(date +%T) $p short of memory or crashed, try $t"; sleep 40
  done
  echo "$(date +%T) $p ok=$ok $(grep STATS $L | cut -c1-190)"
done
echo ALL
