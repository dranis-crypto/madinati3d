import json, time, urllib.request, urllib.parse, re, sys
Q = {
 'ambulance': ['ambulance van','ambulance sprinter','ambulance europe','ambulance'],
 'police': ['police car','police sedan','police europe car'],
 'fire_truck': ['fire truck','fire engine','firetruck europe'],
 'rescue_van': ['rescue van','fire rescue van','emergency van'],
 'army_truck': ['military truck','army truck','ural truck','kamaz military'],
 'army_jeep': ['military jeep','army jeep','land rover defender','toyota land cruiser 70','uaz'],
 'press_van': ['van','panel van','minivan'],
 'taxi': ['taxi','sedan car','peugeot 301','renault symbol'],
 'bus': ['city bus','bus','articulated bus'],
 'garbage_truck': ['garbage truck','refuse truck','waste truck'],
 'scooter': ['scooter','delivery scooter','vespa','moped'],
 'courier_van': ['delivery van','cargo van','courier van','renault kangoo','fiat doblo','ford transit'],
 'box_truck': ['box truck','lorry','cargo truck','isuzu truck'],
 'semi_truck': ['semi truck','tractor trailer','truck trailer','euro truck','scania','volvo fh'],
 'utility_van': ['tow truck','utility van','pickup truck','work van'],
 'car_economy': ['hatchback car','renault clio','peugeot 208','dacia sandero','hyundai i10','fiat punto'],
 'car_family': ['sedan','station wagon','toyota corolla','volkswagen passat','peugeot 508'],
 'car_suv': ['suv','crossover car','hyundai tucson','toyota rav4','dacia duster'],
 'car_sports': ['sports car','coupe','porsche','gt car'],
 'car_luxury': ['luxury sedan','mercedes s class','bmw 7','audi a8','executive car'],
 'motorbike': ['motorcycle','motorbike','naked bike','yamaha','honda cb'],
}
KW = ['wheel','door','steer','interior','separate','rigged','game ready','game-ready','lowpoly','low poly','pbr','open']
out = []; seen = set()
def get(url):
    for t in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r: return json.load(r)
        except Exception as e:
            print('ERR', e, file=sys.stderr); time.sleep(5*(t+1))
    return {'results': []}
for role, qs in Q.items():
    for q in qs:
        for lic in ['by','cc0']:
            p = dict(type='models', q=q, downloadable='true', license=lic, count=24, sort_by='-likeCount',
                     categories='cars-vehicles', max_face_count=300000)
            d = get('https://api.sketchfab.com/v3/search?' + urllib.parse.urlencode(p))
            for r in d.get('results', []):
                key = (role, r['uid'])
                if key in seen: continue
                seen.add(key)
                g = (r.get('archives') or {}).get('glb') or {}
                desc = (r.get('description') or '').lower() + ' ' + ' '.join(t['name'] for t in r.get('tags', []))
                out.append(dict(role=role, q=q, uid=r['uid'], name=r['name'], author=r['user']['username'],
                    license=r['license']['label'], faces=r['faceCount'], glb_faces=g.get('faceCount'),
                    tex_max=g.get('textureMaxResolution'), tex_n=g.get('textureCount'), glb_mb=round((g.get('size') or 0)/1e6,1),
                    likes=r['likeCount'], url=r['viewerUrl'], kw=[k for k in KW if k in desc], desc=(r.get('description') or '')[:400]))
            time.sleep(0.7)
    print(role, sum(1 for o in out if o['role']==role), file=sys.stderr)
json.dump(out, open(sys.argv[1],'w'), indent=1, ensure_ascii=False)
