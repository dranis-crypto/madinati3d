#!/bin/sh
# Docklands NE buildings: full pipeline (one heavy job at a time, niced, peak memory printed)
T=/home/claude/agents/buildings/docklands/tools; P="sh /home/claude/agents/buildings/tools/peak.sh"; cd /home/claude/agents/buildings/docklands
$P python3 $T/d0_site.py          # road footprint (latest *_footprint.wkb), overhead decks from docklands_roads.glb, corrected terrain
$P python3 $T/d1_blocks.py        # buildable blocks
$P python3 $T/d1b_hmap.py   # terrain height grid (cache/hmap.npy)
$P python3 $T/d2_plan.py          # land use + footprints -> cache/plan.json
$P python3 $T/d3_textures.py      # DOK_Industrial atlas
$P python3 $T/d4_generate.py      # all buildings except the factory
$P python3 $T/d4b_factory.py      # the factory + out/factory_interaction_points.json
$P python3 $T/d5_assemble.py      # glb + collision + checks
