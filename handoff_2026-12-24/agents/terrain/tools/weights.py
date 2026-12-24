# Material weights on the 1 m raster, shared by the splat builder (build_tiles.py) and the map layer (make_map.py).
# Layers: grass (base), forest floor, rock, dirt/gravel, special (farmland soil west of x 2970 / sand in the desert tiles).
import numpy as np
from scipy import ndimage as nd
from tcommon import sstep, X0, Z0, PW, PH, DESIGN
from organic import noise_std

USE = {'arable': 1, 'crop_field': 2, 'olive_grove': 3, 'orchard': 4, 'meadow': 5}


def compute(d, lay):
    H = d['H']; AMAX = d['AMAX']; FLAT = d['FLAT']; ROAD_C = d['ROAD_C']; CUT = d['CUT']; STREAM_D = d['STREAM_D']
    PIT_D = d['PIT_D']; LAKE = d['LAKE']; POND = d['POND']; DES_M = d['DES_M']
    PARCEL = lay['PARCEL']; HEDGE = lay['HEDGE'].astype(np.float32); FOREST = lay['FOREST'].astype(np.float32); SAND = lay['SAND'].astype(np.float32)
    xx = (X0 + np.arange(PW))[None, :].astype(np.float32); zz = (Z0 + np.arange(PH))[:, None].astype(np.float32)
    gz, gx = np.gradient(nd.gaussian_filter(H, 1.5))
    slope = np.degrees(np.arctan(np.hypot(gx, gz))).astype(np.float32)
    n6, n25, n60 = noise_std(H.shape, 6, 71), noise_std(H.shape, 25, 72), noise_std(H.shape, 60, 73)
    mount = (xx > 2880) & (zz < -300)
    high = sstep(H, 120, 200) * mount
    arid_wide = np.clip(nd.gaussian_filter(DES_M, 90) * 1.3, 0, 1)
    n30 = noise_std(H.shape, 30, 75)
    ra = 33 - 5 * high - 4 * DES_M + 9 * n30 * high; rb = ra + 9                        # ragged rock bands on the peaks
    n40 = noise_std(H.shape, 40, 74)
    alpine = sstep(H + 28 * n40 + 10 * n6, 200, 275) * mount * sstep(slope, 18, 30) * sstep(n30 + 0.5 * n40, -0.4, 0.5)   # patchy bare rock, alpine meadows between
    ROCK = np.clip(sstep(slope, ra, rb) + 0.85 * alpine + 0.35 * sstep(slope, ra - 12, ra) * high, 0, 1)
    ROCK = np.maximum(ROCK, (PIT_D > 6) * sstep(slope, 28, 42))
    soil = np.where(PARCEL == USE['arable'], 1.0, np.where(PARCEL == USE['crop_field'], 0.85, 0.0)).astype(np.float32)
    FARM = nd.gaussian_filter(soil, 1.0)
    groves = np.isin(PARCEL, [USE['olive_grove'], USE['orchard']])
    water_shore = nd.binary_dilation(LAKE | POND, iterations=3) & ~(LAKE | POND)
    DIRT = FLAT.astype(np.float32) * np.where(ROAD_C == 6, 0.35, 1.0)
    DIRT = np.maximum(DIRT, (AMAX > 0.05) * (~FLAT) * np.where(CUT > 0.3, 0.75, 0.35) * AMAX)
    DIRT = np.maximum(DIRT, sstep(STREAM_D, 2.6, 1.2) * 0.9)
    DIRT = np.maximum(DIRT, water_shore * 0.8)
    DIRT = np.maximum(DIRT, sstep(PIT_D, 3, 8) * 0.9)
    DIRT = np.maximum(DIRT, groves * (0.25 + 0.2 * sstep(n6, -0.5, 1.0)))                  # trodden ground between grove trees
    DIRT = np.maximum(DIRT, 0.4 * sstep(n25, 0.9, 1.6) * (PARCEL == 0) * (1 - SAND))         # bare patches in meadows
    DIRT = np.maximum(DIRT, 0.55 * sstep(n25, 0.0, 1.2) * sstep(arid_wide, 0.08, 0.5) * (1 - SAND))   # scrubland towards the desert
    DIRT = np.maximum(DIRT, 0.35 * HEDGE)
    FOREST = np.maximum(FOREST, 0.55 * HEDGE)
    SANDW = SAND * (1 - 0.3 * sstep(n60, 0.6, 1.4))
    W = {}; grass = np.ones(H.shape, np.float32)
    def over(name, cov):
        nonlocal grass
        cov = np.clip(cov, 0, 1).astype(np.float32); grass *= (1 - cov)
        for k in W: W[k] *= (1 - cov)
        W[name] = cov
    over('forest', FOREST); over('special', np.maximum(FARM, SANDW)); over('dirt', DIRT); over('rock', ROCK)
    g_d = grass * 0.9 * sstep(DES_M, 0.3, 0.8) * (SAND > 0.01)                 # desert gaps between sand patches: gravel, not grass
    W['dirt'] = W['dirt'] + g_d; grass = grass - g_d
    W['grass'] = grass
    ARID = np.clip(nd.gaussian_filter(DES_M, 45) + 0.5 * arid_wide + 0.35 * nd.gaussian_filter((PIT_D > 3).astype(np.float32), 20), 0, 1)
    WET = np.clip(np.maximum(sstep(STREAM_D, 7, 1.5), nd.gaussian_filter(water_shore.astype(np.float32), 2) * 1.5), 0, 1)
    TONE = lay['TONE'].astype(np.float32) * np.isin(PARCEL, [1, 2])
    return W, dict(ARID=ARID.astype(np.float32), WET=WET.astype(np.float32), TONE=TONE, SLOPE=slope, FARM=FARM, SAND=SANDW, GROVES=groves)
