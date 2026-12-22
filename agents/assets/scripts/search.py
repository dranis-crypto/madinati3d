import json,sys,urllib.parse,subprocess,os
OUT="/home/claude/agents/assets/raw"
queries={
"police":["police station","police station building","police car","police interior","jail cell","prison bars","lockers","office desk","office chair","reception desk","traffic cone","road barrier","police barrier"],
"townhall":["town hall","city hall","government building","classic building facade","courthouse","flagpole","waiting chairs","bank counter","office counter"],
"shops":["supermarket","grocery store shelf","supermarket shelf","refrigerator display","drinks fridge","checkout counter","cash register","cafe interior","restaurant table","coffee machine","clothes rack","clothing store","pharmacy","medicine shelf","bakery display","bread","grocery products","shop building"],
"gas":["gas station","fuel pump","petrol station","gas pump"],
"street":["street light","street lamp","traffic light","bus stop","trash bin","dumpster","fire hydrant","road sign","bench","park bench"],
"vehicles":["ambulance","taxi","bus","city bus","delivery van","van"],
"hospital":["hospital bed","wheelchair","ecg monitor","patient monitor","x-ray machine","ct scanner","mri","stretcher","hospital room","medical equipment"],
}
for cat,qs in queries.items():
  for q in qs:
    url="https://api.sketchfab.com/v3/search?type=models&downloadable=true&count=24&sort_by=-likeCount&max_face_count=150000&q="+urllib.parse.quote(q)
    r=subprocess.run(["curl","-s",url],capture_output=True,text=True).stdout
    try: d=json.loads(r)
    except Exception: print("ERR",q,file=sys.stderr); continue
    rows=[]
    for m in d.get("results",[]):
      lic=(m.get("license") or {}).get("label","?")
      th=sorted(m["thumbnails"]["images"],key=lambda i:abs(i["width"]-640))
      rows.append(dict(cat=cat,q=q,uid=m["uid"],name=m["name"],faces=m["faceCount"],lic=lic,user=m["user"]["username"],likes=m["likeCount"],thumb=th[0]["url"] if th else ""))
    json.dump(rows,open(f"{OUT}/{cat}__{q.replace(' ','_')}.json","w"))
