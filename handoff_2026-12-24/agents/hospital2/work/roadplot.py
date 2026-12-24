import pickle, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
R = pickle.load(open('road_tris_local.pkl','rb'))
fig, ax = plt.subplots(figsize=(10, 10), dpi=90)
col = {'RG_Asphalt': '#555', 'RG_Sidewalk': '#cfc6b8', 'RG_Kerb': '#999', 'RG_Grass': '#7b7', 'RG_LineWhite': 'w', 'RG_LineYellow': 'y'}
for k in ['RG_Sidewalk', 'RG_Kerb', 'RG_Asphalt', 'RG_Grass', 'RG_LineWhite', 'RG_LineYellow']:
    T = R[k]; ax.add_collection(PolyCollection(T[:, :, :2], facecolor=col[k], edgecolor='none'))
ax.add_patch(plt.Rectangle((-38, -39), 76, 78, fill=False, ec='r', lw=2))
# asphalt heights sample text
A = R['RG_Asphalt']; c = A.mean(1)
for i in range(0, len(c), 25):
    if abs(c[i,0])<80 and abs(c[i,1])<80: ax.text(c[i,0], c[i,1], '%.2f' % c[i,2], fontsize=5, color='orange')
ax.set_xlim(-80, 80); ax.set_ylim(-80, 80); ax.set_aspect('equal'); ax.grid(True, lw=0.3); ax.set_xticks(range(-80, 81, 10)); ax.set_yticks(range(-80, 81, 10))
plt.savefig('roads_local.png', bbox_inches='tight')
