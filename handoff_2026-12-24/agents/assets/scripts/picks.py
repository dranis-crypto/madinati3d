import json
P=[
("police","Urban '10 Cop Enforcer","745830362bb342128ef6509345606ffe","DanielZhabotinsky","CC BY 4.0",19580),
("police","Low rise wall to wall office building (police HQ exterior)","dcf171dca9174000a0fa8d44660253d0","aitortilla01","CC BY 4.0",2708),
("police","Office - Assets","16c1a779bb0a4055a26367741d39e059","EvanPetrov","CC BY 4.0",30368),
("police","Prison cell door","f8148fab4dc44903b9644170edf0e58c","Rivaldragon","CC BY 4.0",1544),
("police","Barrier & Traffic Cone Pack","23c4dfca76a24bf0b21894847867af2a","sabriayes","CC BY 4.0",5138),
("townhall","Palazzo Cita","c66e34d04dde428c8f26ad672716d1d3","Karpulya","CC BY 4.0",727),
("townhall","Standard Flagpole","9d36e5906d93444eacd4e1664504c29d","noobozkurt","CC0",29996),
("townhall","Animated Flag","3aa23ffa68cb4cbba1acfe983f8f4b4c","noears6","CC BY 4.0",3388),
("townhall","Waiting Room Chairs","fd6f2c8d76ef4a1a8b932516284d50b0","connorwassall","CC BY 4.0",9258),
("shops","General Supermarket - Furniture","281dfe46d8cf495c8c6a9649ba344f8c","leoskateman","CC BY 4.0",19428),
("shops","Baked goods","d1ae09e3cb8343bc8790b15928452906","rigsters","CC BY 4.0",10542),
("shops","Commercial Fridge","2174e1e4f1f24f1a95aa110ee060f473","foon.","CC BY 4.0",2949),
("shops","Wardrobe Rack","6cf5500314b34485b88e72d9a53b4855","ngdkh","CC BY 4.0",4141),
("shops","Canarian Cafe - Coffee Machine","17042d9af8c5461e98876064fd80385d","lanzaboy","CC BY 4.0",16544),
("shops","Metaretail: Mueble Caja Farmacia","d6eabe7174bd458486d5e3cba8a8852d","vmmaniac","CC BY 4.0",1224),
("gas","Gas station","eeb913b90b4344ddbd7852f82a7ef160","Elbolilloduro","CC BY 4.0",51967),
("gas","gas pump","add0f902b9164718bd0540e88bf9927e","youoyouyou","CC BY 4.0",13413),
("street","Street Asset Pack","f3eb47d02e2e4ab290e66752fa354b48","vmatthew","CC BY 4.0",37840),
("street","Various Low-Poly Street Lights","1173b0c4d9b0400bbeaafbee0e94ca59","kmb_jr","CC BY 4.0",10987),
("street","Standard Bus Stop","32cc4c5f6aa147acabdb173e2d2373fa","pukkafilms","CC BY 4.0",11616),
("street","Pedestrian Traffic Light","2f720ea69cb2407ba8598c02305ce524","ASA21","CC BY 4.0",1491),
("street","Worn street signs","e8a1cfe8e0254e4e8b9edaf96c23e259","nkilstrup","CC BY 4.0",17748),
("street","Public Bin ( Free )","f4440ba1c72f42bb887110ada7dcf3ca","ChubbyPanda","CC BY 4.0",3952),
("street","Fire Hydrant","d012d05e8bca49928a2944e043d93fb7","TraianDumbrava","CC BY 4.0",4227),
("vehicles","City Bus - rigged | RoAZ-5236","36646fcf41da498ca24a02f4b6fb1d95","grox777","CC BY 4.0",5564),
("vehicles","Shvan '92 Ambulance","2856dd3c61f940909dced9a5c0379484","DanielZhabotinsky","CC BY 4.0",25943),
("vehicles","Kiri '10 (taxi base)","7fd6e15785fa4aa9bfd6e31eb7c97ba6","DanielZhabotinsky","CC BY 4.0",13035),
("vehicles","European Delivery Van","0b2f1ad95a79419f9a092420024d329c","evan.hiltz","CC BY 4.0",21317),
("hospital","CT Scanner","cb17c5eed1cd43a2aa2787a8ec4bb612","junwei0612","CC BY 4.0",22120),
("hospital","Hospital Room","39d5f1555a26402ab1a54ffbaa8afec1","UgurYksk","CC BY 4.0",25105),
("hospital","Wheelchair","54911b7d81a44991804c87c6fc58c4df","maxencerouillet","CC BY 4.0",9518),
("hospital","Bed Curtain and Vital Signs Monitor","295ed50eeaa249e8bbeed7b305d3da71","EDIIIC","CC BY 4.0",8812),
("hospital","Ambulance Stretcher 2","9fe5c15944914774a4ff1fe1193bc0d2","s.danishshah57","CC BY 4.0",15281),
("hospital","MRI MACHINE","8f1366a4b566463992ebaa32905c52cf","jeun13","CC BY 4.0",35700),
]
json.dump([dict(category=c,name=n,uid=u,author=a,license=l,faces=f) for c,n,u,a,l,f in P],open("/home/claude/agents/assets/picks.json","w"),indent=1,ensure_ascii=False)
v=json.load(open("/home/claude/agents/assets/raw/verify.json"))
for c,n,u,a,l,f in P:
  o=v.get(u)
  if not o or o["dl"] is not True or o["faces"]!=f or o["user"]!=a or (o["lic"] not in ("CC Attribution","CC0 Public Domain")): print("CHECK",u,n,o and (o["lic"],o["dl"],o["faces"],o["user"]))
print(len(P),"picks ok")
