"""Own-work sign-face atlas (CC0), drawn to Vienna Convention layouts.
1024 x 1024, 2 x 2 cells of 512 px:
  (0,0) STOP B2a      (512,0) GIVE WAY B1
  (0,512) CROSSING E12a  (512,512) plate back (aluminium)
Writes tex/sign_atlas.svg and tex/sign_atlas.png (rsvg-convert).
The geometry in build_props.py uses the same pixel coordinates (see SIGN_UV)."""
import math, subprocess, sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/agents/props2/tex'
RED, BLUE, WHITE, BLACK = '#c1121f', '#0b4ea2', '#f4f4f2', '#141414'

def poly(pts, fill):
    return '<polygon points="%s" fill="%s"/>' % (' '.join('%.2f,%.2f' % p for p in pts), fill)

def octagon(cx, cy, apothem):
    R = apothem / math.cos(math.radians(22.5))
    return [(cx + R * math.cos(math.radians(22.5 + 45 * k)), cy + R * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]

def tri(cx, cy, r_in, down=True):
    # equilateral triangle with inradius r_in, centroid (cx, cy)
    R = 2 * r_in
    a0 = 90 if down else -90           # svg y down: 90 deg points down
    return [(cx + R * math.cos(math.radians(a0 + 120 * k)), cy + R * math.sin(math.radians(a0 + 120 * k))) for k in range(3)]

s = ['<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">',
     '<rect width="1024" height="1024" fill="#8d9195"/>']
# --- STOP (cell 0,0), flat-to-flat 500 px
s += [poly(octagon(256, 256, 252), RED), poly(octagon(256, 256, 243), WHITE), poly(octagon(256, 256, 231), RED),
      '<text x="256" y="256" dy="0.35em" text-anchor="middle" font-family="Liberation Sans Narrow" font-weight="bold" '
      'font-size="200" fill="%s" textLength="390" lengthAdjust="spacingAndGlyphs">STOP</text>' % WHITE]
# --- GIVE WAY (cell 512,0), side 500 px, point down; inradius = side / (2 sqrt 3)
ri = 500 / (2 * math.sqrt(3))
cy = 256 - ri / 2 + 4          # centre the triangle's bbox (height 433) in the cell
s += [poly(tri(768, cy, ri), WHITE), poly(tri(768, cy, ri - 6), RED), poly(tri(768, cy, ri - 58), WHITE)]
# --- PEDESTRIAN CROSSING E12a (cell 0,512): blue square, white triangle, black walker on zebra
s += ['<rect x="6" y="518" width="500" height="500" rx="34" fill="%s"/>' % WHITE,
      '<rect x="14" y="526" width="484" height="484" rx="28" fill="%s"/>' % BLUE]
tri_up = [(256, 572), (466, 952), (46, 952)]
s += ['<polygon points="%s" fill="%s" stroke="%s" stroke-width="22" stroke-linejoin="round"/>'
      % (' '.join('%d,%d' % p for p in tri_up), WHITE, WHITE)]
# zebra stripes (perspective-free, as on the sign)
for i in range(5):
    x0 = 120 + i * 58
    s.append('<rect x="%d" y="900" width="36" height="30" fill="%s"/>' % (x0, BLACK))
# walker: head, torso, arms, legs as round-capped strokes
st = 'stroke="%s" stroke-linecap="round" stroke-linejoin="round" fill="none"' % BLACK
s += ['<circle cx="262" cy="680" r="24" fill="%s"/>' % BLACK,
      '<path d="M258 712 L248 800" %s stroke-width="40"/>' % st,                    # torso
      '<path d="M256 726 L224 772 L206 812" %s stroke-width="18"/>' % st,           # rear arm
      '<path d="M258 726 L292 764 L322 790" %s stroke-width="18"/>' % st,           # front arm
      '<path d="M246 800 L222 846 L188 884" %s stroke-width="24"/>' % st,           # rear leg
      '<path d="M250 800 L290 840 L300 886" %s stroke-width="24"/>' % st,           # front leg
      '<path d="M300 886 L324 886" %s stroke-width="16"/>' % st,
      '<path d="M188 884 L170 878" %s stroke-width="16"/>' % st]
# --- plate back (cell 512,512): brushed aluminium grey with faint streaks
s.append('<rect x="512" y="512" width="512" height="512" fill="#9a9ea3"/>')
for i in range(0, 512, 6):
    g = 150 + (i * 37 % 23)
    s.append('<rect x="512" y="%d" width="512" height="2" fill="rgb(%d,%d,%d)" opacity="0.35"/>' % (512 + i, g, g + 3, g + 6))
s.append('</svg>')
svg = os.path.join(OUT, 'sign_atlas.svg')
open(svg, 'w').write('\n'.join(s))
subprocess.run(['rsvg-convert', '-w', '1024', '-h', '1024', '-o', os.path.join(OUT, 'sign_atlas.png'), svg], check=True)
print('ok', svg)
