import json,subprocess,sys
uids=sys.argv[1:]
out={}
for u in uids:
  d=json.loads(subprocess.run(["curl","-s","https://api.sketchfab.com/v3/models/"+u],capture_output=True,text=True).stdout or "{}")
  lic=(d.get("license") or {})
  out[u]=dict(name=d.get("name"),user=(d.get("user") or {}).get("username"),lic=lic.get("label"),slug=lic.get("slug"),dl=d.get("isDownloadable"),faces=d.get("faceCount"),verts=d.get("vertexCount"),url=d.get("viewerUrl"),tags=[t["name"] for t in d.get("tags",[])][:12],desc=(d.get("description") or "")[:300].replace("\n"," "))
  o=out[u];print(u,o["lic"],o["dl"],o["faces"],o["name"],"|",o["user"]);print("   ",o["desc"][:220])
json.dump(out,open("/home/claude/agents/assets/raw/verify.json","w"),indent=1)
