extends Node3D
# Headless test of vehicle_kit.gd exactly as main.gd would use it: spawn -> drive_step (+ stability/balance) ->
# measures 0-100 (or 0-60), top speed, braking 80->0, reverse, and for two-wheelers a slalom (lean tracking, no fall).
const VK := preload("res://vehicles/vehicle_kit.gd")
const OUT := "/home/claude/agents/vehicles/out/"
var ids: Array = []; var cur := -1; var vb: VehicleBody3D; var t := 0.0; var phase := ""; var steer := 0.0
var r := {}; var results := {}; var spec: Dictionary

func _ready() -> void:
	var only := OS.get_cmdline_user_args()
	for k in VK.db().keys():
		if float(VK.spec(k)["godot"]["engine_force"]) > 0.0 and (only.is_empty() or k in only): ids.append(k)
	var ground := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(40000, 1, 40000)
	cs.shape = bs; cs.position = Vector3(0, -0.5, 0); ground.add_child(cs); add_child(ground)
	next()

func glb(id: String) -> Node3D:
	var doc := GLTFDocument.new(); var st := GLTFState.new(); doc.append_from_file(OUT + id + ".glb", st)
	return doc.generate_scene(st) as Node3D

func next() -> void:
	if vb: vb.queue_free(); vb = null
	cur += 1
	if cur >= ids.size(): print("KIT ", JSON.stringify(results)); get_tree().quit(); return
	var id: String = ids[cur]; spec = VK.spec(id)
	vb = VK.spawn(self, id, glb(id), Vector3(0, 0.3, 0), 0.0)
	t = 0.0; steer = 0.0; phase = "accel"
	r = {"t_ref": -1.0, "vmax": 0.0, "min_up": 1.0, "brake_m": -1.0, "rev_kmh": 0.0, "lean_err_deg": 0.0, "max_lean_deg": 0.0,
		"seat": vb.get_meta("seat", null) != null, "bike": VK.is_bike(vb)}
	results[id] = r

func _physics_process(dt: float) -> void:
	if vb == null: return
	t += dt
	var v := vb.linear_velocity.dot(vb.global_basis.z); var kmh := v * 3.6
	var bike := VK.is_bike(vb)
	if bike: VK.balance_step(vb, dt)
	else: VK.stability_step(vb)
	r["min_up"] = minf(r["min_up"], vb.global_basis.y.y)
	var ref := 100.0 if spec["accel_0_100_s"] != null else 60.0
	match phase:
		"accel":
			steer = VK.drive_step(vb, 1.0 if t > 0.5 else 0.0, 0.0, steer, dt)
			if r["t_ref"] < 0 and kmh >= ref: r["t_ref"] = snappedf(t - 0.5, 0.1)
			r["vmax"] = maxf(r["vmax"], snappedf(kmh, 1))
			if t > 75.0 or (kmh > float(spec["top_speed_kmh"]) * 0.995 and r["t_ref"] > 0): phase = "slalom" if bike else "to80"; t = 0.0
		"slalom":                                                    # bikes: weave at speed, lean must follow the target
			var s_in := 0.6 * sin(t * 1.6)
			steer = VK.drive_step(vb, 0.4, s_in, steer, dt)
			var roll := rad_to_deg(asin(clampf(vb.global_basis.x.y, -1.0, 1.0)))
			r["max_lean_deg"] = maxf(r["max_lean_deg"], snappedf(absf(roll), 0.1))
			r["lean_err_deg"] = maxf(r["lean_err_deg"], snappedf(absf(roll - rad_to_deg(float(vb.get_meta("lean_target", 0.0)))), 0.1))
			if t > 8.0: phase = "to80"; t = 0.0
		"to80":                                                      # reach min(80, 0.85 x top) km/h, then brake fully
			var vt := minf(80.0, 0.85 * float(spec["top_speed_kmh"]))
			steer = VK.drive_step(vb, 1.0 if kmh < vt else 0.0, 0.0, steer, dt)
			if (kmh >= vt and t > 1.0) or t > 60.0: phase = "brake"; t = 0.0; r["_x0"] = vb.global_position; r["v0_kmh"] = snappedf(kmh, 0.1)
		"brake":
			steer = VK.drive_step(vb, -1.0, 0.0, steer, dt)
			if kmh < 0.5:
				r["brake_m"] = snappedf((vb.global_position - (r["_x0"] as Vector3)).length(), 0.1); r.erase("_x0"); phase = "reverse"; t = 0.0
				var v0 := float(r["v0_kmh"]) / 3.6
				r["decel_g"] = snappedf(v0 * v0 / (2.0 * maxf(float(r["brake_m"]), 0.1)) / 9.81, 0.01)
			elif t > 30.0: r["brake_m"] = 999.0; phase = "reverse"; t = 0.0
		"reverse":
			steer = VK.drive_step(vb, -1.0, 0.0, steer, dt)
			r["rev_kmh"] = minf(r["rev_kmh"], snappedf(kmh, 1))
			if t > 8.0: r["upright_end"] = vb.global_basis.y.y > 0.8; next()
