# Build a library of real-size props (metres, Z up, origin at bottom centre unless noted) from the Sketchfab downloads.
import bpy, mathutils, math
D = '/home/claude/sf/dl/'
bpy.ops.wm.read_factory_settings(use_empty=True)
LIB = {}
def load(f):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=D + f)
    return [o for o in bpy.data.objects if o not in before]
def alive(o):
    try: o.name; return True
    except ReferenceError: return False
def make(name, objs, size=None, axis=2, scale=None, rotz=0.0, decimate=None, origin='bottom', keep=None):
    objs = [o for o in objs if alive(o)]
    ms = [o for o in objs if o.type == 'MESH' and (keep is None or keep(o))]
    mws = {o.name: o.matrix_world.copy() for o in ms}
    for o in ms:
        o.parent = None
    for o in ms: o.matrix_world = mws[o.name]
    for o in [o for o in objs if o not in ms]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    bpy.ops.object.make_single_user(object=True, obdata=True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join(); ob = bpy.context.object; ob.name = name
    pts = [mathutils.Vector(v.co) for v in ob.data.vertices]
    mn = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    k = scale if scale else size / (mx - mn)[axis]
    c = (mn + mx) / 2
    if origin == 'bottom': piv = mathutils.Vector((c.x, c.y, mn.z))
    elif origin == 'top': piv = mathutils.Vector((c.x, c.y, mx.z))
    else: piv = origin
    M = mathutils.Matrix.Rotation(rotz, 4, 'Z') @ mathutils.Matrix.Scale(k, 4) @ mathutils.Matrix.Translation(-piv)
    ob.data.transform(M)
    if decimate:
        md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = decimate; bpy.ops.object.modifier_apply(modifier='d')
    ob.data.update(); LIB[name] = ob
    pts = [v.co for v in ob.data.vertices]
    print('PROP', name, len(ob.data.polygons), [round(max(p[i] for p in pts) - min(p[i] for p in pts), 2) for i in range(3)], 'k=%.4f' % k)
    return ob
make('P_Bed', load('hospital_bed.glb'), 1.95, 0)
cm = load('bed_curtain_monitor.glb')
mon = [o for o in cm if o.type == 'MESH' and o.name in ('defaultMaterial', 'defaultMaterial.001')]
rest = [o for o in cm if o not in mon]
make('P_VitalMon', mon, 1.45, 2)
make('P_Curtains', rest, 2.3, 2)
make('P_BedTable', load('bedside_table.glb'), 1.05, 2)
make('P_Stretcher', load('stretcher.glb'), 2.0, 0)
eq = load('med_equipment_set.glb')
grp = lambda key: [o for o in eq if alive(o) and o.type == 'MESH' and key in o.name]
make('P_ORTable', grp('OP_Bett'), scale=0.4)
make('P_ORLight', grp('Oplicht'), scale=0.4, origin='top')
make('P_ORCart', grp('Schiebewagen'), scale=0.4)
make('P_ORTower', grp('Computer'), scale=0.4, decimate=0.3)
for o in eq:
    if alive(o) and o.name not in LIB: bpy.data.objects.remove(o, do_unlink=True)
make('P_ECG', load('ecg_monitor.glb'), 1.45, 2, decimate=0.5)
make('P_HeartMon', load('heart_monitor.glb'), 0.42, 2)
make('P_Cart', load('medical_cart.glb'), 0.95, 2, decimate=0.6)
iv = load('iv_drip.glb')
make('P_IV', iv, 2.0, 2, keep=lambda o: 'IV' in o.name)
make('P_Wheelchair', load('wheelchair.glb'), 0.95, 2)
make('P_Cupboard', load('medicine_cupboard.glb'), 0.66, 2)
make('P_SurgChair', load('surgery_chair.glb'), 1.1, 2, decimate=0.6)
make('P_Ultrasound', load('ultrasound.glb'), 1.4, 2, decimate=0.3)
doc = load('doctors_office_assets.glb')
dm = [o for o in doc if o.type == 'MESH']
cab = [o for o in dm if alive(o) and (o.matrix_world @ mathutils.Vector(o.bound_box[0]) + o.matrix_world @ mathutils.Vector(o.bound_box[6])).x / 2 < -0.1]
for o in [o for o in doc if alive(o) and o not in cab]: bpy.data.objects.remove(o, do_unlink=True)
make('P_GlassCabinet', cab, 1.75, 2)
dd = load('metal_double_doors.glb')
make('P_DDFrame', [o for o in dd if alive(o) and 'frame' in o.name], scale=0.2, rotz=math.pi / 2, origin=mathutils.Vector((-0.38, 0, 0)))
make('P_DDLeafA', [o for o in dd if alive(o) and o.name.startswith('door1')], scale=0.2, rotz=math.pi / 2, origin=mathutils.Vector((-0.25, -5.1, 0)))
make('P_DDLeafB', [o for o in dd if alive(o) and o.name.startswith('door2')], scale=0.2, rotz=math.pi / 2, origin=mathutils.Vector((-0.25, 5.1, 0)))
hd = []
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=D + 'hospital_door/scene.gltf'); hd = [o for o in bpy.data.objects if o not in before]
make('P_DoorLeaf', hd, scale=2.1 / 1230.0, origin=mathutils.Vector((0, 0, 0)), keep=lambda o: 'Frame' not in o.name or True)
el = load('elevator.glb')
make('P_LiftFront', el, scale=1.25, keep=lambda o: o.name not in ('Object_22', 'Object_23') and o.name not in ('Object_6', 'Object_7', 'Object_8', 'Object_9', 'Object_10', 'Object_11', 'Object_4', 'Object_36', 'Object_37', 'Object_38', 'Object_40'))
rd = load('roll_door.glb')
make('P_RollDoor', rd, scale=1.0, origin='top', keep=lambda o: 'RollingDoor' in o.name, decimate=0.25)

PH = '/home/claude/assets/ph/'
def loadph(a):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=PH + a + '/' + a + '_1k.gltf'); return [o for o in bpy.data.objects if o not in before]
make('P_Lamp', loadph('street_lamp_01'), 6.0, 2, decimate=0.4)
make('P_Bollard', loadph('street_lamp_02'), 1.0, 2, decimate=0.5)
seat = loadph('modular_street_seating')
make('P_Bench', seat, scale=1.0, keep=lambda o: o.name in ('seat', 'seat_back', 'back_support_l', 'back_support_r', 'legs_single', 'legs_double', 'arm_rest_01', 'crossbar', 'suspended_support_01'))
make('P_Bin', loadph('metal_trash_can'), scale=1.0, keep=lambda o: 'rust' not in o.name)
make('P_Planter', loadph('planter_box_02'), scale=1.0)
make('P_Barrier', loadph('concrete_road_barrier'), scale=1.0, keep=lambda o: True, decimate=0.2)
# shrink textures to 512
for im in bpy.data.images:
    if im.size[0] > 512:
        im.scale(512, int(512 * im.size[1] / im.size[0]))
for o in list(bpy.data.objects):
    if alive(o) and o.name not in LIB: bpy.data.objects.remove(o, do_unlink=True)
for im in bpy.data.images: im.pack()
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/sf/props_lib.blend')
print('SAVED', len(LIB))
