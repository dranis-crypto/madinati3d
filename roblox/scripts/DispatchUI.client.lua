local Players=game:GetService("Players")
local RS=game:GetService("ReplicatedStorage")
local TS=game:GetService("TweenService")
local PPS=game:GetService("ProximityPromptService")
local player=Players.LocalPlayer
local pg=player:WaitForChild("PlayerGui")
local BOLD=Font.new("rbxasset://fonts/families/Arial.json",Enum.FontWeight.Bold)
local GOLD=Color3.fromRGB(226,190,110)
local NAVY,NAVY2=Color3.fromRGB(16,24,44),Color3.fromRGB(34,46,78)
local function make(class,props,parent)
	local o=Instance.new(class)
	for k,v in pairs(props) do o[k]=v end
	o.Parent=parent return o
end
local function round(o,r) make("UICorner",{CornerRadius=r or UDim.new(0,14)},o) end
local function cross(parent,size,col)
	make("Frame",{AnchorPoint=Vector2.new(0.5,0.5),Position=UDim2.fromScale(0.5,0.5),Size=UDim2.fromOffset(size,size/3),BackgroundColor3=col,BorderSizePixel=0},parent)
	make("Frame",{AnchorPoint=Vector2.new(0.5,0.5),Position=UDim2.fromScale(0.5,0.5),Size=UDim2.fromOffset(size/3,size),BackgroundColor3=col,BorderSizePixel=0},parent)
end
local function text(parent,pos,size,col,ts)
	return make("TextLabel",{Position=pos,Size=size,BackgroundTransparency=1,TextColor3=col,FontFace=BOLD,TextSize=ts,TextXAlignment=Enum.TextXAlignment.Right,TextTruncate=Enum.TextTruncate.AtEnd,Text=""},parent)
end
local gui=make("ScreenGui",{Name="Dispatch",ResetOnSpawn=false,DisplayOrder=5},pg)
local card=make("Frame",{AnchorPoint=Vector2.new(0.5,0),Position=UDim2.new(0.5,0,0,-140),Size=UDim2.new(0.94,0,0,96),BackgroundColor3=Color3.new(1,1,1),Visible=false},gui)
make("UISizeConstraint",{MaxSize=Vector2.new(430,96)},card)
round(card,UDim.new(0,18))
make("UIGradient",{Color=ColorSequence.new(NAVY,NAVY2),Rotation=25},card)
local stroke=make("UIStroke",{Color=GOLD,Thickness=2},card)
local icon=make("Frame",{AnchorPoint=Vector2.new(1,0.5),Position=UDim2.new(1,-12,0.5,0),Size=UDim2.fromOffset(58,58),BackgroundColor3=Color3.fromRGB(205,38,48)},card)
round(icon,UDim.new(1,0)) cross(icon,32,Color3.new(1,1,1))
local iconStroke=make("UIStroke",{Color=Color3.fromRGB(255,120,120),Thickness=3},icon)
local title=text(card,UDim2.new(0,12,0,8),UDim2.new(1,-94,0,28),GOLD,21)
local body=text(card,UDim2.new(0,12,0,37),UDim2.new(1,-94,0,26),Color3.new(1,1,1),16)
local dist=text(card,UDim2.new(0,12,0,65),UDim2.new(1,-94,0,22),Color3.fromRGB(150,210,255),15)
local token,target,marker=0,nil,nil
local function hide() TS:Create(card,TweenInfo.new(0.3),{Position=UDim2.new(0.5,0,0,-140)}):Play() end
local function show(t,b,col)
	title.Text=t body.Text=b stroke.Color=col or GOLD title.TextColor3=col or GOLD
	card.Visible=true
	TS:Create(card,TweenInfo.new(0.35,Enum.EasingStyle.Back),{Position=UDim2.new(0.5,0,0,8)}):Play()
end
local function clearMarker() if marker then marker:Destroy() marker=nil end end
local function makeMarker(part)
	clearMarker()
	marker=make("BillboardGui",{Adornee=part,Size=UDim2.fromOffset(90,104),AlwaysOnTop=true,StudsOffset=Vector3.new(0,5,0),ResetOnSpawn=false},pg)
	local pulse=make("Frame",{AnchorPoint=Vector2.new(0.5,0.5),Position=UDim2.new(0.5,0,0,38),Size=UDim2.fromOffset(52,52),BackgroundColor3=Color3.fromRGB(230,40,55),BackgroundTransparency=0.4},marker)
	round(pulse,UDim.new(1,0))
	TS:Create(pulse,TweenInfo.new(1,Enum.EasingStyle.Quad,Enum.EasingDirection.Out,-1),{Size=UDim2.fromOffset(78,78),BackgroundTransparency=1}):Play()
	local c=make("Frame",{AnchorPoint=Vector2.new(0.5,0.5),Position=UDim2.new(0.5,0,0,38),Size=UDim2.fromOffset(50,50),BackgroundColor3=Color3.fromRGB(210,32,46),ZIndex=2},marker)
	round(c,UDim.new(1,0)) make("UIStroke",{Color=Color3.new(1,1,1),Thickness=3},c)
	-- heartbeat line
	local pts={Vector2.new(8,26),Vector2.new(16,26),Vector2.new(21,14),Vector2.new(27,38),Vector2.new(33,20),Vector2.new(36,26),Vector2.new(42,26)}
	for i=1,#pts-1 do
		local d=pts[i+1]-pts[i] local mid=(pts[i]+pts[i+1])/2
		local l=make("Frame",{AnchorPoint=Vector2.new(0.5,0.5),Position=UDim2.fromOffset(mid.X,mid.Y),Size=UDim2.fromOffset(d.Magnitude+2,3),Rotation=math.deg(math.atan2(d.Y,d.X)),BackgroundColor3=Color3.new(1,1,1),BorderSizePixel=0,ZIndex=3},c)
		round(l,UDim.new(1,0))
	end
	local pill=make("TextLabel",{AnchorPoint=Vector2.new(0.5,0),Position=UDim2.new(0.5,0,0,78),Size=UDim2.fromOffset(70,22),BackgroundColor3=NAVY,TextColor3=Color3.new(1,1,1),FontFace=BOLD,TextSize=14,Name="D",Text=""},marker)
	round(pill,UDim.new(1,0))
