# Draws the hospital v2 plans (PNG) from layout.py.  Run: nice -n 10 python3 plans.py
import math, os, pickle, textwrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, FancyArrowPatch, Wedge
from matplotlib.collections import PolyCollection
import arabic_reshaper
from bidi.algorithm import get_display
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'plans'); os.makedirs(OUT, exist_ok=True)
plt.rcParams['font.family'] = 'DejaVu Sans'

def ar(s):
    return s or ''        # matplotlib >= 3.11 shapes Arabic itself (libraqm); pre-shaping breaks the letters

DCOL = {'auto': '#0a9a55', 'sw': '#222', 'r': '#c0392b', 'dbl': '#1f5fbf', 'lift': '#e67e00', 'ext': '#0b2f7a', 'win': '#2bb6d6'}
def draw_doors(ax, fl):
    for (x, y, o, w, k) in L.DOORS.get(fl, []):
        c = DCOL[k]
        if k != 'win':
            if o == 'h': ax.add_patch(Rectangle((x - w / 2, y - 0.2), w, 0.4, fc='white', ec='none', zorder=10))
            else: ax.add_patch(Rectangle((x - 0.2, y - w / 2), 0.4, w, fc='white', ec='none', zorder=10))
        lw = 2.6 if k in ('ext', 'win') else 1.8
        if o == 'h': ax.plot([x - w / 2, x + w / 2], [y, y], color=c, lw=lw, zorder=11, solid_capstyle='butt')
        else: ax.plot([x, x], [y - w / 2, y + w / 2], color=c, lw=lw, zorder=11, solid_capstyle='butt')

def door_legend(ax, x, y):
    items = [('auto', 'automatic sliding'), ('sw', 'swing, public'), ('r', 'swing, access by rank/role'), ('dbl', 'double swing (beds)'), ('lift', 'lift doors'), ('ext', 'exterior door'), ('win', 'viewing window')]
    for i, (k, t) in enumerate(items):
        ax.plot([x, x + 1.6], [y - i * 1.05, y - i * 1.05], color=DCOL[k], lw=2.6, zorder=21)
        ax.text(x + 2.1, y - i * 1.05, t, fontsize=6.6, va='center', zorder=21)

def fmt(v):
    return ('%.1f' % v).rstrip('0').rstrip('.')

# ------------------------------------------------------------------ common helpers
def frame(ax, xlim, ylim, major=4, title=None):
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_aspect('equal')
    ax.set_xticks(range(int(math.ceil(xlim[0] / major) * major), int(xlim[1]) + 1, major))
    ax.set_yticks(range(int(math.ceil(ylim[0] / major) * major), int(ylim[1]) + 1, major))
    ax.tick_params(labelsize=7, top=True, right=True, labeltop=True, labelright=True)
    ax.grid(True, lw=0.25, color='#bbbbbb', zorder=0)
    ax.set_xlabel('local x (m, east)  -  Godot X = 28 + x', fontsize=8)
    ax.set_ylabel('local y (m, north)  -  Godot Z = -150 - y', fontsize=8)
    if title: ax.set_title(title, fontsize=13, fontweight='bold', pad=26)

def north_arrow(ax, x, y, s=3.0):
    ax.add_patch(Polygon([(x, y + s), (x - s * 0.35, y - s * 0.3), (x, y), (x + s * 0.35, y - s * 0.3)], closed=True, fc='k', ec='k', zorder=20))
    ax.text(x, y + s * 1.15, 'N', ha='center', va='bottom', fontsize=11, fontweight='bold', zorder=20)

def scale_bar(ax, x, y, n=10):
    for i in range(n // 2):
        ax.add_patch(Rectangle((x + i * 2, y), 2, 0.5, fc='k' if i % 2 == 0 else 'w', ec='k', lw=0.6, zorder=20))
    ax.text(x, y - 0.4, '0', ha='center', va='top', fontsize=7); ax.text(x + n, y - 0.4, '%d m' % n, ha='center', va='top', fontsize=7)

def dim(ax, p0, p1, text, off=1.2, fs=8, col='#333'):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0; Ln = math.hypot(dx, dy); nx, ny = -dy / Ln, dx / Ln
    a0 = (x0 + nx * off, y0 + ny * off); a1 = (x1 + nx * off, y1 + ny * off)
    ax.annotate('', xy=a1, xytext=a0, arrowprops=dict(arrowstyle='<->', lw=0.8, color=col, shrinkA=0, shrinkB=0), zorder=15)
    for (px, py), (qx, qy) in (((x0, y0), a0), ((x1, y1), a1)):
        ax.plot([px, qx + nx * 0.3], [py, qy + ny * 0.3], lw=0.5, color=col, zorder=15)
    ang = math.degrees(math.atan2(dy, dx))
    if ang > 90 or ang < -90: ang += 180
    ax.text((a0[0] + a1[0]) / 2 + nx * 0.5, (a0[1] + a1[1]) / 2 + ny * 0.5, text, rotation=ang, ha='center', va='center', fontsize=fs, color=col,
            bbox=dict(fc='white', ec='none', pad=0.5, alpha=0.85), zorder=16)

def arrow(ax, pts, col, lw=2.0, ls='-', head=True, z=18, alpha=0.9):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1] + (xs[-1],), ys, color=col, lw=lw, ls=ls, zorder=z, alpha=alpha, solid_capstyle='round')
    if head:
        ax.annotate('', xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle='-|>', color=col, lw=lw, mutation_scale=14), zorder=z)

def legend_zones(ax, keys, x, y, dy=1.6, fs=7.5):
    for i, k in enumerate(keys):
        c, en, a = L.ZONES[k]
        ax.add_patch(Rectangle((x, y - i * dy), 1.6, 1.1, fc=c, ec='k', lw=0.6, hatch='///' if k == 'void' else None, zorder=20))
        ax.text(x + 2.1, y - i * dy + 0.55, en + '   ' + ar(a), fontsize=fs, va='center', zorder=20)

def draw_rooms(ax, fl, labels=True, base_alpha=1.0):
    rs = L.rooms(fl)
    rs = sorted(rs, key=lambda r: -L.gross(r))            # big first, small (desks, cores) on top
    for r in rs:
        c = L.ZONES[r['zone']][0]
        for (x0, y0, x1, y1) in L.rects(r):
            if r['zone'] == 'void':
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='white', ec='#777', lw=0.8, hatch='///', zorder=3))
            else:
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=c, ec='#222', lw=0.9 if not r['inside'] else 0.7, alpha=base_alpha, zorder=3 if not r['inside'] else 4))
    if not labels: return
    for r in rs:
        if not r['label']: continue
        q = max(L.rects(r), key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        x0, y0, x1, y1 = q; w, h = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if r.get('lab'): cx, cy = r['lab']
        A = L.area(r)
        if r['small'] == '':
            continue
        if r['small'] is not None or min(w, h) < 3.6 or w * h < 16:
            txt = r['small'] if r['small'] else r['id']
            fs = 6.0 if min(w, h) >= 2.5 else 5.2
            rot = 90 if (h > w * 1.6 and w < 3.0) else 0
            ax.text(cx, cy, r['id'] + '\n' + txt if (r['small'] and r['small'] != r['id']) else txt, ha='center', va='center', fontsize=fs, rotation=rot, zorder=12, linespacing=1.0)
            continue
        fs = 7.0 if min(w, h) >= 5 else 6.2
        wrap = max(8, int(w * (2.6 if fs > 6.5 else 3.0)))
        en = '\n'.join(textwrap.wrap(r['en'], wrap)[:3])
        lines = [r['id'], en]
        if r['ar'] and w >= 4.0: lines.append(ar(r['ar']))
        lines.append('%s x %s m = %s m²' % (fmt(w), fmt(h), fmt(A)) if not isinstance(r['r'], list) else '%s m²' % fmt(A))
        ax.text(cx, cy, '\n'.join(lines), ha='center', va='center', fontsize=fs, zorder=12, linespacing=1.05)

def footprint_dims(ax, z_note):
    x0, y0, x1, y1 = L.FOOT
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='none', ec='k', lw=2.4, zorder=9))
    dim(ax, (x0, y0), (x1, y0), '%s m  (x %s .. %s)' % (fmt(x1 - x0), fmt(x0), fmt(x1)), off=-2.2)
    dim(ax, (x0, y0), (x0, y1), '%s m  (y %s .. %s)' % (fmt(y1 - y0), fmt(y0), fmt(y1)), off=2.2)
    ax.text(x0, y1 + 2.0, z_note, fontsize=8, va='bottom', zorder=20)

