# vehicle_kit.gd - data-driven vehicles for Madinati3D (Godot 4.8): spawn from vehicles.json, drive, two-wheeler balance.
# Copy to res://vehicles/vehicle_kit.gd together with res://vehicles/vehicles.json and res://vehicles/<id>.glb.
# All values come from vehicles.json (calibrated in headless Godot 4.8 against real-world 0-100 / top speed).
# Conventions (same as car_logan.glb): +Z forward, +X = driver/left side, origin on the ground.
extends RefCounted

const DB_PATH := "res://vehicles/vehicles.json"
const GLB_DIR := "res://vehicles/"
const GLASS_WORDS := ["glass", "glas", "window", "vitre", "vidrio", "okno"]
const REVERSE_TOP_KMH := 25.0

static var _db: Dictionary = {}

static func db() -> Dictionary:
	if _db.is_empty():
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(DB_PATH))
		_db = (j as Dictionary)["vehicles"] if j is Dictionary else {}
	return _db

static func spec(id: String) -> Dictionary:
	return db().get(id, {})

static func v3(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))

static func is_bike(vb: VehicleBody3D) -> bool:
	return vb.has_meta("balance")

## Builds the vehicle, adds it to `parent` and returns it. `model` = the instantiated GLB (main.load_model(GLB_DIR + id + ".glb")).
static func spawn(parent: Node, id: String, model: Node3D, pos: Vector3, ry: float) -> VehicleBody3D:
	var s := spec(id)
	assert(not s.is_empty(), "vehicle_kit: unknown vehicle id " + id)
	var g: Dictionary = s["godot"]
	var vb := VehicleBody3D.new(); vb.name = id
	vb.mass = float(g["mass"]); vb.position = pos; vb.rotation.y = ry
	vb.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; vb.linear_damp = float(g["linear_damp"])
	vb.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; vb.center_of_mass = v3(g["center_of_mass"])
	vb.add_child(model)
	fix_materials(model)
	var cb: Dictionary = g["collision_box"]
	var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = v3(cb["size"])
	cs.shape = bx; cs.position = v3(cb["centre"]); vb.add_child(cs)
	parent.add_child(vb)
	var wp: Dictionary = g["wheel"]
	for wd: Dictionary in g["wheels"]:
		var w := model.find_child(String(wd["node"]), true, false) as Node3D
		if w == null: continue
		var vw := VehicleWheel3D.new(); vw.name = "VW_" + String(wd["node"])
		vw.position = w.position + Vector3(0, float(wp["rest_length"]), 0)
		vw.wheel_radius = float(wd["radius"]); vw.wheel_rest_length = float(wp["rest_length"])
		vw.suspension_travel = float(wp["suspension_travel"]); vw.suspension_stiffness = float(wp["suspension_stiffness"])
		vw.suspension_max_force = float(wp["suspension_max_force"])
		vw.damping_compression = float(wp["damping_compression"]); vw.damping_relaxation = float(wp["damping_relaxation"])
		vw.wheel_friction_slip = float(wp["friction_slip"]); vw.wheel_roll_influence = float(wp["roll_influence"])
		vw.use_as_steering = bool(wd["steering"]); vw.use_as_traction = bool(wd["traction"])
		vb.add_child(vw)
		w.reparent(vw, false); w.position = Vector3.ZERO; w.rotation = Vector3.ZERO
	# per-vehicle seat / door / pedals / steering wheel (replace main.gd SEAT / DOOR; see INTEGRATION.md)
	vb.set_meta("vid", id)
	var st: Dictionary = g.get("seat", {})
	if not st.is_empty():
		vb.set_meta("seat", v3(st["seat"])); vb.set_meta("door", v3(st["door"])); vb.set_meta("pedal", v3(st["pedal"]))
		if st.get("wheel_centre") != null:
			vb.set_meta("wheel_centre", v3(st["wheel_centre"]))
			vb.set_meta("wheel_tilt", deg_to_rad(float(st.get("wheel_tilt_deg", 24.0)))); vb.set_meta("wheel_radius", float(st.get("wheel_radius", 0.185)))
	if g.has("balance"): vb.set_meta("balance", g["balance"])
	vb.set_meta("door_node", model.find_child("Door_FL", true, false))     # none of the current GLBs has an opening door -> null
	return vb

