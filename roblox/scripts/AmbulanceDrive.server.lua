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
