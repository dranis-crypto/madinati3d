# D3: DOK_Industrial atlas (procedural, own work, CC0): albedo (sRGB), normal (OpenGL +Y), ORM (R=AO, G=roughness, B=metal).
# Colours are the technical artist's proposal in the Docklands family "concrete / metal cladding" (cool, sober); art-director sign-off pending.
import sys, numpy as np, cv2
sys.path.insert(0, '/home/claude/agents/buildings/docklands/tools')
from dok_layout import *
OUT = '/home/claude/agents/buildings/docklands/tex/'
import os; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(31)
A = np.zeros((DH, DW, 3), np.float32); Hh = np.zeros((DH, DW), np.float32); R = np.full((DH, DW), 0.6, np.float32); Mt = np.zeros((DH, DW), np.float32); AO = np.ones((DH, DW), np.float32)
def noise(h, w, s, amp):
    z = rng.standard_normal((max(2, h // s), max(2, w // s))).astype(np.float32)
    return cv2.resize(z, (w, h), interpolation=cv2.INTER_CUBIC) * amp
def rows(key): r, h = K[key]; return slice(r, r + h)
U = np.arange(DW) / PXM                                     # metres along u
# ---- vertical trapezoidal cladding: rib pitch 0.25 m (32 px), crest 6 cm, web 4 cm
def trapezoid(u, pitch=0.25):
    f = (u % pitch) / pitch; crest = 0.24; web = 0.16
    return np.where(f < crest, 1.0, np.where(f < crest + web, 1 - (f - crest) / web, np.where(f < 1 - web, 0.0, (f - (1 - web)) / web)))
CLAD = {'clad0': ((0.60, 0.62, 0.64), 0.30, 0.42), 'clad1': ((0.20, 0.22, 0.25), 0.25, 0.48),
        'clad2': ((0.80, 0.81, 0.80), 0.15, 0.45), 'clad3': ((0.28, 0.37, 0.47), 0.25, 0.46)}
for key, (col, met, rough) in CLAD.items():
    s = rows(key); h = K[key][1]; prof = trapezoid(U)[None, :]
    shade = 0.92 + 0.08 * prof                                # crests catch more light
    v = np.linspace(1, 0, h)[:, None]                         # 1 = top, 0 = bottom
    dirt = 1 - 0.10 * np.clip(1 - v * 4, 0, 1)                # slight dirt at the bottom 1 m
    streak = 1 + noise(h, DW, 6, 0.015)
    A[s] = np.array(col)[None, None, :] * (shade * dirt * streak)[..., None]
    Hh[s] = prof * 0.035; R[s] = rough + noise(h, DW, 8, 0.03); Mt[s] = met
    for x in np.arange(0, 16, 1.0) * PXM: pass                # (no visible sheet laps: sheets are 1 m wide but laps follow the ribs)
# ---- sandwich panels (horizontal joints every 1 m, micro-rib), off-white grey
s = rows('sandwich'); h = K['sandwich'][1]; vv = np.linspace(4, 0, h)[:, None]
micro = 0.5 + 0.5 * np.cos((vv % 1.0) * 2 * np.pi * 8)
joint = ((vv % 1.0) < 0.012) | ((vv % 1.0) > 0.988)
A[s] = np.array([0.74, 0.76, 0.77])[None, None] * (0.97 + 0.03 * micro)[..., None] * np.where(joint, 0.55, 1.0)[..., None] + noise(h, DW, 10, 0.01)[..., None]
Hh[s] = micro * 0.004 - joint * 0.01; R[s] = 0.55; Mt[s] = 0.10
# ---- door row (3 m tall at 128 px/m)
s0, hd = K['doors']; P = PXM
def rect(u0, u1, v0, v1, col=None, h=None, rough=None, met=None):
    """u in metres, v in metres from the row bottom (0..3)"""
    c0, c1 = int(round(u0 * P)), int(round(u1 * P)); r0, r1 = int(round(s0 + hd - v1 * P)), int(round(s0 + hd - v0 * P))
    if col is not None: A[r0:r1, c0:c1] = col
    if h is not None: Hh[r0:r1, c0:c1] = h
    if rough is not None: R[r0:r1, c0:c1] = rough
    if met is not None: Mt[r0:r1, c0:c1] = met
    return slice(r0, r1), slice(c0, c1)
# dock door 0-4 m: black foam shelter frame (0.5 m sides, 0.6 m top) + yellow guide stripes, sectional door 3 x 2.4 inside
rect(0, 4, 0, 3, (0.05, 0.05, 0.055), 0.04, 0.85, 0.0)
for x in (0.42, 3.5): rect(x, x + 0.08, 0.2, 2.4, (0.85, 0.68, 0.10), 0.045, 0.6, 0.0)
rr, cc = rect(0.5, 3.5, 0.0, 2.4, (0.72, 0.74, 0.75), 0.0, 0.4, 0.5)
vv = np.linspace(2.4, 0, rr.stop - rr.start)[:, None]
A[rr, cc] *= np.where((vv % 0.6) < 0.025, 0.6, 1.0)[..., None]; Hh[rr, cc] -= ((vv % 0.6) < 0.025) * 0.01
rect(0.9, 3.1, 1.55, 1.85, (0.12, 0.14, 0.16), -0.005, 0.1, 0.0)                     # window row in the door
rect(0.5, 3.5, 0.0, 0.08, (0.04, 0.04, 0.04), 0.0, 0.9, 0.0)                         # bottom seal
# roller shutter 4-8 m: galvanised slats (75 mm) + guides + hood
rr, cc = rect(4.15, 7.85, 0.0, 2.75, (0.62, 0.64, 0.65), 0.0, 0.42, 0.75)
vv = np.linspace(2.75, 0, rr.stop - rr.start)[:, None]; sl = (vv % 0.075) / 0.075
A[rr, cc] *= (0.85 + 0.15 * np.sin(sl * np.pi))[..., None]; Hh[rr, cc] = np.sin(sl * np.pi) * 0.006
for x in (4.0, 7.85): rect(x, x + 0.15, 0, 3, (0.45, 0.47, 0.48), 0.02, 0.45, 0.8)
rect(4.0, 8.0, 2.75, 3.0, (0.50, 0.52, 0.53), 0.03, 0.45, 0.8)
rect(4.15, 7.85, 0.0, 0.1, (0.22, 0.23, 0.24), 0.0, 0.5, 0.8)
# steel personnel door 8-10 m: frame, door leaf 1.0 x 2.1, vision panel, push bar, kick plate
rect(8, 10, 0, 3, (0.55, 0.56, 0.57), 0.0, 0.5, 0.5)
rect(8.45, 9.55, 0.0, 2.15, (0.30, 0.33, 0.36), 0.0, 0.45, 0.4)
rect(8.5, 9.5, 0.0, 2.1, (0.46, 0.50, 0.54), 0.0, 0.45, 0.4)
rect(8.8, 9.2, 1.35, 1.85, (0.10, 0.12, 0.13), -0.004, 0.1, 0.0)
rect(8.6, 9.4, 1.0, 1.05, (0.75, 0.75, 0.76), 0.01, 0.3, 0.9); rect(8.5, 9.5, 0.0, 0.25, (0.62, 0.63, 0.64), 0.002, 0.35, 0.9)
# louvre 10-12 m: aluminium louvres (blades 10 cm)
rr, cc = rect(10.05, 11.95, 0.05, 2.95, (0.55, 0.57, 0.58), 0.0, 0.4, 0.8)
vv = np.linspace(2.9, 0, rr.stop - rr.start)[:, None]; bl = (vv % 0.1) / 0.1
A[rr, cc] *= (0.45 + 0.55 * bl)[..., None]; Hh[rr, cc] = bl * 0.02
# epoxy floor 12-15 m: green-grey, trowel marks, faint wear
rr, cc = rect(12, 15, 0, 3, (0.36, 0.42, 0.40), 0.0, 0.32, 0.0)
A[rr, cc] *= (1 + noise(rr.stop - rr.start, cc.stop - cc.start, 20, 0.04) + noise(rr.stop - rr.start, cc.stop - cc.start, 3, 0.02))[..., None]
R[rr, cc] += noise(rr.stop - rr.start, cc.stop - cc.start, 30, 0.06)
# prop cells 15-16 m: control panel (top), sawn timber (middle), log ends (bottom)
rect(15, 16, 2.0, 3.0, (0.78, 0.79, 0.78), 0.0, 0.45, 0.2)
rect(15.1, 15.6, 2.45, 2.85, (0.05, 0.07, 0.09), -0.003, 0.15, 0.0)                    # screen
for k, colr in enumerate([(0.1, 0.6, 0.2), (0.8, 0.1, 0.1), (0.85, 0.68, 0.1)]): rect(15.68 + k * 0.1, 15.74 + k * 0.1, 2.6, 2.66, colr, 0.004, 0.4, 0.0)
rect(15.7, 15.86, 2.15, 2.31, (0.75, 0.05, 0.05), 0.008, 0.4, 0.0)                    # emergency stop
rr, cc = rect(15, 16, 1.0, 2.0, (0.70, 0.55, 0.36), 0.0, 0.7, 0.0)                    # sawn timber, grain along u
A[rr, cc] *= (1 + noise(rr.stop - rr.start, cc.stop - cc.start, 2, 0.03)[..., None] + np.sin(np.linspace(0, 40, rr.stop - rr.start))[:, None, None] * 0.04)
rr, cc = rect(15, 16, 0.0, 1.0, (0.55, 0.40, 0.25), 0.0, 0.8, 0.0)                    # log ends: rings
yy, xx = np.mgrid[0:rr.stop - rr.start, 0:cc.stop - cc.start]; cy, cx = (rr.stop - rr.start) / 2, (cc.stop - cc.start) / 2
rad = np.hypot(yy - cy, xx - cx) / max(cy, cx)
A[rr, cc] = np.where(rad[..., None] > 0.92, np.array([0.25, 0.17, 0.10]), np.array([0.72, 0.58, 0.38]) * (0.9 + 0.1 * np.sin(rad * 40))[..., None])
# ---- polycarbonate band (milky, ribs every 4 cm in v)
s = rows('poly'); h = K['poly'][1]; vv = np.linspace(1, 0, h)[:, None]
A[s] = np.array([0.80, 0.82, 0.82]) * (0.94 + 0.06 * np.cos(vv * 2 * np.pi * 25))[..., None] * np.ones((1, DW, 1)); R[s] = 0.3; Mt[s] = 0.0; Hh[s] = 0.002 * np.cos(vv * 2 * np.pi * 25)
for x in np.arange(0, 16, 2.0): A[s, int(x * PXM):int(x * PXM) + 4] = (0.5, 0.52, 0.53)   # glazing bars every 2 m
# ---- standing seam roof (seams every 0.5 m)
s = rows('seam'); h = K['seam'][1]; f = (U % 0.5) / 0.5
seam = (f < 0.03)[None, :]
A[s] = np.array([0.55, 0.57, 0.58]) * np.where(seam, 0.75, 1.0)[..., None] * (1 + noise(h, DW, 12, 0.02))[..., None]; Hh[s] = seam * 0.03; R[s] = 0.45; Mt[s] = 0.55
# ---- swatches
SW = {'galv': ((0.58, 0.60, 0.61), 0.40, 0.80), 'blue': ((0.12, 0.24, 0.48), 0.45, 0.25), 'green': ((0.20, 0.38, 0.30), 0.45, 0.20),
      'yellow': ((0.85, 0.66, 0.10), 0.50, 0.10), 'rubber': ((0.04, 0.04, 0.045), 0.90, 0.0), 'orange': ((0.85, 0.36, 0.08), 0.45, 0.15), 'white': ((0.86, 0.87, 0.87), 0.50, 0.05)}
for key, (col, rough, met) in SW.items():
    s = rows(key); A[s] = np.array(col) * (1 + noise(16, DW, 8, 0.01))[..., None]; R[s] = rough; Mt[s] = met
s = rows('hazard'); hz = (((U[None, :] + np.linspace(0, 0.12, 16)[:, None]) % 0.4) < 0.2)
A[s] = np.where(hz[..., None], np.array([0.85, 0.66, 0.10]), np.array([0.05, 0.05, 0.05])); R[s] = 0.5; Mt[s] = 0.1
# ---- write (normal from height, OpenGL convention: +Y up = green)
gy, gx = np.gradient(cv2.GaussianBlur(Hh, (0, 0), 0.8) * PXM)
nx, ny = -gx * 4, gy * 4; nz = np.ones_like(nx); L = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
cv2.imwrite(OUT + 'DOK_Industrial_albedo.jpg', (np.clip(A[..., ::-1], 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
cv2.imwrite(OUT + 'DOK_Industrial_normal.png', (np.stack([nz / L, ny / L, nx / L], -1) * 127.5 + 127.5).clip(0, 255).astype(np.uint8))
cv2.imwrite(OUT + 'DOK_Industrial_orm.jpg', (np.stack([np.clip(Mt, 0, 1), np.clip(R, 0.04, 1), AO], -1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
print('done', A.shape)
