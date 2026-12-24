#!/bin/bash
# renders all tree cards one after another (one heavy job at a time)
T=/home/claude/agents/terrain/tools; D=/home/claude/agents/terrain/dl/models; A=/home/claude/assets/trees
run() { nice -n 10 python3 $T/render_cards.py "$@" 2>&1 | grep -E "^CARD|Error" ; }
run spruce_a $D/fir_sapling_medium/fir_sapling_medium_1k.gltf fir_sapling_medium_a_LOD0
run spruce_b $D/fir_sapling_medium/fir_sapling_medium_1k.gltf fir_sapling_medium_b_LOD0
run spruce_c $D/fir_sapling_medium/fir_sapling_medium_1k.gltf fir_sapling_medium_c_LOD0
run olive $D/island_tree_02/island_tree_02_1k.gltf island_tree_02_LOD0
run oak $A/island_tree_01/island_tree_01_1k.gltf island_tree_01_LOD0
run broadleaf $A/tree_small_02/tree_small_02_1k.gltf tree_small_02_LOD0
run bush $D/island_tree_03/island_tree_03_1k.gltf island_tree_03_LOD0 0.12
echo BATCH_DONE
