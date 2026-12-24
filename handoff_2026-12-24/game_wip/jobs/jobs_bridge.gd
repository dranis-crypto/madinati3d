# jobs_bridge.gd - glue between main.gd and the pure jobs modules (Godot 4.8).
# main.gd creates one bridge (add_child) and calls a handful of methods (README "Integration"). The bridge:
#  - owns JobSystem, EmsJob, SaveStore and the HUD helper for the local player ("local")
#  - reads main.player / main.car / main.in_car every frame and feeds the logic
#  - spawns/despawns the ambulance and swaps main.car to the nearest usable vehicle (main.gd drives one `car`)
#  - shows the downed-NPC placeholder and its beacon at the incident
#  - answers the access questions that replace main.gd is_staff()
# Implements: agents/jobs/DESIGN.md 3.4-3.7. Gameplay values live in res://jobs/data/*.json.
extends Node

const JobSystem := preload("res://jobs/job_system.gd")
const EmsJob := preload("res://jobs/ems_job.gd")
const SaveStore := preload("res://jobs/save_store.gd")
const JobsHud := preload("res://jobs/jobs_hud.gd")

const PID := JobSystem.LOCAL
const JOB := "ems"

var main                                  # main.gd (untyped on purpose: dynamic access to its fields)
var jobs: JobSystem
var ems: EmsJob
var store: SaveStore
var hud: JobsHud
var ems_cfg: Dictionary = {}

var civ_car: VehicleBody3D = null         # the original main.car
var civ_door: Node3D = null
var ambulance: VehicleBody3D = null
var amb_door: Node3D = null
var _despawn_pending := false
var incident_view: Node3D = null
var _incident_id := -1
var _uniform_model := ""                  # model currently worn because of the uniform ("" = own clothes)
var _own_model := ""
var _in_uniform_swap := false
var menu_open := false                    # reception menu (apply / quit)
var quit_confirm := false

func setup(main_node, data_dir := "res://jobs/data", save_dir := "user://saves", rng_seed := -1) -> void:
	main = main_node
	var c := JobSystem.load_json(data_dir.path_join("jobs_config.json"))
	var fac := _opt_json(data_dir.path_join("factions.json"))
	var eco := _opt_json(data_dir.path_join("economy.json"))
	if not fac.is_empty() or not eco.is_empty(): c = JobSystem.merge_external(c, fac, eco)
	ems_cfg = JobSystem.load_json(data_dir.path_join("ems_config.json"))
	_apply_eco_rewards(eco)
	jobs = JobSystem.new(c)
	ems = EmsJob.new(jobs, ems_cfg, rng_seed)
	store = SaveStore.new(SaveStore.LocalJsonBackend.new(save_dir), func(pid: String) -> Dictionary: return jobs.save_dict(pid))
	jobs.local_authority = not store.is_authoritative()
	var res := store.load_now(PID)
	jobs.add_player(PID, res["data"])
	hud = JobsHud.new(self)
	for sig in [jobs.licence_changed, jobs.money_changed, jobs.rank_changed, jobs.xp_changed]:
		sig.connect(func(..._a: Array) -> void: store.mark_dirty(PID))
	jobs.licence_changed.connect(func(_p: String, _j: String, has: bool) -> void:
		hud.toast(("تم منحك رخصة العمل: " + jobs.rank_name(JOB, 0, jobs.is_female(PID))) if has else "استقلت من العمل", &"ok"))
	jobs.duty_changed.connect(func(_p: String, _j: String, on: bool) -> void:
		hud.toast("بدأت المناوبة" if on else "انتهت المناوبة"); apply_uniform(); store.flush())
	jobs.paycheck.connect(func(_p: String, _j: String, amount: int) -> void: hud.toast("استلمت راتبك: %d دج" % amount, &"ok"))
	jobs.rank_changed.connect(func(_p: String, j: String, r: int, old: int) -> void:
		hud.toast(("ترقية! أصبحت: " if r > old else "رتبتك الآن: ") + jobs.rank_name(j, r, jobs.is_female(PID))); apply_uniform())
	ems.notice.connect(func(_p: String, code: String, text: String) -> void:
		hud.toast(text, &"error" if code in ["wrong_step", "failed", "denied", "too_fast", "late", "abandoned"] else (&"ok" if code in ["delivered", "stable"] else &"info")))
	ems.ambulance_changed.connect(_on_ambulance_changed)
	ems.call_finished.connect(func(_p: String, _o: String, _r: Dictionary) -> void: store.mark_dirty(PID); store.flush())

