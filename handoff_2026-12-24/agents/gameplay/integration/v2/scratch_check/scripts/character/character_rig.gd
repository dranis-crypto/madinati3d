class_name CharacterRig
extends Node3D
## Player/NPC character: Rocketbox avatar + shared AnimationLibrary + AnimationTree + procedural layers.
## Drop-in for Madinati3D main.gd: this node REPLACES the old `model` node (child of the CharacterBody3D, rotated to face
## the walking direction). main.gd keeps input, physics and the camera; it calls:
##   setup(avatar_glb, library_res)                       once
##   locomotion(h_velocity, wish_dir, on_floor, dt)       every physics frame after move_and_slide()
##   has_control() / control_velocity()                   while true, use control_velocity() as the horizontal velocity
##   request_jump() -> take-off delay (s)                 when the jump button is pressed (-1 = refused)
##   sit(point) / stand()                                 SitPoint API
##   enter_car(car, door, seat, door_spot, set_door) / exit_car(...)   Logan door sequence (signals car_entered / car_exited)
## Animation sources: Microsoft Rocketbox (MIT), CMU Graphics Lab mocap (jumps), Quaternius UAL (CC0: drive, interact).

signal car_entered
signal car_exited(stand_position: Vector3, facing_yaw: float)
signal sat_down
signal stood_up

const ROOT_TRACK := "Rig/Skeleton3D:root"
const LOCO := ["walk_slow", "walk", "walk_fast", "jog", "run", "sprint"]
const IDLE_VARS := ["idle", "idle_look", "idle_scratch", "idle_shift", "idle_wait"]
const SIT_VARS := ["sit_idle", "sit_look", "sit_idle_neutral"]
const HIP_ABOVE_SEAT := 0.10      # hip joint above the seat surface when seated (Rocketbox male/female ~0.10 m)

enum S { GROUND, STOP, TURN, JUMP_START, AIR, LAND, SEQ, SIT, DRIVE, EXT }
## clip aliases used by main.gd's (old) car flow
const ALIAS := {"sit_in": "sit_enter_ual", "sit_out": "sit_exit_ual"}

## tuning (all in one place; values from the clips' measured speeds unless noted)
@export var stop_from_speed := 2.2          # stopping faster than this plays run_stop (root motion), slower = blend
@export var turn_threshold_deg := 100.0     # standing + stick pushed this far behind -> turn-in-place clip
@export var turn_time_scale := 1.7          # Rocketbox turns are calm (2.3 s); played faster for gameplay
@export var jump_time_scale := 1.25         # crouch of the CMU jump played a bit faster (take-off after ~0.29 s)
@export var lean_max_deg := 9.0             # body lean into turns at sprint speed
@export var idle_variation_after := Vector2(7.0, 14.0)

var model: Node3D
var sk: Skeleton3D
var ap: AnimationPlayer
var tree: AnimationTree
var meta := {}
var state := S.GROUND
var feet: FootGrounder
var lean: BodyLean
var face: FaceLife
var hands: HandReach

var _bt: AnimationNodeBlendTree
var _state_tr: AnimationNodeTransition
var _loco: Array = []               # [{name, speed, length, phase0}]
var _phase := 0.0
var _move := 0.0                    # 0 idle .. 1 moving (blend)
var _speed := 0.0
var _yaw_rate := 0.0
var _last_yaw := 0.0
var _act_slot := 0
var _act_t := 0.0
var _act_len := 0.0
var _act_scale := 1.0
var _idle_t := 0.0
var _idle_next := 9.0
var _idle_var_t := -1.0
var _air_t := 0.0
var _air_run := false             # airborne from a run: keep the stride (gait phase slowed) instead of the standing-jump pose
var _rm_vel := Vector3.ZERO
var _rng := RandomNumberGenerator.new()
var _seq: Array = []                # car / sit sequence steps
var _seq_i := 0
var _seq_t := 0.0
var _seq_ctx := {}
var sit_point: SitPoint = null

# ------------------------------------------------------------------ setup
func setup(avatar_path: String, library_path: String) -> void:
	model = (load(avatar_path) as PackedScene).instantiate()
	add_child(model)
	CharacterLook.apply(model)
	sk = model.find_children("*", "Skeleton3D", true, false)[0]
	ap = AnimationPlayer.new(); model.add_child(ap); ap.root_node = ap.get_path_to(model)
	var lib: AnimationLibrary = load(library_path)
	ap.add_animation_library("", lib)
	meta = lib.get_meta("clips", {})
	_rng.seed = hash(avatar_path)
	_build_tree()
	feet = FootGrounder.new(); feet.rig = self; sk.add_child(feet); feet.build()
	lean = BodyLean.new(); sk.add_child(lean)
	hands = HandReach.new(); hands.rig = self; sk.add_child(hands); hands.build()
	face = FaceLife.new(); sk.add_child(face); face.setup_bones(sk)
	_last_yaw = global_rotation.y

func _clip_len(n: String) -> float:
	return ap.get_animation(n).length if ap.has_animation(n) else 0.0

