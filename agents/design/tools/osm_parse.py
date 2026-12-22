# merge OSM API tiles -> highway ways in PLATEAU-local metres (x east, y north) -> osm/highways.json
import glob, json, xml.etree.ElementTree as ET
from pyproj import Transformer
T = Transformer.from_crs(4326, 6677, always_xy=True)
OX, OY = -5841.841552734375, -35602.869140625
nodes = {}; ways = {}; ntag = {}
for f in sorted(glob.glob('/home/claude/agents/design/osm/tile_*.osm')):
    for ev, el in ET.iterparse(f):
        if el.tag == 'node':
            nodes[int(el.get('id'))] = (float(el.get('lon')), float(el.get('lat')))
            for t in el.findall('tag'):
                if t.get('k') == 'highway' and t.get('v') in ('traffic_signals', 'crossing'): ntag[int(el.get('id'))] = t.get('v')
                if t.get('k') == 'crossing' and int(el.get('id')) not in ntag: ntag[int(el.get('id'))] = 'crossing'
            el.clear()
        elif el.tag == 'way':
            tags = {t.get('k'): t.get('v') for t in el.findall('tag')}
            if 'highway' in tags:
                ways[int(el.get('id'))] = ([int(n.get('ref')) for n in el.findall('nd')], tags)
            el.clear()
out = []
for wid, (nds, tags) in ways.items():
    pts = []
    for n in nds:
        if n in nodes:
            x, y = T.transform(*nodes[n]); pts.append((round(x - OX, 2), round(y - OY, 2), n))
    if len(pts) >= 2: out.append({'id': wid, 'tags': tags, 'pts': pts})
json.dump({'ways': out, 'ntag': {str(k): v for k, v in ntag.items()}}, open('/home/claude/agents/design/osm/highways.json', 'w'))
from collections import Counter
print(len(out), Counter(w['tags']['highway'] for w in out).most_common(30))
