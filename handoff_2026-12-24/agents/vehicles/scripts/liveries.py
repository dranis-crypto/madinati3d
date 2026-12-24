# Fictional liveries for Madinati3D vehicles (Arabic text via Pillow + libraqm, IBM Plex Sans Arabic Bold, SIL OFL).
# Writes out/liveries/<id>_livery.png atlases + Sprinter texture edits, and injects 'livery' / 'tex_replace' / 'tint'
# entries into cfg/vehicles_cfg.json. Colours below are PLACEHOLDERS pending art-director approval.
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = '/home/claude/agents/vehicles'
FONT = ROOT + '/fonts/IBMPlexSansArabic-Bold.ttf'
OUTD = ROOT + '/out/liveries'; os.makedirs(OUTD, exist_ok=True)
cfgp = ROOT + '/cfg/vehicles_cfg.json'; CFG = json.load(open(cfgp)); V = CFG['vehicles']
def stats(v): return json.load(open(f'{ROOT}/out/{v}.stats.json'))
PPM = 160  # atlas pixels per metre

PAL = {  # placeholder palette (art-director to approve)
    'white': (245, 245, 242), 'red': (196, 28, 36), 'blue': (22, 62, 140), 'navy': (16, 34, 72), 'yellow': (246, 196, 0),
    'black': (20, 20, 20), 'green': (0, 122, 77), 'orange': (236, 110, 20), 'grey': (90, 94, 100), 'reflect': (210, 220, 40),
}

def font(px): return ImageFont.truetype(FONT, px, layout_engine=ImageFont.Layout.RAQM)

def panel(wm, hm, items, bg=None, stripes=()):
    """wm,hm metres. items: (text, rel_y_centre 0..1, rel_height 0..1, colour, lang). stripes: (y0,y1 rel, colour)."""
    W, H = max(8, int(wm * PPM)), max(8, int(hm * PPM))
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0) if bg is None else bg + (255,))
    d = ImageDraw.Draw(im)
    for y0, y1, col in stripes: d.rectangle([0, int(y0 * H), W, int(y1 * H)], fill=col + (255,))
    for text, yc, rh, col, lang in items:
        px = max(8, int(rh * H)); f = font(px)
        kw = {'direction': 'rtl', 'language': 'ar'} if lang == 'ar' else {}
        bb = d.textbbox((0, 0), text, font=f, **kw)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw > W * 0.94:  # shrink to fit
            px = int(px * W * 0.94 / tw); f = font(px); bb = d.textbbox((0, 0), text, font=f, **kw); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text(((W - tw) / 2 - bb[0], yc * H - th / 2 - bb[1]), text, font=f, fill=col + (255,), **kw)
    return im

class Atlas:
    def __init__(self, size=1024):
        self.im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); self.S = size; self.x = 2; self.y = 2; self.row = 0
        # solid colour patches row at the bottom: name -> (u,v) centre
        self.solid = {}
    def add(self, im):
        w, h = im.size
        if w > self.S - 4:  # scale down to fit width
            f = (self.S - 4) / w; im = im.resize((int(w * f), int(h * f)), Image.LANCZOS); w, h = im.size
        if self.x + w > self.S - 2: self.x = 2; self.y += self.row + 4; self.row = 0
        if self.y + h > self.S - 40: raise RuntimeError('atlas full')
        self.im.alpha_composite(im, (self.x, self.y))
        r = [self.x / self.S, self.y / self.S, (self.x + w) / self.S, (self.y + h) / self.S]
        self.x += w + 4; self.row = max(self.row, h); return r
    def patch(self, name, col):
        k = len(self.solid); x = 4 + k * 20; y = self.S - 20
        ImageDraw.Draw(self.im).rectangle([x, y, x + 15, y + 15], fill=col + (255,))
        self.solid[name] = [(x + 8) / self.S, (y + 8) / self.S]; return self.solid[name]

def side_pair(at, dec, wm, hm, items, a_centre, z_centre, **kw):
    """same panel on both sides; a_centre = Godot z (front +), z_centre = height above ground (m)."""
    r = at.add(panel(wm, hm, items, **kw))
    for s in 'LR': dec.append({'side': s, 'rect': r, 'place': [a_centre - wm / 2, a_centre + wm / 2, z_centre - hm / 2, z_centre + hm / 2]})
    return r

