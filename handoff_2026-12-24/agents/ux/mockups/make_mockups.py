#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Madinati3D - HUD / UX mockups v2 (1280x720, landscape, Arabic RTL).

Usage:
    python3 make_mockups.py [output_dir]          (default: the folder of this script)

Needs Pillow (>= 9.1 recommended). Arabic shaping:
  1) Pillow with libraqm -> direction='rtl', language='ar', features=['tnum'] for numbers
  2) else arabic_reshaper + python-bidi (no tabular numerals)
Force the fallback with  MOCKUP_SHAPER=reshaper

Fonts: IBM Plex Sans Arabic. Only Bold ships with the game. If Light/Regular/Medium/SemiBold .ttf files
are dropped into /home/claude/agents/ux/fonts/ they are picked up automatically; otherwise Bold is used and
the hierarchy is carried by size, colour and opacity.

Backgrounds: /home/claude/agents/ux/bg/{plaza,walk_street,soho}.png (1280x720, current build).
They still contain the "1 FPS" label and the credits line (soho.png also the whole old HUD), so:
  - full-screen backgrounds are "cleaned": the FPS label is patched over and the credits strip is cropped off
  - photo / wallpaper / tile crops are taken only from regions without any old HUD.

All coordinates are 1280x720 canvas px and match UX.md. Rendered at 2x and downscaled (anti-aliasing).
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

try:
    from PIL import features
except ImportError:
    features = None

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
UX = os.path.dirname(HERE)
BG = os.path.join(UX, "bg")
BUILD = "/home/claude/godot/game/build"
FONT_BOLD = "/home/claude/godot/game/fonts/IBMPlexSansArabic-Bold.ttf"
FONT_DIRS = [os.path.join(UX, "fonts"), "/home/claude/godot/game/fonts"]
W, H, S = 1280, 720, 2
RS = getattr(Image, "Resampling", Image).LANCZOS

# ------------------------------------------------------------------ text engine
RAQM = False
if os.environ.get("MOCKUP_SHAPER", "") != "reshaper" and features is not None:
    try:
        RAQM = bool(features.check("raqm"))
    except Exception:
        RAQM = False
SHAPER = None
if not RAQM:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        SHAPER = lambda s: get_display(arabic_reshaper.reshape(s))
        print("text: arabic_reshaper + python-bidi fallback (no tabular numerals)")
    except ImportError:
        print("WARNING: no libraqm and no arabic_reshaper/python-bidi -> Arabic will render unshaped")
else:
    print("text: libraqm (rtl, ar, tnum)")

_LAYOUT = getattr(ImageFont, "Layout", None)
if _LAYOUT is not None:
    ENGINE = _LAYOUT.RAQM if RAQM else _LAYOUT.BASIC
else:
    ENGINE = ImageFont.LAYOUT_RAQM if RAQM else ImageFont.LAYOUT_BASIC
TK = dict(direction="rtl", language="ar") if RAQM else {}
TKN = dict(TK, features=["tnum"]) if RAQM else {}   # tabular numerals for money / speed / time


def shape(s):
    return SHAPER(s) if SHAPER else s


WEIGHT_FILES = {"light": "Light", "regular": "Regular", "medium": "Medium", "semibold": "SemiBold", "bold": "Bold"}
_fonts, _missing = {}, set()


def font_path(weight):
    for d in FONT_DIRS:
        p = os.path.join(d, "IBMPlexSansArabic-%s.ttf" % WEIGHT_FILES[weight])
        if os.path.exists(p):
            return p
    if weight not in _missing:
        _missing.add(weight)
        print("font: IBM Plex Sans Arabic %s not found -> using Bold" % WEIGHT_FILES[weight])
    return FONT_BOLD


def font(size, weight="bold"):
    k = (int(round(size * S)), weight)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(font_path(weight), k[0], layout_engine=ENGINE)
    return _fonts[k]


# ------------------------------------------------------------------ palette (UX.md 2.2)
def A(c, a):
    return (c[0], c[1], c[2], a)


TXT = (242, 245, 247, 255)
TXT2 = (160, 170, 178, 255)
ICON = (255, 255, 255, 255)
ACC = (46, 196, 214, 255)          # the one accent
ACC_DEEP = (15, 95, 105, 255)
GOLD = (222, 184, 92, 255)         # money / owned only (muted, not toy-yellow)
RED = (204, 64, 64, 255)           # close / errors only
INK = (8, 20, 24, 255)
GRAPHITE = (30, 34, 38, 255)
T_HUD = (14, 16, 19, 150)          # HUD glass tint
T_PANEL = (14, 16, 19, 196)        # panel glass tint
HAIR = (255, 255, 255, 28)


# ------------------------------------------------------------------ helpers
def P(v):
    return int(round(v * S))


def box(b):
    return [P(b[0]), P(b[1]), P(b[2]), P(b[3])]


def T(cx, cy, k, pts):
    return [(cx + x * k, cy + y * k) for x, y in pts]


def rot(pts, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(x * ca - y * sa, x * sa + y * ca) for x, y in pts]


def rmask(size, r, ellipse=False):
    m = Image.new("L", size, 0)
    md = ImageDraw.Draw(m)
    if ellipse:
        md.ellipse([0, 0, size[0] - 1, size[1] - 1], fill=255)
    else:
        md.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=r, fill=255)
    return m


def vgrad(size, top, bot):
    w, h = size
    g = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        g.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return g.resize((w, h))


