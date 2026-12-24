extends SceneTree
func _initialize() -> void:
	var w := Node3D.new(); root.add_child(w)
	for p in ["res://world/tokyo/cells/c_-6_9.glb", "res://world/tokyo/cells/c_-6_8.glb", "res://world/tokyo/cells/c_-4_9.glb", "res://world/tokyo/cells/c_0_-2.glb"]:
		var t0 := Time.get_ticks_usec()
		ResourceLoader.load_threaded_request(p)
		while ResourceLoader.load_threaded_get_status(p) == ResourceLoader.THREAD_LOAD_IN_PROGRESS: OS.delay_usec(500)
		var ps: PackedScene = ResourceLoader.load_threaded_get(p)
		var t1 := Time.get_ticks_usec()
		var n := ps.instantiate()
		var t2 := Time.get_ticks_usec()
		w.add_child(n)
		var t3 := Time.get_ticks_usec()
		await physics_frame
		var t4 := Time.get_ticks_usec()
		n.free()
		var t5 := Time.get_ticks_usec()
		print("%s %s: thread load %.1f ms | instantiate %.1f ms | add_child %.1f ms | next physics frame %.1f ms | free %.1f ms" % [ProjectSettings.get_setting("physics/3d/physics_engine"), p.get_file(), (t1-t0)/1000.0, (t2-t1)/1000.0, (t3-t2)/1000.0, (t4-t3)/1000.0, (t5-t4)/1000.0])
	quit()
