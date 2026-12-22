# one glyph table -> PIL mockup (icons.png) + GDScript match arms (poi_icon_snippet.gd)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F = '/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf'
W = 'W'; B = 'B'      # white / background colour
# unit coords: box is -1..1, y down. ops: ('poly',col,pts) ('line',col,width,pts) ('circ',col,c,r) ('rect',col,x0,y0,x1,y1) ('text',...)
ICONS = [
 ('hospital', (0.85, 0.16, 0.18), 'مستشفى المدينة', [('text', 'H')]),
 ('police', (0.13, 0.33, 0.75), 'مركز الشرطة', [('poly', W, [(-0.58,-0.58),(0,-0.76),(0.58,-0.58),(0.52,0.08),(0,0.72),(-0.52,0.08)]),
     ('poly', B, [(0,-0.38),(0.1,-0.12),(0.36,-0.12),(0.15,0.04),(0.23,0.3),(0,0.14),(-0.23,0.3),(-0.15,0.04),(-0.36,-0.12),(-0.1,-0.12)])]),
 ('town_hall', (0.45, 0.33, 0.70), 'البلدية', [('poly', W, [(-0.72,-0.28),(0,-0.72),(0.72,-0.28)]), ('rect', W, -0.72,0.46,0.72,0.64),
     ('rect', W, -0.58,-0.2,-0.4,0.4), ('rect', W, -0.24,-0.2,-0.06,0.4), ('rect', W, 0.06,-0.2,0.24,0.4), ('rect', W, 0.4,-0.2,0.58,0.4)]),
 ('supermarket', (0.16, 0.60, 0.32), 'سوبر ماركت', [('line', W, 0.13, [(-0.74,-0.56),(-0.48,-0.56),(-0.26,0.26),(0.52,0.26)]),
     ('poly', W, [(-0.42,-0.4),(0.7,-0.4),(0.54,0.1),(-0.29,0.1)]), ('circ', W, (-0.16,0.52), 0.14), ('circ', W, (0.42,0.52), 0.14)]),
 ('fuel', (0.93, 0.50, 0.08), 'محطة الوقود', [('rect', W, -0.56,-0.62,0.14,0.66), ('rect', B, -0.43,-0.47,0.01,-0.13),
     ('line', W, 0.12, [(0.14,-0.08),(0.42,-0.08),(0.42,0.4),(0.6,0.4),(0.6,-0.38),(0.4,-0.6)])]),
 ('bank', (0.04, 0.48, 0.46), 'البنك', [('poly', W, [(-0.74,-0.44),(0.74,-0.44),(0.74,0.44),(-0.74,0.44)]), ('poly', B, [(-0.6,-0.3),(0.6,-0.3),(0.6,0.3),(-0.6,0.3)]),
     ('circ', W, (0,0), 0.2), ('circ', W, (-0.42,0), 0.07), ('circ', W, (0.42,0), 0.07)]),
 ('garage', (0.36, 0.40, 0.47), 'ميكانيك ومعرض السيارات', [('poly', W, [(-0.72,0.0),(-0.5,-0.46),(0.5,-0.46),(0.72,0.0),(0.72,0.42),(-0.72,0.42)]),
     ('poly', B, [(-0.42,-0.1),(-0.32,-0.33),(0.32,-0.33),(0.42,-0.1)]), ('rect', W, -0.66,0.42,-0.38,0.64), ('rect', W, 0.38,0.42,0.66,0.64),
     ('circ', B, (-0.48,0.16), 0.1), ('circ', B, (0.48,0.16), 0.1)]),
 ('cafe', (0.52, 0.33, 0.18), 'مقهى الساحة', [('poly', W, [(-0.62,-0.16),(0.34,-0.16),(0.27,0.44),(-0.55,0.44)]), ('line', W, 0.11, [(0.3,-0.04),(0.52,-0.02),(0.56,0.16),(0.46,0.3),(0.28,0.3)]),
     ('rect', W, -0.72,0.52,0.48,0.63), ('line', W, 0.09, [(-0.36,-0.32),(-0.28,-0.66)]), ('line', W, 0.09, [(-0.06,-0.32),(0.02,-0.66)])]),
 ('clothes', (0.82, 0.24, 0.54), 'محل الملابس', [('poly', W, [(-0.24,-0.62),(-0.12,-0.48),(0.12,-0.48),(0.24,-0.62),(0.72,-0.38),(0.54,-0.04),(0.38,-0.14),(0.38,0.64),(-0.38,0.64),(-0.38,-0.14),(-0.54,-0.04),(-0.72,-0.38)])]),
]
def draw_icon(im, cx, cy, s, kind, col, ops):
    d = ImageDraw.Draw(im)
    bg = tuple(int(c*255) for c in col)
    sh = Image.new('RGBA', im.size, (0,0,0,0)); ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle((cx-s, cy-s+1, cx+s, cy+s+1), radius=int(s*0.45), fill=(0,0,0,90)); sh = sh.filter(ImageFilter.GaussianBlur(s*0.25))
    im.alpha_composite(sh)
    d.rounded_rectangle((cx-s, cy-s, cx+s, cy+s), radius=int(s*0.45), fill=bg+(255,), outline=(255,255,255,242), width=max(1,int(s/9)))
    P = lambda p: (cx+p[0]*s, cy+p[1]*s)
    for o in ops:
        c = (255,255,255,255) if o[1] == W else bg+(255,)
        if o[0] == 'poly': d.polygon([P(p) for p in o[2]], fill=c)
        elif o[0] == 'rect': d.rectangle((*P((o[2],o[3])), *P((o[4],o[5]))), fill=c)
        elif o[0] == 'circ': x, y = P(o[2]); r = o[3]*s; d.ellipse((x-r, y-r, x+r, y+r), fill=c)
        elif o[0] == 'line': d.line([P(p) for p in o[3]], fill=c, width=max(1,int(o[2]*s)), joint='curve')
        elif o[0] == 'text': d.text((cx, cy+s*0.05), o[1], font=ImageFont.truetype(F, int(s*1.45)), fill='white', anchor='mm')
