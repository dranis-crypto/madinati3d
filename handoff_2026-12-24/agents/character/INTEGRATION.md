# Integrating the character package into `main.gd`

Everything below was run in the standalone bench (`test_project/bench.gd`), which uses a line-for-line copy of
main.gd's movement code. The lines marked `# NEW` in `bench.gd` are exactly the changes listed here.
Godot 4.8 stable. Nothing in `/home/claude/godot/game` was touched. The game owner/lead programmer applies these steps.

## 0. Files to copy into the game project

| From (`/home/claude/agents/character/test_project/`) | To (`res://`) |
|---|---|
| `src/character_rig.gd`, `src/character_look.gd`, `src/sit_point.gd` | `scripts/character/` (global `class_name`s, any folder works) |
| `lib/anims_m.res`, `lib/anims_f.res` | `models/anims/` |
| `chars/*.glb` (m12 m16 m17 m06 m04 = the same 5 men as today, plus f09 f06 m20 m14 med_f02 med_m01 pol_m01) | `models/chars/` |

Delete the old `models/rb_*.glb` (and their extracted jpg/png) once nothing references them. Otherwise the same five
men ship twice (about 23 MB). The new GLBs are about the same size each (3.6 MB for m12 vs 3.85 MB); textures dominate.

## 1. Character list (replace `const CHARS := [...]`)

```gdscript
const LIB_M := "res://models/anims/anims_m.res"
const LIB_F := "res://models/anims/anims_f.res"
const CHARS := [["res://models/chars/m12.glb", LIB_M], ["res://models/chars/m16.glb", LIB_M], ["res://models/chars/m17.glb", LIB_M],
	["res://models/chars/m06.glb", LIB_M], ["res://models/chars/m04.glb", LIB_M], ["res://models/chars/m20.glb", LIB_M],
	["res://models/chars/m14.glb", LIB_M], ["res://models/chars/f09.glb", LIB_F], ["res://models/chars/f06.glb", LIB_F]]
```

## 2. Variables

Change `var model: Node3D` to `var model: CharacterRig`.
Delete: `var anim: AnimationPlayer`, `var tree: AnimationTree`, `var feet: FootPlacer`, `var feet_markers`.

## 3. `set_model()`: replace the whole function

```gdscript
func set_model(entry: Array) -> void:
	var ry := 0.0
	if model:
		ry = model.rotation.y; model.queue_free()
	model = CharacterRig.new(); player.add_child(model); model.rotation.y = ry
	model.setup(entry[0], entry[1])
```

The callers stay the same: `set_model(CHARS[char_i])`.
Delete `setup_foot_ik()`, `class FootPlacer`, `set_ik()` and `car_pose()`. The rig has its own foot IK, pedal IK and hand IK.
`dress()` is no longer called for characters (`CharacterLook.apply()` replaces it). Keep it only if something else uses it.

## 4. `_physics_process()`: walking part

Right after `if in_car: drive(input, dt); return` insert:

```gdscript
	if model.is_busy():                           # sitting / car door sequence: the rig owns the body
		model.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt); return
```

Directly after `var spd := hv.length(); var tspd := tv.length()` insert (the turn-in-place decision must come before
the velocity is applied, otherwise the body has already started moving and just spins):

```gdscript
	model.pre_move(dir * amt, spd, player.is_on_floor())
```

Replace the `if tspd > 0.01: ... else: ...` block with:

```gdscript
	var rig_ctrl := model.has_control()           # run-stop / turn-in-place: the animation's root motion moves him
	if rig_ctrl:
		var cv := model.control_velocity(); hv = Vector2(cv.x, cv.z)
	elif tspd > 0.01:
		var cur := atan2(hv.x, hv.y) if spd > 0.3 else atan2(tv.x, tv.y)
		var d := wrapf(atan2(tv.x, tv.y) - cur, -PI, PI)
		if abs(d) > 2.5 and spd > 3.0: spd *= 0.7
		cur += clamp(d, -13.0 * dt, 13.0 * dt)
		var acc := 8.0 if tspd > 2.0 else 4.0      # walk: 4 m/s2, matches the first step (no skating on start)
		spd = move_toward(spd, tspd, (acc if tspd > spd else 10.0) * dt)
		hv = Vector2(sin(cur), cos(cur)) * spd
	else:
		hv = hv.move_toward(Vector2.ZERO, 6.0 * dt)   # 0.25 s walk stop (was 16 -> feet slid at the stop)
```

Change `if player.is_on_floor() and amt > 0.08:` (before `step_up`) to
`if player.is_on_floor() and amt > 0.08 and not rig_ctrl:`.

In the `if hs > 0.15:` block, change the model rotation line to:

```gdscript
		if not rig_ctrl: model.rotation.y = lerp_angle(model.rotation.y, want, 1.0 - exp(-10.0 * dt))
```

(10 instead of 20: the body turns over ~0.2 s and the lean layer has time to show the weight shift.)

Replace the final `if tree: ...` block (blend_position / ts scale) with:

