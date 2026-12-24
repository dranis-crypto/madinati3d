# Test bench: same sky/sun/fog as game/main.gd, the three east city ground tiles (asphalt material like tk_mat("Ground"))
# and the countryside node. Usage (after --):  --shots=/abs/shots.txt   lines: name x y z tx ty tz [fov]
#                                             --probe=/abs/probe.txt   lines: x z   -> prints ray hit heights (collision)
extends Node3D

const CITY_LAYER := 4
var cam: Camera3D
var shots: Array = []
var out_dir := ""
var frame := 0
var env: Environment

func _ready() -> void:
	environment_and_sun()
	var gm := StandardMaterial3D.new()
	gm.albedo_texture = load("res://tex/plateau/Asphalt012_Color.jpg"); gm.albedo_color = Color(0.82, 0.82, 0.82); gm.roughness = 0.85
	gm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	for t in ["02", "12", "22"]:
		var n := (load("res://world/tokyo/g%s.glb" % t) as PackedScene).instantiate(); add_child(n)
		for mi in n.find_children("*", "MeshInstance3D", true, false):
			var mesh: Mesh = (mi as MeshInstance3D).mesh
			for i in mesh.get_surface_count(): (mi as MeshInstance3D).set_surface_override_material(i, gm)
			(mi as MeshInstance3D).layers = CITY_LAYER
			var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = mesh.create_trimesh_shape(); sb.add_child(cs); add_child(sb)
	var t0 := Time.get_ticks_msec()
	var cs2: Node3D = load("res://world/countryside/countryside.gd").new()
	cs2.render_layers = CITY_LAYER
	if "--novis" in OS.get_cmdline_user_args(): cs2.visibility_end = 0.0
	add_child(cs2)
	print("countryside built in %d ms" % (Time.get_ticks_msec() - t0))
	cam = Camera3D.new(); cam.far = 6000.0; cam.near = 0.15; add_child(cam); cam.current = true
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			for line in FileAccess.get_file_as_string(a.substr(8)).split("\n"):
				var p := line.strip_edges().split(" ", false)
				if p.size() >= 7: shots.append(p)
		if a.begins_with("--out="): out_dir = a.substr(6)
		if a.begins_with("--probe="): call_deferred("probe", a.substr(8))
		if a == "--cuttest": call_deferred("cuttest", cs2)

func cuttest(cs2: Node3D) -> void:            # logging API smoke test
	await get_tree().process_frame; await get_tree().process_frame
	var t = cs2.trees
	var p := Vector3(2250, 0, -1000)
	var ids: Array = t.trees_near(p, 40.0)
	print("cuttest: %d loggable trees within 40 m, total %d" % [ids.size(), t.count])
	for id in ids.slice(0, 3): print("cut ", t.cut_tree(id))
	print("cut again (must fail): ", t.cut_tree(ids[0]))
	var st: Dictionary = t.get_state(); print("state ", st.cut_time.size())
	t.cut_time[ids[0]] = Time.get_unix_time_from_system() - 3 * 3600 - 300     # pretend it was cut 3 h 5 min ago
	print("growth after regrow time: %.2f" % t.growth_of(ids[0]))
	await get_tree().physics_frame; await get_tree().physics_frame
	print("collision bodies near camera: ", t.col_bodies.size())

func probe(path: String) -> void:
	await get_tree().physics_frame; await get_tree().physics_frame
	var space := get_world_3d().direct_space_state
	var res := PackedStringArray()
	for line in FileAccess.get_file_as_string(path).split("\n"):
		var p := line.strip_edges().split(" ", false)
		if p.size() < 2: continue
		var x := float(p[0]); var z := float(p[1])
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x, 500, z), Vector3(x, -50, z)))
		res.append("%s %s %s" % [p[0], p[1], ("%.3f" % hit.position.y) if hit else "nan"])
	FileAccess.open(path + ".out", FileAccess.WRITE).store_string("\n".join(res))
	print("probe done ", res.size())
	if shots.is_empty(): get_tree().quit()

func _process(_dt: float) -> void:
	frame += 1
	if shots.is_empty(): return
	var k := frame / 12            # 12 frames per shot (lets textures stream and TAA-free frames settle)
	var sub := frame % 12
	if k >= shots.size():
		get_tree().quit(); return
	var p: PackedStringArray = shots[k]
	if sub == 1:
		cam.fov = float(p[7]) if p.size() > 7 else 70.0
		env.fog_enabled = not (p.size() > 8 and p[8] == "nofog")      # overview only: map-style, no fog
		cam.global_position = Vector3(float(p[1]), float(p[2]), float(p[3]))
		cam.look_at(Vector3(float(p[4]), float(p[5]), float(p[6])), Vector3.UP)
	if sub == 11:
		var img := get_viewport().get_texture().get_image()
		img.save_jpg(out_dir + "/" + p[0] + ".jpg", 0.9)
		print("shot ", p[0])

func environment_and_sun() -> void:            # copied from game/main.gd environment_and_sun()
	var we := WorldEnvironment.new(); env = Environment.new()
	var sky := Sky.new(); var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.3, 0.5, 0.78); sm.sky_horizon_color = Color(0.82, 0.84, 0.86)
	sm.ground_horizon_color = Color(0.72, 0.8, 0.88); sm.ground_bottom_color = Color(0.3, 0.3, 0.32)
	sm.sun_angle_max = 20.0; sm.sky_curve = 0.12
	sky.sky_material = sm; env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.55; env.ambient_light_color = Color(0.85, 0.83, 0.8); env.ambient_light_sky_contribution = 0.55
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.glow_enabled = true; env.glow_intensity = 0.25; env.glow_bloom = 0.04
	env.fog_enabled = true; env.fog_light_color = Color(0.75, 0.8, 0.86); env.fog_density = 0.0016
	env.fog_aerial_perspective = 0.6; env.fog_sky_affect = 0.0
	env.adjustment_enabled = true; env.adjustment_saturation = 0.98; env.adjustment_contrast = 1.05
	we.environment = env; add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -35, 0)
	sun.light_energy = 2.8; sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true; sun.shadow_blur = 1.2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 60.0
	sun.light_angular_distance = 0.5
	add_child(sun)
