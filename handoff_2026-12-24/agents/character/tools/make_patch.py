# Build integration/main_patched.gd from the CURRENT game main.gd (read only) with exact, counted text replacements.
# Every replacement must match exactly once, otherwise the script stops (main.gd changed -> review by hand).
#   python3 -I make_patch.py /home/claude/godot/game/main.gd /home/claude/agents/character/integration/main_patched.gd
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit(f'PATCH FAILED ({n} matches, want {count}):\n{old[:300]}')
    s = s.replace(old, new)

# 1. variables ------------------------------------------------------------------------------------------------
rep("var model: Node3D\n", "var model: CharacterRig            # the player's character (CharacterRig: Rocketbox avatar + animation)\n")
rep("var anim: AnimationPlayer\n", "")
rep("var tree: AnimationTree\n", "")
rep("var feet: FootPlacer\n", "")
rep("var feet_markers: Array = []\n", "")

# 2. character list + set_model ---------------------------------------------------------------------------------
rep('const CHARS := ["res://models/rb_12.glb", "res://models/rb_16.glb", "res://models/rb_17.glb", "res://models/rb_06.glb", "res://models/rb_04.glb"]',
    '''const LIB_M := "res://models/anims/anims_m.res"     # shared animation libraries (Rocketbox MIT, CMU mocap, Quaternius UAL CC0)
const LIB_F := "res://models/anims/anims_f.res"
const CHARS := [["res://models/chars/m12.glb", LIB_M], ["res://models/chars/m16.glb", LIB_M], ["res://models/chars/m17.glb", LIB_M],
	["res://models/chars/m06.glb", LIB_M], ["res://models/chars/m04.glb", LIB_M], ["res://models/chars/m20.glb", LIB_M],
	["res://models/chars/m14.glb", LIB_M], ["res://models/chars/f09.glb", LIB_F], ["res://models/chars/f06.glb", LIB_F]]''')
a = s.index("func set_model(path: String) -> void:")
b = s.index("\tsetup_foot_ik()\n", a) + len("\tsetup_foot_ik()\n")
s = s[:a] + '''func set_model(entry: Array) -> void:
	# CharacterRig: avatar + AnimationTree (phase-synced walk/run, run-stop, turn in place, jump, sit) + foot/hand IK
	var ry := 0.0
	if model:
		ry = model.rotation.y; model.queue_free()
	model = CharacterRig.new(); player.add_child(model); model.rotation.y = ry
	model.setup(entry[0], entry[1])
''' + s[b:]

# 3. car: keep the OLD enter/exit flow, the rig only plays the clips / holds the driving pose ------------------------
a = s.index("func set_ik(on: bool) -> void:")
b = s.index("func car_pose(local: Vector3) -> void:")
s = s[:a] + s[b:]                                                    # set_ik() removed (the rig manages its IK)
rep('''	return car != null and not in_car and car_state == "" and player != null and player.global_position.distance_to(car.global_position) < 4.5''',
    '''	return car != null and not in_car and car_state == "" and player != null and not model.is_busy() and player.global_position.distance_to(car.global_position) < 4.5''')
rep('''		car_state = "out"; car_t = 0.0; car.engine_force = 0.0; car.brake = 40.0
		set_ik(false)''', '''		car_state = "out"; car_t = 0.0; car.engine_force = 0.0; car.brake = 40.0
		model.ext_begin()''')
rep('''		car.brake = 40.0; spring.add_excluded_object(car.get_rid())
		set_ik(false)''', '''		car.brake = 40.0; spring.add_excluded_object(car.get_rid())
		model.ext_begin()''')
rep('''	model.transform = Transform3D(Basis(Vector3.UP, atan2(car.global_basis.z.x, car.global_basis.z.z)), Vector3.ZERO)
	set_ik(true)
	if tree: tree.active = true''', '''	model.ext_end()
	model.transform = Transform3D(Basis(Vector3.UP, atan2(car.global_basis.z.x, car.global_basis.z.z)), Vector3.ZERO)''')