def build(vid, fn, size=1024):
    st = stats(vid); at = Atlas(size); dec = []; boxes = []
    L = st['dims_m']['length']; Hh = st['dims_m']['height']
    fw = [w['pos_godot'] for n, w in st['wheels'].items() if n.startswith('Wheel_F')]
    rw = [w['pos_godot'] for n, w in st['wheels'].items() if n.startswith('Wheel_R')]
    fz = sum(p[2] for p in fw) / len(fw) if fw else L * 0.3
    rz = sum(p[2] for p in rw) / len(rw) if rw else -L * 0.3
    fn(at, dec, boxes, dict(L=L, H=Hh, fz=fz, rz=rz, st=st))
    path = f'{OUTD}/{vid}_livery.png'; at.im.save(path)
    V[vid]['livery'] = {'decals': dec, 'boxes': boxes}
    print('livery', vid, len(dec), 'decals', len(boxes), 'boxes')

A = 'ar'; E = 'en'
P = PAL
# ------------------------------------------------------------------ per-vehicle designs (positions in metres, from the stats)
def police(at, dec, bx, g):
    mid = (g['fz'] + g['rz']) / 2
    side_pair(at, dec, 1.9, 0.34, [('شرطة', 0.52, 0.78, P['white'], A)], mid + 0.15, 0.80, bg=P['blue'])
    side_pair(at, dec, 0.9, 0.12, [('POLICE', 0.5, 0.8, P['blue'], E)], mid + 0.25, 0.56)
    r = at.add(panel(0.7, 0.16, [('شرطة', 0.5, 0.85, P['blue'], A)]))
    dec.append({'side': 'B', 'rect': r, 'place': [-0.35, 0.35, 0.86, 1.02]})
def fire(at, dec, bx, g):
    mid = (g['fz'] + g['rz']) / 2
    side_pair(at, dec, 2.8, 0.30, [('الحماية المدنية', 0.5, 0.75, P['white'], A)], mid - 0.4, 1.05)
    side_pair(at, dec, 1.4, 0.24, [('إطفاء  ٢٤', 0.5, 0.8, P['yellow'], A)], g['fz'] - 0.2, 1.2)
def press(at, dec, bx, g):
    mid = (g['fz'] + g['rz']) / 2
    side_pair(at, dec, 1.8, 0.30, [('صحافة', 0.5, 0.82, P['white'], A)], mid, 0.82, bg=P['navy'])
    side_pair(at, dec, 1.2, 0.14, [('PRESS · قناة المدينة', 0.5, 0.8, P['white'], A)], mid, 0.58)
    r = at.add(panel(0.9, 0.2, [('PRESS  صحافة', 0.5, 0.8, P['navy'], A)]))
    dec.append({'side': 'B', 'rect': r, 'place': [-0.45, 0.45, 0.95, 1.15]})
def taxi(at, dec, bx, g):
    mid = (g['fz'] + g['rz']) / 2
    side_pair(at, dec, 1.0, 0.12, [('طاكسي  ٠٧٣', 0.5, 0.85, P['black'], A)], mid, 0.40)
    sign = at.add(panel(0.62, 0.17, [('طاكسي', 0.5, 0.78, P['black'], A)], bg=P['yellow']))
    s2 = at.add(panel(0.62, 0.17, [('TAXI', 0.5, 0.78, P['black'], E)], bg=P['yellow']))
    sol = at.patch('yellow', P['yellow'])
    bx.append({'centre': [0, mid - 0.05, 'roof'], 'size': [0.62, 0.2, 0.17], 'solid': sol, 'faces': {'F': sign, 'B': s2}, 'lift': 0.0})
def bus(at, dec, bx, g):
    side_pair(at, dec, 4.5, 0.42, [('حافلات المدينة', 0.5, 0.78, P['white'], A)], 0.0, 0.95, bg=P['green'])
    side_pair(at, dec, 1.0, 0.42, [('١٢', 0.5, 0.85, P['green'], A)], g['fz'] - 1.4, 0.95)
