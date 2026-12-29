extends Node3D
## Test street of Algiers (rue Didouche Mourad type): Haussmann blocks on both sides, the National Library
## closing the street, the Maqam Echahid on the hill, and the player with motion-captured animations.

const BW := 23.1            # width of one Haussmann building (7 bays x 3.3 m)
const NB := 6               # buildings per side
const SW := 3.2             # sidewalk width
const RW := 12.0            # road width
var L := BW * NB            # street length
var zS := SW + RW + SW      # facade line of the south side

var tex := {}
var player: CharacterBody3D
var model: CharacterRig            # the player's character (CharacterRig: Rocketbox avatar + animation)
var cam_pivot: Node3D
var spring: SpringArm3D
var cam: Camera3D
var yaw := -PI / 2 + 0.3
var pitch := -0.1
var run_on := false
var cur_anim := ""
var ui: Control
var joy_id := -1
var joy_origin := Vector2.ZERO
var joy_vec := Vector2.ZERO
var look_id := -1
var look_last := Vector2.ZERO
var fps_label: Label
var map_tex: Texture2D
var map_info := {}
var map_full := false
var map_zoom := 1.0
var map_pan := Vector2.ZERO        # map pixels from the map centre
var map_touch := {}
const MAP_RECT := Rect2(14, 14, 230, 230)
# ---- jobs core (res://jobs/, see agents/gameplay/README.md): licences, duty, ranks, pay, EMS calls, staff access
const JobsBridge := preload("res://jobs/jobs_bridge.gd")
var jobs_bridge: JobsBridge = null

# ------------------------------------------------------------------ materials
func T(name: String) -> Texture2D:
	if not tex.has(name):
		tex[name] = load("res://tex/%s.png" % name)
	return tex[name]

func pbr(base: String, tile: float, ao_vertex := false, tint := Color.WHITE) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = T(base + "_albedo")
	m.albedo_color = tint
	m.normal_enabled = true
	m.normal_texture = T(base + "_normal")
	m.normal_scale = 0.8
	m.roughness_texture = T(base + "_rough")
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_triplanar_sharpness = 4.0
	m.uv1_scale = Vector3.ONE / tile
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if ao_vertex:
		m.vertex_color_use_as_albedo = true
		m.vertex_color_is_srgb = false
	return m

func flat(c: Color, rough := 0.6, metal := 0.0, ao_vertex := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	if ao_vertex:
		m.vertex_color_use_as_albedo = true
		m.vertex_color_is_srgb = false
	return m

var MAT := {}
func building_materials() -> void:
	MAT = {
		"Stone": pbr("stone", 2.2, true),
		"Ornament": pbr("ornament", 1.5, true),
		"Plaster": pbr("plaster", 3.0, true),
		"Shutter": pbr("paint_blue", 1.0, true),
		"Iron": pbr("iron", 1.0, true),
		"Frame": pbr("paint_white", 1.0, true),
		"Slate": pbr("slate", 1.76, true),
		"Tile": pbr("roof_tile", 1.8, true),
		"RollShutter": pbr("rollshutter", 1.28, true),
		"Zinc": flat(Color(0.55, 0.58, 0.6), 0.35, 0.8, true),
		"Glass": flat(Color(0.05, 0.07, 0.09), 0.04, 0.35),
		"Curtain": flat(Color(0.86, 0.8, 0.7), 0.9, 0.0, true),
		"Dark": flat(Color(0.05, 0.05, 0.06), 0.9, 0.0, true),
		"ShopInterior": flat(Color(0.12, 0.1, 0.09), 0.8, 0.0, true),
		"Door": pbr("bark", 1.2, true, Color(0.75, 0.55, 0.42)),
		"DishM": flat(Color(0.85, 0.85, 0.83), 0.4, 0.2, true),
		"RailCard": rail_mat(),
	}

func rail_mat() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = T("railcard_albedo"); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.4; m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 0.45; m.metallic = 0.3
	m.vertex_color_use_as_albedo = true; m.vertex_color_is_srgb = false
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func apply_materials(root: Node) -> void:
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var old := mesh.surface_get_material(i)
			var n := old.resource_name if old else ""
			if MAT.has(n):
				mesh.surface_set_material(i, MAT[n])
			elif n.begins_with("Sign#"):
				mesh.surface_set_material(i, flat(Color(n.substr(4)), 0.55, 0.0, true))

# ------------------------------------------------------------------ helpers
func box(size: Vector3, pos: Vector3, mat: Material, parent: Node = self) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new(); bm.size = size
	mi.mesh = bm; mi.material_override = mat; mi.position = pos
	parent.add_child(mi)
	return mi

func static_box(size: Vector3, pos: Vector3, rot_y := 0.0) -> void:
	var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new()
	bs.size = size; cs.shape = bs; sb.add_child(cs); sb.position = pos; sb.rotation.y = rot_y
	add_child(sb)

func load_model(path: String) -> Node3D:
	return (load(path) as PackedScene).instantiate()

# ------------------------------------------------------------------ world
func _ready() -> void:
	environment_and_sun()
	if WORLD != "tokyo": building_materials()
	if WORLD == "tokyo":
		tokyo()
		make_player()
		var csn := get_node_or_null("Countryside")                # tree trunks collide around the player, not the camera
		if csn and csn.trees: csn.trees.follow = player
		player.global_position = Vector3(0, 300, 0); player.set_physics_process(false)
		make_ui()
		await get_tree().physics_frame; await get_tree().physics_frame
		var sp := tokyo_spawn()
		player.global_position = sp + Vector3(0, 0.3, 0)
		car = make_car(sp + Vector3(3.5, 0.7, 2.0), 0.0)
		return
	else:
		street()
		buildings()
		landmarks()
		trees_and_lamps()
		test_area()
		make_player()
		car = make_car(Vector3(16.0, 0.6, SW + 4.4), PI / 2)
	make_ui()

# ------------------------------------------------------------------ Tokyo map: 3D city model PLATEAU (MLIT Japan, CC BY 4.0), cleaned + our facades
const WORLD := "tokyo"
const CITY_LAYER := 4          # render layer 3: city tiles (ground + PLATEAU buildings)
const SHELL_LAYER := 16        # render layer 5: big hospital meshes (shell, grounds, trees); lamps light only rooms, props, people and cars
const TOKYO_TILES := ["00", "01", "02", "10", "11", "12", "20", "21", "22"]
var tokyo_mats := {}

func tk_mat(name: String) -> StandardMaterial3D:
	if tokyo_mats.has(name): return tokyo_mats[name]
	var src := {"F001": "Facade001", "F006": "Facade006", "F017": "Facade017", "F021A": "Facade021A", "F022A": "Facade022A",
		"F023A": "Facade023A", "F024A": "Facade024A", "F025A": "Facade025A", "Roof": "Concrete034", "Ground": "Asphalt012"}
	var a: String = src.get(name, "Concrete034")
	var m := StandardMaterial3D.new()
	m.albedo_texture = load("res://tex/plateau/%s_Color.jpg" % a)

	m.roughness = 0.85 if name in ["Roof", "Ground"] else 0.55
	m.metallic = 0.0 if name in ["Roof", "Ground"] else 0.15
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if name == "Ground": m.albedo_color = Color(0.82, 0.82, 0.82)
	tokyo_mats[name] = m
	return m

func tokyo() -> void:
	map_tex = load("res://world/tokyo/map2.png")              # road paths + water only (from OpenStreetMap), no buildings
	map_info = JSON.parse_string(FileAccess.get_file_as_string("res://world/tokyo/map2.json"))
	load_map_data()
	for t in TOKYO_TILES:
		for kind in ["g", "b"]:
			var path := "res://world/tokyo/%s%s.glb" % [kind, t]
			if not ResourceLoader.exists(path): continue
			var n := load_model(path); add_child(n)
			for mi in n.find_children("*", "MeshInstance3D", true, false):
				var mesh: Mesh = (mi as MeshInstance3D).mesh
				for i in mesh.get_surface_count():
					var mat := mesh.surface_get_material(i)
					(mi as MeshInstance3D).set_surface_override_material(i, tk_mat(mat.resource_name if mat else "Roof"))
				(mi as MeshInstance3D).visibility_range_end = 1600.0
				(mi as MeshInstance3D).layers = CITY_LAYER     # city tiles: not lit by the hospital lamps (the Mobile renderer darkens big meshes touched by many lights)
				var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = mesh.create_trimesh_shape()
				sb.add_child(cs); (mi as MeshInstance3D).add_child(sb)
	midtown_buildings()
	city_roads()
	street_props()
	hospital()
	var cs: Node3D = load("res://world/countryside/countryside.gd").new()   # countryside (agents/terrain): terrain, harvestable trees, farm plots
	cs.name = "Countryside"
	cs.render_layers = CITY_LAYER
	add_child(cs)

# ------------------------------------------------------------------ Midtown: upgraded PLATEAU buildings (own facades, CC0 textures) + box collision
const MID_BLDG := "res://world/tokyo/midtown_buildings.glb"
const MID_COL := "res://world/tokyo/midtown_buildings_col.glb"
var mid_mats := {}      # one material per name, shared by all 14 cells

func midtown_buildings() -> void:
	if ResourceLoader.exists(MID_BLDG):
		var n := load_model(MID_BLDG); n.name = "MidtownBuildings"; add_child(n)      # world space, no transforms
		for mi in n.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			m.layers = CITY_LAYER                 # like the tiles: not lit by the hospital lamps
			m.visibility_range_end = 1600.0
			for i in m.mesh.get_surface_count():
				var src := m.mesh.surface_get_material(i) as BaseMaterial3D
				if src == null: continue
				var nm := src.resource_name
				if not mid_mats.has(nm):
					var mt := src.duplicate() as BaseMaterial3D
					mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
					if nm == "MID_Glazing":
						mt.emission_enabled = false   # night window mask is in the glb; switch on later (emission_energy_multiplier) for night
					mid_mats[nm] = mt
				m.set_surface_override_material(i, mid_mats[nm])
	if ResourceLoader.exists(MID_COL):          # boxes instead of trimesh: the facades have thin fins/balconies
		var c := load_model(MID_COL)
		var body := StaticBody3D.new(); body.name = "MidtownBuildingsCol"; add_child(body)   # not "Ground*": tokyo_spawn treats it as a roof
		for mi in c.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			var bb := m.mesh.get_aabb()
			var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = bb.size; cs.shape = bs
			cs.transform = _rel_xform(c, m) * Transform3D(Basis.IDENTITY, bb.get_center())
			body.add_child(cs)
		c.free()

# ------------------------------------------------------------------ street furniture on the new roads (own CC0 models): one MultiMesh per mesh, pole collisions
const PROP_VIS := {"street_light": 260.0, "traffic_light": 200.0, "traffic_light_mast": 220.0, "sign_stop": 120.0, "sign_give_way": 120.0}
func street_props() -> void:
	for d in ROAD_DISTRICTS:
		var jp := "res://world/tokyo/roads/%s_props_game.json" % d
		if not FileAccess.file_exists(jp): continue
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(jp))
		var poles := StaticBody3D.new(); poles.name = "Poles_" + d; add_child(poles)
		for kind in data:
			var recs: Array = data[kind]
			if recs.is_empty() or not ResourceLoader.exists("res://models/street/%s.glb" % kind): continue
			var src := load_model("res://models/street/%s.glb" % kind)
			for mi in src.find_children("*", "MeshInstance3D", true, false):
				var m := mi as MeshInstance3D
				var local: Transform3D = src.global_transform.affine_inverse() * m.global_transform if m.is_inside_tree() else _rel_xform(src, m)
				var mesh: Mesh = m.mesh
				for i in mesh.get_surface_count():                     # palette textures: no blending between colour swatches
					var sm := mesh.surface_get_material(i) as BaseMaterial3D
					if sm and sm.albedo_texture and sm.albedo_texture.resource_path.contains("palette"):
						sm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
				var cells := {}                                         # 200 m cells: visibility range is measured per cell
				for k in recs.size():
					var r: Array = recs[k]
					var key := Vector2i(floori(float(r[0]) / 200.0), floori(float(r[2]) / 200.0))
					if not cells.has(key): cells[key] = []
					cells[key].append(r)
				for key in cells:
					var cr: Array = cells[key]
					var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = mesh; mm.instance_count = cr.size()
					for k in cr.size():
						var r: Array = cr[k]
						var t := Transform3D(Basis(Vector3.UP, deg_to_rad(float(r[3]))), Vector3(r[0], r[1], r[2]))
						mm.set_instance_transform(k, t * local)
					var mmi := MultiMeshInstance3D.new(); mmi.multimesh = mm; mmi.layers = CITY_LAYER
					mmi.visibility_range_end = PROP_VIS.get(kind, 150.0) + 150.0; mmi.name = "%s_%s_%d_%d" % [kind, m.name, key.x, key.y]
					add_child(mmi)
			src.free()
			for r2 in recs:                                             # thin pole collision (cars and people stop at poles)
				var cs := CollisionShape3D.new(); var cy := CylinderShape3D.new(); cy.radius = 0.11; cy.height = 4.0
				cs.shape = cy; cs.position = Vector3(r2[0], r2[1] + 2.0, r2[2]); poles.add_child(cs)

