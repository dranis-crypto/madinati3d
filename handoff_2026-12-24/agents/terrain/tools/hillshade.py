# diagnostic: hillshade of the final height raster (optionally a crop): hillshade.py out.png [x0 z0 x1 z1 step]
import sys; sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
from PIL import Image
d = np.load(CACHE + 'heights.npz'); H = d['H']
x0, z0, x1, z1, st = (map(float, sys.argv[2:7]) if len(sys.argv) > 2 else (X0, Z0, X1, Z1, 2))
st = int(st); A = H[int(z0 - Z0):int(z1 - Z0):st, int(x0 - X0):int(x1 - X0):st].astype(np.float64)
gz, gx = np.gradient(A, st); sl = np.pi / 2 - np.arctan(np.hypot(gx, gz)); asp = np.arctan2(-gx, gz)
a, z = np.radians(315), np.radians(40)
hs = np.clip(np.sin(z) * np.sin(sl) + np.cos(z) * np.cos(sl) * np.cos(a - asp), 0, 1)
col = np.stack([hs * 230, hs * 225, hs * 210], -1)
lake = d['LAKE'][int(z0 - Z0):int(z1 - Z0):st, int(x0 - X0):int(x1 - X0):st] | d['POND'][int(z0 - Z0):int(z1 - Z0):st, int(x0 - X0):int(x1 - X0):st]
col[lake] = [60, 110, 170]
sd = d['STREAM_D'][int(z0 - Z0):int(z1 - Z0):st, int(x0 - X0):int(x1 - X0):st]; col[sd < 2] = [60, 130, 220]
fl = d['FLAT'][int(z0 - Z0):int(z1 - Z0):st, int(x0 - X0):int(x1 - X0):st]; col[fl] = col[fl] * 0.6 + np.array([200, 120, 40]) * 0.4
Image.fromarray(col.astype(np.uint8)).save(sys.argv[1])
