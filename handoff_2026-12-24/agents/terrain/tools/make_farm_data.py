# Farming-job data: every arable plot (tilled, ready for planting, no crop), its polygon, area and the nearest track/road access.
# Writes <GAME_DIR>/farm_plots.json
import sys, json
sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
import shapely.geometry as sg
from shapely.ops import nearest_points
LJ = json.load(open(CACHE + 'layout.json')); FE = json.load(open(CACHE + 'features.json'))
roads = [(r['id'], r['cls'], sg.LineString(np.array(r['pts'])[:, :2])) for r in FE['roads'] if r['cls'] in ('dirt', 'rural_paved') and not r['id'].startswith('c_dirt_farm')]
H = np.load(OUT + 'heights_1m.npz')['H']
def hq(x, z): return round(float(bilinear(H, np.array([z - Z0]), np.array([x - X0]))[0]), 2)
plots = []
for p in LJ['parcels']:
    if p['type'] != 'arable_plot': continue
    poly = sg.Polygon(p['poly'])
    best = min(roads, key=lambda r: poly.distance(r[2]))
    a, b = nearest_points(poly, best[2])
    plots.append(dict(id=p['id'], name_ar='أرض صالحة للزراعة', state='tilled', crop=None, ready_for_planting=True,
                      poly=p['poly'], area_m2=p['area_m2'], area_ha=round(p['area_m2'] / 1e4, 2), centre=p['centre'], height_m=p['height_m'], slope_pct=p['slope_pct'],
                      furrow_dir_deg=p['furrow_dir_deg'], edge_hedge=p['edge_hedge'],
                      nearest_track=dict(id=best[0], cls=best[1], distance_m=round(poly.distance(best[2]), 1),
                                         plot_gate=[round(a.x, 1), round(a.y, 1), hq(a.x, a.y)], track_point=[round(b.x, 1), round(b.y, 1), hq(b.x, b.y)]),
                      design_original=p.get('design_original')))
out = dict(note='Arable plots for the farming job (owner: tilled soil, ready for planting, no pre-filled crops). Godot x, z; poly = [[x, z], ...]. '
                'plot_gate = nearest point of the plot to its track; furrow_dir_deg = plough direction along the contour (0 = +x, 90 = +z). '
                'Ids are the design ids farm_000..046 (design_original keeps the old type/crop).',
           office=dict(id='s_farm', pos=[2140, 560]), produce_depot=[1530, 100], count=len(plots),
           total_area_ha=round(sum(p['area_m2'] for p in plots) / 1e4, 2), plots=plots)
jdump(out, GAME_DIR + 'farm_plots.json')
d = [p['nearest_track']['distance_m'] for p in plots]
print('plots', len(plots), 'area ha', out['total_area_ha'], 'track distance m: max %.1f, >15 m: %d' % (max(d), sum(x > 15 for x in d)))
