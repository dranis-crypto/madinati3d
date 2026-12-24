# In-game map layer for the countryside: top-down, same style and pixel grid as game/world/tokyo/map2.png
# (dark base, muted colours, 1.5 m/px). No roads (the map baker draws them), no labels.
# Writes out/map_countryside.png (RGBA, transparent west of x 1690) + out/map_countryside.json.
import sys, json
sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
import weights
from PIL import Image
from scipy import ndimage as nd

M2 = json.load(open(CITY + 'map2.json')); MX0, MY1, MPP = float(M2['x0']), float(M2['y1']), float(M2['mpp'])
P0 = int(np.floor((X0 - MX0) / MPP)); P1 = int(np.ceil((X1 - MX0) / MPP))
Q0 = int(np.floor((MY1 + Z0) / MPP)); Q1 = int(np.ceil((MY1 + Z1) / MPP))
w, h = P1 - P0, Q1 - Q0
px = MX0 + (np.arange(P0, P1) + 0.5) * MPP; pz = (np.arange(Q0, Q1) + 0.5) * MPP - MY1     # pixel centres (world)
FX, FZ = np.meshgrid(px, pz)
d = np.load(CACHE + 'heights.npz'); lay = np.load(CACHE + 'layout.npz')
W, AUX = weights.compute(d, lay)
ROADMASK = d['FLAT'] | (d['AMAX'] > 0.08)                             # road strips and their banks: the map baker draws roads
_, (RI, RJ) = nd.distance_transform_edt(ROADMASK, return_indices=True)
def S(A, order=1, fill=True):
    if fill and A.shape == ROADMASK.shape: A = A[RI, RJ]
    fi, fj = FZ - Z0, FX - X0
    if order == 0: return A[np.clip(np.round(fi).astype(int), 0, PH - 1), np.clip(np.round(fj).astype(int), 0, PW - 1)]
    return bilinear(A.astype(np.float32), fi, fj)
C = {'grass': (35, 43, 34), 'forest': (21, 41, 27), 'rock': (62, 62, 64), 'dirt': (50, 44, 35), 'soil': (60, 51, 34), 'sand': (76, 67, 48)}
col = np.zeros((h, w, 3), np.float32)
special = S(W['special']); farm = S(AUX['FARM']); sand = S(AUX['SAND'])
fs = farm / np.maximum(farm + sand, 1e-6)
for k in ('grass', 'forest', 'rock', 'dirt'): col += S(W[k])[..., None] * np.array(C[k], np.float32)
col += (special * fs)[..., None] * np.array(C['soil'], np.float32) + (special * (1 - fs))[..., None] * np.array(C['sand'], np.float32)
# field types: harvest fields slightly greener, groves/orchards dotted (trees)
PARCEL = S(lay['PARCEL'], 0)
col[PARCEL == 2] = col[PARCEL == 2] * 0.55 + np.array([56, 56, 33], np.float32) * 0.45
grove = np.isin(PARCEL, [3, 4])
dots = ((np.arange(h)[:, None] % 4) < 2) & ((np.arange(w)[None, :] % 4) < 2)
col[grove] = np.array([38, 47, 32], np.float32); col[grove & dots] = np.array([26, 40, 27], np.float32)
# outline of the working fields (1 px darker) for readability
work = np.isin(PARCEL, [1, 2, 3, 4]); edge = work & ~nd.binary_erosion(work)
col[edge] *= 0.72
# subtle relief shading
Hm = S(d['H'], fill=False); gz, gx = np.gradient(Hm, MPP)
sl = np.pi / 2 - np.arctan(np.hypot(gx, gz)); asp = np.arctan2(-gx, gz); a, z_ = np.radians(315), np.radians(45)
hs = np.clip(np.sin(z_) * np.sin(sl) + np.cos(z_) * np.cos(sl) * np.cos(a - asp), 0, 1)
col *= (0.80 + 0.30 * hs)[..., None]
# water (same blue as the city map)
water = S((d['LAKE'] | d['POND']).astype(np.float32)) > 0.5
water |= S(d['STREAM_D']) < 1.8
col[water] = np.array([16, 35, 58], np.float32)
# roads and tracks on top (same colours/widths as the map baker in map2.png); corrected profiles incl. the proposed farm tracks + pit ramp,
# without the old straight c_dirt_farm0..5
from PIL import ImageDraw
FE = json.load(open(CACHE + 'features.json'))
SS = 4                                                                # supersampling
ov = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
STY = {'dirt': [((70, 66, 52, 255), 2.6)], 'desert_track': [((98, 84, 60, 255), 1.8)], 'mountain_road': [((22, 22, 24, 255), 3.2), ((150, 144, 130, 255), 1.8)],
       'rural_paved': [((22, 22, 24, 255), 3.4), ((112, 116, 122, 255), 2.0)], 'ramp': [((225, 180, 84, 255), 1.6)],
       'expressway': [((225, 180, 84, 255), 6.5), ((14, 18, 28, 255), 3.5)]}
ORDER = ['dirt', 'desert_track', 'mountain_road', 'rural_paved', 'ramp', 'expressway']
def topx(P): return [((x - MX0) / MPP - P0) * SS for x in P[:, 0]], [((MY1 + z) / MPP - Q0) * SS for z in P[:, 1]]
for layer in range(2):
    for cls in ORDER:
        for r in FE['roads']:
            if r['cls'] != cls or r['id'].startswith('c_dirt_farm') or layer >= len(STY[cls]): continue
            P = np.array(r['pts']); X_, Y_ = topx(P); col_, wd = STY[cls][layer]
            dr.line(list(zip(X_, Y_)), fill=col_, width=max(1, int(round(wd * SS))), joint='curve')
ov = ov.resize((w, h), Image.LANCZOS); ova = np.asarray(ov).astype(np.float32) / 255
col = col * (1 - ova[..., 3:4]) + ova[..., :3] * 255 * ova[..., 3:4]
alpha = np.where(FX >= X0, 255, 0).astype(np.uint8)
img = np.dstack([np.clip(col, 0, 255).astype(np.uint8), alpha])
Image.fromarray(img, 'RGBA').save(OUT + 'map_countryside.png')
info = dict(file='map_countryside.png', mpp=MPP, size_px=[w, h],
            map2_offset_px=[P0, Q0], note='paste at pixel (map2_offset_px) of world/tokyo/map2.png (same grid: px = (x - x0) / mpp, py = (y1 + z) / mpp); '
            'alpha 0 west of x 1690. Roads and tracks ARE drawn (corrected profiles, curved farm tracks, pit ramp; not c_dirt_farm0..5); no labels. Colours: soil ochre, harvest fields green-ochre, groves dotted, forest dark green, rock grey, sand beige, water blue.',
            world=dict(x_left=MX0 + P0 * MPP, x_right=MX0 + P1 * MPP, z_top=Q0 * MPP - MY1, z_bottom=Q1 * MPP - MY1),
            map2=dict(x0=MX0, y1=MY1, mpp=MPP))
jdump(info, OUT + 'map_countryside.json'); print(info)
