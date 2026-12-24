# Stage 2: build MID_Wall atlas (Poly Haven CC0 scans) + MID_Glazing atlas (procedural, own work, CC0) + MID_Roof (Poly Haven CC0)
import sys, numpy as np, cv2
sys.path.insert(0, '/home/claude/agents/buildings/tools')
from atlas_layout import *
SRC = '/home/claude/agents/buildings/tex_src/'; OUT = '/home/claude/agents/buildings/tex/'
rng = np.random.default_rng(7)
def load(name, kind):
    im = cv2.imread(SRC + f'{name}_{kind}_2k.jpg', cv2.IMREAD_COLOR if kind in ('diff', 'nor_gl') else cv2.IMREAD_GRAYSCALE)
    return im
# ---------- MID_Wall ----------
alb = np.zeros((SZ, SZ, 3), np.uint8); nor = np.zeros((SZ, SZ, 3), np.uint8); orm = np.zeros((SZ, SZ, 3), np.uint8)
for key, row in WALL.items():
    name, n = WALL_SRC[key]; tile = SZ / n                       # px per repeat
    maps = {k: load(name, k) for k in ('diff', 'nor_gl', 'rough', 'ao')}
    tp = int(round(tile))
    small = {k: cv2.resize(v, (tp, tp), interpolation=cv2.INTER_AREA) for k, v in maps.items()}
    xs = np.arange(SZ, dtype=np.float32); ys = np.arange(WALL_H, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys)
    mx = (X * tp / tile) % tp; my = ((WALL_H - 1 - Y) * tp / tile) % tp   # strip bottom = texture origin
    my = (tp - 1 - my)
    R = lambda im: cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    a = R(small['diff'])
    # v2 palette (art direction: cooler greys, less beige). (saturation kept, BGR gain, offset)
    sat, gain, off = {'stone': (0.25, (1.40, 1.36, 1.31), 18),      # light cool-grey limestone panels
                      'tile': (0.30, (1.06, 1.00, 0.97), 2),        # dark cool-grey ceramic tile
                      'concrete': (0.20, (1.04, 1.00, 0.97), 0),    # cool fair-faced concrete
                      'plaster': (0.30, (1.03, 1.02, 1.00), 14)}[key]  # off-white / pale grey render
    af = a.astype(np.float32); gr = af.mean(2, keepdims=True)
    a = np.clip((gr + (af - gr) * sat) * np.array(gain) + off, 0, 255).astype(np.uint8)
    alb[row:row + WALL_H] = a; nor[row:row + WALL_H] = R(small['nor_gl'])
    orm[row:row + WALL_H, :, 2] = R(small['ao']); orm[row:row + WALL_H, :, 1] = np.clip(R(small['rough']).astype(int) * 0.9 + 20, 0, 255); orm[row:row + WALL_H, :, 0] = 0
    print('wall', key, name, 'repeat', round(STRIP_M / n, 3), 'm')
