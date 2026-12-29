local car=script.Parent
local seat=car.DriverSeat
local prompt=seat.ProximityPrompt
prompt.Triggered:Connect(function(player)
	local hum=player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if hum and not seat.Occupant then seat:Sit(hum) end
end)
seat:GetPropertyChangedSignal("Occupant"):Connect(function()
	prompt.Enabled=seat.Occupant==nil
	local pl=seat.Occupant and game.Players:GetPlayerFromCharacter(seat.Occupant.Parent)
	if car.PrimaryPart:CanSetNetworkOwnership() then car.PrimaryPart:SetNetworkOwner(pl) end
end)

local beacons={}
for _,d in ipairs(car:GetChildren()) do if d.Name=="Beacon" then table.insert(beacons,d) end end
task.spawn(function()
	local step=0
	while task.wait(0.18) do
		step+=1
		for _,b in ipairs(beacons) do
			local on=not seat.Occupant or (math.floor(step/2)%2)+1==b:GetAttribute("G")
			b.Material=on and Enum.Material.Neon or Enum.Material.SmoothPlastic
		end
	end
end)
