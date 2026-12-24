import json,glob,subprocess,os
A="/home/claude/agents/assets"
info={}
for f in glob.glob(A+"/raw/*__*.json"):
  for r in json.load(open(f)): info.setdefault(r["uid"],r)
meta={}
for line in open(A+"/scripts/cands.txt"):
  p=line.split(); cat=p[0]; uids=p[1:]
  imgs=[]
  for i,u in enumerate(uids):
    r=info[u]; meta[u]=dict(r,cat=cat)
    out=f"{A}/thumbs/{u}.jpg"
    if not os.path.exists(out): subprocess.run(["curl","-s","-o",out,r["thumb"]])
    imgs.append((out,f'{cat[:2]}{i} {r["name"][:28]} {r["faces"]//1000}k'))
  for s in range(0,len(imgs),12):
    chunk=imgs[s:s+12]
    args=["montage"]
    for p,l in chunk: args+=["-label",l,p]
    args+=["-tile","4x3","-geometry","400x225+4+4","-pointsize","16",f"{A}/sheets/{cat}_{s//12}.jpg"]
    subprocess.run(args)
json.dump(meta,open(A+"/scripts/meta.json","w"),indent=0)
