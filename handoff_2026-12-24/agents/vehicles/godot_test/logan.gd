extends Node3D
# main.gd's Logan recipe (engine_force 3200 on 2 front traction wheels, default project damping) -> measured 0-100 / top speed
var vb: VehicleBody3D; var t := 0.0; var t100 := -1.0; var vmax := 0.0
func _ready() -> void:
	var ground := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(20000, 1, 20000)
	cs.shape = bs; cs.position = Vector3(0, -0.5, 0); ground.add_child(cs); add_child(ground)
	var doc := GLTFDocument.new(); var st := GLTFState.new(); doc.append_from_file("/home/claude/agents/vehicles/ref/car_logan.glb", st)
	var m := doc.generate_scene(st) as Node3D
	vb = VehicleBody3D.new(); vb.mass = 1100.0; vb.position = Vector3(0, 0.6, 0)
	vb.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; vb.center_of_mass = Vector3(0, 0.28, 0); vb.add_child(m)
	var c := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(1.66, 0.95, 4.2); c.shape = bx; c.position = Vector3(0, 0.82, 0); vb.add_child(c)
	add_child(vb)
	for w in m.find_children("Wheel_*", "", true, false):
		var vw := VehicleWheel3D.new(); var front: bool = (w as Node3D).name.contains("_F")
		vw.position = (w as Node3D).position + Vector3(0, 0.12, 0)
		vw.wheel_radius = 0.312; vw.wheel_rest_length = 0.12; vw.suspension_travel = 0.18
		vw.suspension_stiffness = 45.0; vw.suspension_max_force = 9000.0; vw.damping_compression = 2.2; vw.damping_relaxation = 2.8
		vw.wheel_friction_slip = 2.2; vw.wheel_roll_influence = 0.03; vw.use_as_steering = front; vw.use_as_traction = front
		vb.add_child(vw); (w as Node3D).reparent(vw, false); (w as Node3D).position = Vector3.ZERO; (w as Node3D).rotation = Vector3.ZERO
func _physics_process(dt: float) -> void:
	t += dt; var kmh := vb.linear_velocity.dot(vb.global_basis.z) * 3.6
	vb.engine_force = 3200.0 if t > 0.5 else 0.0
	if t100 < 0 and kmh >= 100.0: t100 = t - 0.5
	vmax = max(vmax, kmh)
	if t > 90.0: print("LOGAN 0-100 ", snappedf(t100, 0.1), " s, vmax ", snappedf(vmax, 1), " km/h"); get_tree().quit()
