import json, struct, numpy as np, shapely.wkb
from PIL import Image, ImageDraw
CT = {5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC3': 3}
import glob, shapely
FP = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in glob.glob('/home/claude/roadgen/work/*_footprint.wkb')])
X0, Z0, X1, Z1, S = -400, -1150, 900, 750, 1.6
W, H = int((X1 - X0) / S), int((Z1 - Z0) / S)
im = Image.new('RGB', (W, H), (25, 25, 28)); d = ImageDraw.Draw(im)
P2 = lambda x, z: ((x - X0) / S, (z - Z0) / S)
for g in getattr(FP, 'geoms', [FP]):
    d.polygon([P2(*c) for c in g.exterior.coords], fill=(120, 40, 40))
    for h in g.interiors: d.polygon([P2(*c) for c in h.coords], fill=(25, 25, 28))
for t in ['01', '11', '12', '21']:
    b = open('out/b%s.glb' % t, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); BIN = b[20 + jl + 8:]
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(BIN[o:o + a['count'] * NC[a['type']] * np.dtype(CT[a['componentType']]).itemsize], CT[a['componentType']]).reshape(a['count'], NC[a['type']])
    for m in J['meshes']:
        for p in m['primitives']:
            Pp = acc(p['attributes']['POSITION']); I = acc(p['indices']).reshape(-1, 3)
            for tri in I:
                q = Pp[tri]
                if q[:, 0].max() < X0 or q[:, 0].min() > X1 or q[:, 2].max() < Z0 or q[:, 2].min() > Z1: continue
                d.polygon([P2(x, z) for x, _, z in q], fill=(185, 185, 190))
im.save('/tmp/plan_check.png'); im.resize((W // 2, H // 2)).save('/tmp/plan_check_s.jpg')
