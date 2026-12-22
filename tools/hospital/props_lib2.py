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
    elif origin == 'centre': piv = c
    else: piv = origin
    M = mathutils.Matrix.Rotation(rotz, 4, 'Z') @ mathutils.Matrix.Scale(k, 4) @ mathutils.Matrix.Translation(-piv)
    ob.data.transform(M)
    if decimate:
        md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = decimate; bpy.ops.object.modifier_apply(modifier='d')
    ob.data.update(); LIB[name] = ob
    pts = [v.co for v in ob.data.vertices]
    print('PROP', name, len(ob.data.polygons), [round(max(p[i] for p in pts) - min(p[i] for p in pts), 2) for i in range(3)], 'k=%.4f' % k)
    return ob

PH = '/home/claude/assets/ph/'
def loadph(a):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=PH + a + '/' + a + '_1k.gltf'); return [o for o in bpy.data.objects if o not in before]
def biggest(objs):
    ms = [o for o in objs if alive(o) and o.type == 'MESH']
    def h(o):
        ws = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]; return max(w.z for w in ws) - min(w.z for w in ws)
    b = max(ms, key=h); return [b]
# --- offices
make('P_OfficeChair', load('office_chair.glb'), 1.12, 2, decimate=0.3)
make('P_PC', load('pc_setup.glb'), scale=1.0, keep=lambda o: 'Plane' not in o.name)
make('P_ExecDesk', load('exec_desk.glb'), 0.76, 2)
make('P_Desk', load('office_desk.glb'), scale=1.0)
lc = load('leather_chair.glb'); make('P_LeatherChair', [o for o in lc if alive(o) and o.name != 'Object_4'], 1.18, 2, decimate=0.4)
make('P_ArmChair', loadph('modern_arm_chair_01'), scale=1.0, decimate=0.5)
make('P_Sofa', loadph('sofa_02'), scale=1.0)
make('P_CoffeeTable', loadph('modern_coffee_table_01'), scale=1.0)
make('P_RoundCoffee', loadph('coffee_table_round_01'), scale=1.0)
make('P_SideTable', loadph('side_table_01'), scale=1.0)
make('P_Plant1', loadph('potted_plant_01'), scale=1.0, decimate=0.06)
make('P_Plant4', loadph('potted_plant_04'), scale=1.0)
make('P_Pachira', biggest(loadph('pachira_aquatica_01')), scale=1.0, decimate=0.5)
make('P_Frame', loadph('hanging_picture_frame_02'), scale=1.0, origin='centre')
make('P_Credenza', loadph('modern_wooden_cabinet'), scale=1.0, decimate=0.3)
make('P_ShelfUnit', loadph('drawer_cabinet'), scale=1.0, decimate=0.3)
make('P_SteelShelf', loadph('steel_frame_shelves_01'), 2.0, 2)
make('P_Screen', loadph('projector_screen'), scale=1.0, decimate=0.5)
make('P_MeetChair', loadph('dining_chair_02'), scale=1.0, decimate=0.15)
make('P_BarStool', loadph('bar_chair_round_01'), scale=1.0, decimate=0.25)
make('P_CafeTable', loadph('round_wooden_table_01'), scale=1.0, decimate=0.5)
make('P_WetSign', loadph('WetFloorSign_01'), scale=1.0)
make('P_Lounge', loadph('mid_century_lounge_chair'), scale=1.0)
make('P_DeskLamp', loadph('desk_lamp_arm_01'), scale=1.0, decimate=0.2)
make('P_Laptop', loadph('classic_laptop'), scale=1.0, decimate=0.3)
make('P_Clock', loadph('wall_clock'), scale=1.0, origin='centre')
make('P_Vase', loadph('ceramic_vase_01'), scale=1.0, decimate=0.3)
make('P_StoreCart', loadph('industrial_storage_cart'), scale=1.0, decimate=0.3)
# --- gym
make('P_Treadmill', load('treadmill.glb'), 1.45, 2)
make('P_InclineBench', load('incline_bench.glb'), 1.15, 2)
make('P_DumbRack', load('dumbbell_rack.glb'), scale=1.0, keep=lambda o: 'Box001' not in o.name, decimate=0.5)
make('P_SquatRack', load('squat_rack.glb'), 2.1, 2)
# --- lockers (one closed locker column)
lk = load('lockers.glb'); make('P_Locker', [o for o in lk if alive(o) and o.name.startswith('02')], scale=1.0, decimate=0.4)

# --- modern hospital room kit (UgurYksk, CC BY): tiny scale -> x5
hr = load('hospital_room.glb')
def hpart(*names): return [o for o in hr if alive(o) and any(o.name.startswith(n) for n in names)]
make('P_HBed', hpart('Bed-material'), scale=5.0)
make('P_HIV', hpart('IvPole-material', 'Serum-material'), scale=5.0, decimate=0.4)
make('P_HMachine', hpart('Machine-material', 'Machine_O-material'), scale=5.0, decimate=0.5)
make('P_HOxygen', hpart('OxygenTube-material'), scale=5.0, decimate=0.4)
make('P_HCabinet', hpart('Cabinet1-material', 'Cabinet1DoorGlass-material', 'Cabinet1Door-material'), scale=5.0)
make('P_HTable', hpart('FoodTable-material'), scale=5.0, decimate=0.5)
make('P_HCurtain', hpart('Curtain-material'), scale=5.0)
make('P_HChair', hpart('Chair-material'), scale=5.0, decimate=0.5)
make('P_HTv', hpart('TvSystm-material', 'Tv-material'), scale=5.0)
for im in bpy.data.images:
    if im.size[0] > 512: im.scale(512, int(512 * im.size[1] / im.size[0]))
for o in list(bpy.data.objects):
    if alive(o) and o.name not in LIB: bpy.data.objects.remove(o, do_unlink=True)
for im in bpy.data.images: im.pack()
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/sf/props_lib2.blend')
print('SAVED', len(LIB))
