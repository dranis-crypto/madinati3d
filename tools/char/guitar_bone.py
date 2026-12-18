# Give the guitar (and its strap) its own bone hanging from the upper back, so the game can let it swing.
import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R = bpy.data.objects['Human.rig']; G = bpy.data.objects['Guitar']
bb = [G.matrix_world @ Vector(c) for c in G.bound_box]
cen = sum(bb, Vector()) / 8
sp = R.data.bones['spine_03']
top = Vector((cen.x, cen.y, (R.matrix_world @ sp.tail_local).z + .06)); low = Vector((cen.x, cen.y, min(p.z for p in bb) + .2))
bpy.context.view_layer.objects.active = R; bpy.ops.object.mode_set(mode='EDIT')
eb = R.data.edit_bones.get('guitar') or R.data.edit_bones.new('guitar'); eb.head = top; eb.tail = low; eb.parent = R.data.edit_bones['spine_03']
bpy.ops.object.mode_set(mode='OBJECT')
for o in (G, bpy.data.objects['Strap']):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    vg = o.vertex_groups.new(name='guitar' if o is G else 'spine_03'); vg.add(range(len(o.data.vertices)), 1.0, 'REPLACE')
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player_anim.blend'); print('DONE', top, low)
