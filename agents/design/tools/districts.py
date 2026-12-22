# district polygons (Godot x, z). Order matters: first match wins; uncovered points go to the nearest centre.
from matplotlib.path import Path
DISTRICTS = [
 {'id': 'hyde_park', 'label': (-1250, -250), 'name': 'Hyde Park', 'character': 'park', 'col': (52, 120, 70),
  'poly': [(-1700, -1395), (-900, -1395), (-830, -1150), (-760, -800), (-700, -500), (-640, -200), (-600, 100), (-480, 330), (-760, 600), (-1700, 600)]},
 {'id': 'manhattan', 'label': (-420, -700), 'name': 'Manhattan', 'character': 'downtown / business + government', 'col': (70, 110, 200),
  'poly': [(-830, -1150), (-860, -1260), (-150, -1260), (-60, -950), (-60, -600), (-150, -250), (-250, 100), (-350, 330), (-480, 330), (-600, 100), (-640, -200), (-700, -500), (-760, -800)]},
 {'id': 'midtown', 'label': (-60, -30), 'name': 'Midtown', 'character': 'civic centre: station, hospital, plaza', 'col': (200, 80, 80),
  'poly': [(-60, -950), (130, -950), (200, -600), (270, -250), (180, 0), (80, 350), (-150, 700), (-350, 700), (-350, 330), (-250, 100), (-150, -250), (-60, -600)]},
 {'id': 'soho', 'label': (480, -850), 'name': 'Soho', 'character': 'commercial / old trading quarter', 'col': (220, 150, 60),
  'poly': [(130, -1150), (800, -1150), (850, -500), (900, -250), (600, -150), (270, -250), (200, -600), (130, -950)]},
 {'id': 'brooklyn', 'label': (700, -1290), 'name': 'Brooklyn', 'character': 'residential (new apartment blocks)', 'col': (150, 110, 190),
  'poly': [(-900, -1395), (1690, -1395), (1690, -450), (1000, -450), (900, -250), (850, -500), (800, -1150), (130, -1150), (130, -950), (-60, -950), (-150, -1260), (-860, -1260)]},
 {'id': 'montmartre', 'label': (620, 120), 'name': 'Montmartre', 'character': 'mixed residential, small shops, cafes', 'col': (200, 110, 150),
  'poly': [(270, -250), (600, -150), (900, -250), (1000, -100), (950, 350), (700, 600), (450, 500), (80, 350), (180, 0)]},
 {'id': 'mayfair', 'label': (200, 1000), 'name': 'Mayfair', 'character': 'luxury shopping, hotels, banks', 'col': (210, 190, 80),
  'poly': [(80, 350), (450, 500), (700, 600), (650, 1375), (-300, 1375), (-450, 1000), (-350, 700), (-150, 700)]},
 {'id': 'chelsea', 'label': (-1000, 1050), 'name': 'Chelsea', 'character': 'hotels, nightlife-free leisure, offices, apartments', 'col': (90, 170, 180),
  'poly': [(-1700, 600), (-760, 600), (-480, 330), (-350, 330), (-350, 700), (-450, 1000), (-300, 1375), (-1700, 1375)]},
 {'id': 'marina', 'label': (850, 1100), 'name': 'Marina', 'character': 'waterfront apartments, leisure, fish market', 'col': (60, 160, 210),
  'poly': [(700, 600), (950, 350), (1010, 700), (1060, 1375), (650, 1375)]},
 {'id': 'docklands', 'label': (1380, 350), 'name': 'Docklands', 'character': 'industrial / port / logistics / car trade', 'col': (150, 150, 150),
  'poly': [(1000, -450), (1690, -450), (1690, 1375), (1060, 1375), (1010, 700), (950, 350), (1000, -100), (900, -250)]},
]
_paths = [(d, Path(d['poly'])) for d in DISTRICTS]
import numpy as np
def district_of(x, z):
    for d, p in _paths:
        if p.contains_point((x, z)): return d['id']
    c = [(np.mean([q[0] for q in d['poly']]), np.mean([q[1] for q in d['poly']])) for d in DISTRICTS]
    return DISTRICTS[int(np.argmin([(x - a) ** 2 + (z - b) ** 2 for a, b in c]))]['id']
BY_ID = {d['id']: d for d in DISTRICTS}
