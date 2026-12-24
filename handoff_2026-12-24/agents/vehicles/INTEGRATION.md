# INTEGRATION — spawning any Madinati3D vehicle from `vehicles.json` (main.gd v0.39)

Everything here was written against the current `main.gd` (1822 lines, jobs patch v0.39) and `jobs/jobs_bridge.gd`, read-only.
The kit (`vehicle_kit.gd`) is the exact code exercised by the headless Godot 4.8 test `godot_test/kit_test.gd`
(spawn → drive → brake → reverse; two-wheelers also a slalom), so every number quoted below was measured with it.

## 1. Files to copy into the game

| from `/home/claude/agents/vehicles/` | to `res://` |
|---|---|
| `out/<id>.glb` (39 files; ship only the ones you use) | `vehicles/<id>.glb` |
| `out/vehicles.json` | `vehicles/vehicles.json` |
| `godot_kit/vehicle_kit.gd` | `vehicles/vehicle_kit.gd` |
| `out/CREDITS_vehicles.txt` | append to `CREDITS.txt` (+ the in-game credits line) |

Let Godot import the GLBs normally (default importer settings are fine; textures get VRAM-compressed).

## 2. main.gd — new code (paste once, e.g. right after `make_car()`)

```gdscript
# ------------------------------------------------------------------ data-driven vehicles (agents/vehicles, CC BY 4.0 models)
const VK := preload("res://vehicles/vehicle_kit.gd")
var bikes: Array[VehicleBody3D] = []        # parked two-wheelers are balanced every frame (they would fall over otherwise)

## Spawns any vehicle id from res://vehicles/vehicles.json. Does NOT touch `car` / `car_door`
## (the jobs bridge decides which vehicle is the active `car`).
func make_vehicle(id: String, pos: Vector3, ry: float) -> VehicleBody3D:
	var vb := VK.spawn(self, id, load_model(VK.GLB_DIR + id + ".glb"), pos, ry)
	vb.brake = 40.0                          # parked
	if VK.is_bike(vb): bikes.append(vb)
	return vb

## Per-car seat / door spot (vehicle-local). Cars from make_car() have no meta -> the Logan constants.
func seat_pos() -> Vector3: return car.get_meta("seat", SEAT) if car else SEAT
func door_pos() -> Vector3: return car.get_meta("door", DOOR) if car else DOOR

## Keeps parked two-wheelers upright (the driven one is balanced by car_stability()).
func vehicles_idle(dt: float) -> void:
	for b in bikes:
		if is_instance_valid(b) and not (in_car and b == car): VK.balance_step(b, dt)
	bikes = bikes.filter(func(b: VehicleBody3D) -> bool: return is_instance_valid(b))

## Steering-wheel IK per vehicle (CharacterRig.hands defaults are the Logan's).
func set_hands_for_car() -> void:
	if car.has_meta("wheel_centre"):
		model.hands.wheel_centre = car.get_meta("wheel_centre"); model.hands.wheel_tilt = car.get_meta("wheel_tilt"); model.hands.wheel_radius = car.get_meta("wheel_radius")
	else:
		model.hands.wheel_centre = Vector3(0.37, 0.98, 0.33); model.hands.wheel_tilt = deg_to_rad(24.0); model.hands.wheel_radius = 0.185
```

Spawning examples:
```gdscript
var taxi := make_vehicle("taxi", Vector3(20, 0.6, 5), PI / 2)
var bus := make_vehicle("bus", Vector3(40, 0.8, 5), 0.0)
car = make_vehicle("civ_sedan", sp + Vector3(3.5, 0.7, 2.0), 0.0)   # replaces make_car() if you want a different player car
```
Spawn height: ~0.6 m above the ground for cars, 0.8 m for trucks/bus (the suspension settles in < 1 s).

## 3. main.gd — exact edits to existing lines

| line (v0.39) | current | replace with |
|---|---|---|
| 1054 `near_car()` | `... and player.global_position.distance_to(car.global_position) < 4.5` | `... and player.global_position.distance_to(car.global_transform * door_pos()) < 3.2` |
| 1063 `toggle_car()` | `elif player.global_position.distance_to(car.global_position) < 3.5:` | `elif player.global_position.distance_to(car.global_transform * door_pos()) < 2.5:` |
| 1071 `finish_exit()` | `car.global_transform * DOOR` | `car.global_transform * door_pos()` |
| 1080 `car_stability()` | `car.apply_torque(up.cross(Vector3.UP) * 9000.0 - car.angular_velocity * Vector3(1, 0, 1) * 900.0)` | see block A |
| 1104 | `car_pose(DOOR.lerp(SEAT, ...` | `car_pose(door_pos().lerp(seat_pos(), ...` |
| 1106-1107 | `set_door(0.0); car_state = ""; car.brake = 0.0` / `model.ext_drive(car, SEAT)` | `set_door(0.0); car_state = ""; car.brake = 0.0` / `set_hands_for_car(); model.ext_drive(car, seat_pos())` |
| 1111 | `car_pose(SEAT.lerp(DOOR, ...` | `car_pose(seat_pos().lerp(door_pos(), ...` |
| 1116 | `car_pose(SEAT)` | `car_pose(seat_pos())` |
| 1124-1136 (throttle … `car.steering = car_steer`) | Logan-only code | see block B |
| 1176 `_physics_process()` | `hosp_door_update(dt)` | `hosp_door_update(dt); vehicles_idle(dt)` |

