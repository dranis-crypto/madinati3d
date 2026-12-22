import json,sys,urllib.parse,subprocess
OUT="/home/claude/agents/assets/raw"
queries={
"police":["police car generic","police sedan","police suv","metal locker","filing cabinet","holding cell","police station interior","security checkpoint","metal detector gate","interrogation room","police building","office furniture pack"],
"townhall":["municipal building","neoclassical building","colonnade building","office building","arabic building","middle eastern building","queue barrier","stanchion","waiting room","flag pole","flag","bank interior","service counter","public building"],
"shops":["convenience store","minimarket","beverage cooler","freezer supermarket","store fridge","coffee shop","cafe","espresso machine","bar counter","mannequin","clothing rack","boutique","drugstore","pharmacy shelf","bakery","pastry display","shop interior","store counter","shopping cart","storefront"],
"gas":["gas station canopy","fuel dispenser","petrol pump","service station","gas station store","car wash"],
"street":["modern street light","led street light","street lamp modern","pedestrian traffic light","traffic signal","bus shelter","litter bin","waste bin","stop sign","road signs pack","bollard","parking meter","city props","street props"],
"vehicles":["ambulance van","ambulance realistic","taxi car","sedan car","minibus","coach bus","bus realistic","cargo van","box truck","delivery truck"],
"hospital":["gurney","ambulance stretcher","x-ray","radiology","iv stand","operating table","medical bed","hospital equipment","defibrillator","ct scan machine","mri machine","vital signs monitor","hospital props","examination table"],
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
