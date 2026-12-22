import json, math, collections
f='/home/claude/godot/game/world/tokyo/roadgraph.json'; g=json.load(open(f)); N=g['n']; E=set(map(tuple,g['e']))
grid=collections.defaultdict(list)
for i,(x,z) in enumerate(N): grid[(int(x//15),int(z//15))].append(i)
deg=collections.Counter()
for a,b in E: deg[a]+=1; deg[b]+=1
for i,(x,z) in enumerate(N):
    if deg[i]>1: continue
    best=None
    for gx in range(int(x//15)-1,int(x//15)+2):
        for gz in range(int(z//15)-1,int(z//15)+2):
            for j in grid[(gx,gz)]:
                if j==i or (min(i,j),max(i,j)) in E: continue
                d=math.hypot(N[j][0]-x,N[j][1]-z)
                if d<15 and (best is None or d<best[0]): best=(d,j)
    if best: E.add((min(i,best[1]),max(i,best[1])))
g['e']=sorted(E); json.dump(g,open(f,'w'),separators=(',',':')); print(len(E))