func _rel_xform(root: Node3D, n: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY; var c: Node = n
	while c != null and c != root:
		if c is Node3D: t = (c as Node3D).transform * t
		c = c.get_parent()
	return t

# ------------------------------------------------------------------ new roads (procedural, from the city plan; OpenStreetMap geometry): one glb per district
const ROAD_DISTRICTS := ["midtown", "soho"]
func city_roads() -> void:
	for d in ROAD_DISTRICTS:
		var path := "res://world/tokyo/roads/%s_roads.glb" % d
		if not ResourceLoader.exists(path): continue
		var n := load_model(path); add_child(n)                     # already in world space
		for mi in n.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			m.visibility_range_end = 1600.0; m.layers = CITY_LAYER
			for i in m.mesh.get_surface_count():
				var src := m.mesh.surface_get_material(i) as BaseMaterial3D
				if src == null: continue
				var mt := src.duplicate() as BaseMaterial3D
				mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
				var nm := src.resource_name
				mt.roughness = 0.88 if nm == "RG_Asphalt" else (0.95 if nm == "RG_Grass" else 0.75)
				mt.metallic = 0.0
				if nm == "RG_Concrete": mt.cull_mode = BaseMaterial3D.CULL_DISABLED
				m.set_surface_override_material(i, mt)
		var cpath := "res://world/tokyo/roads/%s_roads_col.glb" % d
		if ResourceLoader.exists(cpath):
			var c := load_model(cpath)
			var holder := Node3D.new(); holder.name = "Ground_roads_" + d; add_child(holder)  # "Ground": the spawn search accepts it
			for cm in c.find_children("*", "MeshInstance3D", true, false):
				var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = (cm as MeshInstance3D).mesh.create_trimesh_shape()
				sb.add_child(cs); holder.add_child(sb)
			c.free()

# ------------------------------------------------------------------ City Hospital (zone 2, east of Tokyo station): our own model
const HOSP_POS := Vector3(28.0, 8.45, -150.0)
# map points of interest: every public place we add gets its icon on the minimap and the full map
var POIS: Array = []                 # every place of the city plan (designer's map): {type, cat, name, pos, tier}
var MAP_CATS: Array = []             # legend categories (Arabic), in order
var CAT_TYPES: Array = []            # types per category
var TYPE_AR: Dictionary = {}
var DISTRICTS: Array = []
var ICON_RECT: Dictionary = {}
var icon_tex: Texture2D = null
const BUILT_TYPES := ["hospital"]   # add a type here when its place is built in the game
var legend_hidden := {}              # category -> hidden on the map
var legend_scroll := 0.0

func load_map_data() -> void:
	MAP_CATS.clear(); CAT_TYPES.clear(); POIS.clear()
	for c in map_info.legend: MAP_CATS.append(c.cat); CAT_TYPES.append(c.types)
	TYPE_AR = map_info.type_ar; DISTRICTS = map_info.districts
	var atl: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://world/tokyo/map_icons_atlas.json"))
	for t in atl.icons: var rr: Array = atl.icons[t].rect; ICON_RECT[t] = Rect2(rr[0], rr[1], rr[2], rr[3])
	icon_tex = load("res://world/tokyo/map_icons_atlas.png")
	for ic in map_info.icons:
		if not ic[0] in BUILT_TYPES: continue                          # icons only for places that are built in the game
		var cat := -1
		for ci in CAT_TYPES.size(): if ic[0] in CAT_TYPES[ci]: cat = ci
		if cat < 0: continue
		var pos := Vector3(ic[1], 8.5, ic[2])
		if ic[0] == "hospital": pos = Vector3(28.0, 8.45, -155.0)      # our hospital
		var nm: String = ic[3] if ic[3] != "" else TYPE_AR.get(ic[0], ic[0])
		if ic[0] == "hospital": nm = "المستشفى"
		POIS.append({"type": ic[0], "cat": cat, "name": nm, "pos": pos, "tier": int(ic[4])})

var legend_open := true
var legend_cat_open := {0: true}
var legend_idx := {}                 # type -> index of the selected place of that type (cycler)
var map_sel := -1                    # index in POIS of the place shown on the card
var route_dest := -1                 # index in POIS of the route target
var route_pts := PackedVector2Array()  # world x, z
var route_t := 0.0
var road_astar: AStar2D = null
var road_nodes := PackedVector2Array()
var map_tap := {}
var credits_label: Label = null                    # touch index -> [start position, moved]
# ---- UI kit (res://ui/): Control-based screens, dialogs, toasts, prompt bubble
const UiKit := preload("res://ui/ui_kit.gd")
const LicenceOfficeUI := preload("res://ui/licence_office_ui.gd")
const RealEstateUI := preload("res://ui/real_estate_ui.gd")
# ---- HUD v2 (UX v2) BEGIN
const HudV2 := preload("res://ui/hud_v2.gd")
var hud2: HudV2 = null                # null = old HUD (run with --hudv1)
func hit(n: String, p: Vector2, r: float) -> bool:      # button hit test: v2 geometry, else the old round buttons
	return hud2.hit(n, p) if hud2 else p.distance_to(btn_pos(n)) < r
# ---- HUD v2 END
var kit: UiKit = null
var ui_host: UiKit.Host = null

func pois_of(t: String) -> Array:
	var out := []
	for i in POIS.size(): if POIS[i].type == t: out.append(i)
	return out

func legend_layout() -> Array:
	# rows of the Arabic accordion legend on the full map: [rect, kind, data]; scrolls when long
	var vs := get_viewport().get_visible_rect().size
	var w := 340.0; var x := vs.x - w - 20; var y := 86.0 - legend_scroll; var rows := []
	rows.append([Rect2(x, 86.0, w, 46), "head", 0]); y += 50
	if not legend_open: return rows
	for c in MAP_CATS.size():
		if cat_count(c) == 0: continue                                  # only categories with built places
		rows.append([Rect2(x, y, w, 44), "cat", c]); y += 46
		if legend_cat_open.get(c, false):
			for t in CAT_TYPES[c]:
				if pois_of(t).is_empty(): continue
				rows.append([Rect2(x, y, w, 42), "item", t]); y += 44
	return rows

func legend_panel() -> Rect2:
	var vs := get_viewport().get_visible_rect().size
	return Rect2(vs.x - 370, 76, 360, vs.y - 96)

func cat_count(c: int) -> int:
	var n := 0
	for p in POIS: if p.cat == c: n += 1
	return n

func map_center_on(w: Vector3) -> void:
	map_zoom = max(map_zoom, 3.0)
	map_pan = ui.map_px(w) - map_tex.get_size() / 2

func map_card_rect() -> Rect2:
	var vs := get_viewport().get_visible_rect().size
	return Rect2(20, vs.y - 160, 400, 124)

func map_close_rect() -> Rect2:
	return Rect2(20, 20, 56, 56)

func map_route_btn() -> Rect2:
	var r := map_card_rect(); return Rect2(r.position.x + 20, r.position.y + 62, r.size.x - 40, 46)

func route_build() -> void:
	if road_astar == null:
		var g: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://world/tokyo/roadgraph.json"))
		road_astar = AStar2D.new()
		for i in g.n.size():
			var v := Vector2(g.n[i][0], g.n[i][1]); road_nodes.append(v); road_astar.add_point(i, v)
		for e in g.e: road_astar.connect_points(int(e[0]), int(e[1]))
	if route_dest < 0: route_pts = PackedVector2Array(); return
	var me3: Vector3 = car.global_position if (in_car and car) else player.global_position
	var me := Vector2(me3.x, me3.z); var dp: Vector3 = POIS[route_dest].pos; var de := Vector2(dp.x, dp.z)
	var a := road_astar.get_closest_point(me); var b := road_astar.get_closest_point(de)
	var path := road_astar.get_point_path(a, b)
	route_pts = PackedVector2Array([me]); route_pts.append_array(path); route_pts.append(de)

func route_update(dt: float) -> void:
	if route_dest < 0: return
	var me3: Vector3 = car.global_position if (in_car and car) else player.global_position
	var dp: Vector3 = POIS[route_dest].pos
	if Vector2(me3.x, me3.z).distance_to(Vector2(dp.x, dp.z)) < 25.0:        # arrived
		route_dest = -1; route_pts = PackedVector2Array(); return
	route_t += dt
	if route_t > 1.5: route_t = 0.0; route_build()

func map_tap_at(p: Vector2) -> void:
	for row in legend_layout():
		var r: Rect2 = row[0]
		if not r.has_point(p) or (row[1] != "head" and not legend_panel().has_point(p)) or (row[1] != "head" and r.position.y < 134): continue
		match row[1]:
			"head": legend_open = not legend_open; legend_scroll = 0.0
			"cat":
				if p.x < r.position.x + 96: legend_hidden[row[2]] = not legend_hidden.get(row[2], false)   # on/off switch
				else:
					var was: bool = legend_cat_open.get(row[2], false)
					legend_cat_open.clear(); legend_cat_open[row[2]] = not was
			"item":
				var list := pois_of(row[2]); var n := list.size(); var k: int = legend_idx.get(row[2], 0)
				if p.x < r.position.x + 40: k = (k - 1 + n) % n          # "<" previous
				elif p.x > r.position.x + 62 and p.x < r.position.x + 115: k = (k + 1) % n   # ">" next
				legend_idx[row[2]] = k; map_sel = list[k]; map_center_on(POIS[map_sel].pos)
		return
	if map_sel >= 0 and map_card_rect().has_point(p):
		if map_route_btn().has_point(p):
			if route_dest == map_sel: route_dest = -1; route_pts = PackedVector2Array()
			else: route_dest = map_sel; route_build()
		return
	var vs := get_viewport().get_visible_rect().size
	var ts: Vector2 = map_tex.get_size(); var k2: float = map_fit() * map_zoom
	var o: Vector2 = vs / 2 - (ts / 2 + map_pan) * k2
	var best := -1; var bd := 30.0
	for i in POIS.size():
		if legend_hidden.get(POIS[i].cat, false): continue
		var dd: float = (o + ui.map_px(POIS[i].pos) * k2).distance_to(p)
		if dd < bd: bd = dd; best = i
	if best >= 0: map_sel = best; return
	map_sel = -1
const HOSP_FOOT := [Rect2(-20, -4, 40, 18), Rect2(-38, 14, 60, 12), Rect2(-38, -4, 14, 18), Rect2(22, -18, 14, 14)]   # local x, y (north) rectangles
var hosp_doors: Array = []          # [node, closed_rotation_y, open_sign]
var hosp_door_t := 0.0

func h_mat(name: String, src: Material = null) -> Material:
	if (name.begins_with("H_Box") or name.begins_with("H_Book") or name.begins_with("C_")) and src: return src   # plain colours straight from the model
	var m := StandardMaterial3D.new()
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if name.begins_with("X_"):          # X_<file>[__a][__e]: texture from world/tokyo/hosp/x/<file>.png|jpg, __a = alpha cut-out, __e = glowing
		var fn := name.substr(2).split("__")[0]
		var base := "res://world/tokyo/hosp/x/" + fn
		var path := base + ".png" if ResourceLoader.exists(base + ".png") else base + ".jpg"
		m.albedo_texture = load(path); m.roughness = 0.6
		if src is BaseMaterial3D:
			var sm := src as BaseMaterial3D
			m.albedo_color = sm.albedo_color; m.roughness = sm.roughness; m.metallic = sm.metallic
		if name.contains("__a"):
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m.alpha_scissor_threshold = 0.4; m.cull_mode = BaseMaterial3D.CULL_DISABLED
		if name.contains("__e"):
			m.emission_enabled = true; m.emission_texture = m.albedo_texture; m.emission_energy_multiplier = 0.8
		return m
	match name:
		"H_Clad": m.albedo_color = Color(0.86, 0.86, 0.84); m.roughness = 0.35; m.metallic = 0.1
		"H_Joint": m.albedo_color = Color(0.22, 0.22, 0.23); m.roughness = 0.6
		"H_Glass": m.albedo_color = Color(0.2, 0.27, 0.32); m.roughness = 0.08; m.metallic = 0.6; m.metallic_specular = 0.8
		"H_Curtain": m.albedo_color = Color(0.26, 0.37, 0.43); m.roughness = 0.06; m.metallic = 0.6; m.metallic_specular = 0.8
		"H_Frame": m.albedo_color = Color(0.55, 0.57, 0.6); m.roughness = 0.3; m.metallic = 0.9
		"H_WFrame": m.albedo_color = Color(0.92, 0.92, 0.92); m.roughness = 0.35; m.metallic = 0.2
		"H_Plant": m.albedo_color = Color(0.5, 0.52, 0.53); m.roughness = 0.5; m.metallic = 0.6
		"H_GlassClear":
			m.albedo_color = Color(0.62, 0.74, 0.78, 0.28); m.roughness = 0.03; m.metallic = 0.4
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.cull_mode = BaseMaterial3D.CULL_DISABLED
		"H_Marble": m.albedo_texture = load("res://world/tokyo/hosp/marble012.jpg"); m.roughness = 0.18; m.metallic_specular = 0.7
		"H_Wood": m.albedo_texture = load("res://world/tokyo/hosp/wood049.jpg"); m.roughness = 0.45
		"H_Fabric": m.albedo_texture = load("res://world/tokyo/hosp/fabric030.jpg"); m.albedo_color = Color(0.35, 0.55, 0.85); m.roughness = 0.9
		"H_Ceil": m.albedo_color = Color(0.93, 0.93, 0.92); m.roughness = 0.8
		"H_WallIn": m.albedo_color = Color(0.9, 0.89, 0.86); m.roughness = 0.7
		"H_Lamp": m.albedo_color = Color(1, 1, 0.97); m.emission_enabled = true; m.emission = Color(1, 0.98, 0.93); m.emission_energy_multiplier = 2.0
		"H_Screen": m.albedo_color = Color(0.03, 0.04, 0.05); m.roughness = 0.12; m.metallic = 0.3
		"P_Leaves": m.albedo_texture = load("res://world/tokyo/hosp/leaves.jpg"); m.roughness = 0.6; m.cull_mode = BaseMaterial3D.CULL_DISABLED
		"P_Pot": m.albedo_texture = load("res://world/tokyo/hosp/pot.jpg"); m.roughness = 0.5
		"H_Vinyl": m.albedo_color = Color(0.72, 0.76, 0.78); m.roughness = 0.3
		"H_ORFloor": m.albedo_color = Color(0.62, 0.7, 0.68); m.roughness = 0.25
		"H_ORWall": m.albedo_color = Color(0.55, 0.72, 0.7); m.roughness = 0.6
		"H_WoodFloor": m.albedo_texture = load("res://world/tokyo/hosp/woodfloor051.jpg"); m.roughness = 0.4
		"H_Leather": m.albedo_color = Color(0.12, 0.07, 0.05); m.roughness = 0.4
		"H_Paper": m.albedo_color = Color(0.95, 0.95, 0.93); m.roughness = 0.9
		"H_CurtainF": m.albedo_color = Color(0.55, 0.75, 0.7); m.roughness = 0.9
		"H_Pad": m.albedo_color = Color(0.1, 0.18, 0.3); m.roughness = 0.5
		"H_Rug": m.albedo_color = Color(0.45, 0.12, 0.1); m.roughness = 0.95
		"H_Black": m.albedo_color = Color(0.04, 0.04, 0.045); m.roughness = 0.35
		"H_GFloor": m.albedo_texture = load("res://tex/plateau/Concrete034_Color.jpg"); m.albedo_color = Color(0.62, 0.63, 0.64); m.roughness = 0.5
		"H_GWall": m.albedo_color = Color(0.78, 0.78, 0.76); m.roughness = 0.8
		"H_Stripe": m.albedo_color = Color(0.1, 0.1, 0.1); m.roughness = 0.6
		"H_BarR": m.albedo_color = Color(0.85, 0.05, 0.05); m.roughness = 0.5
		"H_Hedge": m.albedo_texture = load("res://world/tokyo/hosp/hedge.jpg"); m.roughness = 0.9
		"H_Pave2": m.albedo_texture = load("res://world/tokyo/hosp/pave2.jpg"); m.roughness = 0.8
		"H_RedPaint": m.albedo_color = Color(0.55, 0.08, 0.07); m.roughness = 0.8
		"H_BluePaint": m.albedo_color = Color(0.08, 0.25, 0.62); m.roughness = 0.8
		"H_Totem": m.albedo_color = Color(0.16, 0.17, 0.19); m.roughness = 0.4; m.metallic = 0.3
		"H_Soil": m.albedo_color = Color(0.18, 0.12, 0.08); m.roughness = 0.95
		"Road_ER", "Road_Dis", "Road_Arrow":
			m.albedo_texture = load({"Road_ER": "res://world/tokyo/hosp/road_er.png", "Road_Dis": "res://world/tokyo/hosp/pict_dis.png", "Road_Arrow": "res://world/tokyo/hosp/road_arrow.png"}[name])
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.roughness = 0.7
		"JacCard0", "JacCard1", "BushCard0", "BushCard1":
			m.albedo_texture = load("res://world/tokyo/hosp/%s.png" % {"JacCard0": "jacaranda0", "JacCard1": "jacaranda1", "BushCard0": "bush0", "BushCard1": "bush1"}[name])
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m.alpha_scissor_threshold = 0.45; m.cull_mode = BaseMaterial3D.CULL_BACK; m.roughness = 0.8
		"H_DoorGlass":
			m.albedo_color = Color(0.7, 0.8, 0.82, 0.22); m.roughness = 0.02; m.metallic = 0.3
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.cull_mode = BaseMaterial3D.CULL_DISABLED
		"H_Grass": m.albedo_texture = load("res://world/tokyo/hosp/grass.jpg"); m.roughness = 0.95
		"H_Pave", "H_Floor": m.albedo_texture = load("res://world/tokyo/hosp/pave.jpg"); m.roughness = 0.7
		"H_Asph": m.albedo_texture = load("res://world/tokyo/hosp/asphalt.jpg"); m.roughness = 0.88
		"H_Conc": m.albedo_texture = load("res://tex/plateau/Concrete034_Color.jpg"); m.roughness = 0.8
		"H_Line": m.albedo_color = Color(0.92, 0.92, 0.9); m.roughness = 0.6
		"H_Yellow": m.albedo_color = Color(0.95, 0.75, 0.05); m.roughness = 0.6
		"Sign_Main", "Sign_ER", "Decal_Logo", "Decal_Stickers", "TreeCard0", "TreeCard1", "Sign_Recep", "Sign_Pharm", "Sign_Lift", "Sign_Plates", "Sign_Dir", "Sign_Op", "Sign_P", "Sign_Plates2", "Sign_Staff":
			var tex: Texture2D = load({"Sign_Main": "res://world/tokyo/hosp/sign_main.png", "Sign_ER": "res://world/tokyo/hosp/sign_er.png", "Decal_Logo": "res://world/tokyo/hosp/decal_logo.png",
				"Sign_Plates2": "res://world/tokyo/hosp/plates2.png", "Sign_Staff": "res://world/tokyo/hosp/sign_staff.png",
				"Sign_Plates": "res://world/tokyo/hosp/plates.png", "Sign_Dir": "res://world/tokyo/hosp/sign_dir.png", "Sign_Op": "res://world/tokyo/hosp/sign_op.png", "Sign_P": "res://world/tokyo/hosp/sign_p.png",
				"Sign_Recep": "res://world/tokyo/hosp/sign_recep.png", "Sign_Pharm": "res://world/tokyo/hosp/sign_pharm.png", "Sign_Lift": "res://world/tokyo/hosp/sign_lift.png",
				"Decal_Stickers": "res://world/tokyo/hosp/stickers.png", "TreeCard0": "res://world/tokyo/hosp/tree0.png", "TreeCard1": "res://world/tokyo/hosp/tree1.png"}[name])
			m.albedo_texture = tex; m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 0.6
			if name.begins_with("Tree"): m.cull_mode = BaseMaterial3D.CULL_BACK      # cards are made two-sided in geometry (two_sided_cards)
			if name.begins_with("Tree"):
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m.alpha_scissor_threshold = 0.45
			else:
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			if name.begins_with("Sign"):
				m.emission_enabled = true; m.emission_texture = tex; m.emission_energy_multiplier = 0.6 if name == "Sign_Main" else 0.25
		_:
			m.albedo_texture = load("res://world/tokyo/hosp/trunk.jpg"); m.roughness = 0.9       # tree trunks
	return m

func hospital() -> void:
	if not ResourceLoader.exists("res://world/tokyo/hospital.glb"): return
	var n := load_model("res://world/tokyo/hospital.glb"); add_child(n); n.position = HOSP_POS
	var cache := {}
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var mat := mesh.surface_get_material(i)
			var nm: String = mat.resource_name if mat else ""
			if not cache.has(nm): cache[nm] = h_mat(nm, mat)
			(mi as MeshInstance3D).set_surface_override_material(i, cache[nm])
		var on: String = String(mi.name)
		if not on.begins_with("In_") and not on.begins_with("Door") and not on.begins_with("ERDoor"): (mi as MeshInstance3D).layers = SHELL_LAYER
		if on.begins_with("Trees"):
			two_sided_cards(mi as MeshInstance3D)
			(mi as MeshInstance3D).visibility_range_end = 300.0
		elif on.begins_with("In_"):
			(mi as MeshInstance3D).visibility_range_end = 90.0
			var sb2 := StaticBody3D.new(); var cs2 := CollisionShape3D.new(); cs2.shape = mesh.create_trimesh_shape()
			sb2.add_child(cs2); (mi as MeshInstance3D).add_child(sb2)
		elif on.begins_with("Barrier"):
			hosp_barrier = mi as Node3D
		elif on.begins_with("Door"):
			(mi as MeshInstance3D).visibility_range_end = 120.0
		else:
			(mi as MeshInstance3D).visibility_range_end = 1600.0
			var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = mesh.create_trimesh_shape()
			sb.add_child(cs); (mi as MeshInstance3D).add_child(sb)
	for ln in (n.find_children("L_*", "Node3D", true, false) if not "--nolights" in OS.get_cmdline_user_args() else []):           # light markers from the model: L_<range*10>_<energy*100>_<i>
		var parts := String(ln.name).split("_")
		var ol := OmniLight3D.new(); ol.omni_range = float(parts[1]) / 10.0; ol.light_energy = float(parts[2]) / 100.0
		ol.light_color = Color(1, 0.97, 0.92); ol.light_cull_mask = 0xFFFFF & ~(CITY_LAYER | SHELL_LAYER); ol.shadow_enabled = false; ol.distance_fade_enabled = not "--nofade" in OS.get_cmdline_user_args(); ol.distance_fade_begin = 35.0; ol.distance_fade_length = 10.0
		(ln as Node3D).add_child(ol)
	hospital_props()
	for d in ["Door_L", "Door_R"]:
		var dn := n.find_child(d, true, false) as Node3D
		if dn: hosp_doors.append([dn, dn.position.x, -1.0 if d == "Door_L" else 1.0])
	for d in ["ERDoor_L", "ERDoor_R"]:
		var dn2 := n.find_child(d, true, false) as Node3D
		if dn2: er_doors.append([dn2, dn2.position.x, -1.0 if d == "ERDoor_L" else 1.0])
	# (no parked private cars in the staff garage: it is for hospital vehicles, added with the ambulance job)

# tree/bush cards: back faces drawn as real faces with flipped normals (double-sided materials turned black on phones)
func two_sided_cards(mi: MeshInstance3D) -> void:
	var src: Mesh = mi.mesh
	var out := ArrayMesh.new()
	var ov := []
	for s0 in src.get_surface_count(): ov.append(mi.get_surface_override_material(s0))
	for s in src.get_surface_count():
		var nm := String(src.surface_get_material(s).resource_name) if src.surface_get_material(s) else ""
		var a := src.surface_get_arrays(s)
		if nm.contains("Card"):
			var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
			var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]; var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			var c := v.size()
			var v2 := v.duplicate(); v2.append_array(v)
			var n2 := n.duplicate(); for k in c: n2.append(-n[k])
			var uv2 := uv.duplicate(); uv2.append_array(uv)
			var ix2 := ix.duplicate()
			for k in range(0, ix.size(), 3): ix2.append_array([ix[k] + c, ix[k + 2] + c, ix[k + 1] + c])
			a = []; a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX] = v2; a[Mesh.ARRAY_NORMAL] = n2; a[Mesh.ARRAY_TEX_UV] = uv2; a[Mesh.ARRAY_INDEX] = ix2
		else:
			var keep := []; keep.resize(Mesh.ARRAY_MAX)
			for key in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_INDEX]: keep[key] = a[key]
			a = keep
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		out.surface_set_material(out.get_surface_count() - 1, src.surface_get_material(s))
	mi.mesh = out
	for s in out.get_surface_count(): mi.set_surface_override_material(s, ov[s])

