extends SceneTree
## Pose sheet: one avatar + one AnimationLibrary, a clip sampled at N times, seen from several cameras -> one PNG.
## usage (needs rendering): godot -s res://tools/posesheet.gd -- avatar.glb lib.res clip "t1,t2,..." views out.png [look=1] [rootmotion=0]
##   views: comma list of side,front,back,q3,top  (orthographic, 2.3 m tall frame, 1 m grid on the floor)
##   times may be fractions of the clip length when written as e.g. "f0,f0.25,f0.5"
## batch: godot -s res://tools/posesheet.gd -- avatar.glb lib.res @jobs.txt   (one "clip times views out.png" per line)
func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var av_path: String = a[0]; var lib_path: String = a[1]
	var jobs := []
	if a[2].begins_with("@"):
		for line in FileAccess.get_file_as_string(a[2].substr(1)).split("\n"):
			if line.strip_edges() != "": jobs.append(line.strip_edges().split(" "))
	else:
		jobs.append(a.slice(2))
	var opts := {}
	for i in range(6, a.size()):
		var kv := a[i].split("="); opts[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var world := Node3D.new(); root.add_child(world)
	Bench.environment(world)
	var model: Node3D = (load(av_path) as PackedScene).instantiate(); world.add_child(model)
	if opts.get("look", "1") == "1": CharacterLook.apply(model)
	var ap := AnimationPlayer.new(); model.add_child(ap); ap.root_node = ap.get_path_to(model)
	var lib: AnimationLibrary = load(lib_path); ap.add_animation_library("", lib)
	var cam := Camera3D.new(); world.add_child(cam); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = float(opts.get("size", "2.3")); cam.current = true
	var sk: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	for job in jobs:
		await _sheet(job, ap, cam, sk, opts)
	quit()

func _sheet(job: Array, ap: AnimationPlayer, cam: Camera3D, sk: Skeleton3D, opts: Dictionary) -> void:
	var clip: String = job[0]; var times_s: PackedStringArray = (job[1] as String).split(","); var views: PackedStringArray = (job[2] as String).split(","); var out: String = job[3]
	var an := ap.get_animation(clip)
	var vs := root.get_visible_rect().size
	var cell := Vector2i(int(vs.y * 0.55), int(vs.y))
	var sheet := Image.create(cell.x * times_s.size(), cell.y * views.size(), false, Image.FORMAT_RGB8)
	for vi in views.size():
		for ti in times_s.size():
			var ts := times_s[ti]
			var t := float(ts.substr(1)) * an.length if ts.begins_with("f") else float(ts)
			ap.play(clip); ap.seek(min(t, an.length - 0.001), true); ap.pause()
			var c := Vector3(0, 0.95, 0)
			if opts.get("follow", "0") == "1":
				var hp := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("pelvis")).origin; c.x = hp.x; c.z = hp.z
			var dirs := {"side": Vector3(1, 0, 0), "front": Vector3(0, 0, 1), "back": Vector3(0, 0, -1), "q3": Vector3(0.7, 0.25, 0.7).normalized(), "top": Vector3(0.001, 1, 0)}
			var d: Vector3 = dirs[views[vi]]
			cam.global_position = c + d * 6.0; cam.look_at(c, Vector3.UP if views[vi] != "top" else Vector3(0, 0, -1))
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var img := root.get_texture().get_image(); img.convert(Image.FORMAT_RGB8)
			var x0 := int((vs.x - cell.x) / 2)
			sheet.blit_rect(img, Rect2i(x0, 0, cell.x, cell.y), Vector2i(ti * cell.x, vi * cell.y))
	sheet.save_png(out); print("SHEET ", out, " ", sheet.get_size())
