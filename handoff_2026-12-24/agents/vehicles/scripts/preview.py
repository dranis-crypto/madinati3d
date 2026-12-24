# render previews of a normalised vehicle: hero 3/4 front-left view + orthographic left side at 50 px/m (transparent) for the lineup
import bpy, sys, mathutils, math, os, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
glb, outdir = a[0], a[1]
vid = os.path.basename(glb)[:-4]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
c = (mn + mx) / 2; L = mx.y - mn.y; H = mx.z - mn.z
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.threads = 2
try: sc.cycles.use_denoising = True
except Exception: pass
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.62, 0.70, 0.80, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sun.data.angle = 0.1
sun.rotation_euler = (math.radians(50), 0, math.radians(-35)); sc.collection.objects.link(sun)
# ground (shadow catcher look: light asphalt grey)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0)); g = bpy.context.active_object
gm = bpy.data.materials.new('ground'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.32, 0.31, 1)
gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9; g.data.materials.append(gm)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
r = (mx - mn).length / 2
# hero: front-left = (+X, -Y)
cam.data.lens = 50; cam.data.clip_end = 500
d = Vector((1.0, -1.25, 0.55)).normalized()
cam.location = c + d * r * 3.1; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x = 800; sc.render.resolution_y = 500
sc.render.filepath = os.path.join(outdir, vid + '.png'); bpy.ops.render.render(write_still=True)
# side (left side, +X looking -X), orthographic, 50 px per metre, transparent, front (-Y) on the left of the image
g.hide_render = True; sc.render.film_transparent = True
cam.data.type = 'ORTHO'; PPM = 50
sc.render.resolution_x = int(math.ceil(L * PPM)) + 20; sc.render.resolution_y = int(math.ceil(H * PPM)) + 10
cam.data.ortho_scale = max(sc.render.resolution_x, sc.render.resolution_y) / PPM
cam.location = Vector((mx.x + 20, c.y, c.z)); cam.rotation_euler = (math.radians(90), 0, math.radians(90))
cam.data.shift_y = 0
sc.cycles.samples = 16
sc.render.filepath = os.path.join(outdir, 'side', vid + '.png'); bpy.ops.render.render(write_still=True)
json.dump({'L': L, 'H': H, 'W': mx.x - mn.x}, open(os.path.join(outdir, 'side', vid + '.json'), 'w'))
