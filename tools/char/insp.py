import bpy,addon_utils
addon_utils.enable('bl_ext.user_default.mpfb',default_set=True)
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/human.blend')
h=bpy.data.objects['Human'];r=bpy.data.objects['Human.rig']
print('BONES',[b.name for b in r.data.bones])
print('VG',[g.name for g in h.vertex_groups][:120])
print('MODS',[(m.name,m.type) for m in h.modifiers])
print('MATS',[m.name for m in h.data.materials])