rep('''		var dur: float = anim.get_animation("sit_in" if car_state == "in" else "sit_out").length if anim and anim.has_animation("sit_in") else 0.8''',
    '''		var dur: float = model.clip_length("sit_in" if car_state == "in" else "sit_out")''')
rep('''			if tin >= 0.0 and anim and anim.current_animation != "sit_in" and tin < dur:
				if tree: tree.active = false
				anim.play("sit_in")''', '''			if tin >= 0.0 and model.ext_clip != "sit_in" and tin < dur:
				model.ext_play("sit_in")''')
rep('''				set_door(0.0); car_state = ""; car.brake = 0.0
				if anim and anim.has_animation("drive"):
					anim.get_animation("drive").loop_mode = Animation.LOOP_LINEAR; anim.play("drive")
				set_ik(true)''', '''				set_door(0.0); car_state = ""; car.brake = 0.0
				model.ext_drive(car, SEAT)                       # drive loop + hands on the wheel + feet on the pedals''')
rep('''			if tin >= 0.0 and anim and anim.current_animation != "sit_out" and tin < dur: anim.play("sit_out")''',
    '''			if tin >= 0.0 and model.ext_clip != "sit_out" and tin < dur: model.ext_play("sit_out")''')
rep('''func drive(input: Vector2, dt: float) -> void:
	car_stability(dt)''', '''func drive(input: Vector2, dt: float) -> void:
	car_stability(dt)
	model.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt)                  # advances the rig's clips / keeps the driver seated''')

# 4. walking ---------------------------------------------------------------------------------------------------
rep('''	if in_car:
		drive(input, dt); return
	var fwd := -Vector3(sin(yaw), 0, cos(yaw))''', '''	if in_car:
		drive(input, dt); return
	if model.is_busy():                                   # sitting / standing up: the rig owns the body
		model.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt); return
	var fwd := -Vector3(sin(yaw), 0, cos(yaw))''')
rep('''	var spd := hv.length(); var tspd := tv.length()
	if tspd > 0.01:
		var cur := atan2(hv.x, hv.y) if spd > 0.3 else atan2(tv.x, tv.y)
		var d := wrapf(atan2(tv.x, tv.y) - cur, -PI, PI)
		if abs(d) > 2.5 and spd > 3.0: spd *= 0.7                             # sharp U-turn while running: plant and turn
		cur += clamp(d, -13.0 * dt, 13.0 * dt)                                # ~90 degrees in 0.12 s
		spd = move_toward(spd, tspd, (8.0 if tspd > spd else 10.0) * dt)
		hv = Vector2(sin(cur), cos(cur)) * spd
	else:
		hv = hv.move_toward(Vector2.ZERO, 16.0 * dt)                          # short natural stop''',
'''	var spd := hv.length(); var tspd := tv.length()
	model.pre_move(dir * amt, spd, player.is_on_floor())                    # standing + stick behind him -> turn-in-place clip
	var rig_ctrl := model.has_control()                                     # run-stop / turn: the clip's root motion moves him
	if rig_ctrl:
		var cv := model.control_velocity(); hv = Vector2(cv.x, cv.z)
	elif tspd > 0.01:
		var cur := atan2(hv.x, hv.y) if spd > 0.3 else atan2(tv.x, tv.y)
		var d := wrapf(atan2(tv.x, tv.y) - cur, -PI, PI)
		if abs(d) > 2.5 and spd > 3.0: spd *= 0.7                             # sharp U-turn while running: plant and turn
		cur += clamp(d, -13.0 * dt, 13.0 * dt)                                # ~90 degrees in 0.12 s
		var acc := 8.0 if tspd > 2.0 else 4.0                                 # walk: 4 m/s2 = the first step of the mocap (no skating)
		spd = move_toward(spd, tspd, (acc if tspd > spd else 10.0) * dt)
		hv = Vector2(sin(cur), cos(cur)) * spd
	else:
		hv = hv.move_toward(Vector2.ZERO, 6.0 * dt)                           # 0.25 s walk stop (a run stop plays run_stop)''')
