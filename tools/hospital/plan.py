from PIL import Image, ImageDraw, ImageFont
F = '/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf'
S = 14; OX, OY = 40 * S + 30, 30 * S + 60          # local (x,y) -> px ; y up
W, H = 78 * S + 60, 60 * S + 120
im = Image.new('RGB', (W, H), (245, 244, 240)); d = ImageDraw.Draw(im)
def P(x, y): return (OX + x * S, OY - y * S)
def rect(x0, y0, x1, y1, fill, txt='', fs=20, outline=(60, 60, 60), w=3, col=(25, 25, 25)):
    a = P(x0, y1); b = P(x1, y0); d.rectangle((a[0], a[1], b[0], b[1]), fill=fill, outline=outline, width=w)
    if txt:
        for i, line in enumerate(txt.split('\n')):
            n = len(txt.split('\n'))
            d.text(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + (i - (n - 1) / 2) * (fs + 4)), line, font=ImageFont.truetype(F, fs), fill=col, anchor='mm')
COR = (225, 225, 220); ROOM = (255, 255, 255); OR = (205, 235, 230); ER = (250, 215, 210); LOB = (220, 235, 250); CORE = (200, 200, 205)
# buildings outline areas
# corridor north wing
rect(-38, 14, 22, 17.5, COR, 'الرواق الرئيسي', 18)
for i, t in enumerate(['استشارة 1', 'استشارة 2', 'استشارة 3', 'مخبر\nالتحاليل']):
    rect(-24 + i * 7, 17.5, -17 + i * 7, 26, ROOM, t, 18)
rect(4, 17.5, 8, 26, (235, 235, 235), 'تعقيم', 16)
rect(8, 17.5, 15, 26, OR, 'غرفة\nعمليات 1', 18); rect(15, 17.5, 22, 26, OR, 'غرفة\nعمليات 2', 18)
# west wing: ward
rect(-38, 14, -24, 26, ROOM, '')
rect(-38, 20, -24, 26, ROOM, 'غرفة مرضى\n(2 أسرّة)', 17); rect(-38, 17.5, -24, 20, COR, '')
rect(-34.5, -4, -27.5, 14, COR, 'رواق', 16)
for (y0, t) in ((7, 'غرفة مرضى 1'), (0.5, 'غرفة مرضى 2')):
    rect(-38, y0 - 4.5 + 4, -34.5, y0 + 7 - 0.5, ROOM, 'غرفة\n' + t[-1], 15)
    rect(-27.5, y0 - 4.5 + 4, -24, y0 + 7 - 0.5, ROOM, 'غرفة\n' + str(int(t[-1]) + 2), 15)
rect(-38, -4, -34.5, 0, ROOM, 'حمام', 14); rect(-27.5, -4, -24, 0, ROOM, 'حمام', 14)
# main block: lobby
rect(-24, -4, 8, 14, LOB, '')
rect(-24, -4, 8, 6, LOB, '', 22); d.text(P(-8, 4.3), 'الاستقبال + قاعة الانتظار', font=ImageFont.truetype(F, 22), fill=(25,25,25), anchor='mm')
d.rectangle((*P(-11, 1.5), *P(-1, 0.3)), fill=(150, 110, 70)); d.text(P(-6, -0.4), 'مكتب الاستقبال', font=ImageFont.truetype(F, 15), fill=(90, 60, 30), anchor='mm')
for k in range(4): d.rectangle((*P(-21 + k * 2.2, -1), *P(-19.6 + k * 2.2, -2.2)), fill=(90, 120, 150))
for k in range(4): d.rectangle((*P(1 + k * 1.6, -1), *P(2.2 + k * 1.6, -2.2)), fill=(90, 120, 150))
rect(-24, 6, -16, 14, ROOM, 'صيدلية', 18); rect(-16, 6, -8, 14, CORE, 'مصاعد\n+ درج', 17); rect(-8, 6, 0, 14, ROOM, 'إدارة', 18); rect(0, 6, 8, 14, ROOM, 'كافيتيريا', 17)
rect(8, -4, 20, 14, (230, 230, 245), 'الأشعة\n(راديو + سكانير)', 18)
# vestibule
rect(-12, -10, 0, -4, (240, 248, 252), 'المدخل\n(باب أوتوماتيك)', 15)
# ER
rect(22, -18, 36, -4, ER, '')
rect(22, -11, 29, -4, ER, 'إنعاش', 17); rect(29, -11, 36, -4, ER, 'فرز\n(Triage)', 16)
rect(22, -18, 36, -11, ER, 'الاستعجالات: 4 أسرّة', 17)
rect(20, -6, 22, 14, COR, '', 0)
d.text(P(29, -21), 'مدخل الإسعاف ↑', font=ImageFont.truetype(F, 18), fill=(180, 20, 20), anchor='mm')
d.text(P(-6, -12.5), 'الدخول ↑', font=ImageFont.truetype(F, 18), fill=(20, 60, 160), anchor='mm')
d.text((W / 2, 25), 'مخطط الطابق الأرضي — مستشفى المدينة', font=ImageFont.truetype(F, 30), fill=(20, 20, 20), anchor='mm')
d.text((W - 20, H - 25), 'N ↑   مقياس: 10 م', font=ImageFont.truetype(F, 18), fill=(60, 60, 60), anchor='rm')
d.line((*P(-38, -27), *P(-28, -27)), fill=(0, 0, 0), width=4)
im.save('/tmp/plan.jpg', quality=90)
