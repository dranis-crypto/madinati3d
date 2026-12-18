import bpy, bmesh, sys, json, struct, math, addon_utils
from mathutils import Matrix, Vector
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player.blend')
RIG = bpy.data.objects['Human.rig']; RIG.data.pose_position = 'REST'
M = Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))  # blender z-up -> three y-up
bones = list(RIG.data.bones); bidx = {b.name: i for i, b in enumerate(bones)}
BJ = []
for b in bones:
    w = M @ b.matrix_local @ M.inverted()
    BJ.append({'n': b.name, 'p': bidx[b.parent.name] if b.parent else -1, 'm': [round(w[r][c], 6) for c in range(4) for r in range(4)],
               't': [round(x, 5) for x in (M @ b.tail_local.to_4d())[:3]]})
mats = {}; verts = []; tris = {}
deps = bpy.context.evaluated_depsgraph_get()
skip = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    ams = [m for m in o.modifiers if m.type == 'ARMATURE']
    for m in ams: m.show_viewport = False
    for m in o.modifiers:
        if m.type in ('SUBSURF', 'SOLIDIFY'): m.show_viewport = False
    if o.name in ('Shoes', 'Guitar', 'Hair', 'Beard'):
        d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = {'Shoes': .3, 'Guitar': .35, 'Hair': .5, 'Beard': .6}[o.name]
bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if o.name == 'Human.high-poly': pass
    oe = o.evaluated_get(deps); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    me.calc_loop_triangles() if hasattr(me, 'calc_loop_triangles') else None
    X = M @ RIG.matrix_world.inverted() @ o.matrix_world; N = X.to_3x3().inverted().transposed()
    vg = {g.index: g.name for g in o.vertex_groups}
    base = len(verts)
    # per-vertex skin
    vs = []
    for v in me.vertices:
        ws = [(g.weight, bidx[vg[g.group]]) for g in v.groups if g.group in vg and vg[g.group] in bidx and g.weight > .01]
        if o.name == 'Strap': ws = [(w, i) for w, i in ws if bones[i].name.startswith('spine')]
        ws.sort(reverse=True); ws = ws[:4]
        if not ws: ws = [(1.0, bidx['head' if o.name.startswith('Human.high') else 'pelvis'])]
        t = sum(w for w, _ in ws); ws = [(w / t, i) for w, i in ws]
        vs.append(ws)
    # split by smooth normals using corner normals: use vertex + loop normal dedupe
    key = {}
    for poly in me.polygons:
        mname = o.material_slots[poly.material_index].material.name if o.material_slots and o.material_slots[poly.material_index].material else 'Skin'
        if mname not in mats:
            mt = bpy.data.materials[mname]; p = mt.node_tree.nodes['Principled BSDF']
            c = list(p.inputs['Base Color'].default_value)[:3]
            for nd in mt.node_tree.nodes:
                if nd.type == 'MIX': c = [(a + b) / 2 for a, b in zip(list(nd.inputs[6].default_value)[:3], list(nd.inputs[7].default_value)[:3])]
            if mname.startswith('Human') or mname == 'brown' or 'eye' in mname.lower(): c = [.9, .9, .9]
            mats[mname] = {'c': c, 'r': p.inputs['Roughness'].default_value, 'm': p.inputs['Metallic'].default_value}
            tris[mname] = []
        ids = []
        for li in poly.loop_indices:
            l = me.loops[li]; n = l.normal
            k = (l.vertex_index, round(n.x, 2), round(n.y, 2), round(n.z, 2))
            if k not in key:
                key[k] = len(verts)
                p = X @ me.vertices[l.vertex_index].co; nn = (N @ n).normalized()
                verts.append((p, nn, vs[l.vertex_index]))
            ids.append(key[k])
        tris[mname].append(ids)
    oe.to_mesh_clear()
print({k:len(t) for k,t in tris.items()}); print('verts', len(verts), 'tris', sum(len(t) for t in tris.values()), list(mats))
lo = [min(v[0][i] for v in verts) for i in range(3)]; hi = [max(v[0][i] for v in verts) for i in range(3)]
pos = bytearray(); nor = bytearray(); si = bytearray(); sw = bytearray()
for p, n, ws in verts:
    pos += struct.pack('<3H', *[int(round((p[i] - lo[i]) / (hi[i] - lo[i]) * 65535)) for i in range(3)])
    nor += struct.pack('<3b', *[max(-127, min(127, int(round(n[i] * 127)))) for i in range(3)])
    ws = ws + [(0, 0)] * (4 - len(ws)); q = [int(round(w * 255)) for w, _ in ws]; q[0] += 255 - sum(q)
    si += bytes([i for _, i in ws]); sw += bytes(q)
idx = bytearray(); groups = []
for k, ts in tris.items():
    st = len(idx) // 4
    for t in ts: idx += struct.pack('<3I', *t)
    groups.append({'mat': k, 's': st, 'n': len(ts) * 3, **mats[k]})
head = json.dumps({'bones': BJ, 'groups': groups, 'lo': lo, 'hi': hi, 'nv': len(verts), 'ni': len(idx) // 4}).encode()
while len(head) % 4: head += b' '
blob = struct.pack('<I', len(head)) + head + bytes(pos) + (b'\0' * ((-len(pos)) % 4)) + bytes(nor) + (b'\0' * ((-len(nor)) % 4)) + bytes(si) + bytes(sw) + bytes(idx)
open('/home/claude/char/player.bin', 'wb').write(blob); print('bytes', len(blob))
