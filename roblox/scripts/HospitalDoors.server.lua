local TS=game:GetService("TweenService")
local I=workspace.Madinati.Interior
for _,m in ipairs(I:GetChildren()) do
	if m.Name=="Door" then
		local panel=m.PrimaryPart
		local closed=m:GetAttribute("Closed")
		local parts={}
		for _,p in ipairs(m:GetChildren()) do parts[p]=closed:ToObjectSpace(p.CFrame) end
		local prompt=panel.ProximityPrompt
		local hinge=CFrame.new(-3.2,0,0)
		local open,busy=false,false
		prompt.Triggered:Connect(function(player)
			if busy then return end
			busy=true open=not open
			local side=1
			local hrp=player.Character and player.Character.PrimaryPart
			if hrp and closed:PointToObjectSpace(hrp.Position).Z<0 then side=-1 end
			if open then m:SetAttribute("Side",side) end
			local target=open and closed*hinge*CFrame.Angles(0,math.rad(95*m:GetAttribute("Side")),0)*hinge:Inverse() or closed
			for p,rel in pairs(parts) do TS:Create(p,TweenInfo.new(0.45),{CFrame=target*rel}):Play() end
			prompt.ActionText=open and "أغلق الباب" or "افتح الباب"
			task.wait(0.5) busy=false
		end)
	end
end
local L,R,eL,eR=I.SlideL,I.SlideR,I.EdgeL,I.EdgeR
local base={[L]=L.CFrame,[R]=R.CFrame,[eL]=eL.CFrame,[eR]=eR.CFrame}
local isOpen=false
while task.wait(0.2) do
	local near=false
	for _,p in ipairs(game.Players:GetPlayers()) do
		local h=p.Character and p.Character.PrimaryPart
		if h and math.abs(h.Position.X)<18 and math.abs(h.Position.Z-10)<14 then near=true end
	end
	if near~=isOpen then
		isOpen=near
		for p,cf in pairs(base) do
			local dir=(p==L or p==eL) and -1 or 1
			TS:Create(p,TweenInfo.new(0.6),{CFrame=cf+Vector3.new(near and dir*14 or 0,0,0)}):Play()
		end
	end
end
