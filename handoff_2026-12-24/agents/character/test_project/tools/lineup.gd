extends SceneTree
## Lineup: several avatars side by side, each with its sex's library at one clip/time.  usage:
## godot -s res://tools/lineup.gd -- out.png clip t "m12:m" "f09:f" ...   [--old=res://models/rb_12.glb] (old = game look for comparison)
func _initialize() -> void: _run.call_deferred()
func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var out: String = a[0]; var clip: String = a[1]; var t := float(a[2])
	var w := Node3D.new(); root.add_child(w); Bench.environment(w)
	var ids: Array = Array(a.slice(3)).filter(func(s): return not String(s).begins_with("--")); var x: float = -(ids.size() - 1) * 0.45
	for id in ids:
		var p: PackedStringArray = id.split(":")
		var m: Node3D
		if p[0].begins_with("old"):
			m = (load("res://models/rb_12.glb") as PackedScene).instantiate(); w.add_child(m)
			var ap0: AnimationPlayer = m.find_children("*", "AnimationPlayer", true, false)[0]; ap0.play("idle"); ap0.seek(t, true); ap0.pause()
			for mi in m.find_children("*", "MeshInstance3D", true, false):   # main.gd dress() look
				for i in (mi as MeshInstance3D).mesh.get_surface_count():
					var om := (mi as MeshInstance3D).mesh.surface_get_material(i) as StandardMaterial3D
					var mm := om.duplicate() as StandardMaterial3D; mm.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
					if om.resource_name.ends_with("_head"): mm.rim_enabled = true; mm.rim = 0.15; mm.rim_tint = 0.5
					(mi as MeshInstance3D).set_surface_override_material(i, mm)
		else:
			m = (load("res://chars/%s.glb" % p[0]) as PackedScene).instantiate(); w.add_child(m); CharacterLook.apply(m)
			var ap := AnimationPlayer.new(); m.add_child(ap); ap.root_node = ap.get_path_to(m)
			ap.add_animation_library("", load("res://lib/anims_%s.res" % p[1])); ap.play(clip); ap.seek(t, true); ap.pause()
		m.position.x = x; x += 0.9
	var cam := Camera3D.new(); w.add_child(cam); cam.fov = 26
	var span: float = ids.size() * 0.9
	cam.position = Vector3(0, 1.15, max(4.2, span * 2.3)); cam.look_at(Vector3(0, 0.95, 0)); cam.current = true
	if OS.get_cmdline_user_args().has("--face"): cam.fov = 9; cam.position = Vector3(0, 1.62, 4.0); cam.look_at(Vector3(0, 1.6, 0))
	for i in 4: await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out); print("LINEUP ", out); quit()