def door(ax, x, y, kind, text=None, ang=0, col=None):
    """entrance marker: kind 'auto' (sliding, triangle), 'staff' (orange), 'ext' (blue), 'lock' (grey)"""
    col = col or {'auto': '#0a7', 'staff': '#e67e00', 'ext': '#1f5fbf', 'amb': '#d00', 'lock': '#666', 'police': '#123a8c'}[kind]
    s = 0.9; a = math.radians(ang)
    pts = [(x + s * math.cos(a), y + s * math.sin(a)), (x + s * 0.6 * math.cos(a + 2.4), y + s * 0.6 * math.sin(a + 2.4)), (x + s * 0.6 * math.cos(a - 2.4), y + s * 0.6 * math.sin(a - 2.4))]
    ax.add_patch(Polygon(pts, closed=True, fc=col, ec='k', lw=0.4, zorder=19))
    if text: ax.text(x + 1.2 * math.cos(a) * 1.6, y + 1.2 * math.sin(a) * 1.6, text, fontsize=6.2, color=col, ha='center', va='center', zorder=19, fontweight='bold',
                     bbox=dict(fc='white', ec='none', pad=0.3, alpha=0.8))

def garage_ghost(ax):
    x0, y0, x1, y1 = L.GARAGE
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='none', ec='#7a5', lw=1.0, ls='--', zorder=2))
    for gx in L.GCOLS_X:
        for gy in L.GCOLS_Y:
            if gy == 2.7 and -4 < gx < 9: continue
            ax.add_patch(Rectangle((gx - 0.3, gy - 0.3), 0.6, 0.6, fc='#7a5', ec='none', zorder=8, alpha=0.8))

# ------------------------------------------------------------------ ramp geometry (shared by site + garage drawings)
RAMP = dict(x0=20.3, x1=28.8, lane_in=(21.0, 24.5), lane_out=(24.5, 28.0), walk=(28.0, 28.8), wallE=(28.8, 29.1),
            y_door=25.0, y_flat=24.0, y_t1=21.0, y_b0=-5.0, y_b1=-8.0, y_land=-17.5, z_top=-0.8, z_bot=-4.6,
            portal=(-14.7, -8.7))
RAMP['g'] = (RAMP['z_top'] - RAMP['z_bot']) / ((RAMP['y_t1'] - RAMP['y_b0']) + 0.5 * (RAMP['y_flat'] - RAMP['y_t1']) + 0.5 * (RAMP['y_b0'] - RAMP['y_b1']))
def ramp_z(y):
    R_ = RAMP; g = R_['g']
    if y >= R_['y_flat']: return R_['z_top']
    if y >= R_['y_t1']: return R_['z_top'] - (R_['y_flat'] - y) * g / 2
    z1 = R_['z_top'] - (R_['y_flat'] - R_['y_t1']) * g / 2
    if y >= R_['y_b0']: return z1 - (R_['y_t1'] - y) * g
    z2 = z1 - (R_['y_t1'] - R_['y_b0']) * g
    if y >= R_['y_b1']: return z2 - (R_['y_b0'] - y) * g / 2
    return R_['z_bot']

