local Players=game:GetService("Players")
local RS=game:GetService("ReplicatedStorage")
local TS=game:GetService("TweenService")
local ev=RS.Dispatch
local root=workspace.Madinati
local zone=root.ERZone
local amb=root.Ambulance
local ch=amb.Chassis
local seat=amb.DriverSeat
local rear=ch.RearAtt.ProximityPrompt
local bed=root.ERBed
local bedPrompt=bed.ProximityPrompt
local jobs={}
local doorsOpen=false
local loaded=nil
local function setup(p)
	if p:FindFirstChild("leaderstats") then return end
	local ls=Instance.new("Folder") ls.Name="leaderstats" ls.Parent=p
	local m=Instance.new("IntValue") m.Name="دج" m.Parent=ls
end
local function info(p,title,body) ev:FireClient(p,{kind="info",title=title,body=body}) end
local function step(p,title,body,target) ev:FireClient(p,{kind="carry",title=title,body=body,target=target}) end
local function refresh()
	local text=doorsOpen and "أغلق الأبواب" or "افتح الأبواب"
	if doorsOpen then
		for _,j in pairs(jobs) do
			if j.state=="carry" then text="ضع المصاب على النقالة" end
		end
		if loaded then text="أنزل المصاب" end
	end
	rear.ActionText=text
end
local function setDoors(open)
	doorsOpen=open
	for _,d in ipairs(amb:GetChildren()) do
		if d.Name=="RearDoor" then
			local s=d:GetAttribute("Side")
			TS:Create(d.Hinge,TweenInfo.new(0.5),{C0=CFrame.new(s*3.8,5,8.25)*CFrame.Angles(0,open and s*math.rad(110) or 0,0)}):Play()
		end
	end
	refresh()
end
local function release(model)
	for _,x in ipairs(model:GetDescendants()) do
		if x:IsA("WeldConstraint") then x:Destroy() end
	end
	for _,x in ipairs(model:GetChildren()) do
		if x:IsA("BasePart") then x.Anchored=true x.Massless=true x.CanCollide=false end
	end
end
local function attach(model,to,offset)
	release(model)
	local body=model.PrimaryPart
	model:PivotTo(to.CFrame*offset)
	for _,x in ipairs(model:GetChildren()) do
		if x:IsA("BasePart") and x~=body then
			local w=Instance.new("WeldConstraint") w.Part0=body w.Part1=x w.Parent=x
		end
	end
	local w=Instance.new("WeldConstraint") w.Part0=to w.Part1=body w.Parent=body
	for _,x in ipairs(model:GetChildren()) do if x:IsA("BasePart") then x.Anchored=false end end
end
local carryOffset=CFrame.new(0,0.3,-1.7)*CFrame.Angles(0,math.pi/2,0)
local roads={}
for _,r in ipairs(root.Roads:GetChildren()) do
	if r.Name=="Road" and r.Position.Magnitude>160 and r.Position.Magnitude<650 then table.insert(roads,r) end
