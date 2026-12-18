# top-down map of the Tokyo tiles for the minimap: roofs shaded by height, streets dark
import json, glob, numpy as np
from PIL import Image, ImageDraw, ImageFilter
ORG = json.load(open('origin.json'))
B = [json.load(open(f)) for f in glob.glob('out/b*.json')] + [json.load(open(f)) for f in glob.glob('out/g*.json')] if glob.glob('out/g*.json') else []
mins = []; maxs = []
for f in glob.glob('out/b*.json'):
    j = json.load(open(f)); mins.append(j['min']); maxs.append(j['max'])
x0, y0 = np.min(mins, 0)[:2] - 60; x1, y1 = np.max(maxs, 0)[:2] + 60
MPP = 1.5; W = int((x1 - x0) / MPP); H = int((y1 - y0) / MPP)
img = Image.new('RGB', (W, H), (52, 56, 62)); d = ImageDraw.Draw(img)
def px(x, y): return ((x - x0) / MPP, (y1 - y) / MPP)
for t in ['00', '01', '02', '10', '11', '12', '20', '21', '22']:
    V = []; F = []
    for line in open(f'obj/LOD2/533946{t}/533946{t}_bldg_6677.obj'):
        if line.startswith('v '): V.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('f '): F.append([int(a.split('/')[0]) - 1 for a in line.split()[1:]])
    V = np.array(V); V[:, 0] -= ORG['x']; V[:, 1] -= ORG['y']; V[:, 2] -= ORG['z']
    for f in F:
        p = V[f]
        if len(p) < 3: continue
        n = np.cross(p[1] - p[0], p[2] - p[0]); ln = np.linalg.norm(n)
        if ln < 1e-9 or n[2] / ln < 0.5: continue
        h = p[:, 2].mean(); g = int(min(235, 150 + h * 0.45))
        d.polygon([px(a[0], a[1]) for a in p], fill=(g, g - 4, g - 10))
    print('tile', t, len(F))
img = img.filter(ImageFilter.SMOOTH)
img.save('/home/claude/godot/game/world/tokyo/map.png')
json.dump({'x0': float(x0), 'y1': float(y1), 'mpp': MPP, 'w': W, 'h': H}, open('/home/claude/godot/game/world/tokyo/map.json', 'w'))
print('MAP', W, H, 'km', round((x1 - x0) / 1000, 2), round((y1 - y0) / 1000, 2))