def vgrad_l(h, a0, a1):
    g = Image.new("L", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        g.putpixel((0, y), int(a0 + (a1 - a0) * t))
    return g


class Canvas:
    def __init__(self, bg):
        self.im = bg.convert("RGB")

    @property
    def d(self):
        return ImageDraw.Draw(self.im, "RGBA")

    def rrect(self, b, r, fill=None, outline=None, width=0):
        self.d.rounded_rectangle(box(b), radius=P(r), fill=fill, outline=outline,
                                 width=max(1, P(width)) if outline else 0)

    def circle(self, cx, cy, r, fill=None, outline=None, width=0):
        self.d.ellipse(box((cx - r, cy - r, cx + r, cy + r)), fill=fill, outline=outline,
                       width=max(1, P(width)) if outline else 0)

    def arc(self, cx, cy, r, start, end, fill, width):
        if end - start >= 360:
            end = start + 359.9
        self.d.arc(box((cx - r, cy - r, cx + r, cy + r)), start, end, fill=fill, width=max(1, P(width)))

    def line(self, pts, fill, w, caps=True):
        self.d.line([(P(x), P(y)) for x, y in pts], fill=fill, width=max(1, P(w)), joint="curve")
        if caps:
            for x, y in (pts[0], pts[-1]):
                self.circle(x, y, w * 0.49, fill=fill)

    def poly(self, pts, fill=None):
        self.d.polygon([(P(x), P(y)) for x, y in pts], fill=fill)

    def measure(self, s, size, weight="bold", num=False):
        bb = self.d.textbbox((0, 0), shape(s), font=font(size, weight), anchor="lm", **(TKN if num else TK))
        return (bb[2] - bb[0]) / S

    def text(self, x, y, s, size, fill=TXT, align="r", weight="bold", num=False, glow=False):
        """x = right edge ('r'), centre ('c') or left edge ('l'); y = vertical middle. Returns width (1x px)."""
        f, s2, kw = font(size, weight), shape(s), (TKN if num else TK)
        bb = self.d.textbbox((0, 0), s2, font=f, anchor="lm", **kw)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        X = P(x)
        X0 = (X - tw if align == "r" else (X - tw // 2 if align == "c" else X)) - bb[0]
        Y = P(y)
        if glow:  # soft legibility shadow for text sitting directly on the 3D world
            pad = P(8)
            m = Image.new("L", (tw + 2 * pad, th + 2 * pad), 0)
            ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), s2, font=f, fill=190, anchor="lm", **kw)
            m = m.filter(ImageFilter.GaussianBlur(P(3)))
            ox, oy = X0 + bb[0] - pad, Y + bb[1] - pad + S
            self.im.paste((0, 0, 0), (ox, oy, ox + m.size[0], oy + m.size[1]), m)
        self.d.text((X0, Y), s2, font=f, fill=fill, anchor="lm", **kw)
        return tw / S

    def shadow(self, b, r, blur=14, alpha=80, off=(0, 6), ellipse=False):
        pad = blur * 3
        bb = box((b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad))
        m = Image.new("L", (bb[2] - bb[0], bb[3] - bb[1]), 0)
        inner = [P(pad + off[0]), P(pad + off[1]), P(pad + off[0] + b[2] - b[0]), P(pad + off[1] + b[3] - b[1])]
        md = ImageDraw.Draw(m)
        if ellipse:
            md.ellipse(inner, fill=alpha)
        else:
            md.rounded_rectangle(inner, radius=P(r), fill=alpha)
        m = m.filter(ImageFilter.GaussianBlur(P(blur)))
        self.im.paste((0, 0, 0), tuple(bb), m)

    def frost(self, b, r, tint=T_HUD, blur=18, outline=HAIR, ellipse=False, width=1):
        """real blur of the game image behind the element, then a graphite tint + 1 px hairline"""
        bb = box(b)
        reg = self.im.crop(bb).filter(ImageFilter.GaussianBlur(P(blur)))
        reg = ImageEnhance.Color(reg).enhance(0.7)
        self.im.paste(reg, (bb[0], bb[1]), rmask(reg.size, P(r), ellipse))
        if ellipse:
            cx, cy, rr = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) / 2
            self.circle(cx, cy, rr, fill=tint, outline=outline, width=width)
        else:
            self.rrect(b, r, fill=tint, outline=outline, width=width)
            if b[2] - b[0] > 2 * r + 8:  # faint top highlight = glass edge
                self.line([(b[0] + r, b[1] + 1), (b[2] - r, b[1] + 1)], (255, 255, 255, 22), 1, caps=False)

    def glass(self, b, r, tint=T_HUD, blur=18, hair=HAIR, ellipse=False, sh=80):
        if sh:
            self.shadow(b, r, blur=14, alpha=sh, off=(0, 6), ellipse=ellipse)
        self.frost(b, r, tint=tint, blur=blur, outline=hair, ellipse=ellipse, width=1)

    def vscrim(self, y0, y1, a0, a1):
        h = P(y1) - P(y0)
        m = vgrad_l(h, a0, a1).resize((W * S, h))
        self.im.paste((0, 0, 0), (0, P(y0), W * S, P(y1)), m)

    def paste_img(self, src, b, r, ellipse=False):
        bb = box(b)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        self.im.paste(src.convert("RGB").resize((w, h), RS), (bb[0], bb[1]), rmask((w, h), P(r), ellipse))

    def paste_grad(self, b, r, top, bot):
        bb = box(b)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        self.im.paste(vgrad((w, h), top, bot), (bb[0], bb[1]), rmask((w, h), P(r)))

    def save(self, name):
        p = os.path.join(OUT, name)
        self.im.resize((W, H), RS).save(p)
        print("wrote", p)


# ------------------------------------------------------------------ images
def load_raw(name, folder=BG):
    p = os.path.join(folder, name)
    if not os.path.exists(p):
        print("missing background:", p)
        return None
    return Image.open(p).convert("RGB")


def cropref(im, b, ref=(1280, 720)):
    kx, ky = im.size[0] / ref[0], im.size[1] / ref[1]
    return im.crop((int(b[0] * kx), int(b[1] * ky), int(b[2] * kx), int(b[3] * ky)))


