from PIL import Image, ImageDraw, ImageFont
F = '/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf'
S = 11; W, H = 86 * S + 40, 96 * S + 110
OX, OY = 43 * S + 20, 40 * S + 80
im = Image.new('RGB', (W, H), (60, 62, 66)); d = ImageDraw.Draw(im)
def P(x, y): return (OX + x * S, OY - y * S)
def R(x0, y0, x1, y1, fill, outline=None, w=1):
    a = P(x0, y1); b = P(x1, y0); d.rectangle((a[0], a[1], b[0], b[1]), fill=fill, outline=outline, width=w)
def T(x, y, t, fs=14, c=(20, 20, 20)): d.text(P(x, y), t, font=ImageFont.truetype(F, fs), fill=c, anchor='mm')
def circ(x, y, r, fill, outline=None): a = P(x - r, y + r); b = P(x + r, y - r); d.ellipse((a[0], a[1], b[0], b[1]), fill=fill, outline=outline, width=2)
GRASS = (110, 150, 80); PAVE = (205, 200, 190); ASPH = (75, 77, 80); BLD = (235, 235, 232); SIDE = (180, 178, 172)
R(-44, -48, 44, -41, ASPH); T(0, -44.5, 'الشارع', 16, (230, 230, 230))
R(-44, -41, 44, -39, SIDE)                                                          # public sidewalk
R(-38, -39, 38, 39, GRASS)
# buildings
for (x0, y0, x1, y1) in ((-20, -4, 8, 14), (8, -4, 20, 14), (-38, 14, 22, 26), (-38, -4, -24, 14), (22, -18, 36, -4)): R(x0, y0, x1, y1, BLD, (120, 120, 120), 2)
T(-6, 6, 'المبنى الرئيسي', 15); T(29, -11, 'الاستعجالات', 14, (170, 20, 20))
# entrance plaza + building-front sidewalk
R(-20, -12, 8, -4, PAVE); R(-24, -7, 20, -4, SIDE)
for x in (-17, -12, 0, 5): circ(x, -10.5, 0.9, (60, 110, 50))                     # trees in grates
R(-12.5, -7.5, 0.5, -4, (225, 225, 230), (90, 90, 90)); T(-6, -5.8, 'مظلة المدخل', 11)
# drop-off loop (one way) with island
R(-21, -24, 9, -12, ASPH); R(-15, -21, 3, -15, GRASS, (240, 240, 240), 3); T(-11, -18, 'ورود', 12, (255, 255, 255)); T(-1, -18, 'ورود', 12, (255, 255, 255))
R(-21, -41, -15, -24, ASPH); R(3, -41, 9, -24, ASPH)
d.polygon([P(-18, -30), P(-19, -32), P(-17, -32)], fill='white'); d.polygon([P(6, -32), P(5, -30), P(7, -30)], fill='white')
T(-18, -35, 'دخول', 12, (255, 255, 255)); T(6, -35, 'خروج', 12, (255, 255, 255))
for x in range(-20, -15): R(x + 0.1, -40.5, x + 0.6, -39.5, (240, 240, 240))
for x in range(4, 9): R(x + 0.1, -40.5, x + 0.6, -39.5, (240, 240, 240))
# pedestrian path from the street to the plaza, hedges
R(-8, -39, -4, -24, PAVE); R(-8, -24, -4, -12, PAVE)
for y in range(-38, -25, 2): R(-9.2, y, -8.4, y + 1.6, (50, 100, 45)); R(-3.6, y, -2.8, y + 1.6, (50, 100, 45))
# totem sign
R(-13, -38.5, -10, -37.5, (200, 30, 30)); T(-11.5, -36.5, 'لافتة المستشفى', 11, (255, 255, 255))
# staff garage ramp
R(-37.5, -39, -30.5, -10, (120, 120, 125)); T(-34, -25, 'منحدر الكراج', 12, (255, 255, 255)); T(-34, -28, '(الطاقم)', 11, (255, 255, 255))
# visitor parking with tree islands
R(-29.5, -37, -22, -12, ASPH)
for i in range(10): R(-29.5, -36.5 + i * 2.5, -26.5, -36.4 + i * 2.5, (240, 240, 240)); R(-25, -36.5 + i * 2.5, -22, -36.4 + i * 2.5, (240, 240, 240))
R(-29.5, -36.5, -26.5, -34, (40, 90, 200)); T(-28, -35.2, 'معاق', 9, (255, 255, 255))
R(-26.4, -37, -25.1, -12, (225, 225, 225))
for y in (-37.8, -11.2): R(-29.5, y - 0.6, -22, y + 0.6, GRASS); circ(-25.7, y, 0.9, (60, 110, 50))
T(-25.7, -10, 'باركينغ الزوار', 12, (255, 255, 255))
# ER road + ambulance bay
R(26, -41, 34, -18, ASPH); R(23, -26, 37, -18, (150, 40, 40)); T(30, -22, 'إسعاف', 13, (255, 255, 255)); T(30, -33, 'طريق الإسعاف', 12, (255, 255, 255))
# street trees along frontage + lamp posts
for x in (-36, -21, -1, 13, 19, 23, 37): circ(x, -38, 1.3, (55, 105, 45))
for x in (-27, -12, 12, 30): circ(x, -39.6, 0.35, (255, 230, 120))
for (x, y) in ((-26, 30), (-14, 30), (-2, 30), (10, 30), (30, 10), (30, 20), (-30, 5), (-30, -2)): circ(x, y, 1.6, (55, 105, 45))
for (x, y) in ((14, -8), (18, -8), (14, -14), (18, -14)): circ(x, y, 1.1, (60, 120, 50))
T(16, -11, 'حديقة', 12, (255, 255, 255))
for x in (-20, -15, -10): R(x, -13, x + 1.8, -12.6, (130, 90, 60))
d.text((W / 2, 24), 'مخطط محيط المستشفى (الجديد)', font=ImageFont.truetype(F, 26), fill='white', anchor='mm')
d.text((W - 20, 55), 'N ↑   كل مربع = 1 م', font=ImageFont.truetype(F, 14), fill='white', anchor='rm')
im.save('/tmp/site_plan.jpg', quality=90)