# lifts: two doors on each level - garage (-1, staff only), ground (0), first floor (1, staff)
const LIFT_X := [2.6, 5.4]
const LIFT_LEVELS := {-1: [-4.6, 7.0], 0: [0.0, 5.3], 1: [3.8, 5.3]}    # level: [floor height, stand point y] (model local)
var lift_menu := false
var hosp_barrier: Node3D = null
var hosp_bar_t := 0.0

func is_staff() -> bool:
	return jobs_bridge != null and jobs_bridge.is_staff()          # hospital (EMS) licence holder, any rank

func can_lift(level: int) -> bool:                                 # floor 0 public, 1 and -1 staff (jobs_config.json access.lift)
	return jobs_bridge != null and jobs_bridge.can_lift(level)

func garage_ok() -> bool:                                          # staff garage: on foot any staff; private car paramedic+; ambulance its driver
	return jobs_bridge != null and jobs_bridge.garage_ok()

func near_lift() -> int:
	# returns 0 if not at a lift door, otherwise the current level + 10 (so level 0 is not "false")
	if player == null or in_car or car_state != "" or hosp_doors.is_empty(): return 0
	var lp: Vector3 = player.global_position - HOSP_POS          # godot local: x, up, -y
	for lx in LIFT_X:
		if abs(lp.x - lx) < 1.0:
			for lv in LIFT_LEVELS:
				var L: Array = LIFT_LEVELS[lv]
				if abs(lp.y - L[0]) < 1.2 and abs(-lp.z - L[1]) < 1.0: return lv + 10
	return 0

func lift_go(level: int) -> void:
	var cur := near_lift()
	if cur == 0 or not LIFT_LEVELS.has(level): return
	if not can_lift(level): return
	var lp: Vector3 = player.global_position - HOSP_POS
	var L: Array = LIFT_LEVELS[level]
	player.global_position = HOSP_POS + Vector3(lp.x, L[0] + 0.1, -(L[1] - 0.2))
	player.velocity = Vector3.ZERO
	lift_menu = false

func lift_btn_rect(i: int) -> Rect2:      # menu buttons, top to bottom: level 1, 0, -1
	var vs := get_viewport().get_visible_rect().size
	return Rect2(Vector2(vs.x * 0.5 - 170, vs.y * 0.5 - 130 + i * 88), Vector2(340, 74))

func barrier_update(dt: float) -> void:
	# staff-only gate at the garage ramp: opens for staff (on foot or by car) close to it
	if hosp_barrier == null: return
	var bp := hosp_barrier.global_position
	var who: Vector3 = car.global_position if in_car and car else player.global_position
	var want := 1.0 if (garage_ok() and who.distance_to(bp + Vector3(0, 0, -3.2)) < 11.0) else 0.0
	hosp_bar_t = move_toward(hosp_bar_t, want, dt / 1.2)
	hosp_barrier.rotation.x = deg_to_rad(82.0) * hosp_bar_t * hosp_bar_t * (3.0 - 2.0 * hosp_bar_t)

# ---- real props (Sketchfab models): swing doors SD_<id>_<A|B|S>_<n|p>, garage roll door Roll_1, the rest get box collision
var swing_doors: Array = []      # [node, base_rot_y, sign, centre(global), t, door id, blocker CollisionShape3D]
var roll_door: Node3D = null
var roll_base := 1.0
var roll_t := 0.0
var roll_body: CollisionShape3D = null
func hospital_props() -> void:
	if not ResourceLoader.exists("res://world/tokyo/hospital_props.glb"): return
	var n := load_model("res://world/tokyo/hospital_props.glb"); add_child(n); n.position = HOSP_POS
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var nm := String(m.name)
		m.visibility_range_end = 70.0
		var c: Vector3 = m.global_transform * m.mesh.get_aabb().get_center()
		add_seats(m, nm)
		if nm.begins_with("SD_"):
			var parts := nm.split("_")
			# jobs: invisible blocker, solid only while this door is locked for the player (doors have no collision)
			var blk := StaticBody3D.new(); var bcs := CollisionShape3D.new(); var bbx := BoxShape3D.new()
			var ab0 := m.mesh.get_aabb(); bbx.size = (ab0.size * m.scale.abs()).max(Vector3(0.15, 0.15, 0.15))
			bcs.shape = bbx; bcs.disabled = true; blk.add_child(bcs); m.add_child(blk); blk.position = ab0.get_center()
			blk.scale = Vector3.ONE / m.scale.abs().max(Vector3(0.001, 0.001, 0.001))
			swing_doors.append([m, m.rotation.y, -1.0 if parts[3].begins_with("n") else 1.0, c, 0.0, int(parts[1]), bcs, false, 0.0])   # .. open?, time far
		elif nm.begins_with("Roll"):
			roll_door = m; roll_base = m.scale.y
			var sb := StaticBody3D.new(); roll_body = CollisionShape3D.new(); var bs := BoxShape3D.new()
			var ab := m.mesh.get_aabb(); bs.size = ab.size * Vector3(m.scale.x, m.scale.y, m.scale.z).abs()
			roll_body.shape = bs; sb.add_child(roll_body); n.add_child(sb); sb.global_position = c
		elif nm.contains("LiftFront") or nm.contains("ORLight") or nm.contains("DDFrame") or nm.contains("Curtains") or nm.contains("Cupboard"):
			pass
		else:
			var sb2 := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bx := BoxShape3D.new()
			var ab2 := m.mesh.get_aabb(); bx.size = ab2.size * m.scale.abs() * 0.92
			cs.shape = bx; sb2.add_child(cs); m.add_child(sb2); sb2.position = ab2.get_center()
			sb2.scale = Vector3.ONE / m.scale.abs().max(Vector3(0.001, 0.001, 0.001))

# ------------------------------------------------------------------ seats: SitPoint markers on the hospital furniture
# measured from hospital_props.glb (mesh-local, front = +Z for all, checked on renders): [seat height, places, pelvis depth behind the front edge]
const SEAT_TYPES := {"MeetChair": [0.445, 1, 0.20], "OfficeChair": [0.595, 1, 0.22], "LeatherChair": [0.565, 1, 0.24],
	"Bench": [0.455, 3, 0.20], "Sofa": [0.405, 3, 0.28], "ArmChair": [0.405, 1, 0.28], "Lounge": [0.415, 1, 0.30]}
var sit_points: Array[SitPoint] = []

func add_seats(m: MeshInstance3D, nm: String) -> void:
	if not nm.begins_with("PR_"): return
	var t := nm.substr(3).get_slice("_", 0).get_slice(".", 0).rstrip("0123456789")
	if not SEAT_TYPES.has(t): return
	var d: Array = SEAT_TYPES[t]
	var ab := m.mesh.get_aabb()
	var n: int = d[1]
	for i in n:
		var lx := ab.position.x + ab.size.x * (i + 0.5) / n                   # places spread along the seat width
		var sp := SitPoint.new(); sp.seat_height = d[0]; sp.seat_depth = d[2]; sp.kind = t
		add_child(sp)
		var front := m.global_transform * Vector3(lx, ab.position.y, ab.end.z - 0.04)   # floor, under the front edge
		var fwd := (m.global_basis * Vector3(0, 0, 1)); fwd.y = 0; fwd = fwd.normalized()
		sp.global_transform = Transform3D(Basis.looking_at(-fwd, Vector3.UP), front)    # marker +Z = the way the sitter faces
		sit_points.append(sp)

func nearest_seat(max_d := 1.6) -> SitPoint:
	var best: SitPoint = null; var bd := max_d
	if player == null: return null
	for s in sit_points:
		var dd := s.global_position.distance_to(player.global_position)
		if dd < bd and abs(s.global_position.y - player.global_position.y) < 0.6 and s.is_free() and seat_reachable(s): best = s; bd = dd
	return best

func seat_reachable(s: SitPoint) -> bool:
	# the player must be in front of the seat, and the straight line to the spot in front of it must be clear
	var fwd := s.global_basis.z; fwd.y = 0; fwd = fwd.normalized()
	var to_p := player.global_position - s.global_position; to_p.y = 0
	if to_p.length() > 0.05 and to_p.normalized().dot(fwd) < 0.2: return false
	var spot := s.global_position + fwd * 0.55 + Vector3(0, 0.5, 0)
	var q := PhysicsRayQueryParameters3D.create(player.global_position + Vector3(0, 0.5, 0), spot)
	q.exclude = [player.get_rid()]
	if not get_world_3d().direct_space_state.intersect_ray(q).is_empty(): return false
	var sh := PhysicsShapeQueryParameters3D.new(); var cy := CylinderShape3D.new(); cy.radius = 0.22; cy.height = 1.0
	sh.shape = cy; sh.transform = Transform3D(Basis(), spot + Vector3(0, 0.15, 0)); sh.exclude = [player.get_rid()]
	return get_world_3d().direct_space_state.intersect_shape(sh, 1).is_empty()

func near_door() -> int:                    # index of the closest swing door within reach (-1: none)
	if player == null or in_car: return -1
	var best := -1; var bd := 1.9
	for i in swing_doors.size():
		var dd: float = swing_doors[i][3].distance_to(player.global_position)
		if dd < bd and abs(swing_doors[i][3].y - player.global_position.y) < 2.5: bd = dd; best = i
	return best

func door_toggle() -> void:
	var i := near_door()
	if i < 0: return
	var d: Array = swing_doors[i]
	if jobs_bridge and not jobs_bridge.door_allowed(d[5]):
		if ui_host: ui_host.toast("الباب مقفل - خاص بالطاقم")
		return
	d[7] = not d[7]; d[8] = 0.0

func can_sit_toggle() -> bool:
	if model == null or in_car or near_car() or near_lift() != 0: return false
	if model.state == CharacterRig.S.SIT: return true
	if jobs_bridge and jobs_bridge.context_code() != "": return false     # a job action (reception, lockers, MMU, patient) owns the "enter" slot
	return model.state == CharacterRig.S.GROUND and nearest_seat() != null

func sit_toggle() -> void:
	if model.state == CharacterRig.S.SIT: model.stand()
	else:
		var s := nearest_seat()
		if s: auto_run = false; model.sit(s, 2.0)

func props_update(dt: float) -> void:
	if player == null: return
	var pp: Vector3 = player.global_position
	for d in swing_doors:
		var ok: bool = jobs_bridge == null or jobs_bridge.door_allowed(d[5])
		if not ok: d[7] = false
		if d[7] and pp.distance_to(d[3]) > 6.0:                          # an open door closes by itself 12 s after you leave it
			d[8] += dt
			if d[8] > 12.0: d[7] = false
		else: d[8] = 0.0
		(d[6] as CollisionShape3D).disabled = d[4] > 0.5                  # a closed (or closing) door blocks the way
		var want := 1.0 if d[7] else 0.0
		d[4] = move_toward(d[4], want, dt / 0.55)
		var e: float = d[4] * d[4] * (3.0 - 2.0 * d[4])
		(d[0] as Node3D).rotation.y = d[1] + d[2] * deg_to_rad(95.0) * e
	if roll_door:
		var who: Vector3 = car.global_position if (in_car and car) else pp
		var want2 := 1.0 if (garage_ok() and who.distance_to(roll_door.global_position) < (14.0 if in_car else 7.0)) else 0.0
		roll_t = move_toward(roll_t, want2, dt / 2.5)
		roll_door.scale.y = roll_base * (1.0 - 0.93 * roll_t)
		if roll_body: roll_body.disabled = roll_t > 0.7

var er_doors: Array = []
var er_door_t := 0.0
func parked_car(pos: Vector3, ry: float, tint: Color) -> void:
	# a parked (static) copy of the car for decoration, with a simple box collision
	var sb := StaticBody3D.new(); sb.position = pos; sb.rotation.y = ry
	var m := load_model("res://models/car_logan.glb"); sb.add_child(m)
	for mi in m.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		(mi as MeshInstance3D).visibility_range_end = 80.0
		for i in mesh.get_surface_count():
			var mat := mesh.surface_get_material(i) as BaseMaterial3D
			if mat == null: continue
			mat = mat.duplicate(); var nm := mat.resource_name.to_lower()
			if nm.begins_with("windowmask"): mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mat.cull_mode = BaseMaterial3D.CULL_DISABLED
			elif nm.begins_with("textlogos") or nm.begins_with("taillightbump") or nm.begins_with("headlights"): mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; mat.alpha_scissor_threshold = 0.4
			else: mat.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
			if nm.begins_with("gimap"): mat.albedo_color = tint
			(mi as MeshInstance3D).set_surface_override_material(i, mat)
	var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(1.66, 1.4, 4.2); cs.shape = bx; cs.position = Vector3(0, 0.75, 0); sb.add_child(cs)
	add_child(sb)

func hosp_door_update(dt: float) -> void:
	if not er_doors.is_empty() and player != null:
		var ce := HOSP_POS + Vector3(29.0, 1.0, 17.85)                       # ER doorway (local x 29, y -17.85)
		var who: Vector3 = car.global_position if in_car and car else player.global_position
		var want2 := 1.0 if who.distance_to(ce) < (9.0 if in_car else 4.5) else 0.0
		er_door_t = move_toward(er_door_t, want2, dt / 0.9)
		var e2 := er_door_t * er_door_t * (3.0 - 2.0 * er_door_t)
		for d in er_doors: (d[0] as Node3D).position.x = d[1] + d[2] * 2.45 * e2
	# automatic sliding doors (like a lift): each leaf slides sideways behind the fixed glass
	if hosp_doors.is_empty() or player == null: return
	var c := HOSP_POS + Vector3(-6.0, 1.0, 10.0)               # centre of the doorway (local x -6, y -10)
	var want := 1.0 if (not in_car and player.global_position.distance_to(c) < 4.5) else 0.0
	hosp_door_t = move_toward(hosp_door_t, want, dt / 0.9)
	var e := hosp_door_t * hosp_door_t * (3.0 - 2.0 * hosp_door_t)
	for d in hosp_doors: (d[0] as Node3D).position.x = d[1] + d[2] * 1.42 * e

func tokyo_spawn() -> Vector3:
	# a street point near the centre: a ray from the sky that lands on the ground, not on a roof
	var space := get_world_3d().direct_space_state
	for r in range(0, 400, 6):
		for k in 12:
			var a := k * TAU / 12.0
			var p := Vector3(cos(a) * r, 400, sin(a) * r)
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p, p - Vector3(0, 800, 0)))
			if hit and hit.collider is StaticBody3D and (hit.collider.get_parent() as Node).name.begins_with("Ground") and hit.position.y < 30.0:
				var clear := true
				for d in [Vector3(4, 0, 0), Vector3(-4, 0, 0), Vector3(0, 0, 4), Vector3(0, 0, -4)]:
					var q: Vector3 = hit.position + Vector3(0, 1.0, 0)
					if space.intersect_ray(PhysicsRayQueryParameters3D.create(q, q + d)): clear = false
				if clear: return hit.position
	return Vector3(0, 20, 0)

func environment_and_sun() -> void:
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

