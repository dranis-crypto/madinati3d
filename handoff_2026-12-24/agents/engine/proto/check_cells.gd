extends SceneTree
## Structural check of imported cells + dump of vertex data for a normals comparison (tools/cmp_normals.py).
## Run: nice -n 10 godot --headless --path . --script res://check_cells.gd

func dump(mesh: Mesh, tag: String) -> void:
	for s in mesh.get_surface_count():
		var arr := mesh.surface_get_arrays(s)
		var name := mesh.surface_get_material(s).resource_name if mesh.surface_get_material(s) else "none"
		var f := FileAccess.open("res://dump/%s_%s.bin" % [tag, name], FileAccess.WRITE)
		var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var nor: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		var uv: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV]
		f.store_32(pos.size())
		f.store_buffer(pos.to_byte_array()); f.store_buffer(nor.to_byte_array()); f.store_buffer(uv.to_byte_array())

func walk(n: Node, depth := 0) -> void:
	var extra := ""
	if n is MeshInstance3D:
		var m := (n as MeshInstance3D).mesh
		var names := []
		for i in m.get_surface_count():
			var mt := m.surface_get_material(i)
			var t := ""
			if mt is BaseMaterial3D and (mt as BaseMaterial3D).albedo_texture: t = "[" + (mt as BaseMaterial3D).albedo_texture.resource_path.get_file() + "]"
			names.append((mt.resource_name if mt else "none") + t)
		extra = str(names)
	if n is CollisionShape3D:
		var sh := (n as CollisionShape3D).shape
		extra = "%s faces=%d backface=%s" % [sh.get_class(), (sh as ConcavePolygonShape3D).get_faces().size() / 3 if sh is ConcavePolygonShape3D else -1, (sh as ConcavePolygonShape3D).backface_collision if sh is ConcavePolygonShape3D else false]
	print("  ".repeat(depth), n.name, " <", n.get_class(), "> ", extra)
	for c in n.get_children(): walk(c, depth + 1)

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute("res://dump")
	for p in ["res://world/tokyo/cells/v_0_-1.glb", "res://world/tokyo/cells/c_0_-2.glb"]:
		print(p); var n: Node = (load(p) as PackedScene).instantiate(); walk(n, 1); n.free()
	# normals comparison data: original b11 vs all visual cells whose AABB lies inside b11's footprint
	var o: Node = (load("res://world/tokyo/b11.glb") as PackedScene).instantiate()
	dump((o.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh, "orig"); o.free()
	var man: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://world/tokyo/cells/cells.json"))
	var k := 0
	for c in man["visual"]:
		var id: Array = c["id"]
		if id[0] >= -2 and id[0] <= 1 and id[1] >= -2 and id[1] <= 1:     # cells inside b11 (x,z in -500..500)
			var n: Node = (load(c["path"]) as PackedScene).instantiate()
			var b := n.find_child("Buildings", true, false) as MeshInstance3D
			if b: dump(b.mesh, "cell%d" % k); k += 1
			n.free()
	print("dumped cells: ", k)
	quit()
