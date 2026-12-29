# Madinati3D countryside trees: every tree is an individual, harvestable instance (id = record index in trees.bin).
#   var trees: Node3D = load("res://world/countryside/trees/trees.gd").new(); add_child(trees)
# Rendering (phone friendly): three LODs per card variant, all MultiMesh, per-instance distance LOD in the shader
#   near  (0-50 m):    3D trunk + 3 crossed cards (~34 tris), one MultiMesh per variant rebuilt around the camera
#   mid   (45-260 m):  2 crossed cards (4 tris), MultiMesh per 128 m chunk
#   far   (240-1500 m): camera-facing impostor (2 tris), MultiMesh per 512 m chunk
# Collision: CylinderShape3D trunks only within COL_RADIUS of the player/camera, each body has meta "tree_id".
# Logging API: trees_near(), tree_info(), cut_tree(), get_state()/set_state(); trees regrow after regrow_s, then grow for GROW_S.
extends Node3D

signal tree_cut(id: int, species: String)
signal tree_regrown(id: int, species: String)

const DIR := "res://world/countryside/trees/"
const NEAR_END := 50.0
const MID_BEGIN := 45.0
const MID_END := 260.0
const FAR_BEGIN := 240.0
const FAR_END := 1500.0
const MID_CHUNK := 128.0
const FAR_CHUNK := 512.0
const COL_RADIUS := 35.0
const GRID := 16.0                       # spatial hash cell (m)
const GROW_S := 600.0                    # after regrowing, a tree grows from 20 % to full size in 10 minutes
const NEAR_MAX := 900                    # max trees per variant in the near MultiMesh

@export var render_layers := 1
@export var follow: Node3D               # player (collision centre); the camera is used for LOD

var meta: Dictionary
var species: Array = []
var card_names: Array = []
var rec := PackedFloat32Array()          # 8 floats per tree
var count := 0
var cut_time := {}                       # id -> unix time when cut
var grid := {}                           # Vector2i -> PackedInt32Array of ids
var mid_slot := PackedInt32Array()       # per tree: multimesh index in its mid chunk
var far_slot := PackedInt32Array()
var mid_mm := {}                         # "card|cx|cz" -> MultiMesh
var far_mm := {}
var near_mmi := {}                       # card -> MultiMeshInstance3D
var meshes := {}                         # card -> [near_mesh, mid_mesh, far_mesh]
var col_bodies := {}                     # id -> StaticBody3D
var _last_near := Vector3(INF, 0, INF)
var _last_col := Vector3(INF, 0, INF)
var _tick := 0.0

func _ready() -> void:
	meta = JSON.parse_string(FileAccess.get_file_as_string(DIR + "trees.json"))
	species = meta.species
	var f := FileAccess.open(DIR + "trees.bin", FileAccess.READ)
	rec = f.get_buffer(f.get_length()).to_float32_array()
	count = rec.size() / 8
	for c in meta.cards: card_names.append(c)
	_build_meshes()
	_build_chunks()

# ------------------------------------------------------------------ meshes
func _card_mat(card: String, lod_b: float, lod_e: float, bb: bool) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load(DIR + "tree_card.gdshader")
	m.set_shader_parameter("card", load(DIR + "card_%s.png" % card))
	m.set_shader_parameter("lod_begin", lod_b); m.set_shader_parameter("lod_end", lod_e); m.set_shader_parameter("billboard", bb)
	return m

func _quad(st: SurfaceTool, w: float, z0: float, h: float, ang: float, u0: float, u1: float, centre: Vector3) -> void:
	var d := Vector3(cos(ang), 0, sin(ang)) * (w * 0.5)
	var p := [-d + Vector3(0, z0 + h, 0), d + Vector3(0, z0 + h, 0), d + Vector3(0, z0, 0), -d + Vector3(0, z0, 0)]
	var uv := [Vector2(u0, 0), Vector2(u1, 0), Vector2(u1, 1), Vector2(u0, 1)]
	for i in [0, 1, 2, 0, 2, 3]:
		var n: Vector3 = ((p[i] as Vector3) - centre).normalized().lerp(Vector3.UP, 0.3).normalized()   # rounded crown lighting
		st.set_normal(n); st.set_uv(uv[i]); st.add_vertex(p[i])