func street() -> void:
	var asphalt := pbr("asphalt", 4.0); var pave := pbr("pavement", 1.6); var kerb := pbr("kerb", 1.0)
	var x0 := -60.0; var x1 := L + 160.0; var len := x1 - x0; var cx := (x0 + x1) / 2
	# road + plaza in front of the library
	box(Vector3(len, 0.1, RW + 140), Vector3(cx, -0.05, zS / 2), asphalt)
	box(Vector3(70, 0.12, 170), Vector3(L + 35, 0.06, zS / 2), pave)
	for z in [SW / 2, zS - SW / 2]:
		box(Vector3(L, 0.15, SW), Vector3(L / 2, 0.075, z), pave)
		var kz: float = SW - 0.1 if z < 5 else zS - SW + 0.1
		box(Vector3(L, 0.16, 0.2), Vector3(L / 2, 0.08, kz), kerb)
	# lane markings
	var white := flat(Color(0.9, 0.9, 0.86), 0.7)
	var x := 2.0
	while x < L:
		box(Vector3(3.0, 0.012, 0.15), Vector3(x + 1.5, 0.006, zS / 2), white); x += 7.0
	# zebra crossing near the library
	for k in 8:
		box(Vector3(3.2, 0.012, 0.5), Vector3(L - 4, 0.006, SW + 0.8 + k * 1.4), white)
	# physics: ground plane + sidewalks with a chamfered kerb so the player steps up smoothly
	var gb := StaticBody3D.new(); var gc := CollisionShape3D.new(); gc.shape = WorldBoundaryShape3D.new(); gb.add_child(gc); add_child(gb)
	for side in [0, 1]:
		var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var cv := ConvexPolygonShape3D.new()
		var zin: float = 0.0 if side == 0 else zS
		var zout: float = SW if side == 0 else zS - SW
		var s := 1.0 if side == 0 else -1.0
		var pts := PackedVector3Array()
		for xx in [0.0, L]:
			pts.append(Vector3(xx, 0, zin)); pts.append(Vector3(xx, 0.15, zin)); pts.append(Vector3(xx, 0.15, zout - s * 0.3)); pts.append(Vector3(xx, 0, zout))
		cv.points = pts; cs.shape = cv; sb.add_child(cs); add_child(sb)

func buildings() -> void:
	var near := load_model("res://models/haussmann_near.glb"); apply_materials(near)
	var far := load_model("res://models/haussmann_far.glb"); apply_materials(far)
	var proxy := BoxMesh.new(); proxy.size = Vector3(BW, 24.5, 13.5)
	for i in NB:
		for side in [0, 1]:
			var pos := Vector3(i * BW, 0, 0) if side == 0 else Vector3((i + 1) * BW, 0, zS)
			var rot := 0.0 if side == 0 else PI
			var a := near.duplicate() as Node3D; a.position = pos; a.rotation.y = rot; add_child(a)
			var b := far.duplicate() as Node3D; b.position = pos; b.rotation.y = rot; add_child(b)
			for mi in a.find_children("*", "MeshInstance3D", true, false):
				mi.visibility_range_end = 45.0; mi.visibility_range_end_margin = 4.0
			for mi in b.find_children("*", "MeshInstance3D", true, false):
				mi.visibility_range_begin = 45.0; mi.visibility_range_begin_margin = 4.0
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			# cheap shadow caster for the far version
			var sh := MeshInstance3D.new(); sh.mesh = proxy; sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			sh.position = Vector3(i * BW + BW / 2, 12.25, -6.75 if side == 0 else zS + 6.75)
			sh.visibility_range_begin = 45.0; sh.visibility_range_begin_margin = 4.0
			add_child(sh)
			static_box(Vector3(BW, 30, 14), Vector3(i * BW + BW / 2, 15, -7 if side == 0 else zS + 7))
	# side walls closing the blocks at the street start
	var plaster := pbr("plaster", 3.0)
	box(Vector3(0.4, 26, 14), Vector3(-0.2, 13, -7), plaster)
	box(Vector3(0.4, 26, 14), Vector3(-0.2, 13, zS + 7), plaster)

func landmarks() -> void:
	# Bibliothèque Nationale closing the street, facing it (front of the model is +Z -> turn it to -X)
	var lib := load_model("res://models/library.glb")
	lib.rotation.y = -PI / 2
	lib.position = Vector3(L + 45 + 37, 0, zS / 2 - 1)
	add_child(lib)
	for mi in lib.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var n := mesh.surface_get_material(i).resource_name if mesh.surface_get_material(i) else ""
			if n.begins_with("Stone") or n.begins_with("Column"):
				mesh.surface_set_material(i, pbr("stone", 2.4, false, Color(1.0, 0.95, 0.86)))
			elif n.find("lass") >= 0:
				mesh.surface_set_material(i, flat(Color(0.12, 0.2, 0.28), 0.05, 0.6))
	static_box(Vector3(66, 60, 154), Vector3(L + 45 + 33, 30, zS / 2))
	# hill with the Maqam Echahid on the skyline behind the south side
	var hill := MeshInstance3D.new(); var sm := SphereMesh.new()
	sm.radius = 260; sm.height = 140; sm.radial_segments = 48; sm.rings = 16
	hill.mesh = sm; hill.position = Vector3(L / 2, -20, zS + 330)
	hill.material_override = flat(Color(0.33, 0.42, 0.24), 0.95)
	add_child(hill)
	var maq := load_model("res://models/maqam.glb")
	maq.position = Vector3(L / 2, 48, zS + 330); maq.rotation.y = 0.4
	add_child(maq)

func leaf_cluster_mesh() -> ArrayMesh:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new(); rng.seed = 5
	for k in 55:
		var c := Vector3(rng.randf_range(-1, 1) * 2.0, rng.randf_range(-1, 1) * 1.1 + 6.3, rng.randf_range(-1, 1) * 2.0)
		if c.length() > 7.0: continue
		var b := Basis(Vector3(rng.randf(), rng.randf(), rng.randf()).normalized(), rng.randf() * TAU)
		var s := rng.randf_range(0.9, 1.4)
		var a := b * Vector3(-s, -s, 0) + c; var bb := b * Vector3(s, -s, 0) + c; var cc := b * Vector3(s, s, 0) + c; var d := b * Vector3(-s, s, 0) + c
		var n := (b * Vector3.BACK).normalized().lerp((c - Vector3(0, 6.3, 0)).normalized(), 0.7).normalized()
		for v in [[a, Vector2(0, 1)], [bb, Vector2(1, 1)], [cc, Vector2(1, 0)], [a, Vector2(0, 1)], [cc, Vector2(1, 0)], [d, Vector2(0, 0)]]:
			st.set_normal(n); st.set_uv(v[1]); st.add_vertex(v[0])
	return st.commit()

func trees_and_lamps() -> void:
	var leaves := StandardMaterial3D.new()
	leaves.albedo_texture = T("leaves_albedo"); leaves.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	leaves.alpha_scissor_threshold = 0.5; leaves.cull_mode = BaseMaterial3D.CULL_DISABLED; leaves.roughness = 0.8
	leaves.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var trunk := CylinderMesh.new(); trunk.top_radius = 0.16; trunk.bottom_radius = 0.24; trunk.height = 6.0
	trunk.material = pbr("bark", 1.0)
	var canopy := leaf_cluster_mesh(); canopy.surface_set_material(0, leaves)
	var pole := CylinderMesh.new(); pole.top_radius = 0.06; pole.bottom_radius = 0.1; pole.height = 6.0
	var iron := flat(Color(0.08, 0.1, 0.1), 0.45, 0.6); pole.material = iron
	var lantern := BoxMesh.new(); lantern.size = Vector3(0.35, 0.55, 0.35)
	var lm := flat(Color(0.95, 0.93, 0.85), 0.2); lm.emission_enabled = true; lm.emission = Color(1, 0.9, 0.7); lm.emission_energy_multiplier = 0.2
	lantern.material = lm
	var arm := BoxMesh.new(); arm.size = Vector3(0.06, 0.06, 1.2); arm.material = iron
	var trees: Array[Transform3D] = []; var lamps: Array[Transform3D] = []
	var x := 6.0
	while x < L - 3:
		for z in [SW - 0.9, zS - SW + 0.9]:
			trees.append(Transform3D(Basis(Vector3.UP, randf() * TAU), Vector3(x, 0.15, z)))
			static_box(Vector3(0.5, 3, 0.5), Vector3(x, 1.5, z))
		x += 17.0
	x = 12.0
	while x < L - 3:
		lamps.append(Transform3D(Basis(), Vector3(x, 0.15, SW - 0.35)))
		lamps.append(Transform3D(Basis(Vector3.UP, PI), Vector3(x + 5.75, 0.15, zS - SW + 0.35)))
		x += 23.0
	for pair in [[trunk, trees, Vector3(0, 3.0, 0)], [canopy, trees, Vector3.ZERO], [pole, lamps, Vector3(0, 3.0, 0)], [arm, lamps, Vector3(0, 5.9, 0.6)], [lantern, lamps, Vector3(0, 5.6, 1.15)]]:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = pair[0]
		var list: Array = pair[1]; mm.instance_count = list.size()
		for i in list.size():
			var t: Transform3D = list[i]
			mm.set_instance_transform(i, t * Transform3D(Basis(), pair[2]))
		var mmi := MultiMeshInstance3D.new(); mmi.multimesh = mm; add_child(mmi)

# ------------------------------------------------------------------ player (One State style movement)
const WALK_SPEED := 1.5      # walk = Rocketbox m_walk_fast_01 ground speed (fixed, like One State)
const SPRINT_SPEED := 5.8    # run = Rocketbox m_run_fast_01 ground speed (no foot sliding)
const ANIM_WALK := 1.5       # measured ground speed of the walk clip
const ANIM_RUN := 5.84       # measured ground speed of the run clip
var sprint := false
var look_idle := 0.0
var jump_vel := 0.0
var cam_far := false
var jump_delay := 0.0
const STEP := 0.38
var drop_f := 0.0
var auto_run := false
var sprint_lock_zone := false
var joy_home := Vector2.ZERO

func make_player() -> void:
	player = CharacterBody3D.new(); player.position = Vector3(8, 0.3, SW + 2.5)
	var cs := CollisionShape3D.new(); var cap := CapsuleShape3D.new(); cap.radius = 0.3; cap.height = 1.8
	cs.shape = cap; cs.position.y = 0.9; player.add_child(cs)
	add_child(player)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--char="): char_i = int(a.substr(7))
		if a == "--fullmap": map_full = true; map_zoom = 3.0
		if a == "--mapwide": map_zoom = 1.0
		if a == "--legendcat": legend_cat_open[1] = true
		if a == "--route": route_dest = 0; map_sel = 0
	set_model(CHARS[char_i])
	player.floor_max_angle = deg_to_rad(52); player.floor_snap_length = 0.45; player.floor_constant_speed = true
	player.floor_stop_on_slope = true; player.max_slides = 6
	cam_pivot = Node3D.new(); add_child(cam_pivot)
	spring = SpringArm3D.new(); spring.spring_length = 2.5; spring.margin = 0.2
	var sph := SphereShape3D.new(); sph.radius = 0.2; spring.shape = sph
	cam_pivot.add_child(spring)
	cam = Camera3D.new(); cam.fov = 60; cam.far = 3000; spring.add_child(cam)
	spring.add_excluded_object(player.get_rid())


# ------------------------------------------------------------------ the player's character (Microsoft Rocketbox avatars, MIT)
const LIB_M := "res://models/anims/anims_m.res"     # shared animation libraries (Rocketbox MIT, CMU mocap, Quaternius UAL CC0)
const LIB_F := "res://models/anims/anims_f.res"
const CHARS := [["res://models/chars/m12.glb", LIB_M], ["res://models/chars/m16.glb", LIB_M], ["res://models/chars/m17.glb", LIB_M],
	["res://models/chars/m06.glb", LIB_M], ["res://models/chars/m04.glb", LIB_M], ["res://models/chars/m20.glb", LIB_M],
	["res://models/chars/m14.glb", LIB_M], ["res://models/chars/f09.glb", LIB_F], ["res://models/chars/f06.glb", LIB_F]]
var char_i := 0

func set_model(entry: Array) -> void:
	# CharacterRig: avatar + AnimationTree (phase-synced walk/run, run-stop, turn in place, jump, sit) + foot/hand IK
	var ry := 0.0
	if model:
		ry = model.rotation.y; model.queue_free()
	model = CharacterRig.new(); player.add_child(model); model.rotation.y = ry
	model.setup(entry[0], entry[1])
	if jobs_bridge: jobs_bridge.apply_uniform(entry)     # uniform model while on duty (no-op until uniform models exist)

# ------------------------------------------------------------------ cars (Dacia Logan 2009 by Dave Love, Sketchfab, CC-BY 4.0)
var car: VehicleBody3D
var in_car := false
var car_steer := 0.0
var car_held := {}          # touch index -> held car button
# ---- fly mode (free camera to look at places): the character stays where he is
var fly := false
var fly_pos := Vector3.ZERO
var fly_fast := false
var fly_held := {}           # touch index -> "fly_up" / "fly_dn"

func can_fly() -> bool:
	return not in_car and car_state == "" and model != null and not model.is_busy()

func fly_toggle() -> void:
	if fly:
		fly = false; fly_held.clear(); return
	if not can_fly(): return
	fly = true; fly_fast = false; fly_held.clear(); auto_run = false; sprint = false
	fly_pos = cam_pivot.global_position + Vector3(0, 3, 0)