Why the distance change: the old test measures from the car origin (fine for the 4.3 m Logan); the bus driver's door is 5.1 m from
its origin and truck cab doors 2.3–3.0 m, so they could never be entered. Measuring to the door spot works for every class and
keeps the Logan's behaviour (its door spot is 1.09 m from its origin). The `--drive` test hook (line 1187) puts the player 1.5 m
behind the car origin: still within range for every car, not for the bus/trucks (use a car for that hook).

**Block A** — `car_stability()` first line (same torque for the Logan: 8.2 × 1100 ≈ 9000; scales to a 24 t truck or a 115 kg scooter):
```gdscript
	var up := car.global_basis.y
	if car.has_meta("balance"): VK.balance_step(car, dt)                  # two-wheelers: lean/upright controller
	else: car.apply_torque(up.cross(Vector3.UP) * 8.2 * car.mass - car.angular_velocity * Vector3(1, 0, 1) * 0.82 * car.mass)
```
(keep the flip-recovery part below it unchanged.)

**Block B** — in `drive()`, replace from `var thr := -input.y` down to `car.steering = car_steer` with:
```gdscript
	if car.has_meta("vid"):
		car_steer = VK.drive_step(car, -input.y, input.x, car_steer, dt)      # engine/limiter/brake/reverse/steering from vehicles.json
	else:
		var thr := -input.y
		car.brake = 0.0
		if thr > 0.05:
			car.engine_force = (LOGAN_FORCE * thr if v * 3.6 < LOGAN_TOP_KMH else 0.0) if v > -0.5 else 0.0
			if v < -0.5: car.brake = 45.0
		elif thr < -0.05:
			if v > 0.8: car.engine_force = 0.0; car.brake = 55.0 * -thr
			else: car.engine_force = 2000.0 * thr
		else:
			car.engine_force = 0.0; car.brake = 6.0
		var max_st: float = lerp(0.6, 0.18, clamp(abs(v) / 25.0, 0.0, 1.0))
		car_steer = move_toward(car_steer, -input.x * max_st, 2.5 * dt)
		car.steering = car_steer
```
(the camera code after it stays.) `drive_step` implements the same input semantics as the Logan code: gas, brake-then-reverse
(reverse limited to 25 km/h), engine braking, speed-dependent steering, plus the top-speed limiter.

## 4. jobs/jobs_bridge.gd — real ambulance instead of the Logan placeholder (gameplay-programmer's file)

In `_spawn_ambulance()` replace
```gdscript
	var keep_door = main.car_door
	ambulance = main.make_car(JobSystem.vec3(sp.get("pos")), float(sp.get("ry", 0.0)))
	amb_door = main.car_door
	main.car_door = keep_door                    # make_car overwrites it: keep the active car's door
	ambulance.name = "Ambulance"            # PLACEHOLDER: Logan body (see ems_config.json ambulance_livery)
	ambulance.brake = 40.0
	_dress_ambulance(ambulance)
```
with
```gdscript
	ambulance = main.make_vehicle(ems.vehicle_id(), JobSystem.vec3(sp.get("pos")), float(sp.get("ry", 0.0)))   # "ambulance" in ems_config.json
	ambulance.name = "Ambulance"
	amb_door = ambulance.get_meta("door_node")   # null: the model has no opening door (set_door() is a no-op)
```
`_dress_ambulance()` is then unused. Everything else in the bridge (swapping `main.car`, `car_door`, despawn) works unchanged
because `seat_pos()` / `door_pos()` follow whichever vehicle is `main.car`. The spawn point needs ~7 m of free length.

## 5. Optional: per-vehicle pedals (scripts/character/character_rig.gd, gameplay-programmer)