func _build_tree() -> void:
	_bt = AnimationNodeBlendTree.new()
	# locomotion: one gait phase drives every loop (seeked each frame) -> feet stay in step across blends
	var prev := ""
	for n in LOCO:
		if not ap.has_animation(n): continue
		var m: Dictionary = meta.get(n, {})
		var i := _loco.size()
		_loco.append({"name": n, "speed": float(m.get("speed", 1.0)), "length": _clip_len(n), "phase0": float(m.get("phase0", 0.0))})
		var an := AnimationNodeAnimation.new(); an.animation = n
		_bt.add_node("L%d" % i, an); _bt.add_node("LS%d" % i, AnimationNodeTimeSeek.new()); _bt.connect_node("LS%d" % i, 0, "L%d" % i)
		if i == 0: prev = "LS0"
		else:
			_bt.add_node("LB%d" % i, AnimationNodeBlend2.new()); _bt.connect_node("LB%d" % i, 0, prev); _bt.connect_node("LB%d" % i, 1, "LS%d" % i)
			prev = "LB%d" % i
	# idle + variations
	var itr := AnimationNodeTransition.new(); itr.xfade_time = 0.7
	var base := "idle_neutral" if ap.has_animation("idle_neutral") else "idle"
	var ivars := [base] + IDLE_VARS.filter(func(x): return ap.has_animation(x) and x != base)
	for i in ivars.size():
		itr.add_input(ivars[i]); var an := AnimationNodeAnimation.new(); an.animation = ivars[i]; _bt.add_node("IV%d" % i, an)
	_bt.add_node("idle_tr", itr)
	for i in ivars.size(): _bt.connect_node("idle_tr", i, "IV%d" % i)
	_bt.add_node("ground", AnimationNodeBlend2.new()); _bt.connect_node("ground", 0, "idle_tr"); _bt.connect_node("ground", 1, prev)
	# two one-shot slots (consecutive one-shots cross-fade into each other)
	for s in 2:
		var an := AnimationNodeAnimation.new(); an.animation = "idle"; _bt.add_node("A%d" % s, an)
		_bt.add_node("AS%d" % s, AnimationNodeTimeSeek.new()); _bt.connect_node("AS%d" % s, 0, "A%d" % s)
		_bt.add_node("AT%d" % s, AnimationNodeTimeScale.new()); _bt.connect_node("AT%d" % s, 0, "AS%d" % s)
	var air := AnimationNodeAnimation.new(); air.animation = "jump_air" if ap.has_animation("jump_air") else "idle"; _bt.add_node("air", air)
	var str_ := AnimationNodeTransition.new(); str_.xfade_time = 0.8
	var svars := SIT_VARS.filter(func(x): return ap.has_animation(x))
	for i in svars.size():
		str_.add_input(svars[i]); var an := AnimationNodeAnimation.new(); an.animation = svars[i]; _bt.add_node("SV%d" % i, an)
	_bt.add_node("sit_tr", str_)
	for i in svars.size(): _bt.connect_node("sit_tr", i, "SV%d" % i)
	var dr := AnimationNodeAnimation.new(); dr.animation = "drive" if ap.has_animation("drive") else "idle"; _bt.add_node("drive", dr)
	_state_tr = AnimationNodeTransition.new(); _state_tr.xfade_time = 0.2
	for n in ["ground", "act0", "act1", "air", "sit", "drive"]: _state_tr.add_input(n)
	_bt.add_node("state", _state_tr)
	_bt.connect_node("state", 0, "ground"); _bt.connect_node("state", 1, "AT0"); _bt.connect_node("state", 2, "AT1")
	_bt.connect_node("state", 3, "air"); _bt.connect_node("state", 4, "sit_tr"); _bt.connect_node("state", 5, "drive")
	_bt.connect_node("output", 0, "state")
	tree = AnimationTree.new(); model.add_child(tree)
	tree.root_node = tree.get_path_to(model)
	tree.anim_player = tree.get_path_to(ap)
	tree.tree_root = _bt
	tree.root_motion_track = NodePath(ROOT_TRACK)
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS
	tree.active = true
	# a new AnimationNodeTransition has no current state (outputs the bind pose) until the first request
	tree.set("parameters/state/transition_request", "ground")
	tree.set("parameters/idle_tr/transition_request", base)
	if svars.size() > 0: tree.set("parameters/sit_tr/transition_request", svars[0])

func _go(input: String, xfade: float) -> void:
	_state_tr.xfade_time = xfade
	tree.set("parameters/state/transition_request", input)

## Play a one-shot clip in the free act slot. Root motion of the clip is exposed through control_velocity().
func play_act(clip: String, xfade := 0.2, time_scale := 1.0, from := 0.0) -> void:
	_act_slot = 1 - _act_slot
	var an := _bt.get_node("A%d" % _act_slot) as AnimationNodeAnimation
	an.animation = clip
	tree.set("parameters/AS%d/seek_request" % _act_slot, from)
	tree.set("parameters/AT%d/scale" % _act_slot, time_scale)
	_act_t = from; _act_len = _clip_len(clip); _act_scale = time_scale
	_go("act%d" % _act_slot, xfade)

func act_done(margin := 0.0) -> bool:
	return _act_t >= _act_len - margin

# ------------------------------------------------------------------ per-frame API used by main.gd
## True while an animation (stop, turn, sit, car sequence) moves the character: main.gd must then use control_velocity()
## for the horizontal velocity and must not rotate the model itself.
func has_control() -> bool:
	return state in [S.STOP, S.TURN, S.SEQ, S.SIT, S.DRIVE, S.EXT]

## True while the rig owns the body completely (sitting, car sequence, driving): main.gd skips its movement code,
## gravity and the hip-drop smoothing. The rig moves the CharacterBody3D itself (collisions off) and restores it after.
func is_busy() -> bool:
	return state in [S.SEQ, S.SIT, S.DRIVE, S.EXT]

# ------------------------------------------------------------------ external control (main.gd's own car enter/exit flow)
## Name of the clip last started with ext_play() ("" if none).
var ext_clip := ""

