#!/usr/bin/env python3
"""Preview renders of a generated road glb inside the game's terrain (+ optional PLATEAU buildings).

    nice -n 10 python3 render_previews.py midtown            # all views in VIEWS[district]
    nice -n 10 python3 render_previews.py midtown roundabout # one view
Cameras are given in GODOT coords (x, y, z); Blender = (x, -z, y)."""
import sys, os, math, json
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TOKYO = '/home/claude/godot/game/world/tokyo'
VIEWS = {
 'midtown': {
   # name: (camera pos, look-at, focal mm, buildings?)
   'aerial':     ((-330, 420, 260), (-60, 8, -40), 24, False),
   'crossing':   ((-150.5, 9.6, 443.0), (-128, 8.2, 424), 22, True),
   'roundabout': ((130, 48, -425), (198, 8, -501), 26, False),
   'kerb':       ((-214, 9.3, 468), (-199, 7.9, 486), 26, True),
   'expressway': None,      # filled from the props file (first pillar)
   'hospital':   ((-30, 40, -40), (35, 8, -110), 24, True),
 }
}

def godot(v): return Vector((v[0], -v[2], v[1]))

def cull_buildings(district):
    """Preview only: remove PLATEAU building parts standing on the generated road footprint
    (the city plan deletes them; the game files still contain them)."""
    import bmesh, shapely, numpy as np
    from shapely.prepared import prep
    fn = os.path.join(HERE, 'work', district + '_footprint.wkb')
    if not os.path.exists(fn): return
    fp = prep(shapely.from_wkb(open(fn, 'rb').read()).buffer(-0.8))
    removed = 0
    for o in list(bpy.data.objects):
        if o.get('kind') != 'b' or o.type != 'MESH' or o.name.startswith('hosp'): continue
        if o.parent is not None and 'hosp' in o.parent.name.lower(): continue
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        M = o.matrix_world
        seen = set(); kill = []
        for f in bm.faces:
            if f.index in seen: continue
            comp = []; stack = [f]; seen.add(f.index)
            while stack:
                g = stack.pop(); comp.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen: seen.add(h.index); stack.append(h)
            vs = {v for g in comp for v in g.verts}
            pts = [M @ v.co for v in vs]
            cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
            inside = sum(1 for p in pts if fp.contains(shapely.Point(p.x, -p.y)))
            if fp.contains(shapely.Point(cx, -cy)) or inside > 0.3 * len(pts): kill += comp
        if kill:
            removed += len(kill)
            bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES')
            bm.to_mesh(o.data)
        bm.free()
    print('culled building faces', removed, flush=True)

def setup(district):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    # ground tiles (the game uses Asphalt012 tinted 0.82 on them; we use a neutral light paving grey)
    gmat = bpy.data.materials.new('ground'); gmat.use_nodes = True
    nt = gmat.node_tree; b = nt.nodes['Principled BSDF']
    img = bpy.data.images.load('/home/claude/godot/game/tex/plateau/Asphalt012_Color.jpg')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.25, 0.25, 0.25)
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.projection = 'BOX'
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = 0.55
    mix.inputs['B'].default_value = (0.20, 0.20, 0.19, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ti.inputs['Vector'])
    nt.links.new(ti.outputs['Color'], mix.inputs['A']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    bmat = bpy.data.materials.new('bldg'); bmat.use_nodes = True
    bb = bmat.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value = (0.62, 0.6, 0.57, 1); bb.inputs['Roughness'].default_value = 0.7
    for t in ('01', '11', '21'):
        for kind, mat in (('g', gmat), ('b', bmat)):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath='%s/%s%s.glb' % (TOKYO, kind, t))
            for o in set(bpy.data.objects) - before:
                if o.type == 'MESH':
                    o.data.materials.clear(); o.data.materials.append(mat)
                    o['kind'] = kind
    # hospital model for context
    if os.path.exists(TOKYO + '/hospital.glb'):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=TOKYO + '/hospital.glb')
        for o in set(bpy.data.objects) - before:
            if o.parent is None: o.location = godot((28.0, 8.45, -150.0))
            o['kind'] = 'b'
    cull_buildings(district)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'out', district + '_roads.glb'))
    # light + sky
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(35))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.55, 0.68, 0.85, 1); bg.inputs['Strength'].default_value = 0.55
    sc.render.engine = 'BLENDER_EEVEE'
    try:
        sc.eevee.taa_render_samples = 16
        sc.eevee.use_shadows = True
    except Exception: pass
    sc.render.resolution_x = 1280; sc.render.resolution_y = 720
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
    return sc

def shoot(sc, name, pos, tgt, lens, bldg, district):
    for o in bpy.data.objects:
        if o.get('kind') == 'b': o.hide_render = not bldg
    cam = bpy.data.cameras.new(name); cam.lens = lens; cam.clip_start = 0.1; cam.clip_end = 3000
    co = bpy.data.objects.new(name, cam); sc.collection.objects.link(co)
    co.location = godot(pos)
    d = godot(tgt) - co.location
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co
    out = os.path.join(HERE, 'previews', '%s_%s.png' % (district, name))
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print('RENDERED', out, flush=True)

if __name__ == '__main__':
    district = sys.argv[1] if len(sys.argv) > 1 else 'midtown'
    only = sys.argv[2:]
    views = dict(VIEWS[district])
    props = json.load(open(os.path.join(HERE, 'out', district + '_props.json')))
    if props['pillars']:
        p = props['pillars'][len(props['pillars']) // 2]['pos']
        top = props['pillars'][len(props['pillars']) // 2]['top']
        views['expressway'] = ((p[0] - 45, top + 9, p[2] + 40), (p[0], top - 2, p[2]), 24, False)
    sc = setup(district)
    for n, v in views.items():
        if v is None or (only and n not in only): continue
        shoot(sc, n, *v, district)