def fallback(size=(W * S, H * S)):
    return vgrad(size, (70, 86, 104), (40, 44, 48))


def clean_bg(name, blur=0, dark=1.0):
    """full-screen game frame without the leftover FPS label and credits line"""
    im = load_raw(name)
    if im is None:
        im = fallback((W, H))
    else:
        im = im.resize((W, H), RS) if im.size != (W, H) else im
        patch = im.crop((168, 4, 244, 52))                    # neighbour pixels, same row of sky/facade
        m = Image.new("L", patch.size, 0)
        ImageDraw.Draw(m).rectangle([5, 5, patch.size[0] - 5, patch.size[1] - 5], fill=255)
        im.paste(patch, (248, 4), m.filter(ImageFilter.GaussianBlur(3)))
        im = im.crop((22, 0, 1257, 694))                       # drop the credits strip, keep 16:9
    im = im.resize((W * S, H * S), RS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur * S))
    if dark != 1.0:
        im = ImageEnhance.Brightness(im).enhance(dark)
    return im


def crop_bg(name, b, ref=(1280, 720)):
    im = load_raw(name)
    return cropref(im, b, ref) if im is not None else fallback((b[2] - b[0], b[3] - b[1]))


# ------------------------------------------------------------------ icon set
# 24-unit grid, round caps/joins, 1.5 px stroke (2 px from 32 px up = optical size), no fills except tiny dots
def icon(c, name, cx, cy, size=24, col=ICON):
    k = size / 24.0
    sw = 1.5 if size <= 28 else 2.0

    def L(pts, closed=False):
        c.line(T(cx, cy, k, pts + ([pts[0]] if closed else [])), col, sw)

    def R(x0, y0, x1, y1, r):
        c.rrect((cx + x0 * k, cy + y0 * k, cx + x1 * k, cy + y1 * k), r * k, outline=col, width=sw)

    def C(x, y, r, fill=False):
        if fill:
            c.circle(cx + x * k, cy + y * k, r * k, fill=col)
        else:
            c.circle(cx + x * k, cy + y * k, r * k, outline=col, width=sw)

    if name == "phone":
        R(-6.5, -10.5, 6.5, 10.5, 2.5); L([(-2, 7.5), (2, 7.5)])
    elif name == "camera":
        R(-10.5, -6, 3.5, 6, 2); L([(3.5, -2), (10, -5.5), (10, 5.5), (3.5, 2)])
    elif name == "jump":
        L([(-7, 1), (0, -6), (7, 1)]); L([(-7, 7.5), (7, 7.5)])
    elif name == "wheel":
        C(0, 0, 9.5); C(0, 0, 2.5); L([(-9.5, 0), (-2.5, 0)]); L([(2.5, 0), (9.5, 0)]); L([(0, 2.5), (0, 9.5)])
    elif name == "door":
        R(-6, -10, 6, 10, 1); C(3, 0.5, 1.1, True); L([(-9, 10), (9, 10)])
    elif name == "exit":
        L([(1, -9), (-8, -9), (-8, 9), (1, 9)]); L([(-3, 0), (9, 0)]); L([(5, -4), (9, 0), (5, 4)])
    elif name == "card":
        R(-10, -7, 10, 7, 1.5); R(2, -3, 7, 3, 0.8); L([(-7, -2), (-1, -2)]); L([(-7, 2), (-3, 2)])
    elif name == "seat":
        L([(-6, -9), (-6, 3), (7, 3)]); L([(-6, 3), (-6, 9)]); L([(7, 3), (7, 9)])
    elif name == "map":
        pts = [(-9, -6), (-3, -8), (3, -6), (9, -8), (9, 6), (3, 8), (-3, 6), (-9, 8)]
        L(pts, True); L([(-3, -8), (-3, 6)]); L([(3, -6), (3, 8)])
    elif name == "brief":
        R(-10, -5, 10, 8, 1.5); L([(-4, -5), (-4, -8), (4, -8), (4, -5)]); L([(-10, 1), (10, 1)])
    elif name == "house":
        L([(-10, -1), (0, -9), (10, -1)]); L([(-7, -3), (-7, 9), (7, 9), (7, -3)]); L([(-2, 9), (-2, 4), (2, 4), (2, 9)])
    elif name == "bank":
        L([(-10, -5), (0, -10), (10, -5)], True); L([(-10, 9), (10, 9)])
        for x in (-6, -2, 2, 6):
            L([(x, -2), (x, 6)])
    elif name == "gear":
        pts = []
        for t in range(8):
            for da, rr in ((-13, 7), (-8, 9.5), (8, 9.5), (13, 7)):
                a = math.radians(t * 45 + da)
                pts.append((rr * math.cos(a), rr * math.sin(a)))
        L(pts, True); C(0, 0, 3)
    elif name == "x":
        L([(-6, -6), (6, 6)]); L([(6, -6), (-6, 6)])
    elif name == "check":
        L([(-6, 0), (-2, 4), (6, -5)])
    elif name == "lock":
        R(-6, -1, 6, 9, 1.5); c.arc(cx, cy - 4 * k, 4 * k, 180, 360, col, sw)
        L([(-4, -4), (-4, -1)]); L([(4, -4), (4, -1)])
    elif name == "cross":
        L([(-2.5, -9), (2.5, -9), (2.5, -2.5), (9, -2.5), (9, 2.5), (2.5, 2.5), (2.5, 9), (-2.5, 9),
           (-2.5, 2.5), (-9, 2.5), (-9, -2.5), (-2.5, -2.5)], True)
    elif name == "wrench":
        L([(-8, 8), (0, 0)]); c.arc(cx + 3.5 * k, cy - 3.5 * k, 5 * k, 135, 45 + 360 - 1, col, sw)
    elif name == "box":
        R(-9, -7, 9, 8, 1); L([(-9, -2), (9, -2)]); L([(-2, -7), (-2, -2)]); L([(2, -7), (2, -2)])
    elif name == "chev_l":
        L([(3, -7), (-4, 0), (3, 7)])
    elif name == "chev_r":
        L([(-3, -7), (4, 0), (-3, 7)])
    elif name == "pin":
        L([(0, 9), (-6, 1), (-6.5, -3), (-4, -8), (0, -9.5), (4, -8), (6.5, -3), (6, 1)], True); C(0, -3, 2.2)


