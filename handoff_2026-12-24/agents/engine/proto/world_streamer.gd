class_name WorldStreamer
extends Node3D
## Distance-based streaming of the chunked city (cells made by tools/rechunk.py).
##
## Visual cells (v_*.glb, default 250 m) are kept within [member visual_radius] of the
## *visual* anchors (player / camera). Collision cells (c_*.glb, default 125 m, collision
## baked at import time through the "-colonly" suffix) are kept within
## [member collision_radius] of *every* anchor (player AND car, so a parked car never
## loses the ground under it). Loading uses ResourceLoader.load_threaded_request(); the main
## thread only instantiates finished PackedScenes, within [member frame_budget_usec] per frame.
##
## THREADING: this node is main-thread only (call every method from the main thread). The
## parsing / decompression / shape building runs on Godot's resource loader worker threads.
##
## MEMORY: a cell is released when it leaves radius + hysteresis: its node is freed and the
## streamer holds no other reference to its PackedScene, so the resource cache drops it.
## Every threaded request is always completed with load_threaded_get() (even for cells that
## are no longer wanted) - otherwise the loader keeps the finished resource referenced forever.
##
## Usage (in main.gd, see REPORT.md for the full integration):
## [codeblock]
## var streamer := WorldStreamer.new()
## streamer.manifest_path = "res://world/tokyo/cells/cells.json"
## streamer.render_layers = CITY_LAYER
## streamer.material_hook = func(node_name: String, src: Material) -> Material:
##     return tk_mat(src.resource_name if src else "Roof") if not node_name.begins_with("Roads") else road_mat(src)
## add_child(streamer)
## await streamer.prime(Vector3.ZERO, 420.0, 400.0)   # collision for tokyo_spawn() + nearby visuals
## streamer.add_anchor(player, true, true)             # visual + collision
## streamer.add_anchor(car, false, true)               # collision only
## [/codeblock]

signal cell_shown(kind: int, index: int)       ## a cell node entered the tree
signal cell_hidden(kind: int, index: int)      ## a cell node was freed
signal primed                                  ## prime() finished

enum { VISUAL = 0, COLLISION = 1 }
const UNLOADED := 0
const LOADING := 1
const READY := 2      # PackedScene loaded, waiting for the per-frame instantiate budget
const LIVE := 3
const FAILED := 4
const INSTANCING := 5 # PackedScene.instantiate() running on a WorkerThreadPool task

@export var manifest_path := "res://world/tokyo/cells/cells.json"
@export var visual_radius := 900.0          ## load visual cells whose XZ AABB is closer than this (m)
@export var visual_hysteresis := 150.0      ## ...and keep them until radius + hysteresis
@export var collision_radius := 150.0       ## same for collision cells (any anchor)
@export var collision_hysteresis := 75.0
@export var max_inflight := 2               ## concurrent threaded requests (2-core phones: 2)
@export var frame_budget_usec := 2500       ## main-thread instantiate budget per frame (at least 1 cell/frame)
@export var scan_slice := 96               ## cells re-evaluated per frame, round-robin (823 cells: full pass every ~9 frames)
@export var instantiate_in_thread := true   ## run PackedScene.instantiate() on WorkerThreadPool (node is not in the tree yet; safe)
@export var render_layers := 4              ## VisualInstance3D.layers for visual meshes (main.gd CITY_LAYER)
@export var shadowless_prefixes := PackedStringArray(["Ground", "Roads"])   ## flat meshes: cast_shadow OFF
## Optional: func(node_name: String, src: Material) -> Material. Called once per surface of a visual
## cell before it enters the tree; return null to keep the imported material.
var material_hook := Callable()


class CellSet:
	var kind := 0
	var paths := PackedStringArray()
	var rects := PackedFloat32Array()      # minx, minz, maxx, maxz per cell
	var tris := PackedInt32Array()
	var state := PackedByteArray()
	var want := PackedByteArray()
	var dist := PackedFloat32Array()
	var nodes: Array = []                  # Node3D or null
	var scenes: Array = []                 # PackedScene while READY, else null
	var tasks := PackedInt64Array()        # WorkerThreadPool task id while INSTANCING
	var built: Array = []                  # Node3D produced by the worker, until added
	var live := 0
	var live_tris := 0

	func size() -> int:
		return paths.size()

	func add(path: String, aabb: Array, t: int) -> void:
		paths.append(path)
		rects.append(aabb[0]); rects.append(aabb[2]); rects.append(aabb[3]); rects.append(aabb[5])
		tris.append(t); state.append(UNLOADED); want.append(0); dist.append(INF)
		nodes.append(null); scenes.append(null); tasks.append(-1); built.append(null)

	func build(i: int) -> void:          # runs on a worker thread: only touches this cell's slot
		built[i] = (scenes[i] as PackedScene).instantiate()

	func rect_dist(i: int, p: Vector3) -> float:
		var j := i * 4
		var dx := maxf(maxf(rects[j] - p.x, 0.0), p.x - rects[j + 2])
		var dz := maxf(maxf(rects[j + 1] - p.z, 0.0), p.z - rects[j + 3])
		return sqrt(dx * dx + dz * dz)


