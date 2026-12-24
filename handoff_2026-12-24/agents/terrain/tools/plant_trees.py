# Stage 4: individual, harvestable trees from the planting data (forest, copses, stream-side, hedgerows/tree lines, orchards, olive groves).
# Every tree: id (index), position on the final terrain, yaw, scale, species, card variant, trunk collision radius/height.
# Writes <GAME_DIR>/trees/trees.bin (float32 x 8 per tree), trees.json (species table, cards, counts, columns), cards + bark textures.
import sys, json, math, os, shutil
sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
from organic import noise_std
from scipy import ndimage as nd
import shapely.geometry as sg
from PIL import Image

TD = GAME_DIR + 'trees/'; os.makedirs(TD, exist_ok=True)
CARDS = ROOT + 'out/trees/cards/'
rng = np.random.default_rng(77)
d = np.load(CACHE + 'heights.npz'); lay = np.load(CACHE + 'layout.npz'); LJ = json.load(open(CACHE + 'layout.json'))
H = d['H']; AMAX = d['AMAX']; FLAT = d['FLAT']; STREAM_D = d['STREAM_D']; PIT_D = d['PIT_D']; LAKE = d['LAKE']; POND = d['POND']
PARCEL = lay['PARCEL']; FOREST = lay['FOREST'].astype(np.float32); SAND = lay['SAND'].astype(np.float32)
Z = json.load(open(DESIGN + 'zones.json')); AREAS = {a['id']: a for a in Z['areas']}
gz, gx = np.gradient(nd.gaussian_filter(H, 1.5)); SLOPE = np.degrees(np.arctan(np.hypot(gx, gz)))

# species: card variants, target height range (m), trunk radius at the target height, loggable, fruit, narrow (x/z scale)
SPECIES = [
    dict(name='spruce', cards=['spruce_a', 'spruce_b', 'spruce_c'], h=(17, 27), trunk_r=0.30, loggable=True, wood='softwood', regrow_s=3 * 3600, narrow=1.0, bark='bark_conifer'),
    dict(name='oak', cards=['oak'], h=(11, 16), trunk_r=0.38, loggable=True, wood='hardwood', regrow_s=4 * 3600, narrow=1.0, bark='bark_broadleaf'),
    dict(name='broadleaf', cards=['broadleaf'], h=(9, 14), trunk_r=0.28, loggable=True, wood='hardwood', regrow_s=3 * 3600, narrow=1.0, bark='bark_broadleaf'),
    dict(name='cypress', cards=['spruce_a', 'spruce_b'], h=(9, 13), trunk_r=0.22, loggable=True, wood='softwood', regrow_s=3 * 3600, narrow=0.42, bark='bark_conifer'),
    dict(name='olive', cards=['olive'], h=(4.2, 6.0), trunk_r=0.30, loggable=False, fruit='olives', regrow_s=6 * 3600, narrow=1.0, bark='bark_olive'),
    dict(name='fruit', cards=['broadleaf'], h=(3.8, 5.2), trunk_r=0.14, loggable=False, fruit='fruit', regrow_s=4 * 3600, narrow=1.0, bark='bark_broadleaf'),
    dict(name='bush', cards=['bush'], h=(1.8, 3.2), trunk_r=0.0, loggable=False, regrow_s=2 * 3600, narrow=1.0, bark=None),
]
SP = {s['name']: k for k, s in enumerate(SPECIES)}
CARD_LIST = sorted({c for s in SPECIES for c in s['cards']})
META = {c: json.load(open(CARDS + c + '.json')) for c in CARD_LIST}

xs_ = X0 + np.arange(PW); zs_ = Z0 + np.arange(PH)
def at(A, x, z): return A[np.clip(np.round(z - Z0).astype(int), 0, PH - 1), np.clip(np.round(x - X0).astype(int), 0, PW - 1)]
# where trees may stand (trunk position)
road_d = nd.distance_transform_edt(~(FLAT | (AMAX > 0.6))).astype(np.float32)
water = LAKE | POND
ok = (road_d > 3.0) & ~nd.binary_dilation(water, iterations=4) & (STREAM_D > 3.0) & (SLOPE < 40) & (PIT_D < 2) & (xs_[None, :] > 1700)
for (cx, cz, r) in [(2080, -620, 45), (2140, 560, 48), (2820, -60, 40)] + [(p['pos'][0], p['pos'][1], 12) for p in Z['points']]:
    ok &= np.hypot(xs_[None, :] - cx, zs_[:, None] - cz) > r
ok[Z1 - Z0 + 1:, :] = False; ok[:, X1 - X0 + 1:] = False
trees = []                                            # (x, z, species, src)
def jitter_grid(spacing, jit):
    gx_, gz_ = np.meshgrid(np.arange(X0 + spacing / 2, X1, spacing), np.arange(Z0 + spacing / 2, Z1, spacing))
    return (gx_ + rng.uniform(-jit, jit, gx_.shape)).ravel(), (gz_ + rng.uniform(-jit, jit, gz_.shape)).ravel()

# 1. forest + copses + stream-side (density follows the layout forest weight)
x, z = jitter_grid(6.2, 2.4)
w = at(FOREST, x, z); keep = (rng.random(len(x)) < np.clip(w, 0, 1) ** 1.4) & at(ok, x, z) & (at(PARCEL, x, z) == 0)
x, z = x[keep], z[keep]
fm = Image.new('L', (PW, PH), 0)
from PIL import ImageDraw
ImageDraw.Draw(fm).polygon([(a - X0, b - Z0) for a, b in AREAS['z_forest']['poly']], fill=1); fm = np.asarray(fm, bool)
in_bf = at(fm, x, z); hh = at(H, x, z); edge = at(FOREST, x, z) < 0.8; nearstream = at(STREAM_D, x, z) < 16
u = rng.random(len(x))
spc = np.where(in_bf & ~edge, np.where(u < 0.88, SP['spruce'], np.where(u < 0.95, SP['oak'], SP['broadleaf'])),
      np.where(in_bf, np.where(u < 0.6, SP['spruce'], SP['oak']),
      np.where(nearstream, SP['broadleaf'], np.where(u < 0.55, SP['oak'], SP['broadleaf']))))
