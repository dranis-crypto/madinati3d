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
# 8) door name plates atlas (8 rows of 1024x128) + corridor direction sign
names = [('استشارة 1', 'CONSULTATION 1'), ('استشارة 2', 'CONSULTATION 2'), ('استشارة 3', 'CONSULTATION 3'), ('مخبر التحاليل', 'LABORATORY'),
         ('تعقيم', 'STERILIZATION'), ('غرفة العمليات 1', 'OPERATING ROOM 1'), ('غرفة العمليات 2', 'OPERATING ROOM 2'), ('مدير المستشفى', 'HOSPITAL DIRECTOR')]
im = Image.new('RGBA', (1024, 1024), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
for i, (a, e) in enumerate(names):
    y = i * 128; col = (16, 70, 90) if i < 5 else ((30, 110, 100) if i < 7 else (120, 25, 35))
    d.rectangle((0, y, 1024, y + 127), fill=col); d.rectangle((0, y + 118, 1024, y + 127), fill=(235, 235, 235))
    d.text((512, y + 42), ar(a), font=ImageFont.truetype(B, 54), fill='white', anchor='mm')
    d.text((512, y + 95), e, font=ImageFont.truetype(B, 30), fill=(215, 230, 232), anchor='mm')
im.save('tex/plates.png')
im = Image.new('RGBA', (1024, 256), (16, 70, 90, 255)); d = ImageDraw.Draw(im)
AR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
d.line((512, 15, 512, 135), fill=(200, 220, 225), width=4)
d.text((30, 75), '←', font=ImageFont.truetype(AR, 70), fill='white', anchor='lm')
d.text((290, 50), ar('المدير'), font=ImageFont.truetype(B, 44), fill='white', anchor='mm'); d.text((290, 108), ar('الاستشارة'), font=ImageFont.truetype(B, 44), fill='white', anchor='mm')
d.text((994, 75), '→', font=ImageFont.truetype(AR, 70), fill='white', anchor='rm')
d.text((734, 50), ar('العمليات'), font=ImageFont.truetype(B, 44), fill='white', anchor='mm'); d.text((734, 108), ar('المخبر'), font=ImageFont.truetype(B, 44), fill='white', anchor='mm')
d.line((20, 150, 1004, 150), fill=(200, 220, 225), width=3)
d.text((512, 205), ar('↓ الاستقبال  /  RECEPTION'), font=ImageFont.truetype(B, 44), fill=(215, 230, 232), anchor='mm')
im.save('tex/sign_dir.png')
# 9) garage signs: "P -1" + lifts
im = Image.new('RGBA', (512, 256), (20, 60, 150, 255)); d = ImageDraw.Draw(im)
d.text((130, 128), 'P', font=ImageFont.truetype(B, 190), fill='white', anchor='mm')
d.text((360, 90), '-1', font=ImageFont.truetype(B, 110), fill='white', anchor='mm', direction='ltr')
d.text((360, 200), ar('موقف السيارات'), font=ImageFont.truetype(B, 38), fill='white', anchor='mm')
im.save('tex/sign_p.png')
# 10) operation in progress light
im = Image.new('RGBA', (512, 128), (150, 10, 10, 255)); d = ImageDraw.Draw(im)
d.text((256, 64), ar('عملية جارية'), font=ImageFont.truetype(B, 64), fill=(255, 235, 235), anchor='mm')
im.save('tex/sign_op.png')
# 11) first floor door plates (8 rows)
names2 = [('مكتب الإدارة 1', 'ADMINISTRATION 1'), ('مكتب الإدارة 2', 'ADMINISTRATION 2'), ('مكتب الإدارة 3', 'ADMINISTRATION 3'), ('قاعة الاجتماعات', 'MEETING ROOM'),
          ('استراحة الطاقم', 'STAFF LOUNGE'), ('تبديل الملابس', 'LOCKER ROOM'), ('الطابق 1', 'FLOOR 1'), ('خاص بالطاقم', 'STAFF ONLY')]
im = Image.new('RGBA', (1024, 1024), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
for i, (a, e) in enumerate(names2):
    y = i * 128; col = (16, 70, 90) if i < 6 else ((60, 64, 70) if i == 6 else (150, 20, 25))
    d.rectangle((0, y, 1024, y + 127), fill=col); d.rectangle((0, y + 118, 1024, y + 127), fill=(235, 235, 235))
    d.text((512, y + 42), ar(a), font=ImageFont.truetype(B, 54), fill='white', anchor='mm')
    d.text((512, y + 95), e, font=ImageFont.truetype(B, 30), fill=(215, 230, 232), anchor='mm')
im.save('tex/plates2.png')
# 12) staff only sign for the garage barrier
im = Image.new('RGBA', (1024, 256), (240, 240, 240, 255)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, 1024, 256), outline=(190, 20, 25), width=18)
d.ellipse((40, 40, 216, 216), fill=(190, 20, 25)); d.rectangle((70, 112, 186, 144), fill='white')
d.text((625, 92), ar('خاص بالطاقم الطبي'), font=ImageFont.truetype(B, 58), fill=(190, 20, 25), anchor='mm')
d.text((620, 190), 'STAFF ONLY', font=ImageFont.truetype(B, 60), fill=(40, 40, 40), anchor='mm')
im.save('tex/sign_staff.png')
# 13) road paint: ER text, disabled-bay pictogram, arrow
im = Image.new('RGBA', (1024, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.text((512, 150), ar('إسعاف فقط'), font=ImageFont.truetype(B, 170), fill=(255, 255, 255, 235), anchor='mm')
d.text((512, 390), 'AMBULANCE ONLY', font=ImageFont.truetype(B, 120), fill=(255, 255, 255, 235), anchor='mm')
im.save('tex/road_er.png')
im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.ellipse((215, 70, 285, 140), fill='white'); d.line((250, 150, 240, 300), fill='white', width=34); d.line((240, 300, 350, 300), fill='white', width=30)
d.line((350, 300, 380, 420), fill='white', width=30); d.line((245, 210, 330, 210), fill='white', width=26)
d.arc((120, 230, 330, 440), 100, 330, fill='white', width=28)
im.save('tex/pict_dis.png')
im = Image.new('RGBA', (256, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rectangle((103, 200, 153, 500), fill=(255, 255, 255, 235)); d.polygon([(128, 20), (230, 220), (26, 220)], fill=(255, 255, 255, 235))
im.save('tex/road_arrow.png')