```gdscript
	var real := Vector2(player.velocity.x, player.velocity.z) if player.is_on_floor() else hv
	model.locomotion(real, dir * amt, player.is_on_floor(), dt)
```

`ANIM_WALK` and `ANIM_RUN` are then unused and can go. `WALK_SPEED` 1.5 and `SPRINT_SPEED` 5.8 stay. The rig reads
the real clip speeds from the library (walk_fast 1.50 m/s, sprint 5.84 m/s), so the feet match these speeds exactly.

## 5. `_process()`: hip drop

Replace

```gdscript
	elif feet and player.is_on_floor():
		var drop: float = clamp(min(feet.offs["l"], feet.offs["r"]), -0.22, 0.0)
```

with

```gdscript
	elif model.is_busy(): pass                    # sitting / car: the rig sets its own height
	elif player.is_on_floor():
		var drop: float = model.hip_drop()
```

## 6. Jump button (`_input`)

```gdscript
			if e.position.distance_to(btn_pos("jump")) < 48:
				if player.is_on_floor() and jump_delay <= 0.0:
					var d := model.request_jump()     # crouch (CMU mocap) -> take-off delay; running jump = no crouch
					if d >= 0.0: jump_delay = d
				return
```

## 7. Car (`toggle_car`, `drive`, `finish_exit`)

`toggle_car()`:

```gdscript
func toggle_car() -> void:
	if car == null or car_state != "": return
	if in_car:
		if abs(car.linear_velocity.length()) > 2.0: return
		car_state = "out"; car.engine_force = 0.0; car.brake = 40.0
		model.exit_car(car, car_door, SEAT, DOOR, set_door)
		model.car_exited.connect(_on_car_exited, CONNECT_ONE_SHOT)
	elif player.global_position.distance_to(car.global_position) < 3.5:
		in_car = true; auto_run = false; car_state = "in"
		player.velocity = Vector3.ZERO; car.brake = 40.0; spring.add_excluded_object(car.get_rid())
		model.enter_car(car, car_door, SEAT, DOOR, set_door)       # walks to the door, opens it, sits in, closes it
		model.car_entered.connect(func() -> void: car_state = ""; car.brake = 0.0, CONNECT_ONE_SHOT)

func _on_car_exited(p: Vector3, facing: float) -> void:
	in_car = false; car_state = ""
	player.global_position = p + Vector3(0, 0.05, 0); player.velocity = Vector3.ZERO
	model.transform = Transform3D(Basis(Vector3.UP, facing), Vector3.ZERO)
```

Delete `finish_exit()`. The rig switches the player's collision off and on itself.

`drive()`: replace the whole `if car_state != "": ... return` block and the `car_pose(SEAT)` line with:

```gdscript
	if car_state != "":
		car_stability(dt); car.brake = 40.0
		model.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt)     # door / sit sequence runs inside the rig
		return
	player.global_position = car.global_position + Vector3(0, 3, 0)
	model.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt)         # keeps the driver on the seat, hands on the wheel
```

Important: during `car_state == "in"`, do not move the player capsule. The rig walks the visible body to the door
from where the player stands, and the capsule's collision is off. `DOOR_T` and `car_t` become unused.

Steering hands: `model.hands.steer` (radians) moves both hands around the rim. Leave it at 0 while the steering wheel
is part of the Logan's `Body` mesh: hands turning on a static wheel would look wrong. Once the car pipeline exports
the wheel as its own node, rotate that node by `car_steer * 2.5` and set `model.hands.steer = car_steer * 2.5`.

## 8. Sitting (new feature)

Place `SitPoint` markers on the hospital seats (floor level, under the front edge of the seat, +Z = the way the
sitter faces). Typical values: waiting-room seat `seat_height 0.46`, sofa `0.40` with `seat_depth 0.28`, bench `0.45`.

```gdscript
var sit_points: Array[SitPoint] = []   # filled when the hospital is built
func nearest_seat() -> SitPoint:
	var best: SitPoint = null; var bd := 2.0
	for s in sit_points:
		var d := s.global_position.distance_to(player.global_position)
		if d < bd and s.is_free(): best = s; bd = d
	return best
# "enter" button: if model.state == CharacterRig.S.SIT: model.stand()  elif nearest_seat(): model.sit(nearest_seat())
```

## 9. Credits

Replace `Motion: CMU Graphics Lab` in `make_ui()`'s credits label with:
`Motion: Microsoft Rocketbox (MIT), CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), Quaternius Universal Animation Library (CC0)`
and apply the same change to `CREDITS.txt` (see `CREDITS_ADDITIONS.txt`).

## 10. Rebuilding the assets

```
tools/rb_avatar.py -- <RocketboxName> <id>          # avatar GLB (mesh + skeleton, root bone, roughness map)
tools/build_libs.sh                                   # all clips -> lib/anims_m.res, lib/anims_f.res
tools/render_all.sh "new:loco new:car old:loco"       # bench videos (Movie Maker, Mobile renderer)
```
