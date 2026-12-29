local Players=game:GetService("Players")
local root=workspace.Madinati
local zone=root.ERZone
local amb=root.Ambulance
local jobs={}
Players.PlayerAdded:Connect(function(p)
	local ls=Instance.new("Folder") ls.Name="leaderstats" ls.Parent=p
	local m=Instance.new("IntValue") m.Name="المال" m.Parent=ls
end)
local function say(p,text)
	local pg=p:FindFirstChildOfClass("PlayerGui") if not pg then return end
	local g=pg:FindFirstChild("JobGui")
	if not g then
		g=Instance.new("ScreenGui") g.Name="JobGui" g.ResetOnSpawn=false g.Parent=pg
		local l=Instance.new("TextLabel") l.Name="L" l.AnchorPoint=Vector2.new(0.5,0) l.Position=UDim2.fromScale(0.5,0.12)
		l.Size=UDim2.fromScale(0.6,0.08) l.BackgroundColor3=Color3.fromRGB(20,24,32) l.BackgroundTransparency=0.25
		l.TextColor3=Color3.new(1,1,1) l.TextScaled=true l.Font=Enum.Font.GothamBold l.Parent=g
		Instance.new("UICorner",l)
	end
	g.L.Text=text
end
local function mark(part,text)
	local b=Instance.new("BillboardGui") b.Size=UDim2.fromOffset(120,34) b.AlwaysOnTop=true b.StudsOffset=Vector3.new(0,5,0) b.Parent=part
	local l=Instance.new("TextLabel") l.Size=UDim2.fromScale(1,1) l.BackgroundColor3=Color3.fromRGB(200,35,40) l.TextColor3=Color3.new(1,1,1)
	l.TextScaled=true l.Font=Enum.Font.GothamBold l.Text=text l.Parent=b
end
local roads={}
for _,r in ipairs(root.Roads:GetChildren()) do
	if r.Name=="Road" and r.Position.Magnitude>160 and r.Position.Magnitude<650 then table.insert(roads,r) end
end
local function makePatient(p)
	local r=roads[math.random(#roads)]
	local cf=r.CFrame*CFrame.new(r.Size.X/2+4,0.6,0)
	local m=Instance.new("Model") m.Name="Patient_"..p.UserId
	local function part(size,off,col)
		local x=Instance.new("Part") x.Anchored=true x.CanCollide=false x.Size=size x.CFrame=cf*off x.Color=col x.Parent=m return x
	end
	local body=part(Vector3.new(2,1,2),CFrame.new(),Color3.fromRGB(60,110,180))
	part(Vector3.new(1.6,0.8,2),CFrame.new(0,0,2),Color3.fromRGB(40,40,50))
	part(Vector3.new(1.2,1,1.2),CFrame.new(0,0,-1.7),Color3.fromRGB(215,170,135))
	mark(body,"مصاب")
	local pr=Instance.new("ProximityPrompt") pr.ActionText="احمل المصاب" pr.ObjectText="مصاب" pr.HoldDuration=1.5 pr.RequiresLineOfSight=false pr.MaxActivationDistance=12 pr.Parent=body
	pr.Triggered:Connect(function(who)
		if who~=p then return end
		if (amb.PrimaryPart.Position-body.Position).Magnitude>45 then say(p,"قرّب سيارة الإسعاف من المصاب") return end
		m:Destroy() jobs[p].state="carry"
		say(p,"رجّع المصاب للمستشفى: المربع الأحمر")
	end)
	m.Parent=root
	return m
end
root.Chief.Torso.ProximityPrompt.Triggered:Connect(function(p)
	if jobs[p] then say(p,"عندك مهمة، كمّلها أول") return end
	jobs[p]={state="find"}
	jobs[p].model=makePatient(p)
	say(p,"كاين مصاب! روح ليه بسيارة الإسعاف")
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
			p.leaderstats["المال"].Value+=500
			say(p,"أحسنت! وصل المصاب — ربحت 500")
		end
	end
end
