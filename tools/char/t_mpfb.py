import bpy,sys,os,addon_utils
p=bpy.utils.user_resource('EXTENSIONS',path='user_default',create=True);print('ext dir',p)
dst=os.path.join(p,'mpfb')
if not os.path.exists(dst):os.symlink('/home/claude/char/mpfb2/src/mpfb',dst)
bpy.ops.extensions.repo_refresh_all() if hasattr(bpy.ops.extensions,'repo_refresh_all') else None
m=addon_utils.enable('bl_ext.user_default.mpfb',default_set=True,handle_error=lambda e:print('ERR',e))
print('enabled',m)
import importlib;HS=importlib.import_module('bl_ext.user_default.mpfb.services.humanservice').HumanService
h=HS.create_human(mask_helpers=True,detailed_helpers=True,extra_vertex_groups=True,feet_on_ground=True,scale=0.1)
print('human',h.name,len(h.data.vertices),h.dimensions[:])
