local Players=game:GetService("Players")
local RS=game:GetService("ReplicatedStorage")
local ev=RS.Dispatch
local root=workspace.Madinati
local zone=root.ERZone
local amb=root.Ambulance
local jobs={}
local function setup(p)
	if p:FindFirstChild("leaderstats") then return end
	local ls=Instance.new("Folder") ls.Name="leaderstats" ls.Parent=p
	local m=Instance.new("IntValue") m.Name="دج" m.Parent=ls
end
Players.PlayerAdded:Connect(setup)
for _,p in ipairs(Players:GetPlayers()) do setup(p) end
local function info(p,title,body) ev:FireClient(p,{kind="info",title=title,body=body}) end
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
		part("Leg",Vector3.new(0.85,0.75,2.6),CFrame.new(s*0.5,-0.05,2.4)*CFrame.Angles(0,s*0.08,0),pants)
		part("Shoe",Vector3.new(0.85,0.9,0.6),CFrame.new(s*0.6,0,3.95),Color3.fromRGB(25,25,28))
		part("Arm",Vector3.new(0.6,0.6,2.2),CFrame.new(s*1.45,-0.15,0.2)*CFrame.Angles(0,-s*0.25,0),shirt)
	end
	m.PrimaryPart=body
	local pr=Instance.new("ProximityPrompt") pr.ActionText="احمل المصاب" pr.ObjectText="مصاب" pr.HoldDuration=1.5 pr.Style=Enum.ProximityPromptStyle.Custom pr.RequiresLineOfSight=false pr.MaxActivationDistance=12 pr.Parent=body
	pr.Triggered:Connect(function(who)
		if who~=p then return end
		if (amb.PrimaryPart.Position-body.Position).Magnitude>45 then info(p,"سيارة الإسعاف بعيدة","قرّب السيارة من المصاب أولاً") return end
		m:Destroy() jobs[p].state="carry"
		ev:FireClient(p,{kind="carry",title="المصاب على متن السيارة",body="انقله إلى مدخل الطوارئ (المربع الأحمر)",target=zone.Position})
	end)
	m.Parent=root
	return m
end
root.Chief.Torso.ProximityPrompt.Triggered:Connect(function(p)
	if jobs[p] then info(p,"لديك مهمة جارية","أكملها قبل استلام نداء جديد") return end
	jobs[p]={state="find"}
	jobs[p].model=makePatient(p)
	ev:FireClient(p,{kind="call",title="نداء طوارئ",body=calls[math.random(#calls)],target=jobs[p].model.PrimaryPart.Position,patient=jobs[p].model})
end)
Players.PlayerRemoving:Connect(function(p)
	if jobs[p] and jobs[p].model then jobs[p].model:Destroy() end
	jobs[p]=nil
end)
while task.wait(0.5) do
	for p,j in pairs(jobs) do
		local rel=zone.CFrame:PointToObjectSpace(amb.PrimaryPart.Position)
		local seat=amb.DriverSeat
		if j.state=="carry" and seat.Occupant and seat.Occupant.Parent==p.Character and math.abs(rel.X)<14 and math.abs(rel.Z)<12 then
			jobs[p]=nil
			p.leaderstats["دج"].Value+=500
			ev:FireClient(p,{kind="success",title="أحسنت، تم تسليم المصاب",body="مكافأتك: 500 دج"})
		end
	end
end