## main.gd takes over placement (car_pose) and timing; the rig only plays what it is told. Foot/pedal IK off.
func ext_begin() -> void:
	state = S.EXT; ext_clip = ""
	feet.enabled = false; feet.pedals = false; feet.pedal_weight = 0.0
	hands.wheel = false; hands.weight_l = 0.0; hands.weight_r = 0.0

## Play a one-shot (aliases: "sit_in", "sit_out") in place; root motion is ignored in EXT.
func ext_play(clip: String, xfade := 0.15) -> void:
	ext_clip = clip
	play_act(ALIAS.get(clip, clip), xfade)

## Length of a clip (aliases allowed), 0.8 s if missing.
func clip_length(clip: String) -> float:
	var n: String = ALIAS.get(clip, clip)
	return _clip_len(n) if ap.has_animation(n) else 0.8

## Seated driving pose in the given car: drive loop + hands on the wheel (IK) + feet on the pedals (IK).
## seat = car-local seat point (main.gd SEAT). The rig keeps itself on the seat every locomotion() call.
func ext_drive(car: Node3D, seat: Vector3) -> void:
	_seq_ctx = {"car": car, "seat": seat}
	state = S.DRIVE; ext_clip = ""
	_go("drive", 0.35)
	hands.wheel = true; feet.pedals = true; feet.pedal_weight = 1.0

## Back to normal control (after main.gd placed the body outside the car).
func ext_end() -> void:
	hands.wheel = false; hands.weight_l = 0.0; hands.weight_r = 0.0
	feet.pedals = false; feet.pedal_weight = 0.0; feet.enabled = true
	_seq_ctx.clear(); ext_clip = ""
	position = Vector3.ZERO
	state = S.GROUND; _go("ground", 0.25)

func _body() -> CharacterBody3D:
	return get_parent() as CharacterBody3D

func _in_car_seq() -> bool:
	return _seq_ctx.has("car")

## world placement used by the sequences: in a car the rig itself is placed (main parks the capsule), otherwise the body moves
func _get_world() -> Transform3D:
	if _in_car_seq() or _body() == null: return global_transform
	var b := _body()
	return Transform3D(Basis(Vector3.UP, global_rotation.y), b.global_position)

func _set_world(xf: Transform3D) -> void:
	if _in_car_seq() or _body() == null: global_transform = xf; return
	var b := _body()
	b.global_position = Vector3(xf.origin.x, b.global_position.y, xf.origin.z)
	global_rotation = Vector3(0, xf.basis.get_euler().y, 0)
	position.x = 0.0; position.z = 0.0

func _lock_body(on: bool) -> void:
	var b := _body()
	if b == null: return
	if on:
		if not has_meta("col"): set_meta("col", [b.collision_layer, b.collision_mask])
		b.collision_layer = 0; b.collision_mask = 0; b.velocity = Vector3.ZERO
	elif has_meta("col"):
		var c: Array = get_meta("col"); b.collision_layer = c[0]; b.collision_mask = c[1]; remove_meta("col")

func control_velocity() -> Vector3:
	return _rm_vel

## Call BEFORE computing the velocity (start of the walking code): lets the rig start a turn-in-place clip when the
## character stands still and the stick points behind him, so the body does not spin on the spot.
## cur_speed = current horizontal speed (m/s).
func pre_move(wish: Vector3, cur_speed: float, on_floor: bool) -> void:
	if state != S.GROUND or not on_floor or cur_speed > 0.25 or _move > 0.3 or wish.length() < 0.05: return
	var yaw := global_rotation.y
	var facing := Vector3(sin(yaw), 0, cos(yaw))
	var ang := rad_to_deg(facing.signed_angle_to(wish.normalized(), Vector3.UP))
	if abs(ang) > turn_threshold_deg: _start_turn(ang)

## Call after move_and_slide(). hv = actual horizontal velocity (x, z) in m/s, wish = desired move direction (world, y = 0,
## length 0..1 from the stick), on_floor = player.is_on_floor().
func locomotion(hv: Vector2, wish: Vector3, on_floor: bool, dt: float) -> void:
	if tree == null: return
	var spd := hv.length()
	_speed = lerp(_speed, spd, 1.0 - exp(-14.0 * dt))
	var yaw := global_rotation.y
	_yaw_rate = lerp(_yaw_rate, wrapf(yaw - _last_yaw, -PI, PI) / max(dt, 1e-4), 1.0 - exp(-8.0 * dt)); _last_yaw = yaw
	_act_t += dt * _act_scale
	_root_motion(dt)
	match state:
		S.GROUND:
			if not on_floor:
				_air_t += dt
				if _air_t > 0.22:                                         # walked/ran off a ledge
					state = S.AIR; _air_run = _speed > 2.0
					if not _air_run: _go("air", 0.3)
			else:
				_air_t = 0.0
		S.STOP:
			if wish.length() > 0.3 and _act_t > 0.25: state = S.GROUND
			elif act_done(0.15): state = S.GROUND
		S.TURN:
			if act_done(0.2) or abs(_seq_ctx.get("turn_left", 0.0)) < deg_to_rad(8.0): state = S.GROUND
		S.JUMP_START:
			if not on_floor and _act_t > 0.05: state = S.AIR; _air_t = 0.0; _go("air", 0.12)
			elif act_done(0.0) and on_floor: state = S.GROUND; _go("ground", 0.2)  # jump refused by physics: back to ground
		S.AIR:
			if _air_run: _gait(max(spd, 2.0), dt, 0.3)
			if not on_floor: _air_t += dt
			if on_floor and _air_t > 0.08:                               # (the take-off frame itself is still on the floor)
				_air_t = 0.0
				if _air_run and spd > 1.8: state = S.GROUND; _air_run = false       # running landing: the stride just continues
				else:
					_air_run = false; state = S.LAND
					play_act("jump_land", 0.06, 1.0 if spd < 1.0 else 1.35, 0.0 if spd < 1.0 else 0.12)
		S.LAND:
			if (spd > 0.6 and _act_t > 0.18) or act_done(0.12): state = S.GROUND
			if not on_floor: state = S.AIR; _go("air", 0.15)
		S.SEQ:
			_seq_step(dt)
		S.SIT:
			_sit_idle(dt)
		S.EXT:
			pass
		S.DRIVE:
			var car: Node3D = _seq_ctx.get("car")
			if car: global_transform = car.global_transform * Transform3D(Basis(), _seq_ctx["seat"])
	if state == S.GROUND:
		_ground(spd, wish, dt)
	if lean:
		var k: float = clamp(_speed / 5.8, 0.0, 1.0)
		var want: float = clamp(-_yaw_rate * _speed * 0.045, -1.0, 1.0) * deg_to_rad(lean_max_deg) * (0.4 + 0.6 * k) if state == S.GROUND else 0.0
		lean.roll = lerp(lean.roll, want, 1.0 - exp(-6.0 * dt))
	if feet: feet.enabled = state in [S.GROUND, S.STOP, S.TURN, S.LAND] and on_floor

