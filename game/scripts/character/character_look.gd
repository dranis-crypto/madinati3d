class_name CharacterLook
## Material setup for Microsoft Rocketbox avatars (MIT) on Godot's Mobile renderer.
## Replaces main.gd's dress() for characters. Works with the old rb_*.glb and the new avatars from tools/rb_avatar.py.
##
## Surfaces are recognised by the material name suffix:
##   *_body / *_equipment / *_pistol / ... : opaque, back-face culled, roughness map (from Rocketbox specular), normal map
##   *_head  : as body + Lambert-wrap diffuse (softer light/shadow terminator, reads as skin without SSS,
##             which the Mobile renderer does not support)
##   *_opacity (hair cards, eyelashes, brows): alpha scissor + alpha-to-coverage (smooth edges with the game's 2x MSAA),
##             double sided, low specular so hair does not look plastic

## Apply to every MeshInstance3D under root. Materials are duplicated per avatar so a later
## faction tint/uniform change never leaks to other characters sharing the same imported resource.
static func apply(root: Node, shadows := true) -> void:
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m3 := mi as MeshInstance3D
		var mesh := m3.mesh
		if mesh == null: continue
		for i in mesh.get_surface_count():
			var src := mesh.surface_get_material(i) as StandardMaterial3D
			if src == null: continue
			var m := src.duplicate() as StandardMaterial3D
			var n := src.resource_name.to_lower()
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			m.metallic = 0.0
			if n.ends_with("_opacity") or n.contains("eyelash") or n.contains("eyebrow"):
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
				m.alpha_scissor_threshold = 0.5
				m.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
				m.cull_mode = BaseMaterial3D.CULL_DISABLED
				m.roughness = 0.6; m.metallic_specular = 0.3
				m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
				m.roughness_texture = null
			else:
				m.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
				m.cull_mode = BaseMaterial3D.CULL_BACK
				if m.roughness_texture: m.roughness = 1.0          # the map carries the value
				if n.ends_with("_head"):
					m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
					m.metallic_specular = 0.45                      # skin F0 ~0.028 -> a little below the 0.5 default
			m3.set_surface_override_material(i, m)
		m3.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

## Faction uniform hook (planned): swap the body colour map of an avatar for a uniform variant
## painted on the same UV layout (see REPORT.md, "faction uniforms").
static func set_body_albedo(root: Node, tex: Texture2D, tint := Color.WHITE) -> void:
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m3 := mi as MeshInstance3D
		for i in m3.mesh.get_surface_count():
			var m := m3.get_surface_override_material(i) as StandardMaterial3D
			if m and m.resource_name.to_lower().ends_with("_body"):
				m.albedo_texture = tex; m.albedo_color = tint