end
local calls={"حادث مرور: مصاب على الرصيف","حالة إغماء في الشارع","سقوط: شخص لا يستطيع الوقوف"}
local function makePatient(p)
	local r=roads[math.random(#roads)]
	local cf=r.CFrame*CFrame.new(r.Size.X/2+4,0,0)
	cf=CFrame.new(cf.X,1,cf.Z)*r.CFrame.Rotation
	local m=Instance.new("Model") m.Name="Patient_"..p.UserId
	m.ModelStreamingMode=Enum.ModelStreamingMode.Persistent
	local function part(name,size,off,col,shape)
		local x=Instance.new("Part") x.Name=name x.Anchored=true x.CanCollide=false x.Size=size x.CFrame=cf*off x.Color=col
		if shape then x.Shape=shape end x.Parent=m return x
	end
	local shirt,skin,pants=Color3.fromRGB(70,120,180),Color3.fromRGB(214,170,135),Color3.fromRGB(45,48,60)
	local body=part("Body",Vector3.new(2,0.9,2.2),CFrame.new(),shirt)
	part("Head",Vector3.new(1.2,1.2,1.2),CFrame.new(0,0.15,-1.75),skin,Enum.PartType.Ball)
	part("Hair",Vector3.new(1.25,0.7,0.8),CFrame.new(0,0.35,-2.05),Color3.fromRGB(50,35,25))
	for _,s in ipairs({-1,1}) do
		part("Leg",Vector3.new(0.85,0.75,2.6),CFrame.new(s*0.5,-0.05,2.4),pants)
		part("Shoe",Vector3.new(0.85,0.9,0.6),CFrame.new(s*0.5,0,3.95),Color3.fromRGB(25,25,28))
		part("Arm",Vector3.new(0.6,0.6,2.2),CFrame.new(s*1.3,-0.15,0.1),shirt)
	end
	m.PrimaryPart=body
	local pr=Instance.new("ProximityPrompt") pr.ActionText="احمل المصاب" pr.ObjectText="مصاب" pr.Style=Enum.ProximityPromptStyle.Custom pr.RequiresLineOfSight=false pr.MaxActivationDistance=10 pr.Parent=body
	pr.Triggered:Connect(function(who)
		local j=jobs[p]
		local hrp=who.Character and who.Character.PrimaryPart
		if who~=p or not j or j.state~="find" or not hrp then return end
		pr.Enabled=false
		j.state="carry"
		attach(m,hrp,carryOffset)
		refresh()
		step(p,"أنت تحمل المصاب","افتح الأبواب الخلفية وضعه على النقالة",ch.Position)
	end)
	m.Parent=root
	return m
end
rear.Triggered:Connect(function(p)
	local j=jobs[p]
	local hrp=p.Character and p.Character.PrimaryPart
	if not hrp or (seat.Occupant and seat.Occupant.Parent==p.Character) then return end
	if not doorsOpen then setDoors(true) return end
	if j and j.state=="carry" then
		j.state="loaded" loaded=j
		attach(j.model,ch,CFrame.new(-1,3.8,3))
		setDoors(false)
		step(p,"المصاب على النقالة","اركب وانقله إلى مدخل الطوارئ",zone.Position)
	elseif j and j.state=="loaded" then
		if (ch.Position-zone.Position).Magnitude>45 then info(p,"لست عند الطوارئ","قرّب السيارة من المربع الأحمر") return end
		j.state="bring" loaded=nil
		attach(j.model,hrp,carryOffset)
		setDoors(false)
		bedPrompt.Enabled=true
		step(p,"أدخل المصاب","خذه إلى سرير قسم الطوارئ",bed.Position)
	else
		setDoors(false)
	end
end)
seat:GetPropertyChangedSignal("Occupant"):Connect(function()
	if seat.Occupant and doorsOpen then setDoors(false) end
end)
bedPrompt.Triggered:Connect(function(p)
	local j=jobs[p]
	if not j or j.state~="bring" then return end
	bedPrompt.Enabled=false
	jobs[p]=nil
	local m=j.model
	release(m)
	m:PivotTo(CFrame.new(-56,4.1,-24.5))
	p.leaderstats["دج"].Value+=500
	ev:FireClient(p,{kind="success",title="أحسنت، المصاب في الطوارئ",body="مكافأتك: 500 دج"})
	task.delay(12,function() m:Destroy() end)
end)
root.Chief.Torso.ProximityPrompt.Triggered:Connect(function(p)
	if jobs[p] then info(p,"لديك مهمة جارية","أكملها قبل استلام نداء جديد") return end
	if next(jobs) then info(p,"سيارة الإسعاف مشغولة","انتظر حتى تنتهي المهمة الحالية") return end
	jobs[p]={state="find"}
	jobs[p].model=makePatient(p)
	ev:FireClient(p,{kind="call",title="نداء طوارئ",body=calls[math.random(#calls)],target=jobs[p].model.PrimaryPart.Position,patient=jobs[p].model})
end)
local function cancel(p)
	local j=jobs[p]
	if not j then return end
	jobs[p]=nil
	if loaded==j then loaded=nil end
	bedPrompt.Enabled=false
	if j.model then j.model:Destroy() end
	refresh()
end
local function watch(p)
	setup(p)
	p.CharacterRemoving:Connect(function()
		local j=jobs[p]
		if j and (j.state=="carry" or j.state=="bring") then cancel(p) end
	end)
end
Players.PlayerAdded:Connect(watch)
for _,p in ipairs(Players:GetPlayers()) do watch(p) end
Players.PlayerRemoving:Connect(cancel)
