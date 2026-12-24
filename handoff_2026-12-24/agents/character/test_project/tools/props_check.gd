extends SceneTree
## Seat check: each seat prop type in its mesh-local orientation, red slab = measured seat height, green bar = computed front.
func _initialize() -> void: _run.call_deferred()
func _run() -> void:
	var types: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://scratch/seat_types.json"))
	var w := Node3D.new(); root.add_child(w); Bench.environment(w)
	var props: Node = (load("res://scratch/hospital_props.glb") as PackedScene).instantiate()
	var x := 0.0
	var red := StandardMaterial3D.new(); red.albedo_color = Color(1, 0.1, 0.1); red.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var grn := StandardMaterial3D.new(); grn.albedo_color = Color(0.1, 1, 0.2); grn.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for t in types:
		var src: MeshInstance3D = null
		for mi in props.find_children("PR_" + t + "*", "MeshInstance3D", true, false):
			src = mi; break
		if src == null: continue
		var k := types.keys().find(t); var pos := Vector3((k % 4) * 2.4, 0, -(k / 4) * 2.6)
		var m := MeshInstance3D.new(); m.mesh = src.mesh; m.scale = src.scale; w.add_child(m); m.position = pos
		for i in src.mesh.get_surface_count(): m.set_surface_override_material(i, src.get_active_material(i))
		var d: Dictionary = types[t]; var fr := Vector3(d["front_local"][0], d["front_local"][1], d["front_local"][2])
		var slab := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(0.3, 0.01, 0.3); slab.mesh = bm; slab.material_override = red
		w.add_child(slab); slab.position = pos + Vector3(0, float(d["seat_h"]), 0)
		var bar := MeshInstance3D.new(); var bb := BoxMesh.new(); bb.size = Vector3(0.04, 0.04, 0.7); bar.mesh = bb; bar.material_override = grn
		w.add_child(bar); bar.position = pos + Vector3(0, float(d["seat_h"]), 0) + fr * 0.55; bar.look_at(bar.position + fr + Vector3(0, 0.0001, 0))
		var lb := Label3D.new(); lb.text = "%s %.2f" % [t, float(d["seat_h"])]; lb.font_size = 36; lb.position = pos + Vector3(0, 1.35, 0); lb.billboard = BaseMaterial3D.BILLBOARD_ENABLED; w.add_child(lb)
		x += 2.8
	var cam := Camera3D.new(); w.add_child(cam); cam.fov = 40
	cam.position = Vector3(3.6, 3.4, 5.2); cam.look_at(Vector3(3.6, 0.3, -1.3)); cam.current = true
	for i in 4: await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]); print("DONE"); quit()
