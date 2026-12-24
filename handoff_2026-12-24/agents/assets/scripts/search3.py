import json,sys,urllib.parse,subprocess
OUT="/home/claude/agents/assets/raw"
Q={"police":["modern police car","police car realistic","police station exterior","police van"],
"vehicles":["generic sedan","modern taxi","generic car","modern van","ambulance modern","hatchback","minivan","electric bus"],
"gas":["modern gas pump","gas station modern","fuel station"],
"townhall":["flagpole realistic","metal flagpole","modern building facade","government office","embassy","ministry building"],
"shops":["supermarket fridge","pharmacy interior","supermarket interior","grocery shelf empty","clothes store interior","cafe counter","bakery shop"],
"street":["modern street lamp","street lamp pbr","bus stop modern","modern bench","road sign"],
"hospital":["hospital bed modern","medical monitor","ultrasound machine","x ray machine","patient trolley"]}
for cat,qs in Q.items():
  for q in qs:
    url="https://api.sketchfab.com/v3/search?type=models&downloadable=true&count=24&sort_by=-likeCount&max_face_count=150000&q="+urllib.parse.quote(q)
    d=json.loads(subprocess.run(["curl","-s",url],capture_output=True,text=True).stdout or "{}")
    rows=[]
    for m in d.get("results",[]):
      th=sorted(m["thumbnails"]["images"],key=lambda i:abs(i["width"]-640))
      rows.append(dict(cat=cat,q=q,uid=m["uid"],name=m["name"],faces=m["faceCount"],lic=(m.get("license") or {}).get("label","?"),user=m["user"]["username"],likes=m["likeCount"],thumb=th[0]["url"] if th else ""))
    json.dump(rows,open(f"{OUT}/{cat}__{q.replace(' ','_')}.json","w"))
    print(q.replace(' ','_'))