rep('''	if player.is_on_floor() and amt > 0.08:
		step_up(''', '''	if player.is_on_floor() and amt > 0.08 and not rig_ctrl:
		step_up(''')
rep('''		model.rotation.y = lerp_angle(model.rotation.y, want, 1.0 - exp(-20.0 * dt))''',
    '''		if not rig_ctrl: model.rotation.y = lerp_angle(model.rotation.y, want, 1.0 - exp(-10.0 * dt))''')
rep('''	if tree:
		tree.set("parameters/move/blend_position", min(hs, ANIM_RUN))
		var sc := 1.0
		if hs < ANIM_WALK: sc = max(0.65, hs / ANIM_WALK) if hs > 0.15 else 1.0
		elif hs > ANIM_RUN: sc = hs / ANIM_RUN
		tree.set("parameters/ts/scale", sc)''', '''	var real := Vector2(player.velocity.x, player.velocity.z) if player.is_on_floor() else hv
	model.locomotion(real, dir * amt, player.is_on_floor(), dt)            # gait blend, stop/turn/jump states, lean, foot IK''')

# 5. hip drop --------------------------------------------------------------------------------------------------
rep('''	elif feet and player.is_on_floor():   # lower the hips when one foot stands lower (stairs going down / slopes)
		var drop: float = clamp(min(feet.offs["l"], feet.offs["r"]), -0.22, 0.0)''',
    '''	elif model.is_busy(): pass            # sitting / car: the rig sets its own height
	elif player.is_on_floor():   # lower the hips when one foot stands lower (stairs going down / slopes)
		var drop: float = model.hip_drop()''')

# 6. jump + enter button (sit / stand when no car or lift is near) ---------------------------------------------------
rep('''				if player.is_on_floor() and jump_delay <= 0.0:
					jump_delay = 0.06                     # UAL jump: take-off right away, landing plays on touch-down
					if tree: tree.set("parameters/jump/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)''',
    '''				if player.is_on_floor() and jump_delay <= 0.0:
					var jd := model.request_jump()       # CMU mocap jump: crouch -> take-off delay; running jump = no crouch
					if jd >= 0.0: jump_delay = jd''')
rep('''			if near_lift() != 0 and e.position.distance_to(btn_pos("enter")) < 44: lift_menu = not lift_menu; return''',
    '''			if near_lift() != 0 and e.position.distance_to(btn_pos("enter")) < 44: lift_menu = not lift_menu; return
			if can_sit_toggle() and e.position.distance_to(btn_pos("enter")) < 44: sit_toggle(); return''')
rep('''		if main.near_car():                                                 # get-in button: only next to the car''',
    '''		if main.can_sit_toggle():                                           # sit / stand button: a seat within 1.6 m, no car or lift near
			var sb: Vector2 = main.btn_pos("enter"); circle_btn(sb, 40, main.model.state == CharacterRig.S.SIT)
			draw_line(sb + Vector2(-9, -16), sb + Vector2(-9, 4), Color.WHITE, 4.0)          # chair: back
			draw_line(sb + Vector2(-9, 4), sb + Vector2(11, 4), Color.WHITE, 4.0)            # seat
			draw_line(sb + Vector2(-9, 4), sb + Vector2(-9, 17), Color.WHITE, 3.5); draw_line(sb + Vector2(11, 4), sb + Vector2(11, 17), Color.WHITE, 3.5)
		if main.near_car():                                                 # get-in button: only next to the car''')

# 7. seats from the hospital props --------------------------------------------------------------------------------
rep('''		var c: Vector3 = m.global_transform * m.mesh.get_aabb().get_center()
		if nm.begins_with("SD_"):''', '''		var c: Vector3 = m.global_transform * m.mesh.get_aabb().get_center()
		add_seats(m, nm)
		if nm.begins_with("SD_"):''')