func _ground(spd: float, wish: Vector3, dt: float) -> void:
	if _state_tr.xfade_time >= 0.0 and tree.get("parameters/state/current_state") != "ground": _go("ground", 0.25)
	# stopping from a run -> run_stop with root motion
	if _move > 0.8 and _speed > stop_from_speed and wish.length() < 0.1 and ap.has_animation("run_stop"):
		state = S.STOP; play_act("run_stop", 0.15); return
	var target_move := 1.0 if spd > 0.12 else 0.0
	_move = move_toward(_move, target_move, dt / (0.18 if target_move > _move else 0.3))
	tree.set("parameters/ground/blend_amount", _move)
	_gait(spd, dt, 1.0)
	_idle_vars(dt)

## gait: weights between neighbouring loops + one shared phase (rate_mul < 1 slows the stride, e.g. in the air)
func _gait(spd: float, dt: float, rate_mul: float) -> void:
	if _loco.is_empty(): return
	var s: float = max(spd, 0.05)
	var i := 0
	while i < _loco.size() - 1 and s > float(_loco[i + 1]["speed"]): i += 1
	var a: Dictionary = _loco[i]; var b: Dictionary = _loco[min(i + 1, _loco.size() - 1)]
	var t: float = 0.0 if a == b else clamp((s - float(a["speed"])) / (float(b["speed"]) - float(a["speed"])), 0.0, 1.0)
	for j in range(1, _loco.size()):
		var w := 0.0
		if j <= i: w = 1.0
		elif j == i + 1: w = t
		tree.set("parameters/LB%d/blend_amount" % j, w)
	var cyc: float = lerp(float(a["length"]), float(b["length"]), t)
	var v_blend: float = lerp(float(a["speed"]), float(b["speed"]), t)
	var rate: float = clamp(s / max(v_blend, 0.05), 0.45, 1.6)              # outside the clip speeds: play faster / slower
	if _move < 0.05 and spd > 0.12: _phase = 0.55                            # first step: right foot pushes off
	_phase = fposmod(_phase + dt / cyc * rate * rate_mul, 1.0)
	for j in _loco.size():
		var L: Dictionary = _loco[j]
		tree.set("parameters/LS%d/seek_request" % j, fposmod(_phase + float(L["phase0"]), 1.0) * float(L["length"]))

func _idle_vars(dt: float) -> void:
	if _move < 0.02:
		_idle_t += dt
		if _idle_var_t >= 0.0:
			_idle_var_t -= dt
			if _idle_var_t < 0.0: tree.set("parameters/idle_tr/transition_request", "idle_neutral" if ap.has_animation("idle_neutral") else "idle")
		elif _idle_t > _idle_next:
			var itr := _bt.get_node("idle_tr") as AnimationNodeTransition
			var k := _rng.randi_range(1, itr.get_input_count() - 1)
			var nm := itr.get_input_name(k)
			tree.set("parameters/idle_tr/transition_request", nm)
			_idle_var_t = min(_clip_len(nm) - 0.8, 9.0); _idle_t = 0.0
			_idle_next = _rng.randf_range(idle_variation_after.x, idle_variation_after.y)
	else:
		_idle_t = 0.0
		if _idle_var_t >= 0.0:
			_idle_var_t = -1.0; tree.set("parameters/idle_tr/transition_request", "idle_neutral" if ap.has_animation("idle_neutral") else "idle")

func _start_turn(ang: float) -> void:
	var big: bool = abs(ang) > 135.0
	var clip := ("turn_l" if ang > 0 else "turn_r") + ("180" if big else "90")
	if not ap.has_animation(clip): return
	state = S.TURN; _seq_ctx["turn_left"] = deg_to_rad(ang)
	play_act(clip, 0.2, turn_time_scale)

func _root_motion(dt: float) -> void:
	var p := tree.get_root_motion_position()
	var q := tree.get_root_motion_rotation()
	if state in [S.STOP, S.TURN, S.SEQ, S.SIT]:
		var ry := q.get_euler().y
		rotate_y(ry)
		if _seq_ctx.has("turn_left"): _seq_ctx["turn_left"] = float(_seq_ctx["turn_left"]) - ry
		_rm_vel = global_basis * p / max(dt, 1e-4)
		_rm_vel.y = 0.0
		if state in [S.SEQ, S.SIT]:
			var d := _rm_vel * dt
			if _in_car_seq() or _body() == null: global_position += d
			else: _body().global_position += d
			_rm_vel = Vector3.ZERO
	else:
		_rm_vel = Vector3.ZERO

