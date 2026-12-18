import bpy, addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
RIG=bpy.data.objects['Human.rig']
for o in list(bpy.data.objects):
    if 'teeth' in o.name or 'tongue' in o.name: bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects:
    if o.type!='MESH': continue
    keep = o.name in ('Shirt','Collar','Human')
    for m in list(o.modifiers):
        if (m.type=='SUBSURF' and not keep) or (m.type=='SOLIDIFY' and o.name in ('Shirt','Jeans','Collar','Hair','Beard')): o.modifiers.remove(m)
    if o.name=='Human' and not any(m.type=='SUBSURF' for m in o.modifiers):
        o.modifiers.new('sub','SUBSURF').levels=1
    for p in o.data.polygons: p.use_smooth = o.name not in ('Guitar',)
    if o.name in ('Shoes','Guitar'):
        d=o.modifiers.new('dec','DECIMATE'); d.ratio={'Shoes':.5,'Guitar':.4}[o.name]
        bpy.context.view_layer.objects.active=o
        while o.modifiers[0].name!='dec': bpy.ops.object.modifier_move_up(modifier='dec')
# simple principled colours survive glTF: replace node mixes by their average colour
for m in bpy.data.materials:
    if not m.node_tree: continue
    p=m.node_tree.nodes.get('Principled BSDF')
    if not p: continue
    for l in list(p.inputs['Base Color'].links):
        n=l.from_node
        if n.type=='MIX':
            c=[(a+b)/2 for a,b in zip(n.inputs[6].default_value[:3],n.inputs[7].default_value[:3])]
            m.node_tree.links.remove(l); p.inputs['Base Color'].default_value=(*c,1)
RIG.animation_data.action=None
bpy.ops.export_scene.gltf(filepath='/home/claude/char/player.glb', export_format='GLB', export_apply=True, export_animations=True,
    export_animation_mode='NLA_TRACKS', export_skins=True, export_morph=False, export_yup=True, export_force_sampling=True, export_frame_step=1)
print('DONE')