rep('''func props_update(dt: float) -> void:''', '''# ------------------------------------------------------------------ seats: SitPoint markers on the hospital furniture
# measured from hospital_props.glb (mesh-local, front = +Z for all, checked on renders): [seat height, places, pelvis depth behind the front edge]
const SEAT_TYPES := {"MeetChair": [0.445, 1, 0.20], "OfficeChair": [0.595, 1, 0.22], "LeatherChair": [0.565, 1, 0.24],
	"Bench": [0.455, 3, 0.20], "Sofa": [0.405, 3, 0.28], "ArmChair": [0.405, 1, 0.28], "Lounge": [0.415, 1, 0.30]}
var sit_points: Array[SitPoint] = []

func add_seats(m: MeshInstance3D, nm: String) -> void:
	if not nm.begins_with("PR_"): return
	var t := nm.substr(3).get_slice("_", 0).get_slice(".", 0).rstrip("0123456789")
	if not SEAT_TYPES.has(t): return
	var d: Array = SEAT_TYPES[t]
	var ab := m.mesh.get_aabb()
	var n: int = d[1]
	for i in n:
		var lx := ab.position.x + ab.size.x * (i + 0.5) / n                   # places spread along the seat width
		var sp := SitPoint.new(); sp.seat_height = d[0]; sp.seat_depth = d[2]; sp.kind = t
		add_child(sp)
		var front := m.global_transform * Vector3(lx, ab.position.y, ab.end.z - 0.04)   # floor, under the front edge
		var fwd := (m.global_basis * Vector3(0, 0, 1)); fwd.y = 0; fwd = fwd.normalized()
		sp.global_transform = Transform3D(Basis.looking_at(-fwd, Vector3.UP), front)    # marker +Z = the way the sitter faces
		sit_points.append(sp)

func nearest_seat(max_d := 1.6) -> SitPoint:
	var best: SitPoint = null; var bd := max_d
	if player == null: return null
	for s in sit_points:
		var dd := s.global_position.distance_to(player.global_position)
		if dd < bd and abs(s.global_position.y - player.global_position.y) < 0.6 and s.is_free(): best = s; bd = dd
	return best

func can_sit_toggle() -> bool:
	if model == null or in_car or near_car() or near_lift() != 0: return false
	if model.state == CharacterRig.S.SIT: return true
	return model.state == CharacterRig.S.GROUND and nearest_seat() != null

func sit_toggle() -> void:
	if model.state == CharacterRig.S.SIT: model.stand()
	else:
		var s := nearest_seat()
		if s: auto_run = false; model.sit(s)

func props_update(dt: float) -> void:''')

# 8. remove the old foot IK (the rig has its own) -------------------------------------------------------------------
a = s.index("# ------------------------------------------------------------------ feet on stairs and slopes (two-bone IK)")
b = s.index("# ------------------------------------------------------------------ test area: stairs, a raised terrace and a grassy hill")
s = s[:a] + s[b:]

# 9. credits -----------------------------------------------------------------------------------------------------
rep("Characters: Microsoft Rocketbox (MIT)  ·  Motion: CMU Graphics Lab  ·",
    "Characters: Microsoft Rocketbox (MIT)  ·  Motion: Microsoft Rocketbox (MIT), CMU Graphics Lab mocap, Quaternius UAL (CC0)  ·")

# 10. test hook (same style as --drive / --pos): --sitat=i  teleports next to seat i and sits ------------------------------
rep('''		if a == "--walk": joy_vec = Vector2(0, -1)''', '''		if a == "--walk": joy_vec = Vector2(0, -1)
		if a.begins_with("--sitat=") and _frames == 30 and sit_points.size() > 0:     # test hook: sit on seat i
			var sp: SitPoint = sit_points[clamp(int(a.substr(8)), 0, sit_points.size() - 1)]
			player.global_position = sp.global_position + sp.global_basis.z * 1.2 + Vector3(0, 0.05, 0)
			cam_pivot.global_position = player.global_position + Vector3(0, 1.5, 0)
		if a.begins_with("--sitat=") and _frames == 45 and sit_points.size() > 0:
			print("SIT ", model.sit(nearest_seat(2.0)), " seats=", sit_points.size())''')
open(dst, 'w').write(s)
print('OK', dst, len(s.splitlines()), 'lines')
