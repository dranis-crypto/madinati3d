# activities.gd - hospital job activities (Godot 4.8). DRAFT.
# Intended location: res://jobs/activities.gd (child of jobs.gd)
#
#  1. NPC patients on stretchers/beds: walk to the bed, press the action button, do the treatment steps in order.
#  2. Ambulance calls (mobile medical unit): marker on the map, drive there, stabilise the patient,
#     bring them back to an ER bay before the timer ends.
# Single-player: everything is generated here. Online (phase 6): the server match creates patients/calls
# and sends them (op codes in DESIGN.md); spawn_patient()/start_call() are then called from net code with
# the server's ids and the finish is reported with account.call_rpc("treat_done"/"call_done").
extends Node

const D := preload("res://jobs/jobs_data.gd")

var jobs
var main

# ---- NPC patients
var patients: Array = []              # {id, case, bed, node, wait}
var _next_patient := 20.0
var _pid := 0
const MAX_PATIENTS := 2

# ---- ambulance call (one at a time)
var ecall := {}                        # {} or {case, pos, t_left, state: "go"|"onboard", node}
var _next_call := 30.0
var ambulance: VehicleBody3D = null
var _civil_car: VehicleBody3D = null

# ---- treatment mini-game, shared by patients and calls
# {} or {"src": "patient"|"call", "id", "case", "options": [step ids], "done": n, "wrong": n, "hold": i, "hold_t": s}
var treat := {}

func tick(dt: float) -> void:
	if not jobs.on_duty: return
	# patients arrive every 60-120 s while on duty
	_next_patient -= dt
	if _next_patient <= 0.0:
		_next_patient = randf_range(60.0, 120.0)
		if patients.size() < MAX_PATIENTS: spawn_patient()
	for p in patients: p.wait += dt
	# calls only for the mobile medical unit (ambulance taken)
	if ambulance != null:
		if ecall.is_empty():
			_next_call -= dt
			if _next_call <= 0.0: _next_call = randf_range(90.0, 200.0); start_call()
		else:
			ecall.t_left -= dt
			if ecall.t_left <= 0.0:
				jobs.toast.emit("انتهى وقت النداء - تم تحويله لوحدة أخرى"); _clear_call()
			elif ecall.state == "onboard" and main.in_car and main.car == ambulance:
				for e in D.ER_DROP:
					if main.car.global_position.distance_to(main.HOSP_POS + e) < D.ER_DROP_R:
						var c: Dictionary = ecall.case
						var bonus := int(float(c.pay) * clamp(ecall.t_left / D.CALL_TIME, 0.0, 1.0) * 0.5)
						jobs.reward(int(c.pay) + bonus, int(c.xp), "calls")
						jobs.toast.emit("تم تسليم المريض إلى الاستعجالات")
						_clear_call(); break
	# held step button
	if not treat.is_empty() and int(treat.hold) >= 0:
		treat.hold_t += dt
		if treat.hold_t >= D.STEP_HOLD: _step_done()

func end_shift() -> void:
	for p in patients: if is_instance_valid(p.node): p.node.queue_free()
	patients.clear(); treat = {}
	_clear_call()
	if ambulance != null: return_ambulance()

# ================================================================ NPC patients
func spawn_patient() -> void:
	var cases := D.CASES.filter(func(c): return int(c.min_rank) <= jobs.rank)
	if cases.is_empty(): return
	var c: Dictionary = cases.pick_random()
	var used := patients.map(func(p): return p.bed)
	var beds := []
	for i in D.BEDS.size():
		if not (i in used) and D.BEDS[i].zone == c.zone: beds.append(i)
	if beds.is_empty(): return
	var b: int = beds.pick_random()
	_pid += 1
	var n := _npc_lying(main.HOSP_POS + D.BEDS[b].pos + Vector3(0, 0.82, 0), D.BEDS[b].ry)
	patients.append({"id": _pid, "case": c, "bed": b, "node": n, "wait": 0.0})
	jobs.toast.emit("مريض جديد: %s - %s" % [c.name, D.BEDS[b].room])