# ------------------------------------------------------------------ SITE PLAN
def site_elements(ax, flows=True):
    R_ = pickle.load(open(os.path.join(HERE, 'work', 'road_tris_local.pkl'), 'rb'))
    col = {'RG_Sidewalk': '#d9d0c1', 'RG_Kerb': '#a9a9a9', 'RG_Asphalt': '#5a5a5a', 'RG_Grass': '#8bc07a', 'RG_LineWhite': '#ffffff', 'RG_LineYellow': '#f2c200'}
    for k in ['RG_Sidewalk', 'RG_Kerb', 'RG_Asphalt', 'RG_Grass', 'RG_LineWhite', 'RG_LineYellow']:
        ax.add_collection(PolyCollection(R_[k][:, :, :2], facecolor=col[k], edgecolor='none', zorder=1))
    ax.text(-10, -50, 'Hospital Avenue (front) 2+2  -  ' + ar('شارع المستشفى'), fontsize=9, color='w', ha='center', zorder=2, fontweight='bold')
    ax.text(44.5, 0, 'East Street 1+1  ' + ar('الشارع الشرقي'), fontsize=8.5, color='w', rotation=90, ha='center', va='center', zorder=2, fontweight='bold')
    ax.text(30, 55, 'Back Street / roundabout', fontsize=8, color='w', ha='center', zorder=2)
    # site ground
    ax.add_patch(Rectangle((-38, -39), 76, 78, fc='#cfe5b8', ec='none', zorder=1.5))
    G0 = '#bdbdbd'; ASP = '#7d7d7d'; PAV = '#e9e1d3'; GR = '#b5d99c'
    def rect(x0, y0, x1, y1, fc, ec='none', lw=0.0, z=2.5, **kw):
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec=ec, lw=lw, zorder=z, **kw))
    # plaza / footways
    rect(-36, -39, 31, -6, PAV)
    rect(-38, -39, -36, 39, PAV)                                   # west path
    # forecourt lawns + planters on the garage roof
    for (x0, y0, x1, y1) in ((-16, -36.5, -9, -27.5), (-3, -36.5, 2, -27.5), (-16, -24, -9, -16.5), (-3, -24, 2, -16.5)):
        rect(x0, y0, x1, y1, GR, ec='#6a9a50', lw=0.6, z=2.6)
    # public lanes
    rect(-20, -39, -16, -9, ASP); rect(-20, -14, 8, -9, ASP); rect(4, -39, 8, -9, ASP)
    # visitor parking
    rect(-36, -36, -20, -9, ASP)
    for (ya, yb) in ((-36, -31), (-25, -20), (-20, -15)):
        for k in range(7):
            xa = -36 + k * 2.3
            ax.plot([xa, xa], [ya, yb], color='w', lw=0.7, zorder=3)
        ax.plot([-36, -20.6], [ya if ya != -25 else yb, ya if ya != -25 else yb], color='w', lw=0.0)
    rect(-24.0, -20, -20.4, -15, '#3d6fcf', z=2.8)                 # accessible bays
    ax.text(-22.2, -17.5, 'access.\n2 bays', fontsize=5.5, color='w', ha='center', va='center', zorder=4)
    ax.text(-28.5, -28, 'Visitor parking  ' + ar('موقف الزوار') + '\n~20 bays 2.3 x 5 m, aisles 6 m', fontsize=6.5, color='w', ha='center', va='center', zorder=4)
    # porte-cochere canopy
    rect(-15, -15.5, 3, -6, 'none', ec='#555', lw=1.0, z=6, ls='--')
    ax.text(-6, -15.0, 'drop-off canopy (porte-cochere) 18 x 9.5 m, clear 4.5 m', fontsize=6, ha='center', zorder=6)
    rect(-8, -14, -4, -9, 'none', ec='w', lw=0.0, z=3)
    for k in range(4): rect(-8, -13.8 + k * 1.25, -4, -13.3 + k * 1.25, '#ffffff', z=3.2)   # raised zebra
    ax.add_patch(Circle((-6, -27), 3.0, fc='#9fd3e6', ec='#5a8fa5', lw=0.8, zorder=3))
    ax.text(-6, -27, 'fountain\n' + ar('نافورة'), fontsize=6, ha='center', va='center', zorder=4)
    for (tx, ty) in [(-14, -34), (-11, -34), (-1, -34), (1, -34), (-14, -18.5), (-11, -18.5), (-1, -18.5), (1, -18.5), (-12.5, -30), (-0, -30)]:
        ax.add_patch(Circle((tx, ty), 1.3, fc='#6aa84f', ec='#3d6e2a', lw=0.5, zorder=3.5, alpha=0.9))
    rect(-7.0, -38.6, -5.0, -38.0, '#333', z=4); ax.text(-6, -37.6, 'totem sign', fontsize=5.5, ha='center', zorder=4)
    # ED walk-in path + screen wall
    rect(8, -39, 12, -6, '#f1d7d2', z=2.7); ax.plot([12, 12], [-26, -8], color='#444', lw=2.2, zorder=5)
    ax.text(10, -30, 'ED walk-in path\n' + ar('ممر الاستعجالات'), fontsize=5.8, rotation=90, ha='center', va='center', zorder=5)
    # ambulance yard + east lane
    rect(12, -26, 31, -8, '#8a5a5a'); rect(19, -20.5, 29, -13.5, '#d8a9a2', ec='#fff', lw=1.0, z=2.9)
    for xb in (21.0, 24.5, 28.0): ax.plot([xb, xb], [-20.5, -13.5], color='w', lw=0.8, zorder=3)
    ax.text(24.5, -17, 'standby bays x2\n+ decon tent pad', fontsize=5.6, ha='center', va='center', zorder=4)
    rect(12, -8, 20, -6, '#f3c9c4', z=2.8); ax.text(16, -7, 'covered plinth', fontsize=5, ha='center', va='center', zorder=4)
    rect(10.5, -14, 31, -6, 'none', ec='#a00', lw=0.9, z=6, ls=':')
    ax.text(25, -9.2, 'ambulance canopy', fontsize=5.6, color='#a00', ha='center', zorder=6)
    rect(28, -39, 37, -34, '#8a5a5a'); rect(31, -34, 37, 30, '#8a5a5a')
    ax.text(34, -4, 'Ambulance lane, one-way north, 6 m  ' + ar('ممر الإسعاف'), fontsize=6.3, color='w', rotation=90, ha='center', va='center', zorder=4)
    # ramp (open trench under a canopy) and gate
    rect(20.0, -8, 29.1, 25.0, '#9c9c9c', ec='k', lw=1.0, z=3)
    for yy in range(-6, 24, 3): ax.plot([20.3, 28.8], [yy, yy], color='#7a7a7a', lw=0.5, zorder=3.1)
    ax.plot([24.5, 24.5], [-8, 25], color='w', lw=0.8, ls='--', zorder=3.2)
    ax.text(22.75, 8, 'RAMP down 13.1 %  ' + ar('منحدر الكراج') + '\n(covered)  -0.8 -> -4.6', fontsize=6.2, rotation=90, ha='center', va='center', zorder=4, color='w', fontweight='bold')
    rect(20.0, -17.5, 29.1, -8, 'none', ec='k', lw=0.8, z=3.3, ls='--'); ax.text(24.5, -16.6, 'landing -4.6 under deck', fontsize=5, ha='center', zorder=4)
    ax.plot([20.3, 28.8], [25.0, 25.0], color='#e67e00', lw=3.2, zorder=7)   # roll door
    ax.plot([21.1, 24.2], [26.5, 26.5], color='#d00', lw=2.4, zorder=7)       # entry barrier arm
    ax.plot([24.8, 28.0], [26.0, 26.0], color='#d00', lw=2.4, zorder=7)
    rect(24.2, 25.3, 24.8, 30.0, '#ddd', ec='k', lw=0.5, z=7)
    ax.text(19.0, 30.5, 'GATE: barrier + roll door\n"فتح" button'.replace('"فتح"', '"' + ar('فتح') + '"'), fontsize=6.0, color='#e67e00', ha='right', va='center', zorder=8, fontweight='bold')
    # NE court + service road + dock
    rect(20, 27, 38, 39, '#6e6e6e'); rect(-36, 29.5, 20, 36, '#6e6e6e'); rect(-38, 28, -24, 39, '#6e6e6e')
    rect(-36, 27, 20, 29.5, '#c8b89c', ec='#555', lw=0.6, z=2.8)
    ax.text(-6, 28.25, 'dock / service platform at GF level (z 0), road below at -0.8', fontsize=5.6, ha='center', va='center', zorder=4)
    ax.text(-6, 32.8, 'Service road 6.5 m (z -0.8)  ' + ar('طريق الخدمات') + '  - deliveries, police, hearse, waste', fontsize=6.3, color='w', ha='center', va='center', zorder=4)
    ax.text(-31, 34, 'turning head\nmortuary bay\n' + ar('موقف نقل الجثث'), fontsize=5.8, color='w', ha='center', va='center', zorder=4)
    ax.text(29.5, 35.5, 'NE court  ' + ar('ساحة الخدمات') + '\n(z -0.8)', fontsize=6.2, color='w', ha='center', va='center', zorder=4)
    for (x0, y0, x1, y1, t) in ((-22, 36.4, -14, 38.8, 'waste'), (-12, 36.4, -7, 38.8, 'O2 tank'), (-4, 36.4, 4, 38.8, 'generator'), (6, 36.4, 13, 38.8, 'bikes')):
        rect(x0, y0, x1, y1, '#d6d6d6', ec='#555', lw=0.5, z=3); ax.text((x0 + x1) / 2, (y0 + y1) / 2, t, fontsize=5.3, ha='center', va='center', zorder=4)
    # lane arrows
    for (x, y, a) in ((34, -30, 90), (34, 10, 90), (-18, -30, 90), (6, -30, -90), (-10, -11.5, 0), (2, -11.5, 0), (22.75, 15, -90), (26.25, 15, 90), (25, -10.8, 180), (20, -23, 0)):
        ax.annotate('', xy=(x + 1.6 * math.cos(math.radians(a)), y + 1.6 * math.sin(math.radians(a))), xytext=(x, y),
                    arrowprops=dict(arrowstyle='-|>', color='w', lw=1.4), zorder=6)
    # building
    for r in L.rooms('G'):
        if r['inside']: continue
        for (x0, y0, x1, y1) in L.rects(r):
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=L.ZONES[r['zone']][0], ec='none', zorder=4))
    fx0, fy0, fx1, fy1 = L.FOOT
    ax.add_patch(Rectangle((fx0, fy0), fx1 - fx0, fy1 - fy0, fc='none', ec='k', lw=2.2, zorder=9))
    for (x, y, t, a) in ((-30, 1, 'PRESS', 0), (-21, 0.8, 'PHARMACY', 90), (-5, -0.5, 'MAIN HALL\n' + ar('البهو'), 0), (14, 8, 'EMERGENCY\n' + ar('الاستعجالات'), 0),
                         (-1, 20, 'IMAGING', 0), (-16, 16.6, 'courtyard', 0), (-30, 14.5, 'LAB', 0), (-30, 23, 'MORTUARY', 0), (-16, 22.6, 'staff', 0)):
        ax.text(x, y, t, fontsize=7.5 if '\n' in t else 7, ha='center', va='center', rotation=a, zorder=10, fontweight='bold')
    # helideck outline (roof)
    hd = [r for r in L.rooms('R') if r['id'] == 'HD'][0]['r']
    ax.add_patch(Rectangle((hd[0], hd[1]), hd[2] - hd[0], hd[3] - hd[1], fc='none', ec='#c00', lw=1.2, ls='-.', zorder=10))
    ax.add_patch(Circle(((hd[0] + hd[2]) / 2, (hd[1] + hd[3]) / 2), 6.1, fc='none', ec='#c00', lw=0.8, ls='-.', zorder=10))
    ax.text((hd[0] + hd[2]) / 2, (hd[1] + hd[3]) / 2, 'H', fontsize=16, color='#c00', ha='center', va='center', zorder=10, alpha=0.7, fontweight='bold')
    ax.text(hd[2] - 0.3, hd[1] + 0.6, 'helideck z 9.6 (roof)', fontsize=5.8, color='#c00', ha='right', zorder=10)
    garage_ghost(ax)
    ax.add_patch(Rectangle((-38, -39), 76, 78, fc='none', ec='#c00', lw=1.4, ls='--', zorder=9))
    # entrances
    door(ax, -6, -6.3, 'auto', 'MAIN', -90)
    door(ax, 10, -6.3, 'auto', 'ED walk-in', -90)
    door(ax, 17.75, -6.3, 'amb', 'AMBULANCE', -90)
    door(ax, -36.3, -1, 'ext', 'press', 180)
    door(ax, -36.3, 20, 'ext', 'family', 180)
    door(ax, -14, 27.3, 'staff', 'staff', 90)
    door(ax, -28, 27.3, 'police', 'hearse/police', 90)
    door(ax, 13.75, -6.3, 'amb', None, -90)

