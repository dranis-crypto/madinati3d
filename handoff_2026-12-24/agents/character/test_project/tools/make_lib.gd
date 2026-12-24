extends SceneTree
## Pack baked clips (GLB from tools/rb_anims.py) into a shared AnimationLibrary .res
## usage: godot --headless -s res://tools/make_lib.gd -- res://lib/out.res  res://lib/src/a.glb a.json  [res://lib/src/b.glb b.json ...]
## - keeps rotation tracks only where the bone leaves the reference rest pose (> 0.3 deg) -> facial/eye bones stay at each avatar's rest
## - keeps position tracks for "root" and "pelvis" only, drops scale tracks
## - loop mode from meta, Animation.compress() for the long idles
func _init() -> void:
	var a := OS.get_cmdline_user_args()
	var lib := AnimationLibrary.new()
	var report := []
	var all_meta := {}
	var out_path: String = a[0]
	for pi in range(1, a.size(), 2):
		var scn: Node = (load(a[pi]) as PackedScene).instantiate()
		var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a[pi + 1]))
		_pack(scn, meta, lib, report)
		all_meta.merge(meta, true)
		scn.free()
	lib.set_meta("clips", all_meta)
	var err := ResourceSaver.save(lib, out_path, ResourceSaver.FLAG_COMPRESS)
	for r in report: print("LIB ", r)
	print("SAVED ", out_path, " clips=", lib.get_animation_list().size(), " err=", err, " size=", FileAccess.get_file_as_bytes(out_path).size())
	quit()

func _pack(scn: Node, meta: Dictionary, lib: AnimationLibrary, report: Array) -> void:
	var ap: AnimationPlayer = scn.find_children("*", "AnimationPlayer", true, false)[0]
	var sk: Skeleton3D = scn.find_children("*", "Skeleton3D", true, false)[0]
	# gait phase: for travelling loops, phase0 = fraction of the clip where the left foot is furthest forward (heel strike)
	var fi := sk.find_bone("foot_l"); var pi_ := sk.find_bone("pelvis")
	for nm in ap.get_animation_list():
		var m0: Dictionary = meta.get(nm, {})
		if m0.get("mode", "") != "loop" or float(m0.get("speed", 0.0)) < 0.3: continue
		var a0 := ap.get_animation(nm); var best := -1e9; var bt := 0.0; var n := 60
		for k in n:
			var t := a0.length * k / n
			var z := _fk(a0, sk, fi, t).origin.z - _fk(a0, sk, pi_, t).origin.z
			if z > best: best = z; bt = t
		m0["phase0"] = snappedf(bt / a0.length, 0.001); m0["stride_fwd"] = snappedf(best, 0.001)
		print("PHASE ", nm, " ", m0["phase0"])
	if ap.has_animation("sit_down") and meta.has("sit_down"):
		var sd := ap.get_animation("sit_down")
		var pe := _fk(sd, sk, pi_, sd.length).origin; var re := _fk(sd, sk, sk.find_bone("root"), sd.length).origin
		meta["sit_down"]["pelvis_end_h"] = snappedf(pe.y, 0.001); meta["sit_down"]["pelvis_end_back"] = snappedf(re.z - pe.z, 0.001)
		print("SIT pelvis_end_h ", pe.y, " root_end ", re)
	for nm in ap.get_animation_list():
		var src := ap.get_animation(nm)
		var an := Animation.new(); an.length = src.length
		var m: Dictionary = meta.get(nm, {})
		an.loop_mode = Animation.LOOP_LINEAR if m.get("mode", "") == "loop" else Animation.LOOP_NONE
		var kept := 0
		for t in src.get_track_count():
			var path := src.track_get_path(t); var bone := path.get_concatenated_subnames()
			var bi := sk.find_bone(bone)
			if bi < 0: continue
			var ty := src.track_get_type(t)
			if ty == Animation.TYPE_SCALE_3D: continue
			if ty == Animation.TYPE_POSITION_3D and not (bone in ["root", "pelvis"]): continue
			if ty == Animation.TYPE_ROTATION_3D:
				var rest := sk.get_bone_rest(bi).basis.get_rotation_quaternion(); var mx := 0.0
				for k in src.track_get_key_count(t): mx = max(mx, (src.track_get_key_value(t, k) as Quaternion).angle_to(rest))
				if mx < deg_to_rad(0.3): continue
			var nt := an.add_track(ty); an.track_set_path(nt, path); an.track_set_interpolation_type(nt, Animation.INTERPOLATION_LINEAR)
			an.track_set_interpolation_loop_wrap(nt, an.loop_mode != Animation.LOOP_NONE)
			for k in src.track_get_key_count(t): an.track_insert_key(nt, src.track_get_key_time(t, k), src.track_get_key_value(t, k))
			kept += 1
		an.compress()
		lib.add_animation(nm, an)
		report.append("%s tracks=%d len=%.2f loop=%d" % [nm, kept, an.length, an.loop_mode])

## skeleton-space transform of bone bi at time t, straight from the animation tracks (rest where a track is missing)
func _fk(an: Animation, sk: Skeleton3D, bi: int, t: float) -> Transform3D:
	var xf := Transform3D()
	var chain := []
	var b := bi
	while b >= 0: chain.push_front(b); b = sk.get_bone_parent(b)
	for c in chain:
		var rest := sk.get_bone_rest(c)
		var path := NodePath("Rig/Skeleton3D:" + sk.get_bone_name(c))
		var q := rest.basis.get_rotation_quaternion(); var o := rest.origin
		var rt := an.find_track(path, Animation.TYPE_ROTATION_3D)
		if rt >= 0: q = an.rotation_track_interpolate(rt, t)
		var pt := an.find_track(path, Animation.TYPE_POSITION_3D)
		if pt >= 0: o = an.position_track_interpolate(pt, t)
		xf = xf * Transform3D(Basis(q), o)
	return xf