# ------------------------------------------------------------------ shared HUD
def minimap(c, heading=-20):
    cx, cy, R, rm = 152, 128, 104, 86
    c.shadow((cx - R, cy - R, cx + R, cy + R), R, blur=16, alpha=90, ellipse=True)
    c.frost((cx - R, cy - R, cx + R, cy + R), R, tint=(14, 16, 19, 175), ellipse=True, outline=(255, 255, 255, 40))
    mp = load_raw("v023_fullmap.jpg", BUILD)
    m = ImageEnhance.Brightness(cropref(mp, (418, 208, 558, 348), (960, 540))).enhance(0.8) if mp else fallback((200, 200))
    c.paste_img(m, (cx - rm, cy - rm, cx + rm, cy + rm), 0, ellipse=True)
    c.circle(cx, cy, rm, outline=(255, 255, 255, 50), width=1)
    # compass ring: ticks every 10 deg, longer every 30, cardinal letters (N in accent)
    for a in range(0, 360, 10):
        if a % 90 == 0:
            continue
        ang = math.radians(a - 90)
        r0 = 93 if a % 30 else 90
        c.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)), (cx + 100 * math.cos(ang), cy + 100 * math.sin(ang))],
               (255, 255, 255, 140 if a % 30 == 0 else 70), 1, caps=False)
    for a, ch, col in ((0, "ش", ACC), (90, "ق", TXT2), (180, "ج", TXT2), (270, "غ", TXT2)):
        ang = math.radians(a - 90)
        c.text(cx + 95 * math.cos(ang), cy + 95 * math.sin(ang) - 1, ch, 13, col, "c")
    # route + waypoint
    route = [(152, 128), (152, 100), (176, 88), (196, 62)]
    c.line(route, (4, 30, 36, 220), 7)
    c.line(route, ACC, 4)
    c.circle(196, 62, 6, fill=ACC, outline=ICON, width=1.5)
    # player
    # dark puck under the arrow (also hides the old yellow arrow baked into v023_fullmap.jpg)
    c.circle(cx, cy, 15, fill=(14, 16, 19, 235), outline=(255, 255, 255, 60), width=1)
    pts = [(cx + x, cy + y) for x, y in rot([(0, -11), (7.5, 8.5), (0, 4), (-7.5, 8.5)], heading)]
    c.poly([(x, y + 1.5) for x, y in pts], fill=(0, 0, 0, 150))
    c.poly(pts, fill=ICON)
    # location under the map
    c.text(cx, 252, "شارع المحطة", 18, TXT, "c", glow=True)
    c.text(cx, 276, "الوجهة: 350 م", 16, TXT2, "c", num=True, glow=True)


def balance_block(c, job=True):
    x = 1120
    c.text(x, 38, "الرصيد", 16, TXT2, "r", weight="regular", glow=True)
    w = c.text(x, 70, "185,000", 30, GOLD, "r", weight="semibold", num=True, glow=True)
    c.text(x - w - 8, 74, "دج", 18, TXT2, "r", glow=True)
    if job:
        c.circle(x - 4, 106, 4, fill=ACC)
        c.text(x - 16, 105, "سائق أجرة - في الخدمة", 16, TXT, "r", weight="medium", glow=True)


def phone_button(c, badge="2"):
    c.glass((1144, 24, 1232, 112), 24)
    icon(c, "phone", 1188, 68, 28)
    if badge:
        c.circle(1224, 30, 10, fill=ACC)
        c.text(1224, 29, badge, 13, INK, "c", num=True)


def round_btn(c, cx, cy, r, name, size=28, active=False):
    c.glass((cx - r, cy - r, cx + r, cy + r), r, ellipse=True,
            tint=(14, 40, 46, 175) if active else T_HUD, hair=A(ACC, 220) if active else HAIR)
    icon(c, name, cx, cy, size)


def hud_common(c, heading=-20):
    c.vscrim(0, 176, 120, 0)
    c.vscrim(496, 720, 0, 96)
    minimap(c, heading)
    balance_block(c)
    phone_button(c)
    round_btn(c, 1188, 176, 40, "camera")


def action_chip(c, x1, y0, name, label, sub):
    """compact contextual action: accent key tile at the right (RTL start) + label + context line"""
    tw = max(c.measure(label, 22), c.measure(sub, 16))
    x0 = x1 - (12 + 56 + 16 + tw + 24)
    c.glass((x0, y0, x1, y0 + 80), 20, tint=(14, 16, 19, 190))
    c.rrect((x1 - 68, y0 + 12, x1 - 12, y0 + 68), 14, fill=ACC)
    icon(c, name, x1 - 40, y0 + 40, 28, INK)
    tx = x1 - 12 - 56 - 16
    c.text(tx, y0 + 29, label, 22, TXT, "r")
    c.text(tx, y0 + 56, sub, 16, TXT2, "r", weight="regular")