## lands the character on the ground under the flying camera (first surface hit straight down)
func fly_land() -> void:
	var q := PhysicsRayQueryParameters3D.create(fly_pos, fly_pos + Vector3(0, -1500, 0), 1)
	q.exclude = [player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if hit.is_empty(): toast_fly(); return
	player.global_position = hit.position + Vector3(0, 0.15, 0); player.velocity = Vector3.ZERO
	model.global_position = player.global_position
	cam_pivot.global_position = player.global_position + Vector3(0, 1.5, 0)
	fly = false; fly_held.clear()

func toast_fly() -> void:
	if ui_host: ui_host.toast("ما كاين حتى أرض تحتك")

func fly_step(input: Vector2, dt: float) -> void:
	var fwd := -Vector3(sin(yaw), 0, cos(yaw)); var right := Vector3(cos(yaw), 0, -sin(yaw))
	var dir := right * input.x + fwd * -input.y
	var up := 0.0
	for k in fly_held: up += 1.0 if fly_held[k] == "fly_up" else -1.0
	if Input.is_key_pressed(KEY_E): up += 1.0
	if Input.is_key_pressed(KEY_Q): up -= 1.0
	var spd := 55.0 if fly_fast else 14.0
	fly_pos += (dir * clamp(input.length(), 0.0, 1.0) + Vector3(0, clamp(up, -1.0, 1.0), 0)) * spd * dt
	fly_pos.y = clamp(fly_pos.y, -10.0, 700.0)
var car_state := ""         # "in" = getting in, "out" = getting out (Quaternius UAL sitting clips, CC0)
var car_t := 0.0
const SEAT := Vector3(0.37, -0.03, -0.12)      # driver seat in the Logan (left-hand drive)
const DOOR := Vector3(1.08, 0.0, -0.12)
const PEDAL := Vector3(0.0, 0.40, 0.62)        # ankles on the pedals, relative to the seat point
const DOOR_T := 0.4                           # seconds to open / close the door
var car_door: Node3D

func set_door(open_amount: float) -> void:
	if car_door: car_door.rotation.y = deg_to_rad(-68.0) * clamp(open_amount, 0.0, 1.0)

func car_pose(local: Vector3) -> void:
	model.global_transform = car.global_transform * Transform3D(Basis(), local)

const LOGAN_FORCE := 1630.0     # calibrated by the vehicle agent (engine_force is applied per driven wheel)
const LOGAN_TOP_KMH := 160.0
func make_car(pos: Vector3, ry: float) -> VehicleBody3D:
	var vb := VehicleBody3D.new(); vb.mass = 1100.0; vb.position = pos; vb.rotation.y = ry
	vb.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; vb.linear_damp = 0.053          # realistic Logan (owner: every car like the real one)
	vb.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; vb.center_of_mass = Vector3(0, 0.28, 0)
	var m := load_model("res://models/car_logan.glb"); vb.add_child(m)
	for mi in m.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var mat := mesh.surface_get_material(i) as BaseMaterial3D
			if mat == null: continue
			mat = mat.duplicate(); var n := mat.resource_name.to_lower()
			if n.begins_with("windowmask"):
				mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mat.cull_mode = BaseMaterial3D.CULL_DISABLED
			elif n.begins_with("textlogos") or n.begins_with("taillightbump") or n.begins_with("headlights"):
				mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; mat.alpha_scissor_threshold = 0.4
			else:
				mat.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
			(mi as MeshInstance3D).set_surface_override_material(i, mat)
	var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(1.66, 0.95, 4.2)
	cs.shape = bx; cs.position = Vector3(0, 0.82, 0); vb.add_child(cs)
	add_child(vb)
	car_door = m.find_child("Door_FL", true, false) as Node3D
	for w in m.find_children("Wheel_*", "", true, false):
		var vw := VehicleWheel3D.new(); var front: bool = (w as Node3D).name.contains("_F")
		vw.position = (w as Node3D).position + Vector3(0, 0.12, 0)
		vw.wheel_radius = 0.312; vw.wheel_rest_length = 0.12; vw.suspension_travel = 0.18
		vw.suspension_stiffness = 45.0; vw.suspension_max_force = 9000.0; vw.damping_compression = 2.2; vw.damping_relaxation = 2.8
		vw.wheel_friction_slip = 2.2; vw.wheel_roll_influence = 0.03
		vw.use_as_steering = front; vw.use_as_traction = front          # front-wheel drive like the real Logan
		vb.add_child(vw)
		(w as Node3D).reparent(vw, false); (w as Node3D).position = Vector3(0, -0.12, 0) * 0.0; (w as Node3D).rotation = Vector3.ZERO
	return vb

# ------------------------------------------------------------------ data-driven vehicles (agents/vehicles, CC BY 4.0 models)
const VK := preload("res://vehicles/vehicle_kit.gd")
var bikes: Array[VehicleBody3D] = []        # parked two-wheelers are balanced every frame
var picked: VehicleBody3D = null            # the vehicle spawned with the vehicles button (one at a time)
var pick_i := -1
const VEH_AR := {"ambulance": "إسعاف", "rescue_van": "الحماية المدنية - شاحنة إنقاذ", "police": "شرطة", "fire_truck": "الحماية المدنية - إطفاء",
	"army_truck": "الجيش - شاحنة", "army_jeep": "الجيش - سيارة رباعية", "press_van": "الصحافة", "taxi": "طاكسي", "bus": "حافلة المدينة",
	"garbage_truck": "شاحنة القمامة", "garbage_truck_xl": "شاحنة القمامة الكبيرة", "delivery_scooter": "دراجة التوصيل", "courier_van": "شاحنة التوصيل",
	"cargo_truck": "شاحنة الحاويات", "semi_tractor": "رأس الشاحنة", "semi_trailer": "مقطورة", "tow_truck": "شاحنة الإغاثة", "service_pickup": "سيارة الميكانيكي",
	"utility_platform": "سيارة الكهربائي", "civ_bukhanka": "قافلة (فورغون)", "civ_504_break": "رحلة (بريك)", "civ_404_pickup": "حمّال (بيكاب)",
	"civ_compact": "رمال ميني", "civ_hatchback": "بدر 1.4", "civ_sedan": "بدر 1.6", "civ_wagon": "بدر بريك", "civ_punto": "هلال GT", "civ_suv": "صقر 4x4",
	"civ_offroad": "جبل 4x4", "civ_pickup": "صقر بيكاب", "civ_l200": "أطلس بيكاب", "civ_evoque": "مجد", "moto_cb750": "غزال 750", "civ_coupe": "نجم كوبيه",
	"civ_930": "قمر توربو", "civ_r34": "رعد GT", "civ_sport": "فلك S", "moto_z1000": "عاصفة 1000", "moto_nr750": "برق 750R"}

## Spawns any vehicle id from res://vehicles/vehicles.json (does NOT touch `car` / `car_door`)
func make_vehicle(id: String, pos: Vector3, ry: float) -> VehicleBody3D:
	var vb := VK.spawn(self, id, load_model(VK.GLB_DIR + id + ".glb"), pos, ry)
	vb.brake = 40.0
	if VK.is_bike(vb): bikes.append(vb)
	return vb

## Per-car seat / door spot (vehicle-local). The Logan from make_car() has no meta -> the Logan constants.
func seat_pos() -> Vector3: return car.get_meta("seat", SEAT) if car else SEAT
func door_pos() -> Vector3: return car.get_meta("door", DOOR) if car else DOOR

func vehicles_idle(dt: float) -> void:
	for b in bikes:
		if is_instance_valid(b) and not (in_car and b == car): VK.balance_step(b, dt)
	bikes = bikes.filter(func(b: VehicleBody3D) -> bool: return is_instance_valid(b))

func set_hands_for_car() -> void:
	if car.has_meta("wheel_centre"):
		model.hands.wheel_centre = car.get_meta("wheel_centre"); model.hands.wheel_tilt = car.get_meta("wheel_tilt"); model.hands.wheel_radius = car.get_meta("wheel_radius")
	else:
		model.hands.wheel_centre = Vector3(0.37, 0.98, 0.33); model.hands.wheel_tilt = deg_to_rad(24.0); model.hands.wheel_radius = 0.185

## vehicles button (test phase): each tap puts the next vehicle 7 m in front of the camera, on the ground
func pick_next_vehicle() -> void:
	if in_car or car_state != "" or player == null: return
	var ids: Array = VK.db().keys()
	if ids.is_empty(): return
	pick_i = (pick_i + 1) % ids.size()
	var id: String = ids[pick_i]
	if is_instance_valid(picked):
		if car == picked: car = null
		picked.queue_free()
	var fwd := -Vector3(sin(yaw), 0, cos(yaw))
	var p := player.global_position + fwd * 7.0
	var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 30, 0), p + Vector3(0, -60, 0), 1)
	q.exclude = [player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if not hit.is_empty(): p.y = hit.position.y
	var heavy: bool = float(VK.spec(id)["mass_kg"]) > 3000.0
	picked = make_vehicle(id, p + Vector3(0, 0.8 if heavy else 0.6, 0), atan2(fwd.x, fwd.z) + PI / 2)
	if ui_host: ui_host.toast("%s - %d كم/سا" % [VEH_AR.get(id, id), int(VK.spec(id)["top_speed_kmh"])])

## the civilian vehicle the player can get into: the nearest of the Logan and the picked one
func civ_nearest(logan: VehicleBody3D, logan_door: Node3D) -> Array:
	if not is_instance_valid(picked) or player == null: return [logan, logan_door]
	if logan == null or player.global_position.distance_to(picked.global_position) < player.global_position.distance_to(logan.global_position):
		return [picked, picked.get_meta("door_node")]
	return [logan, logan_door]

func near_car() -> bool:
	return car != null and not in_car and car_state == "" and player != null and not model.is_busy() and player.global_position.distance_to(car.global_transform * door_pos()) < 3.2

func toggle_car() -> void:
	if car == null: return
	if car_state != "": return
	if in_car:
		if abs(car.linear_velocity.length()) > 2.0: return                     # stop first
		car_state = "out"; car_t = 0.0; car.engine_force = 0.0; car.brake = 40.0
		model.ext_begin()
	elif player.global_position.distance_to(car.global_transform * door_pos()) < 2.5:
		in_car = true; auto_run = false; car_state = "in"; car_t = 0.0
		player.collision_layer = 0; player.collision_mask = 0; player.velocity = Vector3.ZERO
		car.brake = 40.0; spring.add_excluded_object(car.get_rid())
		model.ext_begin()

func finish_exit() -> void:
	in_car = false; car_state = ""
	player.global_position = car.global_transform * door_pos() + Vector3(0, 0.15, 0)
	player.velocity = Vector3.ZERO; player.collision_layer = 1; player.collision_mask = 1
	model.ext_end()
	model.transform = Transform3D(Basis(Vector3.UP, atan2(car.global_basis.z.x, car.global_basis.z.z)), Vector3.ZERO)

var flip_t := 0.0
func car_stability(dt: float) -> void:
	# keep the car on its wheels: soft anti-roll torque, and put it back upright if it ever ends on its side/roof
	var up := car.global_basis.y
	if car.has_meta("balance"): VK.balance_step(car, dt)                  # two-wheelers: lean/upright controller
	else: car.apply_torque(up.cross(Vector3.UP) * 8.2 * car.mass - car.angular_velocity * Vector3(1, 0, 1) * 0.82 * car.mass)
	if up.y < 0.35 and car.linear_velocity.length() < 2.0:
		flip_t += dt
		if flip_t > 1.5:
			flip_t = 0.0
			var ry := atan2(car.global_basis.z.x, car.global_basis.z.z)
			car.global_transform = Transform3D(Basis(Vector3.UP, ry), car.global_position + Vector3(0, 1.2, 0))
			car.linear_velocity = Vector3.ZERO; car.angular_velocity = Vector3.ZERO
	else:
		flip_t = 0.0

func drive(input: Vector2, dt: float) -> void:
	car_stability(dt)
	model.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt)                  # advances the rig's clips / keeps the driver seated
	if car_state != "":
		car_stability(dt)
		car_t += dt
		var dur: float = model.clip_length("sit_in" if car_state == "in" else "sit_out")
		player.global_position = car.global_position + Vector3(0, 3, 0)
		var tin := car_t - DOOR_T                                              # time inside the sit animation
		if car_state == "in":
			set_door(min(car_t / DOOR_T, 1.0) if tin < dur else 1.0 - (tin - dur) / DOOR_T)
			if tin >= 0.0 and model.ext_clip != "sit_in" and tin < dur:
				model.ext_play("sit_in")
			car_pose(door_pos().lerp(seat_pos(), smoothstep(0.0, 1.0, clamp(tin / (dur * 0.8), 0.0, 1.0))))
			if tin >= dur + DOOR_T:
				set_door(0.0); car_state = ""; car.brake = 0.0
				set_hands_for_car(); model.ext_drive(car, seat_pos())                       # drive loop + hands on the wheel + feet on the pedals
		else:
			set_door(min(car_t / DOOR_T, 1.0) if tin < dur else 1.0 - (tin - dur) / DOOR_T)
			if tin >= 0.0 and model.ext_clip != "sit_out" and tin < dur: model.ext_play("sit_out")
			car_pose(seat_pos().lerp(door_pos(), smoothstep(0.0, 1.0, clamp((tin - dur * 0.2) / (dur * 0.8), 0.0, 1.0))))
			if tin >= dur + DOOR_T:
				set_door(0.0); finish_exit()
		return
	player.global_position = car.global_position + Vector3(0, 3, 0)       # (collision off) keeps the capsule out of the way
	car_pose(seat_pos())
	var fwd_v := car.global_basis.z
	var v := car.linear_velocity.dot(fwd_v)                                 # m/s, + = forward
	var held: Array = car_held.values()
	if not held.is_empty() or ("--drive" not in OS.get_cmdline_user_args() and "--vehgas" not in OS.get_cmdline_user_args()):
		input = Vector2((1.0 if "c_right" in held else 0.0) - (1.0 if "c_left" in held else 0.0), (1.0 if "c_brake" in held else 0.0) - (1.0 if "c_gas" in held else 0.0))
		if Input.is_key_pressed(KEY_UP) or Input.is_key_pressed(KEY_DOWN) or Input.is_key_pressed(KEY_LEFT) or Input.is_key_pressed(KEY_RIGHT):
			input = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	if car.has_meta("vid"):
		car_steer = VK.drive_step(car, -input.y, input.x, car_steer, dt)      # engine/limiter/brake/reverse/steering from vehicles.json
	else:
		var thr := -input.y
		car.brake = 0.0
		if thr > 0.05:
			car.engine_force = (LOGAN_FORCE * thr if v * 3.6 < LOGAN_TOP_KMH else 0.0) if v > -0.5 else 0.0   # real Logan: 0-100 ~13 s, 160 km/h
			if v < -0.5: car.brake = 45.0
		elif thr < -0.05:
			if v > 0.8: car.engine_force = 0.0; car.brake = 55.0 * -thr          # brake first
			else: car.engine_force = 2000.0 * thr                                # then reverse
		else:
			car.engine_force = 0.0; car.brake = 6.0                              # engine braking
		var max_st: float = lerp(0.6, 0.18, clamp(abs(v) / 25.0, 0.0, 1.0))     # less steering at speed
		car_steer = move_toward(car_steer, -input.x * max_st, 2.5 * dt)
		car.steering = car_steer
	# camera behind the car when the player is not steering it
	look_idle += dt
	if look_idle > 0.6 and look_id < 0 and abs(v) > 1.0:
		var want := atan2(fwd_v.x, fwd_v.z) + (PI if v > 0 else 0.0)
		yaw = lerp_angle(yaw, want, 1.0 - exp(-2.5 * dt))

