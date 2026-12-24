#!/bin/bash
# 4 close-up views (front, rear, left, right) of every vehicle for the brand-trace audit
cd /home/claude/agents/vehicles
for v in ${@:-$(ls out/*.glb | xargs -n1 basename | sed "s/.glb//")}; do
  read LEN HGT <<< $(python3 -c "import json;d=json.load(open('out/$v.stats.json'))['dims_m'];print(d['length'],d['height'])")
  a=$(python3 -c "L=$LEN;H=$HGT;d=max(2.0,H*1.4);s=L*0.3+1.4;print(f'0,{-(L/2+d)},{H*0.55},0,{-L/2},{H*0.45};0,{L/2+d},{H*0.55},0,{L/2},{H*0.45};{s},0,{H*0.55},0,0,{H*0.45};{-s},0,{H*0.55},0,0,{H*0.45}')")
  ( ulimit -v 2500000; nice -n 10 python3 -I scripts/closeup.py -- out/$v.glb previews/audit/$v "$a" >/dev/null 2>&1 ); echo "$v done"
done
