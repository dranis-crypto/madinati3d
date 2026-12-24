#!/bin/bash
# strip.sh video out.jpg t1 t2 ... -> one horizontal strip of stills (480 px high each), timestamps burned in
V=$1; O=$2; shift 2; D=$(mktemp -d); i=0
for t in "$@"; do ffmpeg -loglevel error -ss $t -i "$V" -frames:v 1 -vf "${CROP:+crop=$CROP,}scale=-2:480,drawtext=text='$t s':x=8:y=8:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.5" -y $D/$(printf %03d $i).png; i=$((i+1)); done
ffmpeg -loglevel error -i $D/%03d.png -vf tile=${i}x1 -frames:v 1 -q:v 3 -y "$O"; rm -rf $D
