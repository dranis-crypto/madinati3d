extends SceneTree
# usage: godot --headless -s res://tools/inspect.gd -- res://path.glb
func _init() -> void:
	var p: String = OS.get_cmdline_user_args()[0]
	var n: Node = (load(p) as PackedScene).instantiate()
	_walk(n, 0)
	for ap in n.find_children("*", "AnimationPlayer", true, false):
		for a in (ap as AnimationPlayer).get_animation_list():
			var an := (ap as AnimationPlayer).get_animation(a)
			var types := {}
			for t in an.get_track_count(): types[an.track_get_type(t)] = types.get(an.track_get_type(t), 0) + 1
			print("ANIM ", a, " len=", an.length, " tracks=", an.get_track_count(), " types=", types, " first=", an.track_get_path(0) if an.get_track_count() else "")
	quit()
func _walk(n: Node, d: int) -> void:
	var extra := ""
	if n is Skeleton3D: extra = " bones=%d motion_scale=%s" % [(n as Skeleton3D).get_bone_count(), (n as Skeleton3D).motion_scale]
	if n is Node3D: extra += " xf=" + str((n as Node3D).transform)
	if n is MeshInstance3D: extra += " skin=" + str((n as MeshInstance3D).skeleton)
	print("  ".repeat(d), n.name, " <", n.get_class(), ">", extra)
	for c in n.get_children(): _walk(c, d + 1)