func _npc_lying(pos: Vector3, ry: float) -> Node3D:
	# placeholder pose: an avatar from main.CHARS rotated to lie on its back; no animation.
	# Later: a lying/sitting clip (Quaternius UAL has sitting clips, CC0) and a hospital gown material.
	var root := Node3D.new(); main.add_child(root); root.global_position = pos; root.rotation.y = ry
	var m: Node3D = main.load_model(main.CHARS[randi() % main.CHARS.size()])
	root.add_child(m); main.dress(m)
	m.rotation.x = -PI / 2; m.position = Vector3(0, 0, 0.9)
	for ap in m.find_children("*", "AnimationPlayer", true, false): (ap as AnimationPlayer).stop()
	return root

func near_patient() -> Dictionary:
	if main.in_car or main.player == null: return {}
	for p in patients:
		if main.player.global_position.distance_to(main.HOSP_POS + D.BEDS[p.bed].pos) < 2.2: return p
	return {}

# ================================================================ ambulance + calls
func take_ambulance() -> void:
	if ambulance != null or not jobs.has_perm("ambulance"): return
	# main.gd drives exactly one VehicleBody3D (main.car): park the civilian car and hand the ambulance over.
	# Phase 2 replaces this swap with a vehicles array in main.gd.
	_civil_car = main.car
	var sp: Dictionary = D.AMBULANCE_SPAWN
	ambulance = main.make_car(main.HOSP_POS + sp.pos, sp.ry)
	_paint_ambulance(ambulance)
	main.car = ambulance
	jobs.toast.emit("استلمت سيارة الإسعاف - انتظر النداءات")
	_next_call = 15.0

func return_ambulance() -> void:
	if ambulance == null: return
	if main.in_car and main.car == ambulance: jobs.toast.emit("انزل من السيارة أولاً"); return
	_clear_call()
	ambulance.queue_free(); ambulance = null
	main.car = _civil_car; _civil_car = null
	if main.car: main.car_door = main.car.find_child("Door_FL", true, false) as Node3D
	jobs.toast.emit("تم إرجاع سيارة الإسعاف")

func _paint_ambulance(vb: VehicleBody3D) -> void:
	# placeholder: white Logan + red light bar boxes until a real ambulance model (CC0/CC-BY) is added
	for mi in vb.find_children("*", "MeshInstance3D", true, false):
		var m3 := mi as MeshInstance3D
		for i in m3.mesh.get_surface_count():
			var mat := m3.get_surface_override_material(i) as StandardMaterial3D
			if mat and mat.resource_name.to_lower().begins_with("body"): mat.albedo_color = Color(0.95, 0.95, 0.95)
	var red := StandardMaterial3D.new(); red.albedo_color = Color(0.9, 0.05, 0.05); red.emission_enabled = true
	red.emission = Color(1, 0.1, 0.1); red.emission_energy_multiplier = 1.5
	main.box(Vector3(1.1, 0.12, 0.25), Vector3(0, 1.55, -0.1), red, vb)

func start_call() -> void:
	var p := _random_street_point()
	if p == Vector3.INF: return
	var c: Dictionary = D.CALL_CASES.pick_random()
	ecall = {"case": c, "pos": p, "t_left": D.CALL_TIME, "state": "go", "node": _npc_lying(p + Vector3(0, 0.12, 0), randf() * TAU)}
	jobs.toast.emit("نداء إسعاف: %s - %d م" % [c.name, int(main.player.global_position.distance_to(p))])

