extends SceneTree
## Streaming benchmark + leak test for world_streamer.gd.
## Run: nice -n 10 godot --headless --path . --script res://bench_stream.gd [-- --nodrive]
## Engine.max_fps = 60 so threaded loading competes with "real" frames, like on a phone.

const WorldStreamerScript := preload("res://world_streamer.gd")
var mats := {}

static func mem_mb() -> float:
	return OS.get_static_memory_usage() / 1048576.0

func tk_mat(name: String) -> StandardMaterial3D:
	if mats.has(name): return mats[name]
	var src := {"F001": "Facade001", "F006": "Facade006", "F017": "Facade017", "F021A": "Facade021A", "F022A": "Facade022A",
		"F023A": "Facade023A", "F024A": "Facade024A", "F025A": "Facade025A", "Roof": "Concrete034", "Ground": "Asphalt012"}
	var m := StandardMaterial3D.new()
	m.albedo_texture = load("res://tex/plateau/%s_Color.jpg" % src.get(name, "Concrete034"))
	mats[name] = m
	return m

func hook(node_name: String, src: Material) -> Material:
	if node_name.begins_with("Roads"):
		var key := "road:" + (src.resource_name if src else "")
		if not mats.has(key):
			var mt := (src as BaseMaterial3D).duplicate() as BaseMaterial3D
			mt.roughness = 0.88 if src.resource_name == "RG_Asphalt" else 0.75
			mats[key] = mt
		return mats[key]
	return tk_mat(src.resource_name if src else "Roof")

func settle(s) -> void:
	for f in 12: await process_frame   # > one full round-robin scan pass
	var n := 0
	while true:
		await process_frame
		var st: Dictionary = s.stats()
		n += 1
		if st["inflight"] == 0 and st["ready_queue"] == 0 and n > 3: return

func _initialize() -> void:
	Engine.max_fps = 60
	var world := Node3D.new(); root.add_child(world)
	for k in ["F001", "F006", "F017", "F021A", "F022A", "F023A", "F024A", "F025A", "Roof", "Ground"]: tk_mat(k)
	await process_frame
	var base := mem_mb()
	print("baseline (textures cached) static=%.1f MB" % base)
	var s = WorldStreamerScript.new()
	s.material_hook = hook
	world.add_child(s)
	var t := Time.get_ticks_msec()
	await s.prime(Vector3.ZERO, 420.0, 400.0)
	print("prime(0, col 420 m, vis 400 m): %.2f s  %s  static=%.1f MB (+%.1f)" % [(Time.get_ticks_msec() - t) / 1000.0, s.stats(), mem_mb(), mem_mb() - base])
	await physics_frame; await physics_frame
	var space := world.get_world_3d().direct_space_state
	var hits := 0; var ground := 0
	for r in range(0, 400, 50):
		var p := Vector3(r, 400, 0)
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p, p - Vector3(0, 800, 0)))
		if hit:
			hits += 1
			if (hit.collider.get_parent() as Node).name.begins_with("Ground"): ground += 1
	print("spawn rays: %d/8 hit, %d on a 'Ground*' parent" % [hits, ground])
	var anchor := Node3D.new(); world.add_child(anchor)
	s.add_anchor(anchor, true, true)
	var t2 := Time.get_ticks_msec()
	await settle(s)
	print("rest of vis radius 900 m streamed in %.2f s: %s static=%.1f MB (+%.1f)" % [(Time.get_ticks_msec() - t2) / 1000.0, s.stats(), mem_mb(), mem_mb() - base])

	# --- leak test: teleport cycles, full unload each time, memory must return to baseline
	s.end_prime()
	var spots := [Vector3(-1200, 0, 900), Vector3(1200, 0, 900), Vector3(1200, 0, -900), Vector3(-1200, 0, -900), Vector3(0, 0, 0)]
	for cycle in 3:
		var peak := 0.0
		for p in spots:
			anchor.global_position = p
			await settle(s); await settle(s)
			peak = maxf(peak, mem_mb())
		anchor.global_position = Vector3(20000, 0, 20000)
		await settle(s)
		for i in 5: await process_frame
		print("cycle %d: peak static=%.1f MB, after full unload=%.1f MB (baseline %.1f, diff %+.2f)  %s" % [cycle, peak, mem_mb(), base, mem_mb() - base, s.stats()])

	if "--nodrive" in OS.get_cmdline_user_args():
		quit(); return
	if "--nocycle" in OS.get_cmdline_user_args(): pass
	# --- drive: circle of radius 800 m at 40 m/s (144 km/h), collision readiness every frame
	anchor.global_position = Vector3(800, 0, 0)
	await s.prime(anchor.global_position, 200.0, 300.0); s.end_prime()
	var ang := 0.0; var not_ready := 0; var frames := 0; var peak2 := 0.0; var maxcol := 0; var maxvis := 0; var maxvt := 0
	var worst := 0
	var hist := PackedInt32Array()
	var stats0: Dictionary = s.stats(); s._stats["max_frame_usec"] = 0
	var tw := Time.get_ticks_msec()
	while ang < TAU:
		await process_frame
		var dt := 1.0 / 60.0
		ang += 40.0 * dt / 800.0
		anchor.global_position = Vector3(cos(ang) * 800, 0, sin(ang) * 800)
		frames += 1
		if not s.is_collision_ready(anchor.global_position): not_ready += 1
		var st: Dictionary = s.stats()
		worst = maxi(worst, st["last_frame_usec"])
		hist.append(st["last_frame_usec"])
		maxcol = maxi(maxcol, st["col_live"]); maxvis = maxi(maxvis, st["visual_live"]); maxvt = maxi(maxvt, st["visual_tris"])
		peak2 = maxf(peak2, mem_mb())
	var st2: Dictionary = s.stats()
	print("drive 5.0 km @40 m/s: %d frames (%.1f s wall), collision missing under anchor in %d frames, max live col cells %d, vis cells %d (%d tris), peak static %.1f MB (+%.1f), worst streamer frame %.2f ms, loads %d unloads %d" % [
		frames, (Time.get_ticks_msec() - tw) / 1000.0, not_ready, maxcol, maxvis, maxvt, peak2, peak2 - base, worst / 1000.0, st2["loads"] - stats0["loads"], st2["unloads"] - stats0["unloads"]])
	hist.sort()
	var over := 0
	for v in hist: if v > 4000: over += 1
	print("streamer frame usec: median %d p99 %d p99.9 %d max %d; frames > 4 ms: %d / %d; max scan %d usec" % [hist[hist.size() / 2], hist[int(hist.size() * 0.99)], hist[int(hist.size() * 0.999)], hist[-1], over, hist.size(), st2["max_scan_usec"]])
	quit()