func _build_meshes() -> void:
	var bark_mats := {}
	for card in card_names:
		var cm: Dictionary = meta.cards[card]
		var w: float = cm.card.view_w_m; var h: float = cm.card.view_h_m; var z0: float = cm.card.z_bottom_m
		var centre := Vector3(0, z0 + h * 0.6, 0)
		# near: 3 planes + trunk
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
		_quad(st, w, z0, h, 0.0, 0.0, 0.5, centre); _quad(st, w, z0, h, PI / 3, 0.5, 1.0, centre); _quad(st, w, z0, h, 2 * PI / 3, 0.5, 0.0, centre)
		var near: ArrayMesh = st.commit()
		near.surface_set_material(0, _card_mat(card, 0.0, NEAR_END, false))
		var sp: Dictionary = _species_of_card(card)
		if sp.get("bark") != null and float(sp.trunk_r) > 0.0:
			var hs: float = cm.height_m; var mean_h: float = (float(sp.h[0]) + float(sp.h[1])) * 0.5
			var r := float(sp.trunk_r) * hs / mean_h; var th := hs * (0.62 if sp.get("wood", "") == "softwood" else 0.4)
			var tst := SurfaceTool.new(); tst.begin(Mesh.PRIMITIVE_TRIANGLES)
			var sides := 7
			for k in sides:
				var a0 := TAU * k / sides; var a1 := TAU * (k + 1) / sides
				for seg in 2:
					var y0 := -0.25 + th * seg / 2.0; var y1 := -0.25 + th * (seg + 1) / 2.0
					var r0 := r * (1.0 - 0.55 * seg / 2.0); var r1 := r * (1.0 - 0.55 * (seg + 1) / 2.0)
					var q := [Vector3(cos(a0) * r0, y0, sin(a0) * r0), Vector3(cos(a1) * r0, y0, sin(a1) * r0), Vector3(cos(a1) * r1, y1, sin(a1) * r1), Vector3(cos(a0) * r1, y1, sin(a0) * r1)]
					var uv := [Vector2(k / float(sides), y0 / 2.0), Vector2((k + 1) / float(sides), y0 / 2.0), Vector2((k + 1) / float(sides), y1 / 2.0), Vector2(k / float(sides), y1 / 2.0)]
					for i in [0, 2, 1, 0, 3, 2]:
						tst.set_normal(Vector3((q[i] as Vector3).x, 0, (q[i] as Vector3).z).normalized()); tst.set_uv(uv[i]); tst.add_vertex(q[i])
			tst.commit(near)
			if not bark_mats.has(sp.bark):
				var bm := ShaderMaterial.new(); bm.shader = load(DIR + "tree_bark.gdshader"); bm.set_shader_parameter("bark", load(DIR + "%s.jpg" % sp.bark))
				bark_mats[sp.bark] = bm
			near.surface_set_material(1, bark_mats[sp.bark])
		var st2 := SurfaceTool.new(); st2.begin(Mesh.PRIMITIVE_TRIANGLES)
		_quad(st2, w, z0, h, 0.0, 0.0, 0.5, centre); _quad(st2, w, z0, h, PI / 2, 0.5, 1.0, centre)
		var mid: ArrayMesh = st2.commit(); mid.surface_set_material(0, _card_mat(card, MID_BEGIN, MID_END, false))
		var st3 := SurfaceTool.new(); st3.begin(Mesh.PRIMITIVE_TRIANGLES)
		_quad(st3, w, z0, h, 0.0, 0.0, 0.5, centre)
		var far: ArrayMesh = st3.commit(); far.surface_set_material(0, _card_mat(card, FAR_BEGIN, FAR_END, true))
		meshes[card] = [near, mid, far]
		var mmi := MultiMeshInstance3D.new(); var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = near; mm.instance_count = NEAR_MAX; mm.visible_instance_count = 0
		mmi.multimesh = mm; mmi.layers = render_layers; mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmi.extra_cull_margin = 100.0; mmi.name = "near_" + card
		add_child(mmi); near_mmi[card] = mmi

func _species_of_card(card: String) -> Dictionary:
	for s in species:
		if card in s.cards: return s
	return {}

# ------------------------------------------------------------------ chunks
func card_of(id: int) -> String:
	return species[int(rec[id * 8 + 6])].cards[int(rec[id * 8 + 7])]

