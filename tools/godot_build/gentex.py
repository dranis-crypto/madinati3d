"""Seamless PBR-style textures (albedo + normal + roughness) generated from periodic noise.
Every texture tiles in both directions; sizes in metres are noted so the game can scale UVs to real size."""
import numpy as np, cv2, os
OUT = '/home/claude/godot/game/tex/'; os.makedirs(OUT, exist_ok=True)
N = 1024
rng = np.random.default_rng(7)

def pnoise(n=N, beta=2.0, seed=None):
    """periodic fractal noise via spectral synthesis (power ~ 1/f^beta), range 0..1"""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2
    f[0, 0] = 1
    spec = (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n))) / f ** (beta / 2)
    spec[0, 0] = 0
    x = np.real(np.fft.ifft2(spec)); x -= x.min(); x /= x.max(); return x.astype(np.float32)

def aniso(n=N, sx=1, sy=30, seed=None):
    """periodic streaks: noise stretched along Y (vertical grime runs)"""
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(n)[:, None]; fx = np.fft.fftfreq(n)[None, :]
    f = (fx * sx) ** 2 + (fy * sy) ** 2; f[0, 0] = 1
    spec = (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n))) / f ** .9; spec[0, 0] = 0
    x = np.real(np.fft.ifft2(spec)); x -= x.min(); x /= x.max(); return x.astype(np.float32)

def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h); l = np.sqrt(dx * dx + dy * dy + 1)
    n = np.stack([(-dx / l + 1) / 2, (dy / l + 1) / 2, (nz / l + 1) / 2], -1)  # OpenGL convention (Godot)
    return (n * 255).astype(np.uint8)

def save(name, alb, h, rough, nstr=4.0):
    a = np.clip(alb * 255, 0, 255).astype(np.uint8)
    cv2.imwrite(OUT + name + '_albedo.png', cv2.cvtColor(a, cv2.COLOR_RGB2BGR))
    cv2.imwrite(OUT + name + '_normal.png', cv2.cvtColor(normal_from_height(h, nstr), cv2.COLOR_RGB2BGR))
    rough = np.broadcast_to(np.asarray(rough, np.float32), alb.shape[:2]); cv2.imwrite(OUT + name + '_rough.png', np.clip(rough * 255, 0, 255).astype(np.uint8))
    print(name)

