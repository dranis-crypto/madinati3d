extends Node3D
## Character bench: same movement code as Madinati3D main.gd (copied), two animation back-ends:
##   --mode=old  : the game's current set_model() AnimationTree + FootPlacer + car code (replica, for "before" renders)
##   --mode=new  : CharacterRig (this package)
## Scripted scenarios (--scen=loco|stairs|jump|sit|car|look) drive a virtual stick; record with
##   godot --write-movie out.avi --fixed-fps 30 -- --mode=new --scen=loco
## Extra: --char=res://chars/m12.glb  --lib=res://lib/anims_m.res  --cam=side|chase|car|face

const WALK_SPEED := 1.5
const SPRINT_SPEED := 5.8
const ANIM_WALK := 1.5
const ANIM_RUN := 5.84
const STEP := 0.38
const SEAT := Vector3(0.37, -0.03, -0.12)
const DOOR := Vector3(1.08, 0.0, -0.12)
const PEDAL := Vector3(0.0, 0.40, 0.62)
const DOOR_T := 0.4

var mode := "new"
var scen := "loco"
var cam_mode := ""
var player: CharacterBody3D
var model: Node3D                 # old: the glb instance / new: the CharacterRig
var rig: CharacterRig
var cam: Camera3D
var t := 0.0
var frame := 0
var input := Vector2.ZERO          # stick, like main.gd joy_vec (y < 0 = forward of the camera)
var want_sprint := false
var yaw := PI                      # camera yaw (fixed in the bench): forward = -Z ... see fwd below
var jump_delay := 0.0
var car: Node3D
var car_door: Node3D
var sit_points := {}
var timeline: Array = []
var events_done := {}
var log_lines := []
# old back-end
var tree: AnimationTree
var anim: AnimationPlayer
var feet_old
var drop_f := 0.0
var in_car := false
var car_state := ""
var car_t := 0.0

func _ready() -> void:
	var char_path := "res://chars/m12.glb"; var lib_path := "res://lib/anims_m.res"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--mode="): mode = a.substr(7)
		if a.begins_with("--scen="): scen = a.substr(7)
		if a.begins_with("--char="): char_path = a.substr(7)
		if a.begins_with("--lib="): lib_path = a.substr(6)
		if a.begins_with("--cam="): cam_mode = a.substr(6)
	if mode == "old": char_path = "res://models/rb_12.glb"
	Bench.environment(self, 80.0)
	stage()
	player = CharacterBody3D.new(); player.position = Vector3(0, 0.05, 0)
	var cs := CollisionShape3D.new(); var cap := CapsuleShape3D.new(); cap.radius = 0.3; cap.height = 1.8
	cs.shape = cap; cs.position.y = 0.9; player.add_child(cs); add_child(player)
	player.floor_max_angle = deg_to_rad(52); player.floor_snap_length = 0.45; player.floor_constant_speed = true
	player.floor_stop_on_slope = true; player.max_slides = 6
	if mode == "old": old_set_model(char_path)
	elif mode == "ext":
		rig = CharacterRig.new(); player.add_child(rig); rig.setup(char_path, lib_path); model = rig
	else:
		rig = CharacterRig.new(); player.add_child(rig); rig.setup(char_path, lib_path); model = rig
	cam = Camera3D.new(); cam.fov = 50; add_child(cam); cam.current = true
	build_timeline()