static func _opt_json(path: String) -> Dictionary:
	return JobSystem.load_json(path) if FileAccess.file_exists(path) else {}

# economy.json (schema not final): activities.ems.<case_id>.pay / .xp replace the placeholder rewards
func _apply_eco_rewards(eco: Dictionary) -> void:
	var a: Variant = eco.get("activities", {}).get("ems", null)
	if not (a is Dictionary): return
	for c: Dictionary in ems_cfg.get("cases", []):
		var e: Variant = a.get(c["id"], null)
		if e is Dictionary:
			if e.has("pay"): c["pay"] = int(e["pay"])
			if e.has("xp"): c["xp"] = int(e["xp"])

# ------------------------------------------------------------------ UI kit (agents/ui) compatibility
# One toast system: when main.gd has the UI kit, set_toast_sink(func(t, k): ui_host.toast(t, k)) and the HUD
# forwards every toast there (kinds &"info" | &"ok" | &"error") instead of drawing its own.
func set_toast_sink(sink: Callable) -> void:
	hud.toast_sink = sink

func has_ui_kit() -> bool:
	return main != null and main.has_method("open_licence_office") and main.get("ui_host") != null

# entries for licence_office_ui.gd set_jobs(). The hospital office lists only the EMS job.
func licence_office_jobs(job_ids: Array = [JOB]) -> Array:
	var out: Array = []
	for j: String in job_ids:
		if not jobs.has_job(j): continue
		var jd := jobs.job_def(j)
		var has := jobs.has_licence(PID, j)
		var rk := maxi(0, jobs.rank(PID, j))
		var mins := int(round(jobs.pay_interval(j) / 60.0))
		var reqs: Array = []
		for r: Variant in jd.get("licence", {}).get("requirements", []): reqs.append(r)
		out.append({"id": j, "title": (jobs.rank_name(j, rk, jobs.is_female(PID)) if has else String(jd.get("name_ar", j))),
			"glyph": &"job", "fee": int(jd.get("licence", {}).get("fee", 0)),
			"pay": "الراتب: %d دج / %d دقائق" % [int(jobs.rank_def(j, rk).get("salary", 0)), mins],
			"has_licence": has, "on_duty": jobs.is_on_duty(PID, j),
			"duty_here": not jd.has("duty_point"),
			"duty_hint": "تبدأ المناوبة من " + String(jd.get("duty_point", {}).get("label_ar", "مكان العمل")),
			"requirements": reqs})
	return out

# licence_office_ui signals -> "" on success (call set_jobs again) or the Arabic reason for scr.fail()
func request_licence(job_id: String) -> String:
	var r := jobs.grant_licence(PID, job_id, ctx().pos)
	return JobSystem.result_text(r)

func request_duty(job_id: String, on: bool) -> String:
	var r := jobs.set_duty(PID, job_id, on, ctx().pos)
	return JobSystem.result_text(r)

# ------------------------------------------------------------------ access (replaces main.gd is_staff)
func is_staff() -> bool: return jobs.is_staff(PID)
func can_lift(level: int) -> bool: return jobs.can_lift(PID, level)
func door_allowed(door_id: int) -> bool: return jobs.door_allowed(PID, door_id)
func garage_ok() -> bool:
	var in_amb: bool = bool(main.in_car) and is_instance_valid(ambulance) and main.car == ambulance
	return jobs.garage_ok(PID, bool(main.in_car), "hospital", ems.vehicle_id() if in_amb else "")

# ------------------------------------------------------------------ frame
func ctx() -> EmsJob.Ctx:
	var c := EmsJob.Ctx.new()
	if main == null or main.player == null: return c
	c.pos = main.player.global_position
	c.has_vehicle = is_instance_valid(ambulance)
	if c.has_vehicle:
		c.vehicle_pos = ambulance.global_position
		c.vehicle_speed = ambulance.linear_velocity.length()
		c.in_vehicle = bool(main.in_car) and main.car == ambulance
	return c

func _process(dt: float) -> void:
	if main == null or main.player == null: return
	if civ_car == null and main.car != null and main.car != ambulance:
		civ_car = main.car; civ_door = main.car_door
	var cx := ctx()
	var me: Vector3 = main.car.global_position if (main.in_car and main.car) else cx.pos
	jobs.tick(PID, dt, me)
	ems.tick(PID, dt, cx)
	store.tick(dt)
	hud.tick(dt, cx)
	_select_vehicle()
	_update_incident_view()
	if _uniform_pending: apply_uniform()
	if menu_open and context_code(cx) != "menu": menu_open = false; quit_confirm = false