def garbage(at, dec, bx, g):
    side_pair(at, dec, 2.6, 0.36, [('نظافة المدينة', 0.5, 0.8, P['white'], A)], g['rz'] + 0.9, 1.75)
    side_pair(at, dec, 2.6, 0.10, [], g['rz'] + 0.9, 1.45, bg=P['reflect'])
def courier(at, dec, bx, g):
    mid = (g['fz'] + g['rz']) / 2
    side_pair(at, dec, 2.2, 0.32, [('توصيل سريع', 0.5, 0.82, P['white'], A)], mid - 0.2, 1.38)
    side_pair(at, dec, 1.6, 0.14, [('MADINATI EXPRESS', 0.5, 0.8, P['yellow'], E)], mid - 0.2, 1.12)
def cargo(at, dec, bx, g):
    side_pair(at, dec, 3.6, 0.5, [('النور للنقل', 0.5, 0.8, P['white'], A)], g['rz'] + 1.2, 2.3, bg=P['navy'])
def trailer(at, dec, bx, g):
    side_pair(at, dec, 7.5, 0.9, [('شركة النور للنقل', 0.42, 0.62, P['navy'], A), ('AL NOUR TRANSPORT', 0.86, 0.22, P['red'], E)], 0.0, 2.55)
    r = at.add(panel(1.9, 0.5, [('النور للنقل', 0.5, 0.75, P['navy'], A)]))
    dec.append({'side': 'B', 'rect': r, 'place': [-0.95, 0.95, 2.4, 2.9]})
def tow(at, dec, bx, g):
    side_pair(at, dec, 1.3, 0.26, [('إغاثة الطرق', 0.5, 0.8, P['red'], A)], g['fz'] - 0.75, 1.35)
    side_pair(at, dec, 1.3, 0.14, [('DÉPANNAGE 24/7', 0.5, 0.8, P['black'], E)], g['fz'] - 0.75, 1.1)
def service(at, dec, bx, g):
    side_pair(at, dec, 1.2, 0.22, [('صيانة متنقلة', 0.5, 0.8, P['blue'], A)], g['fz'] - 1.0, 0.95)
def platform(at, dec, bx, g):
    side_pair(at, dec, 0.9, 0.18, [('كهرباء المدينة', 0.5, 0.8, P['navy'], A)], g['fz'] - 1.5, 0.80)
def scooter(at, dec, bx, g):
    f = at.add(panel(0.42, 0.38, [('توصيل', 0.36, 0.34, P['white'], A), ('DELIVERY', 0.76, 0.16, P['white'], E)], bg=P['red']))
    sol = at.patch('red', P['red'])
    bx.append({'centre': [0, g['rz'] - 0.12, g['box_z']], 'size': [0.42, 0.42, 0.38], 'solid': sol, 'faces': {'L': f, 'R': f, 'B': f}})

DESIGNS = {'police': police, 'fire_truck': fire, 'press_van': press, 'taxi': taxi, 'bus': bus, 'garbage_truck': garbage,
           'garbage_truck_xl': garbage, 'courier_van': courier, 'cargo_truck': cargo, 'semi_trailer': trailer, 'tow_truck': tow,
           'service_pickup': service, 'utility_platform': platform, 'delivery_scooter': scooter}

