# Paint a realistic skin texture for the player's body (on its own UVs): tone variation, cheeks/nose redness,
# lips, eyebrows, eye sockets, beard stubble, short hair on the scalp, nails, and a pore/detail normal map.
# Works by baking each texel's 3D rest position, then computing the paint in numpy.
import bpy, numpy as np, math, addon_utils
from mathutils import Vector
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
sc = bpy.context.scene; H = bpy.data.objects['Human']; me = H.data; RES = 2048
RIG = bpy.data.objects['Human.rig']; RIG.data.pose_position = 'REST'
for m in H.modifiers:
    if m.type == 'ARMATURE': m.show_viewport = False; m.show_render = False
# group weights -> colour attribute (R lips, G nails, B scalp)
def gw(v, name):
    gi = H.vertex_groups[name].index
    for g in v.groups:
        if g.group == gi: return g.weight
    return 0.0
ca = me.color_attributes.new('grp', 'FLOAT_COLOR', 'POINT')
for v in me.vertices:
    ca.data[v.index].color = (gw(v, 'lips'), max(gw(v, 'fingernails'), gw(v, 'toenails')), gw(v, 'scalp'), 1)
# bake helper
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
bm = bpy.data.materials.new('bakeM'); bm.use_nodes = True; nt = bm.node_tree; N, L = nt.nodes, nt.links
for n in list(N): N.remove(n)
out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); L.new(em.outputs[0], out.inputs[0])
img_node = N.new('ShaderNodeTexImage'); nt.nodes.active = img_node
old_mats = list(me.materials); me.materials.clear(); me.materials.append(bm)
for o in bpy.context.selected_objects: o.select_set(False)
H.select_set(True); bpy.context.view_layer.objects.active = H
def bake(src_socket_fn, name):
    img = bpy.data.images.new(name, RES, RES, float_buffer=True, alpha=True); img.generated_color = (0, 0, 0, 0)
    img_node.image = img
    for l in list(em.inputs[0].links): L.remove(l)
    src_socket_fn()
    bpy.ops.object.bake(type='EMIT', margin=6, use_clear=True)
    a = np.empty(RES * RES * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(RES, RES, 4)
geo = N.new('ShaderNodeNewGeometry'); attr = N.new('ShaderNodeAttribute'); attr.attribute_name = 'grp'
P = bake(lambda: L.new(geo.outputs['Position'], em.inputs[0]), 'pos')
G = bake(lambda: L.new(attr.outputs['Color'], em.inputs[0]), 'grp')
mask = P[..., 3] > .5
pos = P[..., :3]
# landmarks from the eyes mesh
eye = bpy.data.objects['Human.high-poly']
ev = np.array([eye.matrix_world @ v.co for v in eye.data.vertices])
EL = ev[ev[:, 0] > 0].mean(0); ER = ev[ev[:, 0] < 0].mean(0); EC = (EL + ER) / 2
print('eyes', EL, ER)

# ---------- value noise in 3D (vectorised)
def vnoise(p, freq, seed=0):
    q = p * freq; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f)
    def h(ix, iy, iz):
        n = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
        n = (n ^ (n >> 13)) * 1274126177; return ((n ^ (n >> 16)) & 0xffff) / 65535.0
    x, y, z = i[..., 0], i[..., 1], i[..., 2]; fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                r = r + w * h(x + dx, y + dy, z + dz)
    return r
def fbm(p, f, oct=4, seed=0):
    s, a, t = 0, 1, 0
    for o in range(oct): s += a * vnoise(p, f * 2 ** o, seed + o); t += a; a *= .5
    return s / t
