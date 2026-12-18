import bpy,collections
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player.blend')
for o in bpy.data.objects:
    if o.type!='MESH':continue
    c=collections.Counter()
    vg={g.index:g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups:
            if g.weight>.2:c[vg[g.group]]+=1
    print(o.name,len(o.data.vertices),c.most_common(8))
