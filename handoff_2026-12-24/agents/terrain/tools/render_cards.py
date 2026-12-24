# Renders tree "cards" from CC0 Poly Haven models with Blender (bpy module, Cycles CPU):
# per variant one 1024x1024 RGBA texture = [front view | side view] (each 512 x 1024, orthographic, transparent),
# plus metrics (height, crown width, trunk radius at 1 m) -> out/trees/cards/<name>.png + cards.json
# usage: python3 render_cards.py <name> <gltf path> <root node name> [crop_bottom_frac]
import sys, json, math, os
import bpy, mathutils
import numpy as np

name, src, root = sys.argv[1], sys.argv[2], sys.argv[3]
crop = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
OUTD = '/home/claude/agents/terrain/out/trees/cards/'; os.makedirs(OUTD, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
# keep only the wanted variant (root and its children)
keep = set()
r = bpy.data.objects[root]
def walk(o):
    keep.add(o.name)
    for c in o.children: walk(c)
walk(r)
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o, do_unlink=True)
# move the variant to the origin (x, y), ground at z = 0
deps = bpy.context.evaluated_depsgraph_get()
pts = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    M = o.matrix_world; me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co = (np.array(M)[:3, :3] @ co.T).T + np.array(M)[:3, 3]; pts.append(co)
P = np.concatenate(pts)
zmin, zmax = P[:, 2].min(), P[:, 2].max()
low = P[P[:, 2] < zmin + 0.6 * (zmax - zmin) * 0.1 + 0.3]                   # stem slice near the ground
cx, cy = np.median(low[:, 0]), np.median(low[:, 1])
for o in bpy.data.objects:
    if o.parent is None: o.location = (o.location[0] - cx, o.location[1] - cy, o.location[2] - zmin)
P = P - np.array([cx, cy, zmin])
Hh = float(P[:, 2].max())
z0 = crop * Hh
crown = P[P[:, 2] > 0.35 * Hh]
crown_w = float(2 * np.percentile(np.hypot(crown[:, 0], crown[:, 1]), 95))
s1 = P[(P[:, 2] > 0.8) & (P[:, 2] < 1.2)]
trunk_r = float(np.percentile(np.hypot(s1[:, 0], s1[:, 1]), 60)) if len(s1) > 20 else 0.15
trunk_r = min(max(trunk_r, 0.06), 0.6)
half = max(np.abs(P[:, 0]).max(), np.abs(P[:, 1]).max()) * 1.02
cw, chh = 2 * half, (Hh - z0) * 1.01                                      # card width / height (m)
RES_Y = int(min(1024, max(256, round(512 * chh / cw / 64) * 64)))         # each view is 512 x RES_Y px
span = max(cw, chh * 512 / RES_Y) if RES_Y < 1024 else max(cw * 2, chh)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False
sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 24
sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
sc.render.film_transparent = True; sc.render.resolution_x = 512; sc.render.resolution_y = RES_Y
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 1.6; so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(35), 0, math.radians(20))
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = max(span, span * RES_Y / 512)
vw, vh = (cam.ortho_scale, cam.ortho_scale * RES_Y / 512) if RES_Y <= 512 else (cam.ortho_scale * 512 / RES_Y, cam.ortho_scale)
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
zc = z0 + vh / 2
views = []
for k, (pos, rot) in enumerate((((0, -60, zc), (math.radians(90), 0, 0)), ((60, 0, zc), (math.radians(90), 0, math.radians(90))))):
    co.location = pos; co.rotation_euler = rot
    f = '/tmp/terr_cards_%s_%d.png' % (name, k); sc.render.filepath = f
    bpy.ops.render.render(write_still=True); views.append(f)
from PIL import Image
a = Image.open(views[0]).convert('RGBA'); b = Image.open(views[1]).convert('RGBA')
out = Image.new('RGBA', (1024, RES_Y)); out.paste(a, (0, 0)); out.paste(b, (512, 0))
out.save(OUTD + name + '.png')
meta = dict(name=name, source=os.path.basename(src), root=root, height_m=round(Hh, 3), crown_w_m=round(crown_w, 3), trunk_r_m=round(trunk_r, 3),
            card=dict(view_w_m=round(vw, 3), view_h_m=round(vh, 3), z_bottom_m=round(z0, 3), px=[1024, RES_Y]), tris_source=int(len(P)))
json.dump(meta, open(OUTD + name + '.json', 'w'), indent=1); print('CARD', json.dumps(meta))