def site_plan():
    fig, ax = plt.subplots(figsize=(19, 17), dpi=100)
    frame(ax, (-48, 52), (-80, 50), 4, 'Madinati3D hospital v2 - SITE PLAN (level 0)   ' + ar('المخطط العام للموقع'))
    site_elements(ax)
    # flows
    arrow(ax, [(-18, -41), (-18, -11.5), (2, -11.5), (6, -11.5), (6, -41)], '#1f5fbf', 2.0)
    arrow(ax, [(30, -42), (34, -34), (34, -11), (16, -11)], '#d00', 2.4)
    arrow(ax, [(16, -11), (13.5, -11), (13.5, -23), (31, -23), (34, -20)], '#d00', 1.6, ls='--')
    arrow(ax, [(44, 32.5), (22.75, 32.5), (22.75, 26.8)], '#e67e00', 2.4)
    arrow(ax, [(26.25, 24.5), (26.25, 31.5), (44, 31.5)], '#e67e00', 1.6, ls='--')
    arrow(ax, [(34, 27), (34, 34.5), (-30, 34.5)], '#8b5a2b', 1.6)
    arrow(ax, [(-6, -45), (-6, -6.5)], '#0a7', 1.8)
    arrow(ax, [(10, -45), (10, -6.5)], '#d07', 1.5, ls='--')
    # dims of the site + key setbacks
    dim(ax, (-38, -39), (38, -39), '76 m (site x -38..38)', off=-6.0)
    dim(ax, (38, -39), (38, 39), '78 m (site y -39..39)', off=-9.5)
    dim(ax, (40.5, 33.5), (24.5, 33.5), 'gate reservoir 16 m from the kerb (+ 6 m bend) = 22 m >= 15.2 m', off=3.8, fs=7, col='#e67e00')
    dim(ax, (20.0, -8), (20.0, 25.0), 'ramp 33 m', off=1.6, fs=6.5)
    dim(ax, (-36, -6), (20, -6), '56 m', off=1.4, fs=7)
    # legend
    lx, ly = -47, -64
    items = [('#1f5fbf', '-', 'Public cars: in x -18, drop-off, out x 6  ' + ar('سيارات الزوار')),
             ('#0a7', '-', 'Pedestrians to the main entrance  ' + ar('الراجلون')),
             ('#d07', '--', 'Walk-in emergency path  ' + ar('مرضى الاستعجالات راجلين')),
             ('#d00', '-', 'Ambulance in (x 30, signal priority) -> ED doors  ' + ar('الإسعاف')),
             ('#d00', '--', 'Ambulance loop -> lane north -> garage / East St'),
             ('#e67e00', '-', 'Staff & ambulances to the garage gate  ' + ar('الطاقم نحو الكراج')),
             ('#8b5a2b', '-', 'Service, police, hearse (no barrier)  ' + ar('الخدمات والشرطة'))]
    for i, (c, ls, t) in enumerate(items):
        ax.plot([lx, lx + 3], [ly - i * 1.7, ly - i * 1.7], color=c, lw=2.2, ls=ls, zorder=21)
        ax.text(lx + 3.6, ly - i * 1.7, t, fontsize=7.2, va='center', zorder=21)
    ax.add_patch(Rectangle((lx - 0.6, ly - len(items) * 1.7 - 0.2), 52, len(items) * 1.7 + 1.4, fc='white', ec='#999', lw=0.6, zorder=20.5, alpha=0.93))
    notes = ['Levels: site & building GF z 0 (0.2-0.9 m above the streets, edge ramps 1:15 as now);',
             'north service road + NE court z -0.8 (= East St level); garage -4.6 (KEPT). Garage outline = green dashes.',
             'No barrier on any public access. Only barrier = garage gate, 22 m inside the site.',
             'Old west trench + old roll door removed; old NE barrier at x 36.2 removed.']
    ax.text(8, -64.5, '\n'.join(notes), fontsize=7.5, va='top', zorder=21, bbox=dict(fc='white', ec='#999', lw=0.6))
    north_arrow(ax, 47, 42); scale_bar(ax, 38, -78)
    fig.savefig(os.path.join(OUT, '01_site_plan.png'), bbox_inches='tight'); plt.close(fig)

# ------------------------------------------------------------------ FLOOR PLANS
def floor_plan(fl, fname, title, znote, extra=None, zones=None):
    fig, ax = plt.subplots(figsize=(22, 15.5), dpi=100)
    frame(ax, (-40, 46), (-16, 33), 2, title)
    for t in ax.get_xticklabels() + ax.get_yticklabels(): t.set_fontsize(6.5)
    draw_rooms(ax, fl)
    draw_doors(ax, fl)
    footprint_dims(ax, znote)
    if extra: extra(ax)
    legend_zones(ax, zones or ['pub', 'core', 'ed', 'diag', 'pharm', 'staff', 'morg', 'press', 'court'], 30.3, 31.4, 1.45, 6.8)
    door_legend(ax, -39.5, -8.6)
    north_arrow(ax, -27.5, -11.5, 2.0); scale_bar(ax, -25.0, -13.0)
    fig.savefig(os.path.join(OUT, fname), bbox_inches='tight'); plt.close(fig)