func xform(id: int, growth := 1.0) -> Transform3D:
	var b := id * 8
	var s := rec[b + 4] * growth; var nw := rec[b + 5]
	var basis := Basis(Vector3.UP, rec[b + 3]).scaled(Vector3(s * nw, s, s * nw))
	return Transform3D(basis, Vector3(rec[b], rec[b + 1], rec[b + 2]))

func _build_chunks() -> void:
	var mid_ids := {}; var far_ids := {}
	mid_slot.resize(count); far_slot.resize(count)
	for id in count:
		var x := rec[id * 8]; var z := rec[id * 8 + 2]; var card := card_of(id)
		var g := Vector2i(floori(x / GRID), floori(z / GRID))
		if not grid.has(g): grid[g] = PackedInt32Array()
		grid[g].append(id)
		var km := "%s|%d|%d" % [card, floori(x / MID_CHUNK), floori(z / MID_CHUNK)]
		var kf := "%s|%d|%d" % [card, floori(x / FAR_CHUNK), floori(z / FAR_CHUNK)]
		if not mid_ids.has(km): mid_ids[km] = []
		if not far_ids.has(kf): far_ids[kf] = []
		mid_slot[id] = mid_ids[km].size(); mid_ids[km].append(id)
		far_slot[id] = far_ids[kf].size(); far_ids[kf].append(id)
	for pair in [[mid_ids, mid_mm, 1, MID_END + MID_CHUNK * 0.75], [far_ids, far_mm, 2, FAR_END + FAR_CHUNK * 0.75]]:
		var ids: Dictionary = pair[0]; var store: Dictionary = pair[1]
		for k in ids:
			var card: String = String(k).get_slice("|", 0)
			var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = meshes[card][pair[2]]
			mm.instance_count = ids[k].size()
			for i in ids[k].size(): mm.set_instance_transform(i, xform(ids[k][i]))
			var mmi := MultiMeshInstance3D.new(); mmi.multimesh = mm; mmi.layers = render_layers
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mmi.visibility_range_end = pair[3]
			add_child(mmi); store[k] = mm

func _set_tree_visual(id: int, growth: float) -> void:
	var x := rec[id * 8]; var z := rec[id * 8 + 2]; var card := card_of(id)
	var t := xform(id, growth) if growth > 0.0 else Transform3D(Basis(), Vector3(x, -10000.0, z))
	(mid_mm["%s|%d|%d" % [card, floori(x / MID_CHUNK), floori(z / MID_CHUNK)]] as MultiMesh).set_instance_transform(mid_slot[id], t)
	(far_mm["%s|%d|%d" % [card, floori(x / FAR_CHUNK), floori(z / FAR_CHUNK)]] as MultiMesh).set_instance_transform(far_slot[id], t)
	_last_near = Vector3(INF, 0, INF)          # refresh the near set
	_last_col = Vector3(INF, 0, INF)

# ------------------------------------------------------------------ per-frame: near LOD + collision around the camera / player
func ids_in_radius(p: Vector3, r: float) -> PackedInt32Array:
	var out := PackedInt32Array()
	var g0 := Vector2i(floori((p.x - r) / GRID), floori((p.z - r) / GRID)); var g1 := Vector2i(floori((p.x + r) / GRID), floori((p.z + r) / GRID))
	for gx in range(g0.x, g1.x + 1):
		for gz in range(g0.y, g1.y + 1):
			var cell = grid.get(Vector2i(gx, gz))
			if cell == null: continue
			for id in cell:
				var dx := rec[id * 8] - p.x; var dz := rec[id * 8 + 2] - p.z
				if dx * dx + dz * dz <= r * r: out.append(id)
	return out

func growth_of(id: int) -> float:
	if not cut_time.has(id): return 1.0
	var sp: Dictionary = species[int(rec[id * 8 + 6])]
	var t := Time.get_unix_time_from_system() - float(cut_time[id]) - float(sp.regrow_s)
	if t < 0.0: return 0.0
	return clampf(0.2 + 0.8 * t / GROW_S, 0.2, 1.0)