for a, b, s_ in zip(x, z, spc): trees.append((a, b, int(s_), 'forest' if at(fm, a, b) else ('stream' if at(STREAM_D, a, b) < 16 else 'copse')))
n_forest = len(trees)
# 2. hedgerows: bushes, some trees; tree lines (cypress) along tracks
hp = np.array(LJ['hedge_points'])
rd = at(road_d, hp[:, 0], hp[:, 1]); u = rng.random(len(hp))
for (a, b), r_, uu in zip(hp, rd, u):
    if not at(ok, a, b) and r_ < 3: continue
    if r_ < 14 and uu < 0.55: trees.append((a, b, SP['cypress'], 'tree_line'))
    elif uu < 0.22: trees.append((a, b, SP['oak'] if uu < 0.1 else SP['broadleaf'], 'hedgerow'))
    else: trees.append((a + rng.uniform(-1, 1), b + rng.uniform(-1, 1), SP['bush'], 'hedgerow'))
# 3. orchards and olive groves: rows along the furrow direction, inset 4 m
for p in LJ['parcels']:
    if p['use'] not in ('orchard', 'olive_grove'): continue
    poly = sg.Polygon(p['poly']).buffer(-4.0)
    if poly.is_empty: continue
    sr, sc = (8.0, 7.5) if p['use'] == 'olive_grove' else (6.5, 5.5)
    ang = math.radians(p['furrow_dir_deg'] if p['furrow_dir_deg'] is not None else 30.0)
    ca, sa = math.cos(ang), math.sin(ang); cx, cz = p['centre']
    R = math.sqrt(p['area_m2']) + 40
    for i in np.arange(-R, R, sr):
        for j in np.arange(-R, R, sc):
            a = cx + j * ca - i * sa + rng.uniform(-0.4, 0.4); b = cz + j * sa + i * ca + rng.uniform(-0.4, 0.4)
            if poly.contains(sg.Point(a, b)): trees.append((a, b, SP['olive'] if p['use'] == 'olive_grove' else SP['fruit'], p['id']))
print('trees', len(trees), 'forest/copse/stream', n_forest)

# records: x, y, z, yaw, scale, narrow, species, variant
rec = np.zeros((len(trees), 8), np.float32); info_src = []
for k, (a, b, s_, src) in enumerate(trees):
    S = SPECIES[s_]; var = int(rng.integers(len(S['cards']))); card = S['cards'][var]
    h_target = rng.uniform(*S['h']) * (0.8 if src in ('stream', 'copse') and rng.random() < 0.3 else 1.0)
    scale = h_target / META[card]['height_m']
    y = float(at(H, a, b)) - 0.15 - (0.3 if S['name'] == 'bush' else 0.0)
    rec[k] = (a, y, b, rng.uniform(0, 2 * np.pi), scale, S['narrow'], s_, var); info_src.append(src)
rec.tofile(TD + 'trees.bin')
# card textures (RGBA png, 1024 wide) + bark textures (from the same CC0 models)
for c in CARD_LIST:
    shutil.copy(CARDS + c + '.png', TD + 'card_' + c + '.png')
    write_import(TD + 'card_' + c + '.png', 'tex', RES + 'trees/card_' + c + '.png')
    t = open(TD + 'card_' + c + '.png.import').read().replace('mipmaps/limit=-1', 'mipmaps/limit=-1\nmipmaps/preserve_alpha_test_coverage=true\nmipmaps/alpha_test_threshold=0.42')
    open(TD + 'card_' + c + '.png.import', 'w').write(t)                 # leaves keep their coverage in the small mipmaps
BARK = {'bark_conifer': ROOT + 'dl/models/fir_sapling_medium/textures/fir_sapling_medium_branches_diff_1k.jpg',
        'bark_broadleaf': '/home/claude/assets/trees/tree_small_02/textures/tree_small_02_diff_1k.jpg',
        'bark_olive': ROOT + 'dl/models/island_tree_02/textures/island_tree_02_diff_1k.jpg'}
for k, f in BARK.items():
    Image.open(f).convert('RGB').resize((512, 512), Image.LANCZOS).save(TD + k + '.jpg', quality=90)
    write_import(TD + k + '.jpg', 'tex', RES + 'trees/' + k + '.jpg')
from collections import Counter
cnt = Counter(SPECIES[int(r[6])]['name'] for r in rec); src_cnt = Counter(info_src)
meta = dict(note='Countryside trees. trees.bin = float32 records [x, y, z, yaw, scale, narrow, species, variant], tree id = record index. '
                 'Height of a tree = scale * cards[variant].height_m. Loggable trees can be cut (logging job) and regrow after regrow_s.',
            columns=['x', 'y', 'z', 'yaw', 'scale', 'narrow', 'species', 'variant'], count=len(rec),
            species=[dict(s, cards=s['cards']) for s in SPECIES], cards={c: META[c] for c in CARD_LIST},
            counts_by_species=dict(cnt), counts_by_source=dict(src_cnt),
            sources='CC0: Poly Haven fir_sapling_medium, island_tree_01, island_tree_02, island_tree_03, tree_small_02 (rendered to cards with Blender)')
jdump(meta, TD + 'trees.json'); print(json.dumps(dict(cnt)), json.dumps(dict(src_cnt)))