def gf_extra(ax):
    garage_ghost(ax)
    door(ax, -6, -6.4, 'auto', 'MAIN ENTRANCE', -90); door(ax, -6, -3.0, 'auto', None, 90)
    door(ax, 10, -6.4, 'auto', 'ED walk-in', -90)
    door(ax, 17.75, -6.4, 'amb', 'AMBULANCE', -90); door(ax, 13.75, -6.4, 'amb', 'decon', -90)
    door(ax, -36.4, -1.0, 'ext', 'press', 180); door(ax, -36.4, 20.0, 'ext', 'family', 180)
    door(ax, -36.4, 9.0, 'ext', 'exit', 180)
    door(ax, -14, 27.4, 'staff', 'STAFF', 90); door(ax, -27, 27.4, 'police', 'hearse', 90)
    # reception counter: barrier with 4 service windows (public side y < 3.0)
    ax.plot([-9.0, -2.0], [3.0, 3.0], color='#5a3d1e', lw=4.5, zorder=13)
    for x in (-8.1, -6.4, -4.7, -3.0):
        ax.add_patch(Rectangle((x - 0.5, 2.75), 1.0, 0.5, fc='#ffd54f', ec='k', lw=0.4, zorder=14))
        ax.add_patch(Circle((x, 2.2), 0.22, fc='#0a7', ec='k', lw=0.4, zorder=14))
    ax.text(-6.25, 1.5, 'reception counter (barrier) - 4 windows, public interaction points (green)', fontsize=5.8, ha='center', zorder=14)
    # pharmacy windows
    for y in (-0.5, 1.0, 2.5): ax.add_patch(Rectangle((-18.25, y - 0.5), 0.5, 1.0, fc='#2a8a3a', ec='k', lw=0.4, zorder=13))
    ax.text(-16.6, 1.0, 'windows', fontsize=5.5, rotation=90, ha='center', va='center', zorder=13, color='#2a8a3a')
    # ambulance yard outline in front
    ax.add_patch(Rectangle((12, -13.5), 19, 5.5, fc='#e8c8c4', ec='#a00', lw=0.8, ls=':', zorder=1.5))
    ax.text(21.5, -10.2, 'ambulance yard (z 0): stop lane', fontsize=6.3, ha='center', zorder=2, color='#a00')
    ax.text(21.5, -11.6, 'ED delivery point ' + ar('نقطة تسليم المريض') + ' (17.75, -11)', fontsize=6.3, ha='center', zorder=2, color='#a00')
    ax.add_patch(Circle((17.75, -12.6), 0.45, fc='#d00', ec='k', lw=0.5, zorder=3))
    ax.add_patch(Rectangle((20.0, -13.5), 9.1, 40.5, fc='#bdbdbd', ec='k', lw=0.8, zorder=1.6))
    ax.text(24.5, 10, 'garage ramp (trench, -0.8 -> -4.6)\n' + ar('منحدر الكراج'), fontsize=7, rotation=90, ha='center', va='center', zorder=2)
    ax.plot([20.3, 28.8], [25.0, 25.0], color='#e67e00', lw=3, zorder=5); ax.text(24.5, 26.1, 'gate', fontsize=6, ha='center', color='#e67e00', zorder=5)
    # floor guide lines (wayfinding) from the hall
    for (pts, c) in (([(-6, -2.5), (-6, -0.2), (-15.5, -0.2), (-17.6, 0.5)], '#2a8a3a'), ([(-6.4, -2.5), (-6.4, 1.6), (-10.5, 1.6), (-10.5, 9.0), (-29.3, 9.0), (-29.3, 10.6)], '#1f5fbf'),
                     ([(-5.6, -2.5), (-5.6, -1.6), (-0.4, -1.6), (-0.4, 13.8), (0.5, 13.8)], '#5b8fd9'), ([(-5.2, -2.5), (-5.2, -2.0), (4.1, -2.0), (4.1, 7.2)], '#d4a000')):
        ax.plot(*zip(*pts), color=c, lw=1.6, zorder=14, alpha=0.9)
    ax.text(-15, -2.6, 'floor guide lines: green pharmacy, blue lab, light-blue imaging, yellow lifts', fontsize=5.8, zorder=14)


def f1_extra(ax):
    ax.text(-25, 8.3, 'nursery window', fontsize=5.8, ha='center', color='#1a8aa6', zorder=14)
    ax.text(-6, -4.3, 'glass balustrade around the atrium void (view down to reception)', fontsize=6, ha='center', zorder=14)
    ax.add_patch(Rectangle((20.0, -13.5), 9.1, 40.5, fc='#e0e0e0', ec='#888', lw=0.6, zorder=1.6))
    ax.text(24.5, 10, 'ramp canopy below', fontsize=7, rotation=90, ha='center', va='center', zorder=2, color='#666')
    ax.text(14.2, 8.5, 'restricted zone (scrubs only)', fontsize=5.8, color='#334', zorder=14, rotation=90, ha='center', va='bottom')

def roof_extra(ax):
    hd = [r for r in L.rooms('R') if r['id'] == 'HD'][0]['r']
    cx, cy = (hd[0] + hd[2]) / 2, (hd[1] + hd[3]) / 2
    ax.add_patch(Rectangle((hd[0] - 1.5, hd[1] - 1.5), hd[2] - hd[0] + 3, hd[3] - hd[1] + 3, fc='none', ec='#555', lw=0.8, ls=':', zorder=5))
    ax.add_patch(Rectangle((cx - 9, cy - 9), 18, 18, fc='none', ec='#c00', lw=1.2, zorder=6))
    ax.add_patch(Rectangle((cx - 6.1, cy - 6.1), 12.2, 12.2, fc='#bbbbbb', ec='#fff', lw=1.6, zorder=6))
    ax.add_patch(Rectangle((cx - 4.2, cy - 1.4), 8.4, 2.8, fc='white', ec='none', zorder=6.5)); ax.add_patch(Rectangle((cx - 1.4, cy - 4.2), 2.8, 8.4, fc='white', ec='none', zorder=6.5))
    ax.text(cx, cy, 'H', fontsize=22, color='#d00', ha='center', va='center', fontweight='bold', zorder=7)
    ax.text(cx, cy - 7.4, 'TLOF 12.2 x 12.2 (white cross + red H)', fontsize=6.3, ha='center', zorder=7)
    ax.text(cx, hd[3] - 0.7, 'FATO 18 x 18 m (red)  - deck 21 x 21 m, z 9.6 - safety net 1.5 m (dotted)', fontsize=6.3, ha='center', zorder=7)
    for (x, y) in ((hd[0], hd[1]), (hd[2], hd[1]), (hd[0], hd[3]), (hd[2], hd[3])): ax.add_patch(Circle((x, y), 0.35, fc='#0a0', zorder=7))
    ax.add_patch(Wedge((hd[2] + 1.0, hd[3] + 1.6), 1.0, 200, 340, fc='#f80', zorder=7)); ax.text(hd[2] + 1.0, hd[3] + 2.9, 'wind cone', fontsize=5.5, ha='center')
    for (pts, t) in (([(cx, hd[3] + 1), (cx, 31.5)], 'approach / departure N (over the service court)'), ([(cx, hd[1] - 1), (cx, -13)], 'approach / departure S (over the ambulance yard)')):
        arrow(ax, pts, '#c00', 1.4, ls='--')
        ax.text(cx + 0.6, (pts[0][1] + pts[1][1]) / 2, t, fontsize=6, color='#c00', va='center')
    ax.text(29.6, -5.5, 'deck columns on the\nramp east wall (x 28.8)', fontsize=5.8, zorder=7)
    for y in (-1.5, 8.5, 18.5): ax.add_patch(Rectangle((28.65, y - 0.25), 0.5, 0.5, fc='k', zorder=7))
    ax.add_patch(Rectangle((20.0, -13.5), 9.1, 40.5, fc='#e7e7e7', ec='#888', lw=0.6, zorder=1.6))
    ax.text(-25, -10.6, 'Level 2 pavilion z 8.4: direction suite (badge: direction ranks only) + HR, on-call, lounge', fontsize=6.5, ha='center')
    ax.text(-15.5, 21.5, 'courtyard open below', fontsize=6.5, ha='center')
    ax.add_patch(Rectangle((-23, 12.6), 14, 8, fc='white', ec='#777', lw=0.8, hatch='..', zorder=2))