# ------------------------------------------------------------------ stage: stairs, ramp, seats, the Logan
func stage() -> void:
	var stone := StandardMaterial3D.new(); stone.albedo_color = Color(0.62, 0.6, 0.56); stone.roughness = 0.85
	for k in 9:                                       # 9 steps of 17 x 32 cm (main.gd test_area)
		var h := 0.17 * (k + 1)
		_box(Vector3(5.0, h, 0.32), Vector3(-12.0, h / 2, -6.0 - 0.32 * k - 0.16), stone)
	_box(Vector3(5.0, 1.53, 6.0), Vector3(-12.0, 0.765, -6.0 - 2.88 - 3.0), stone)
	var ramp := _box(Vector3(4.0, 0.2, 4.6), Vector3(-18.0, 0.76 - 0.1, -8.1), stone); ramp.rotation.x = atan2(1.53, 4.2)
	(ramp.get_meta("body") as Node3D).rotation.x = ramp.rotation.x
	var wood := StandardMaterial3D.new(); wood.albedo_color = Color(0.42, 0.3, 0.2); wood.roughness = 0.6
	var fabric := StandardMaterial3D.new(); fabric.albedo_color = Color(0.25, 0.32, 0.4); fabric.roughness = 0.95
	# chair (seat 0.45), bench (0.45), sofa (0.40, deep): seats face +Z
	for s in [["chair", Vector3(6, 0, 4), 0.45, 0.45, wood, 0.20], ["bench", Vector3(9, 0, 4), 0.45, 1.6, wood, 0.20], ["sofa", Vector3(12.5, 0, 4), 0.40, 1.9, fabric, 0.28]]:
		var p: Vector3 = s[1]; var sh: float = s[2]; var w: float = s[3]; var d := 0.5 if s[0] != "sofa" else 0.75
		_box(Vector3(w, sh, d), p + Vector3(0, sh / 2, -d / 2), s[4])
		_box(Vector3(w, 0.5 if s[0] != "bench" else 0.35, 0.08), p + Vector3(0, sh + 0.25, -d + 0.04), s[4])
		var sp := SitPoint.new(); sp.seat_height = sh; sp.seat_depth = s[5]; sp.kind = s[0]; sp.position = p; add_child(sp)
		sit_points[s[0]] = sp
	# the Logan (static) + door
	car = Node3D.new(); car.position = Vector3(4.0, 0, -8.0); add_child(car)
	var m: Node3D = (load("res://models/car_logan.glb") as PackedScene).instantiate(); car.add_child(m)
	for mi in m.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var mat := mesh.surface_get_material(i) as BaseMaterial3D
			if mat == null: continue
			mat = mat.duplicate(); var n := mat.resource_name.to_lower()
			if n.begins_with("windowmask"): mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mat.cull_mode = BaseMaterial3D.CULL_DISABLED
			elif n.begins_with("textlogos") or n.begins_with("taillightbump") or n.begins_with("headlights"): mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; mat.alpha_scissor_threshold = 0.4
			else: mat.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
			(mi as MeshInstance3D).set_surface_override_material(i, mat)
	car_door = m.find_child("Door_FL", true, false) as Node3D
	var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(1.66, 0.95, 4.2)
	cs.shape = bx; cs.position = Vector3(0, 0.82, 0); sb.add_child(cs); car.add_child(sb)

