extends Node3D
# Loads each normalised vehicle GLB at runtime, checks the node convention, builds a VehicleBody3D from vehicles.json
# (same recipe as main.gd make_car) and measures 0-100 (or 0-60) and top speed on a flat plane with full throttle.
const DIR := "/home/claude/agents/vehicles/out/"
var specs: Dictionary
var ids: Array = []
var cur := -1
var vb: VehicleBody3D
var t := 0.0
var t_ref := -1.0
var vmax := 0.0
var spec: Dictionary
var results := {}

func _ready() -> void:
	specs = JSON.parse_string(FileAccess.get_file_as_string(DIR + "vehicles.json"))["vehicles"]
	var only := OS.get_cmdline_user_args()
	for k in specs.keys():
		if specs[k]["godot"]["engine_force"] > 0 and (only.is_empty() or k in only): ids.append(k)
	var ground := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(20000, 1, 20000)
	cs.shape = bs; cs.position = Vector3(0, -0.5, 0); ground.add_child(cs); add_child(ground)
	next()

func load_glb(path: String) -> Node3D:
	var doc := GLTFDocument.new(); var st := GLTFState.new()
	if doc.append_from_file(path, st) != OK: return null
	return doc.generate_scene(st) as Node3D

func next() -> void:
	if vb: vb.queue_free(); vb = null
	cur += 1
	if cur >= ids.size():
		print("RESULTS ", JSON.stringify(results)); get_tree().quit(); return
	var id: String = ids[cur]; spec = specs[id]; var g: Dictionary = spec["godot"]
	var m := load_glb(DIR + id + ".glb")
	if m == null: print("FAIL load ", id); next(); return
	# convention checks
	var wn: Array = []
	for w in m.find_children("Wheel_*", "", true, false): wn.append(String(w.name))
	var aabb := AABB()
	for mi in m.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (mi as MeshInstance3D).global_transform * (mi as MeshInstance3D).get_aabb() if false else (mi as MeshInstance3D).transform * (mi as MeshInstance3D).get_aabb()
		aabb = b if aabb.size == Vector3.ZERO else aabb.merge(b)
	var front_ok := true
	for w in m.find_children("Wheel_F*", "", true, false):
		if (w as Node3D).position.z <= 0: front_ok = false
	vb = VehicleBody3D.new(); vb.mass = g["mass"]
	vb.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; vb.linear_damp = g["linear_damp"]
	vb.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; vb.center_of_mass = Vector3(g["center_of_mass"][0], g["center_of_mass"][1], g["center_of_mass"][2])
	vb.position = Vector3(0, 0.3, 0); vb.add_child(m)
	var c := CollisionShape3D.new(); var bx := BoxShape3D.new(); var cb: Dictionary = g["collision_box"]
	bx.size = Vector3(cb["size"][0], cb["size"][1], cb["size"][2]); c.shape = bx; c.position = Vector3(0, cb["centre"][1], 0); vb.add_child(c)
	add_child(vb)
	var wp: Dictionary = g["wheel"]
	for wd in g["wheels"]:
		var w := m.find_child(wd["node"], true, false) as Node3D
		var vw := VehicleWheel3D.new()
		vw.position = w.position + Vector3(0, wp["rest_length"], 0)
		vw.wheel_radius = wd["radius"]; vw.wheel_rest_length = wp["rest_length"]; vw.suspension_travel = wp["suspension_travel"]
		vw.suspension_stiffness = wp["suspension_stiffness"]; vw.suspension_max_force = wp["suspension_max_force"]
		vw.damping_compression = wp["damping_compression"]; vw.damping_relaxation = wp["damping_relaxation"]
		vw.wheel_friction_slip = wp["friction_slip"]; vw.wheel_roll_influence = wp["roll_influence"]
		vw.use_as_steering = wd["steering"]; vw.use_as_traction = wd["traction"]
		vb.add_child(vw); w.reparent(vw, false); w.position = Vector3.ZERO; w.rotation = Vector3.ZERO
	results[id] = {"wheels": wn.size(), "front_pos_z": front_ok, "aabb_y0": snappedf(aabb.position.y, 0.01), "len": snappedf(aabb.size.z, 0.01), "wid": snappedf(aabb.size.x, 0.01)}
	t = 0.0; t_ref = -1.0; vmax = 0.0

func _physics_process(dt: float) -> void:
	if vb == null: return
	t += dt
	var g: Dictionary = spec["godot"]
	var v := vb.linear_velocity.dot(vb.global_basis.z)
	var kmh := v * 3.6
	var top: float = spec["top_speed_kmh"]
	# limiter recommended in vehicles.json: fade force between 0.9 and 1.0 x top speed
	var fade: float = clamp((top * 1.02 - kmh) / (0.04 * top), 0.0, 1.0)
	vb.engine_force = g["engine_force"] * fade if t > 0.5 else 0.0
	var ref := 100.0 if spec["accel_0_100_s"] != null else 60.0
	if t_ref < 0 and kmh >= ref: t_ref = t - 0.5
	vmax = max(vmax, kmh)
	var up := vb.global_basis.y.y
	if t > 70.0 or up < 0.3:
		var r: Dictionary = results[spec.get("glb", "").get_basename()]
		r["t_ref"] = snappedf(t_ref, 0.1); r["ref"] = ref; r["target"] = spec["accel_0_100_s"] if ref == 100.0 else spec["accel_0_60_s"]
		r["vmax"] = snappedf(vmax, 1); r["top"] = top; r["upright"] = up > 0.3
		next()
