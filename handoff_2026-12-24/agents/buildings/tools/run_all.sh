#!/bin/sh
# Midtown facade pipeline v3 (against the current game tiles). Every step niced, peak memory printed (tools/peak.sh). ~35 min + renders.
T=/home/claude/agents/buildings/tools; P="sh $T/peak.sh"
$P python3 $T/s1_extract.py          # current tiles b01/b11/b21 -> per-building shells + exact face addresses (cache/buildings.pkl)
$P python3 $T/s15_snap.py            # move shell vertices that sit on the road footprint to >= 8 cm outside it (max 1.2 m)
$P python3 $T/s2_textures.py         # atlases -> tex/ (cool wall palette, 3 tower tints, 8 shopfront cells)
$P python3 $T/s25_assign.py          # neighbour-aware wall finish + tower tint -> cache/assign.json
FORCE=ALL $P python3 $T/s3_generate.py worker 0 2 & FORCE=ALL $P python3 $T/s3_generate.py worker 1 2; wait   # all LODs per building
$P python3 $T/s4_assemble.py         # LOD allocation, road/hospital checks -> out/midtown_buildings.glb + out/replaced_buildings.json
$P python3 $T/s8_tiles.py            # index-only tile copies -> out/tiles/b01|b11|b21.glb (self-verifying)
$P python3 $T/s7_collision.py        # box proxies -> out/midtown_buildings_col.glb
$P python3 $T/s9_check.py            # independent checks -> cache/check_report.json (must print ALL PASSED)
python3 $T/s6_shots.py && for i in 00 01 02 03 04 05 06 07; do $P python3 $T/s5_render.py /home/claude/agents/buildings/cache/render_cfg_v3_$i.json; done   # previews, one Blender per shot