func _box(size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = size; mi.mesh = bm; mi.material_override = mat; mi.position = pos; add_child(mi)
	var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = size; cs.shape = bs; sb.add_child(cs); sb.position = pos; add_child(sb)
	mi.set_meta("body", sb)
	return mi

func set_door(a: float) -> void:
	if car_door: car_door.rotation.y = deg_to_rad(-68.0) * clamp(a, 0.0, 1.0)

# ------------------------------------------------------------------ scenarios: [time, key, value]
func build_timeline() -> void:
	match scen:
		"loco":      # idle, walk, sprint, run-stop, walk + curve, stop, turn in place, walk back
			player.position = Vector3(-4, 0.05, 6)
			timeline = [[1.5, "stick", Vector2(0, -1)], [4.0, "sprint", true], [7.0, "stick", Vector2.ZERO], [7.0, "sprint", false],
				[9.0, "stick", Vector2(0, -1)], [10.5, "stick", Vector2(0.7, -0.7)], [12.0, "stick", Vector2(1, 0)], [13.0, "stick", Vector2.ZERO],
				[14.5, "stick", Vector2(-0.35, 0)], [15.0, "stick", Vector2.ZERO], [16.0, "stick", Vector2(-1, 0)], [18.0, "stick", Vector2.ZERO], [19.5, "end", 0]]
			yaw = PI / 2      # camera looking -X ... forward = -X
		"stairs":
			player.position = Vector3(-12, 0.05, -2.5)
			timeline = [[0.8, "stick", Vector2(0, -1)], [6.5, "stick", Vector2.ZERO], [7.5, "stick", Vector2(0, 1)], [12.0, "stick", Vector2.ZERO], [13.0, "end", 0]]
			yaw = 0.0
		"jump":
			player.position = Vector3(-4, 0.05, 6)
			timeline = [[1.0, "jump", 0], [3.2, "stick", Vector2(0, -1)], [3.2, "sprint", true], [5.0, "jump", 0], [7.2, "stick", Vector2.ZERO], [7.2, "sprint", false], [9.5, "end", 0]]
			yaw = PI / 2
		"sit":
			player.position = Vector3(6, 0.05, 6.2); model.rotation.y = PI
			timeline = [[0.6, "sit", "chair"], [10.0, "stand", 0], [13.0, "stick", Vector2(1, 0)], [15.6, "stick", Vector2.ZERO], [16.0, "sit", "sofa"], [25.0, "stand", 0], [29.0, "end", 0]]
			yaw = 0.0
		"car":
			player.position = Vector3(7.2, 0.05, -6.0)
			timeline = [[0.8, "car_in", 0], [12.0, "car_out", 0], [22.0, "end", 0]]
			yaw = 0.0
		"look":      # close-ups: idle (materials, hands, blink)
			player.position = Vector3(0, 0.05, 0); model.rotation.y = 0
			timeline = [[6.0, "end", 0]]

func _physics_process(dt: float) -> void:
	t += dt; frame += 1
	if "--trace" in OS.get_cmdline_user_args() and frame % 15 == 0 and rig:
		var cl := car.global_transform.affine_inverse() * model.global_position
		print("T %.1f st=%s body=%s rig=%s car_local=%s yaw=%.0f door=%.0f" % [t, CharacterRig.S.keys()[rig.state], player.global_position.snapped(Vector3.ONE * 0.01), model.global_position.snapped(Vector3.ONE * 0.01), cl.snapped(Vector3.ONE * 0.01), rad_to_deg(model.global_rotation.y), rad_to_deg(car_door.rotation.y)])
	for i in timeline.size():
		var e: Array = timeline[i]
		if t >= float(e[0]) and not events_done.has(i):
			events_done[i] = true; event(e[1], e[2])
	if in_car:
		old_drive(dt); return
	if rig and rig.is_busy():                                  # NEW: sitting / car sequence / driving -> the rig owns the body
		rig.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt); return
	move(dt)

