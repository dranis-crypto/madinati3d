# ems_job.gd - EMS / paramedic (مسعف) street calls (Godot 4.8, typed GDScript). Pure logic, no nodes.
# Implements: agents/jobs/DESIGN.md 3.6 (mobile medical unit point) and 3.7 B (ambulance calls).
# Flow: take the ambulance at the MMU point -> a call is offered -> accept -> drive to the incident ->
#       treat the downed NPC (steps in the right order) -> load into the ambulance -> drive to the ER doorway ->
#       deliver -> pay + XP through JobSystem.
# Numbers: res://jobs/data/ems_config.json. Permissions (rank, duty, vehicle) come from JobSystem.
#
# Each player has a Session with an explicit state machine (TRANSITIONS below). Illegal transitions are refused
# and reported with push_error, so an invalid state cannot be reached silently.
extends RefCounted

const JobSystem := preload("res://jobs/job_system.gd")

signal state_changed(pid: String, state: int, old_state: int)
signal call_offered(pid: String, call: Dictionary)
signal call_finished(pid: String, outcome: String, reward: Dictionary)   # reward: {"pay", "xp", "late", "wrong"}
signal ambulance_changed(pid: String, taken: bool)
signal notice(pid: String, code: String, text_ar: String)

enum S { NONE, OFFERED, EN_ROUTE, TREATING, STABLE, TRANSPORT }
const STATE_NAMES := ["NONE", "OFFERED", "EN_ROUTE", "TREATING", "STABLE", "TRANSPORT"]

# Every allowed edge. Ends of a call (delivered, failed, declined, abandoned) all go back to NONE.
const TRANSITIONS := {
	S.NONE: [S.OFFERED],
	S.OFFERED: [S.EN_ROUTE, S.NONE],
	S.EN_ROUTE: [S.TREATING, S.NONE],
	S.TREATING: [S.EN_ROUTE, S.STABLE, S.NONE],       # EN_ROUTE = treatment cancelled, still on scene
	S.STABLE: [S.TRANSPORT, S.NONE],
	S.TRANSPORT: [S.NONE],
}

enum Step { OK, WRONG, DONE, INVALID }
enum R { OK, NOT_ALLOWED, WRONG_STATE, TOO_FAR, IN_VEHICLE, NO_VEHICLE, TOO_FAST, NOT_AT_POINT }

# per-frame input from the game (bridge fills it)
class Ctx:
	var pos: Vector3 = Vector3.ZERO           # player position
	var in_vehicle: bool = false              # player sits in the ambulance
	var vehicle_pos: Vector3 = Vector3.ZERO   # ambulance position (valid when has_vehicle)
	var has_vehicle: bool = false             # this player's ambulance exists in the world
	var vehicle_speed: float = 0.0            # m/s
	func _init(p := Vector3.ZERO, inv := false, vp := Vector3.ZERO, hv := false, spd := 0.0) -> void:
		pos = p; in_vehicle = inv; vehicle_pos = vp; has_vehicle = hv; vehicle_speed = spd

class Session:
	var state: int = S.NONE
	var ambulance: bool = false
	var cooldown: float = 0.0
	var call: Dictionary = {}     # see _make_call()
	var calls_total: int = 0

var cfg: Dictionary = {}
var jobs: JobSystem
var rng := RandomNumberGenerator.new()
var _s: Dictionary = {}          # pid -> Session
var _next_id: int = 1

func _init(job_system: JobSystem, config: Dictionary, seed_value: int = -1) -> void:
	jobs = job_system; cfg = config
	if seed_value >= 0: rng.seed = seed_value
	else: rng.randomize()
	jobs.duty_changed.connect(_on_duty_changed)
	jobs.licence_changed.connect(func(pid: String, _j: String, _h: bool) -> void: _check_rights(pid))
	jobs.rank_changed.connect(func(pid: String, _j: String, _r: int, _o: int) -> void: _check_rights(pid))

func job_id() -> String: return String(cfg.get("job", "ems"))
func vehicle_id() -> String: return String(cfg.get("vehicle_id", "ambulance"))
func _f(k: String, fb: float) -> float: return float(cfg.get(k, fb))
func _range(k: String, fb: Vector2) -> float:
	var a: Array = cfg.get(k, [fb.x, fb.y])
	return rng.randf_range(float(a[0]), float(a[1]))

func session(pid: String) -> Session:
	if not _s.has(pid): _s[pid] = Session.new()
	return _s[pid]