## Jump button. Returns the delay before main.gd should apply the take-off velocity (or -1 if not possible now).
func request_jump() -> float:
	if state != S.GROUND and state != S.LAND: return -1.0
	if not ap.has_animation("jump_start"): return 0.06
	if _speed > 2.0:                                         # running jump: no crouch, take off from the stride
		state = S.AIR; _air_run = true; _air_t = 0.0; _go("ground", 0.1)
		return 0.06
	state = S.JUMP_START
	var moving := _speed > 1.0
	var from := 0.16 if moving else 0.0                       # running jump: skip most of the crouch
	play_act("jump_start", 0.1, jump_time_scale * (1.4 if moving else 1.0), from)
	return max(0.04, (_act_len - from) / _act_scale - 0.03)

# ------------------------------------------------------------------ sitting
## Walks to the stand spot in front of the seat (up to max_walk metres, else refused), turns his back to the seat,
## sits with the sit_down mocap (root motion) and matches the seat height. main.gd shows a "sit" button within ~2 m.
func sit(point: SitPoint, max_walk := 5.0) -> bool:
	if point == null or not point.is_free() or state != S.GROUND: return false
	if Vector2(point.global_position.x - global_position.x, point.global_position.z - global_position.z).length() > max_walk: return false
	sit_point = point; point.occupant = self
	var back: float = float(meta.get("sit_down", {}).get("root_dist", 0.46))
	var face_yaw := point.global_rotation.y
	var stand := point.global_position + point.global_basis.z * (back - point.seat_depth + 0.20)
	_seq_ctx = {"from": _get_world(), "stand": stand, "yaw": face_yaw, "dh": point.seat_height - clip_seat_height()}
	_lock_body(true)
	var approach := stand + point.global_basis.z * 0.35                       # walk up to just in front of the stand spot
	_seq = [
		_walk_step(func() -> Transform3D: return Transform3D(Basis(Vector3.UP, face_yaw + PI), Vector3(approach.x, global_position.y, approach.z)), 1.1),
		{"d": 0.0, "start": func() -> void: _seq_ctx["from"] = _get_world()},
		{"d": 0.55, "fn": func(t: float) -> void:                          # turn round onto the stand spot (back to the seat)
			var f: Transform3D = _seq_ctx["from"]
			var tgt := Transform3D(Basis(Vector3.UP, float(_seq_ctx["yaw"])), Vector3(_seq_ctx["stand"].x, f.origin.y, _seq_ctx["stand"].z))
			_set_world(f.interpolate_with(tgt, smoothstep(0.0, 1.0, t)))},
		{"d": _clip_len("sit_down"), "start": func() -> void: play_act("sit_down", 0.3); _seq_ctx["y0"] = position.y, "fn": func(t: float) -> void:
			# seat height: offset the body gradually while he lowers (from 35% to 85% of the clip)
			position.y = float(_seq_ctx["y0"]) + float(_seq_ctx["dh"]) * smoothstep(0.35, 0.85, t)},
		{"d": 0.0, "start": func() -> void:
			state = S.SIT; _go("sit", 0.5); tree.set("parameters/sit_tr/transition_request", "sit_idle"); sat_down.emit()},
	]
	_start_seq()
	return true

## Seat surface height implied by this library's sit_down clip (male 0.49 m, female 0.51 m), measured at pack time.
func clip_seat_height() -> float:
	return float(meta.get("sit_down", {}).get("pelvis_end_h", 0.59)) - HIP_ABOVE_SEAT

func stand() -> void:
	if state != S.SIT: return
	_seq_ctx["y0"] = position.y
	var dh := float(_seq_ctx.get("dh", 0.0))
	_seq = [
		{"d": _clip_len("stand_up"), "start": func() -> void: play_act("stand_up", 0.4), "fn": func(t: float) -> void:
			position.y = float(_seq_ctx["y0"]) - dh * smoothstep(0.1, 0.6, t)},
		{"d": 0.0, "start": func() -> void:
			if sit_point: sit_point.occupant = null
			sit_point = null; state = S.GROUND; _go("ground", 0.4); position.y = 0.0; _lock_body(false); stood_up.emit()},
	]
	_start_seq()

func _sit_idle(dt: float) -> void:
	_idle_t += dt
	if _idle_t > _idle_next * 1.5:
		var k := _rng.randi_range(0, SIT_VARS.size() - 1)
		if ap.has_animation(SIT_VARS[k]): tree.set("parameters/sit_tr/transition_request", SIT_VARS[k])
		_idle_t = 0.0

