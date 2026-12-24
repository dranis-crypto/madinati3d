import json,time,urllib.request,urllib.parse,gzip,sys
p=json.load(gzip.open('dl/objaverse/object-paths.json.gz'))
qs=['feuerwehr','pompiers','fire truck man','rettungswagen','ambulance sprinter','ambulance renault master','polizei','gendarmerie','police skoda','police renault','citaro','mercedes citaro','stadtbus','city bus europe','iveco bus','müllwagen','garbage truck mercedes','iveco daily','renault master','renault kangoo','peugeot partner','citroen berlingo','dacia','dacia duster','sandero','yamaha nmax','honda pcx','scooter 125','delivery scooter','sym scooter','ducati','yamaha r1','kawasaki','bmw motorrad','actros','mercedes actros','daf truck','man tgx','iveco truck','box truck europe','renault trucks','unimog','land rover defender','toyota land cruiser','toyota hilux','mitsubishi l200','peugeot 504','peugeot 405','renault 4','mercedes w124','volkswagen golf','skoda octavia','hyundai accent','kia picanto','toyota corolla','range rover','mercedes g','audi','bmw m','ferrari','lamborghini','mclaren','tow truck europe','flatbed truck','camion','fourgon']
out=[]
for q in qs:
  for lic in ['by','cc0']:
    u='https://api.sketchfab.com/v3/search?'+urllib.parse.urlencode(dict(type='models',q=q,downloadable='true',license=lic,count=24,sort_by='-likeCount',max_face_count=300000))
    try: d=json.load(urllib.request.urlopen(u,timeout=30))
    except Exception as e: print('ERR',q,e,file=sys.stderr); time.sleep(5); continue
    for r in d['results']:
      g=(r.get('archives') or {}).get('glb') or {}
      out.append(dict(q=q,uid=r['uid'],name=r['name'],author=r['user']['username'],license=r['license']['label'],faces=r['faceCount'],tex=g.get('textureMaxResolution'),mb=round((g.get('size') or 0)/1e6,1),likes=r['likeCount'],mirror=r['uid'] in p,url=r['viewerUrl']))
    time.sleep(0.6)
json.dump(out,open('dl/scout2.json','w'),indent=0,ensure_ascii=False)
