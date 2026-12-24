import numpy as np, json
from PIL import Image
D = '/home/claude/agents/design/'
def load_dem():
    m = json.load(open(D + 'zones.json'))['dem']; H = np.array(Image.open(D + m['file'])).astype(np.float32) / 100.0
    return H, m
def hillshade(H, cell, az=315, alt=40):
    gy, gx = np.gradient(H, cell); slope = np.pi / 2 - np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
    a, z = np.radians(az), np.radians(alt)
    return np.clip(np.sin(z) * np.sin(slope) + np.cos(z) * np.cos(slope) * np.cos(a - aspect), 0, 1)
