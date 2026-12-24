import shapely, shapely.wkb as W
from shapely.geometry import box
g = W.loads(open('/home/claude/roadgen/work/midtown_footprint.wkb','rb').read())
print(g.geom_type, g.bounds, g.area)
# local -> godot: X=28+x, Z=-150-y
win = box(-10-40, -189-40, 66+40, -111+40)
c = g.intersection(win)
from shapely.affinity import affine_transform
# godot (X,Z) -> local (x=X-28, y=-150-Z)
loc = affine_transform(c, [1,0,0,-1,-28,-150])
print('local bounds', loc.bounds)
site = box(-38,-39,38,39)
print('overlap with site', loc.intersection(site).area)
for side, b in (('south', box(-38,-80,38,-39)), ('east', box(38,-39,80,39)), ('north', box(-38,39,38,80)), ('west', box(-80,-39,-38,39))):
    i = loc.intersection(b); print(side, round(i.area,1), [round(v,1) for v in i.bounds] if not i.is_empty else None)
import pickle; pickle.dump(loc, open('roads_local.pkl','wb'))
