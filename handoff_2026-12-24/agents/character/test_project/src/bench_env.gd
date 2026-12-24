class_name Bench
## Test-bench environment: same sky / sun / tonemap as Madinati3D's environment_and_sun(), plus a 1 m checker floor
## (the checker makes foot sliding visible in renders).

static func environment(parent: Node, floor_size := 60.0) -> void:
	var we := WorldEnvironment.new(); var env := Environment.new()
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
	env.glow_enabled = true; env.glow_intensity = 0.25; env.glow_bloom = 0.04
	env.adjustment_enabled = true; env.adjustment_saturation = 0.98; env.adjustment_contrast = 1.05
	we.environment = env; parent.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -35, 0)
	sun.light_energy = 2.8; sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true; sun.shadow_blur = 1.2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 30.0
	sun.light_angular_distance = 0.5
	parent.add_child(sun)
	var fl := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(floor_size, floor_size); fl.mesh = pm
	fl.material_override = checker(); parent.add_child(fl)
	var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(floor_size, 1, floor_size)
	cs.shape = bs; cs.position.y = -0.5; sb.add_child(cs); parent.add_child(sb)

static func checker() -> StandardMaterial3D:
	var img := Image.create(64, 64, true, Image.FORMAT_RGB8)
	for y in 64:
		for x in 64:
			var c := 0.62 if ((x / 32) + (y / 32)) % 2 == 0 else 0.48
			if x % 32 == 0 or y % 32 == 0: c = 0.3
			img.set_pixel(x, y, Color(c, c * 0.98, c * 0.95))
	img.generate_mipmaps()
	var m := StandardMaterial3D.new(); m.albedo_texture = ImageTexture.create_from_image(img)
	m.uv1_scale = Vector3(30, 30, 1); m.roughness = 0.9
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m
