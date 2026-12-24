extends SceneTree
## Baseline: replicates main.gd tokyo() + city_roads() (sync load, tk_mat, runtime create_trimesh_shape).
## Run: nice -n 10 godot --headless --path . --script res://bench_baseline.gd
## Headless uses the dummy renderer, so GPU mesh/texture memory is NOT counted; CPU-side + physics is.

const TILES := ["00", "01", "02", "10", "11", "12", "20", "21", "22"]
var mats := {}

static func rss_mb() -> float:
	var f := FileAccess.open("/proc/self/status", FileAccess.READ)
	while f and not f.eof_reached():
		var l := f.get_line()
		if l.begins_with("VmRSS:"): return l.split(":")[1].strip_edges().split(" ")[0].to_float() / 1024.0
	return -1.0

static func mem() -> String:
	return "static=%.1f MB rss=%.1f MB" % [OS.get_static_memory_usage() / 1048576.0, rss_mb()]

func tk_mat(name: String) -> StandardMaterial3D:
	if mats.has(name): return mats[name]
	var src := {"F001": "Facade001", "F006": "Facade006", "F017": "Facade017", "F021A": "Facade021A", "F022A": "Facade022A",
		"F023A": "Facade023A", "F024A": "Facade024A", "F025A": "Facade025A", "Roof": "Concrete034", "Ground": "Asphalt012"}
	var m := StandardMaterial3D.new()
	m.albedo_texture = load("res://tex/plateau/%s_Color.jpg" % src.get(name, "Concrete034"))
	mats[name] = m
	return m

func _initialize() -> void:
	print("inheriters: ", ClassDB.get_inheriters_from_class("PhysicsServer3D"))
	print("physics engine setting: ", ProjectSettings.get_setting("physics/3d/physics_engine"), "  server: ", PhysicsServer3D.get_class())
	print("start  ", mem())
	var world := Node3D.new(); root.add_child(world)
	var t_load := 0.0; var t_col := 0.0; var tris := 0
	var t0 := Time.get_ticks_usec()
	for t in TILES:
		for kind in ["g", "b"]:
			var path := "res://world/tokyo/%s%s.glb" % [kind, t]
			var a := Time.get_ticks_usec()
			var n: Node3D = (load(path) as PackedScene).instantiate(); world.add_child(n)
			for mi in n.find_children("*", "MeshInstance3D", true, false):
				var mesh: Mesh = (mi as MeshInstance3D).mesh
				for i in mesh.get_surface_count():
					var mat := mesh.surface_get_material(i)
					(mi as MeshInstance3D).set_surface_override_material(i, tk_mat(mat.resource_name if mat else "Roof"))
			var b := Time.get_ticks_usec(); t_load += (b - a) / 1e6
			for mi in n.find_children("*", "MeshInstance3D", true, false):
				if "--nocol" in OS.get_cmdline_user_args(): break
				var mesh: Mesh = (mi as MeshInstance3D).mesh
				var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = mesh.create_trimesh_shape()
				tris += (cs.shape as ConcavePolygonShape3D).get_faces().size() / 3
				sb.add_child(cs); (mi as MeshInstance3D).add_child(sb)
			var c := Time.get_ticks_usec(); t_col += (c - b) / 1e6
			print("  %s%s load %.2fs col %.2fs  %s" % [kind, t, (b - a) / 1e6, (c - b) / 1e6, mem()])
	# roads (city_roads)
	var a2 := Time.get_ticks_usec()
	var r: Node3D = (load("res://world/tokyo/roads/midtown_roads.glb") as PackedScene).instantiate(); world.add_child(r)
	var c2: Node3D = (load("res://world/tokyo/roads/midtown_roads_col.glb") as PackedScene).instantiate()
	for cm in c2.find_children("*", "MeshInstance3D", true, false):
		var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = (cm as MeshInstance3D).mesh.create_trimesh_shape()
		sb.add_child(cs); world.add_child(sb)
	c2.free()
	print("  roads %.2fs  %s" % [(Time.get_ticks_usec() - a2) / 1e6, mem()])
	print("TOTAL %.2fs (load+mat %.2fs, trimesh %.2fs), collision tris %d   %s" % [(Time.get_ticks_usec() - t0) / 1e6, t_load, t_col, tris, mem()])
	await physics_frame; await physics_frame
	var a3 := Time.get_ticks_usec()
	await physics_frame
	print("first physics frames done (+%.3fs) %s" % [(Time.get_ticks_usec() - a3) / 1e6, mem()])
	world.queue_free()
	await process_frame; await process_frame
	print("after free  ", mem())
	quit()