# app goes to background (main.gd _notification): save now
func on_app_paused() -> void:
	store.mark_dirty(PID); store.flush()

# ------------------------------------------------------------------ context button (main.gd "enter" slot)
func context_code(cx: EmsJob.Ctx = null) -> String:
	if cx == null: cx = ctx()
	if main == null or main.player == null or main.map_full or main.lift_menu: return ""
	if main.car_state != "": return ""
	if not main.in_car and main.get("model") != null and main.model.has_method("is_busy") and main.model.is_busy(): return ""   # seated: the stand-up button keeps the slot
	var a := ems.context_action(PID, cx)
	if a != "" and a != "treating": return a
	if main.in_car: return ""
	var jd := jobs.job_def(JOB)
	if JobSystem.near_point(cx.pos, jd.get("licence", {})): return "menu"
	if jobs.has_licence(PID, JOB) and JobSystem.near_point(cx.pos, jd.get("duty_point", {})):
		return "duty_off" if jobs.is_on_duty(PID, JOB) else "duty_on"
	return ""

func context_label(cx: EmsJob.Ctx = null) -> String:
	var code := context_code(cx)
	match code:
		"menu": return String(jobs.job_def(JOB).get("licence", {}).get("label_ar", ""))
		"duty_on": return "بدء المناوبة (ارتداء الزي)"
		"duty_off": return "إنهاء المناوبة"
		"": return ""
	return String(EmsJob.ACTION_LABELS.get(code, ""))

func context_do() -> void:
	var cx := ctx()
	var code := context_code(cx)
	match code:
		"menu":
			if has_ui_kit(): main.open_licence_office()          # UI kit screen (agents/ui/licence_office_ui.gd)
			else: menu_open = not menu_open; quit_confirm = false # built-in fallback menu
		"duty_on", "duty_off":
			var r := jobs.set_duty(PID, JOB, code == "duty_on", cx.pos)
			if r != JobSystem.Result.OK: hud.toast(JobSystem.result_text(r), &"error")
		"": pass
		_: ems.do_action(PID, code, cx)

func menu_items() -> Array:       # [[label, action]] for the reception menu
	if not jobs.has_licence(PID, JOB):
		return [["التقدم لوظيفة: " + jobs.rank_name(JOB, 0, jobs.is_female(PID)), "apply"], ["إغلاق", "close"]]
	if quit_confirm: return [["تأكيد الاستقالة", "quit_yes"], ["تراجع", "close"]]
	return [["رتبتك: %s · خبرة %d" % [jobs.rank_name(JOB, jobs.rank(PID, JOB), jobs.is_female(PID)), jobs.xp(PID, JOB)], ""],
		["الاستقالة", "quit"], ["إغلاق", "close"]]

func menu_do(action: String) -> void:
	match action:
		"apply":
			var r := jobs.grant_licence(PID, JOB, ctx().pos)
			if r != JobSystem.Result.OK: hud.toast(JobSystem.result_text(r))
			menu_open = false
		"quit": quit_confirm = true
		"quit_yes": jobs.revoke_licence(PID, JOB); menu_open = false; quit_confirm = false
		"close": menu_open = false; quit_confirm = false

# ------------------------------------------------------------------ ambulance
func _on_ambulance_changed(_pid: String, taken: bool) -> void:
	if taken: _spawn_ambulance()
	elif is_instance_valid(ambulance):
		if main.in_car and main.car == ambulance: _despawn_pending = true    # wait until the driver gets out
		else: _despawn_ambulance()

func _spawn_ambulance() -> void:
	if is_instance_valid(ambulance): return
	var sp: Dictionary = ems_cfg.get("ambulance_spawn", {})
	ambulance = main.make_vehicle(ems.vehicle_id(), JobSystem.vec3(sp.get("pos")), float(sp.get("ry", 0.0)))   # the real ambulance (vehicles.json)
	ambulance.name = "Ambulance"
	amb_door = ambulance.get_meta("door_node")   # null: the model has no opening door (set_door() is a no-op)