end
RS:WaitForChild("Dispatch").OnClientEvent:Connect(function(d)
	token+=1 local mine=token
	if d.kind=="call" then
		target=d.target show(d.title,d.body,Color3.fromRGB(255,110,110))
		local m=d.patient
		if m then makeMarker(m:WaitForChild("Body",5)) end
	elseif d.kind=="carry" then
		target=d.target clearMarker() show(d.title,d.body,GOLD)
	elseif d.kind=="success" then
		target=nil dist.Text="" show(d.title,d.body,Color3.fromRGB(100,225,140))
		task.delay(5,function() if token==mine then hide() end end)
	else
		local ot,ob,oc=title.Text,body.Text,stroke.Color
		local had=target~=nil
		show(d.title,d.body,GOLD)
		task.delay(3,function() if token==mine then if had then show(ot,ob,oc) else hide() end end end)
	end
end)
game:GetService("RunService").RenderStepped:Connect(function()
	iconStroke.Transparency=0.5+0.5*math.sin(os.clock()*6)
	local hrp=player.Character and player.Character.PrimaryPart
	if target and hrp then
		local m=math.floor((Vector3.new(target.X,hrp.Position.Y,target.Z)-hrp.Position).Magnitude/3)
		dist.Text="المسافة: "..m.." م"
		local lbl=marker and marker:FindFirstChild('D') if lbl then lbl.Text=m.." م" end
	elseif not target then dist.Text="" end
end)
-- custom Arabic prompts
PPS.PromptShown:Connect(function(prompt)
	if prompt.Style~=Enum.ProximityPromptStyle.Custom then return end
	local b=make("BillboardGui",{Adornee=prompt.Parent,Size=UDim2.fromOffset(190,62),AlwaysOnTop=true,Active=true,ResetOnSpawn=false},pg)
	local btn=make("TextButton",{Size=UDim2.fromScale(1,1),BackgroundColor3=Color3.new(1,1,1),Text="",AutoButtonColor=false},b)
	round(btn) make("UIGradient",{Color=ColorSequence.new(NAVY,NAVY2),Rotation=90},btn)
	make("UIStroke",{Color=GOLD,Thickness=2,ApplyStrokeMode=Enum.ApplyStrokeMode.Border},btn)
	local a=text(btn,UDim2.new(0,6,0,5),UDim2.new(1,-12,0,28),Color3.new(1,1,1),20)
	local o=text(btn,UDim2.new(0,6,0,32),UDim2.new(1,-12,0,20),GOLD,14)
	a.TextXAlignment=Enum.TextXAlignment.Center o.TextXAlignment=Enum.TextXAlignment.Center
	local bar=make("Frame",{Position=UDim2.new(0,8,1,-6),Size=UDim2.new(0,0,0,3),BackgroundColor3=GOLD,BorderSizePixel=0},btn)
	local function refresh() a.Text=prompt.ActionText o.Text=prompt.ObjectText end
	refresh()
	local cons={prompt:GetPropertyChangedSignal("ActionText"):Connect(refresh)}
	btn.InputBegan:Connect(function(i) if i.UserInputType==Enum.UserInputType.Touch or i.UserInputType==Enum.UserInputType.MouseButton1 then prompt:InputHoldBegin() end end)
	btn.InputEnded:Connect(function(i) if i.UserInputType==Enum.UserInputType.Touch or i.UserInputType==Enum.UserInputType.MouseButton1 then prompt:InputHoldEnd() end end)
	table.insert(cons,prompt.PromptButtonHoldBegan:Connect(function() TS:Create(bar,TweenInfo.new(prompt.HoldDuration,Enum.EasingStyle.Linear),{Size=UDim2.new(1,-16,0,3)}):Play() end))
	table.insert(cons,prompt.PromptButtonHoldEnded:Connect(function() bar.Size=UDim2.new(0,0,0,3) end))
	prompt.PromptHidden:Wait()
	for _,x in ipairs(cons) do x:Disconnect() end
	b:Destroy()
end)
