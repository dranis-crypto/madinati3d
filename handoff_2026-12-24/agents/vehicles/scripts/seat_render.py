# X-ray side view of a vehicle with a stick-figure driver built from cfg/seat_calib.json (checks SEAT / PEDAL / wheel / door)
import bpy, sys, json, math, bmesh
from mathutils import Vector
R = '/home/claude/agents/vehicles'
a = sys.argv[sys.argv.index('--') + 1:]
cal = json.load(open(R + '/cfg/seat_calib.json'))
def g2b(v): return Vector((v[0], -v[2], v[1]))
for vid in a:
    c = cal[vid]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{R}/out/{vid}.glb')
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 640; sc.render.resolution_y = 400
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_xray = True; sh.xray_alpha = 0.35
    for o in bpy.data.objects:
        if o.type == 'MESH': o.color = (0.55, 0.6, 0.7, 1)
    seat = Vector(c['seat']); ped = Vector(c['pedal']); root2c = 0.733
    hips = seat + Vector((0, root2c + 0.10, -0.05)); knee = hips + Vector((0, 0.03, 0.45)) if c['class'] != 'bike' else hips + Vector((0, -0.25, 0.30))
    ankle = seat + ped + Vector((0, 0, 0)); sh_ = hips + Vector((0, 0.55, -0.10 if c['class'] != 'bike' else 0.15)); head = hips + Vector((0, 0.80, -0.12 if c['class'] != 'bike' else 0.25))
    hand = Vector(c['wheel_centre']) if c.get('wheel_centre') else sh_ + Vector((0, -0.1, 0.5))
    door = Vector(c['door'])
    def tube(p0, p1, r=0.05, col=(0.9, 0.1, 0.1, 1)):
        p0, p1 = g2b(p0), g2b(p1); d = p1 - p0
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(p0 + p1) / 2)
        o = bpy.context.active_object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.color = col; o.show_in_front = True
    def ball(p, r, col=(0.9, 0.1, 0.1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=g2b(p)); o = bpy.context.active_object; o.color = col; o.show_in_front = True
    tube(hips, knee); tube(knee, ankle); tube(hips, sh_); tube(sh_, hand, 0.035); ball(head, 0.11); ball(hips, 0.08)
    ball(seat, 0.05, (0.1, 0.8, 0.1, 1)); ball(door, 0.08, (0.1, 0.3, 0.9, 1))
    st = json.load(open(f'{R}/out/{vid}.stats.json'))['dims_m']; L, H = st['length'], st['height']
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(L, H * 1.6) * 1.08
    cam.location = (20, 0, H / 2); cam.rotation_euler = (math.radians(90), 0, math.radians(90))
    sc.render.filepath = f'{R}/previews/seats/{vid}.png'; bpy.ops.render.render(write_still=True)
