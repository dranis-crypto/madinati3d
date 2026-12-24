#!/bin/sh
# run a command niced and print its peak RSS (MB) of the whole process tree at the end (polls /proc every 0.5 s)
nice -n 10 "$@" & P=$!; PEAK=0
while kill -0 $P 2>/dev/null; do
  M=$(ps -o rss= --ppid $P -p $P 2>/dev/null | awk '{s+=$1} END {print int(s/1024)}'); [ "${M:-0}" -gt "$PEAK" ] && PEAK=$M; sleep 0.5
done; wait $P; RC=$?; echo "PEAK_TREE_MB $PEAK rc $RC"; exit $RC