func _process(dt: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null: return
	var cp := cam.global_position
	if cp.distance_to(_last_near) > 4.0:
		_last_near = cp
		var per := {}
		for c in card_names: per[c] = 0
		for id in ids_in_radius(cp, NEAR_END + 2.0):
			var gr := growth_of(id)
			if gr <= 0.0: continue
			var c := card_of(id); var mm: MultiMesh = near_mmi[c].multimesh
			if per[c] >= NEAR_MAX: continue
			mm.set_instance_transform(per[c], xform(id, gr)); per[c] += 1
		for c in card_names: (near_mmi[c].multimesh as MultiMesh).visible_instance_count = per[c]
	var pp := follow.global_position if follow else cp
	if pp.distance_to(_last_col) > 4.0:
		_last_col = pp
		var want := {}
		for id in ids_in_radius(pp, COL_RADIUS):
			var sp: Dictionary = species[int(rec[id * 8 + 6])]
			if float(sp.trunk_r) > 0.0 and growth_of(id) > 0.0: want[id] = true
		for id in col_bodies.keys():
			if not want.has(id): col_bodies[id].queue_free(); col_bodies.erase(id)
		for id in want:
			if col_bodies.has(id): continue
			var sp: Dictionary = species[int(rec[id * 8 + 6])]
			var s := rec[id * 8 + 4] * growth_of(id)
			var mean_h := (float(sp.h[0]) + float(sp.h[1])) * 0.5; var h := s * float(meta.cards[card_of(id)].height_m)
			var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var cy := CylinderShape3D.new()
			cy.radius = maxf(0.08, float(sp.trunk_r) * h / mean_h); cy.height = 4.0
			cs.shape = cy; cs.position.y = 2.0; sb.add_child(cs)
			sb.position = Vector3(rec[id * 8], rec[id * 8 + 1], rec[id * 8 + 2]); sb.set_meta("tree_id", id); sb.name = "Tree_%d" % id
			add_child(sb); col_bodies[id] = sb
	_tick += dt
	if _tick > 2.0:                       # regrowth: update the trees that are growing back
		_tick = 0.0
		for id in cut_time.keys():
			var gr := growth_of(id)
			if gr > 0.0: _set_tree_visual(id, gr)
			if gr >= 1.0:
				cut_time.erase(id); tree_regrown.emit(id, String(species[int(rec[id * 8 + 6])].name))

# ------------------------------------------------------------------ logging API
func tree_info(id: int) -> Dictionary:
	var sp: Dictionary = species[int(rec[id * 8 + 6])]
	var h := rec[id * 8 + 4] * float(meta.cards[card_of(id)].height_m)
	return {"id": id, "species": sp.name, "loggable": sp.loggable, "fruit": sp.get("fruit"), "wood": sp.get("wood"),
		"pos": Vector3(rec[id * 8], rec[id * 8 + 1], rec[id * 8 + 2]), "height_m": h, "standing": growth_of(id) >= 1.0, "growth": growth_of(id)}

func trees_near(p: Vector3, r: float, loggable_only := true) -> Array:
	var out := []
	for id in ids_in_radius(p, r):
		var sp: Dictionary = species[int(rec[id * 8 + 6])]
		if loggable_only and not sp.loggable: continue
		if growth_of(id) < 1.0: continue
		out.append(id)
	out.sort_custom(func(a, b): return Vector2(rec[a * 8] - p.x, rec[a * 8 + 2] - p.z).length() < Vector2(rec[b * 8] - p.x, rec[b * 8 + 2] - p.z).length())
	return out

func cut_tree(id: int) -> Dictionary:
	if id < 0 or id >= count or growth_of(id) < 1.0: return {"ok": false}
	var info := tree_info(id)
	if not info.loggable: return {"ok": false, "reason": "not loggable"}
	cut_time[id] = Time.get_unix_time_from_system()
	_set_tree_visual(id, 0.0)
	if col_bodies.has(id): col_bodies[id].queue_free(); col_bodies.erase(id)
	tree_cut.emit(id, String(info.species))
	info["ok"] = true; info["logs"] = maxi(1, int(round(float(info.height_m) / 4.0)))
	return info

func get_state() -> Dictionary:
	return {"cut_time": cut_time.duplicate()}

func set_state(s: Dictionary) -> void:
	cut_time.clear()
	for k in s.get("cut_time", {}): cut_time[int(k)] = float(s.cut_time[k])
	for id in cut_time: _set_tree_visual(int(id), growth_of(int(id)))
