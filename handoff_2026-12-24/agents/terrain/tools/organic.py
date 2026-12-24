# Organic terrain shapes (owner feedback: "the countryside is made of squares"):
# desert plateau with an irregular escarpment, dune fields and buttes, a meandering stepped canyon; an irregular
# lobed open pit; curved farm tracks along the land; a spiral haul ramp into the pit.
import math
import numpy as np
from scipy import ndimage as nd
from tcommon import sstep, X0, Z0


def make_noise(shape, sig, seed, step=4):
    """smooth noise in [-1, 1] with feature size ~sig (m) on a 1 m raster"""
    rng = np.random.default_rng(seed)
    n = nd.gaussian_filter(rng.standard_normal((shape[0] // step + 3, shape[1] // step + 3)).astype(np.float32), sig / step)
    n = nd.zoom(n, step, order=1)[:shape[0], :shape[1]]
    return (n / (np.abs(n).max() + 1e-9)).astype(np.float32)


def noise_std(shape, sig, seed):
    """smooth noise with unit standard deviation (clipped to +-2.5)"""
    n = make_noise(shape, sig, seed); return np.clip(n / (n.std() + 1e-9), -2.5, 2.5).astype(np.float32)


def spline(cp, step=4.0):
    cp = [cp[0]] + list(cp) + [cp[-1]]; out = []
    for i in range(1, len(cp) - 2):
        p0, p1, p2, p3 = map(np.array, cp[i - 1:i + 3]); n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(cp[-2], float)); return np.array(out, float)


def polyline_distance(shape, P, radius):
    """distance (m) to polyline P (n,2 world) and arc length of the nearest point, within radius; elsewhere inf"""
    D = np.full(shape, np.inf, np.float32); S = np.zeros(shape, np.float32)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for k in range(len(P) - 1):
        p0, p1 = P[k], P[k + 1]
        j0, j1 = max(0, int(min(p0[0], p1[0]) - radius - X0)), min(shape[1] - 1, int(max(p0[0], p1[0]) + radius - X0) + 1)
        i0, i1 = max(0, int(min(p0[1], p1[1]) - radius - Z0)), min(shape[0] - 1, int(max(p0[1], p1[1]) + radius - Z0) + 1)
        if j1 <= j0 or i1 <= i0: continue
        gx = (X0 + np.arange(j0, j1 + 1))[None, :].astype(np.float64); gz = (Z0 + np.arange(i0, i1 + 1))[:, None].astype(np.float64)
        d = p1 - p0; t = np.clip(((gx - p0[0]) * d[0] + (gz - p0[1]) * d[1]) / max(1e-9, d @ d), 0, 1)
        dist = np.hypot(gx - (p0[0] + t * d[0]), gz - (p0[1] + t * d[1])).astype(np.float32)
        sl = (slice(i0, i1 + 1), slice(j0, j1 + 1)); c = dist < D[sl]
        D[sl] = np.where(c, dist, D[sl]); S[sl] = np.where(c, (s[k] + t * (s[k + 1] - s[k])).astype(np.float32), S[sl])
    return D, S, s[-1]


# ---------------------------------------------------------------- desert (Nevada)
CANYON_CP = [(3545, 470), (3598, 560), (3618, 660), (3578, 760), (3603, 860), (3658, 950), (3632, 1060), (3588, 1160), (3640, 1262), (3690, 1385)]
BUTTES = [(3825, 565, 34), (3290, 1170, 27), (3885, 1215, 40), (3420, 560, 22)]


def desert_terms(XX, ZZ, shape):
    """returns (dH to add to the design DEM, desert mask m, canyon depth, canyon polyline)"""
    old_m = sstep(XX, 2980, 3150) * sstep(ZZ, 230, 420)
    canyon_old = 25 * np.exp(-(((XX - 3600) / 60) ** 2 + ((ZZ - 900) / 380) ** 2))
    D_old = old_m * (42 + 6 * np.sin(XX / 37 + ZZ / 95) * np.sin(ZZ / 53)) - canyon_old * old_m
    dx = np.clip((XX - 3000) / 30, -40, 40); dz = np.clip((ZZ - 300) / 30, -40, 40)
    d_in = -30 * np.log(np.exp(-dx) + np.exp(-dz))                              # rounded-corner distance into the desert
    nA = noise_std(shape, 130, 21); nB = make_noise(shape, 60, 22); nC = make_noise(shape, 120, 23); nD = noise_std(shape, 90, 24); nE = make_noise(shape, 40, 25)
    nG = noise_std(shape, 40, 28)
    off = 150 + 110 * np.clip(nA, -1.0, 1.6) + 35 * nG                         # irregular escarpment line ~40..330 m inside the old box edge
    off = np.maximum(off, 35)
    m = sstep(d_in - off, -70, 80)
    inner = sstep(d_in - off, 0, 260)                                           # dunes grow in gradually from the edge
    # dunes: transverse ridges (wind from the west-south-west), gentle windward side, steep lee side
    warp = 38 * nB
    def ridges(lam, ang, amp_):
        ph = ((XX * math.cos(ang) + ZZ * math.sin(ang)) + warp + 22 * np.sin(ZZ / 71 + XX / 140)) / lam
        t = ph - np.floor(ph)
        return amp_ * np.where(t < 0.8, sstep(t, 0.0, 0.8), 1 - sstep(t, 0.8, 1.0))
    amp = 2.5 + 5.5 * (0.5 + 0.5 * nC)
    field = sstep(nD, -0.6, 0.6) * inner                                      # dune fields vs flat sand sheets
    dunes = (ridges(88, 0.25, 1.0) * amp + ridges(31, 0.6, 0.9)) * field + 1.6 * nE
    # buttes (flat-topped mesas with cliffs)
    nW = make_noise(shape, 18, 26)
    butte = np.zeros(shape, np.float32)
    for k, (bx, bz, R) in enumerate(BUTTES):
        th = np.arctan2(ZZ - bz, (XX - bx) * 0.8)
        lob = 1 + 0.28 * np.sin(2 * th + 1.3 * k) + 0.16 * np.sin(3 * th + 0.7 * k + 1) + 0.08 * np.sin(5 * th + k)
        r = np.hypot((XX - bx) * 0.8, ZZ - bz) / lob + 12 * nW
        butte = np.maximum(butte, 13 * (1 - sstep(r, R, R + 10)) + 3 * (1 - sstep(r, R + 10, R + 30)))
    # canyon: meandering, stepped walls, deepening downstream
    P = spline(CANYON_CP, 4.0)
    tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; nr = np.c_[-tg[:, 1], tg[:, 0]]
    ss = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    P = P + nr * (10 * np.sin(ss / 52.0) + 3 * np.sin(ss / 31.0 + 1.1))[:, None]
    D, S, L = polyline_distance(shape, P, 90)
    nF = make_noise(shape, 50, 27)
    fw = 8 + 5 * (0.5 + 0.5 * nF); ww = 26 + 14 * (0.5 + 0.5 * nB)
    depth = 26 * sstep(S, 0, 160) + 4 * sstep(S, 200, L)
    u = np.clip((D - fw) / ww, 0, 1)
    prof = 1 - (0.58 * sstep(u, 0.0, 0.3) + 0.42 * sstep(u, 0.55, 0.85))          # floor, lower cliff, bench, upper cliff
    canyon = np.where(np.isfinite(D), depth * prof, 0).astype(np.float32)
    D_new = m * (42 + dunes + butte) - m * canyon
    return (D_new - D_old).astype(np.float32), m.astype(np.float32), canyon, P


# ---------------------------------------------------------------- open pit (Cornwall)
PIT_C = (2960.0, -60.0)


def pit_terms(XX, ZZ, shape):
    """irregular lobed pit replacing the design Gaussian: returns (dH, depth field)"""
    old = 48 * np.exp(-(((XX - 2960) / 95) ** 2 + ((ZZ + 60) / 85) ** 2))
    n1 = make_noise(shape, 30, 31); n2 = make_noise(shape, 30, 32)
    xw = XX + 16 * n1; zw = ZZ + 16 * n2
    th = np.arctan2(zw - PIT_C[1], xw - PIT_C[0])
    lob = 1 + 0.12 * np.sin(2 * th + 0.7) + 0.07 * np.sin(3 * th + 2.0) + 0.04 * np.sin(5 * th + 0.3)
    r2 = (((xw - PIT_C[0]) / 95) ** 2 + ((zw - PIT_C[1]) / 85) ** 2) / lob ** 2
    new = 48 * np.exp(-r2)
    return (old - new).astype(np.float32), new.astype(np.float32)


def pit_ramp(H, start=(2890.0, -110.0), turns=0.8, r_end=0.22, h0=None, direction=-1):
    """spiral haul ramp from the rim loop down to the pit floor; returns pts (n,3) with a constant grade"""
    cx, cz = PIT_C
    a0 = math.atan2((start[1] - cz) / 85, (start[0] - cx) / 95); r0 = math.hypot((start[0] - cx) / 95, (start[1] - cz) / 85)
    th = np.linspace(0, turns * 2 * np.pi, 220)
    r = r0 + (r_end - r0) * th / th[-1]
    P = np.c_[cx + 95 * r * np.cos(a0 + direction * th), cz + 85 * r * np.sin(a0 + direction * th)]
    from tcommon import h_at
    h0 = float(h_at(H, *P[0])) if h0 is None else h0; h1 = float(h_at(H, *P[-1])) + 0.2
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    return np.c_[P, h0 + (h1 - h0) * s / s[-1]], (h0 - h1) / s[-1]


# ---------------------------------------------------------------- farm tracks (replace the 6 straight design tracks)
FARM_TRACKS = {
    'c_farm_track0': [(2150, 560), (2060, 590), (1965, 640), (1870, 690), (1790, 760), (1750, 840)],
    'c_farm_track1': [(2232, 702), (2160, 800), (2060, 885), (1955, 975), (1870, 1090), (1835, 1220), (1815, 1372)],
    'c_farm_track2': [(2398, 928), (2505, 870), (2620, 785), (2735, 720), (2840, 640), (2885, 560)],
    'c_farm_track3': [(2520, 1076), (2430, 1150), (2310, 1222), (2185, 1282), (2060, 1336), (1990, 1372)],
    'c_farm_track4': [(2158, 528), (2265, 498), (2400, 510), (2530, 552), (2660, 532), (2760, 470)],
    'c_farm_track5': [(2060, 885), (2010, 800), (1985, 720), (1965, 640)],
    'c_farm_track6': [(2380, 908), (2350, 1010), (2400, 1100), (2430, 1150)],
}