# ------------------------------------------------------------------ car (Dacia Logan, left-hand drive, door on +X)
## car: the car body (Node3D); door: its Door_FL node; seat / door_spot: car-local points (main.gd SEAT / DOOR);
## set_door: Callable(amount 0..1) that rotates the door. Physics/collision of the player are main.gd's job (off while inside).
func enter_car(car: Node3D, door: Node3D, seat: Vector3, door_spot: Vector3, set_door: Callable) -> void:
	_seq_ctx = {"car": car, "door": door, "seat": seat, "spot": door_spot, "set_door": set_door, "from": global_transform}
	var outside := door_spot + Vector3(0.52, 0, 0.18)                       # stand clear of the swinging door, facing the car
	var gap := door_spot + Vector3(0.05, 0, 0.0)                            # in the door opening, back to the seat
	feet.enabled = false
	_lock_body(true)
	_seq = [
		{"d": 0.0, "start": func() -> void: state = S.SEQ},
		_walk_step(func() -> Transform3D: return car.global_transform * Transform3D(Basis(Vector3.UP, -PI / 2), outside)),
		{"d": 1.05, "start": func() -> void: play_act("interact", 0.25, 1.0, 0.35); hands.reach("r", func() -> Vector3: return _handle(false), 0.0), "fn": func(t: float) -> void:
			hands.weight_r = smoothstep(0.0, 0.3, t) * (1.0 - smoothstep(0.75, 1.0, t))
			set_door.call(smoothstep(0.25, 0.9, t))},
		_walk_step(func() -> Transform3D: return car.global_transform * Transform3D(Basis(Vector3.UP, PI / 2), gap), 0.9, true),
		{"d": _clip_len("sit_down") * 0.92, "start": func() -> void: play_act("sit_down", 0.3, 1.25); _seq_ctx["s0"] = global_transform, "fn": func(t: float) -> void:
			# root motion carries him back toward the seat; finish the last part (and the height) by blending to the seat line
			var s0: Transform3D = _seq_ctx["s0"]
			var seat_line := car.global_transform * Transform3D(Basis(Vector3.UP, PI / 2), Vector3(seat.x + 0.06, s0.origin.y - car.global_position.y, seat.z))
			global_transform.origin.x = lerp(global_transform.origin.x, seat_line.origin.x, smoothstep(0.45, 1.0, t) * 0.25)
			global_transform.origin.z = lerp(global_transform.origin.z, seat_line.origin.z, smoothstep(0.45, 1.0, t) * 0.25)},
		{"d": 0.85, "start": func() -> void: _go("drive", 0.8); _seq_ctx["s1"] = global_transform; feet.pedals = true, "fn": func(t: float) -> void:
			var s1: Transform3D = _seq_ctx["s1"]
			var fin := car.global_transform * Transform3D(Basis(), seat)          # swing the legs in, face forward
			global_transform = s1.interpolate_with(fin, smoothstep(0.0, 1.0, t))
			feet.pedal_weight = smoothstep(0.3, 1.0, t)},
		{"d": 0.7, "start": func() -> void: hands.reach("l", func() -> Vector3: return _handle(true), 0.0), "fn": func(t: float) -> void:
			global_transform = car.global_transform * Transform3D(Basis(), seat)
			hands.weight_l = smoothstep(0.0, 0.35, t) * (1.0 - smoothstep(0.8, 1.0, t))
			set_door.call(1.0 - smoothstep(0.3, 0.95, t))},
		{"d": 0.0, "start": func() -> void:
			state = S.DRIVE; set_door.call(0.0); hands.wheel = true; car_entered.emit()},
	]
	_start_seq()

func exit_car(car: Node3D, door: Node3D, seat: Vector3, door_spot: Vector3, set_door: Callable) -> void:
	_seq_ctx = {"car": car, "door": door, "seat": seat, "spot": door_spot, "set_door": set_door}
	hands.wheel = false
	_seq = [
		{"d": 0.0, "start": func() -> void: state = S.SEQ},
		{"d": 0.6, "start": func() -> void: hands.reach("l", func() -> Vector3: return _handle(true), 0.0), "fn": func(t: float) -> void:
			global_transform = car.global_transform * Transform3D(Basis(), seat)
			hands.weight_l = smoothstep(0.0, 0.4, t) * (1.0 - smoothstep(0.75, 1.0, t))
			set_door.call(smoothstep(0.25, 1.0, t))},
		{"d": 0.8, "start": func() -> void: play_act("sit_idle", 0.7); _seq_ctx["s1"] = global_transform, "fn": func(t: float) -> void:
			var s1: Transform3D = _seq_ctx["s1"]
			var out := car.global_transform * Transform3D(Basis(Vector3.UP, PI / 2), Vector3(seat.x + 0.30, seat.y, seat.z))
			global_transform = s1.interpolate_with(out, smoothstep(0.0, 1.0, t))
			feet.pedal_weight = 1.0 - smoothstep(0.0, 0.5, t)},
		{"d": _clip_len("stand_up") * 0.8, "start": func() -> void: feet.pedals = false; play_act("stand_up", 0.35, 1.25)},
		{"d": 0.0, "start": func() -> void: _seq_ctx["stood"] = global_transform},
		_walk_step(func() -> Transform3D: return car.global_transform * Transform3D(Basis(Vector3.UP, -PI / 2), door_spot + Vector3(0.62, 0, 0.30)), 0.8),
		{"d": 0.9, "start": func() -> void: play_act("interact", 0.25, 1.1, 0.4); hands.reach("r", func() -> Vector3: return _handle(false), 0.0), "fn": func(t: float) -> void:
			hands.weight_r = smoothstep(0.0, 0.3, t) * (1.0 - smoothstep(0.7, 1.0, t))
			set_door.call(1.0 - smoothstep(0.2, 0.85, t))},
		{"d": 0.0, "start": func() -> void:
			set_door.call(0.0); state = S.GROUND; _go("ground", 0.3); feet.enabled = true
			var y := global_rotation.y; var p := global_position
			_seq_ctx.erase("car"); _lock_body(false)
			car_exited.emit(p, y)},
	]
	_start_seq()