def world_marker(c, x, y, name, dist="2 م"):
    """rendered in 3D space above the target; anchor dot on the object, glass disc above"""
    c.line([(x, y + 24), (x, y + 46)], (255, 255, 255, 170), 1.5, caps=False)
    c.circle(x, y + 49, 3, fill=ACC)
    c.glass((x - 22, y - 22, x + 22, y + 22), 22, ellipse=True, tint=(14, 16, 19, 185), hair=(255, 255, 255, 60), sh=70)
    c.circle(x, y, 27, outline=A(ACC, 210), width=1.5)
    icon(c, name, x, y, 20)
    c.text(x + 36, y, dist, 15, TXT, "l", num=True, glow=True)


def hold_button(c, b, r, progress, label, size=22):
    x0, y0, x1, y1 = b
    c.rrect(b, r, fill=GRAPHITE)
    if progress > 0:  # RTL: fills from the right edge
        px = x1 - (x1 - x0) * progress
        c.rrect((px, y0, x1, y1), r, fill=ACC_DEEP)
        c.line([(px + 1, y0 + 14), (px + 1, y1 - 14)], ACC, 2, caps=False)
    c.rrect(b, r, outline=A(ACC, 200), width=1.5)
    c.text((x0 + x1) / 2, (y0 + y1) / 2 - 1, label, size, TXT, "c")


