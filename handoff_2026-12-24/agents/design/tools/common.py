import json, numpy as np
D = '/home/claude/agents/design/'
GX0, GX1, GZ0, GZ1 = -1700, 1690, -1395, 1375          # Godot world rectangle covered by the ground tiles
def load_ways():
    d = json.load(open(D + 'osm/highways.json')); return d['ways'], d['ntag']
def load_bldg(): return json.load(open(D + 'osm/plateau_bldg.json'))
def load_water(): return json.load(open(D + 'osm/water.json'))
def g(x, y): return (x, -y)            # local map (x east, y north) -> Godot (x, z)
CX1 = 3960          # east edge of the proposed NEW countryside terrain (side-job zone)
