import zipfile,os,re,collections,sys,hashlib
G="/home/claude/godot/game"; APK=G+"/build/Madinati3D-test-v0.35.apk"
z=zipfile.ZipFile(APK); ent={i.filename:i for i in z.infolist()}
# map imported path -> source
src={}
for root,ds,fs in os.walk(G):
    if '/.godot' in root or '/build' in root: continue
    for f in fs:
        if f.endswith('.import'):
            t=open(os.path.join(root,f),errors='ignore').read()
            s=os.path.relpath(os.path.join(root,f[:-7]),G)
            for p in re.findall(r'res://(\.godot/imported/[^"]+)',t): src['assets/'+p]=s
rows=[]
for n,i in ent.items():
    s=src.get(n)
    if n.startswith('assets/.godot/imported/') and s is None: s='?'+n
    if s: rows.append((i.compress_size,s,n))
grp=collections.Counter(); cnt=collections.Counter()
def group(s):
    if s.startswith('world/tokyo/hospital_props'): return 'hospital_props.glb (+embedded tex)'
    if s.startswith('world/tokyo/hosp/'): return 'world/tokyo/hosp/* textures (hospital mats)'
    if s.startswith('world/tokyo/hospital'): return 'hospital.glb'
    if re.match(r'world/tokyo/[bg]\d\d',s): return 'tokyo tiles b*/g*.glb'
    if s.startswith('models/rb_'): return 'characters rb_*.glb (+tex)'
    if s.startswith('models/car'): return 'car_logan.glb (+tex)'
    if s.startswith('tex/plateau'): return 'tex/plateau/*.jpg (city facades)'
    if s.startswith('tex/'): return 'tex/* other'
    if s.startswith('build/'): return 'build/* screenshots (LEAK)'
    return os.path.dirname(s) or s
for c,s,n in rows: grp[group(s)]+=c; cnt[group(s)]+=1
print("== APK bytes by source group")
for k,v in grp.most_common(): print(f"{v/2**20:8.2f} MB {cnt[k]:4d} files  {k}")
print("total mapped",sum(grp.values())/2**20)
print("== top 40 APK assets (by source)")
agg=collections.Counter()
for c,s,n in rows: agg[s]+=c
for s,c in agg.most_common(40):
    print(f"{c/2**20:7.2f} MB  {s}")
# which source extensions
ext=collections.Counter()
for c,s,n in rows: ext[n.rsplit('.',1)[1]+':'+s.rsplit('.',1)[-1].lower()]+=c
print(ext)