var _car_seq := false
func event(k: String, v) -> void:
	match k:
		"stick": input = v
		"sprint": want_sprint = v
		"jump":
			if player.is_on_floor() and jump_delay <= 0.0:
				if mode == "old":
					jump_delay = 0.06
					if tree: tree.set("parameters/jump/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
				else:
					var d := rig.request_jump()
					if d >= 0.0: jump_delay = d
		"sit":
			if mode == "new": rig.sit(sit_points[v])
		"stand":
			if mode == "new": rig.stand()
		"car_in" when mode == "ext":
			in_car = true; car_state = "in"; car_t = 0.0; player.collision_layer = 0; player.collision_mask = 0; player.velocity = Vector3.ZERO
			rig.ext_begin()
		"car_out" when mode == "ext":
			car_state = "out"; car_t = 0.0; rig.ext_begin()
		"car_in":
			_car_seq = true; player.velocity = Vector3.ZERO
			if mode == "old": player.collision_layer = 0; player.collision_mask = 0; in_car = true; car_state = "in"; car_t = 0.0; old_set_ik(false)
			else: rig.enter_car(car, car_door, SEAT, DOOR, set_door)
		"car_out":
			if mode == "old": car_state = "out"; car_t = 0.0; old_set_ik(false)
			else:
				rig.exit_car(car, car_door, SEAT, DOOR, set_door)
				rig.car_exited.connect(func(p: Vector3, y: float) -> void:
					_car_seq = false; player.global_position = p + Vector3(0, 0.05, 0); rig.transform = Transform3D(Basis(Vector3.UP, y), Vector3.ZERO), CONNECT_ONE_SHOT)
		"end":
			get_tree().quit()

# ------------------------------------------------------------------ movement (copy of main.gd _physics_process, rig hooks marked NEW)
func move(dt: float) -> void:
	var fwd := -Vector3(sin(yaw), 0, cos(yaw))
	var right := Vector3(cos(yaw), 0, -sin(yaw))
	var dir := right * input.x + fwd * -input.y
	var amt: float = clamp(input.length(), 0.0, 1.0)
	var target_speed: float = (SPRINT_SPEED if want_sprint and amt > 0.3 else WALK_SPEED)
	var v := player.velocity
	var hv := Vector2(v.x, v.z)
	var tv := Vector2(dir.x, dir.z).normalized() * target_speed if amt > 0.08 else Vector2.ZERO
	var spd := hv.length(); var tspd := tv.length()
	if rig: rig.pre_move(dir * amt, spd, player.is_on_floor())                             # NEW: turn-in-place decision first
	var rig_ctrl := rig != null and rig.has_control()                                     # NEW
	if rig_ctrl:                                                                            # NEW: animation drives the body
		var cv := rig.control_velocity(); hv = Vector2(cv.x, cv.z)
	elif tspd > 0.01:
		var cur := atan2(hv.x, hv.y) if spd > 0.3 else atan2(tv.x, tv.y)
		var d := wrapf(atan2(tv.x, tv.y) - cur, -PI, PI)
		if abs(d) > 2.5 and spd > 3.0: spd *= 0.7
		cur += clamp(d, -13.0 * dt, 13.0 * dt)
		var acc := 8.0 if mode == "old" or tspd > 2.0 else 4.0                               # NEW: walk accel 4 m/s2 (matches the step-off)
		spd = move_toward(spd, tspd, (acc if tspd > spd else 10.0) * dt)
		hv = Vector2(sin(cur), cos(cur)) * spd
	else:
		hv = hv.move_toward(Vector2.ZERO, (16.0 if mode == "old" else 6.0) * dt)            # NEW: 6 m/s2 walk stop (0.25 s)
	v.x = hv.x; v.z = hv.y
	if jump_delay > 0.0:
		jump_delay -= dt
		if jump_delay <= 0.0 and player.is_on_floor(): v.y = 4.8; player.floor_snap_length = 0.0
	if player.is_on_floor() and v.y <= 0.0:
		v.y = 0.0; player.floor_snap_length = 0.45
	else:
		v.y -= 20.0 * dt
	if player.is_on_floor() and amt > 0.08 and not rig_ctrl:
		step_up(Vector3(tv.x, 0, tv.y).normalized() * 0.12)
	player.velocity = v; player.move_and_slide()
	var hs := hv.length()
	if hs > 0.15 and not rig_ctrl:
		var want := atan2(hv.x, hv.y)
		var turn_ok := rig == null or rig.state != CharacterRig.S.TURN
		if turn_ok: model.rotation.y = lerp_angle(model.rotation.y, want, 1.0 - exp(-(20.0 if mode == "old" else 10.0) * dt))
	if rig:                                                                                  # NEW
		var real := Vector2(player.velocity.x, player.velocity.z) if player.is_on_floor() else hv
		rig.locomotion(real, dir * amt, player.is_on_floor(), dt)
	if tree:
		tree.set("parameters/move/blend_position", min(hs, ANIM_RUN))
		var sc := 1.0
		if hs < ANIM_WALK: sc = max(0.65, hs / ANIM_WALK) if hs > 0.15 else 1.0
		elif hs > ANIM_RUN: sc = hs / ANIM_RUN
		tree.set("parameters/ts/scale", sc)

func step_up(motion: Vector3) -> void:
	var tr := player.global_transform
	if not player.test_move(tr, motion): return
	var up := Vector3(0, STEP, 0)
	if player.test_move(tr, up): return
	var t_up := tr.translated(up)
	if player.test_move(t_up, motion): return
	var col := KinematicCollision3D.new()
	if player.test_move(t_up.translated(motion), -up, col):
		if col.get_normal().y > 0.7:
			var h := STEP - col.get_travel().length()
			if h > 0.02:
				player.global_position.y += h + 0.005
				model.position.y -= h + 0.005

func _process(dt: float) -> void:
	# hip drop (main.gd _process): old = FootPlacer offsets, new = rig.hip_drop()
	if not in_car and not _car_seq and player.is_on_floor() and (rig == null or not rig.is_busy()):
		var drop: float = rig.hip_drop() if rig else (clamp(min(feet_old.offs["l"], feet_old.offs["r"]), -0.22, 0.0) if feet_old else 0.0)
		drop_f = lerp(drop_f, drop, 1.0 - exp(-6.0 * dt))
		model.position.y = lerp(model.position.y, drop_f, 1.0 - exp(-8.0 * dt))
	elif not in_car and not _car_seq and (rig == null or not rig.is_busy()):
		model.position.y = lerp(model.position.y, 0.0, 1.0 - exp(-12.0 * dt))
	_camera(dt)

func _camera(dt: float) -> void:
	var c := cam_mode
	if c == "": c = {"loco": "side", "jump": "side", "stairs": "side", "sit": "q3", "car": "car", "look": "face"}[scen]
	var tgt := model.global_position + Vector3(0, 0.95, 0)
	match c:
		"side":
			var want := tgt + Vector3(0, 0.25, 5.2) if scen != "stairs" else tgt + Vector3(5.5, 0.5, 0)
			cam.global_position = cam.global_position.lerp(want, 1.0 - exp(-6.0 * dt)) if frame > 2 else want
			cam.look_at(tgt)
		"q3":
			var cx: float = clamp(model.global_position.x, 6.0, 12.5)
			var want_q := Vector3(cx + 1.6, 1.45, 7.6)
			cam.global_position = cam.global_position.lerp(want_q, 1.0 - exp(-3.0 * dt)) if frame > 2 else want_q
			cam.look_at(Vector3(cx, 0.75, 4.2))
		"car":
			cam.global_position = car.global_transform * Vector3(4.2, 1.55, 1.2); cam.look_at(car.global_transform * Vector3(0.6, 0.8, -0.2))
		"wheel":
			cam.fov = 38; cam.global_position = car.global_transform * Vector3(1.25, 1.2, 0.05); cam.look_at(car.global_transform * Vector3(0.37, 0.85, 0.15))
		"face":
			cam.fov = 28; cam.global_position = model.global_position + model.global_basis * Vector3(0.35, 1.65, 1.5); cam.look_at(model.global_position + Vector3(0, 1.45, 0))

# ================================================================== OLD back-end: replica of main.gd set_model / FootPlacer / car_state
func old_set_model(path: String) -> void:
	model = (load(path) as PackedScene).instantiate(); player.add_child(model)
	old_dress(model)
	var aps := model.find_children("*", "AnimationPlayer", true, false)
	anim = aps[0]
	for n in ["walk", "run", "idle"]:
		if anim.has_animation(n): anim.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	var bs := AnimationNodeBlendSpace1D.new(); bs.min_space = 0.0; bs.max_space = ANIM_RUN; bs.sync = true
	for pr in [["idle", 0.0], ["walk", ANIM_WALK], ["run", ANIM_RUN]]:
		var an := AnimationNodeAnimation.new(); an.animation = pr[0]; bs.add_blend_point(an, pr[1])
	var bt := AnimationNodeBlendTree.new()
	bt.add_node("move", bs); var ts := AnimationNodeTimeScale.new(); bt.add_node("ts", ts)
	bt.connect_node("ts", 0, "move")
	anim.get_animation("jump").loop_mode = Animation.LOOP_NONE
	var jn := AnimationNodeAnimation.new(); jn.animation = "jump"; bt.add_node("jumpanim", jn)
	var os := AnimationNodeOneShot.new(); os.fadein_time = 0.08; os.fadeout_time = 0.18; bt.add_node("jump", os)
	bt.connect_node("jump", 0, "ts"); bt.connect_node("jump", 1, "jumpanim"); bt.connect_node("output", 0, "jump")
	tree = AnimationTree.new(); anim.get_parent().add_child(tree)
	tree.anim_player = tree.get_path_to(anim); tree.tree_root = bt; tree.active = true
	var sk: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	feet_old = OldFootPlacer.new(); feet_old.main = self; sk.add_child(feet_old)
	var ik := TwoBoneIK3D.new(); sk.add_child(ik); ik.set_setting_count(2)
	var i := 0
	for s in ["l", "r"]:
		var tg := Marker3D.new(); add_child(tg); feet_old.targets[s] = tg
		var pole := Marker3D.new(); model.add_child(pole); pole.position = Vector3(0.12 if s == "l" else -0.12, 0.5, 1.2)
		ik.set_root_bone_name(i, "thigh_" + s); ik.set_middle_bone_name(i, "calf_" + s); ik.set_end_bone_name(i, "foot_" + s)
		ik.set_target_node(i, ik.get_path_to(tg)); ik.set_pole_node(i, ik.get_path_to(pole))
		i += 1

func old_dress(root: Node) -> void:
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var om := mesh.surface_get_material(i)
			if not (om is StandardMaterial3D): continue
			var n := om.resource_name
			var m := (om as StandardMaterial3D).duplicate() as StandardMaterial3D
			if n.contains("eyebrow") or n.contains("eyelash") or n.contains("short02") or n.contains("opacity"):
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m.alpha_scissor_threshold = 0.35
				m.cull_mode = BaseMaterial3D.CULL_DISABLED
			else:
				m.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
			if n.ends_with("_head"): m.rim_enabled = true; m.rim = 0.15; m.rim_tint = 0.5
			mi.set_surface_override_material(i, m)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON

func old_set_ik(on: bool) -> void:
	for n in model.find_children("*", "SkeletonModifier3D", true, false): (n as SkeletonModifier3D).active = on

func old_car_pose(local: Vector3) -> void:
	model.global_transform = car.global_transform * Transform3D(Basis(), local)

func old_drive(dt: float) -> void:
	if mode == "ext": ext_drive_flow(dt); return
	if car_state != "":
		car_t += dt
		var dur: float = anim.get_animation("sit_in" if car_state == "in" else "sit_out").length
		player.global_position = car.global_position + Vector3(0, 3, 0)
		var tin := car_t - DOOR_T
		if car_state == "in":
			set_door(min(car_t / DOOR_T, 1.0) if tin < dur else 1.0 - (tin - dur) / DOOR_T)
			if tin >= 0.0 and anim.current_animation != "sit_in" and tin < dur:
				tree.active = false; anim.play("sit_in")
			old_car_pose(DOOR.lerp(SEAT, smoothstep(0.0, 1.0, clamp(tin / (dur * 0.8), 0.0, 1.0))))
			if tin >= dur + DOOR_T:
				set_door(0.0); car_state = ""
				anim.get_animation("drive").loop_mode = Animation.LOOP_LINEAR; anim.play("drive")
				old_set_ik(true)
		else:
			set_door(min(car_t / DOOR_T, 1.0) if tin < dur else 1.0 - (tin - dur) / DOOR_T)
			if tin >= 0.0 and anim.current_animation != "sit_out" and tin < dur: anim.play("sit_out")
			old_car_pose(SEAT.lerp(DOOR, smoothstep(0.0, 1.0, clamp((tin - dur * 0.2) / (dur * 0.8), 0.0, 1.0))))
			if tin >= dur + DOOR_T:
				set_door(0.0); in_car = false; _car_seq = false
				player.global_position = car.global_transform * DOOR + Vector3(0, 0.15, 0)
				player.collision_layer = 1; player.collision_mask = 1
				model.transform = Transform3D(Basis(Vector3.UP, atan2(car.global_basis.z.x, car.global_basis.z.z)), Vector3.ZERO)
				old_set_ik(true); tree.active = true
		return
	player.global_position = car.global_position + Vector3(0, 3, 0)
	old_car_pose(SEAT)

## patched main.gd drive() car part, verbatim logic (rig instead of AnimationPlayer)
func ext_drive_flow(dt: float) -> void:
	rig.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt)
	if car_state != "":
		car_t += dt
		var dur: float = rig.clip_length("sit_in" if car_state == "in" else "sit_out")
		player.global_position = car.global_position + Vector3(0, 3, 0)
		var tin := car_t - DOOR_T
		if car_state == "in":
			set_door(min(car_t / DOOR_T, 1.0) if tin < dur else 1.0 - (tin - dur) / DOOR_T)
			if tin >= 0.0 and rig.ext_clip != "sit_in" and tin < dur:
				rig.ext_play("sit_in")
			old_car_pose(DOOR.lerp(SEAT, smoothstep(0.0, 1.0, clamp(tin / (dur * 0.8), 0.0, 1.0))))
			if tin >= dur + DOOR_T:
				set_door(0.0); car_state = ""
				rig.ext_drive(car, SEAT)
		else:
			set_door(min(car_t / DOOR_T, 1.0) if tin < dur else 1.0 - (tin - dur) / DOOR_T)
			if tin >= 0.0 and rig.ext_clip != "sit_out" and tin < dur: rig.ext_play("sit_out")
			old_car_pose(SEAT.lerp(DOOR, smoothstep(0.0, 1.0, clamp((tin - dur * 0.2) / (dur * 0.8), 0.0, 1.0))))
			if tin >= dur + DOOR_T:
				set_door(0.0); in_car = false; car_state = ""
				player.global_position = car.global_transform * DOOR + Vector3(0, 0.15, 0)
				player.velocity = Vector3.ZERO; player.collision_layer = 1; player.collision_mask = 1
				rig.ext_end()
				model.transform = Transform3D(Basis(Vector3.UP, atan2(car.global_basis.z.x, car.global_basis.z.z)), Vector3.ZERO)
		return
	player.global_position = car.global_position + Vector3(0, 3, 0)
	old_car_pose(SEAT)

