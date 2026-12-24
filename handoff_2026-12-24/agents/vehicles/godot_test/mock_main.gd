extends Node3D
const SEAT := Vector3(0.37, -0.03, -0.12)
const DOOR := Vector3(1.08, 0.0, -0.12)
const PEDAL := Vector3(0.0, 0.40, 0.62)
const LOGAN_FORCE := 1630.0
const LOGAN_TOP_KMH := 160.0
var car: VehicleBody3D
var in_car := false
var car_steer := 0.0
var model: Node
func load_model(path: String) -> Node3D:
	return (load(path) as PackedScene).instantiate()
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

func car_stability(dt: float) -> void:
	var up := car.global_basis.y
	if car.has_meta("balance"): VK.balance_step(car, dt)                  # two-wheelers: lean/upright controller
	else: car.apply_torque(up.cross(Vector3.UP) * 8.2 * car.mass - car.angular_velocity * Vector3(1, 0, 1) * 0.82 * car.mass)

func drive(input: Vector2, dt: float) -> void:
	var v := car.linear_velocity.dot(car.global_basis.z)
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
