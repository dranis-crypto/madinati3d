# Copies the six CC0 terrain texture sets (1024 px) into the Godot folder and writes the .import files
# (VRAM-compressed albedo/normal with mipmaps, lossless splats, glb without auto-LOD / vertex compression).
import sys, os, glob
sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
from PIL import Image

DL = ROOT + 'dl/'
SETS = {   # layer: (albedo, normal GL, source, licence)
    'grass':    ('ac_Grass004/Grass004_1K-JPG_Color.jpg', 'ac_Grass004/Grass004_1K-JPG_NormalGL.jpg', 'ambientCG Grass004', 'CC0'),
    'forest':   ('ac_Ground048/Ground048_1K-JPG_Color.jpg', 'ac_Ground048/Ground048_1K-JPG_NormalGL.jpg', 'ambientCG Ground048', 'CC0'),
    'rock':     ('ac_Rock030/Rock030_1K-JPG_Color.jpg', 'ac_Rock030/Rock030_1K-JPG_NormalGL.jpg', 'ambientCG Rock030', 'CC0'),
    'dirt':     ('ph_forest_ground_04/forest_ground_04_diff_1k.jpg', 'ph_forest_ground_04/forest_ground_04_nor_gl_1k.jpg', 'Poly Haven forest_ground_04', 'CC0'),
    'farmland': ('ph_farm_soil/farm_soil_diff_1k.jpg', 'ph_farm_soil/farm_soil_nor_gl_1k.jpg', 'Poly Haven farm_soil', 'CC0'),
    'sand':     ('ph_dense_sand/dense_sand_diff_1k.jpg', 'ph_dense_sand/dense_sand_nor_gl_1k.jpg', 'Poly Haven dense_sand', 'CC0'),
}
TEX = GAME_DIR + 'tex/'; os.makedirs(TEX, exist_ok=True)
for layer, (alb, nrm, src, lic) in SETS.items():
    for f, kind in ((alb, 'albedo'), (nrm, 'normal')):
        im = Image.open(DL + f).convert('RGB')
        if im.size != (1024, 1024): im = im.resize((1024, 1024), Image.LANCZOS)
        out = TEX + '%s_%s.jpg' % (layer, kind); im.save(out, quality=92)
        write_import(out, 'tex', RES + 'tex/%s_%s.jpg' % (layer, kind), normal=(kind == 'normal'))
for f in glob.glob(GAME_DIR + '*.glb'): write_import(f, 'glb', RES + os.path.basename(f))
for f in glob.glob(GAME_DIR + '*_splat.png'): write_import(f, 'tex', RES + os.path.basename(f), lossless=True)
# heights_2m.png is data for tools, not for the game: keep Godot from importing it
for f in glob.glob(GAME_DIR + 'heights_2m.png'):
    open(f + '.import', 'w').write('[remap]\n\nimporter="skip"\n')
open(GAME_DIR + 'CREDITS_countryside.txt', 'w').write(
    'Countryside terrain textures (all CC0 1.0, public domain):\n' + ''.join('- %s: %s (%s)\n' % (k, v[2], v[3]) for k, v in SETS.items()) +
    'ambientCG.com and polyhaven.com. Terrain meshes generated from the Madinati3D design height map.\n'
    'Countryside trees (CC0 1.0): Poly Haven models fir_sapling_medium, island_tree_01, island_tree_02, island_tree_03, tree_small_02 (polyhaven.com), rendered to tree cards; bark textures from the same models.\n')
print('textures + imports written')