var sets: Array = [CellSet.new(), CellSet.new()]
var _anchors: Array = []                 # [Node3D, visual: bool, collision: bool]
var _prime_pos := Vector3.ZERO
var _prime_col := -1.0                   # < 0: no prime point
var _prime_vis := -1.0
var _inflight := PackedInt32Array()      # kind << 24 | index
var _ready_q := PackedInt32Array()       # kind << 24 | index, collision first
var _building := PackedInt32Array()      # kind << 24 | index, INSTANCING
var _scan_cursor := 0
var _apos := PackedVector3Array()        # anchor positions this frame (reused, no per-frame allocation once sized)
var _aflags := PackedByteArray()         # bit0 visual, bit1 collision
var _stats := {"loads": 0, "unloads": 0, "dropped": 0, "max_frame_usec": 0, "last_frame_usec": 0,
	"max_inst_usec_visual": 0, "max_inst_usec_collision": 0, "max_scan_usec": 0}


func _ready() -> void:
	sets[VISUAL].kind = VISUAL; sets[COLLISION].kind = COLLISION
	var txt := FileAccess.get_file_as_string(manifest_path)
	var man = JSON.parse_string(txt)
	if typeof(man) != TYPE_DICTIONARY or int(man.get("format", 0)) != 1:
		push_error("WorldStreamer: cannot read manifest %s" % manifest_path)
		set_process(false)
		return
	for c in man["visual"]:
		var t := 0
		for v in (c["tris"] as Dictionary).values(): t += int(v)
		sets[VISUAL].add(c["path"], c["aabb"], t)
	for c in man["collision"]:
		sets[COLLISION].add(c["path"], c["aabb"], int(c["tris"]))


## Adds a node to stream around. visual: drives visual cells; collision: drives collision cells.
## Example: streamer.add_anchor(car, false, true)
func add_anchor(node: Node3D, visual := true, collision := true) -> void:
	_anchors.append([node, visual, collision])


## Example: streamer.remove_anchor(car)
func remove_anchor(node: Node3D) -> void:
	for i in range(_anchors.size() - 1, -1, -1):
		if _anchors[i][0] == node: _anchors.remove_at(i)


## Loads, and waits for, all collision cells within col_radius and visual cells within vis_radius
## of pos, with a larger per-frame budget. The prime point keeps those cells loaded until the next
## prime() or end_prime(). Example: await streamer.prime(Vector3.ZERO, 420.0, 400.0)
func prime(pos: Vector3, col_radius: float, vis_radius: float) -> void:
	_prime_pos = pos; _prime_col = col_radius; _prime_vis = vis_radius
	var old_budget := frame_budget_usec; var old_inflight := max_inflight
	frame_budget_usec = maxi(frame_budget_usec, 12000); max_inflight = maxi(max_inflight, 3)
	_scan(true)
	while not _prime_done():
		await get_tree().process_frame
	frame_budget_usec = old_budget; max_inflight = old_inflight
	primed.emit()


## Releases the prime point (cells then follow the anchors only).
func end_prime() -> void:
	_prime_col = -1.0; _prime_vis = -1.0


## True when every collision cell whose XZ AABB contains pos is in the tree.
## Example: if not streamer.is_collision_ready(car.global_position): car.freeze = true
func is_collision_ready(pos: Vector3) -> bool:
	var s: CellSet = sets[COLLISION]
	for i in s.size():
		if s.rect_dist(i, pos) == 0.0 and s.state[i] != LIVE and s.state[i] != FAILED: return false
	return true


## Example: print(streamer.stats())
func stats() -> Dictionary:
	var d := _stats.duplicate()
	d["visual_live"] = sets[VISUAL].live; d["visual_tris"] = sets[VISUAL].live_tris
	d["col_live"] = sets[COLLISION].live; d["col_tris"] = sets[COLLISION].live_tris
	d["inflight"] = _inflight.size(); d["ready_queue"] = _ready_q.size() + _building.size()
	return d