func state(pid: String) -> int: return session(pid).state
func state_name(pid: String) -> String: return STATE_NAMES[state(pid)]
func has_ambulance(pid: String) -> bool: return session(pid).ambulance
func current_call(pid: String) -> Dictionary: return session(pid).call

func _go(pid: String, to: int) -> bool:
	var s := session(pid)
	if not (to in TRANSITIONS[s.state]):
		push_error("ems_job: illegal transition %s -> %s" % [STATE_NAMES[s.state], STATE_NAMES[to]])
		return false
	var old := s.state
	s.state = to
	state_changed.emit(pid, to, old)
	return true

func _say(pid: String, code: String, text: String) -> void:
	notice.emit(pid, code, text)

static func _xz(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()

# ------------------------------------------------------------------ ambulance (mobile medical unit)
func can_take_ambulance(pid: String, pos: Vector3) -> int:
	if session(pid).ambulance: return R.WRONG_STATE
	if jobs.can_use_vehicle(pid, vehicle_id()) != JobSystem.Result.OK: return R.NOT_ALLOWED
	if not JobSystem.near_point(pos, cfg.get("mmu_point", {})): return R.NOT_AT_POINT
	return R.OK

func take_ambulance(pid: String, pos: Vector3) -> int:
	var r := can_take_ambulance(pid, pos)
	if r == R.NOT_ALLOWED:
		_say(pid, "denied", JobSystem.result_text(jobs.can_use_vehicle(pid, vehicle_id())))
	if r != R.OK: return r
	var s := session(pid)
	s.ambulance = true
	s.cooldown = _range("first_call_delay_s", Vector2(20, 40))
	jobs.notify_activity(pid)
	ambulance_changed.emit(pid, true)
	_say(pid, "ambulance_taken", "استلمت سيارة الإسعاف. انتظر النداءات")
	return R.OK

# returning parks the ambulance back at the MMU; an active call is abandoned
func can_return_ambulance(pid: String, ctx: Ctx) -> bool:
	if not session(pid).ambulance or not ctx.has_vehicle or ctx.in_vehicle: return false
	var spawn := JobSystem.vec3(cfg.get("ambulance_spawn", {}).get("pos"))
	return _xz(ctx.vehicle_pos, spawn) <= _f("ambulance_return_r", 12.0) and absf(ctx.vehicle_pos.y - spawn.y) <= _f("y_tolerance_m", 8.0) \
		and _xz(ctx.pos, ctx.vehicle_pos) <= _f("load_radius_m", 9.0)

func return_ambulance(pid: String, ctx: Ctx) -> int:
	if not can_return_ambulance(pid, ctx): return R.NOT_AT_POINT
	_drop_ambulance(pid, "abandoned_vehicle")
	_say(pid, "ambulance_returned", "أعدت سيارة الإسعاف")
	return R.OK

# the vehicle was destroyed / removed by the game
func ambulance_lost(pid: String) -> void:
	if session(pid).ambulance: _drop_ambulance(pid, "abandoned_vehicle")

func _drop_ambulance(pid: String, outcome: String) -> void:
	var s := session(pid)
	if s.state != S.NONE: _finish(pid, outcome)
	if s.ambulance:
		s.ambulance = false
		ambulance_changed.emit(pid, false)

func _on_duty_changed(pid: String, job: String, on: bool) -> void:
	if job == job_id() and not on and _s.has(pid):
		_drop_ambulance(pid, "abandoned_off_duty")

func _check_rights(pid: String) -> void:
	if _s.has(pid) and session(pid).ambulance and jobs.can_use_vehicle(pid, vehicle_id()) != JobSystem.Result.OK:
		_drop_ambulance(pid, "abandoned_off_duty")

# ------------------------------------------------------------------ calls
func _calls_allowed(pid: String) -> bool:
	return session(pid).ambulance and jobs.has_perm(pid, "ambulance", job_id())

func _pick_case() -> Dictionary:
	var cases: Array = cfg.get("cases", [])
	var total := 0.0
	for c: Dictionary in cases: total += float(c.get("weight", 1))
	var x := rng.randf() * total
	for c: Dictionary in cases:
		x -= float(c.get("weight", 1))
		if x <= 0.0: return c
	return cases.back()

func _pick_point(from: Vector3) -> Dictionary:
	var pts: Array = cfg.get("incident_points", [])
	var d: Array = cfg.get("spawn_dist_m", [150.0, 550.0])
	var ok: Array = []
	for p: Dictionary in pts:
		var dist := _xz(from, JobSystem.vec3(p.get("pos")))
		if dist >= float(d[0]) and dist <= float(d[1]): ok.append(p)
	if ok.is_empty(): ok = pts          # standing far away: any point (never a call with no location)
	return ok[rng.randi() % ok.size()] if not ok.is_empty() else {}

func _make_call(case_def: Dictionary, point: Dictionary) -> Dictionary:
	var c := {
		"id": _next_id, "case": case_def["id"], "name_ar": case_def.get("name_ar", ""), "steps": (case_def.get("steps", []) as Array).duplicate(),
		"pay": int(case_def.get("pay", 0)), "xp": int(case_def.get("xp", 0)),
		"point": point.get("id", ""), "area_ar": point.get("area_ar", ""), "pos": JobSystem.vec3(point.get("pos")), "y_known": false,
		"offer_left": _f("offer_timeout_s", 30.0), "time_left": _f("call_time_s", 420.0), "time_total": _f("call_time_s", 420.0),
		"done": 0, "wrong": 0, "options": [], "late": false,
	}
	_next_id += 1
	return c

# test / debug hook: offer a call now (point and case by index; -1 = random)
func debug_offer(pid: String, point_i := -1, case_i := -1, from := Vector3.ZERO) -> bool:
	var s := session(pid)
	if s.state != S.NONE or not _calls_allowed(pid): return false
	var pts: Array = cfg.get("incident_points", [])
	var cs: Array = cfg.get("cases", [])
	var pt: Dictionary = pts[point_i] if point_i >= 0 and point_i < pts.size() else _pick_point(from)
	var cd: Dictionary = cs[case_i] if case_i >= 0 and case_i < cs.size() else _pick_case()
	_offer(pid, _make_call(cd, pt))
	return true

func _offer(pid: String, c: Dictionary) -> void:
	var s := session(pid)
	s.call = c
	_go(pid, S.OFFERED)
	call_offered.emit(pid, c)
	_say(pid, "call", "نداء: %s · %s" % [c["name_ar"], c["area_ar"]])

func accept_call(pid: String) -> int:
	if state(pid) != S.OFFERED: return R.WRONG_STATE
	_go(pid, S.EN_ROUTE)
	jobs.notify_activity(pid)
	return R.OK

func decline_call(pid: String) -> int:
	if state(pid) != S.OFFERED: return R.WRONG_STATE
	_finish(pid, "declined")
	return R.OK

# the bridge found the ground under the incident (ray cast): the patient lies there
func set_incident_ground(pid: String, y: float) -> void:
	var c := current_call(pid)
	if c.is_empty(): return
	var p: Vector3 = c["pos"]
	c["pos"] = Vector3(p.x, y, p.z); c["y_known"] = true

func _near_patient(pid: String, ctx: Ctx, r: float) -> bool:
	var c := current_call(pid)
	if c.is_empty(): return false
	var p: Vector3 = c["pos"]
	if _xz(ctx.pos, p) > r: return false
	return not bool(c["y_known"]) or absf(ctx.pos.y - p.y) <= _f("y_tolerance_m", 8.0)

func can_treat(pid: String, ctx: Ctx) -> int:
	if state(pid) != S.EN_ROUTE: return R.WRONG_STATE
	if ctx.in_vehicle: return R.IN_VEHICLE
	if not _near_patient(pid, ctx, _f("treat_radius_m", 3.0)): return R.TOO_FAR
	return R.OK

func start_treatment(pid: String, ctx: Ctx) -> int:
	var r := can_treat(pid, ctx)
	if r != R.OK: return r
	var c := current_call(pid)
	if (c["options"] as Array).is_empty():          # options stay fixed if the treatment is cancelled and restarted
		var opts: Array = (c["steps"] as Array).duplicate()
		var pool: Array = []
		for k: String in cfg.get("steps", {}):
			if not k in opts: pool.append(k)
		var dec: Array = cfg.get("treatment", {}).get("decoys", [1, 2])
		var n := mini(rng.randi_range(int(dec[0]), int(dec[1])), pool.size())
		for i in n:
			opts.append(pool.pop_at(rng.randi() % pool.size()))
		for i in range(opts.size() - 1, 0, -1):          # Fisher-Yates with our seeded rng
			var j := rng.randi() % (i + 1)
			var t: Variant = opts[i]; opts[i] = opts[j]; opts[j] = t
		c["options"] = opts
	_go(pid, S.TREATING)
	jobs.notify_activity(pid)
	return R.OK

func cancel_treatment(pid: String) -> int:
	if state(pid) != S.TREATING: return R.WRONG_STATE
	_go(pid, S.EN_ROUTE)            # progress (done / wrong) is kept
	return R.OK

func step_label(step_id: String) -> String:
	return String(cfg.get("steps", {}).get(step_id, step_id))

# one completed (held) step button. Right order -> progress; wrong -> penalty.
func press_step(pid: String, step_id: String) -> int:
	if state(pid) != S.TREATING: return Step.INVALID
	var c := current_call(pid)
	if not step_id in c["options"]: return Step.INVALID
	jobs.notify_activity(pid)
	var steps: Array = c["steps"]
	if steps[int(c["done"])] == step_id:
		c["done"] = int(c["done"]) + 1
		if int(c["done"]) >= steps.size():
			_go(pid, S.STABLE)
			_say(pid, "stable", "حالة المصاب مستقرة. انقله إلى سيارة الإسعاف")
			return Step.DONE
		return Step.OK
	c["wrong"] = int(c["wrong"]) + 1
	_say(pid, "wrong_step", "خطوة خاطئة! ركّز على الترتيب")
	return Step.WRONG

func can_load(pid: String, ctx: Ctx) -> int:
	if state(pid) != S.STABLE: return R.WRONG_STATE
	if not ctx.has_vehicle: return R.NO_VEHICLE
	if ctx.in_vehicle: return R.IN_VEHICLE
	var lr := _f("load_radius_m", 9.0)
	if not _near_patient(pid, ctx, lr): return R.TOO_FAR
	var p: Vector3 = current_call(pid)["pos"]
	if _xz(ctx.vehicle_pos, p) > lr: return R.TOO_FAR
	return R.OK

func load_patient(pid: String, ctx: Ctx) -> int:
	var r := can_load(pid, ctx)
	if r != R.OK: return r
	_go(pid, S.TRANSPORT)
	jobs.notify_activity(pid)
	_say(pid, "loaded", "المريض في سيارة الإسعاف. توجه إلى الاستعجالات")
	return R.OK

func er_point_for(pos: Vector3) -> Dictionary:
	for p: Dictionary in cfg.get("er_points", []):
		if JobSystem.near_point(pos, p, _f("y_tolerance_m", 8.0)): return p
	return {}

func nearest_er(pos: Vector3) -> Vector3:
	var best := Vector3.ZERO; var bd := INF
	for p: Dictionary in cfg.get("er_points", []):
		var v := JobSystem.vec3(p.get("pos"))
		if _xz(pos, v) < bd: bd = _xz(pos, v); best = v
	return best

func can_deliver(pid: String, ctx: Ctx) -> int:
	if state(pid) != S.TRANSPORT: return R.WRONG_STATE
	if not ctx.has_vehicle: return R.NO_VEHICLE
	if er_point_for(ctx.vehicle_pos).is_empty(): return R.NOT_AT_POINT
	if ctx.vehicle_speed > _f("deliver_max_speed_mps", 2.0): return R.TOO_FAST
	if not ctx.in_vehicle and _xz(ctx.pos, ctx.vehicle_pos) > _f("load_radius_m", 9.0): return R.TOO_FAR
	return R.OK

func deliver(pid: String, ctx: Ctx) -> int:
	var r := can_deliver(pid, ctx)
	if r == R.TOO_FAST: _say(pid, "too_fast", "توقف تماماً أمام الاستعجالات")
	if r != R.OK: return r
	_finish(pid, "late_delivered" if bool(current_call(pid)["late"]) else "delivered")
	return R.OK

# pay/xp formula, exposed for tests and for the HUD preview
func reward_for(c: Dictionary) -> Dictionary:
	var t: Dictionary = cfg.get("treatment", {})
	var rw: Dictionary = cfg.get("rewards", {})
	var mult := maxf(float(t.get("min_reward_mult", 0.2)), 1.0 - float(c["wrong"]) * float(t.get("wrong_step_penalty", 0.2)))
	var pay := float(c["pay"]) * mult
	var xpf := float(c["xp"]) * (mult if bool(rw.get("xp_uses_penalty", false)) else 1.0)
	if bool(c["late"]):
		pay *= float(rw.get("late_pay_mult", 0.5)); xpf *= float(rw.get("late_xp_mult", 1.0))
	else:
		pay *= 1.0 + float(rw.get("speed_bonus_max", 0.5)) * clampf(float(c["time_left"]) / maxf(1.0, float(c["time_total"])), 0.0, 1.0)
	return {"pay": int(round(pay)), "xp": int(round(xpf)), "late": bool(c["late"]), "wrong": int(c["wrong"])}

func _finish(pid: String, outcome: String) -> void:
	var s := session(pid)
	var c := s.call
	var reward := {"pay": 0, "xp": 0, "late": bool(c.get("late", false)), "wrong": int(c.get("wrong", 0))}
	if outcome in ["delivered", "late_delivered"]:
		reward = reward_for(c)
		jobs.credit(pid, int(reward["pay"]), "ems_call")
		jobs.add_xp(pid, job_id(), int(reward["xp"]))
		jobs.stat_add(pid, job_id(), "calls")
		jobs.notify_activity(pid)
		_say(pid, "delivered", "تم تسليم المريض: +%d دج · +%d خبرة" % [int(reward["pay"]), int(reward["xp"])])
	elif outcome == "failed_timeout":
		jobs.stat_add(pid, job_id(), "calls_failed")
		_say(pid, "failed", "تأخرت كثيراً: تكفل فريق آخر بالمصاب")
	elif outcome == "offer_expired":
		_say(pid, "expired", "انتهى النداء")
	elif outcome.begins_with("abandoned") and s.state > S.OFFERED:
		jobs.stat_add(pid, job_id(), "calls_abandoned")
		_say(pid, "abandoned", "تم إلغاء النداء")
	if s.state != S.NONE: _go(pid, S.NONE)
	s.call = {}
	s.calls_total += 1
	s.cooldown = _range("call_cooldown_s", Vector2(90, 200))
	call_finished.emit(pid, outcome, reward)

# ------------------------------------------------------------------ per-frame
func tick(pid: String, dt: float, ctx: Ctx) -> void:
	if not _s.has(pid): return
	var s := session(pid)
	dt = clampf(dt, 0.0, 0.5)
	match s.state:
		S.NONE:
			if _calls_allowed(pid):
				s.cooldown -= dt
				if s.cooldown <= 0.0:
					_offer(pid, _make_call(_pick_case(), _pick_point(ctx.pos)))
		S.OFFERED:
			s.call["offer_left"] = float(s.call["offer_left"]) - dt
			if float(s.call["offer_left"]) <= 0.0: _finish(pid, "offer_expired")
		_:
			s.call["time_left"] = float(s.call["time_left"]) - dt
			if float(s.call["time_left"]) <= 0.0:
				if s.state == S.TRANSPORT:
					if not bool(s.call["late"]): s.call["late"] = true; _say(pid, "late", "تأخرت! أوصل المريض بسرعة")
				else:
					_finish(pid, "failed_timeout")

# the single context action the HUD button should offer right now ("" = none)
func context_action(pid: String, ctx: Ctx) -> String:
	if can_take_ambulance(pid, ctx.pos) == R.OK: return "take_ambulance"
	match state(pid):
		S.EN_ROUTE: if can_treat(pid, ctx) == R.OK: return "treat"
		S.TREATING: return "treating"
		S.STABLE: if can_load(pid, ctx) == R.OK: return "load"
		S.TRANSPORT:
			var r := can_deliver(pid, ctx)
			if r == R.OK or r == R.TOO_FAST: return "deliver"
	if state(pid) == S.NONE and can_return_ambulance(pid, ctx): return "return_ambulance"
	return ""

const ACTION_LABELS := {"take_ambulance": "استلام سيارة الإسعاف", "return_ambulance": "إعادة سيارة الإسعاف",
	"treat": "إسعاف المصاب", "load": "نقل المصاب إلى السيارة", "deliver": "تسليم المريض للاستعجالات", "treating": ""}

func do_action(pid: String, action: String, ctx: Ctx) -> int:
	match action:
		"take_ambulance": return take_ambulance(pid, ctx.pos)
		"return_ambulance": return return_ambulance(pid, ctx)
		"treat": return start_treatment(pid, ctx)
		"load": return load_patient(pid, ctx)
		"deliver": return deliver(pid, ctx)
	return R.WRONG_STATE

# where the HUD should point: patient while en route, ER while transporting
func target(pid: String, from: Vector3) -> Dictionary:
	var c := current_call(pid)
	match state(pid):
		S.OFFERED, S.EN_ROUTE, S.TREATING, S.STABLE: return {"pos": c["pos"], "kind": "patient", "dist": _xz(from, c["pos"])}
		S.TRANSPORT:
			var er := nearest_er(from)
			return {"pos": er, "kind": "er", "dist": _xz(from, er)}
	return {}
