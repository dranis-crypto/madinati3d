extends Node3D
const VK := preload("res://vehicles/vehicle_kit.gd")
var vb: VehicleBody3D; var t := 0.0; var steer := 0.0; var id := "moto_z1000"
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); if not a.is_empty(): id = a[0]
	var ground := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(40000, 1, 40000)
	cs.shape = bs; cs.position = Vector3(0, -0.5, 0); ground.add_child(cs); add_child(ground)
	var doc := GLTFDocument.new(); var st := GLTFState.new(); doc.append_from_file("/home/claude/agents/vehicles/out/" + id + ".glb", st)
	vb = VK.spawn(self, id, doc.generate_scene(st) as Node3D, Vector3(0, 0.3, 0), 0.0)
func _physics_process(dt: float) -> void:
	t += dt; VK.balance_step(vb, dt)
	var kmh := vb.linear_velocity.dot(vb.global_basis.z) * 3.6
	var s_in := 0.0 if t < 6.0 else 0.6 * sin((t - 6.0) * 1.6)
	steer = VK.drive_step(vb, 1.0 if kmh < 50.0 else 0.2, s_in, steer, dt)
	if int(t * 60) % 15 == 0 and t > 5.5:
		print("t=%.2f kmh=%.0f steer=%.3f roll=%.1f target=%.1f up=%.2f" % [t, kmh, vb.steering, rad_to_deg(asin(clampf(vb.global_basis.x.y, -1, 1))), rad_to_deg(float(vb.get_meta("lean_target", 0.0))), vb.global_basis.y.y])
	if t > 11.0: get_tree().quit()