## A short walk to a target transform (walk clip, gait-synced, body moved along a straight line at the clip speed).
func _walk_step(target: Callable, speed := 1.0, backwards := false) -> Dictionary:
	return {"d": -1.0, "start": func() -> void:
		var tg: Transform3D = target.call()
		var w0 := _get_world()
		_seq_ctx["w0"] = w0; _seq_ctx["w1"] = tg
		var dist := Vector2(tg.origin.x - w0.origin.x, tg.origin.z - w0.origin.z).length()
		_seq_ctx["wd"] = max(0.35, dist / speed); _seq_ctx["wspeed"] = 0.0 if dist < 0.05 else speed
		_go("ground", 0.25),
		"fn": func(t: float) -> void:
			var w0: Transform3D = _seq_ctx["w0"]; var w1: Transform3D = _seq_ctx["w1"]
			var k := smoothstep(0.0, 1.0, t)
			var o := w0.origin.lerp(w1.origin, k)
			var dir := Vector2(w1.origin.x - w0.origin.x, w1.origin.z - w0.origin.z)
			var walk_yaw := atan2(dir.x, dir.y) if dir.length() > 0.2 and not backwards else w0.basis.get_euler().y
			var yaw := lerp_angle(lerp_angle(w0.basis.get_euler().y, walk_yaw, smoothstep(0.0, 0.3, t)), w1.basis.get_euler().y, smoothstep(0.6, 1.0, t))
			_set_world(Transform3D(Basis(Vector3.UP, yaw), Vector3(o.x, _get_world().origin.y, o.z)))
			var v: float = float(_seq_ctx["wspeed"]) * 4.0 * t * (1.0 - t) * 1.5        # bell-shaped speed for the gait blend
			_ground(v if not backwards else v * 0.6, Vector3.ZERO, get_physics_process_delta_time())}

func _handle(inner: bool) -> Vector3:
	var door: Node3D = _seq_ctx["door"]
	var mi := door as MeshInstance3D
	var bb := mi.get_aabb() if mi else AABB(Vector3(-0.05, -0.3, -1.0), Vector3(0.1, 0.6, 1.0))
	var local := Vector3(bb.position.x + (0.0 if inner else bb.size.x), 0.12, bb.position.z + (0.38 if inner else 0.14))
	return door.global_transform * local

func _start_seq() -> void:
	_seq_i = -1; _seq_t = 0.0
	state = S.SEQ                                  # (sequences only advance in SEQ; the last step sets SIT / GROUND / DRIVE)
	_next_step()

func _next_step() -> void:
	_seq_i += 1; _seq_t = 0.0
	if _seq_i >= _seq.size(): return
	var st: Dictionary = _seq[_seq_i]
	if st.has("start"): (st["start"] as Callable).call()
	if float(st["d"]) < 0.0: st["d"] = float(_seq_ctx.get("wd", 0.5))
	if float(st["d"]) <= 0.0: _next_step()

func _seq_step(dt: float) -> void:
	if _seq_i < 0 or _seq_i >= _seq.size(): return
	var st: Dictionary = _seq[_seq_i]
	_seq_t += dt
	var t: float = clamp(_seq_t / max(float(st["d"]), 1e-3), 0.0, 1.0)
	if st.has("fn"): (st["fn"] as Callable).call(t)
	if t >= 1.0: _next_step()

## Hip drop for main.gd's existing vertical smoothing (replaces feet.offs): negative when one foot stands lower.
func hip_drop() -> float:
	return feet.drop if feet else 0.0

# ================================================================== procedural layers (SkeletonModifier3D, run after the AnimationTree)
## Feet on stairs/slopes (two-bone IK per leg + foot pitch to the ground normal), hip drop, and pedals while driving.
class FootGrounder extends SkeletonModifier3D:
	var rig
	var enabled := true
	var pedals := false
	var pedal_weight := 0.0
	var drop := 0.0
	var targets := {}
	var ik: TwoBoneIK3D
	var _g := {}
	var _w := 0.0
	func build() -> void:
		var sk := get_skeleton()
		ik = TwoBoneIK3D.new(); sk.add_child(ik); ik.set_setting_count(2)
		var i := 0
		for s in ["l", "r"]:
			var tg := Marker3D.new(); tg.top_level = true; sk.add_child(tg); targets[s] = tg
			var pole := Marker3D.new(); rig.add_child(pole); pole.position = Vector3(0.12 if s == "l" else -0.12, 0.5, 1.2)
			ik.set_root_bone_name(i, "thigh_" + s); ik.set_middle_bone_name(i, "calf_" + s); ik.set_end_bone_name(i, "foot_" + s)
			ik.set_target_node(i, ik.get_path_to(tg)); ik.set_pole_node(i, ik.get_path_to(pole))
			i += 1
		ik.influence = 0.0
	func _process_modification() -> void:
		var sk := get_skeleton()
		if sk == null or rig == null: return
		var dt := get_process_delta_time()
		if pedals:
			var car: Node3D = rig._seq_ctx.get("car")
			if car:
				for s in ["l", "r"]:
					var bi := sk.find_bone("foot_" + s)
					var anim_p: Vector3 = sk.global_transform * sk.get_bone_global_pose(bi).origin
					var ped: Vector3 = car.global_transform * (rig._seq_ctx["seat"] + Vector3(0.14 if s == "l" else -0.14, 0.40, 0.62))
					(targets[s] as Node3D).global_position = anim_p.lerp(ped, pedal_weight)
				ik.influence = pedal_weight
				return
		_w = move_toward(_w, 1.0 if enabled else 0.0, dt * 4.0)
		ik.influence = _w
		if _w <= 0.0: drop = lerp(drop, 0.0, 0.2); return
		var space := sk.get_world_3d().direct_space_state
		var body: CharacterBody3D = rig.get_parent() as CharacterBody3D
		var base_y: float = rig.global_position.y
		var lowest := 0.0
		for s in ["l", "r"]:
			var bi := sk.find_bone("foot_" + s)
			var p: Vector3 = sk.global_transform * sk.get_bone_global_pose(bi).origin
			var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.6, 0), p - Vector3(0, 0.9, 0))
			if body: q.exclude = [body.get_rid()]
			var hit := space.intersect_ray(q)
			var h: float = p.y - base_y
			var g_raw: float = hit.position.y if hit else base_y
			if not _g.has(s) or abs(g_raw - _g[s]) > 0.6: _g[s] = g_raw
			_g[s] = lerp(float(_g[s]), g_raw, 0.25)
			var ground: float = _g[s]
			lowest = min(lowest, ground - (body.global_position.y if body else base_y))
			(targets[s] as Node3D).global_position = Vector3(p.x, max(p.y, ground + h) if hit else p.y, p.z)
		drop = clamp(lowest, -0.22, 0.0)

