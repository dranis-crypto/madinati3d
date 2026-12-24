# accordion legend panel mock-ups: map_mock_full_legend.png (collapsed) and map_legend_open.png (one category open, item selected)
import sys, math, json; sys.path.insert(0, '/home/claude/agents/design/tools')
import map_mock as M
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from iconlib import icon_image, hex2rgb, ICONS
D = M.D; BJ = M.BJ; FONT = M.FONT
F = lambda s: ImageFont.truetype(FONT, s)
CATS = [(c['cat'], c['types']) for c in BJ['legend'] if not c.get('conditional')]
OWNED = ('ممتلكاتي', ['owned_property'])
NAME = {t: v['ar'].split(' (')[0] for t, v in BJ['types'].items()}
NAME.update({'owned_property': 'فيلا اشتريتها', 'real_estate': 'مكتب العقارات', 'farm': 'زراعة', 'logging': 'قطع الأشجار', 'fishing': 'صيد السمك', 'farm_depot': 'مستودع المحاصيل (بيع)', 'sawmill': 'منشرة الخشب (بيع)', 'ore_depot': 'مستودع المعادن (بيع)', 'clothes': 'متجر ملابس', 'post_office': 'مكتب البريد', 'lowrise': 'عمارة صغيرة', 'mansion': 'قصر', 'parking_garage': 'حظيرة متعددة الطوابق', 'taxi': 'سيارات الأجرة'})
BY = {}
for b in BJ['buildings']: BY.setdefault(b['type'], []).append(b)
def nearest(t, px, pz):
    return min(math.hypot(b['icon_pos'][0] - px, b['icon_pos'][1] - pz) for b in BY.get(t, [{'icon_pos': (1e9, 1e9)}]))
def dist_txt(m): return f'{m / 1000:.1f} كم' if m >= 1000 else f'{int(round(m / 10) * 10)} م'
def rtl(d, xy, txt, font, fill, anchor='ra'): d.text(xy, txt, font=font, fill=fill, anchor=anchor, direction='rtl', language='ar')
def chevron(d, x, y, open_, col=(200, 200, 205)):
    if open_: d.line([(x - 6, y - 3), (x, y + 3), (x + 6, y - 3)], fill=col, width=3, joint='curve')      # pointing down = open
    else: d.line([(x + 3, y - 6), (x - 3, y), (x + 3, y + 6)], fill=col, width=3, joint='curve')          # pointing left (RTL: towards the content) = closed
def switch(d, x, y, on, col):
    d.rounded_rectangle((x, y - 10, x + 36, y + 10), radius=10, fill=col if on else (70, 72, 78))
    cx = x + 26 if on else x + 10; d.ellipse((cx - 8, y - 8, cx + 8, y + 8), fill=(245, 245, 245))
def panel(img, x0, y0, w, h, open_cat=None, selected=None, off=(), player=(0, 0), scroll=0, owned=False):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=16, fill=(16, 17, 20, 236), outline=(255, 255, 255, 36))
    xr = x0 + w - 18
    rtl(d, (xr, y0 + 16), 'دليل الخريطة', F(21), (255, 255, 255))
    # search box
    sy = y0 + 54; d.rounded_rectangle((x0 + 14, sy, x0 + w - 14, sy + 38), radius=10, fill=(32, 34, 39), outline=(255, 255, 255, 28))
    d.ellipse((xr - 22, sy + 10, xr - 8, sy + 24), outline=(170, 170, 178), width=2); d.line((xr - 10, sy + 22, xr - 4, sy + 29), fill=(170, 170, 178), width=2)
    rtl(d, (xr - 32, sy + 8), 'بحث عن مكان...', F(15), (130, 132, 140))
    clip_top = sy + 50; y = clip_top - scroll; rows = Image.new('RGBA', img.size, (0, 0, 0, 0)); rd = ImageDraw.Draw(rows)
    for name, types in CATS + ([OWNED] if owned else []):
        is_open = name == open_cat; on = name not in off
        col = hex2rgb(ICONS[types[0]][0])
        rd.rounded_rectangle((x0 + 10, y, x0 + w - 10, y + 46), radius=10, fill=(30, 32, 37, 255) if is_open else (24, 26, 30, 255))
        rows.alpha_composite(icon_image(types[0], 10), (int(xr - 28), int(y + 9)))
        rtl(rd, (xr - 36, y + 11), name, F(17), (240, 240, 240) if on else (130, 130, 135))
        total = sum(len(BY.get(t, [])) for t in types) if name != 'ممتلكاتي' else 1
        rd.text((x0 + 104, y + 13), f'{total}', font=F(14), fill=(150, 152, 160), anchor='la')
        switch(rd, x0 + 54, y + 23, on, col); chevron(rd, x0 + 30, y + 23, is_open)
        y += 52
        if is_open:
            for t in types:
                n = len(BY.get(t, [])) if t != 'owned_property' else 1; sel = t == selected
                if sel: rd.rounded_rectangle((x0 + 18, y - 2, x0 + w - 18, y + 34), radius=8, fill=(60, 52, 28, 255), outline=(230, 190, 80, 255))
                rows.alpha_composite(icon_image(t, 9), (int(xr - 34), int(y + 2)))
                rtl(rd, (xr - 42, y + 6), NAME[t], F(15), (230, 230, 230))
                info = (f'× {n}  ·  أقرب {dist_txt(nearest(t, *player))}' if n > 1 else f'{dist_txt(nearest(t, *player))}') if t != 'owned_property' else 'تشيلسي · 1.4 كم'
                rtl(rd, (x0 + 150, y + 8), info, F(13), (160, 162, 170))
                rd.line((x0 + 32, y + 9, x0 + 26, y + 16, x0 + 32, y + 23), fill=(120, 120, 128), width=2)   # small "go" arrow
                y += 38
            y += 6
    # clip the list to the panel and fade the bottom when it overflows
    mask = Image.new('L', img.size, 0); md = ImageDraw.Draw(mask); md.rectangle((x0, clip_top, x0 + w, y0 + h - 12), fill=255)
    lay.paste(rows, (0, 0), Image.composite(rows, Image.new('RGBA', img.size, (0, 0, 0, 0)), mask).split()[3])
    if y > y0 + h - 12:
        for i in range(40):
            d.line((x0 + 2, y0 + h - 12 - i, x0 + w - 2, y0 + h - 12 - i), fill=(16, 17, 20, int(230 * (1 - i / 40))))
        total_h = y + scroll - clip_top; vis = y0 + h - 12 - clip_top
        bh = max(30, vis * vis / total_h); by = clip_top + (scroll / total_h) * vis
        d.rounded_rectangle((x0 + 4, by, x0 + 8, by + bh), radius=2, fill=(255, 255, 255, 90))
    img.alpha_composite(lay)
