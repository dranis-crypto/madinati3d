local player=game.Players.LocalPlayer
local speed,yaw,current=0,0,nil
game:GetService("RunService").Heartbeat:Connect(function(dt)
	local hum=player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	local seat=hum and hum.SeatPart
	if not (seat and seat:IsA("VehicleSeat")) then
		if current then current.Move.PlaneVelocity=Vector2.zero current=nil end
		return
	end
	local ch=seat.Parent.PrimaryPart
	if current~=ch then
		current=ch speed=0
		local _,y=ch.CFrame:ToOrientation() yaw=y
	end
	local t=seat.ThrottleFloat
	local target=t>=0 and t*70 or t*25
	local rate=(t==0 or t*speed<0) and 60 or 28
	speed+=math.clamp(target-speed,-rate*dt,rate*dt)
	local v=ch.AssemblyLinearVelocity
	local real=v:Dot(ch.CFrame.LookVector)
	if math.abs(speed-real)>20 then speed=real end -- hit a wall
	yaw-=seat.SteerFloat*1.7*math.clamp(speed/22,-1,1)*dt
	local rot=CFrame.Angles(0,yaw,0)
	ch.Turn.CFrame=rot
	ch.Move.PlaneVelocity=Vector2.new(rot.LookVector.X*speed,rot.LookVector.Z*speed)
end)