def col(hexs): return np.array([int(hexs[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def tint(base, v, amt): return base[None, None, :] * (1 + (v[..., None] - .5) * amt)

def blocks(w_cells, h_cells, offset=.5, joint=3, seed=0):
    """ashlar/brick layout mask (1 inside a block, 0 in joints) + per-block random id, periodic"""
    r = np.random.default_rng(seed); m = np.zeros((N, N), np.float32); ids = np.zeros((N, N), np.float32)
    bh = N // h_cells; bw = N // w_cells
    for j in range(h_cells):
        off = int(bw * offset) if j % 2 else 0
        for i in range(w_cells + 1):
            x0 = i * bw + off; v = r.random()
            xs = np.arange(x0 + joint, x0 + bw - joint) % N
            m[j * bh + joint:(j + 1) * bh - joint][:, xs] = 1; ids[j * bh:(j + 1) * bh][:, np.arange(x0, x0 + bw) % N] = v
    return cv2.GaussianBlur(m, (0, 0), 1.0), ids

# 1) limestone ashlar facade: 2.2 m x 2.16 m per tile (blocks 1.1 x 0.36)
m, ids = blocks(2, 6, .5, 3, 1)
n1 = pnoise(beta=2.2, seed=1); n2 = pnoise(beta=1.2, seed=2); st = aniso(seed=3)
v = .5 + (ids - .5) * .35 + (n1 - .5) * .5 + (n2 - .5) * .25
alb = tint(col('#e6dece'), v, .14)
dirt = np.clip((st - .55) * 2.2, 0, 1) * .22 + np.clip((n1 - .6) * 2, 0, 1) * .08
alb = alb * (1 - dirt[..., None]) + col('#7d7466')[None, None] * dirt[..., None]
alb = alb * (.82 + .18 * m[..., None])
save('stone', alb, m * .8 + n2 * .25, .78 - .1 * m + n1 * .1, 6)
# 2) carved stone (mouldings, balconies): smooth, no joints, 1.5 m tile
n = pnoise(beta=2.4, seed=4); g = aniso(seed=5)
alb = tint(col('#ebe4d4'), .5 + (n - .5) * .7, .12); d = np.clip((g - .55) * 2, 0, 1) * .18
alb = alb * (1 - d[..., None]) + col('#8a8172')[None, None] * d[..., None]
save('ornament', alb, pnoise(beta=1.5, seed=6) * .5, .7 + n * .1, 3)
# 3) plaster (side walls): 3 m tile
n = pnoise(beta=1.8, seed=7); f = pnoise(beta=.8, seed=8)
alb = tint(col('#dcd3c3'), .5 + (n - .5) * .8 + (f - .5) * .2, .16)
save('plaster', alb, f * .6 + n * .3, .9, 4)
# 4) painted wood (blue persiennes), 1 m tile, paint wear shows grey wood
n = pnoise(beta=2.0, seed=9); grain = aniso(N, 1, 60, seed=10); wear = np.clip((pnoise(beta=1.4, seed=11) - .72) * 4, 0, 1)
alb = tint(col('#2f6fa8'), .5 + (grain - .5) * .4 + (n - .5) * .3, .18)
alb = alb * (1 - wear[..., None]) + col('#a9a294')[None, None] * wear[..., None]
save('paint_blue', alb, grain * .4 + wear * .3, .5 + wear * .3, 2)
# 5) cast iron (painted dark blue-grey), 1 m
n = pnoise(beta=1.6, seed=12)
save('iron', tint(col('#233f5c'), n, .25), n * .3, .45 + n * .15, 2)
# 6) white painted frames
n = pnoise(beta=1.6, seed=13)
save('paint_white', tint(col('#ece9e1'), n, .08), n * .2, .45, 1)
# 7) slate roof: 0.22 x 0.12 m slates, 1.76 m x 1.44 m tile
m, ids = blocks(8, 12, .5, 3, 14); n = pnoise(beta=1.8, seed=15)
alb = tint(col('#8e959b'), .5 + (ids - .5) * .5 + (n - .5) * .3, .2) * (.7 + .3 * m[..., None])
save('slate', alb, m + n * .2, .55, 6)
# 8) terracotta roof tiles: 0.3 x 0.18 m
m, ids = blocks(6, 10, .5, 4, 16); n = pnoise(beta=1.8, seed=17)
alb = tint(col('#b4623c'), .5 + (ids - .5) * .5 + (n - .5) * .4, .25) * (.65 + .35 * m[..., None])
save('roof_tile', alb, m + n * .2, .8, 6)
# 9) asphalt: 4 m tile, aggregate speckle, patches, cracks
n = pnoise(beta=2.0, seed=18); sp = rng.random((N, N)).astype(np.float32); sp = cv2.GaussianBlur(sp, (0, 0), .7)
patch = (pnoise(beta=2.6, seed=19) > .62).astype(np.float32); patch = cv2.GaussianBlur(patch, (0, 0), 2)
v = .5 + (n - .5) * .5 + (sp - .5) * .9
alb = tint(col('#3b3c3e'), v, .5) * (1 - .18 * patch[..., None])
crack = np.zeros((N, N), np.float32)
for k in range(9):
    p = rng.random(2) * N; a = rng.random() * 6.28
    for s in range(260):
        a += rng.normal() * .25; p = (p + [np.cos(a) * 2, np.sin(a) * 2]) % N
        cv2.circle(crack, (int(p[0]), int(p[1])), 1, 1, -1)
alb = alb * (1 - .55 * crack[..., None])
save('asphalt', alb, sp * .6 + n * .3 - crack * .5, .88 - .1 * patch, 5)
# 10) pavement: 0.4 m grey concrete tiles (as on Algiers sidewalks), 1.6 m tile
m, ids = blocks(4, 4, 0, 4, 20); n = pnoise(beta=1.8, seed=21); sp = cv2.GaussianBlur(rng.random((N, N)).astype(np.float32), (0, 0), .8)
alb = tint(col('#b5b0a6'), .5 + (ids - .5) * .35 + (n - .5) * .4 + (sp - .5) * .35, .22) * (.75 + .25 * m[..., None])
save('pavement', alb, m * .7 + sp * .2, .85, 5)
# 11) kerb / granite
n = pnoise(beta=1.4, seed=22); sp = cv2.GaussianBlur(rng.random((N, N)).astype(np.float32), (0, 0), .6)
save('kerb', tint(col('#c8c3b8'), .5 + (n - .5) * .4 + (sp - .5) * .6, .25), sp * .4, .8, 3)
# 12) rolling shutter (steel slats 8 cm)
y = np.arange(N)[:, None] % (N // 16) / (N // 16); h = np.repeat(np.clip(np.sin(y * np.pi), 0, 1), N, 1).astype(np.float32)
n = pnoise(beta=1.5, seed=23); rust = np.clip((pnoise(beta=2, seed=24) - .7) * 3, 0, 1)
alb = tint(col('#7a8086'), .5 + (h - .5) * .4 + (n - .5) * .3, .3) * (1 - rust[..., None] * .4) + col('#7a4a2a')[None, None] * rust[..., None] * .4
save('rollshutter', alb, h, .5 + rust * .3, 4)
# 13) leaves (ficus canopy) with alpha
leaf = np.zeros((N, N, 4), np.float32); base = col('#35592a')
for k in range(2600):
    cx, cy = rng.random(2) * N; a = rng.random() * 180; s = rng.uniform(14, 26)
    c = base * rng.uniform(.6, 1.35); cv2.ellipse(leaf, (int(cx), int(cy)), (int(s), int(s * .45)), a, 0, 360, (*c.tolist(), 1), -1)
a8 = np.clip(leaf * 255, 0, 255).astype(np.uint8)
cv2.imwrite(OUT + 'leaves_albedo.png', cv2.cvtColor(a8, cv2.COLOR_RGBA2BGRA)); print('leaves')
# 14) bark
g = aniso(N, 1, 25, seed=25); n = pnoise(beta=1.8, seed=26)
save('bark', tint(col('#5a4a3a'), .5 + (g - .5) * .8 + (n - .5) * .3, .4), g, .9, 5)
# 15) cast-iron railing card (RGBA): one 0.44 m period, 0.92 m high; balusters every 0.11 m, scroll rings, mid rail
W_, H_ = 256, 536; ppm = W_ / .44
im = np.zeros((H_, W_, 4), np.uint8); c = (40, 62, 90, 255)
def zpx(zm): return int(H_ - zm * ppm)
for k in range(4):
    x = int((k * .11 + .055) * ppm); cv2.line(im, (x, 0), (x, H_), c, 5, cv2.LINE_AA)
for zm, t in ((.0, 10), (.62, 6), (.9, 8)):
    cv2.line(im, (0, zpx(zm)), (W_, zpx(zm)), c, t, cv2.LINE_AA)
cx = int(.22 * ppm)
cv2.circle(im, (cx, zpx(.54)), int(.1 * ppm), c, 5, cv2.LINE_AA); cv2.circle(im, (cx, zpx(.27)), int(.07 * ppm), c, 5, cv2.LINE_AA)
for sx in (0, W_):
    cv2.ellipse(im, (sx, zpx(.54)), (int(.1 * ppm), int(.1 * ppm)), 0, 0, 360, c, 4, cv2.LINE_AA)
cv2.imwrite(OUT + 'railcard_albedo.png', cv2.cvtColor(im, cv2.COLOR_RGBA2BGRA)); print('railcard')
# 16) cloth: black denim (twill), white cotton shirt, leather, felt
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
tw = (np.sin((xx + yy) * 2 * np.pi / 8) * .5 + .5)                # diagonal twill ribs
n = pnoise(beta=2.2, seed=40); f = pnoise(beta=.9, seed=41)
alb = tint(col('#2a2b30'), .5 + (n - .5) * .35 + (f - .5) * .15, .3)
save('denim', alb, n * .5 + f * .2, .9, 2)
w1 = np.sin(xx * 2 * np.pi / 6) * .5 + .5; w2 = np.sin(yy * 2 * np.pi / 6) * .5 + .5
n = pnoise(beta=2.6, seed=42)
alb = tint(col('#f2f1ee'), .5 + (n - .5) * .35, .1)
save('cotton', alb, n * .7, .85, 2)
n = pnoise(beta=1.6, seed=43); cr = pnoise(beta=.7, seed=44)
save('leather', tint(col('#141416'), .5 + (n - .5) * .5, .6), cr * .4 + n * .3, .35 + cr * .2, 3)
n = pnoise(beta=1.0, seed=45)
save('felt', tint(col('#16161a'), .5 + (n - .5) * .6, .5), n * .5, .95, 2)