# ------------------------------------------------------------------ Sprinter ambulance / rescue van: paint out the German Red Cross livery
STRIPE_RECTS = {('Image_12', (238, 540, 327, 562)), ('Image_12', (430, 540, 517, 562)), ('Image_12', (28, 55, 224, 80)), ('Image_3', (198, 90, 397, 120))}
def sprinter(vid, stripe_col, side_text, side_sub, hood_text):
    src = ROOT + '/dl/tex/amb_full'
    for name, rects in {
        'Image_12': [(28, 55, 224, 80), (100, 333, 263, 392), (238, 540, 327, 562), (430, 540, 517, 562),
                     (28, 586, 232, 660), (438, 586, 642, 660), (738, 622, 784, 668), (738, 732, 784, 778)],
        'Image_3': [(198, 90, 397, 120), (238, 182, 302, 199), (4, 78, 92, 97), (488, 78, 592, 97), (16, 0, 82, 13), (418, 612, 618, 648)],
    }.items():
        im = Image.open(f'{src}/{name}.png').convert('RGBA'); s = im.size[0] / 800
        for x0, y0, x1, y1 in rects:
            b = [int(x0 * s), int(y0 * s), int(x1 * s), int(y1 * s)]
            # fill with the median colour of the rect border (white panel or red stripe)
            px = [im.getpixel((x, b[1] - 2)) for x in range(b[0], b[2])] + [im.getpixel((x, min(im.size[1] - 1, b[3] + 2))) for x in range(b[0], b[2])]
            px.sort(key=lambda c: c[0] + c[1] + c[2]); fill = px[len(px) // 2]
            if (name, (x0, y0, x1, y1)) in STRIPE_RECTS:   # thin red stripe: sample just left of the box at mid height
                sx, sy = {'Image_12': (500, 66), 'Image_3': (150, 105)}[name]
                fill = im.getpixel((int(sx * s), int(sy * s)))
            ImageDraw.Draw(im).rectangle(b, fill=fill)
        if stripe_col:
            # recolour the red stripes (rescue variant)
            pxl = im.load()
            for y in range(im.size[1]):
                for x in range(im.size[0]):
                    if name == 'Image_12' and x > 0.8 * im.size[0] and y < 0.2 * im.size[1]: continue   # keep the lamp sprites red
                    r, g_, b_, a = pxl[x, y]
                    if r > 170 and g_ < 110 and b_ < 100: pxl[x, y] = stripe_col + (a,)
        # paint Arabic text. The Sprinter's livery UV islands are rotated 180 deg (verified on close-up renders):
        # readable text is drawn rotated 180; the hood text (meant to read in a rear-view mirror) is drawn flipped top-bottom.
        def put(text, box, col, px, tr, lang=A):
            # tr = PIL transpose that makes the text read correctly on the model for that UV island (verified per island on renders)
            b = [int(v * s) for v in box]; w, h = b[2] - b[0], b[3] - b[1]
            t = panel(w / PPM, h / PPM, [(text, 0.5, px, col, lang)]).resize((w, h))
            im.alpha_composite(t.transpose(tr), (b[0], b[1]))
        TB, R180 = Image.FLIP_TOP_BOTTOM, Image.ROTATE_180
        ink = P['red'] if not stripe_col else P['navy']
        if name == 'Image_12':
            put(side_text, (30, 586, 330, 660), ink, 0.8, TB)          # box left side
            put(side_text, (440, 586, 712, 660), ink, 0.8, TB)         # box right side
            put(side_sub, (232, 540, 340, 562), P['white'], 0.8, TB)   # stripe, left
            put(side_sub, (424, 540, 532, 562), P['white'], 0.8, TB)   # stripe, right
            put(side_text, (30, 54, 224, 81), P['white'], 0.85, TB)    # rear doors stripe
            put(side_text, (100, 333, 263, 392), ink, 0.8, TB)         # box roof (reads from above)
        else:
            put(side_text, (198, 90, 397, 120), P['white'], 0.85, R180)  # hood band: shows mirror-read (for rear-view mirrors)
            put(hood_text, (418, 606, 618, 652), ink, 0.8, TB)
        out = f'{OUTD}/{vid}_{name}.png'; im.convert('RGB').save(out)
        V[vid].setdefault('tex_replace', {})[name] = os.path.relpath(out, ROOT)
    print('sprinter', vid)

if __name__ == '__main__':
    only = sys.argv[1:]
    for vid, fn in DESIGNS.items():
        if only and vid not in only: continue
        if vid == 'delivery_scooter':
            st = stats(vid); fn2 = fn
            def fn(at, dec, bx, g, fn2=fn2): g['box_z'] = 0.95; fn2(at, dec, bx, g)
        build(vid, fn, 2048 if V[vid].get('kind') == 'truck' and vid in ('semi_trailer', 'bus') else 1024)
    if not only or 'ambulance' in only: sprinter('ambulance', None, 'إسعاف', '١٥', 'إسعاف')
    if not only or 'rescue_van' in only: sprinter('rescue_van', (232, 120, 10), 'الحماية المدنية', 'إنقاذ', 'إنقاذ')
    json.dump(CFG, open(cfgp, 'w'), indent=1)
