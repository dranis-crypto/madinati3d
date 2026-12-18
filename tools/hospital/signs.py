from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
B = '/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf'
def ar(t): return t
def logo(d, cx, cy, r, col, lw):
    # our own mark: a heart outline with a cross inside
    import math
    pts = []
    for i in range(200):
        t = i / 200 * 2 * math.pi
        x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * r / 17, cy - y * r / 17))
    d.line(pts + [pts[0]], fill=col, width=lw, joint='curve')
    a = r * 0.22; b = r * 0.62
    d.rectangle((cx - a, cy - b + r * 0.05, cx + a, cy + b - r * 0.25 + r * 0.05), fill=col)
    d.rectangle((cx - b + r * 0.1, cy - a - r * 0.05, cx + b - r * 0.1, cy + a - r * 0.05), fill=col)
# 1) main sign (red letters on transparent, lit later by emission)
im = Image.new('RGBA', (2048, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
logo(d, 230, 256, 190, (235, 20, 25, 255), 26)
d.text((470, 150), ar('مستشفى المدينة'), font=ImageFont.truetype(B, 150), fill=(235, 20, 25, 255), anchor='lm')
d.text((475, 370), 'CITY HOSPITAL', font=ImageFont.truetype(B, 120), fill=(235, 20, 25, 255), anchor='lm')
im.save('tex/sign_main.png')
# 2) glass decal: white logo + names (frosted)
im = Image.new('RGBA', (1024, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
logo(d, 170, 256, 130, (255, 255, 255, 235), 18)
d.text((320, 190), ar('مستشفى المدينة'), font=ImageFont.truetype(B, 74), fill=(255, 255, 255, 235), anchor='lm')
d.text((322, 320), 'CITY HOSPITAL', font=ImageFont.truetype(B, 64), fill=(255, 255, 255, 235), anchor='lm')
im.save('tex/decal_logo.png')
# 3) round stickers: automatic door + no smoking + no animals(paw)
im = Image.new('RGBA', (768, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
c = (128, 128); d.ellipse((8, 8, 248, 248), fill=(245, 245, 245, 240), outline=(40, 40, 40, 255), width=6)
d.text((128, 70), 'AUTOMATIC', font=ImageFont.truetype(B, 26), fill=(30, 30, 30, 255), anchor='mm')
d.text((128, 105), 'DOOR', font=ImageFont.truetype(B, 30), fill=(30, 30, 30, 255), anchor='mm')
d.text((128, 150), ar('باب أوتوماتيكي'), font=ImageFont.truetype(B, 22), fill=(200, 20, 20, 255), anchor='mm')
d.line((70, 195, 186, 195), fill=(30, 30, 30, 255), width=5); d.polygon([(70, 195), (90, 183), (90, 207)], fill=(30, 30, 30, 255)); d.polygon([(186, 195), (166, 183), (166, 207)], fill=(30, 30, 30, 255))
for k, kind in ((1, 'smoke'), (2, 'paw')):
    ox = k * 256; d.ellipse((ox + 8, 8, ox + 248, 248), fill=(250, 250, 250, 240))
    if kind == 'smoke':
        d.rectangle((ox + 50, 120, ox + 180, 145), fill=(30, 30, 30, 255)); d.rectangle((ox + 180, 120, ox + 205, 145), fill=(220, 120, 40, 255))
        for i in range(3): d.arc((ox + 185 + i * 6, 60 + i * 10, ox + 215, 115), 200, 340, fill=(90, 90, 90, 255), width=4)
    else:
        d.ellipse((ox + 90, 125, ox + 166, 195), fill=(30, 30, 30, 255))
        for (x, y) in ((70, 100), (103, 70), (153, 70), (186, 100)): d.ellipse((ox + x - 17, y - 20, ox + x + 17, y + 20), fill=(30, 30, 30, 255))
    d.ellipse((ox + 8, 8, ox + 248, 248), outline=(215, 20, 20, 255), width=20); d.line((ox + 48, 48, ox + 208, 208), fill=(215, 20, 20, 255), width=20)
im.save('tex/stickers.png')
# 4) ER sign: "طوارئ  EMERGENCY"
im = Image.new('RGBA', (2048, 320), (180, 15, 20, 255)); d = ImageDraw.Draw(im)
d.text((540, 160), ar('الاستعجالات'), font=ImageFont.truetype(B, 120), fill='white', anchor='mm')
d.text((1500, 160), 'EMERGENCY', font=ImageFont.truetype(B, 130), fill='white', anchor='mm')
im.save('tex/sign_er.png')
# 5) reception hanging sign
im = Image.new('RGBA', (1024, 256), (16, 70, 90, 255)); d = ImageDraw.Draw(im)
d.text((512, 85), ar('الاستقبال'), font=ImageFont.truetype(B, 92), fill='white', anchor='mm')
d.text((512, 195), 'RECEPTION', font=ImageFont.truetype(B, 64), fill=(200, 230, 235), anchor='mm')
im.save('tex/sign_recep.png')
# 6) pharmacy sign: green cross + names
im = Image.new('RGBA', (1024, 256), (20, 130, 70, 255)); d = ImageDraw.Draw(im)
d.rectangle((70, 98, 210, 158), fill='white'); d.rectangle((110, 58, 170, 198), fill='white')
d.text((620, 85), ar('صيدلية'), font=ImageFont.truetype(B, 96), fill='white', anchor='mm')
d.text((620, 195), 'PHARMACY', font=ImageFont.truetype(B, 62), fill=(215, 245, 225), anchor='mm')
im.save('tex/sign_pharm.png')
# 7) lift sign
im = Image.new('RGBA', (512, 256), (60, 64, 70, 255)); d = ImageDraw.Draw(im)
d.polygon([(70, 110), (110, 50), (150, 110)], fill='white'); d.polygon([(70, 150), (110, 210), (150, 150)], fill='white')
d.text((340, 95), ar('المصاعد'), font=ImageFont.truetype(B, 70), fill='white', anchor='mm')
d.text((340, 185), 'LIFTS', font=ImageFont.truetype(B, 52), fill=(220, 220, 220), anchor='mm')
im.save('tex/sign_lift.png')
