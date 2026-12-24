#!/bin/sh
# Full Midtown facade pipeline (run from anywhere; heavy steps are niced). ~25 min on 2 cores + ~20 min renders.
T=/home/claude/agents/buildings/tools
nice -n 10 python3 $T/s1_extract.py                       # tiles -> per-building meshes (cache/buildings.pkl)
nice -n 10 python3 $T/s2_textures.py                      # atlases -> tex/
FORCE=ALL nice -n 10 python3 $T/s3_generate.py worker 0 2 & FORCE=ALL nice -n 10 python3 $T/s3_generate.py worker 1 2; wait   # all LODs per building
nice -n 10 python3 $T/s4_assemble.py                      # LOD allocation, out/midtown_buildings.glb + out/replaced_buildings.json
python3 $T/s6_shots.py                                    # cameras -> cache/render_cfg.json (then split + s5_render.py)