## Lean into turns: rolls the spine around the facing axis (distributed over 3 bones) after the animation.
class BodyLean extends SkeletonModifier3D:
	var roll := 0.0
	func _process_modification() -> void:
		if abs(roll) < 0.0005: return
		var sk := get_skeleton()
		var fwd := Vector3(0, 0, 1)                                        # model forward in skeleton space
		for n in ["spine_01", "spine_02", "spine_03"]:
			var bi := sk.find_bone(n)
			if bi < 0: continue
			var par := sk.get_bone_global_pose(sk.get_bone_parent(bi)).basis.orthonormalized()
			var ax := (par.inverse() * fwd).normalized()
			sk.set_bone_pose_rotation(bi, Quaternion(ax, roll / 3.0) * sk.get_bone_pose_rotation(bi))

## Arm IK for door handles and the steering wheel (two-bone IK on each arm, weights driven by the sequences).
class HandReach extends SkeletonModifier3D:
	var rig
	var ik: TwoBoneIK3D
	var weight_l := 0.0
	var weight_r := 0.0
	var wheel := false
	var steer := 0.0                     # radians, set by main.gd from car_steer while driving
	var _tg := {}
	var _src := {}
	## steering wheel in car-local space (Logan): centre, axis (towards the driver), radius
	var wheel_centre := Vector3(0.37, 0.98, 0.33)
	var wheel_tilt := deg_to_rad(24.0)
	var wheel_radius := 0.185
	func build() -> void:
		var sk := get_skeleton()
		ik = TwoBoneIK3D.new(); sk.add_child(ik); ik.set_setting_count(2)
		var i := 0
		for s in ["l", "r"]:
			var tg := Marker3D.new(); tg.top_level = true; sk.add_child(tg); _tg[s] = tg
			var pole := Marker3D.new(); rig.add_child(pole); pole.position = Vector3(0.6 if s == "l" else -0.6, 0.7, -0.4)
			ik.set_root_bone_name(i, "upperarm_" + s); ik.set_middle_bone_name(i, "lowerarm_" + s); ik.set_end_bone_name(i, "hand_" + s)
			ik.set_target_node(i, ik.get_path_to(tg)); ik.set_pole_node(i, ik.get_path_to(pole))
			i += 1
		ik.influence = 0.0
	func reach(side: String, target: Callable, w := 0.0) -> void:
		_src[side] = target
		if side == "l": weight_l = w
		else: weight_r = w
	func _process_modification() -> void:
		var sk := get_skeleton()
		if wheel:
			var car: Node3D = rig._seq_ctx.get("car")
			if car:
				var b := Basis(Vector3.RIGHT, -wheel_tilt)
				for s in ["l", "r"]:
					var a := (PI * 0.5 + 0.35 if s == "l" else -PI * 0.5 - 0.35) + steer       # ~10 and 2 o'clock, turning with the wheel
					var p := wheel_centre + b * Vector3(sin(a), cos(a), 0) * wheel_radius
					(_tg[s] as Node3D).global_position = car.global_transform * p
				weight_l = 1.0; weight_r = 1.0
		else:
			for s in _src:
				(_tg[s] as Node3D).global_position = (_src[s] as Callable).call()
		var w: float = max(weight_l, weight_r)
		ik.influence = w
		# one influence for both chains: an idle arm gets its own animated hand position as target
		for s in ["l", "r"]:
			var ws: float = weight_l if s == "l" else weight_r
			if ws < w and w > 0.0:
				var bi := sk.find_bone("hand_" + s)
				var anim_p: Vector3 = sk.global_transform * sk.get_bone_global_pose(bi).origin
				(_tg[s] as Node3D).global_position = anim_p.lerp((_tg[s] as Node3D).global_position, ws / w)

## Blinks (Rocketbox eyelid bones). Natural rate ~15/min, 0.15 s each.
class FaceLife extends SkeletonModifier3D:
	var _top := []
	var _t := 0.0
	var _next := 2.5
	var _blink := -1.0
	var blink_deg := 32.0
	func setup_bones(sk: Skeleton3D) -> void:
		for n in ["Bip01 LEyeBlinkTop", "Bip01 REyeBlinkTop"]:
			var bi := sk.find_bone(n)
			if bi >= 0: _top.append(bi)
	func _process_modification() -> void:
		var dt := get_process_delta_time()
		_t += dt
		if _blink < 0.0 and _t > _next: _blink = 0.0; _t = 0.0; _next = randf_range(2.0, 6.0)
		if _blink < 0.0: return
		_blink += dt
		var k := sin(clamp(_blink / 0.15, 0.0, 1.0) * PI)
		if _blink > 0.15: _blink = -1.0; return
		var sk := get_skeleton()
		for bi in _top:
			var rest := sk.get_bone_rest(bi).basis.get_rotation_quaternion()
			sk.set_bone_pose_rotation(bi, rest * Quaternion(Vector3(0, 0, 1), deg_to_rad(blink_deg) * k))