def flows_gf():
    fig, ax = plt.subplots(figsize=(22, 15.5), dpi=100)
    frame(ax, (-40, 32), (-17, 33), 2, 'Ground floor - FLOWS (separated routes)   ' + ar('مسارات الحركة في الطابق الأرضي'))
    draw_rooms(ax, 'G', labels=False, base_alpha=0.55)
    for r in L.rooms('G'):
        if r['inside']: continue
        q = L.rects(r)[0]; ax.text((q[0] + q[2]) / 2, (q[1] + q[3]) / 2, r['id'], fontsize=6, ha='center', va='center', color='#444', zorder=12)
    F = [('#1f5fbf', '-', 'Public: entrance -> reception -> pharmacy / lab / imaging / lifts',
          [[(-6, -7), (-6, 4.5), (-15, 4.5)], [(-6, 4.5), (-6, 9), (-29, 9), (-29.3, 11.5)], [(-6, 4.5), (-0.4, 4.5), (-0.4, 13.8)], [(-6, 4.5), (4.1, 4.5), (4.1, 7.4)], [(-6, 1.0), (-17.5, 1.0)]]),
         ('#d07', '--', 'Walk-in emergency: ED door -> waiting -> triage -> ED corridor',
          [[(10, -7), (10, 0), (13.5, 0), (13.5, 8), (13, 15)]]),
         ('#d00', '-', 'Ambulance stretcher: ambulance doors -> handover -> resus / majors / CT / BL1 (to theatres)',
          [[(17.75, -7), (17.75, 4), (13, 7), (13, 22.5)], [(13, 22.5), (11.8, 22.8)], [(13, 19), (7.6, 19)], [(13, 12), (16.5, 12)]]),
         ('#e67e00', '-', 'Staff: north staff door / garage (SL, S1) -> changing (duty) -> N1 -> ED, imaging, morgue',
          [[(-14, 28), (-14, 25.8), (-19.5, 25.8), (-19.5, 23.5)], [(-14, 25.8), (9.5, 25.8), (12.6, 25.8)], [(-7.5, 10.2), (-7.5, 11.6), (-9.5, 11.6)], [(-14, 25.8), (-22.5, 25.8), (-24.5, 21.0)]]),
         ('#8b5a2b', '-.', 'Goods: garage stores -> SL / dumbwaiter -> pharmacy, wards (1F)',
          [[(-7.5, 7.4), (-7.5, 9.6)], [(-27, 5.0), (-27, 3.5)]]),
         ('#000', ':', 'Deceased: ED / BL1 -> N1 -> body store -> hearse door (never public routes)',
          [[(13, 23.5), (10, 25.8), (-24.5, 25.8), (-28.5, 21.0)], [(-28.5, 21.0), (-27.0, 25.0), (-27.0, 28.0)]]),
         ('#123a8c', '-', 'Police: hearse/police door -> forensic office & viewing; ED yard -> police room',
          [[(-25.0, 28.0), (-25.0, 26.0), (-33.5, 26.0), (-33.5, 23.0)], [(15.5, -7.0), (14.0, -3.0), (14.0, 6.0), (12.8, 12.0), (11.2, 12.0)]])]
    for (c, ls, t, segs) in F:
        for s in segs: arrow(ax, s, c, 2.2, ls=ls)
    lx, ly = -39, -7.6
    ax.add_patch(Rectangle((lx - 0.4, ly - len(F) * 1.3 - 0.4), 52, len(F) * 1.3 + 1.2, fc='white', ec='#999', lw=0.6, zorder=20.5, alpha=0.95))
    for i, (c, ls, t, segs) in enumerate(F):
        ax.plot([lx, lx + 2.4], [ly - i * 1.3, ly - i * 1.3], color=c, lw=2.4, ls=ls, zorder=21)
        ax.text(lx + 2.9, ly - i * 1.3, t, fontsize=7.2, va='center', zorder=21)
    north_arrow(ax, 29.5, -13.0, 2.2)
    fig.savefig(os.path.join(OUT, '03b_flows_gf.png'), bbox_inches='tight'); plt.close(fig)