# PLACEHOLDER livery (ems_config.json ambulance_livery): the Logan tinted white + blue light bar + green side stripes
# (no red cross / crescent, WORLD_BIBLE C3). Replaced by agents/vehicles/out/ambulance.glb once main.gd has per-vehicle
# seat / door / wheel values (DESIGN Phase 2 vehicles array).
func _dress_ambulance(vb: VehicleBody3D) -> void:
	var lv: Dictionary = ems_cfg.get("ambulance_livery", {})
	var marker := Node3D.new(); marker.name = String(lv.get("node_name", "Ambulance_PLACEHOLDER_Logan")); vb.add_child(marker)
	var body_c := _col(lv.get("body_color"), Color(0.96, 0.96, 0.94))
	for mi in vb.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null: continue
		for i in m.mesh.get_surface_count():
			var mat := m.get_surface_override_material(i) as BaseMaterial3D
			if mat and mat.resource_name.to_lower().begins_with("gimap"):
				mat.albedo_color = body_c
	var bar := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = JobSystem.vec3(lv.get("light_bar_size", [1.1, 0.12, 0.28])); bar.mesh = bm
	var lc := _col(lv.get("light_bar_color"), Color(0.15, 0.35, 1.0))
	var lm := StandardMaterial3D.new(); lm.albedo_color = lc; lm.emission_enabled = true
	lm.emission = lc; lm.emission_energy_multiplier = 2.0; bar.material_override = lm
	bar.position = JobSystem.vec3(lv.get("light_bar_pos", [0.0, 1.52, -0.1])); bar.name = "LightBar"; vb.add_child(bar)
	for sx in [-1.0, 1.0]:
		var st := MeshInstance3D.new(); var sm := BoxMesh.new(); sm.size = JobSystem.vec3(lv.get("stripe_size", [0.02, 0.16, 2.6])); st.mesh = sm
		var gm := StandardMaterial3D.new(); gm.albedo_color = _col(lv.get("stripe_color"), Color(0.1, 0.6, 0.3)); st.material_override = gm
		st.position = Vector3(float(lv.get("stripe_x", 0.84)) * sx, float(lv.get("stripe_y", 0.95)), 0.0); vb.add_child(st)

static func _col(v: Variant, fallback: Color) -> Color:
	if v is Array and (v as Array).size() >= 3: return Color(float(v[0]), float(v[1]), float(v[2]))
	return fallback

func _despawn_ambulance() -> void:
	_despawn_pending = false
	if main.car == ambulance:
		main.car = civ_car; main.car_door = civ_door
	if is_instance_valid(ambulance): ambulance.queue_free()
	ambulance = null

# main.gd drives exactly one `car`: while on foot, point it at the nearest vehicle this player may use
func _select_vehicle() -> void:
	if main.in_car or main.car_state != "": return
	if _despawn_pending: _despawn_ambulance()
	var civ: Array = main.civ_nearest(civ_car, civ_door) if main.has_method("civ_nearest") else [civ_car, civ_door]   # Logan or the picked vehicle
	var cv: VehicleBody3D = civ[0]
	if not is_instance_valid(ambulance):
		if main.car != cv and cv != null: main.car = cv; main.car_door = civ[1]
		return
	var p: Vector3 = main.player.global_position
	var amb_ok := jobs.can_use_vehicle(PID, ems.vehicle_id()) == JobSystem.Result.OK
	var use_amb := amb_ok and (cv == null or p.distance_to(ambulance.global_position) < p.distance_to(cv.global_position))
	var want: VehicleBody3D = ambulance if use_amb else cv
	if want != null and main.car != want:
		if main.car: main.car.brake = 40.0
		main.car = want; main.car_door = amb_door if want == ambulance else civ[1]

# ------------------------------------------------------------------ downed NPC placeholder + beacon
func _update_incident_view() -> void:
	var st := ems.state(PID)
	var show := st in [EmsJob.S.EN_ROUTE, EmsJob.S.TREATING, EmsJob.S.STABLE]
	var c := ems.current_call(PID)
	if show and (incident_view == null or _incident_id != int(c["id"])):
		_clear_incident_view()
		_incident_id = int(c["id"])
		var p: Vector3 = c["pos"]
		var y := _ground_y(p)
		if not is_nan(y):
			ems.set_incident_ground(PID, y); p.y = y
		incident_view = _make_downed_npc()
		main.add_child(incident_view)
		incident_view.global_position = p
	elif not show and incident_view != null:
		_clear_incident_view()
	if incident_view:
		var beacon := incident_view.get_node_or_null("Beacon") as MeshInstance3D
		if beacon:
			var t := Time.get_ticks_msec() / 1000.0
			(beacon.material_override as StandardMaterial3D).albedo_color.a = 0.25 + 0.2 * sin(t * 4.0)

