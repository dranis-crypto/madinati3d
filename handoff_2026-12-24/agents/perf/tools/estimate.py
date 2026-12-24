import zipfile,struct,re,os,glob,sys,collections
sys.path.insert(0,'/home/claude/agents/perf/tools')
from rscc import decompress
G='/home/claude/godot/game'
z=zipfile.ZipFile(G+'/build/Madinati3D-test-v0.35.apk'); info={i.filename:i for i in z.infolist()}
src={}
for imp in glob.glob(G+'/**/*.import',recursive=True):
    if '/build/' in imp: continue
    t=open(imp,errors='ignore').read()
    for p in re.findall(r'res://(\.godot/imported/[^"]+)',t): src['assets/'+p]=os.path.relpath(imp[:-7],G)
props=decompress(z.read([n for n in z.namelist() if 'hospital_props.glb-' in n][0]))
def group(s):
    if s.startswith('world/tokyo/hospital_props_'):
        return 'props_tex_used' if os.path.basename(s).encode() in props else 'props_tex_orphan'
    if s.startswith('world/tokyo/hospital_props'): return 'props_scn'
    if s.startswith('world/tokyo/hosp/'): return 'hosp_tex'
    if s.startswith('world/tokyo/hospital'): return 'hospital_scn'
    if re.match(r'world/tokyo/b\d\d',s): return 'tiles_b'
    if re.match(r'world/tokyo/g\d\d',s): return 'tiles_g'
    if s.startswith('models/rb_12'): return 'char_default(rb_12)'
    if s.startswith('models/rb_'): return 'chars_other'
    if s.startswith('models/car'): return 'car'
    if s.startswith('tex/plateau'): return 'plateau'
    return 'ui_misc'
cur=collections.Counter(); etc=collections.Counter(); e256=collections.Counter(); vram_now=collections.Counter(); vram_etc=collections.Counter()
for n,i in info.items():
    if not n.startswith('assets/.godot/imported/'): continue
    s=src.get(n,'?'); g=group(s); cur[g]+=i.compress_size
    if n.endswith('.ctex'):
        d=z.read(n); w,h=struct.unpack('<II',d[8:16]); mips=struct.unpack('<I',d[44:48])[0]; f=struct.unpack('<I',d[48:52])[0]
        mm=1.333 if mips>0 else 1.0
        isn=bool(re.search(r'nor|normal',s,re.I)); alpha=(f==5)
        bpp=1.0 if (isn or alpha) else 0.5
        etc[g]+=w*h*bpp*mm+100
        sc=min(1.0,256/max(w,h)); e256[g]+=w*h*sc*sc*bpp*mm+100
        vram_now[g]+=w*h*4*mm; vram_etc[g]+=w*h*bpp*mm
    else:
        etc[g]+=i.compress_size; e256[g]+=i.compress_size
M=lambda v:v/2**20
print(f"{'group':24s} {'now':>7s} {'ETC2':>7s} {'ETC2@256':>8s} {'VRAMnow':>8s} {'VRAMetc':>8s}")
for g in sorted(cur,key=lambda g:-cur[g]):
    print(f"{g:24s} {M(cur[g]):7.2f} {M(etc[g]):7.2f} {M(e256[g]):8.2f} {M(vram_now[g]):8.1f} {M(vram_etc[g]):8.1f}")
print(f"{'TOTAL':24s} {M(sum(cur.values())):7.2f} {M(sum(etc.values())):7.2f}  {'':8s} {M(sum(vram_now.values())):8.1f} {M(sum(vram_etc.values())):8.1f}")
