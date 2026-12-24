#!/bin/bash
# run a command under nice 10 and print its peak RSS (MB) at the end
nice -n 10 "$@" &
P=$!; PEAK=0
while kill -0 $P 2>/dev/null; do R=$(ps -o rss= --ppid $P -p $P 2>/dev/null | awk '{s+=$1} END {print s+0}'); [ "$R" -gt "$PEAK" ] && PEAK=$R; sleep 0.5; done
wait $P; E=$?; echo "peak RSS $((PEAK/1024)) MB, exit $E"; exit $E