func _random_street_point() -> Vector3:
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	for _i in 40:
		var a := randf() * TAU; var r := randf_range(150.0, 550.0)
		var p: Vector3 = main.HOSP_POS + Vector3(cos(a) * r, 400.0, sin(a) * r)
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p, p - Vector3(0, 800, 0)))
		if hit and hit.collider is StaticBody3D and (hit.collider.get_parent() as Node).name.begins_with("Ground") and hit.position.y < 30.0:
			return hit.position
	return Vector3.INF

func near_call() -> bool:
	return not ecall.is_empty() and ecall.state == "go" and not main.in_car and main.player.global_position.distance_to(ecall.pos) < 2.5

func _clear_call() -> void:
	if not ecall.is_empty() and is_instance_valid(ecall.node): ecall.node.queue_free()
	ecall = {}

# ================================================================ treatment mini-game
func start_treat(src: String) -> void:
	var c: Dictionary
	var id := 0
	if src == "patient":
		var p := near_patient()
		if p.is_empty(): return
		if int(p.case.min_rank) > jobs.rank: jobs.toast.emit("هذه الحالة تحتاج رتبة أعلى"); return
		c = p.case; id = p.id
	else:
		if not near_call(): return
		c = ecall.case
	# the correct steps plus one or two wrong ones, shuffled
	var opts: Array = c.steps.duplicate()
	var wrong := D.STEPS.keys().filter(func(s): return not (s in opts))
	wrong.shuffle()
	opts.append_array(wrong.slice(0, 2 if opts.size() < 3 else 1))
	opts.shuffle()
	treat = {"src": src, "id": id, "case": c, "options": opts, "done": 0, "wrong": 0, "hold": -1, "hold_t": 0.0}
	jobs.idle_t = 0.0

func press_step(i: int) -> void:              # touch down on option i
	if treat.is_empty() or i < 0 or i >= treat.options.size(): return
	var want: String = treat.case.steps[treat.done]
	if treat.options[i] != want:
		treat.wrong += 1
		jobs.toast.emit("خطوة خاطئة! الخطوة الصحيحة الآن ليست: " + D.STEPS[treat.options[i]])
		return
	treat.hold = i; treat.hold_t = 0.0

func release_step() -> void:                  # touch up: holding too short cancels
	if treat.is_empty(): return
	treat.hold = -1; treat.hold_t = 0.0

func cancel_treat() -> void:
	treat = {}

func _step_done() -> void:
	treat.done += 1; treat.hold = -1; treat.hold_t = 0.0
	if treat.done < treat.case.steps.size(): return
	var c: Dictionary = treat.case
	var k: float = max(0.2, 1.0 - D.WRONG_STEP_PENALTY * float(treat.wrong))
	if treat.src == "patient":
		for p in patients:
			if p.id == treat.id:
				if is_instance_valid(p.node): p.node.queue_free()
				patients.erase(p); break
		jobs.reward(int(float(c.pay) * k), int(float(c.xp) * k), "patients")
		jobs.toast.emit("تم علاج المريض بنجاح")
	else:
		ecall.state = "onboard"
		if is_instance_valid(ecall.node): ecall.node.visible = false
		jobs.toast.emit("المريض في سيارة الإسعاف - توجّه إلى الاستعجالات")
	treat = {}

# ================================================================ map markers for the HUD
# [{"pos": Vector3, "kind": "patient"|"call"|"er"|"point_<id>", "label": String}]
func markers() -> Array:
	var out := []
	for k in D.POINTS:
		if k == "reception" or jobs.employed():
			out.append({"pos": main.HOSP_POS + D.POINTS[k].pos, "kind": "point_" + k, "label": D.POINTS[k].label})
	for p in patients:
		out.append({"pos": main.HOSP_POS + D.BEDS[p.bed].pos, "kind": "patient", "label": p.case.name})
	if not ecall.is_empty():
		if ecall.state == "go": out.append({"pos": ecall.pos, "kind": "call", "label": ecall.case.name})
		else: out.append({"pos": main.HOSP_POS + D.ER_DROP[0], "kind": "er", "label": "الاستعجالات"})
	return out
