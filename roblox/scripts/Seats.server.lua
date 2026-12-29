for _,s in ipairs(workspace.Madinati.Interior:GetDescendants()) do
	if s:IsA("Seat") and s:FindFirstChild("ProximityPrompt") then
		local pr=s.ProximityPrompt
		pr.Triggered:Connect(function(player)
			local ch=player.Character
			local hum=ch and ch:FindFirstChildOfClass("Humanoid")
			local hrp=ch and ch.PrimaryPart
			if hum and hrp and not s.Occupant and s.CFrame:PointToObjectSpace(hrp.Position).Z<0.5 then s:Sit(hum) end
		end)
		s:GetPropertyChangedSignal("Occupant"):Connect(function() pr.Enabled=s.Occupant==nil end)
	end
end
