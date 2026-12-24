# Print a GLB summary: meshes/tris, materials+textures, skins/joints, animations (+duration).  usage: python3 -I glbinfo.py file.glb
import json, struct, sys
f = open(sys.argv[1], 'rb').read()
ln = struct.unpack('<I', f[12:16])[0]; g = json.loads(f[20:20 + ln])
bin0 = 20 + ln + 8
def acc(i): return g['accessors'][i]
import numpy as np
def read(i):
    a = acc(i); bv = g['bufferViews'][a['bufferView']]
    comp = {5126: 'f4', 5123: 'u2', 5125: 'u4', 5121: 'u1'}[a['componentType']]
    n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    off = bin0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(f, dtype=comp, count=a['count'] * n, offset=off).reshape(a['count'], n)
tot = 0
for m in g.get('meshes', []):
    for p in m['primitives']:
        t = acc(p['indices'])['count'] // 3 if 'indices' in p else acc(p['attributes']['POSITION'])['count'] // 3
        tot += t
        mat = g['materials'][p['material']] if 'material' in p else {}
        print('MESH', m.get('name'), 'tris', t, 'verts', acc(p['attributes']['POSITION'])['count'], 'mat', mat.get('name'), 'attrs', sorted(p['attributes']), 'targets', len(p.get('targets', [])))
print('TOTAL TRIS', tot)
for mt in g.get('materials', []):
    print('MAT', mt.get('name'), {k: v for k, v in mt.items() if k != 'name'})
for i, im in enumerate(g.get('images', [])): print('IMG', i, im.get('name'), im.get('mimeType'))
for s in g.get('skins', []):
    print('SKIN joints', len(s['joints']), [g['nodes'][j]['name'] for j in s['joints']])
for n in g['nodes']:
    if 'mesh' in n or n.get('name') in ('Rig', 'Armature'): print('NODE', n.get('name'), {k: n[k] for k in ('translation', 'rotation', 'scale') if k in n})
for a in g.get('animations', []):
    mx = max(float(acc(s['input'])['max'][0]) for s in a['samplers'])
    print('ANIM', a['name'], 'dur', round(mx, 3), 'channels', len(a['channels']))