# ------------------------------------------------------------------ GARAGE ACCESS: plan + section + gate detail
def garage_access():
    fig = plt.figure(figsize=(22, 24), dpi=100)
    ax = fig.add_axes([0.05, 0.43, 0.9, 0.53]); axs = fig.add_axes([0.05, 0.05, 0.55, 0.32]); axd = fig.add_axes([0.64, 0.05, 0.33, 0.32])
    frame(ax, (-40, 42), (-38, 40), 4, 'Garage entrance (NEW ramp + gate) and the KEPT garage level -1   ' + ar('مدخل الكراج الجديد والطابق -1'))
    gx0, gy0, gx1, gy1 = L.GARAGE
    ax.add_patch(Rectangle((gx0, gy0), gx1 - gx0, gy1 - gy0, fc='#eeeeee', ec='k', lw=2, zorder=2))
    # bays (as kept)
    for (ya, yb) in ((-35.7, -30.7), (-24.7, -19.7), (-19.7, -14.7), (-8.7, -3.7)):
        for xa, xb in ((-36.5, -11.0), (-8.0, 19.5)):
            x = xa
            while x <= xb + 0.01: ax.plot([x, x], [ya, yb], color='#999', lw=0.5, zorder=3); x += 2.5
    for ya in (-11.7, -27.7): ax.plot([-29, 19], [ya, ya], color='#bbb', lw=0.8, ls='--', zorder=3)
    for (ya, t) in ((-11.7, 'two-way aisle 6 m (kept)'), (-27.7, 'two-way aisle 6 m (kept)')): ax.text(-20, ya + 0.6, t, fontsize=6.5, zorder=4)
    garage_ghost(ax)
    for (x0, y0, x1, y1, t, c) in ((-29.7, 2.0, -20.3, 7.85, 'medicine store (kept)\n+ dumbwaiter to pharmacy', '#c4e5bd'), (9.7, 2.0, 19.7, 7.85, 'goods store (kept)', '#e8d9c4'),
                                   (-19.5, 2.7, -12.0, 7.7, 'ambulance bays x2 (kept)', '#f6b1aa'), (0.5, 6.0, 7.5, 8.0, 'lift lobby L1/L2', '#ffe17a')):
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=c, ec='k', lw=0.8, zorder=4)); ax.text((x0 + x1) / 2, (y0 + y1) / 2, t, fontsize=6.3, ha='center', va='center', zorder=5)
    ax.add_patch(Circle((-9, 4.2), 0.6, fc='#d00', zorder=6)); ax.text(-9, 3.0, 'MMU point (kept)', fontsize=6, ha='center', va='top', zorder=6)
    # old tunnel opening -> service core
    ax.add_patch(Rectangle((-9, 8), 7, 4.6, fc='#ffe17a', ec='k', lw=1.2, zorder=5))
    ax.text(-5.5, 10.3, 'NEW: SL lift + stair S1\nin the old tunnel mouth\n(2nd escape of garage)', fontsize=6.3, ha='center', va='center', zorder=6)
    ax.plot([-37.5, -30.5], [-9.5, -9.5], color='#d00', lw=2.5, zorder=6); ax.text(-34, -8.6, 'REMOVE old roll door', fontsize=6.3, color='#d00', ha='center', zorder=6)
    # portal + landing + ramp
    p0, p1 = RAMP['portal']
    ax.add_patch(Rectangle((19.7, p0), 0.6, p1 - p0, fc='#d00', ec='none', zorder=7))
    ax.text(18.9, (p0 + p1) / 2, 'NEW portal 6.0 m\nin the east wall\n(aisle end)', fontsize=6.5, ha='right', va='center', color='#d00', zorder=7, fontweight='bold')
    ax.add_patch(Rectangle((20.3, RAMP['y_land']), 8.5, RAMP['y_b1'] - RAMP['y_land'], fc='#d0d0d0', ec='k', lw=1.0, zorder=4))
    ax.text(24.5, -12.7, 'landing z -4.6\n8.5 x 9.5 m\nunder deck\n(ambulance yard above)', fontsize=6.2, ha='center', va='center', zorder=5)
    ax.add_patch(Rectangle((20.3, RAMP['y_b1']), 8.5, RAMP['y_door'] - RAMP['y_b1'], fc='#b8b8b8', ec='k', lw=1.0, zorder=4))
    for yy in (RAMP['y_b1'], RAMP['y_b0'], RAMP['y_t1'], RAMP['y_flat']): ax.plot([20.3, 28.8], [yy, yy], color='#555', lw=0.7, ls='--', zorder=5)
    ax.plot([24.5, 24.5], [RAMP['y_b1'], RAMP['y_door']], color='w', lw=1.0, ls='--', zorder=5)
    for (y, t) in ((RAMP['y_b1'], 'y -8.0  z -4.60'), (RAMP['y_b0'], 'y -5.0  z %.2f' % ramp_z(-5)), (RAMP['y_t1'], 'y 21.0  z %.2f' % ramp_z(21)), (RAMP['y_flat'], 'y 24.0  z -0.80')):
        ax.text(29.6, y, t, fontsize=6.3, va='center', zorder=6)
    ax.text(22.75, 8, 'IN (down) 3.5 m', rotation=90, fontsize=6.5, ha='center', va='center', zorder=6)
    ax.text(26.25, 8, 'OUT (up) 3.5 m', rotation=90, fontsize=6.5, ha='center', va='center', zorder=6)
    ax.text(28.4, 8, 'walk 0.8', rotation=90, fontsize=5.5, ha='center', va='center', zorder=6)
    for (x, y, a) in ((22.75, 15, -90), (22.75, -2, -90), (26.25, -2, 90), (26.25, 15, 90), (22.0, -11.7, 180), (21.5, -13.6, 0)):
        ax.annotate('', xy=(x + 1.8 * math.cos(math.radians(a)), y + 1.8 * math.sin(math.radians(a))), xytext=(x, y), arrowprops=dict(arrowstyle='-|>', color='k', lw=1.3), zorder=6)
    dim(ax, (20.3, -17.5), (20.3, 25.0), 'ramp structure 42.5 m (slope 26 m @ 13.1 % + 2 x 3 m transitions @ 6.6 %)', off=2.6, fs=6.3)
    dim(ax, (20.3, 25.0), (28.8, 25.0), '8.5 m', off=-1.0, fs=6.3)
    # gate + court
    ax.add_patch(Rectangle((20.0, 27.0), 18.0, 12.0, fc='#8a8a8a', ec='none', zorder=3)); ax.add_patch(Rectangle((-10, 29.5), 30, 6.5, fc='#8a8a8a', ec='none', zorder=3))
    ax.add_patch(Rectangle((31, -10), 6, 37, fc='#8a5a5a', ec='none', zorder=3)); ax.text(34, 5, 'ambulance lane (one-way N)', rotation=90, fontsize=6.5, color='w', ha='center', va='center', zorder=4)
    ax.add_patch(Rectangle((38, 26), 2.5, 13, fc='#d9d0c1', ec='none', zorder=3)); ax.add_patch(Rectangle((40.5, 26), 1.5, 13, fc='#5a5a5a', ec='none', zorder=3))
    ax.text(39.25, 37, 'sidewalk', rotation=90, fontsize=6, ha='center', va='center', zorder=4); ax.text(41.3, 37, 'East St', rotation=90, fontsize=6, color='w', ha='center', va='center', zorder=4)
    ax.plot([20.3, 28.8], [25.0, 25.0], color='#e67e00', lw=3.5, zorder=8)
    ax.plot([21.1, 24.2], [26.5, 26.5], color='#d00', lw=2.6, zorder=8); ax.plot([24.8, 28.0], [26.0, 26.0], color='#d00', lw=2.6, zorder=8)
    ax.add_patch(Rectangle((24.2, 25.3), 0.6, 4.7, fc='#eee', ec='k', lw=0.6, zorder=8))
    ax.add_patch(Rectangle((21.0, 26.7), 3.2, 6.3, fc='#2ecc71', ec='#1a7', lw=1.0, alpha=0.35, zorder=7))
    ax.add_patch(Rectangle((20.3, 23.5), 8.5, 3.7, fc='#f39c12', ec='#c70', lw=1.0, alpha=0.35, zorder=7))
    ax.add_patch(Rectangle((24.8, 15.0), 3.2, 8.0, fc='#3498db', ec='#26a', lw=1.0, alpha=0.35, zorder=7))
    ax.text(14.5, 33, 'GREEN = "' + ar('فتح') + '" button zone (entry)\nORANGE = safety zone (door + arms never close on a body)\nBLUE = exit loop: opens automatically', fontsize=7, ha='center', va='center', zorder=9,
            bbox=dict(fc='white', ec='#999', lw=0.6))
    ax.text(30, 36.5, 'NE court z -0.8', fontsize=7, color='w', ha='center', zorder=4)
    ax.text(4, 32.7, 'service road -> dock, mortuary bay', fontsize=6.5, color='w', ha='center', zorder=4)
    arrow(ax, [(41, 32.5), (22.75, 32.5), (22.75, 27.2)], '#e67e00', 2.2)
    arrow(ax, [(26.25, 24.0), (26.25, 31.0), (40, 31.0)], '#e67e00', 1.4, ls='--')
    dim(ax, (40.5, 33.0), (24.5, 33.0), 'kerb -> pedestal 16 m (+ bend 6 m): queue for 2 vehicles off the street', off=3.2, fs=6.5, col='#e67e00')
    north_arrow(ax, 39, -33, 2.6); scale_bar(ax, -38, -37)
    # ---------- long section along the ramp centre line
    axs.set_title('Long section A-A along the ramp (looking west), heights in local z (Godot Y = 8.45 + z)', fontsize=10, fontweight='bold')
    ys = [y / 4 for y in range(-80, 140)]
    axs.plot(ys, [ramp_z(y) for y in ys], color='k', lw=2.2)
    axs.fill_between(ys, [ramp_z(y) for y in ys], -5.4, color='#cccccc')
    axs.plot([-20, -17.5], [-4.6, -4.6], color='k', lw=2.2)
    axs.fill_between([-17.5, -8], [-0.6, -0.6], [0.0, 0.0], color='#888'); axs.text(-12.7, 0.25, 'deck + ambulance yard (z 0)', fontsize=7, ha='center')
    axs.plot([-8, 27], [3.6, 3.6], color='#e67e00', lw=1.2, ls='--'); axs.text(10, 3.75, 'ramp canopy underside z +3.6', fontsize=7, color='#e67e00')
    axs.fill_between([-2, 19], [9.4, 9.4], [9.6, 9.6], color='#c00'); axs.text(8.5, 9.9, 'helideck z 9.6', fontsize=7, color='#c00', ha='center')
    axs.plot([25, 25], [-0.8, 3.4], color='#e67e00', lw=3); axs.text(25.3, 2.5, 'roll door\n(top of ramp)', fontsize=7, color='#e67e00')
    axs.plot([26.5, 26.5], [-0.8, 0.2], color='#d00', lw=3); axs.text(26.8, 0.4, 'barrier', fontsize=7, color='#d00')
    axs.plot([27, 35], [-0.8, -0.8], color='k', lw=2.2); axs.text(31, -0.6, 'NE court -0.8', fontsize=7, ha='center')
    for y in (-8, -5, 21, 24): axs.axvline(y, color='#999', lw=0.5, ls=':')
    axs.annotate('', xy=(-12, -0.6), xytext=(-12, -4.6), arrowprops=dict(arrowstyle='<->', lw=0.8)); axs.text(-11.7, -2.6, 'clear 4.0 m', fontsize=7)
    axs.annotate('', xy=(-5, -0.6), xytext=(-5, ramp_z(-5)), arrowprops=dict(arrowstyle='<->', lw=0.8)); axs.text(-4.7, -2.4, '%.1f m' % (-0.6 - ramp_z(-5)), fontsize=7)
    axs.annotate('', xy=(22, 3.6), xytext=(22, ramp_z(22)), arrowprops=dict(arrowstyle='<->', lw=0.8)); axs.text(22.3, 1.4, '%.1f m' % (3.6 - ramp_z(22)), fontsize=7)
    axs.text(7, ramp_z(7) + 0.5, 'main slope %.1f %% (1:%.1f)' % (RAMP['g'] * 100, 1 / RAMP['g']), fontsize=8, rotation=math.degrees(math.atan(RAMP['g'] * 2.1)), ha='center')
    axs.text(-18.5, -4.4, 'portal -> garage -4.6', fontsize=7)
    axs.set_xlim(-20, 35); axs.set_ylim(-5.4, 10.5); axs.set_xlabel('local y (m)  - south <-  -> north', fontsize=8); axs.set_ylabel('z (m)', fontsize=8)
    axs.grid(True, lw=0.3); axs.set_xticks(range(-20, 36, 2)); axs.tick_params(labelsize=7)
    # ---------- gate detail (enlarged)
    axd.set_title('Gate detail (plan, enlarged)', fontsize=10, fontweight='bold')
    axd.set_xlim(19.5, 31); axd.set_ylim(21.5, 34); axd.set_aspect('equal'); axd.grid(True, lw=0.3); axd.tick_params(labelsize=7)
    axd.add_patch(Rectangle((20.3, 21.5), 8.5, 3.5, fc='#b8b8b8', ec='k')); axd.add_patch(Rectangle((19.5, 25.0), 11.5, 9, fc='#9a9a9a', ec='none'))
    axd.add_patch(Rectangle((20.0, 21.5), 0.3, 3.5, fc='k')); axd.add_patch(Rectangle((28.8, 21.5), 0.3, 3.5, fc='k'))
    axd.plot([20.3, 28.8], [25.0, 25.0], color='#e67e00', lw=5); axd.text(20.4, 24.4, 'roll door 8.5 x 4.2 m (3.0 s up)', fontsize=7, color='#e67e00')
    axd.add_patch(Rectangle((24.2, 25.3), 0.6, 4.7, fc='#eee', ec='k'))
    axd.plot([21.1, 24.2], [26.5, 26.5], color='#d00', lw=4); axd.text(21.2, 26.75, 'IN arm 3.1 m (1.2 s)', fontsize=7, color='#d00')
    axd.plot([24.8, 28.0], [26.0, 26.0], color='#d00', lw=4); axd.text(24.9, 25.4, 'OUT arm (auto)', fontsize=7, color='#d00')
    axd.add_patch(Rectangle((24.05, 29.0), 0.3, 0.5, fc='#123', ec='k')); axd.text(23.9, 29.25, 'pedestal: card reader,\nintercom, "' + ar('فتح') + '"', fontsize=6.6, ha='right', va='center')
    axd.add_patch(Circle((20.6, 25.6), 0.25, fc='#d00', ec='k')); axd.add_patch(Circle((20.6, 26.15), 0.25, fc='#2ecc71', ec='k')); axd.text(20.95, 25.85, 'traffic light', fontsize=6.3, va='center')
    axd.add_patch(Rectangle((21.0, 26.7), 3.2, 6.3, fc='#2ecc71', alpha=0.3)); axd.add_patch(Rectangle((20.3, 23.5), 8.5, 3.7, fc='#f39c12', alpha=0.3))
    axd.add_patch(Rectangle((24.8, 21.5), 3.2, 1.5, fc='#3498db', alpha=0.3)); axd.text(26.4, 22.2, 'exit loop', fontsize=6.5, ha='center')
    axd.add_patch(Circle((28.4, 23.6), 0.2, fc='#2ecc71', ec='k')); axd.text(28.6, 23.1, 'inside push button', fontsize=6.3)
    for (a, b, t) in (((21.0, 33.6), (24.2, 33.6), '3.2'), ((24.8, 33.6), (28.0, 33.6), '3.2')):
        axd.annotate('', xy=b, xytext=a, arrowprops=dict(arrowstyle='<->', lw=0.7)); axd.text((a[0] + b[0]) / 2, a[1] + 0.2, t + ' m', fontsize=6.5, ha='center')
    axd.text(25.2, 31.6, 'photo-eye pair across\nthe door line + under\neach arm (EN 12453 / DHF)', fontsize=6.4)
    fig.savefig(os.path.join(OUT, '05_garage_access.png'), bbox_inches='tight'); plt.close(fig)