# OpenCV is BGR; glTF metallicRoughness: G = roughness, B = metallic -> metal 0. AO goes to the occlusion R channel.
orm_out = np.zeros_like(orm); orm_out[..., 2] = orm[..., 2]; orm_out[..., 1] = orm[..., 1]; orm_out[..., 0] = 0   # BGR: B=metal(0) G=rough R=AO
orm_out[..., 0] = 0; orm_out[..., 2] = orm[..., 2]
cv2.imwrite(OUT + 'MID_Wall_albedo.jpg', alb, [cv2.IMWRITE_JPEG_QUALITY, 92])
cv2.imwrite(OUT + 'MID_Wall_normal.png', nor)
cv2.imwrite(OUT + 'MID_Wall_orm.jpg', orm_out, [cv2.IMWRITE_JPEG_QUALITY, 92])
# ---------- MID_Roof ----------
d = load('gravel_concrete', 'diff'); n_ = load('gravel_concrete', 'nor_gl'); r = load('gravel_concrete', 'rough'); ao = load('gravel_concrete', 'ao')
d = np.clip(d.astype(np.float32) * 0.85 + 18, 0, 255).astype(np.uint8)     # slightly lighter, less contrast (bitumen/gravel roof read from above)
cv2.imwrite(OUT + 'MID_Roof_albedo.jpg', cv2.resize(d, (1024, 1024), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(OUT + 'MID_Roof_normal.png', cv2.resize(n_, (1024, 1024), interpolation=cv2.INTER_AREA))
o = np.zeros((1024, 1024, 3), np.uint8); o[..., 1] = cv2.resize(r, (1024, 1024)); o[..., 2] = cv2.resize(ao, (1024, 1024))
cv2.imwrite(OUT + 'MID_Roof_orm.jpg', o, [cv2.IMWRITE_JPEG_QUALITY, 90])
# ---------- MID_Glazing (procedural, painted at 2x then downsampled) ----------
S2 = 2; W2 = SZ * S2; P = PXM * S2                     # px per metre at 2x
A = np.zeros((W2, W2, 3), np.float32)                  # linear-ish RGB 0..1 (written as sRGB-ish values)
H = np.zeros((W2, W2), np.float32)                     # height for the normal map (m)
Rg = np.full((W2, W2), 0.5, np.float32); Mt = np.zeros((W2, W2), np.float32)
E = np.zeros((W2, W2, 3), np.float32)                  # night emission mask (lit rooms); the material keeps it off by day
def rect(r0, c0, r1, c1, col=None, h=None, rough=None, metal=None):
    r0, c0, r1, c1 = [int(round(v)) for v in (r0, c0, r1, c1)]
    if col is not None: A[r0:r1, c0:c1] = col
    if h is not None: H[r0:r1, c0:c1] = h
    if rough is not None: Rg[r0:r1, c0:c1] = rough
    if metal is not None: Mt[r0:r1, c0:c1] = metal
def noise(h, w, s, amp):
    z = rng.standard_normal((max(2, h // s), max(2, w // s))).astype(np.float32)
    return cv2.resize(z, (w, h), interpolation=cv2.INTER_CUBIC) * amp
ALU = np.array([0.62, 0.63, 0.64]); BRONZE = np.array([0.16, 0.14, 0.12]); DARK = np.array([0.10, 0.105, 0.11])
WARM = np.array([1.0, 0.82, 0.58]); NEUTRAL = np.array([1.0, 0.93, 0.8]); COOL = np.array([0.86, 0.93, 1.0])
def glass(r0, c0, r1, c1, kind='office', seed=0, tint=None, lit=None):
    """glass pane with sky reflection gradient + interior (blinds, ceiling, furniture silhouettes, occasional lit panel)"""
    g = np.random.default_rng(seed); r0, c0, r1, c1 = [int(round(v)) for v in (r0, c0, r1, c1)]; h, w = r1 - r0, c1 - c0
    if h <= 2 or w <= 2: return
    t = np.linspace(0, 1, h)[:, None, None]
    if kind == 'curtain': base = np.array(tint) * (1.15 - 0.35 * t) + np.array([0.05, 0.05, 0.04]) * t
    elif kind == 'shop':  base = np.array([0.20, 0.19, 0.17]) * (0.8 + 0.4 * t)
    else: base = np.array([0.10, 0.12, 0.14]) * (1.25 - 0.45 * t)
    img = np.broadcast_to(base, (h, w, 3)).copy()
    if kind in ('office', 'resi', 'shop'):
        # ceiling band (lit office ceiling seen through glass)
        cb = int(h * g.uniform(0.06, 0.14)); img[:cb] += np.array([0.09, 0.09, 0.085]) * (0.6 + 0.4 * g.random())
        if g.random() < 0.55 and kind != 'shop':     # blinds down part way
            bh = int(h * g.uniform(0.15, 0.75)); col = np.array([0.55, 0.53, 0.49]) * g.uniform(0.6, 1.0)
            sl = (np.arange(bh) % max(2, int(0.035 * P)) < max(1, int(0.012 * P)))[:, None, None]
            img[:bh] = col * (0.92 + 0.08 * ~sl) * (0.95 + 0.05 * t[:bh])
        if kind == 'resi':                            # curtains at both sides
            cw = int(w * g.uniform(0.12, 0.35)); cc = np.array([[0.75, 0.72, 0.66], [0.62, 0.6, 0.58], [0.7, 0.66, 0.6], [0.45, 0.47, 0.5]])[g.integers(4)]
            fold = (0.85 + 0.15 * np.sin(np.arange(cw) / (0.04 * P) * 6.28))[None, :, None]
            img[:, :cw] = cc * fold; img[:, w - cw:] = cc * fold[:, ::-1]
        if kind == 'shop':                            # lit shop interior: shelves, counters, warm/cool light
            tint = np.array([[1.0, 0.92, 0.78], [0.9, 0.95, 1.0], [1.0, 0.97, 0.9]])[g.integers(3)]
            img = img * 0.6 + 0.30 * tint * (0.6 + 0.4 * (1 - t))
            for k in range(g.integers(2, 5)):
                y = int(h * g.uniform(0.35, 0.85)); img[y:y + max(2, int(0.03 * P))] *= 1.5
                x0 = int(w * g.uniform(0, 0.7)); xw = int(w * g.uniform(0.1, 0.3)); y0 = int(h * g.uniform(0.45, 0.8))
                img[y0:, x0:x0 + xw] = img[y0:, x0:x0 + xw] * 0.55 + np.array([0.12, 0.11, 0.1]) * g.uniform(0.5, 1.5)
        else:
            for k in range(g.integers(0, 3)):            # furniture / partitions silhouettes in the lower half
                x0 = int(w * g.uniform(0, 0.8)); xw = int(w * g.uniform(0.05, 0.25)); y0 = int(h * g.uniform(0.55, 0.8))
                img[y0:, x0:x0 + xw] *= 0.7
            if g.random() < 0.12: img[cb:] += np.array([0.10, 0.09, 0.06])   # some rooms lit
    # ---- night emission: which rooms are lit and with what light
    pl = {'shop': 1.0, 'resi': 0.45, 'office': 0.38, 'curtain': 0.42}[kind]
    if (g.random() < pl) if lit is None else lit:
        col = [WARM, NEUTRAL, COOL][int(g.integers(3))] if kind in ('office', 'curtain') else ([WARM, NEUTRAL][int(g.integers(2))] if kind == 'resi' else [NEUTRAL, COOL, WARM][int(g.integers(3))])
        inten = g.uniform(0.55, 1.0) if kind != 'shop' else g.uniform(0.85, 1.0)
        em = np.broadcast_to(col * inten * (0.75 + 0.25 * (1 - t)), (h, w, 3)).copy()
        cbe = max(1, int(h * 0.1)); em[:cbe] *= 1.25                               # ceiling lights
        if kind == 'resi':                                                          # curtains glow softer
            em *= 0.55 + 0.45 * (img.mean(2, keepdims=True) < 0.4)
        em += noise(h, w, 18, 0.05)[..., None] * inten
        E[r0:r1, c0:c1] = np.clip(em, 0, 1)
    # reflection streak + subtle noise
    img += noise(h, w, 24, 0.012)[..., None]
    A[r0:r1, c0:c1] = np.clip(img, 0, 1); H[r0:r1, c0:c1] = -0.02
    Rg[r0:r1, c0:c1] = 0.06 if kind != 'shop' else 0.08; Mt[r0:r1, c0:c1] = 0.35 if kind == 'curtain' else 0.0
def frame_h(r, c0, c1, th, col=ALU, h=0.03, rough=0.35, metal=0.9):
    rect(r - th / 2, c0, r + th / 2, c1, col, h, rough, metal)
def frame_v(c, r0, r1, th, col=ALU, h=0.03, rough=0.35, metal=0.9):
    rect(r0, c - th / 2, r1, c + th / 2, col, h, rough, metal)
M = lambda m: m * P
# curtain wall: 3 tints, each strip = one 4 m floor (vertical 64 px/m). from strip bottom: spandrel 0..1.0, vision 1.0..3.65, slab 3.65..4.0
Mv = lambda m: m * P / 2
TINTS = {'curtain0': ((0.20, 0.27, 0.33), (0.16, 0.19, 0.21)),    # blue-grey reflective
         'curtain1': ((0.15, 0.16, 0.17), (0.11, 0.115, 0.12)),   # neutral dark grey
         'curtain2': ((0.19, 0.26, 0.25), (0.15, 0.19, 0.18))}    # green-grey low-e
for ti, (ck, (vis, spc)) in enumerate(TINTS.items()):
    r0, hp = [v * S2 for v in G[ck]]; bot = r0 + hp
    lit_set = set(np.random.default_rng(900 + ti).choice(10, 3, replace=False).tolist())      # 3 of 10 modules lit at night
    for k in range(10):
        c0 = k * M(1.6); glass(bot - Mv(3.65), c0, bot - Mv(1.0), c0 + M(1.6), 'curtain', 1000 * ti + k, tint=vis, lit=k in lit_set)
        ya, yb, xa, xb = int(round(bot - Mv(1.0))), int(round(bot)), int(round(c0)), int(round(c0 + M(1.6)))
        A[ya:yb, xa:xb] = np.array(spc) + noise(yb - ya, xb - xa, 6, 0.006)[..., None]; Rg[ya:yb, xa:xb] = 0.1; Mt[ya:yb, xa:xb] = 0.3
        rect(r0, c0, bot - Mv(3.65), c0 + M(1.6), np.array(spc) * 0.9, -0.01, 0.12, 0.3)
    for k in range(11): frame_v(min(k * M(1.6), W2 - 1), r0, bot, M(0.07))
    frame_v(0, r0, bot, M(0.07))
    for y in (1.0, 3.65): frame_h(bot - Mv(y), 0, W2, Mv(0.12))
# ribbon: 2 m, mullions every 1.6 m, frame top/bottom
r0, hp = [v * S2 for v in G['ribbon']]; bot = r0 + hp
for k in range(10): glass(r0 + M(0.06), k * M(1.6), bot - M(0.06), (k + 1) * M(1.6), 'office', 200 + k)
for k in range(11): frame_v(min(k * M(1.6), W2), r0, bot, M(0.06))
frame_h(r0 + M(0.03), 0, W2, M(0.07)); frame_h(bot - M(0.03), 0, W2, M(0.07))
# shopfront: 3 m, bays 4 m, bay 3 = entrance (double glass door)
r0, hp = [v * S2 for v in G['shop']]; bot = r0 + hp
for k in range(4):
    c0 = k * M(4.0)
    rect(bot - M(0.3), c0, bot, c0 + M(4.0), DARK * 1.4, 0.0, 0.4, 0.8)                # kick plate
    glass(bot - M(2.55), c0, bot - M(0.3), c0 + M(4.0), 'shop', 300 + k)
    glass(r0, c0, bot - M(2.6), c0 + M(4.0), 'office', 310 + k)                         # transom light
    frame_h(bot - M(2.58), c0, c0 + M(4.0), M(0.08), BRONZE if k % 2 else ALU)
    frame_v(c0 + M(0.04), r0, bot, M(0.09), BRONZE if k % 2 else ALU); frame_v(c0 + M(3.96), r0, bot, M(0.09), BRONZE if k % 2 else ALU)
    if k < 3: frame_v(c0 + M(2.0), r0, bot - M(0.3), M(0.05), BRONZE if k % 2 else ALU)
    else:
        for x in (1.1, 2.0, 2.9): frame_v(c0 + M(x), bot - M(2.58), bot, M(0.07), ALU)
        rect(bot - M(0.06), c0 + M(1.1), bot, c0 + M(2.9), ALU, 0.0, 0.4, 0.9)
        for x in (1.85, 2.15): frame_v(c0 + M(x), bot - M(1.6), bot - M(0.8), M(0.03), np.array([0.8, 0.8, 0.8]), 0.05, 0.25, 1.0)   # push bars
# punched windows: 8 cells 2x2 m, frame 6-8 cm, variants: single / centre mullion / transom / 3-pane
r0, hp = [v * S2 for v in G['punched']]
for k in range(8):
    c0 = k * M(2.0); fr = BRONZE if k in (2, 5) else (DARK * 1.6 if k == 7 else ALU)
    glass(r0, c0, r0 + hp, c0 + M(2.0), 'office', 400 + k)
    th = M(0.08)
    frame_h(r0 + th / 2, c0, c0 + M(2), th, fr); frame_h(r0 + hp - th / 2, c0, c0 + M(2), th, fr)
    frame_v(c0 + th / 2, r0, r0 + hp, th, fr); frame_v(c0 + M(2) - th / 2, r0, r0 + hp, th, fr)
    if k % 4 in (1, 3): frame_v(c0 + M(1.0), r0, r0 + hp, M(0.06), fr)
    if k % 4 in (2, 3): frame_h(r0 + M(0.55), c0, c0 + M(2), M(0.05), fr)
    if k % 4 == 0: frame_v(c0 + M(0.67), r0, r0 + hp, M(0.05), fr); frame_v(c0 + M(1.33), r0, r0 + hp, M(0.05), fr)
# residential sliding doors with curtains
r0, hp = [v * S2 for v in G['resi']]
for k in range(8):
    c0 = k * M(2.0); fr = ALU if k % 3 else np.array([0.75, 0.74, 0.70])
    glass(r0, c0, r0 + hp, c0 + M(2.0), 'resi', 500 + k)
    th = M(0.07)
    frame_h(r0 + th / 2, c0, c0 + M(2), th, fr); frame_h(r0 + hp - th / 2, c0, c0 + M(2), th, fr)
    frame_v(c0 + th / 2, r0, r0 + hp, th, fr); frame_v(c0 + M(2) - th / 2, r0, r0 + hp, th, fr)
    frame_v(c0 + M(1.0), r0, r0 + hp, M(0.08), fr)
# granite plinth (tiling): dark granite from the granite scan
gr = cv2.imread(SRC + 'granite_tile_03_diff_2k.jpg')[:, :, ::-1].astype(np.float32) / 255
grn = cv2.imread(SRC + 'granite_tile_03_nor_gl_2k.jpg')
r0, hp = [v * S2 for v in G['granite']]
gsm = cv2.resize(gr, (int(M(16 / 9)), int(M(16 / 9))), interpolation=cv2.INTER_AREA)
gsm = cv2.resize(gsm, (gsm.shape[1], gsm.shape[0] // 2), interpolation=cv2.INTER_AREA)   # strip is 64 px per metre vertically
til = np.tile(gsm, (2, 10, 1))[:hp, :W2]
A[r0:r0 + hp] = np.clip(til * 0.62 * np.array([0.95, 0.97, 1.0]), 0, 1); Rg[r0:r0 + hp] = 0.35; H[r0:r0 + hp] = 0
for x in np.arange(0, 16, 16 / 9): frame_v(M(x), r0, r0 + hp, M(0.008), np.array([0.05, 0.05, 0.05]), -0.004, 0.6, 0)
# aluminium / dark metal / louvre / frosted glass
for key, col, rough, metal in (('alu', ALU, 0.38, 0.9), ('darkmetal', DARK * 1.5, 0.45, 0.8)):
    r0, hp = [v * S2 for v in G[key]]
    A[r0:r0 + hp] = np.clip(col + noise(hp, W2, 3, 0.01)[..., None] + noise(hp, W2, 40, 0.015)[..., None], 0, 1); Rg[r0:r0 + hp] = rough; Mt[r0:r0 + hp] = metal; H[r0:r0 + hp] = 0
    for x in np.arange(0, 16.01, 1.0): frame_v(min(M(x), W2 - 2), r0, r0 + hp, M(0.01), col * 0.5, -0.003, rough, metal)
r0, hp = [v * S2 for v in G['louvre']]
yy = np.arange(hp)[:, None]; per = hp / 6; ph = (yy % per) / per
A[r0:r0 + hp] = (np.array([0.55, 0.56, 0.57]) * (0.55 + 0.45 * ph))[:, :, None].transpose(0, 2, 1) * np.ones((1, W2, 1)); H[r0:r0 + hp] = (ph * 0.03); Rg[r0:r0 + hp] = 0.45; Mt[r0:r0 + hp] = 0.7
r0, hp = [v * S2 for v in G['frosted']]
A[r0:r0 + hp] = np.clip(np.array([0.62, 0.66, 0.68]) + noise(hp, W2, 8, 0.01)[..., None], 0, 1); Rg[r0:r0 + hp] = 0.3; Mt[r0:r0 + hp] = 0; H[r0:r0 + hp] = 0
for x in np.arange(0, 16.01, 1.2): frame_v(min(M(x), W2 - 2), r0, r0 + hp, M(0.04), ALU, 0.01, 0.35, 0.9)
# downsample + normal from height
def down(x): return cv2.resize(x, (SZ, SZ), interpolation=cv2.INTER_AREA)
Ad = down(A); Hd = down(H); Rd = down(Rg); Md = down(Mt)
gy, gx = np.gradient(cv2.GaussianBlur(Hd, (0, 0), 0.7) * PXM)          # slope per metre
nx, ny = -gx * 6, gy * 6; nz = np.ones_like(nx); L = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
Nm = np.stack([(nz / L) * 0.5 + 0.5, (ny / L) * 0.5 + 0.5, (nx / L) * 0.5 + 0.5], -1)   # BGR order for cv2: B=z G=y R=x
cv2.imwrite(OUT + 'MID_Glazing_albedo.jpg', (np.clip(Ad[..., ::-1], 0, 1) ** (1 / 1.0) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
cv2.imwrite(OUT + 'MID_Glazing_normal.png', (Nm * 255).astype(np.uint8))
Ed = down(E); Ed[Hd > 0.005] = 0      # frames never glow
cv2.imwrite(OUT + 'MID_Glazing_emission.jpg', (np.clip(Ed[..., ::-1], 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
ORM = np.stack([Md, Rd, np.ones_like(Rd)], -1)                       # BGR -> R=AO(1) G=rough B=metal
cv2.imwrite(OUT + 'MID_Glazing_orm.jpg', (np.clip(ORM, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
print('done')
