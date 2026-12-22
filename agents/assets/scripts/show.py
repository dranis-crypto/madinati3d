import json,glob,sys
ok={"CC Attribution","CC0 Public Domain"}
for f in sorted(glob.glob("/home/claude/agents/assets/raw/*.json")):
  rows=[r for r in json.load(open(f)) if r["lic"] in ok]
  print("##",f.split("/")[-1][:-5])
  for r in rows[:12]:
    print(f'  {r["likes"]:5} {r["faces"]:7} {"CC0" if "CC0" in r["lic"] else "BY "} {r["uid"]} {r["name"][:50]} | {r["user"]}')
