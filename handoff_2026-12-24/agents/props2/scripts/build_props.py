"""Build the Madinati3D road props (own work, CC0) + the roundabout monument
(Poly Haven bronze_whale_statue, CC0, on an own-work plinth/basin).

Run:  cd /tmp && python3 -I /home/claude/agents/props2/scripts/build_props.py [prop ...]
Conventions (all props): metres, origin = base centre on the ground, front = Blender -Y
(= Godot +Z after the glTF Y-up conversion), Blender Z up.
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFilter

ROOT = '/home/claude/agents/props2'
TEX, OUT, PRE = f'{ROOT}/tex', f'{ROOT}/glb', f'{ROOT}/previews'
DL = f'{ROOT}/dl'
for d in (TEX, OUT, PRE): os.makedirs(d, exist_ok=True)
TAU = math.tau

# ------------------------------------------------------------------ textures
# palette swatches: (name, albedo sRGB, roughness, metallic). 4x4 grid of 64 px in a 256 px image.
SW = [('pole_anthracite', (58, 63, 67), 0.42, 0.0),     # powder-coated steel, RAL 7016-like
      ('housing_black', (24, 24, 25), 0.50, 0.0),       # polycarbonate signal housing
      ('lum_grey', (112, 116, 120), 0.38, 0.0),        # powder-coated die-cast aluminium luminaire
      ('galvanised', (156, 158, 156), 0.42, 0.85),      # hot-dip galvanised steel
      ('backboard_black', (14, 14, 14), 0.78, 0.0),
      ('visor_inner', (8, 8, 8), 0.92, 0.0),
      ('button_yellow', (214, 170, 32), 0.45, 0.0),
      ('steel_dark', (72, 72, 74), 0.40, 0.9),
      ('border_white', (225, 225, 220), 0.45, 0.0)]
SWI = {s[0]: i for i, s in enumerate(SW)}

def sw_uv(name):
    i = SWI[name]; c, r = i % 4, i // 4
    return ((c + 0.5) / 4, 1 - (r + 0.5) / 4)

def make_textures():
    alb = Image.new('RGB', (256, 256), (128, 128, 128)); orm = Image.new('RGB', (256, 256), (255, 128, 0))
    da, do = ImageDraw.Draw(alb), ImageDraw.Draw(orm)
    for i, (n, col, r, m) in enumerate(SW):
        c, rr = i % 4, i // 4; box = [c * 64, rr * 64, c * 64 + 63, rr * 64 + 63]
        da.rectangle(box, fill=col); do.rectangle(box, fill=(255, int(r * 255), int(m * 255)))
    alb.save(f'{TEX}/palette_albedo.png'); orm.save(f'{TEX}/palette_orm.png')
    # lens atlas 128 x 384: top cell red, middle amber, bottom green (image top = v 1)
    cols = [(190, 20, 18), (235, 140, 10), (20, 190, 110)]
    def lens(lit_mask, emissive):
        im = Image.new('RGB', (128, 384), (0, 0, 0)); d = ImageDraw.Draw(im)
        for k, col in enumerate(cols):
            cy = 64 + k * 128
            on = lit_mask[k]
            if emissive:
                base = col if on else (0, 0, 0)
            else:
                base = tuple(int(v * 0.22 + 6) for v in col)     # unlit tinted polycarbonate
            d.ellipse([2, cy - 62, 126, cy + 62], fill=base)
            for rr in range(8, 62, 7):                          # fresnel / LED-matrix rings
                sh = tuple(max(0, min(255, int(v * (0.80 if (rr // 7) % 2 else 1.05)))) for v in base)
                d.ellipse([64 - rr, cy - rr, 64 + rr, cy + rr], outline=sh, width=2)
        return im.filter(ImageFilter.GaussianBlur(0.6))
    lens((0, 0, 0), False).save(f'{TEX}/lens_albedo.png')
    for nm, m in (('red', (1, 0, 0)), ('amber', (0, 1, 0)), ('green', (0, 0, 1)), ('red_amber', (1, 1, 0))):
        lens(m, True).save(f'{TEX}/lens_emit_{nm}.png')

# ------------------------------------------------------------------ scene helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im

def mat_basic(name, col, rough, metal=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_strength
    return m

def mat_tex(name, albedo, orm=None, rough=None, normal=None, metal=0.0, closest=False, emit_img=None):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(albedo)
    if closest: t.interpolation = 'Closest'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if orm:
        o = nt.nodes.new('ShaderNodeTexImage'); o.image = img(orm, True)
        if closest: o.interpolation = 'Closest'
        s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(o.outputs['Color'], s.inputs['Color'])
        nt.links.new(s.outputs['Green'], b.inputs['Roughness']); nt.links.new(s.outputs['Blue'], b.inputs['Metallic'])
    else:
        b.inputs['Metallic'].default_value = metal
        if rough is None: b.inputs['Roughness'].default_value = 0.5
        elif isinstance(rough, str):
            r = nt.nodes.new('ShaderNodeTexImage'); r.image = img(rough, True)
            nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
        else: b.inputs['Roughness'].default_value = rough
    if normal:
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(normal, True)
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if emit_img:
        e = nt.nodes.new('ShaderNodeTexImage'); e.image = img(emit_img)
        nt.links.new(e.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 6.0
    return m

class Builder:
    """Accumulates geometry in one bmesh with a UV layer and per-face material index."""
    def __init__(self, mats):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap'); self.mats = mats
        self.smooth_faces = set()

    def _faces(self, verts_idx_lists, coords, mat, uvfun=None, smooth=False):
        vs = [self.bm.verts.new(c) for c in coords]
        out = []
        for fl in verts_idx_lists:
            try: f = self.bm.faces.new([vs[i] for i in fl])
            except ValueError: continue
            f.material_index = mat; f.smooth = smooth; out.append(f)
            for l in f.loops:
                l[self.uv].uv = uvfun(l.vert.co, f) if uvfun else (0.5, 0.5)
        return out

    def sw(self, name):
        u = sw_uv(name); return lambda co, f: u

    def tube(self, pts, radii, segs, mat, uvfun, cap0=True, cap1=True, smooth=True):
        """Tube along a polyline (parallel-transport frames)."""
        pts = [Vector(p) for p in pts]; n = len(pts)
        if isinstance(radii, (int, float)): radii = [radii] * n
        tang = []
        for i in range(n):
            a = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; tang.append(a.normalized())
        ref = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
        N = tang[0].cross(ref).normalized(); coords = []
        for i in range(n):
            if i:
                axis = tang[i - 1].cross(tang[i])
                if axis.length > 1e-6:
                    ang = tang[i - 1].angle(tang[i]); N = Matrix.Rotation(ang, 3, axis.normalized()) @ N
            B = tang[i].cross(N)
            scale = 1.0
            if 0 < i < n - 1:     # mitre: keep wall thickness through bends
                d0 = (pts[i] - pts[i - 1]).normalized(); d1 = (pts[i + 1] - pts[i]).normalized()
                c = max(0.5, math.cos(d0.angle(d1) / 2)); scale = 1 / c
            for k in range(segs):
                a = TAU * k / segs
                coords.append(pts[i] + radii[i] * (math.cos(a) * N + math.sin(a) * B) * (1 if scale == 1 else 1))
        faces = []
        for i in range(n - 1):
            for k in range(segs):
                k2 = (k + 1) % segs
                faces.append([i * segs + k, i * segs + k2, (i + 1) * segs + k2, (i + 1) * segs + k])
        if cap0: faces.append(list(range(segs))[::-1])
        if cap1: faces.append([(n - 1) * segs + k for k in range(segs)])
        fs = self._faces(faces, coords, mat, uvfun, smooth)
        for f in fs:
            if len(f.verts) == segs: f.smooth = False
        return fs

    def box(self, center, size, mat, uvfun, rot_z=0.0):
        cx, cy, cz = center; sx, sy, sz = (s / 2 for s in size)
        R = Matrix.Rotation(rot_z, 3, 'Z')
        c = [Vector(center) + R @ Vector((x * sx, y * sy, z * sz)) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        faces = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]
        return self._faces(faces, c, mat, uvfun)

    def bevel_box(self, center, size, r, mat, uvfun):
        """Box with chamfered vertical edges (8-sided footprint)."""
        cx, cy, cz = center; sx, sy, sz = (s / 2 for s in size)
        ring = [(sx - r, -sy), (sx, -sy + r), (sx, sy - r), (sx - r, sy), (-sx + r, sy), (-sx, sy - r), (-sx, -sy + r), (-sx + r, -sy)]
        coords = [Vector((cx + x, cy + y, cz + z)) for z in (-sz, sz) for x, y in ring]
        faces = [list(range(8))[::-1], list(range(8, 16))]
        for k in range(8):
            k2 = (k + 1) % 8; faces.append([k, k2, 8 + k2, 8 + k])
        return self._faces(faces, coords, mat, uvfun)

    def disc(self, center, r, segs, normal_axis, mat, uvfun):
        """Flat disc facing -Y (normal_axis='-Y') or +Y."""
        cx, cy, cz = center; coords = [Vector(center)]
        for k in range(segs):
            a = TAU * k / segs; coords.append(Vector((cx + r * math.cos(a), cy, cz + r * math.sin(a))))
        faces = [[0, 1 + k, 1 + (k + 1) % segs] for k in range(segs)]
        if normal_axis == '+Y': faces = [f[::-1] for f in faces]
        return self._faces(faces, coords, mat, uvfun)

    def to_object(self, name, sharp_angle=40):
        me = bpy.data.meshes.new(name); self.bm.normal_update(); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        me.set_sharp_from_angle(angle=math.radians(sharp_angle))
        return ob

def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)

def remove_unused_slots(ob):
    used = {p.material_index for p in ob.data.polygons}
    assert used == set(range(len(ob.data.materials))), (ob.name, used)

def export(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_image_format='AUTO',
                              export_cameras=False, export_lights=False, export_extras=False)

# ------------------------------------------------------------------ preview
def preview(objs, name, view=(-1.0, -1.6, 0.55), res=(768, 1024), light_mats=()):
    sc = bpy.context.scene
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    ctr = (lo + hi) / 2; size = (hi - lo)
    # ground
    bpy.ops.mesh.primitive_plane_add(size=max(size.x, size.y, size.z) * 6, location=(ctr.x, ctr.y, 0))
    g = bpy.context.active_object; g.data.materials.append(mat_basic('ground', (0.32, 0.32, 0.31), 0.9))
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
    asp = res[0] / res[1]
    v = Vector(view).normalized()
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co)
    co.location = ctr + v * (size.length * 3)
    co.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()
    # fit: project bbox corners onto the camera plane
    Rinv = co.rotation_euler.to_matrix().inverted(); xs, ys = [], []
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                p = Rinv @ (Vector((x, y, z)) - co.location); xs.append(p.x); ys.append(p.y)
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    cam.ortho_scale = max(w, h * asp) * 1.12 if asp < 1 else max(w / asp, h) * asp * 1.12
    cam.ortho_scale = max(w * 1.12, h * 1.12 * asp) if asp >= 1 else max(w * 1.12 / 1, h * 1.12) * (1 if h * asp < w else 1)
    # recompute explicitly: ortho_scale is the larger sensor dimension
    need_w, need_h = w * 1.12, h * 1.12
    cam.ortho_scale = max(need_w, need_h * asp) if asp >= 1 else max(need_w / asp, need_h)
    cam.clip_end = size.length * 10
    sc.camera = co
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.5; sun.angle = math.radians(2)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    world = bpy.data.worlds.new('w'); sc.world = world
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.65, 0.8, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.device = 'CPU'
    try: sc.cycles.use_denoising = True
    except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    sc.render.filepath = f'{PRE}/{name}.png'
    bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------ props
def signal_head(B, base, lens_mat, pal, with_board=True):
    """European 3-aspect head, 200 mm lenses, front facing -Y. base = (x, y, z) centre of housing back."""
    x, y, z = base
    W, H, D = 0.30, 0.86, 0.20
    hy = y - D / 2
    B.bevel_box((x, hy, z), (W, D, H), 0.035, pal, B.sw('housing_black'))
    if with_board:   # contrast backboard with white retro-reflective border (EU 2010s practice)
        B.box((x, y + 0.012, z), (0.58, 0.012, 1.14), pal, B.sw('backboard_black'))
        B.box((x, y + 0.019, z), (0.60, 0.002, 1.16), pal, B.sw('border_white'))
    fy = y - D - 0.002
    for k, dz in enumerate((0.27, 0.0, -0.27)):       # red, amber, green top to bottom
        cz = z + dz; v0 = 1 - (k + 1) / 3
        def uvf(co, f, cz=cz, v0=v0):
            return (0.5 + (co.x - x) / 0.22, v0 + (0.5 + (co.z - cz) / 0.22) / 3)
        B.disc((x, fy, cz), 0.105, 20, '-Y', lens_mat, uvf)
        # bezel ring around lens
        B.tube([(x, fy + 0.004, cz), (x, fy - 0.010, cz)], 0.118, 20, pal, B.sw('housing_black'), cap0=False, cap1=False)
        # visor: upper 3/5 of a cylinder, double-walled so it is visible from both sides
        segs = 10; a0, a1 = math.radians(-20), math.radians(200)
        L = 0.20; r_o, r_i = 0.128, 0.120
        coords = []
        for r in (r_o, r_i):
            for s in range(segs + 1):
                a = a0 + (a1 - a0) * s / segs
                for yy in (fy - 0.008, fy - 0.008 - L):
                    coords.append(Vector((x + r * math.cos(a), yy, cz + r * math.sin(a))))
        faces = []
        nring = (segs + 1) * 2
        for s in range(segs):
            o, i_ = s * 2, nring + s * 2
            faces.append([o, o + 1, o + 3, o + 2])                 # outer
            faces.append([i_ + 2, i_ + 3, i_ + 1, i_])             # inner (reversed)
        faces.append([nring - 2, nring - 1, 2 * nring - 1, 2 * nring - 2][::-1])   # end strips
        faces.append([0, nring, nring + 1, 1])
        for s in range(segs):                                       # front rim
            faces.append([s * 2 + 1, nring + s * 2 + 1, nring + s * 2 + 3, s * 2 + 3])
        fs = B._faces(faces, coords, pal, B.sw('visor_inner'), smooth=True)

def build_traffic_light(mast=False):
    reset()
    pal = mat_tex('PR_Palette', f'{TEX}/palette_albedo.png', orm=f'{TEX}/palette_orm.png', closest=True)
    lens = mat_tex('TL_Lens', f'{TEX}/lens_albedo.png', rough=0.15)
    B = Builder([pal, lens]); P, LZ = 0, 1
    if not mast:
        H = 3.6
        B.tube([(0, 0, 0), (0, 0, 0.06)], 0.13, 16, P, B.sw('galvanised'), cap0=False)            # base flange
        B.tube([(0, 0, 0.06), (0, 0, H)], [0.065, 0.055], 16, P, B.sw('pole_anthracite'), cap0=False)
        B.tube([(0, 0, H), (0, 0, H + 0.03)], [0.06, 0.03], 16, P, B.sw('pole_anthracite'), cap0=False)
        # side-mount brackets + head (centre 2.85 m, bottom of backboard 2.28 m)
        for bz in (2.55, 3.15):
            B.box((0, -0.10, bz), (0.05, 0.16, 0.05), P, B.sw('steel_dark'))
        signal_head(B, (0, -0.17, 2.85), LZ, P)
        # pedestrian push-button unit at 1.1 m on the kerb side (+X is the driver's right)
        B.bevel_box((0.0, -0.09, 1.10), (0.11, 0.06, 0.22), 0.015, P, B.sw('button_yellow'))
        name = 'traffic_light'
    else:
        H = 6.9; arm_z = 6.3; reach = 6.0
        B.tube([(0, 0, 0), (0, 0, 0.08)], 0.22, 16, P, B.sw('galvanised'), cap0=False)
        for k in range(4):   # anchor bolts
            a = TAU * (k + 0.5) / 4
            B.tube([(0.16 * math.cos(a), 0.16 * math.sin(a), 0.08), (0.16 * math.cos(a), 0.16 * math.sin(a), 0.14)], 0.016, 6, P, B.sw('steel_dark'), cap0=False)
        B.tube([(0, 0, 0.08), (0, 0, H)], [0.115, 0.085], 16, P, B.sw('pole_anthracite'), cap0=False)
        B.tube([(0, 0, H), (0, 0, H + 0.04)], [0.09, 0.04], 16, P, B.sw('pole_anthracite'), cap0=False)
        # mast arm towards -X (driver's left, over the lanes), slight rise
        B.box((-0.11, 0, arm_z), (0.06, 0.24, 0.30), P, B.sw('pole_anthracite'))            # arm flange plate
        B.tube([(-0.12, 0, arm_z), (-reach, 0, arm_z + 0.25)], [0.085, 0.05], 12, P, B.sw('pole_anthracite'), cap0=False)
        # overhead head hanging under the arm above the lanes (clearance >= 5.0 m)
        for hx in (-3.3, -5.4):
            zz = arm_z + 0.25 * (abs(hx) / reach)
            B.tube([(hx, 0, zz), (hx, 0, 5.62 + 0.57)], 0.03, 8, P, B.sw('steel_dark'), cap0=False, cap1=False)
            B.box((hx, -0.05, 5.62 + 0.57), (0.06, 0.1, 0.05), P, B.sw('steel_dark'))
            signal_head(B, (hx, -0.04, 5.62), LZ, P)
        # near-side primary head on the pole + push button
        for bz in (2.55, 3.15):
            B.box((0, -0.13, bz), (0.05, 0.16, 0.05), P, B.sw('steel_dark'))
        signal_head(B, (0, -0.21, 2.85), LZ, P)
        B.bevel_box((0.0, -0.12, 1.10), (0.11, 0.06, 0.22), 0.015, P, B.sw('button_yellow'))
        name = 'traffic_light_mast'
    ob = B.to_object(name); remove_unused_slots(ob)
    return [ob], name, (lens,)

def build_street_light():
    reset()
    pal = mat_tex('PR_Palette', f'{TEX}/palette_albedo.png', orm=f'{TEX}/palette_orm.png', closest=True)
    led = mat_basic('SL_LED', (0.85, 0.86, 0.88), 0.25, emit=(1.0, 0.93, 0.82), emit_strength=0.0)
    B = Builder([pal, led]); P = 0
    H = 7.6
    B.tube([(0, 0, 0), (0, 0, 0.05)], 0.16, 12, P, B.sw('galvanised'), cap0=False)
    B.tube([(0, 0, 0.05), (0, 0, 0.9)], 0.092, 16, P, B.sw('pole_anthracite'), cap0=False, cap1=False)
    B.box((0.0, -0.087, 0.55), (0.10, 0.012, 0.32), P, B.sw('steel_dark'))           # access door (faces road)
    B.tube([(0, 0, 0.9), (0, 0, H - 0.4)], [0.090, 0.047], 16, P, B.sw('pole_anthracite'), cap0=False, cap1=False)
    # arm: smooth 0->80 deg bend out towards -Y (the road), then a straight 5-deg-rising outreach
    pts = [(0, 0, H - 0.4)]; R = 0.55
    for k in range(1, 7):
        a = math.radians(80) * k / 6
        pts.append((0, -R * (1 - math.cos(a)), H - 0.4 + R * math.sin(a)))
    end = Vector(pts[-1]); d = Vector((0, -math.cos(math.radians(5)), math.sin(math.radians(5))))
    tip = end + d * 1.1; pts.append(tuple(tip))
    rad = [0.047 - 0.012 * i / (len(pts) - 1) for i in range(len(pts))]
    B.tube(pts, rad, 16, P, B.sw('pole_anthracite'), cap0=False)
    # luminaire: slim tapered body (profile in plan, extruded), mounted at tip, 5 deg tilt
    L, W0, W1, T = 0.70, 0.20, 0.30, 0.075
    plan = [(-W0 / 2, 0.0), (W0 / 2, 0.0), (W1 / 2, -0.30), (W1 / 2 - 0.02, -L + 0.03), (W1 / 2 - 0.07, -L),
            (-W1 / 2 + 0.07, -L), (-W1 / 2 + 0.02, -L + 0.03), (-W1 / 2, -0.30)]
    M = Matrix.Translation(tip) @ Matrix.Rotation(math.radians(5), 4, 'X')
    top = [M @ Vector((x, y, T * 0.45)) for x, y in plan]
    mid = [M @ Vector((x * 1.0, y, -T * 0.25)) for x, y in plan]
    bot = [M @ Vector((x * 0.9, y * 0.97 - 0.01, -T * 0.55)) for x, y in plan]
    n = len(plan); coords = top + mid + bot
    faces = [list(range(n))[::-1]]
    for ring in (0, 1):
        for k in range(n):
            k2 = (k + 1) % n; o = ring * n
            faces.append([o + k, o + k2, o + n + k2, o + n + k][::-1])
    B._faces(faces, coords, P, B.sw('lum_grey'), smooth=False)
    # underside: grey frame + inset LED panel (separate emissive material)
    inner = [M @ Vector((x * 0.62, -0.08 + (y + 0.08) * 0.78 - 0.04, -T * 0.55 - 0.002)) for x, y in plan]
    coords = bot + inner
    faces = []
    for k in range(n):
        k2 = (k + 1) % n; faces.append([k, k2, n + k2, n + k])
    B._faces(faces, coords, P, B.sw('lum_grey'))
    B._faces([list(range(n))], inner, 1)
    ob = B.to_object('street_light'); remove_unused_slots(ob)
    return [ob], 'street_light', (led,)

def rounded_poly(pts, r, segs=3):
    """pts in px (y down). Returns rounded polygon points."""
    out = []; n = len(pts)
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        a, b = (p0 - p1).normalized(), (p2 - p1).normalized()
        ang = a.angle(b); t = r / math.tan(ang / 2)
        s, e = p1 + a * t, p1 + b * t
        bis = (a + b).normalized(); c = p1 + bis * (r / math.sin(ang / 2))
        a0 = math.atan2(s.y - c.y, s.x - c.x); a1 = math.atan2(e.y - c.y, e.x - c.x)
        da = (a1 - a0 + math.pi) % TAU - math.pi
        for k in range(segs + 1):
            aa = a0 + da * k / segs; out.append((c.x + r * math.cos(aa), c.y + r * math.sin(aa)))
    return out

def build_sign(kind):
    reset()
    face = mat_tex('SG_Sign', f'{TEX}/sign_atlas.png', rough=0.35, metal=0.0)
    B = Builder([face]); F = 0
    back_uv = lambda co, f: (0.75, 0.25)          # centre of the aluminium cell (u .5-1, v 0-.5)
    if kind == 'stop':
        R = 252 / math.cos(math.radians(22.5)); cx, cy = 256, 256
        poly = [(cx + R * math.cos(math.radians(22.5 + 45 * k)), cy + R * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
        poly = rounded_poly(poly, 10, 2); size_px, size_m = 504, 0.75; two_sided = False
    elif kind == 'give_way':
        ri = 500 / (2 * math.sqrt(3)); cx, cy = 768, 256 - ri / 2 + 4
        poly = [(cx + 2 * ri * math.cos(math.radians(90 + 120 * k)), cy + 2 * ri * math.sin(math.radians(90 + 120 * k))) for k in range(3)]
        poly = rounded_poly(poly, 18, 4); size_px, size_m = 500, 0.90; two_sided = False
    else:
        cx, cy = 256, 768
        poly = rounded_poly([(6, 518), (506, 518), (506, 1018), (6, 1018)], 34, 4); size_px, size_m = 500, 0.60; two_sided = True
    k = size_m / size_px
    pts = [((x - cx) * k, (cy - y) * k) for x, y in poly]
    zmin = min(p[1] for p in pts); zmax = max(p[1] for p in pts)
    bottom = 2.10                                  # EU urban: lower edge 2.0-2.2 m above the footway
    zc = bottom - zmin
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area < 0: pts, poly = pts[::-1], poly[::-1]     # CCW in (x,z) -> front normal -Y
    r_post = 0.038; y0 = -(r_post + 0.028); t = 0.012 if not two_sided else 0.02
    n = len(pts)
    coords = [Vector((x, y0, zc + z)) for x, z in pts] + [Vector((x, y0 + t, zc + z)) for x, z in pts]
    pu = {i: (poly[i][0] / 1024, 1 - poly[i][1] / 1024) for i in range(n)}
    vs = [B.bm.verts.new(c) for c in coords]
    f = B.bm.faces.new(vs[:n]); f.material_index = F
    for l in f.loops: l[B.uv].uv = pu[vs.index(l.vert)]
    fb = B.bm.faces.new(vs[n:][::-1]); fb.material_index = F
    for l in fb.loops:
        i = vs.index(l.vert) - n
        if two_sided:   # mirrored so the symbol reads correctly from behind
            u = (2 * cx - poly[i][0]) / 1024; l[B.uv].uv = (u, pu[i][1])
        else:
            l[B.uv].uv = (0.5 + (poly[i][0] - cx + 256) / 1024 * 0.96 + 0.01, 0.0 + (1 - (poly[i][1] - cy + 256) / 512) * 0.5 * 0.96 + 0.01)
    for i in range(n):
        i2 = (i + 1) % n
        fs = B.bm.faces.new([vs[i], vs[n + i], vs[n + i2], vs[i2]]); fs.material_index = F
        for l in fs.loops: l[B.uv].uv = (0.75, 0.25)
    top = zc + zmax
    B.tube([(0, 0, 0), (0, 0, top + 0.06)], r_post, 12, F, back_uv, cap0=False)
    for bz in (zc + zmin + 0.12, zc + zmax - 0.12) if kind != 'give_way' else (zc + zmax - 0.10, zc + zmin + 0.32):
        B.box((0, -0.012, bz), (0.10, 0.10, 0.035), F, back_uv)        # clamp bands (simplified)
    ob = B.to_object(f'sign_{kind}'); remove_unused_slots(ob)
    return [ob], f'sign_{kind}', ()

def build_monument():
    reset()
    wd = f'{DL}/whale'
    bpy.ops.import_scene.gltf(filepath=f'{wd}/bronze_whale_statue_1k.gltf')
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    wh = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    src_tris = tri_count(wh)
    # triangulate count -> decimate whale to <= 6000 tris (monument budget 8k incl. plinth/basin)
    if src_tris > 6000:
        m = wh.modifiers.new('dec', 'DECIMATE'); m.ratio = 6000 / src_tris
        bpy.ops.object.modifier_apply(modifier='dec')
    # scale: statue (incl. its own bronze base) 3.6 m tall
    bb = [wh.matrix_world @ Vector(c) for c in wh.bound_box]
    zmin = min(v.z for v in bb); zmax = max(v.z for v in bb)
    xmid = (min(v.x for v in bb) + max(v.x for v in bb)) / 2; ymid = (min(v.y for v in bb) + max(v.y for v in bb)) / 2
    s = 3.6 / (zmax - zmin)
    PL = 1.5    # plinth height
    wh.data.transform(Matrix.Translation((0, 0, PL)) @ Matrix.Scale(s, 4) @ Matrix.Translation((-xmid, -ymid, -zmin)))
    wh.name = 'whale_statue'
    # stone plinth + basin (own work), Travertine009 (ambientCG, CC0)
    tdir = f'{DL}/acg/Travertine009'
    stone = mat_tex('MN_Stone', f'{tdir}/Travertine009_1K-JPG_Color.jpg', rough=f'{tdir}/Travertine009_1K-JPG_Roughness.jpg',
                    normal=f'{tdir}/Travertine009_1K-JPG_NormalGL.jpg')
    water = mat_basic('MN_Water', (0.03, 0.07, 0.08), 0.04, 0.0)
    B = Builder([stone, water])
    def box_uv(co, f, sc=1.2):
        nrm = f.normal; ax = max(range(3), key=lambda i: abs(nrm[i]))
        if ax == 2: return (co.x / sc, co.y / sc)
        if ax == 0: return (co.y / sc, co.z / sc)
        return (co.x / sc, co.z / sc)
    def cyl_uv(co, f, sc=1.2):
        if abs(f.normal.z) > 0.7: return (co.x / sc, co.y / sc)
        return (math.atan2(co.y, co.x) * 2.0 / sc, co.z / sc)
    # plinth: stepped octagonal drum
    B.tube([(0, 0, 0.30), (0, 0, 0.55)], 1.75, 8, 0, cyl_uv, cap0=False)
    B.tube([(0, 0, 0.55), (0, 0, PL - 0.12)], 1.45, 8, 0, cyl_uv, cap0=True, cap1=False)
    B.tube([(0, 0, PL - 0.12), (0, 0, PL)], 1.58, 8, 0, cyl_uv, cap0=True)
    # basin: rim ring (r 6.0-6.6), 0.55 m high, water at 0.42
    segs = 48; ro, ri, hz = 6.6, 6.0, 0.55
    coords = []
    for r, z in ((ro, 0.0), (ro, hz), (ri, hz), (ri, 0.25)):
        for k in range(segs):
            a = TAU * k / segs; coords.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    faces = []
    for ring in range(3):
        for k in range(segs):
            k2 = (k + 1) % segs; o = ring * segs
            faces.append([o + k, o + k2, o + segs + k2, o + segs + k])
    B._faces(faces, coords, 0, cyl_uv, smooth=True)
    # water surface (annulus between plinth and rim)
    coords = []
    for r in (ri, 1.76):
        for k in range(segs):
            a = TAU * k / segs; coords.append(Vector((r * math.cos(a), r * math.sin(a), 0.42)))
    faces = [[k, (k + 1) % segs, segs + (k + 1) % segs, segs + k] for k in range(segs)]
    B._faces(faces, coords, 1, lambda co, f: (co.x / 8, co.y / 8))
    base = B.to_object('monument_base', sharp_angle=35)
    # the basin ring is smooth, the plinth faceted
    objs = [wh, base]
    return objs, 'roundabout_monument', ()

BUILDERS = {
    'traffic_light': lambda: build_traffic_light(False),
    'traffic_light_mast': lambda: build_traffic_light(True),
    'street_light': build_street_light,
    'sign_stop': lambda: build_sign('stop'),
    'sign_give_way': lambda: build_sign('give_way'),
    'sign_crossing': lambda: build_sign('crossing'),
    'roundabout_monument': build_monument,
}

def main(names):
    make_textures()
    stats = {}
    sp = f'{ROOT}/stats.json'
    if os.path.exists(sp): stats = json.load(open(sp))
    for nm in names:
        objs, name, light_mats = BUILDERS[nm]()
        tris = sum(tri_count(o) for o in objs)
        for o in objs:
            if o.type == 'MESH':
                bpy.context.view_layer.objects.active = o
        export(objs, name)
        lo = [min((o.matrix_world @ Vector(c))[i] for o in objs for c in o.bound_box) for i in range(3)]
        hi = [max((o.matrix_world @ Vector(c))[i] for o in objs for c in o.bound_box) for i in range(3)]
        stats[name] = dict(tris=tris, bbox_min=[round(v, 3) for v in lo], bbox_max=[round(v, 3) for v in hi],
                           materials=sorted({m.name for o in objs for m in o.data.materials}),
                           glb_bytes=os.path.getsize(f'{OUT}/{name}.glb'))
        print('BUILT', name, stats[name])
        # preview: light the lamps so the render shows what they are
        for m in light_mats:
            b = m.node_tree.nodes['Principled BSDF']
            if m.name == 'TL_Lens':
                e = m.node_tree.nodes.new('ShaderNodeTexImage'); e.image = img(f'{TEX}/lens_emit_red.png')
                m.node_tree.links.new(e.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 8
            else:
                b.inputs['Emission Strength'].default_value = 5
        wide = name in ('traffic_light_mast', 'roundabout_monument')
        preview(objs, name, view=(-1.0, -1.5, 0.5) if name != 'roundabout_monument' else (-1.0, -1.6, 0.75),
                res=(1024, 768) if wide else (640, 1024))
        json.dump(stats, open(sp, 'w'), indent=1)

if __name__ == '__main__':
    main(sys.argv[1:] or list(BUILDERS))
