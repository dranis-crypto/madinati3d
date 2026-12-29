# Madinati3D countryside terrain loader (x 1690..3960, z -1395..1375). Self-contained: add one node, it builds everything.
#   var cs: Node3D = load("res://world/countryside/countryside.gd").new()
#   cs.render_layers = CITY_LAYER; add_child(cs)
# Tiles c<col><row>.glb are in world space (identity transform). One shared shader, 30 ShaderMaterials (they differ only
# by the splat map and the 5th layer: farmland or sand). Collision: the coarser c<col><row>_col.glb as trimesh shapes
# under a holder named "Ground_countryside" (tokyo_spawn() accepts parents whose name begins with "Ground").
extends Node3D

const DIR := "res://world/countryside/"
const COLS := 5
const ROWS := 6
const LAYERS := ["grass", "forest", "rock", "dirt", "farmland", "sand"]

@export var render_layers := 1          # set to CITY_LAYER (4) from main.gd
@export var visibility_end := 2600.0    # metres; 0 = always drawn
@export var with_collision := true
@export var with_water := true
@export var with_trees := true
@export var follow: Node3D                # player: tree trunk collisions are created around it (camera if null)

var trees: Node3D                         # trees.gd: logging API (trees_near, cut_tree, get_state, set_state)

var tiles := {}                         # name -> {"mesh": MeshInstance3D, "info": Dictionary}

func _ready() -> void:
	build()

func build() -> void:
	var shader: Shader = load(DIR + "terrain.gdshader")
	var tex := {}
	for l in LAYERS:
		tex[l + "_alb"] = load(DIR + "tex/%s_albedo.jpg" % l)
		tex[l + "_nrm"] = load(DIR + "tex/%s_normal.jpg" % l)
	var holder := Node3D.new(); holder.name = "Ground_countryside"; add_child(holder)
	for c in COLS:
		for r in ROWS:
			var tn := "c%d%d" % [c, r]
			var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + tn + ".json"))
			var desert: bool = info.special_layer == "sand"
			var m := ShaderMaterial.new(); m.shader = shader
			m.set_shader_parameter("splat", load(DIR + String(info.splat)))
			for l in ["grass", "forest", "rock", "dirt"]:
				m.set_shader_parameter(l + "_alb", tex[l + "_alb"]); m.set_shader_parameter(l + "_nrm", tex[l + "_nrm"])
			var sl := "sand" if desert else "farmland"
			m.set_shader_parameter("special_alb", tex[sl + "_alb"]); m.set_shader_parameter("special_nrm", tex[sl + "_nrm"])
			if desert:
				m.set_shader_parameter("special_size", 5.0); m.set_shader_parameter("desert_rock_mix", 0.55)
			else:
				m.set_shader_parameter("special_tint", Vector3(0.80, 0.74, 0.68))
				m.set_shader_parameter("special_sat", 0.6); m.set_shader_parameter("special_tone", 1.0)
			var scene := (load(DIR + tn + ".glb") as PackedScene).instantiate()
			add_child(scene)
			for mi in scene.find_children("*", "MeshInstance3D", true, false):
				var t := mi as MeshInstance3D
				t.material_override = m
				t.layers = render_layers
				t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # 500 m tiles in a 60 m shadow range: not worth the shadow pass
				t.visibility_range_end = visibility_end
				tiles[tn] = {"mesh": t, "info": info}
			if with_collision:
				var col := (load(DIR + tn + "_col.glb") as PackedScene).instantiate()
				for cm in col.find_children("*", "MeshInstance3D", true, false):
					var sb := StaticBody3D.new(); sb.name = "Col_" + tn
					var cs := CollisionShape3D.new(); cs.shape = (cm as MeshInstance3D).mesh.create_trimesh_shape()
					sb.add_child(cs); holder.add_child(sb)
				col.free()
	if with_water:
		var ws: Shader = load(DIR + "water.gdshader")
		var wm := ShaderMaterial.new(); wm.shader = ws
		var w := (load(DIR + "water.glb") as PackedScene).instantiate()
		add_child(w)
		for mi in w.find_children("*", "MeshInstance3D", true, false):
			(mi as MeshInstance3D).material_override = wm
			(mi as MeshInstance3D).layers = render_layers
			(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			(mi as MeshInstance3D).visibility_range_end = 1500.0

	if with_trees:
		trees = load(DIR + "trees/trees.gd").new()
		trees.name = "Trees"; trees.render_layers = render_layers; trees.follow = follow
		add_child(trees)

# terrain height from the render tiles' data is not kept at runtime; use a physics ray (collision is within ~0.1 m on roads,
# ~0.6 m in open land) or the 2 m height map heights_2m.png (uint16 cm, origin 1690, -1395) for tools.