func _clear_incident_view() -> void:
	if incident_view: incident_view.queue_free()
	incident_view = null; _incident_id = -1

func _ground_y(p: Vector3) -> float:
	if not main.is_inside_tree(): return NAN
	var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(Vector3(p.x, 400.0, p.z), Vector3(p.x, -100.0, p.z))
	var hit := space.intersect_ray(q)
	return float(hit.position.y) if not hit.is_empty() else NAN

func _make_downed_npc() -> Node3D:
	var root := Node3D.new(); root.name = "DownedNPC"
	var path := String(ems_cfg.get("npc_model", ""))
	if path != "" and ResourceLoader.exists(path):
		var m: Node3D = main.load_model(path); m.rotation = Vector3(-PI / 2, 0, 0); m.position.y = 0.15; root.add_child(m)
	else:
		var body := MeshInstance3D.new(); var cm := CapsuleMesh.new(); cm.radius = 0.22; cm.height = 1.55; body.mesh = cm
		var bmat := StandardMaterial3D.new(); bmat.albedo_color = Color(0.25, 0.3, 0.45); body.material_override = bmat
		body.rotation = Vector3(0, 0, PI / 2); body.position = Vector3(0, 0.23, 0); root.add_child(body)
		var head := MeshInstance3D.new(); var sm := SphereMesh.new(); sm.radius = 0.12; sm.height = 0.24; head.mesh = sm
		var hmat := StandardMaterial3D.new(); hmat.albedo_color = Color(0.78, 0.6, 0.48); head.material_override = hmat
		head.position = Vector3(0.9, 0.2, 0); root.add_child(head)
	var beacon := MeshInstance3D.new(); beacon.name = "Beacon"
	var cy := CylinderMesh.new(); cy.top_radius = 0.6; cy.bottom_radius = 0.6; cy.height = 30.0; beacon.mesh = cy
	var em := StandardMaterial3D.new(); em.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	em.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; em.albedo_color = Color(1.0, 0.15, 0.15, 0.35); em.cull_mode = BaseMaterial3D.CULL_DISABLED
	beacon.material_override = em; beacon.position = Vector3(0, 15.0, 0); beacon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(beacon)
	return root

# ------------------------------------------------------------------ uniform
# Rocketbox avatars use one atlas material for skin AND clothes, so tinting is not possible without tinting skin.
# The uniform is therefore a model swap: ranks[].uniform.model in jobs_config.json (empty = keep own clothes, the
# case today). main.gd set_model() takes a CHARS entry [avatar_glb, anim_library]; a uniform model is a glb path and
# uses the animation library of the player's own entry (or ranks[].uniform.lib when set).
# main.gd calls apply_uniform(entry) at the end of set_model(): a swap the bridge did not make (character button)
# becomes the new own model and the uniform is put back on. The swap waits while driving, getting in/out or seated.
var _own_entry: Array = []
var _uniform_pending := false

func apply_uniform(entry_just_set: Variant = null) -> void:
	if _in_uniform_swap or main == null or not main.has_method("set_model"): return
	if entry_just_set is Array:                                  # main.gd set_model() ran on its own
		_own_entry = entry_just_set; _uniform_model = ""
	if bool(main.get("in_car")) or String(main.get("car_state")) != "" or (main.get("model") != null and main.model.has_method("is_busy") and main.model.is_busy()):
		_uniform_pending = true; return
	_uniform_pending = false
	var u := jobs.uniform(PID)
	var want := String(u.get("model", "")) if not u.is_empty() else ""
	if want != "" and not ResourceLoader.exists(want): want = ""
	if want == _uniform_model: return
	if _own_entry.is_empty():
		var chars: Variant = main.get("CHARS")
		if chars is Array and int(main.char_i) < (chars as Array).size(): _own_entry = chars[int(main.char_i)]
	_in_uniform_swap = true
	if want != "":
		var lib: String = String(_own_entry[1]) if _own_entry.size() > 1 else ""
		var rd := jobs.rank_def(JOB, maxi(0, jobs.rank(PID, JOB)))
		lib = String(rd.get("uniform", {}).get("lib", lib))
		main.set_model([want, lib])
	elif not _own_entry.is_empty():
		main.set_model(_own_entry)
	_uniform_model = want
	_in_uniform_swap = false

# ------------------------------------------------------------------ HUD hooks
func markers() -> Array: return hud.markers(ctx())
func draw(canvas: CanvasItem) -> void: hud.draw(canvas, ctx())
func touch(e: InputEvent) -> bool: return hud.touch(e)