func cloth(base: String, uvs: float, two_sided := true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = T(base + "_albedo"); m.normal_enabled = true; m.normal_texture = T(base + "_normal")
	m.roughness_texture = T(base + "_rough"); m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.uv1_scale = Vector3(uvs, uvs, 1)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if two_sided: m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

func dress(root: Node) -> void:
	# MakeHuman materials come in as alpha-blended: make the solid parts opaque, cut-out the hair/brows/lashes
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mi as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var om := mesh.surface_get_material(i)
			if not (om is StandardMaterial3D): continue
			var n := om.resource_name
			var m := (om as StandardMaterial3D).duplicate() as StandardMaterial3D
			if n.contains("eyebrow") or n.contains("eyelash") or n.contains("short02") or n.contains("opacity"):
				m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m.alpha_scissor_threshold = 0.35
				m.cull_mode = BaseMaterial3D.CULL_DISABLED
			else:
				m.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
			if n.ends_with("_head"): m.rim_enabled = true; m.rim = 0.15; m.rim_tint = 0.5
			if n == "Skin":
				m.roughness = 0.6; m.rim_enabled = true; m.rim = 0.2; m.rim_tint = 0.5
			if n.contains("casualsuit"):
				m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.roughness = 0.9
			mi.set_surface_override_material(i, m)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON

func _physics_process(dt: float) -> void:
	# safety net: on foot and not in a sit/car sequence, the player always collides (never walks through walls)
	if player and model and not in_car and car_state == "" and model.state == CharacterRig.S.GROUND and model._seq.is_empty() and player.collision_mask == 0:
		player.collision_layer = 1; player.collision_mask = 1; model.remove_meta("col") if model.has_meta("col") else null
	if player == null or car == null: return          # (Tokyo: until the spawn point is found)
	hosp_door_update(dt); vehicles_idle(dt)
	barrier_update(dt)
	route_update(dt)
	props_update(dt)
	if lift_menu and near_lift() == 0 and not "--liftmenu" in OS.get_cmdline_user_args(): lift_menu = false
	var input := joy_vec
	if auto_run and joy_id < 0: input = Vector2(0, -1)
	var kb := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	if kb.length() > 0.1: input = kb
	var want_sprint := sprint or auto_run or Input.is_key_pressed(KEY_SHIFT)
	if in_car and "--vehgas" in OS.get_cmdline_user_args(): input = Vector2(0, -1)
	if "--drive" in OS.get_cmdline_user_args():          # test hook: get in the car and drive off
		if not in_car and car_state == "" and _frames >= 10 and not _drive_started: _drive_started = true; player.global_position = car.global_position + Vector3(0, 0, -1.5); toggle_car()
		if in_car: input = Vector2(0.25 if (_frames > 120 and not "--straight" in OS.get_cmdline_user_args()) else 0.0, -1)
	if in_car:
		drive(input, dt); return
	if "--fly" in OS.get_cmdline_user_args():           # test hook: fly up and forward
		if not fly and _frames == 30: fly_toggle()
		if fly and _frames < 400: fly_held = {99: "fly_up"} if _frames < 200 else {}; input = Vector2(0, -1)
	if fly:
		fly_step(input, dt)
		var fv := player.velocity; fv.x = 0.0; fv.z = 0.0
		fv.y = 0.0 if player.is_on_floor() else fv.y - 20.0 * dt
		player.velocity = fv; player.move_and_slide()
		model.locomotion(Vector2.ZERO, Vector3.ZERO, player.is_on_floor(), dt); return
	if model.is_busy():                                   # sitting / standing up: the rig owns the body
		model.locomotion(Vector2.ZERO, Vector3.ZERO, true, dt); return
	var fwd := -Vector3(sin(yaw), 0, cos(yaw))
	var right := Vector3(cos(yaw), 0, -sin(yaw))
	var dir := right * input.x + fwd * -input.y
	var amt: float = clamp(input.length(), 0.0, 1.0)
	var target_speed: float = (SPRINT_SPEED if want_sprint and amt > 0.3 else WALK_SPEED)   # One State: one walk speed
	var v := player.velocity
	var hv := Vector2(v.x, v.z)
	var tv := Vector2(dir.x, dir.z).normalized() * target_speed if amt > 0.08 else Vector2.ZERO
	var spd := hv.length(); var tspd := tv.length()
	model.pre_move(dir * amt, spd, player.is_on_floor())                    # standing + stick behind him -> turn-in-place clip
	var rig_ctrl := model.has_control()                                     # run-stop / turn: the clip's root motion moves him
	if rig_ctrl:
		var cv := model.control_velocity(); hv = Vector2(cv.x, cv.z)
	elif tspd > 0.01:
		var cur := atan2(hv.x, hv.y) if spd > 0.3 else atan2(tv.x, tv.y)
		var d := wrapf(atan2(tv.x, tv.y) - cur, -PI, PI)
		if abs(d) > 2.5 and spd > 3.0: spd *= 0.7                             # sharp U-turn while running: plant and turn
		cur += clamp(d, -13.0 * dt, 13.0 * dt)                                # ~90 degrees in 0.12 s
		var acc := 8.0 if tspd > 2.0 else 4.0                                 # walk: 4 m/s2 = the first step of the mocap (no skating)
		spd = move_toward(spd, tspd, (acc if tspd > spd else 10.0) * dt)
		hv = Vector2(sin(cur), cos(cur)) * spd
	else:
		hv = hv.move_toward(Vector2.ZERO, 6.0 * dt)                           # 0.25 s walk stop (a run stop plays run_stop)
	v.x = hv.x; v.z = hv.y
	if jump_delay > 0.0:
		jump_delay -= dt
		if jump_delay <= 0.0 and player.is_on_floor(): v.y = 4.8; player.floor_snap_length = 0.0
	if player.is_on_floor() and v.y <= 0.0:
		v.y = 0.0; player.floor_snap_length = 0.45
	else:
		v.y -= 20.0 * dt
	if player.is_on_floor() and amt > 0.08 and not rig_ctrl:
		step_up(Vector3(tv.x, 0, tv.y).normalized() * 0.12)
	player.velocity = v; player.move_and_slide()
	var hs := hv.length()
	if hs > 0.15:
		var want := atan2(hv.x, hv.y)
		if not rig_ctrl: model.rotation.y = lerp_angle(model.rotation.y, want, 1.0 - exp(-10.0 * dt))
		# camera swings back behind the character when the player is not steering it
		look_idle += dt
		# only when he moves forward or sideways: walking back towards the camera keeps the view (like GTA / One State),
		# otherwise camera and character chase each other in circles
		var toward_cam := Vector2(dir.x, dir.z).normalized().dot(Vector2(fwd.x, fwd.z)) < -0.35
		if look_idle > 0.8 and look_id < 0 and not toward_cam:
			yaw = lerp_angle(yaw, want + PI, 1.0 - exp(-1.6 * dt))
	var real := Vector2(player.velocity.x, player.velocity.z) if player.is_on_floor() else hv
	model.locomotion(real, dir * amt, player.is_on_floor(), dt)            # gait blend, stop/turn/jump states, lean, foot IK

func _process(dt: float) -> void:
	if player == null or car == null: return          # (Tokyo: until the spawn point is found)
	hosp_door_update(dt)
	barrier_update(dt)
	props_update(dt)
	if lift_menu and near_lift() == 0 and not "--liftmenu" in OS.get_cmdline_user_args(): lift_menu = false
	_shot_tick()
	# over-the-shoulder follow camera: just above head height, a little to the right
	var target := (car.global_position + Vector3(0, 1.6, 0)) if in_car else model.global_position + Vector3(0, 1.5, 0)   # follows the smoothed body, not the capsule
	if fly: target = fly_pos
	if cam_pivot.global_position.length() < 0.1: cam_pivot.global_position = target
	cam_pivot.global_position = cam_pivot.global_position.lerp(target, 1.0 - exp(-16.0 * dt))
	cam_pivot.rotation = Vector3(pitch, yaw, 0)
	if in_car: pass                     # the driver is placed in the seat by drive()
	elif model.is_busy(): pass            # sitting / car: the rig sets its own height
	elif player.is_on_floor():   # lower the hips when one foot stands lower (stairs going down / slopes)
		var drop: float = model.hip_drop()
		drop_f = lerp(drop_f, drop, 1.0 - exp(-6.0 * dt))                 # filtered: no shaking on stair edges
		model.position.y = lerp(model.position.y, drop_f, 1.0 - exp(-8.0 * dt))
	else:
		model.position.y = lerp(model.position.y, 0.0, 1.0 - exp(-12.0 * dt))
	spring.spring_length = lerp(spring.spring_length, 0.0 if fly else ((7.5 if cam_far else 5.5) if in_car else (4.0 if cam_far else 2.5)), 1.0 - exp(-6.0 * dt))
	spring.position = Vector3(0.0, 0, 0)
	if fps_label: fps_label.text = "%d FPS" % Engine.get_frames_per_second(); fps_label.visible = not map_full and (hud2 == null or "--fps" in OS.get_cmdline_user_args())
	if credits_label: credits_label.visible = not map_full
	if ui: ui.queue_redraw()

# ------------------------------------------------------------------ touch UI (One State style)
const JR := 92.0   # joystick ring radius (px, at 720p)
class Hud extends Control:
	var main
	func circle_btn(c: Vector2, r: float, active := false) -> void:
		draw_circle(c, r, Color(0.08, 0.09, 0.1, 0.38) if not active else Color(1, 0.78, 0.25, 0.55))
		draw_arc(c, r, 0, TAU, 48, Color(1, 1, 1, 0.28), 2.0, true)
	func runner(c: Vector2, k := 1.0, col := Color(1, 1, 1, 0.92)) -> void:
		var w := 5.0 * k
		draw_circle(c + Vector2(6, -22) * k, 6.5 * k, col)
		draw_line(c + Vector2(3, -13) * k, c + Vector2(-5, 7) * k, col, w, true)
		draw_line(c + Vector2(-5, 7) * k, c + Vector2(9, 21) * k, col, w, true)
		draw_line(c + Vector2(-5, 7) * k, c + Vector2(-19, 17) * k, col, w, true)
		draw_line(c + Vector2(-1, -9) * k, c + Vector2(15, -2) * k, col, w * .85, true)
		draw_line(c + Vector2(-1, -9) * k, c + Vector2(-15, -1) * k, col, w * .85, true)

	func car_hud() -> void:
		var held: Array = main.car_held.values()
		for b in ["c_left", "c_right"]:
			var p: Vector2 = main.btn_pos(b); circle_btn(p, 62, b in held)
			var sx := -1.0 if b == "c_left" else 1.0
			draw_colored_polygon(PackedVector2Array([p + Vector2(18 * sx, 0), p + Vector2(-12 * sx, -22), p + Vector2(-12 * sx, 22)]), Color(1, 1, 1, 0.92))
		var g: Vector2 = main.btn_pos("c_gas"); circle_btn(g, 70, "c_gas" in held)
		draw_rect(Rect2(g + Vector2(-17, -34), Vector2(34, 68)), Color(1, 1, 1, 0.92), false, 4)
		for k in 5: draw_line(g + Vector2(-9, -22 + k * 11), g + Vector2(9, -22 + k * 11), Color(1, 1, 1, 0.92), 3)
		var br: Vector2 = main.btn_pos("c_brake"); circle_btn(br, 56, "c_brake" in held)
		draw_rect(Rect2(br + Vector2(-26, -14), Vector2(52, 28)), Color(1, 1, 1, 0.92), false, 4)
		draw_line(br + Vector2(-14, 0), br + Vector2(14, 0), Color(1, 1, 1, 0.92), 4)
		var ex: Vector2 = main.btn_pos("c_exit"); circle_btn(ex, 40)
		draw_rect(Rect2(ex + Vector2(-14, -16), Vector2(20, 32)), Color.WHITE, false, 3)
		draw_line(ex + Vector2(2, 0), ex + Vector2(18, 0), Color.WHITE, 3); draw_colored_polygon(PackedVector2Array([ex + Vector2(20, 0), ex + Vector2(12, -7), ex + Vector2(12, 7)]), Color.WHITE)
		var kmh := int(round(abs(main.car.linear_velocity.dot(main.car.global_basis.z)) * 3.6))
		var f := ThemeDB.fallback_font; var c := Vector2(size.x / 2, size.y - 40)
		draw_string(f, c + Vector2(-60, 0), str(kmh), HORIZONTAL_ALIGNMENT_RIGHT, 80, 46, Color.WHITE)
		draw_string(f, c + Vector2(26, 0), "km/h", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(1, 1, 1, 0.8))

	func map_px(p: Vector3) -> Vector2:          # world (Godot) -> map image pixels; Godot -Z = north
		var i: Dictionary = main.map_info
		return Vector2((p.x - float(i.x0)) / float(i.mpp), (float(i.y1) + p.z) / float(i.mpp))

	func heading() -> Vector2:
		if main.in_car: var z: Vector3 = main.car.global_basis.z; return Vector2(z.x, z.z).normalized()
		var ry: float = main.model.rotation.y; return Vector2(sin(ry), cos(ry))

	func arrow(c: Vector2, f: Vector2, s: float) -> void:
		var sd := Vector2(-f.y, f.x)
		draw_colored_polygon(PackedVector2Array([c + f * s, c - f * s * 0.7 + sd * s * 0.75, c - f * s * 0.35, c - f * s * 0.7 - sd * s * 0.75]), Color(1.0, 0.82, 0.1))
		draw_polyline(PackedVector2Array([c + f * s, c - f * s * 0.7 + sd * s * 0.75, c - f * s * 0.35, c - f * s * 0.7 - sd * s * 0.75, c + f * s]), Color(0, 0, 0, 0.8), 1.5)

	var poi_box: StyleBoxFlat = null
	func poi_icon(c: Vector2, kind: String, s: float) -> void:
		var m = main
		if m.icon_tex == null or not m.ICON_RECT.has(kind): draw_circle(c, s * 0.6, Color(0.6, 0.6, 0.65)); return
		draw_texture_rect_region(m.icon_tex, Rect2(c - Vector2(s, s) * 1.15, Vector2(s, s) * 2.3), m.ICON_RECT[kind])
	func hosp_foot_draw(to_screen: Callable, clip := Rect2()) -> void:      # our buildings are not in the baked map image: draw their roofs
		for r in main.HOSP_FOOT:
			var pts := PackedVector2Array()
			for q in [Vector2(r.position.x, r.position.y), Vector2(r.end.x, r.position.y), Vector2(r.end.x, r.end.y), Vector2(r.position.x, r.end.y)]:
				pts.append(to_screen.call(main.HOSP_POS + Vector3(q.x, 0, -q.y)))
			if clip.size.x > 0:
				var cp := PackedVector2Array([clip.position, Vector2(clip.end.x, clip.position.y), clip.end, Vector2(clip.position.x, clip.end.y)])
				for poly in Geometry2D.intersect_polygons(pts, cp):
					if poly.size() >= 3: draw_colored_polygon(poly, Color(0.86, 0.86, 0.84))
			else:
				draw_colored_polygon(pts, Color(0.86, 0.86, 0.84))
	func minimap() -> void:
		var m = main
		if m.map_tex == null or m.player == null or m.map_info.is_empty(): return
		var r: Rect2 = m.MAP_RECT; var f := ThemeDB.fallback_font
		var me: Vector3 = m.car.global_position if (m.in_car and m.car) else m.player.global_position
		var span := 420.0 / float(m.map_info.mpp)                          # 420 m across
		var src := Rect2(map_px(me) - Vector2(span, span) / 2, Vector2(span, span))
		var full := Rect2(Vector2.ZERO, m.map_tex.get_size())
		draw_rect(r.grow(3), Color(0, 0, 0, 0.6)); draw_rect(r, Color(0.2, 0.22, 0.24))
		var cl := src.intersection(full)
		if cl.size.x > 1 and cl.size.y > 1:
			var k := r.size.x / span
			draw_texture_rect_region(m.map_tex, Rect2(r.position + (cl.position - src.position) * k, cl.size * k), cl)
		var kk := r.size.x / span
		var to_mini := func(w: Vector3) -> Vector2: return r.position + (map_px(w) - src.position) * kk
		route_draw(func(w: Vector2) -> Vector2: return to_mini.call(Vector3(w.x, 0, w.y)), 4.0, r.grow(-2))
		if m.car and not m.in_car:
			var cp: Vector2 = to_mini.call(m.car.global_position)
			if r.has_point(cp): draw_rect(Rect2(cp - Vector2(5, 5), Vector2(10, 10)), Color(0.25, 0.6, 1.0))
		for pi in m.POIS.size():                                        # icons in view; the route target sticks to the edge
			var poi: Dictionary = m.POIS[pi]
			if m.legend_hidden.get(poi.cat, false) and pi != m.route_dest: continue
			var pc: Vector2 = to_mini.call(poi.pos)
			if pi == m.route_dest: poi_icon(pc.clamp(r.position + Vector2(12, 12), r.end - Vector2(12, 12)), poi.type, 9.0)
			elif r.grow(-8).has_point(pc) and (poi.tier <= 2 or m.map_full): poi_icon(pc, poi.type, 8.0)
		if m.jobs_bridge:                                               # job points, patient, ER, ambulance (stick to the edge)
			for mk in m.jobs_bridge.markers():
				var mp: Vector2 = to_mini.call(mk.pos)
				m.jobs_bridge.hud.draw_marker(self, mp.clamp(r.position + Vector2(10, 10), r.end - Vector2(10, 10)), mk, 6.0)
		arrow(r.get_center(), heading(), 11)
		draw_rect(r, Color(1, 1, 1, 0.5), false, 2)
		draw_string(f, Vector2(r.get_center().x - 6, r.position.y + 18), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color.WHITE)
		draw_line(r.position + Vector2(10, r.size.y - 12), r.position + Vector2(10 + r.size.x * 100.0 / 420.0, r.size.y - 12), Color.WHITE, 3)
		draw_string(f, r.position + Vector2(12, r.size.y - 18), "100 m", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color.WHITE)

	func full_map() -> void:
		var m = main; var vs := size; var f := ThemeDB.fallback_font
		draw_rect(Rect2(Vector2.ZERO, vs), Color(0.07, 0.07, 0.08))
		var ts: Vector2 = m.map_tex.get_size(); var k: float = m.map_fit() * m.map_zoom
		var hv: Vector2 = vs / (2.0 * k)
		m.map_pan = Vector2(clamp(m.map_pan.x, -ts.x / 2 + hv.x, ts.x / 2 - hv.x), clamp(m.map_pan.y, -ts.y / 2 + hv.y, ts.y / 2 - hv.y))
		var o: Vector2 = vs / 2 - (ts / 2 + m.map_pan) * k
		draw_texture_rect(m.map_tex, Rect2(o, ts * k), false)
		var me: Vector3 = m.car.global_position if (m.in_car and m.car) else m.player.global_position
		if ar_font == null: ar_font = load("res://fonts/IBMPlexSansArabic-Bold.ttf")
		var dfs := int(clamp(14.0 + m.map_zoom * 1.5, 16.0, 30.0))
		for dd in m.DISTRICTS:                                          # district names (Latin only)
			var dp: Vector2 = o + map_px(Vector3(dd[1], 0, dd[2])) * k
			var tw := f.get_string_size(dd[0], HORIZONTAL_ALIGNMENT_LEFT, -1, dfs).x
			draw_string(f, dp - Vector2(tw / 2, 0), dd[0], HORIZONTAL_ALIGNMENT_LEFT, -1, dfs, Color(0.75, 0.78, 0.83, 0.75))
		route_draw(func(w: Vector2) -> Vector2: return o + map_px(Vector3(w.x, 0, w.y)) * k, 6.0)
		var taken := {}
		for tier in [1, 2, 3]:
			for i in m.POIS.size():
				var pp: Dictionary = m.POIS[i]
				if pp.tier != tier or m.legend_hidden.get(pp.cat, false): continue
				var pc: Vector2 = o + map_px(pp.pos) * k
				if pc.x < -20 or pc.y < -20 or pc.x > vs.x + 20 or pc.y > vs.y + 20: continue
				var cell := Vector2i(floori(pc.x / 22.0), floori(pc.y / 22.0))
				if taken.has(cell) and i != m.map_sel: continue
				taken[cell] = true
				if i == m.map_sel: draw_circle(pc, 21, Color(1, 1, 1, 0.35))
				poi_icon(pc, pp.type, 12.0)
		if m.jobs_bridge:
			for mk in m.jobs_bridge.markers(): m.jobs_bridge.hud.draw_marker(self, o + map_px(mk.pos) * k, mk, 9.0)
		if m.car and not m.in_car: draw_rect(Rect2(o + map_px(m.car.global_position) * k - Vector2(6, 6), Vector2(12, 12)), Color(0.25, 0.6, 1.0))
		arrow(o + map_px(me) * k, heading(), 14)
		var bar := 1000.0 if k < 0.35 else (500.0 if k < 0.7 else (200.0 if k < 1.8 else 100.0))
		var km := bar / float(m.map_info.mpp) * k
		var sb0 := Vector2(vs.x / 2 - km / 2, vs.y - 22)
		draw_line(sb0 + Vector2(1, 1), sb0 + Vector2(km + 1, 1), Color(0, 0, 0, 0.6), 4); draw_line(sb0, sb0 + Vector2(km, 0), Color.WHITE, 3)
		draw_string(f, sb0 + Vector2(0, -8), ("1 km" if bar >= 1000.0 else "%d m" % int(bar)), HORIZONTAL_ALIGNMENT_CENTER, km, 15, Color.WHITE)
		var xr: Rect2 = m.map_close_rect()                         # close button
		if poi_box2 == null: poi_box2 = StyleBoxFlat.new(); poi_box2.set_corner_radius_all(10); poi_box2.anti_aliasing = true
		poi_box2.bg_color = Color(0.78, 0.16, 0.18, 0.95); draw_style_box(poi_box2, xr)
		var xc := xr.get_center()
		draw_line(xc + Vector2(-10, -10), xc + Vector2(10, 10), Color.WHITE, 4); draw_line(xc + Vector2(10, -10), xc + Vector2(-10, 10), Color.WHITE, 4)
		draw_string(f, Vector2(vs.x - 300, vs.y - 10), "Roads: © OpenStreetMap contributors (ODbL)", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1, 1, 1, 0.55))
		legend_draw(); card_draw()

	var poi_box2: StyleBoxFlat = null
	var _pills := {}
	func _pill(col: Color) -> StyleBoxFlat:
		if not _pills.has(col):
			var b := StyleBoxFlat.new(); b.set_corner_radius_all(11); b.anti_aliasing = true; b.bg_color = col; _pills[col] = b
		return _pills[col]
	var panel_box: StyleBoxFlat = null
	func route_draw(to_s: Callable, w: float, clip := Rect2()) -> void:
		if main.route_pts.size() < 2: return
		var pts := PackedVector2Array()
		for q in main.route_pts: pts.append(to_s.call(q))
		if clip.size.x > 0:
			for i in pts.size() - 1:
				var a := pts[i]; var b := pts[i + 1]
				if clip.has_point(a) or clip.has_point(b):
					draw_line(a.clamp(clip.position, clip.end), b.clamp(clip.position, clip.end), Color(0.66, 0.38, 1.0), w, true)
			return
		draw_polyline(pts, Color(0.1, 0.05, 0.2, 0.7), w + 3, true); draw_polyline(pts, Color(0.66, 0.38, 1.0), w, true)

	func legend_draw() -> void:
		var m = main
		var rows: Array = m.legend_layout()
		if panel_box == null: panel_box = StyleBoxFlat.new(); panel_box.set_corner_radius_all(14); panel_box.anti_aliasing = true; panel_box.bg_color = Color(0.05, 0.05, 0.06, 0.78)
		var last: Rect2 = rows[-1][0]
		if m.legend_open and last.end.y > m.legend_panel().end.y: last = Rect2(m.legend_panel().position + Vector2(10, 0), Vector2(0, m.legend_panel().size.y - 10))
		draw_style_box(panel_box, Rect2(rows[0][0].position - Vector2(10, 10), Vector2(rows[0][0].size.x + 20, last.end.y - rows[0][0].position.y + 20)))
		for row in rows:
			var r: Rect2 = row[0]
			match row[1]:
				"head":
					pass
					draw_string(ar_font, r.position + Vector2(0, 31), "دليل الخريطة", HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 16, 22, Color.WHITE)
					chevron(r.position + Vector2(26, 23), m.legend_open)
				"cat":
					if r.position.y < 134 or r.end.y > m.legend_panel().end.y: continue
					draw_line(r.position + Vector2(8, 0), r.position + Vector2(r.size.x - 8, 0), Color(1, 1, 1, 0.08), 1)
					var c: int = row[2]; var t0: String = m.CAT_TYPES[c][0]
					poi_icon(r.position + Vector2(r.size.x - 26, 22), t0, 10.0)
					draw_string(ar_font, r.position + Vector2(0, 30), m.MAP_CATS[c], HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 50, 19, Color(1, 0.84, 0.35))
					chevron(r.position + Vector2(18, 22), m.legend_cat_open.get(c, false))
					var on: bool = not m.legend_hidden.get(c, false)                # on/off switch
					var sw := Rect2(r.position + Vector2(36, 12), Vector2(40, 22))
					draw_style_box(_pill(Color(0.3, 0.75, 0.45) if on else Color(0.35, 0.36, 0.4)), sw)
					draw_circle(sw.position + Vector2(29 if on else 11, 11), 8, Color.WHITE)
					draw_string(ThemeDB.fallback_font, r.position + Vector2(80, 29), str(m.cat_count(c)), HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1, 1, 1, 0.6))
				"item":
					if r.position.y < 134 or r.end.y > m.legend_panel().end.y: continue
					draw_rect(r, Color(1, 1, 1, 0.04))
					var list: Array = m.pois_of(row[2]); var kk: int = m.legend_idx.get(row[2], 0)
					poi_icon(r.position + Vector2(r.size.x - 28, 22), row[2], 11.0)
					draw_string(ar_font, r.position + Vector2(0, 29), m.TYPE_AR.get(row[2], row[2]).split(" (")[0], HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 54, 18, Color.WHITE)
					var fnt := ThemeDB.fallback_font
					var cx := r.position + Vector2(18, 22)
					draw_colored_polygon(PackedVector2Array([cx + Vector2(-6, 0), cx + Vector2(5, -8), cx + Vector2(5, 8)]), Color(1, 1, 1, 0.85))
					draw_string(fnt, r.position + Vector2(30, 30), "%d/%d" % [kk + 1, list.size()], HORIZONTAL_ALIGNMENT_CENTER, 46, 19, Color(1, 1, 1, 0.9))
					var cy := r.position + Vector2(88, 22)
					draw_colored_polygon(PackedVector2Array([cy + Vector2(6, 0), cy + Vector2(-5, -8), cy + Vector2(-5, 8)]), Color(1, 1, 1, 0.85))

	func chevron(c: Vector2, open: bool) -> void:
		var pts := PackedVector2Array([c + Vector2(-7, -3), c + Vector2(0, 4), c + Vector2(7, -3)]) if open else PackedVector2Array([c + Vector2(3, -7), c + Vector2(-4, 0), c + Vector2(3, 7)])
		draw_polyline(pts, Color.WHITE, 3, true)

	func card_draw() -> void:
		var m = main
		if m.map_sel < 0: return
		var r: Rect2 = m.map_card_rect()
		if panel_box == null: return
		draw_style_box(panel_box, r)
		poi_icon(r.position + Vector2(r.size.x - 34, 32), m.POIS[m.map_sel].type, 13.0)
		draw_string(ar_font, r.position + Vector2(0, 42), m.POIS[m.map_sel].name, HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 62, 24, Color.WHITE)
		var b: Rect2 = m.map_route_btn(); var on: bool = m.route_dest == m.map_sel
		poi_box2.bg_color = Color(0.5, 0.3, 0.88) if not on else Color(0.35, 0.35, 0.38); draw_style_box(poi_box2, b)
		draw_string(ar_font, b.position + Vector2(0, 32), "إلغاء المسار" if on else "تحديد المسار", HORIZONTAL_ALIGNMENT_CENTER, b.size.x, 21, Color.WHITE)

	var ar_font: Font = null
	func lift_menu_draw() -> void:
		if not main.lift_menu: return
		if ar_font == null: ar_font = load("res://fonts/IBMPlexSansArabic-Bold.ttf")
		var cur: int = main.near_lift() - 10
		var labels := [["1", "الطابق 1 - الإدارة والطاقم"], ["0", "الطابق الأرضي - الاستقبال"], ["-1", "الكراج - خاص بالطاقم"]]
		var r0: Rect2 = main.lift_btn_rect(0)
		draw_rect(Rect2(r0.position - Vector2(14, 56), Vector2(r0.size.x + 28, 88 * 3 + 64)), Color(0.05, 0.07, 0.09, 0.82))
		draw_string(ar_font, r0.position + Vector2(r0.size.x / 2 - 60, -18), "المصعد", HORIZONTAL_ALIGNMENT_LEFT, -1, 28, Color(1, 1, 1, 0.9))
		for i in 3:
			var lv := 1 - i
			var r: Rect2 = main.lift_btn_rect(i)
			var here := lv == cur
			var locked: bool = not main.can_lift(lv)
			draw_rect(r, Color(1, 0.78, 0.25, 0.55) if here else (Color(0.3, 0.3, 0.3, 0.5) if locked else Color(0.16, 0.45, 0.55, 0.85)))
			draw_rect(r, Color(1, 1, 1, 0.35), false, 2.0)
			draw_string(ar_font, r.position + Vector2(18, 50), labels[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 36, Color.WHITE)
			draw_string(ar_font, r.position + Vector2(70, 48), labels[i][1], HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 80, 22, Color.WHITE)
	func _draw() -> void:
		if main.hud2: main.hud2.draw(self); return      # HUD v2
		lift_menu_draw()
		var vs := size
		if main.map_full and main.map_tex:
			full_map(); return
		minimap()
		if main.jobs_bridge: main.jobs_bridge.draw(self)                 # job chip, money, call card, treatment, context button
		if main.in_car:
			car_hud(); return
		var base: Vector2 = main.joy_base()
		# joystick: fixed base, knob follows the thumb; pushing past the top shows the sprint lock
		var fade := 1.0 if main.joy_id >= 0 else 0.55
		draw_circle(base, JR, Color(0.08, 0.09, 0.1, 0.28 * fade)); draw_arc(base, JR, 0, TAU, 64, Color(1, 1, 1, 0.3 * fade), 2.5, true)
		var knob: Vector2 = base + main.joy_vec * JR * 0.62
		draw_circle(knob, 40, Color(0.92, 0.92, 0.92, 0.85))
		for a in [0.0, PI / 2, PI, PI * 1.5]:
			var d := Vector2(cos(a), sin(a)); var t := knob + d * 22
			draw_colored_polygon(PackedVector2Array([t + d * 7, t - d * 3 + d.orthogonal() * 7, t - d * 3 - d.orthogonal() * 7]), Color(0.3, 0.3, 0.3, 0.9))
		if main.joy_id >= 0 or main.auto_run:
			var top: Vector2 = main.sprint_icon()
			var on: bool = main.sprint or main.auto_run
			circle_btn(top, 26, on); runner(top + Vector2(0, 2), 0.75)
			for k in 2:
				var y := base.y - JR - 14 - k * 11
				draw_polyline(PackedVector2Array([Vector2(base.x - 11, y + 6), Vector2(base.x, y), Vector2(base.x + 11, y + 6)]), Color(1, 0.8, 0.2, 0.95 if on else 0.55), 3.5, true)
		# fly mode button (plane) under the character button; while flying only the fly controls show
		var fb: Vector2 = main.btn_pos("fly"); circle_btn(fb, 30, main.fly)
		draw_colored_polygon(PackedVector2Array([fb + Vector2(0, -16), fb + Vector2(3, -6), fb + Vector2(16, 2), fb + Vector2(16, 6), fb + Vector2(3, 2), fb + Vector2(2, 10), fb + Vector2(7, 14), fb + Vector2(7, 17), fb + Vector2(0, 14), fb + Vector2(-7, 17), fb + Vector2(-7, 14), fb + Vector2(-2, 10), fb + Vector2(-3, 2), fb + Vector2(-16, 6), fb + Vector2(-16, 2), fb + Vector2(-3, -6)]), Color.WHITE)
		if main.fly:
			if ar_font == null: ar_font = load("res://fonts/IBMPlexSansArabic-Bold.ttf")
			var held: Array = main.fly_held.values()
			var ub: Vector2 = main.btn_pos("fly_up"); circle_btn(ub, 46, "fly_up" in held)
			draw_colored_polygon(PackedVector2Array([ub + Vector2(-16, 8), ub + Vector2(0, -12), ub + Vector2(16, 8)]), Color.WHITE)
			var db: Vector2 = main.btn_pos("fly_dn"); circle_btn(db, 46, "fly_dn" in held)
			draw_colored_polygon(PackedVector2Array([db + Vector2(-16, -8), db + Vector2(0, 12), db + Vector2(16, -8)]), Color.WHITE)
			var fs: Vector2 = main.btn_pos("fly_fast"); circle_btn(fs, 40, main.fly_fast)
			for k in 2: draw_polyline(PackedVector2Array([fs + Vector2(-12 + k * 11, -10), fs + Vector2(-2 + k * 11, 0), fs + Vector2(-12 + k * 11, 10)]), Color.WHITE, 4.0, true)
			var lp: Vector2 = main.btn_pos("fly_land"); circle_btn(lp, 40)
			draw_line(lp + Vector2(0, -14), lp + Vector2(0, 6), Color.WHITE, 4.0); draw_colored_polygon(PackedVector2Array([lp + Vector2(-9, 2), lp + Vector2(0, 12), lp + Vector2(9, 2)]), Color.WHITE)
			draw_line(lp + Vector2(-14, 16), lp + Vector2(14, 16), Color.WHITE, 3.0)
			draw_string(ar_font, lp + Vector2(-60, 66), "انزل هنا", HORIZONTAL_ALIGNMENT_CENTER, 120, 20, Color.WHITE)
			draw_string(ar_font, fs + Vector2(-60, 66), "سريع", HORIZONTAL_ALIGNMENT_CENTER, 120, 20, Color.WHITE)
			draw_string(ar_font, fb + Vector2(-140, 8), "وضع الطيران", HORIZONTAL_ALIGNMENT_RIGHT, 100, 20, Color.WHITE)
			return
		# right side buttons: big action (hand), jump, sprint toggle, camera distance
		if main.near_lift() != 0 and not main.near_car():                    # lift button: up/down arrows
			var lb: Vector2 = main.btn_pos("enter"); circle_btn(lb, 40)
			draw_colored_polygon(PackedVector2Array([lb + Vector2(-11, -5), lb + Vector2(0, -19), lb + Vector2(11, -5)]), Color.WHITE)
			draw_colored_polygon(PackedVector2Array([lb + Vector2(-11, 5), lb + Vector2(0, 19), lb + Vector2(11, 5)]), Color.WHITE)
		if main.near_door() >= 0 and not main.near_car() and main.near_lift() == 0 and not main.can_sit_toggle():   # door button
			var dbp: Vector2 = main.btn_pos("enter"); circle_btn(dbp, 40, main.swing_doors[main.near_door()][7])
			draw_rect(Rect2(dbp + Vector2(-10, -17), Vector2(20, 34)), Color.WHITE, false, 3.5)
			draw_circle(dbp + Vector2(5, 2), 2.8, Color.WHITE)
		if main.can_sit_toggle():                                           # sit / stand button: a seat within 1.6 m, no car or lift near
			var sb: Vector2 = main.btn_pos("enter"); circle_btn(sb, 40, main.model.state == CharacterRig.S.SIT)
			draw_line(sb + Vector2(-9, -16), sb + Vector2(-9, 4), Color.WHITE, 4.0)          # chair: back
			draw_line(sb + Vector2(-9, 4), sb + Vector2(11, 4), Color.WHITE, 4.0)            # seat
			draw_line(sb + Vector2(-9, 4), sb + Vector2(-9, 17), Color.WHITE, 3.5); draw_line(sb + Vector2(11, 4), sb + Vector2(11, 17), Color.WHITE, 3.5)
		if main.near_car():                                                 # get-in button: only next to the car
			var en: Vector2 = main.btn_pos("enter"); circle_btn(en, 40)
			draw_arc(en, 17, 0, TAU, 32, Color.WHITE, 3.5)
			draw_circle(en, 4.5, Color.WHITE)
			draw_line(en + Vector2(-17, 0), en + Vector2(-4, 0), Color.WHITE, 3.5); draw_line(en + Vector2(4, 0), en + Vector2(17, 0), Color.WHITE, 3.5)
			draw_line(en + Vector2(0, 4), en + Vector2(0, 17), Color.WHITE, 3.5)
		# (fist button hidden until fighting exists)
		var jb: Vector2 = main.btn_pos("jump"); circle_btn(jb, 40)
		draw_polyline(PackedVector2Array([jb + Vector2(-13, 6), jb + Vector2(0, -8), jb + Vector2(13, 6)]), Color.WHITE, 5, true)
		draw_line(jb + Vector2(-13, 15), jb + Vector2(13, 15), Color.WHITE, 4, true)
		var chb: Vector2 = main.btn_pos("char"); circle_btn(chb, 30)
		draw_circle(chb + Vector2(0, -8), 7, Color.WHITE); draw_colored_polygon(PackedVector2Array([chb + Vector2(-12, 14), chb + Vector2(-9, 2), chb + Vector2(9, 2), chb + Vector2(12, 14)]), Color.WHITE)
		var cb: Vector2 = main.btn_pos("cam"); circle_btn(cb, 30)
		draw_rect(Rect2(cb + Vector2(-13, -8), Vector2(20, 16)), Color.WHITE, false, 3)
		draw_colored_polygon(PackedVector2Array([cb + Vector2(7, -2), cb + Vector2(14, -7), cb + Vector2(14, 7), cb + Vector2(7, 2)]), Color.WHITE)

func map_fit() -> float:
	var vs := get_viewport().get_visible_rect().size; var ts: Vector2 = map_tex.get_size()
	return max(vs.x / ts.x, vs.y / ts.y)          # the map covers the whole screen

func joy_base() -> Vector2:
	if joy_id >= 0: return joy_origin
	if hud2: return hud2.joy_rest()                    # HUD v2
	var vs := get_viewport().get_visible_rect().size
	return Vector2(190, vs.y - 165)

func sprint_icon() -> Vector2:
	return joy_base() + Vector2(0, -JR - 62)

func btn_pos(n: String) -> Vector2:
	if hud2: return hud2.btn_pos(n)                    # HUD v2
	var vs := get_viewport().get_visible_rect().size
	match n:
		"act": return Vector2(vs.x - 150, vs.y - 230)
		"enter": return Vector2(vs.x - 290, vs.y - 330)
		"jump": return Vector2(vs.x - 70, vs.y - 330)
		"run": return Vector2(vs.x - 75, vs.y - 105)
		"cam": return Vector2(vs.x - 45, 170)
		"char": return Vector2(vs.x - 45, 245)
		"fly": return Vector2(vs.x - 45, 320)
		"veh": return Vector2(vs.x - 45, 395)
		"fly_up": return Vector2(vs.x - 80, vs.y - 300)
		"fly_dn": return Vector2(vs.x - 80, vs.y - 150)
		"fly_land": return Vector2(vs.x - 240, vs.y - 300)
		"fly_fast": return Vector2(vs.x - 240, vs.y - 150)
		"c_left": return Vector2(120, vs.y - 120)
		"c_right": return Vector2(290, vs.y - 120)
		"c_gas": return Vector2(vs.x - 120, vs.y - 150)
		"c_brake": return Vector2(vs.x - 290, vs.y - 105)
		"c_exit": return Vector2(vs.x - 110, vs.y - 330)
	return Vector2.ZERO

func make_ui() -> void:
	var layer := CanvasLayer.new(); add_child(layer)
	ui = Hud.new(); ui.main = self; ui.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS; ui.set_anchors_preset(Control.PRESET_FULL_RECT); ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(ui)
	fps_label = Label.new(); fps_label.position = Vector2(256, 12); fps_label.add_theme_font_size_override("font_size", 22)
	layer.add_child(fps_label)
	var cr := Label.new(); cr.add_theme_font_size_override("font_size", 11); cr.modulate = Color(1, 1, 1, 0.55)
	cr.text = "Car: \"2009 Dacia Logan\" by Dave Love (Sketchfab), CC BY 4.0  ·  Characters: Microsoft Rocketbox (MIT)  ·  Motion: Microsoft Rocketbox (MIT), CMU Graphics Lab mocap, Quaternius UAL (CC0)  ·  Map: 3D city model PLATEAU (MLIT Japan), CC BY 4.0  ·  Map roads: © OpenStreetMap contributors (ODbL)  ·  Facades: ambientCG (CC0) · Trees: Poly Haven (CC0) · Hospital props: Sketchfab artists, CC BY 4.0 (loxfear, EDIIIC, gunnarcorrea, daonware, demagdev, sousinho, MateoParra, NicolasVB, Matt_LeMoine, maxencerouillet, pistonstone, LukasBobor, EvanPetrov, exiS7-Gs, anasrar, cyclonicninja69, hippostance, MH..., giimann, Melonpolygons, muwanga, AleixoAlonso, RenendStudio, ahmagh2e, UgurYksk) · Furniture, plants, photos: Poly Haven (CC0) · Vehicles: Sketchfab artists, CC BY 4.0 (comrade1280, GRIP420, davidbroutian, hawol, Alex.Ka., cmitche1, PusztaiAndras, ondrasaur, egelsky, Lexyc16, Mehrdad995GTa, medraphc, minghau, EmanuelRestrepoVelez, VIS-All, Pavlo_Holubov, David_Holiday) · Countryside: ambientCG, Poly Haven (CC0) · Font: IBM Plex Sans Arabic (OFL) · Full list: CREDITS.txt"
	cr.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); cr.position = Vector2(12, -20); layer.add_child(cr); credits_label = cr
	kit = UiKit.new()                                   # loads res://fonts/IBMPlexSansArabic-Bold.ttf
	var kit_layer := CanvasLayer.new(); kit_layer.layer = 5; add_child(kit_layer)     # above the Hud layer (1)
	ui_host = kit.make_host(); kit_layer.add_child(ui_host)
	ui_host.modal_changed.connect(func(is_open: bool) -> void:     # drop held sticks / buttons when a screen opens
		if is_open: joy_id = -1; joy_vec = Vector2.ZERO; look_id = -1; sprint = false; auto_run = false; car_held.clear())
	get_tree().set_quit_on_go_back(false)               # Android back closes the top screen instead of quitting
	# ---- jobs (res://jobs/): licences, duty, ranks, pay, EMS calls, staff access
	jobs_bridge = JobsBridge.new(); jobs_bridge.name = "Jobs"
	jobs_bridge.setup(self)                             # loads res://jobs/data/*.json and user://saves/local.json
	add_child(jobs_bridge)
	jobs_bridge.set_toast_sink(func(t: String, k: StringName) -> void: ui_host.toast(t, k))   # one toast system: the UI kit's
	if not "--hudv1" in OS.get_cmdline_user_args():     # HUD v2: money, job status and the context chip are drawn by hud_v2
		hud2 = HudV2.new(self); jobs_bridge.hud.v2 = true
		fps_label.visible = false