# mockup: rendered at 4x then downsampled for real-size previews
S4 = 4
im = Image.new('RGBA', (1180, 800), (40, 44, 50, 255))
try:
    mp = Image.open('/home/claude/godot/game/world/tokyo/map.png').convert('RGBA').crop((1100, 820, 1100+1180//S4*1, 820+800//S4)).resize((1180, 800))
    im.alpha_composite(mp); ov = Image.new('RGBA', im.size, (0,0,0,110)); im.alpha_composite(ov)
except Exception as e: print(e)
d = ImageDraw.Draw(im); FT = ImageFont.truetype(F, 20); FS = ImageFont.truetype(F, 15)
d.text((590, 26), 'Madinati3D map icons  -  أيقونات الخريطة', font=ImageFont.truetype(F, 26), fill='white', anchor='mm')
for i, (k, col, name, ops) in enumerate(ICONS):
    x = 95 + (i % 4) * 290; y = 110 + (i // 4) * 250
    draw_icon(im, x + 40, y + 20, 40, k, col, ops)                 # big (x4 of minimap s=10)
    big = Image.new('RGBA', (200, 80), (0,0,0,0)); draw_icon(big, 40, 40, 36, k, col, ops)
    for j, s in enumerate((9, 12)):                                    # real sizes: minimap s=9, full map s=12
        sm = Image.new('RGBA', (60, 60), (0,0,0,0)); draw_icon(sm, 30, 30, s * S4 / 4 * 4, k, col, ops)
        sm = sm.resize((max(1, int(60 / 4 * 1)) * 1, int(60 / 4)), Image.LANCZOS) if False else sm
    # true-size previews: draw at 4x and downsample
    for j, s in enumerate((9, 12)):
        hi = Image.new('RGBA', (s*2*S4+24, s*2*S4+24), (0,0,0,0)); draw_icon(hi, hi.width//2, hi.height//2, s*S4, k, col, ops)
        lo = hi.resize((hi.width//S4, hi.height//S4), Image.LANCZOS)
        im.alpha_composite(lo, (x + 110 + j*40, y + 10))
    d.text((x + 40, y + 90), name, font=FT, fill='white', anchor='mm')
    d.text((x + 40, y + 118), f'"{k}"  rgb({col[0]:.2f}, {col[1]:.2f}, {col[2]:.2f})', font=FS, fill=(210, 210, 210), anchor='mm')
d.text((590, 775), 'right of each big icon: true size on the minimap (s=9) and full map (s=12)', font=FS, fill=(220,220,220), anchor='mm')
im.convert('RGB').save('/home/claude/agents/design/icons.png')
# GDScript
def v(p): return f'c + Vector2({p[0]:.2f}, {p[1]:.2f}) * s'
out = ['# proposal: replaces the match in poi_icon(); geometry in units of s (half the icon size), y down', 'const POI_COL := {']
out += [f'\t"{k}": Color({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f}),' for k, c, _, _ in ICONS] + ['}', '',
 'func poi_icon(c: Vector2, kind: String, s: float) -> void:', '\tif poi_box == null:',
 '\t\tpoi_box = StyleBoxFlat.new(); poi_box.anti_aliasing = true',
 '\t\tpoi_box.shadow_color = Color(0, 0, 0, 0.35); poi_box.shadow_size = 3; poi_box.shadow_offset = Vector2(0, 1)',
 '\t\tpoi_box.border_color = Color(1, 1, 1, 0.95); poi_box.set_border_width_all(1)',
 '\tpoi_box.set_corner_radius_all(int(s * 0.45))',
 '\tvar bg: Color = POI_COL.get(kind, Color(0.4, 0.4, 0.4)); poi_box.bg_color = bg',
 '\tdraw_style_box(poi_box, Rect2(c - Vector2(s, s), Vector2(s, s) * 2))', '\tvar W := Color.WHITE', '\tmatch kind:']
for k, col, name, ops in ICONS:
    out.append(f'\t\t"{k}":')
    for o in ops:
        cc = 'W' if (len(o) > 1 and o[1] == W) else 'bg'
        if o[0] == 'poly': out.append(f'\t\t\tdraw_colored_polygon(PackedVector2Array([{", ".join(v(p) for p in o[2])}]), {cc})')
        elif o[0] == 'rect': out.append(f'\t\t\tdraw_rect(Rect2({v((o[2],o[3]))}, Vector2({o[4]-o[2]:.2f}, {o[5]-o[3]:.2f}) * s), {cc})')
        elif o[0] == 'circ': out.append(f'\t\t\tdraw_circle({v(o[2])}, {o[3]:.2f} * s, {cc})')
        elif o[0] == 'line': out.append(f'\t\t\tdraw_polyline(PackedVector2Array([{", ".join(v(p) for p in o[3])}]), {cc}, max(1.0, {o[2]:.2f} * s), true)')
        elif o[0] == 'text': out.append('\t\t\tdraw_string(ThemeDB.fallback_font, c + Vector2(-s * 0.42, s * 0.5), "H", HORIZONTAL_ALIGNMENT_LEFT, -1, int(s * 1.45), W)')
open('/home/claude/agents/design/poi_icon_snippet.gd', 'w').write('\n'.join(out) + '\n')
print('ok')