The rig places the feet at `seat + (±0.14, 0.40, 0.62)` (line ~600), right for cars. Vans/trucks/bus sit more upright
(`godot.seat.pedal` = `(0, 0.30, 0.52)`). To use it: in `character_rig.gd` line ~600 replace `Vector3(0.14 if s == "l" else -0.14, 0.40, 0.62)`
with `Vector3(0.14 if s == "l" else -0.14, 0, 0) + rig._seq_ctx.get("pedal", Vector3(0, 0.40, 0.62))`, and in main.gd after
`model.ext_drive(car, seat_pos())` add `model._seq_ctx["pedal"] = car.get_meta("pedal", PEDAL)`. Without this patch the feet are
0.10 m too far forward in trucks/bus (cosmetic only).

## 6. What each vehicle provides (from `vehicles.json → godot`)

- Body: `mass`, `center_of_mass`, `linear_damp` (+ `linear_damp_mode` REPLACE), `collision_box`, wheels (`node`, `pos`, `radius`, `steering`, `traction`) and the shared `wheel` block.
- Drive: `engine_force` (applied by Godot at **every** traction wheel), `reverse_force`, `brake`, `engine_brake`, `steer_max_rad`/`steer_min_rad`/`steer_speed_ref_ms`, `top_speed_kmh` (limiter in `drive_step`).
- Seat: `godot.seat.seat` / `door` / `pedal` / `wheel_centre` / `wheel_tilt_deg` / `wheel_radius` (copied into node metas by `VK.spawn`).
- Two-wheelers: `godot.balance` (`kp`, `kd`, `max_lean_deg`, `hold_speed_ms`, `hold_gain`).
- `sim_check`: what the headless test measured with exactly this code.

## 7. Measured with the kit (headless Godot 4.8, flat ground, 60 Hz, no driver mass)

- Acceleration: every vehicle within ±0.3 s of its real 0-100 (or 0-60 for heavy vehicles); top speed within 2 % (limiter).
- Braking (full brake): class targets met within 5 %: sports 1.0 g, cars 0.85 g, SUVs/pickups 0.8 g, vans 0.75 g, old cars 0.65–0.7 g, trucks 0.5–0.6 g, bus 0.5 g, motorbikes 0.85–0.97 g, scooter 0.72 g.
- Reverse: capped at 24 km/h (trucks/bus 11–19 km/h: traction-limited at low force, fine).
- Stability: all 38 drivable vehicles end upright after accel/brake/reverse; minimum `up.y` 1.0 for 4+ wheels.
- Two-wheelers with `balance_step`: stay up in an 8 s slalom at speed, lean into turns (8–20°), roll follows the target at about half its amplitude (stable; higher gains made the bike oscillate and fall — tested). They stand upright when parked (`vehicles_idle`).

## 8. Seat / door calibration (task 3) — how and limits

Measured on the GLBs with vertical ray columns at the driver position, relative to the Logan measured the same way
(`scripts/seat_calib.py`, results in `cfg/seat_calib.json`, X-ray checks in `previews/seats/`):
- Logan reference: rig root is 0.733 m below the measured cushion, door spot 0.286 m outside the body side, seat x = 0.466 × body half-width.
- Cars: cushion = inner roof − 0.733 m (the Logan's headroom, so the rig's head fits like in the Logan), max 0.95 m.
- Vans: seat surface found in the ray column (Sprinter 1.25 m, bukhanka 1.00 m) or roof − 0.90 m.
- Trucks: seat surface found in the cab (1.16–1.52 m) or 1.60 m for the hollow Scania cab. Bus: 0.95 m.
- Fore-aft: cars 1.47 m behind the front axle (Logan, scaled by wheelbase); forward-control vans/cab-over trucks over the front axle; bus 1.15 m behind the front face.
- Door spot: ≥ 0.25 m outside the collision box (Logan value), on the ground, level with the seat.
- **Limits:** high cabs (trucks, bus, Sprinter, bukhanka) use the Logan `sit_in` lerp, so the rider rises from the ground to a 1.2–1.6 m seat (a climb-in clip would look better). Two-wheelers have a straddle seat but the car door sequence does not suit them (needs mount/dismount clips). Fine-tune per vehicle in-game with the `--carside` camera hook if something clips.

## 9. Pipeline order (if vehicles are added or changed)

`scripts/run_all.sh <id>` → `scripts/liveries.py <id>` → `scripts/run_all.sh <id>` → `scripts/gen_vehicles_json.py` (keeps calibrated values) →
`scripts/calibrate.py` (engine/damping) → `scripts/seat_calib.py -- <id>` → `scripts/merge_seats.py` → `scripts/calibrate_brakes.py` →
headless check: `cd godot_test && godot --headless --fixed-fps 60 --path . res://kit_test.tscn -- <id>` (copy `out/vehicles.json` and the kit into `godot_test/vehicles/` first).