func _notification(what: int) -> void:
	if jobs_bridge and (what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST):
		jobs_bridge.on_app_paused()                     # save the profile when Android sends the app to background

func _input(e: InputEvent) -> void:
	if ui_host and ui_host.captures(e): return          # touches on an open screen / dialog / bubble belong to the UI
	if jobs_bridge and not map_full and not lift_menu and jobs_bridge.touch(e): return   # call card, treatment, job context button
	var vs := get_viewport().get_visible_rect().size
	if e is InputEventScreenTouch:
		if e.pressed:
			if map_full:
				if map_close_rect().grow(8).has_point(e.position): map_full = false; map_touch.clear(); map_tap.clear(); return
				map_touch[e.index] = e.position; map_tap[e.index] = [e.position, false]; return
			if lift_menu:
				for i in 3:
					if lift_btn_rect(i).has_point(e.position): lift_go(1 - i); return
				lift_menu = false; return
			if map_tex and (hud2.minimap_hit(e.position) if hud2 else MAP_RECT.has_point(e.position)):
				map_full = true; map_zoom = 3.0; map_sel = -1
				var me0: Vector3 = car.global_position if (in_car and car) else player.global_position
				map_pan = ui.map_px(me0) - map_tex.get_size() / 2; return
			if hud2 and hud2.hit("phone", e.position): hud2.phone_tap(); return     # HUD v2
			if in_car:
				for b in ["c_left", "c_right", "c_gas", "c_brake"]:
					if hit(b, e.position, 75): car_held[e.index] = b; return
				if hit("c_exit", e.position, 50): car_held.clear(); toggle_car(); return
				if look_id < 0: look_id = e.index; look_last = e.position; look_idle = 0.0
				return
			if hit("fly", e.position, 38) and (fly or can_fly()): fly_toggle(); return
			if not fly and hit("veh", e.position, 38): pick_next_vehicle(); return
			if fly:
				for b in ["fly_up", "fly_dn"]:
					if hit(b, e.position, 55): fly_held[e.index] = b; return
				if hit("fly_fast", e.position, 50): fly_fast = not fly_fast; return
				if hit("fly_land", e.position, 50): fly_land(); return
			if not fly and hit("jump", e.position, 48):
				if player.is_on_floor() and jump_delay <= 0.0:
					var jd := model.request_jump()       # CMU mocap jump: crouch -> take-off delay; running jump = no crouch
					if jd >= 0.0: jump_delay = jd
				return
			if not fly and hit("cam", e.position, 38): cam_far = not cam_far; return
			if not fly and hit("char", e.position, 38):
				char_i = (char_i + 1) % CHARS.size(); set_model(CHARS[char_i]); return
			if not fly and hud2 and hud2.hit("enter", e.position): hud2.do_action(); return     # HUD v2: the one action chip (car > lift > job > sit > door)
			if not fly and near_car() and e.position.distance_to(btn_pos("enter")) < 44: toggle_car(); return
			if not fly and near_lift() != 0 and e.position.distance_to(btn_pos("enter")) < 44: lift_menu = not lift_menu; return
			if not fly and can_sit_toggle() and e.position.distance_to(btn_pos("enter")) < 44: sit_toggle(); return
			if not fly and near_door() >= 0 and e.position.distance_to(btn_pos("enter")) < 44: door_toggle(); return
			if e.position.x < vs.x * 0.45 and e.position.y > vs.y * 0.3 and joy_id < 0:
				# floating joystick: it appears where the thumb lands; touching it again cancels the sprint lock
				joy_id = e.index; joy_origin = e.position; auto_run = false; _joy_update(e.position)
			elif look_id < 0 and e.position.x > vs.x * 0.35:
				look_id = e.index; look_last = e.position; look_idle = 0.0
		else:
			if e.index == joy_id:
				# released on the sprint icon -> the character keeps running by himself
				# released while sprinting -> he keeps running by himself, the camera steers him
				if sprint_lock_zone: auto_run = true
				sprint_lock_zone = false
				joy_id = -1; joy_vec = Vector2.ZERO; sprint = false
			if e.index == look_id: look_id = -1; look_idle = 0.0
			if map_full and map_tap.has(e.index):
				if not map_tap[e.index][1] and map_touch.size() == 1: map_tap_at(e.position)
				map_tap.erase(e.index)
			car_held.erase(e.index); map_touch.erase(e.index); fly_held.erase(e.index)
	elif e is InputEventScreenDrag:
		if map_full and map_touch.has(e.index):
			var prev: Vector2 = map_touch[e.index]
			if map_tap.has(e.index) and (e.position as Vector2).distance_to(map_tap[e.index][0]) > 14.0: map_tap[e.index][1] = true
			if map_touch.size() >= 2: for ti in map_tap: map_tap[ti][1] = true
			if map_touch.size() >= 2:
				var other: Vector2 = map_touch[map_touch.keys().filter(func(k): return k != e.index)[0]]
				var d0 := prev.distance_to(other); var d1 := (e.position as Vector2).distance_to(other)
				if d0 > 10.0: map_zoom = clamp(map_zoom * d1 / d0, 1.0, 9.0)
			elif map_tap.has(e.index) and legend_open and legend_panel().has_point(map_tap[e.index][0]):
				var rows := legend_layout(); var last: Rect2 = rows[-1][0]
				var content: float = last.end.y + legend_scroll - 140.0
				legend_scroll = clamp(legend_scroll - (e.position - prev).y, 0.0, max(0.0, content - (legend_panel().size.y - 70.0)))
			else:
				map_pan -= (e.position - prev) / (map_fit() * map_zoom)
			map_touch[e.index] = e.position
			return
		if e.index == joy_id:
			_joy_update(e.position)
		elif e.index == look_id:
			var d2: Vector2 = e.position - look_last; look_last = e.position; look_idle = 0.0
			yaw -= d2.x * 0.006; pitch = clamp(pitch - d2.y * 0.004, -1.45 if fly else -1.0, 0.6 if fly else 0.3)

