import bpy,sys,os,addon_utils,importlib,math
addon_utils.enable('bl_ext.user_default.mpfb',default_set=True)
M='bl_ext.user_default.mpfb.services.'
HS=importlib.import_module(M+'humanservice').HumanService
info=HS._create_default_human_info_dict()
info['phenotype'].update({'gender':1.0,'age':0.5,'muscle':0.6,'weight':0.56,'proportions':0.6,'height':0.55})
info['phenotype']['race']={'caucasian':0.72,'african':0.14,'asian':0.14}
info['rig']='game_engine';info['skin_material_type']='LAYERED';info['eyes']='high-poly/high-poly.mhclo'
st=HS.get_default_deserialization_settings();st['subdiv_levels']=1
for o in list(bpy.data.objects):bpy.data.objects.remove(o)
h=HS.deserialize_from_dict(info,st)
print('BASEMESH',h.name,len(h.data.vertices),[o.name for o in bpy.data.objects],h.dimensions[:])
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/human.blend')