## Glass: alpha blend, two-sided. Livery decals are alpha-scissor in the GLB already.
static func fix_materials(model: Node3D) -> void:
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var mat := mesh.surface_get_material(i) as BaseMaterial3D
			if mat == null: continue
			var n := mat.resource_name.to_lower()
			var glass := false
			for wd in GLASS_WORDS: glass = glass or n.contains(wd)
			if glass or (mi as Node).name.begins_with("Glass"):
				mat = mat.duplicate(); mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mat.cull_mode = BaseMaterial3D.CULL_DISABLED
				(mi as MeshInstance3D).set_surface_override_material(i, mat)

## One drive step. thr: +1 gas .. -1 brake/reverse (main.gd: -input.y). steer_in: +1 = right (main.gd: input.x).
## Returns the new smoothed steering value (store it in main.gd car_steer).
static func drive_step(vb: VehicleBody3D, thr: float, steer_in: float, cur_steer: float, dt: float) -> float:
	var s := spec(String(vb.get_meta("vid")))
	var g: Dictionary = s["godot"]
	var v := vb.linear_velocity.dot(vb.global_basis.z)          # m/s, + = forward
	var kmh := v * 3.6
	var top := float(s["top_speed_kmh"])
	var ef := float(g["engine_force"]); var br := float(g["brake"])
	vb.brake = 0.0
	if thr > 0.05:
		if v > -0.5:
			vb.engine_force = ef * thr * clampf((top * 1.02 - kmh) / (0.04 * top), 0.0, 1.0)   # limiter used by the calibration
		else:
			vb.engine_force = 0.0; vb.brake = br * 0.8                     # rolling backwards: brake before going forward
	elif thr < -0.05:
		if v > 0.8:
			vb.engine_force = 0.0; vb.brake = br * -thr                     # brake first
		else:
			vb.engine_force = float(g["reverse_force"]) * thr * clampf((REVERSE_TOP_KMH + kmh) / 5.0, 0.0, 1.0)   # then reverse (<= 25 km/h)
	else:
		vb.engine_force = 0.0; vb.brake = float(g["engine_brake"])           # engine braking
	var smax := float(g["steer_max_rad"]); var smin := float(g["steer_min_rad"])
	var max_st := lerpf(smax, smin, clampf(absf(v) / float(g["steer_speed_ref_ms"]), 0.0, 1.0))
	if g.has("balance"):
		# two-wheelers: never steer more than the lean the rider can hold at this speed (80 % of max_lean_deg)
		var wb := absf(float(g["wheels"][0]["pos"][2]) - float(g["wheels"][1]["pos"][2]))
		var ml := deg_to_rad(float(g["balance"]["max_lean_deg"])) * 0.8
		max_st = minf(max_st, atan(tan(ml) * wb * 9.81 / maxf(v * v, 1.0)))
	var ns := move_toward(cur_steer, -steer_in * max_st, 2.5 * dt * smax / 0.6)   # same feel as the Logan (0.6 rad at 2.5 rad/s)
	vb.steering = ns
	return ns

## Two-wheelers: keep the bike up and lean it into turns (call every physics frame instead of main.gd car_stability()).
static func balance_step(vb: VehicleBody3D, dt: float) -> void:
	var b: Dictionary = vb.get_meta("balance")
	var g: Dictionary = spec(String(vb.get_meta("vid")))["godot"]
	var fwd := vb.global_basis.z
	var v := vb.linear_velocity.dot(fwd)
	var roll := asin(clampf(vb.global_basis.x.y, -1.0, 1.0))      # + = leaning right (the left side, +X, goes up)
	var rate := vb.angular_velocity.dot(fwd)                       # + = rolling to the right
	var kp := float(b["kp"]); var kd := float(b["kd"])
	var target := 0.0
	if absf(v) < float(b["hold_speed_ms"]):
		kp *= float(b["hold_gain"])                                   # walking pace / parked: stay upright (kickstand)
	else:
		var wb := absf(float(g["wheels"][0]["pos"][2]) - float(g["wheels"][1]["pos"][2]))
		target = atan(v * v * tan(-vb.steering) / (maxf(wb, 0.5) * 9.81))    # steering < 0 = right turn -> lean right
		var ml := deg_to_rad(float(b["max_lean_deg"]))
		target = clampf(target, -ml, ml)
	vb.apply_torque(fwd * vb.mass * (kp * (target - roll) - kd * rate))
	vb.set_meta("lean_target", target)

## Cars/trucks: main.gd car_stability() scaled by mass (the Logan's 9000 / 900 are 8.2 / 0.82 per kg). Not for two-wheelers.
static func stability_step(vb: VehicleBody3D) -> void:
	var up := vb.global_basis.y
	vb.apply_torque(up.cross(Vector3.UP) * 8.2 * vb.mass - vb.angular_velocity * Vector3(1, 0, 1) * 0.82 * vb.mass)
