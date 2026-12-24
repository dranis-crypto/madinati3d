# Writes out/shots.txt (camera list for godot_test) and out/probe.txt (collision probe points).
# Ground-level eyes are 1.7 m above the final terrain.
import sys; sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
H = np.load(OUT + 'heights_1m.npz')['H']
def gh(x, z): return float(bilinear(H, np.array([z - Z0]), np.array([x - X0]))[0])
def ground(name, x, z, tx, tz, eye=1.7, look_dy=0.0, fov=70):
    y = gh(x, z) + eye; ty = gh(tx, tz) + eye + look_dy
    return '%s %.2f %.2f %.2f %.2f %.2f %.2f %d' % (name, x, y, z, tx, ty, tz, fov)
def aerial(name, x, y, z, tx, tz, ty=None, fov=60, fog=True):
    y = max(y, gh(x, z) + 35)                                          # never inside a hill
    return '%s %.1f %.1f %.1f %.1f %.1f %.1f %d%s' % (name, x, y, z, tx, gh(tx, tz) if ty is None else ty, tz, fov, '' if fog else ' nofog')
S = [
    aerial('00_overview_nofog', 2820, 1900, 1900, 2820, -50, fov=58, fog=False),
    aerial('01_black_forest_aerial', 2480, 200, -560, 2200, -900),
    ground('02_black_forest_ground', 2112, -398, 2250, -520),
    aerial('03_dolomites_aerial', 3700, 300, -250, 3420, -700),
    ground('04_dolomites_pass_road', 3505, -470, 3330, -600, look_dy=8),
    ground('05_dolomites_lake', 3600, -1180, 3380, -1170, eye=3.0),
    aerial('06_cornwall_aerial', 2780, 200, 180, 2900, -100),
    ground('07_cornwall_mine_rim', 3045, -95, 2955, -60, eye=4.0, look_dy=-22),
    aerial('08_tuscany_aerial', 2150, 170, 1300, 2250, 950),
    ground('09_tuscany_ground', 2262, 700, 2400, 760),
    aerial('10_nevada_aerial', 3350, 170, 1250, 3600, 900),
    ground('11_nevada_ground', 3560, 700, 3700, 900, look_dy=-2),
    aerial('12_seam_aerial', 1640, 90, 260, 1730, 60),
    ground('13_seam_ground', 1675, 300, 1760, 200, eye=1.7),
    ground('14_stream_valley', 2760, -420, 2740, -600, eye=1.7, look_dy=5),
    aerial('15_hairpins_close', 3560, 140, -330, 3400, -450),
    aerial('16_fields_low', 2160, 75, 1080, 2330, 860),
    aerial('17_mine_pit', 3060, 70, 40, 2960, -70),
    aerial('18_canyon', 3700, 90, 760, 3600, 900),
]
open(OUT + 'shots.txt', 'w').write('\n'.join(S) + '\n')
rng = np.random.default_rng(1)
pts = np.c_[rng.uniform(X0 + 1, X1 - 1, 3000), rng.uniform(Z0 + 1, Z1 - 1, 3000)]
seam = np.c_[np.full(300, X0 + 0.5), np.linspace(Z0 + 5, Z1 - 5, 300)]
open(OUT + 'probe.txt', 'w').write('\n'.join('%.2f %.2f' % tuple(p) for p in np.r_[pts, seam]) + '\n')
print(len(S), 'shots')