def close_btn(img):
    d = ImageDraw.Draw(img); W = img.width
    d.ellipse((W - 66, 14, W - 14, 66), fill=(0, 0, 0, 170)); d.line((W - 50, 30, W - 30, 50), fill='white', width=4); d.line((W - 30, 30, W - 50, 50), fill='white', width=4)
Wv, Hv = 1280, 720
# 1) collapsed panel over the whole-city map
k = min(Wv / (M.CX1 - M.GX0), (Hv - 40) / (M.GZ1 - M.GZ0)) * 0.98
im, _ = M.render(Wv, Hv, (M.GX0 + M.CX1) / 2 + 380, (M.GZ0 + M.GZ1) / 2 + 30, k, tiers=(1, 2), s_icon=11, grid=2.2)
im = im.convert('RGBA'); M.player_arrow(im, (0 - (M.GX0 + M.CX1) / 2 - 380) * k + Wv / 2, (0 - (M.GZ0 + M.GZ1) / 2 - 30) * k + Hv / 2)
panel(im, Wv - 380, 76, 362, 630); close_btn(im)
ImageDraw.Draw(im).text((20, Hv - 26), '© OpenStreetMap contributors', font=F(13), fill=(150, 150, 150))
im.convert('RGB').save(D + 'map_mock_full_legend.png')
# 2) open state: الوظائف expanded, "ميكانيك" tapped -> map centred + highlighted on it
mech = BY['mechanic'][0]; mx, mz = mech['icon_pos']; k2 = 0.9
im, _ = M.render(Wv, Hv, mx + 190 / k2, mz, k2, tiers=(1, 2), s_icon=11, grid=2.1)
im = im.convert('RGBA'); d = ImageDraw.Draw(im)
sx, sy = (mx - (mx + 190 / k2)) * k2 + Wv / 2, Hv / 2
for r, a in ((34, 255), (46, 140), (58, 60)): d.ellipse((sx - r, sy - r, sx + r, sy + r), outline=(255, 205, 70, a), width=3)
im.alpha_composite(icon_image('mechanic', 15), (int(sx - 21), int(sy - 21)))
card = (sx - 120, sy + 66, sx + 120, sy + 132); d.rounded_rectangle(card, radius=12, fill=(16, 17, 20, 235), outline=(230, 190, 80))
rtl(d, (card[2] - 14, card[1] + 8), mech['name_ar'], F(16), (255, 255, 255)); rtl(d, (card[2] - 14, card[1] + 34), f"وظيفة · على بعد {dist_txt(math.hypot(mx, mz))}", F(13), (190, 190, 195))
d.rounded_rectangle((card[0] + 10, card[1] + 16, card[0] + 92, card[1] + 50), radius=8, fill=(230, 190, 80)); rtl(d, (card[0] + 84, card[1] + 22), 'طريق GPS', F(14), (20, 20, 20))
panel(im, Wv - 380, 76, 362, 630, open_cat='الوظائف الرئيسية', selected='mechanic', owned=True); close_btn(im)
d = ImageDraw.Draw(im); d.text((20, Hv - 26), '© OpenStreetMap contributors', font=F(13), fill=(150, 150, 150))
im.convert('RGB').save(D + 'map_legend_open.png'); print('legend mocks ok')