## Frees every cell (e.g. before changing world). Pending threaded loads are completed and dropped.
func unload_all() -> void:
	_anchors.clear(); end_prime()
	for s in sets:
		for i in s.size(): s.want[i] = 0
	_apply_unwanted()


func _exit_tree() -> void:
	# never leave worker tasks or loader handles behind (they would keep scenes and nodes alive)
	for code in _building:
		var s: CellSet = sets[code >> 24]; var i := code & 0xFFFFFF
		WorkerThreadPool.wait_for_task_completion(s.tasks[i])
		if s.built[i]: (s.built[i] as Node).free()
		s.built[i] = null; s.scenes[i] = null
	_building.clear()
	for code in _inflight:
		ResourceLoader.load_threaded_get(sets[code >> 24].paths[code & 0xFFFFFF])
	_inflight.clear()


func _process(dt: float) -> void:
	var t0 := Time.get_ticks_usec()
	var ts := Time.get_ticks_usec()
	_scan(false)
	_stats["max_scan_usec"] = maxi(_stats["max_scan_usec"], Time.get_ticks_usec() - ts)
	_poll()
	_request()
	_instantiate(t0)
	var used := Time.get_ticks_usec() - t0
	_stats["last_frame_usec"] = used
	if used > _stats["max_frame_usec"]: _stats["max_frame_usec"] = used


func _prime_done() -> bool:
	for k in 2:
		var s: CellSet = sets[k]
		var r := _prime_col if k == COLLISION else _prime_vis
		for i in s.size():
			if s.rect_dist(i, _prime_pos) < r and s.state[i] != LIVE and s.state[i] != FAILED: return false
	return true


func _scan(full: bool) -> void:
	# anchor snapshot
	var na := _anchors.size()
	_apos.resize(na); _aflags.resize(na)
	for a in na:
		var n: Node3D = _anchors[a][0]
		if is_instance_valid(n):
			_apos[a] = n.global_position
			_aflags[a] = (1 if _anchors[a][1] else 0) | (2 if _anchors[a][2] else 0)
		else:
			_aflags[a] = 0
	var nv: int = sets[VISUAL].size()
	var total: int = nv + sets[COLLISION].size()
	var count := total if full else mini(scan_slice, total)
	for step in count:
		var g := (_scan_cursor + step) % total
		var k := VISUAL if g < nv else COLLISION
		var i := g if g < nv else g - nv
		var s: CellSet = sets[k]
		var bit := 1 << k
		var j := i * 4
		var x0 := s.rects[j]; var z0 := s.rects[j + 1]; var x1 := s.rects[j + 2]; var z1 := s.rects[j + 3]
		var d2 := INF
		for a in na:
			if not (_aflags[a] & bit): continue
			var p := _apos[a]
			var dx := maxf(maxf(x0 - p.x, 0.0), p.x - x1)
			var dz := maxf(maxf(z0 - p.z, 0.0), p.z - z1)
			d2 = minf(d2, dx * dx + dz * dz)
		var d := sqrt(d2)
		var radius := collision_radius if k == COLLISION else visual_radius
		var hyst := collision_hysteresis if k == COLLISION else visual_hysteresis
		var w := d < radius or (s.state[i] != UNLOADED and d < radius + hyst)
		var prime_r := _prime_col if k == COLLISION else _prime_vis
		if prime_r >= 0.0:
			var dp := s.rect_dist(i, _prime_pos)
			if dp < prime_r: w = true; d = minf(d, dp)
		s.dist[i] = d
		s.want[i] = 1 if w else 0
		if not w and s.state[i] != UNLOADED: _unload(k, i)
	_scan_cursor = (_scan_cursor + count) % total


func _apply_unwanted() -> void:
	for k in 2:
		var s: CellSet = sets[k]
		for i in s.size():
			if not s.want[i]: _unload(k, i)


func _unload(k: int, i: int) -> void:
	var s: CellSet = sets[k]
	match s.state[i]:
		LIVE:
			var n: Node = s.nodes[i]
			s.nodes[i] = null
			if is_instance_valid(n): n.queue_free()
			s.state[i] = UNLOADED; s.live -= 1; s.live_tris -= s.tris[i]
			_stats["unloads"] += 1
			cell_hidden.emit(k, i)
		READY:
			s.scenes[i] = null; s.state[i] = UNLOADED
			var q := _ready_q.find(k << 24 | i)
			if q >= 0: _ready_q.remove_at(q)
			_stats["dropped"] += 1
		# LOADING: completed and dropped in _poll(); INSTANCING: freed in _instantiate()