func _joy_update(p: Vector2) -> void:
	var d := (p - joy_base()) / JR
	# sprint lock: thumb pushed beyond the ring towards the top (the ^^ arrows)
	# push past the ring in ANY direction = run; dragging onto the ^^ icon and letting go = keep running alone
	sprint = d.length() > (1.1 if sprint else 1.3) or p.distance_to(sprint_icon()) < 46   # hysteresis: no flicker when circling
	sprint_lock_zone = p.distance_to(sprint_icon()) < 46                     # only the ^^ icon locks the run
	joy_vec = d.limit_length(1.0)

# ------------------------------------------------------------------ test hook: --shot=path [--cam=x,y,z,tx,ty,tz] [--walk]
var _frames := 0
var _drive_started := false
func _shot_tick() -> void:
	var args := OS.get_cmdline_user_args()
	var shot := ""
	for a in args:
		if a.begins_with("--shot="): shot = a.substr(7)
		if a.begins_with("--yaw="): yaw = float(a.substr(6))
		if a.begins_with("--pitch="): pitch = float(a.substr(8))
		if a.begins_with("--pos=") and _frames == 8:
			var p := a.substr(6).split_floats(",")
			player.position = Vector3(p[0], p[1], p[2]); cam_pivot.global_position = player.position + Vector3(0, 1.55, 0)
		if a == "--walk": joy_vec = Vector2(0, -1)
		if a.begins_with("--sitat=") and _frames == 30 and sit_points.size() > 0:     # test hook: sit on seat i
			var sp: SitPoint = sit_points[clamp(int(a.substr(8)), 0, sit_points.size() - 1)]
			player.global_position = sp.global_position + sp.global_basis.z * 1.2 + Vector3(0, 0.05, 0)
			cam_pivot.global_position = player.global_position + Vector3(0, 1.5, 0)
		if a.begins_with("--sitat=") and _frames == 45 and sit_points.size() > 0:
			print("SIT ", model.sit(nearest_seat(2.0)), " seats=", sit_points.size())
		if a == "--run": auto_run = true
		if a == "--sprintui": joy_id = 0; joy_origin = Vector2(260, 520); joy_vec = Vector2(0, -1); sprint = true
	for a2 in args:                                           # test hook: --vehtest=<id>: spawn it, get in, full gas, print km/h
		if not a2.begins_with("--vehtest="): continue
		var vid := a2.substr(10)
		if _frames == 15:
			var ids: Array = VK.db().keys(); pick_i = ids.find(vid) - 1; pick_next_vehicle()
		if _frames == 70 and is_instance_valid(picked): car = picked; car_door = picked.get_meta("door_node"); player.global_position = picked.global_transform * door_pos(); toggle_car()
		if in_car and car == picked and _frames % 60 == 0: print("VT ", vid, " t=", _frames, " kmh=", int(car.linear_velocity.length() * 3.6), " up=", snappedf(car.global_basis.y.y, 0.01), " st=", car_state)
	if "--nohud" in args and ui:                              # test hook: clean frames (no HUD)
		ui.visible = false
		if fps_label: fps_label.visible = false
		if credits_label: credits_label.visible = false
	if "--licence" in args and _frames == 30: open_licence_office()     # test hook: show the licence office screen
	if "--rayline" in args and _frames == 30:          # test hook: ground height along x=8, z 80..100
		var sp3 := get_world_3d().direct_space_state
		for zz in range(160, 201):
			var p1 := Vector3(-80.0 + (zz - 160) * 2.0, 60, 230.0)
			var h1 := sp3.intersect_ray(PhysicsRayQueryParameters3D.create(p1, p1 - Vector3(0, 100, 0)))
			if h1: print("RAY ", zz * 0.5, " ", snappedf(h1.position.y, 0.01), " ", (h1.collider.get_parent() as Node).name)
		get_tree().quit()
	if "--rayline" in args: _frames += 1; return
	if "--probe" in args and _frames == 30:          # test hook: find holes in ground collision around the hospital
		var sp2 := get_world_3d().direct_space_state
		var holes := 0
		for gx in range(-700, 701, 3):
			for gz in range(-700, 701, 3):
				var p0 := Vector3(gx, 400, gz)
				var h := sp2.intersect_ray(PhysicsRayQueryParameters3D.create(p0, p0 - Vector3(0, 900, 0)))
				if not h:
					holes += 1; print("HOLE ", gx, " ", gz)
		print("HOLES ", holes); get_tree().quit()
	if "--probe" in args: _frames += 1; return
	if "--trace" in args:
		_frames += 1
		if _frames % 20 == 0: print("TRACE ", _frames, " ", player.global_position, " car=", car.global_position if car else Vector3.ZERO, " in=", in_car, " st=", car_state, " floor=", player.is_on_floor(), " model_y=", model.position.y)
		if _frames >= (1500 if ("--drive" in args or "--walk" in args) else 400): get_tree().quit()
		return
	if shot == "": return
	_frames += 1
	var at := 50
	for a2 in args:
		if a2.begins_with("--at="): at = int(a2.substr(5))
	if "--liftmenu" in args and _frames == 60: lift_menu = true
	for a4 in args:                                   # test hook: --cam=x,y,z,tx,ty,tz  free camera (model-local hospital coords are converted by the caller)
		if a4.begins_with("--cam=") and _frames > 5:
			var cv := a4.substr(6).split_floats(",")
			var tc := get_node_or_null("TestCam") as Camera3D
			if tc == null: tc = Camera3D.new(); tc.name = "TestCam"; tc.fov = 70; add_child(tc); tc.current = true
			tc.global_position = Vector3(cv[0], cv[1], cv[2]); tc.look_at(Vector3(cv[3], cv[4], cv[5]))
	if "--carside" in args and car and _frames > 20:        # test hook: fixed side camera on the driver door
		var cc := get_node_or_null("TestCam") as Camera3D
		if cc == null: cc = Camera3D.new(); cc.name = "TestCam"; cc.fov = 30; add_child(cc); cc.current = true
		var side := 1.0
		for a3 in args:
			if a3.begins_with("--side="): side = float(a3.substr(7))
		cc.global_position = car.global_transform * Vector3(4.5 * side, 0.9, -0.12)
		cc.look_at(car.global_transform * Vector3(0.3, 0.75, -0.12))
	if _frames == at:
		var img := get_viewport().get_texture().get_image(); img.save_png(shot); get_tree().quit()


# ------------------------------------------------------------------ stairs: climb steps up to 38 cm like walking
func step_up(motion: Vector3) -> void:
	var t := player.global_transform
	if not player.test_move(t, motion): return                       # nothing in the way
	var up := Vector3(0, STEP, 0)
	if player.test_move(t, up): return                               # no head room
	var t_up := t.translated(up)
	if player.test_move(t_up, motion): return                        # a wall, not a step
	var col := KinematicCollision3D.new()
	if player.test_move(t_up.translated(motion), -up, col):
		if col.get_normal().y > 0.7:
			var h := STEP - col.get_travel().length()
			if h > 0.02:
				player.global_position.y += h + 0.005
				model.position.y -= h + 0.005          # the body rises smoothly, not in one jump

# ------------------------------------------------------------------ test area: stairs, a raised terrace and a grassy hill
func test_area() -> void:
	var stone := pbr("stone", 2.2); var grass := flat(Color(0.32, 0.42, 0.22), 0.95); var pave := pbr("pavement", 1.6)
	# 9 steps of 17 x 32 cm up to a 1.53 m terrace (like the stairs of the Casbah / the library)
	var x0 := -8.0
	for k in 9:
		var h := 0.17 * (k + 1)
		var pos := Vector3(x0 - 0.32 * k - 0.16, h / 2, SW + 4.5)
		box(Vector3(0.32, h, 5.0), pos, stone); static_box(Vector3(0.32, h, 5.0), pos)
	var th := 0.17 * 9
	box(Vector3(12, th, 9), Vector3(x0 - 2.88 - 6, th / 2, SW + 4.5), pave); static_box(Vector3(12, th, 9), Vector3(x0 - 2.88 - 6, th / 2, SW + 4.5))
	# hill: a smooth mound with real collision (walkable up to ~30 degrees)
	var hill := MeshInstance3D.new(); var sm := SphereMesh.new(); sm.radius = 14; sm.height = 9; sm.radial_segments = 32; sm.rings = 16
	hill.mesh = sm; hill.position = Vector3(-38, -2.2, SW + 6); hill.material_override = grass; add_child(hill)
	var hb := StaticBody3D.new(); var hc := CollisionShape3D.new(); hc.shape = sm.create_trimesh_shape(); hb.add_child(hc)
	hb.position = hill.position; add_child(hb)
	# a 20 degree ramp beside the stairs
	var ramp := MeshInstance3D.new(); var rb := BoxMesh.new(); rb.size = Vector3(5, 0.2, 4.5); ramp.mesh = rb; ramp.material_override = pave
	ramp.position = Vector3(x0 - 1.6, th / 2 - 0.05, SW + 9.4); ramp.rotation.z = -atan2(th, 4.2); add_child(ramp)
	var rbody := StaticBody3D.new(); var rcs := CollisionShape3D.new(); var rsh := BoxShape3D.new(); rsh.size = rb.size; rcs.shape = rsh
	rbody.add_child(rcs); rbody.position = ramp.position; rbody.rotation = ramp.rotation; add_child(rbody)

# ------------------------------------------------------------------ UI kit screens
func open_licence_office() -> void:                  # hospital reception desk (opened by the jobs context button)
	var scr := LicenceOfficeUI.new(kit, ui_host)
	scr.set_jobs(jobs_bridge.licence_office_jobs())
	scr.licence_requested.connect(func(job_id: String) -> void:
		var err: String = jobs_bridge.request_licence(job_id)
		if err == "": scr.set_jobs(jobs_bridge.licence_office_jobs())
		else: scr.fail(err))
	scr.duty_requested.connect(func(job_id: String, on: bool) -> void:
		var err: String = jobs_bridge.request_duty(job_id, on)
		if err == "": scr.set_jobs(jobs_bridge.licence_office_jobs())
		else: scr.fail(err))
	ui_host.open(scr)

func open_real_estate() -> void:                     # example wiring (not opened anywhere yet)
	var scr := RealEstateUI.new(kit, ui_host)
	scr.set_data(0, [], [])                             # TODO: money, listings (buildings.json homes), owned
	scr.buy_requested.connect(func(id: String) -> void:
		pass)                                           # TODO: buy -> scr.set_data(...) + ui_host.toast(...), or scr.fail(...)
	scr.preview_requested.connect(func(id: String) -> void:
		pass)                                           # TODO: close the screen, open the full map centred on the property
	scr.route_requested.connect(func(id: String) -> void:
		pass)                                           # TODO: route_dest / route_build() to the property, ui_host.close(scr)
	ui_host.open(scr)
