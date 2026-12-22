import json,glob,sys
ok={"CC Attribution","CC0 Public Domain"}
files=sys.argv[1:]
seen=set()
for f in sorted(glob.glob("/home/claude/agents/assets/raw/*__*.json")):
  if f.split('/')[-1][:-5].split('__')[1] in files: continue
  for r in json.load(open(f)): seen.add(r["uid"])
for f in sorted(glob.glob("/home/claude/agents/assets/raw/*__*.json")):
  n=f.split('/')[-1][:-5]
  if n.split('__')[1] not in files: continue
  rows=[r for r in json.load(open(f)) if r["lic"] in ok and r["uid"] not in seen][:9]
  print("##",n)
  for r in rows:
    seen.add(r["uid"])
    print(f'{r["likes"]:5} {r["faces"]:6} {"CC0" if "CC0" in r["lic"] else "BY"} {r["uid"]} {r["name"][:40]}|{r["user"][:16]}')