def red_close(c, b):
    c.shadow(b, 24, blur=12, alpha=110)
    c.rrect(b, 24, fill=RED)
    icon(c, "x", (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 32)


# ------------------------------------------------------------------ 01 walking HUD
def screen_walk():
    c = Canvas(clean_bg("plaza.png"))
    hud_common(c)
    # joystick (idle, 60 %)
    c.frost((104, 440, 296, 632), 96, tint=(14, 16, 19, 60), ellipse=True, outline=(255, 255, 255, 70), width=1.5)
    c.shadow((160, 496, 240, 576), 40, blur=8, alpha=90, ellipse=True)
    c.circle(200, 536, 40, fill=(232, 235, 238, 215), outline=(255, 255, 255, 255), width=1)
    c.circle(200, 536, 14, outline=(120, 128, 134, 200), width=1.5)
    round_btn(c, 1168, 608, 52, "jump", 32)
    c.save("01_hud_walk.png")


# ------------------------------------------------------------------ 02 driving HUD
def speedometer(c, kmh=47, vmax=180, gear="D"):
    gx, gy, R = 640, 604, 88
    c.glass((gx - R, gy - R, gx + R, gy + R), R, ellipse=True, tint=(14, 16, 19, 170), sh=90)
    a0, sweep = 135, 270
    c.arc(gx, gy, 76, a0, a0 + sweep, (255, 255, 255, 40), 4)
    a1 = a0 + sweep * min(kmh, vmax) / vmax
    c.arc(gx, gy, 76, a0, a1, ACC, 4)
    for v in range(0, vmax + 1, 20):
        ang = math.radians(a0 + sweep * v / vmax)
        r0 = 63 if v % 60 == 0 else 67
        c.line([(gx + r0 * math.cos(ang), gy + r0 * math.sin(ang)), (gx + 71 * math.cos(ang), gy + 71 * math.sin(ang))],
               (255, 255, 255, 170 if v % 60 == 0 else 80), 1.5, caps=False)
    ang = math.radians(a1)
    c.circle(gx + 76 * math.cos(ang), gy + 76 * math.sin(ang), 4, fill=ICON)
    c.text(gx, gy - 10, str(kmh), 40, TXT, "c", weight="semibold", num=True)
    c.text(gx, gy + 22, "كم/سا", 15, TXT2, "c", weight="regular")
    for i, g in enumerate("PRND"):  # gear selector order as on the car (not mirrored)
        c.text(gx - 27 + i * 18, gy + 60, g, 14, ACC if g == gear else (255, 255, 255, 90), "c", num=True)


def pedal(c, b, ribs, active=False):
    c.glass(b, 20, tint=(14, 40, 46, 175) if active else T_HUD, hair=A(ACC, 220) if active else HAIR)
    x0, y0, x1, y1 = b
    cx = (x0 + x1) / 2
    for y in ribs:
        c.line([(cx - 24, y), (cx + 24, y)], (255, 255, 255, 200), 1.5, caps=False)


def screen_drive():
    c = Canvas(clean_bg("walk_street.png"))
    hud_common(c, heading=12)
    # exit (shown mid-hold at 47 km/h)
    round_btn(c, 1188, 296, 44, "exit", 28)
    c.arc(1188, 296, 49, 0, 360, (255, 255, 255, 40), 3)
    c.arc(1188, 296, 49, -90, -90 + 360 * 0.65, ACC, 3)
    c.glass((872, 272, 1128, 320), 24, tint=(14, 16, 19, 190))
    c.text(1108, 295, "استمر بالضغط للنزول", 18, TXT, "r", weight="medium")
    # steering
    round_btn(c, 160, 592, 64, "chev_l", 40)
    round_btn(c, 328, 592, 64, "chev_r", 40)
    # pedals: wide = brake, tall = gas (shape, not colour)
    pedal(c, (952, 552, 1088, 656), (588, 604, 620))
    pedal(c, (1112, 440, 1232, 656), range(488, 609, 24), active=True)
    speedometer(c)
    c.save("02_hud_drive.png")


# ------------------------------------------------------------------ phone
DEV, SCR = (176, 64, 1104, 656), (186, 74, 1094, 646)


def phone_frame(c, app=False):
    c.shadow(DEV, 44, blur=28, alpha=170, off=(0, 14))
    c.rrect(DEV, 44, fill=(10, 11, 13, 255), outline=(104, 110, 116, 255), width=1.5)   # metal edge
    c.rrect((178, 66, 1102, 654), 42, outline=(34, 36, 39, 255), width=1)
    c.rrect((860, 60, 940, 65), 2, fill=(72, 76, 80, 255))                                # volume
    c.rrect((964, 60, 1004, 65), 2, fill=(72, 76, 80, 255))                               # power
    if app:
        c.paste_grad(SCR, 34, (20, 23, 26), (10, 11, 13))
    else:
        wp = crop_bg("soho.png", (300, 60, 1160, 544))                                     # HUD-free region
        c.paste_img(ImageEnhance.Brightness(wp).enhance(0.75), SCR, 34)
        c.rrect(SCR, 34, fill=(6, 8, 10, 110))
    c.circle(206, 360, 7, fill=(0, 0, 0, 255), outline=(44, 48, 52, 255), width=1)       # punch-hole camera
    # status bar (RTL: time at the right)
    c.text(1070, 92, "14:32", 16, TXT, "r", weight="semibold", num=True)
    c.rrect((232, 86, 256, 98), 3, outline=A(TXT, 220), width=1.2)
    c.rrect((234.5, 88.5, 250, 95.5), 1.5, fill=A(TXT, 230))
    c.rrect((257, 90, 259, 94), 1, fill=A(TXT, 220))
    for i, rr in enumerate((3, 6.5, 10)):
        c.arc(282, 99, rr, 225, 315, A(TXT, 230), 1.5)
    c.circle(282, 98, 1.3, fill=TXT)
    for i in range(4):
        h = 4 + i * 2.5
        c.rrect((298 + i * 5, 98 - h, 301 + i * 5, 98), 0.8, fill=A(TXT, 230 if i < 3 else 90))
    c.rrect((576, 630, 704, 635), 2.5, fill=(255, 255, 255, 150))                         # home indicator
    red_close(c, (80, 64, 160, 144))


APPS = [("الخريطة", "map", ""), ("الوظائف", "brief", "1"), ("العقارات", "house", ""),
        ("البنك", "bank", ""), ("الإعدادات", "gear", "")]


def screen_phone():
    c = Canvas(clean_bg("plaza.png", blur=10, dark=0.45))
    phone_frame(c)
    # widgets: balance (bank style) at the right, job at the left
    c.glass((648, 120, 1070, 248), 24, tint=(14, 16, 19, 150), sh=0)
    c.text(1046, 146, "الرصيد المتاح", 16, TXT2, "r", weight="regular")
    w = c.text(1046, 188, "185,000", 36, GOLD, "r", weight="semibold", num=True)
    c.text(1046 - w - 10, 194, "دج", 20, TXT2, "r")
    c.text(1046, 228, "آخر عملية: أجرة رحلة 1,200 دج", 16, TXT2, "r", weight="regular", num=True)
    c.glass((210, 120, 632, 248), 24, tint=(14, 16, 19, 150), sh=0)
    c.text(608, 146, "الوظيفة", 16, TXT2, "r", weight="regular")
    c.text(608, 184, "سائق أجرة", 26, TXT, "r", weight="semibold")
    c.circle(602, 226, 4, fill=ACC)
    c.text(590, 225, "في الخدمة", 16, TXT, "r", weight="medium")
    c.text(234, 225, "ممتلكاتك: مرآب واحد", 16, TXT2, "l", weight="regular")
    # apps (first on the right)
    for i, (name, ic, badge) in enumerate(APPS):
        cx = 976 - i * 168
        c.glass((cx - 44, 280, cx + 44, 368), 22, tint=(28, 31, 35, 205), hair=(255, 255, 255, 34), sh=70)
        icon(c, ic, cx, 324, 32)
        c.text(cx, 392, name, 18, TXT, "c", weight="medium", glow=True)
        if badge:
            c.circle(cx + 40, 284, 10, fill=ACC)
            c.text(cx + 40, 283, badge, 13, INK, "c", num=True)
    # notifications
    c.text(1070, 428, "الإشعارات", 16, TXT2, "r", weight="regular")
    rows = [("brief", "وظيفة متاحة: سائق أجرة - تحتاج رخصة من مكتب الرخص", "قبل 5 د"),
            ("house", "عقار جديد في السوق: محل تجاري، شارع المحطة", "قبل 12 د")]
    for i, (ic, t, when) in enumerate(rows):
        y0 = 444 + i * 64
        c.glass((210, y0, 1070, y0 + 56), 16, tint=(14, 16, 19, 150), sh=0)
        c.rrect((1018, y0 + 10, 1054, y0 + 46), 10, fill=GRAPHITE)
        icon(c, ic, 1036, y0 + 28, 20)
        c.text(1004, y0 + 27, t, 18, TXT, "r", weight="medium")
        c.text(234, y0 + 27, when, 15, TXT2, "l", weight="regular", num=True)
    c.save("03_phone_home.png")


# ------------------------------------------------------------------ 04 licence office
LICENCES = [
    ("رخصة سائق أجرة", "الأجر: حتى 1,200 دج للرحلة", "wheel", "price", "15,000 دج"),
    ("رخصة عامل توصيل", "الأجر: 400 دج للطلب", "box", "owned", "مملوكة"),
    ("رخصة ميكانيكي", "الأجر: 2,000 دج للتصليح", "wrench", "price", "25,000 دج"),
    ("رخصة مسعف", "يتطلب: 10 ساعات عمل", "cross", "locked", "مقفلة"),
]


def screen_licence():
    c = Canvas(clean_bg("plaza.png", blur=8, dark=0.5))
    c.glass((64, 40, 1216, 680), 28, tint=T_PANEL, blur=24, sh=150)
    c.text(1176, 86, "مكتب الرخص", 32, TXT, "r", weight="semibold")
    c.text(1176, 122, "اختر رخصة لتفتح وظيفة جديدة", 18, TXT2, "r", weight="regular")
    red_close(c, (96, 56, 176, 136))
    c.text(400, 78, "رصيدك", 16, TXT2, "r", weight="regular")
    w = c.text(400, 110, "185,000", 26, GOLD, "r", weight="semibold", num=True)
    c.text(400 - w - 8, 114, "دج", 16, TXT2, "r")
    c.line([(104, 152), (1176, 152)], HAIR, 1, caps=False)
    for i, (title, sub, ic, kind, val) in enumerate(LICENCES):
        y0 = 168 + i * 112
        if i == 0:
            c.rrect((680, y0, 1176, y0 + 104), 16, fill=(255, 255, 255, 12))
            c.rrect((1170, y0 + 24, 1174, y0 + 80), 2, fill=ACC)
        if i < len(LICENCES) - 1:
            c.line([(696, y0 + 108), (1160, y0 + 108)], (255, 255, 255, 18), 1, caps=False)
        c.rrect((1096, y0 + 24, 1152, y0 + 80), 14, fill=GRAPHITE, outline=HAIR, width=1)
        icon(c, ic, 1124, y0 + 52, 28, ICON if kind != "locked" else TXT2)
        c.text(1080, y0 + 38, title, 22, TXT if kind != "locked" else TXT2, "r", weight="semibold")
        c.text(1080, y0 + 70, sub, 16, TXT2, "r", weight="regular", num=True)
        if kind == "price":
            c.text(704, y0 + 52, val, 20, GOLD, "l", weight="semibold", num=True)
        elif kind == "owned":
            w = c.text(704, y0 + 52, val, 18, GOLD, "l", weight="medium")
            icon(c, "check", 704 + w + 16, y0 + 52, 20, GOLD)
        else:
            w = c.text(704, y0 + 52, val, 18, TXT2, "l", weight="medium")
            icon(c, "lock", 704 + w + 16, y0 + 52, 20, TXT2)
    # detail
    c.text(640, 184, "الرخصة المحددة", 16, ACC, "r", weight="medium")
    c.text(640, 220, "رخصة سائق أجرة", 30, TXT, "r", weight="semibold")
    for j, ln in enumerate(["اعمل سائق أجرة في المدينة واستلم طلبات",
                            "الركاب من تطبيق الوظائف في هاتفك.",
                            "تحتاج سيارة تملكها أو سيارة مستأجرة."]):
        c.text(640, 264 + j * 28, ln, 18, TXT2, "r", weight="regular")
    for j, (lab, v) in enumerate([("السعر", "15,000 دج"), ("رصيدك الحالي", "185,000 دج"),
                                  ("رصيدك بعد الشراء", "170,000 دج")]):
        y = 384 + j * 48
        c.line([(104, y - 24), (640, y - 24)], (255, 255, 255, 18), 1, caps=False)
        c.text(640, y, lab, 18, TXT2, "r", weight="regular")
        c.text(104, y, v, 20, GOLD, "l", weight="semibold", num=True)
    c.line([(104, 504), (640, 504)], (255, 255, 255, 18), 1, caps=False)
    hold_button(c, (104, 528, 640, 608), 16, 0.4, "اضغط مطولاً للشراء")
    c.text(372, 636, "أفلت الزر للإلغاء", 16, TXT2, "c", weight="regular")
    c.save("04_licence_office.png")


# ------------------------------------------------------------------ 05 / 06 real estate
def realestate_list():
    c = Canvas(clean_bg("walk_street.png", blur=10, dark=0.45))
    phone_frame(c, app=True)
    c.glass((990, 104, 1070, 184), 20, tint=(30, 34, 38, 200), sh=0)
    icon(c, "chev_r", 1030, 144, 28)                                   # RTL back points right
    c.text(970, 132, "العقارات", 28, TXT, "r", weight="semibold")
    c.text(970, 164, "12 عقاراً متاحاً في المدينة", 16, TXT2, "r", weight="regular", num=True)
    c.text(400, 128, "رصيدك", 16, TXT2, "r", weight="regular")
    w = c.text(400, 160, "185,000", 24, GOLD, "r", weight="semibold", num=True)
    c.text(400 - w - 8, 164, "دج", 16, TXT2, "r")
    # segmented filter (RTL)
    c.rrect((726, 196, 1070, 252), 16, fill=(255, 255, 255, 10), outline=HAIR, width=1)
    for i, t in enumerate(["الكل", "شقق", "محلات", "مرائب"]):
        x1 = 1070 - i * 86
        if i == 0:
            c.rrect((x1 - 82, 200, x1 - 4, 248), 12, fill=(255, 255, 255, 34))
        c.text(x1 - 43, 223, t, 18, TXT if i == 0 else TXT2, "c", weight="medium")
    c.text(210, 224, "الترتيب: السعر", 16, TXT2, "l", weight="regular")
    shots = [crop_bg("plaza.png", (840, 190, 1216, 430)),
             crop_bg("soho.png", (830, 90, 1150, 294)),
             crop_bg("walk_street.png", (140, 180, 470, 390))]
    cards = [("محل", "محل تجاري", "شارع المحطة، 42 متر مربع", "150,000", "free"),
             ("شقة", "شقة F3", "الطابق 4، 78 متر مربع", "420,000", "short"),
             ("مرآب", "مرآب", "مبنى 12، 20 متر مربع", "", "owned")]
    for i, ((tag, title, sub, price, st), img) in enumerate(zip(cards, shots)):
        x1 = 1070 - i * 280
        x0 = x1 - 264
        owned = st == "owned"
        c.shadow((x0, 272, x1, 616), 16, blur=12, alpha=90)
        c.rrect((x0, 272, x1, 616), 16, fill=(24, 27, 30, 255), outline=A(GOLD, 200) if owned else HAIR, width=1)
        c.paste_img(img, (x0 + 8, 280, x1 - 8, 432), 12)
        tw = c.measure(tag, 15)
        c.glass((x1 - 16 - tw - 24, 290, x1 - 16, 318), 14, tint=(14, 16, 19, 170), sh=0)
        c.text(x1 - 28, 303, tag, 15, TXT, "r", weight="medium")
        c.text(x1 - 16, 458, title, 20, TXT, "r", weight="semibold")
        c.text(x1 - 16, 486, sub, 16, TXT2, "r", weight="regular", num=True)
        c.line([(x0 + 16, 508), (x1 - 16, 508)], (255, 255, 255, 18), 1, caps=False)
        if owned:
            w = c.text(x1 - 16, 540, "مملوك", 20, GOLD, "r", weight="semibold")
            icon(c, "check", x1 - 16 - w - 16, 540, 20, GOLD)
            c.text(x1 - 16, 580, "اضغط للإدارة", 16, TXT2, "r", weight="regular")
        else:
            w = c.text(x1 - 16, 540, price, 22, GOLD, "r", weight="semibold", num=True)
            c.text(x1 - 16 - w - 8, 544, "دج", 16, TXT2, "r")
            if st == "free":
                c.circle(x1 - 20, 580, 4, fill=ACC)
                c.text(x1 - 32, 579, "متاح للشراء", 16, ACC, "r", weight="medium")
            else:
                c.text(x1 - 16, 579, "ينقصك 235,000 دج", 16, RED, "r", weight="medium", num=True)
    return c


def screen_realestate_list():
    realestate_list().save("05_realestate_list.png")


def screen_realestate_confirm():
    c = realestate_list()
    c.rrect(SCR, 34, fill=(0, 0, 0, 160))
    m = (300, 140, 980, 620)
    c.shadow(m, 24, blur=18, alpha=170, off=(0, 10))
    c.rrect(m, 24, fill=(22, 25, 28, 252), outline=(255, 255, 255, 34), width=1)
    c.paste_img(crop_bg("plaza.png", (840, 190, 1216, 430)), (324, 164, 580, 324), 14)
    c.text(956, 176, "تأكيد الشراء", 16, ACC, "r", weight="medium")
    c.text(956, 210, "محل تجاري", 26, TXT, "r", weight="semibold")
    c.text(956, 244, "شارع المحطة، 42 متر مربع", 18, TXT2, "r", weight="regular", num=True)
    c.text(956, 272, "جاهز للاستعمال فوراً", 18, TXT2, "r", weight="regular")
    for j, (lab, v) in enumerate([("السعر", "150,000 دج"), ("رصيدك الحالي", "185,000 دج"),
                                  ("رصيدك بعد الشراء", "35,000 دج")]):
        y = 366 + j * 44
        c.line([(324, y - 22), (956, y - 22)], (255, 255, 255, 18), 1, caps=False)
        c.text(956, y, lab, 18, TXT2, "r", weight="regular")
        c.text(324, y, v, 20, GOLD, "l", weight="semibold", num=True)
    c.line([(324, 476), (956, 476)], (255, 255, 255, 18), 1, caps=False)
    hold_button(c, (540, 500, 956, 580), 16, 0.65, "اضغط مطولاً للشراء")
    c.rrect((324, 500, 524, 580), 16, outline=(255, 255, 255, 70), width=1.5)
    c.text(424, 539, "إلغاء", 22, TXT, "c", weight="medium")
    c.text(640, 600, "اضغط ثانية واحدة للتأكيد، أفلت للإلغاء", 16, TXT2, "c", weight="regular")
    c.save("06_realestate_confirm.png")


# ------------------------------------------------------------------ 07 interaction prompts
def screen_prompts():
    c = Canvas(Image.new("RGB", (W * S, H * S), (12, 14, 16)))
    old = load_raw("v024_door.jpg", BUILD)
    car = cropref(old, (830, 140, 1100, 285), (1280, 360)).filter(ImageFilter.GaussianBlur(0.6)) if old \
        else crop_bg("plaza.png", (650, 300, 1266, 632))
    # each tile = screen region (624..1240, 372..704) at 1:1; local = screen - (624, 372)
    tiles = [
        ((648, 16), car, "wheel", "اركب السيارة", "سيارتك - داسيا لوغان", "1 - السيارة", (250, 190), "2 م"),
        ((16, 16), crop_bg("plaza.png", (310, 180, 926, 512)), "door", "ادخل", "مدخل المستشفى", "2 - الباب", (160, 150), "4 م"),
        ((648, 372), crop_bg("plaza.png", (650, 150, 1266, 482)), "card", "مكتب الرخص", "شباك الرخص المهنية", "3 - المكتب", (220, 150), "2 م"),
        ((16, 372), crop_bg("walk_street.png", (20, 250, 636, 582)), "seat", "اجلس", "مقعد عمومي", "4 - المقعد", (140, 130), "1 م"),
    ]
    for (ox, oy), img, ic, label, sub, cap, mk, dist in tiles:
        c.paste_img(img, (ox, oy, ox + 616, oy + 332), 16)
        tx = lambda x: ox + x - 624
        ty = lambda y: oy + y - 372
        world_marker(c, ox + mk[0], oy + mk[1], ic, dist)
        round_btn(c, tx(1168), ty(608), 52, "jump", 32)
        action_chip(c, tx(1232), ty(448), ic, label, sub)
        w = c.measure(cap, 16)
        c.glass((ox + 616 - 16 - w - 28, oy + 16, ox + 616 - 16, oy + 52), 18, tint=(14, 16, 19, 200), sh=0)
        c.text(ox + 616 - 30, oy + 33, cap, 16, TXT, "r", weight="medium")
        c.rrect((ox, oy, ox + 616, oy + 332), 16, outline=(255, 255, 255, 36), width=1)
    c.save("07_interact_prompts.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if not os.path.exists(FONT_BOLD):
        sys.exit("font not found: " + FONT_BOLD)
    screen_walk()
    screen_drive()
    screen_phone()
    screen_licence()
    screen_realestate_list()
    screen_realestate_confirm()
    screen_prompts()
