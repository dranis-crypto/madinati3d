# water areas + waterways from the OSM tiles -> osm/water.json (local metres)
import glob, json, xml.etree.ElementTree as ET
from pyproj import Transformer
T = Transformer.from_crs(4326, 6677, always_xy=True); OX, OY = -5841.841552734375, -35602.869140625
nodes = {}; ways = {}; rels = []
for f in sorted(glob.glob('/home/claude/agents/design/osm/tile_*.osm')):
    for ev, el in ET.iterparse(f):
        if el.tag == 'node': nodes[int(el.get('id'))] = (float(el.get('lon')), float(el.get('lat'))); el.clear()
        elif el.tag == 'way':
            tags = {t.get('k'): t.get('v') for t in el.findall('tag')}
            ways[int(el.get('id'))] = ([int(n.get('ref')) for n in el.findall('nd')], tags); el.clear()
        elif el.tag == 'relation':
            tags = {t.get('k'): t.get('v') for t in el.findall('tag')}
            if tags.get('natural') == 'water' or tags.get('waterway') == 'riverbank' or 'water' in tags:
                rels.append(([(int(m.get('ref')), m.get('role')) for m in el.findall('member') if m.get('type') == 'way'], tags))
            el.clear()
def geo(nds):
    out = []
    for n in nds:
        if n in nodes: x, y = T.transform(*nodes[n]); out.append((round(x - OX, 1), round(y - OY, 1)))
    return out
areas = []; lines = []; seen = set()
for wid, (nds, t) in ways.items():
    if t.get('natural') == 'water' or t.get('waterway') == 'riverbank' or ('water' in t and t.get('natural') != 'coastline'):
        if wid not in seen: areas.append(geo(nds)); seen.add(wid)
    elif t.get('waterway') in ('river', 'canal'):
        lines.append({'w': float(t.get('width', '30').split()[0].replace(',', '.')) if t.get('width', '').replace('.', '').isdigit() else 30.0, 'pts': geo(nds)})
for mem, t in rels:                      # chain outer ways into rings
    segs = [ways[w][0] for w, r in mem if r == 'outer' and w in ways]
    while segs:
        ring = list(segs.pop(0)); grown = True
        while grown and ring[0] != ring[-1]:
            grown = False
            for i, s in enumerate(segs):
                if s[0] == ring[-1]: ring += s[1:]; segs.pop(i); grown = True; break
                if s[-1] == ring[-1]: ring += s[::-1][1:]; segs.pop(i); grown = True; break
        areas.append(geo(ring))
json.dump({'areas': [a for a in areas if len(a) > 2], 'lines': lines}, open('/home/claude/agents/design/osm/water.json', 'w'))
print('areas', len(areas), 'lines', len(lines))