if __name__ == '__main__':
    site_plan()
    floor_plan('G', '02_ground_floor.png', 'Hospital v2 - GROUND FLOOR (z 0.0)   ' + ar('الطابق الأرضي'), 'GF z 0.00, ceiling 3.4 (hall double height 7.6); floor to floor 4.2 m; garage below (green)', gf_extra)
    flows_gf()
    floor_plan('1', '03_first_floor.png', 'Hospital v2 - FIRST FLOOR (z 4.2)   ' + ar('الطابق الأول'), '1F z 4.20, ceiling 3.2 (theatres 3.0 + plenum)', f1_extra,
               ['pub', 'core', 'pharm', 'mat', 'icu', 'surg', 'staff', 'void'])
    floor_plan('R', '04_roof_helideck.png', 'Hospital v2 - ROOF z 8.4 / LEVEL 2 PAVILION / HELIDECK z 9.6   ' + ar('السطح ومهبط المروحيات'), 'roof z 8.40 (parapet 9.5); pavilion floor 8.4, ceiling 11.4', roof_extra,
               ['pub', 'core', 'direc', 'staff', 'heli', 'void'])
    garage_access()
    print('ramp g = %.4f' % RAMP['g'], 'z(-5)=%.2f z(21)=%.2f' % (ramp_z(-5), ramp_z(21)))