func _request() -> void:
	while _inflight.size() < max_inflight:
		var best_k := -1; var best_i := -1; var best_d := INF
		for k in [COLLISION, VISUAL]:          # collision first: it is what keeps the car on the road
			var s: CellSet = sets[k]
			for i in s.size():
				if s.want[i] and s.state[i] == UNLOADED:
					var d := s.dist[i] * (0.5 if k == COLLISION else 1.0)
					if d < best_d: best_d = d; best_k = k; best_i = i
		if best_k < 0: return
		var s2: CellSet = sets[best_k]
		var err := ResourceLoader.load_threaded_request(s2.paths[best_i], "PackedScene", false, ResourceLoader.CACHE_MODE_REUSE)
		if err != OK:
			push_error("WorldStreamer: request failed %s (%d)" % [s2.paths[best_i], err])
			s2.state[best_i] = FAILED
			continue
		s2.state[best_i] = LOADING
		_inflight.append(best_k << 24 | best_i)


func _poll() -> void:
	var j := 0
	while j < _inflight.size():
		var code := _inflight[j]
		var k := code >> 24; var i := code & 0xFFFFFF
		var s: CellSet = sets[k]
		var st := ResourceLoader.load_threaded_get_status(s.paths[i])
		if st == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			j += 1
			continue
		_inflight.remove_at(j)
		if st == ResourceLoader.THREAD_LOAD_LOADED:
			var res := ResourceLoader.load_threaded_get(s.paths[i]) as PackedScene   # always collect: frees the loader's handle
			if s.want[i] and res:
				s.scenes[i] = res; s.state[i] = READY
				if k == COLLISION: _ready_q.insert(0, code)
				else: _ready_q.append(code)
			else:
				s.state[i] = UNLOADED; _stats["dropped"] += 1
		else:
			push_error("WorldStreamer: load failed %s (status %d)" % [s.paths[i], st])
			s.state[i] = FAILED


func _instantiate(t0: int) -> void:
	# 1) finished worker tasks -> add to tree (cheap part, main thread)
	var j := 0
	while j < _building.size():
		var code := _building[j]
		var k := code >> 24; var i := code & 0xFFFFFF
		var s: CellSet = sets[k]
		if not WorkerThreadPool.is_task_completed(s.tasks[i]):
			j += 1
			continue
		WorkerThreadPool.wait_for_task_completion(s.tasks[i])   # required: releases the task
		s.tasks[i] = -1; s.scenes[i] = null
		_building.remove_at(j)
		var n: Node3D = s.built[i]; s.built[i] = null
		if s.want[i]:
			_add_cell(k, i, n)
		else:
			if n: n.free()
			s.state[i] = UNLOADED; _stats["dropped"] += 1
	# 2) READY -> instantiate (worker or main thread)
	var first := true
	while _ready_q.size() > 0 and (first or Time.get_ticks_usec() - t0 < frame_budget_usec):
		if instantiate_in_thread and _building.size() >= max_inflight: return
		first = false
		var code := _ready_q[0]; _ready_q.remove_at(0)
		var k := code >> 24; var i := code & 0xFFFFFF
		var s: CellSet = sets[k]
		if s.scenes[i] == null or s.state[i] != READY: continue
		if instantiate_in_thread:
			s.state[i] = INSTANCING
			s.tasks[i] = WorkerThreadPool.add_task(s.build.bind(i), false, "WorldStreamer instantiate")
			_building.append(code)
		else:
			var ti := Time.get_ticks_usec()
			var n := (s.scenes[i] as PackedScene).instantiate() as Node3D
			s.scenes[i] = null
			_add_cell(k, i, n, Time.get_ticks_usec() - ti)


func _add_cell(k: int, i: int, n: Node3D, extra_usec := 0) -> void:
	var s: CellSet = sets[k]
	var ti := Time.get_ticks_usec()
	if k == VISUAL: _prepare_visual(n)
	add_child(n)
	var key := "max_inst_usec_visual" if k == VISUAL else "max_inst_usec_collision"
	_stats[key] = maxi(_stats[key], Time.get_ticks_usec() - ti + extra_usec)
	s.nodes[i] = n; s.state[i] = LIVE; s.live += 1; s.live_tris += s.tris[i]
	_stats["loads"] += 1
	cell_shown.emit(k, i)


func _prepare_visual(root: Node3D) -> void:
	for c in root.get_children():
		var mi := c as MeshInstance3D
		if mi == null: continue
		mi.layers = render_layers
		for p in shadowless_prefixes:
			if mi.name.begins_with(p): mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if material_hook.is_valid():
			for s in mi.mesh.get_surface_count():
				var m: Material = material_hook.call(String(mi.name), mi.mesh.surface_get_material(s))
				if m: mi.set_surface_override_material(s, m)