class OldFootPlacer extends SkeletonModifier3D:
	var main
	var targets := {}
	var offs := {"l": 0.0, "r": 0.0}
	var gs := {}
	func _process_modification() -> void:
		var sk := get_skeleton()
		if sk == null or main == null or main.player == null: return
		if main.in_car and main.car:
			for s2 in ["l", "r"]:
				(targets[s2] as Node3D).global_position = main.car.global_transform * (main.SEAT + main.PEDAL + Vector3(0.14 if s2 == "l" else -0.14, 0, 0))
			return
		var space := sk.get_world_3d().direct_space_state
		var base_y: float = main.model.global_position.y
		for s in ["l", "r"]:
			var bi := sk.find_bone("foot_" + s)
			if bi < 0: continue
			var p: Vector3 = sk.global_transform * sk.get_bone_global_pose(bi).origin
			var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.6, 0), p - Vector3(0, 0.9, 0))
			q.exclude = [main.player.get_rid()]
			var hit := space.intersect_ray(q)
			var h: float = p.y - base_y
			var g_raw: float = hit.position.y if hit else main.player.global_position.y
			if not gs.has(s) or abs(g_raw - gs[s]) > 0.6: gs[s] = g_raw
			gs[s] = lerp(float(gs[s]), g_raw, 0.25)
			var ground: float = gs[s]
			offs[s] = ground - main.player.global_position.y
			var tg: Node3D = targets[s]
			tg.global_position = Vector3(p.x, max(p.y, ground + h) if hit else p.y, p.z)