def srgb2lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def C(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def g3(c, r): return np.exp(-np.sum((pos - c) ** 2, -1) / (2 * r * r))

# ---------- skin paint (sRGB space, converted at the end)
base = C('#c48c6c')
v1 = fbm(pos, 30, 4, 1); v2 = fbm(pos, 160, 3, 2); v3 = vnoise(pos, 900, 3)
col = base[None, None] * (1 + (v1[..., None] - .5) * .14 + (v2[..., None] - .5) * .06 + (v3[..., None] - .5) * .04)
red = C('#b8604f')
def mixc(c, target, w): return c * (1 - w[..., None]) + target[None, None] * w[..., None]
fwd = np.array([0, -1, 0])
# cheeks, nose, ears warmer
w = np.zeros(mask.shape, np.float32)
for sx in (1, -1):
    w += .35 * g3(EC + np.array([sx * .036, -.0, -.035]), .02)
w += .25 * g3(EC + np.array([0, -.035, -.045]), .012)
col = mixc(col, red, np.clip(w * (.7 + .6 * v2), 0, .5))
# knuckles / hands slightly redder
# eye sockets: subtle shadow
for e in (EL, ER):
    col = col * (1 - .12 * g3(e + np.array([0, .0, .004]), .016))[..., None]
# lips
lips = np.clip(G[..., 0] * 1.4, 0, 1)
col = mixc(col, C('#9c5048'), lips * .75)
# nails
col = mixc(col, C('#e0b4a0'), np.clip(G[..., 1], 0, 1) * .8)
# short dark hair on the scalp (under the hat) + sideburns
scalp = np.clip(G[..., 2] * 1.5, 0, 1)
hair_c = C('#1c1410') * (1 + (vnoise(pos, 1500, 7)[..., None] - .5) * .5)
col = col * (1 - scalp[..., None] * .9) + hair_c * scalp[..., None] * .9
# eyebrows: arcs above each eye, thicker inside, strand noise along the arc
brow = np.zeros(mask.shape, np.float32)
for e in (EL, ER):
    sx = 1 if e[0] > 0 else -1
    t = (pos[..., 0] - (e[0] - sx * .018)) * sx / .05          # 0 inner .. 1 outer
    zc = e[2] + .021 + .006 * np.sin(np.clip(t, 0, 1) * math.pi) - .004 * np.clip(t, 0, 1)
    th = .0075 * (1 - .5 * np.clip(t, 0, 1))
    m = (t > 0) & (t < 1) & (np.abs(pos[..., 2] - zc) < th) & (pos[..., 1] < e[1] + .025)
    soft = np.clip(1 - np.abs(pos[..., 2] - zc) / np.maximum(th, 1e-4), 0, 1)
    strands = vnoise(pos * np.array([1, 1, 4]), 2600, 11)
    brow = np.maximum(brow, np.where(m, soft ** .6 * (.55 + .45 * strands), 0))
col = mixc(col, C('#20160f'), np.clip(brow * 1.15, 0, .95))
# beard stubble: jaw, chin, cheeks below the cheekbone, upper lip
mouth_z = EC[2] - .085
yfront = pos[..., 1] < EC[1] + .075
zone = yfront & (pos[..., 2] < EC[2] - .045) & (pos[..., 2] > EC[2] - .16) & (np.abs(pos[..., 0]) < .075)
edge = np.clip((EC[2] - .045 - pos[..., 2]) / .02, 0, 1) * np.clip((pos[..., 2] - (EC[2] - .16)) / .02, 0, 1)
dots = vnoise(pos, 3000, 21)
stub = np.where(zone, edge * (.45 + .55 * (dots > .45)), 0) * (1 - lips)
col = mixc(col, C('#3b302b'), stub * .45)
col = np.clip(col, 0, 1)
alb = np.dstack([srgb2lin(col), np.ones(mask.shape)])
alb[~mask] = np.dstack([srgb2lin(base[None, None] * np.ones((1, 1, 3))), np.ones((1, 1, 1))])[0, 0] if False else alb[~mask]
# pores / fine wrinkles -> normal map in UV space
hgt = vnoise(pos, 1400, 31) * .6 + vnoise(pos, 600, 32) * .4 - stub * .3 - brow * .2
hgt[~mask] = .5
gy, gx = np.gradient(hgt.astype(np.float32))
s = 3.0; nx, ny = -gx * s, -gy * s; nz = np.ones_like(nx); l = np.sqrt(nx * nx + ny * ny + 1)
nrm = np.dstack([(nx / l + 1) / 2, (ny / l + 1) / 2, (nz / l + 1) / 2, np.ones_like(nx)])
def save(arr, name, colorspace):
    im = bpy.data.images.new(name, RES, RES, alpha=False); im.pixels.foreach_set(arr.astype(np.float32).ravel())
    im.filepath_raw = '/home/claude/char/%s.png' % name; im.file_format = 'PNG'; im.save()
    im.colorspace_settings.name = colorspace; return im
# blender image pixels are linear for sRGB images when saved -> store sRGB values directly in a non-colour buffer
im_a = save(np.dstack([col, np.ones(mask.shape)]), 'skin_albedo', 'sRGB')
im_n = save(nrm, 'skin_normal', 'Non-Color')
# restore materials, then use the textures in the skin material
me.materials.clear()
for m in old_mats: me.materials.append(m)
for m in H.modifiers:
    if m.type == 'ARMATURE': m.show_viewport = True; m.show_render = True
me.color_attributes.remove(me.color_attributes['grp'])
sk = bpy.data.materials['Skin']; nt = sk.node_tree; N, L = nt.nodes, nt.links
p = N['Principled BSDF']
for l in list(p.inputs['Base Color'].links) + list(p.inputs['Normal'].links): L.remove(l)
ta = N.new('ShaderNodeTexImage'); ta.image = bpy.data.images.load('/home/claude/char/skin_albedo.png')
tn = N.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load('/home/claude/char/skin_normal.png'); tn.image.colorspace_settings.name = 'Non-Color'
nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .6
L.new(ta.outputs['Color'], p.inputs['Base Color']); L.new(tn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], p.inputs['Normal'])
p.inputs['Roughness'].default_value = .52
RIG.data.pose_position = 'POSE'
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player_anim.blend')
print('DONE')
