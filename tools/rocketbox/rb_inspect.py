import bpy,sys
R='/home/claude/rb/repo/Assets/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=R+'Avatars/Adults/Male_Adult_12/Export/Male_Adult_12.fbx')
for o in bpy.data.objects:
    print(o.type,o.name,tuple(round(x,3) for x in o.dimensions),[m.name for m in o.data.materials] if o.type=='MESH' else '', len(o.data.polygons) if o.type=='MESH' else '')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
print('bones',len(arm.data.bones),[b.name for b in arm.data.bones][:70])
for m in bpy.data.materials:
    print('MAT',m.name,[n.image.name for n in m.node_tree.nodes if n.type=='TEX_IMAGE'] if m.node_tree else '')
n0=len(bpy.data.actions)
bpy.ops.import_scene.fbx(filepath=R+'Animations/all_animations_max_motextr_xy/m_walk_neutral_01.max.fbx')
for a in bpy.data.actions: print('ACT',a.name,a.frame_range)
print('scene fps',bpy.context.scene.render.fps)
