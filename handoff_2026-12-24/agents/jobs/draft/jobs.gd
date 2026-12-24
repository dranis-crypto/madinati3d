# jobs.gd - jobs state, permissions, duty, uniform, paycheck (Godot 4.8). DRAFT.
# Intended location: res://jobs/jobs.gd. Created by main.gd in _ready(): jobs = JobsScript.new(); jobs.main = self; add_child(jobs)
#
# Single-player: this node is the authority, progress goes to user://save_offline.json.
# Online (account.online == true): this node only MIRRORS the state the server sends (account.state_get /
# RPC results). Every change (apply, duty, paycheck, promotion) is asked from the server; the local copy is
# never trusted by the server, so editing memory or the save file cannot give money or rank.
extends Node

const D := preload("res://jobs/jobs_data.gd")
const ActivitiesScript := preload("res://jobs/activities.gd")

signal changed                       # anything shown on the HUD changed
signal toast(text: String)           # short message for the HUD

var main                             # main.gd (Node3D); untyped on purpose, like Hud.main
var account                          # account.gd or null (single-player only)
var activities                       # activities.gd

# ---- state (same field names as the server "employment" object, see DESIGN.md)
var job_id := ""                     # "" = unemployed, "hospital"
var rank := -1
var xp := 0
var on_duty := false
var duty_active_s := 0.0             # active duty seconds since the last paycheck
var money := D.START_MONEY           # single-player wallet; online = server wallet mirror
var female := false
var stats := {"patients": 0, "calls": 0, "paychecks": 0}

var idle_t := 0.0                    # seconds without movement or task (AFK check)
var _last_pos := Vector3.ZERO
var menu := ""                       # "" or the job point whose menu is open ("reception", "lockers", "mmu")
var _save_t := 0.0

func _ready() -> void:
	activities = ActivitiesScript.new(); activities.jobs = self; activities.main = main
	add_child(activities)
	if account == null or not account.online:
		load_offline()

# ================================================================ permissions (replace main.is_staff())
func employed() -> bool:
	return job_id == D.JOB_HOSPITAL and rank >= 0

func has_perm(p: String) -> bool:
	if not employed(): return false
	if p in D.DUTY_PERMS and not on_duty: return false
	return rank >= int(D.PERM_MIN_RANK.get(p, 999))

func is_staff() -> bool:
	return has_perm("staff")

func can_lift(level: int) -> bool:
	return level == 0 or has_perm("lift_%d" % level)

func door_allowed(door_id: int) -> bool:
	var zone: String = D.DOOR_ZONE.get(door_id, "public")
	return zone == "public" or has_perm("door_" + zone)

func rank_name() -> String:
	return D.rank_name(rank, female)

# ================================================================ job points
func hosp_local(p: Vector3) -> Vector3:
	return p - main.HOSP_POS

func near_point() -> String:
	# job point the player stands at ("" if none). Only on foot.
	if main.player == null or main.in_car or main.car_state != "": return ""
	var lp := hosp_local(main.player.global_position)
	for k in D.POINTS:
		var pt: Dictionary = D.POINTS[k]
		if k == "mmu" and not employed(): continue                 # staff-only point is invisible to others
		var d: Vector3 = lp - pt.pos
		if abs(d.y) < 1.5 and Vector2(d.x, d.z).length() < float(pt.r): return k
	return ""

# menu entries for a job point: [ [action_id, arabic label, enabled], ... ]
func menu_items(point: String) -> Array:
	match point:
		"reception":
			if not employed():
				return [["apply", "التقدم لوظيفة: " + D.rank_name(0, female), true], ["ranks", "الرتب والرواتب", true]]
			return [["ranks", "الرتب والرواتب", true], ["stats", "سجلي في المستشفى", true], ["quit", "الاستقالة", true]]
		"lockers":
			if not employed(): return []
			return [["duty_off" if on_duty else "duty_on", "إنهاء المناوبة" if on_duty else "بدء المناوبة (ارتداء الزي)", true]]
		"mmu":
			var ok := has_perm("ambulance")
			var taking: bool = activities.ambulance != null
			return [["mmu_return" if taking else "mmu_take", "إرجاع سيارة الإسعاف" if taking else "استلام سيارة الإسعاف", ok or taking]]
	return []

func do_action(a: String) -> void:
	match a:
		"apply": apply_job()
		"quit": quit_job()
		"duty_on": set_duty(true)
		"duty_off": set_duty(false)
		"mmu_take": activities.take_ambulance()
		"mmu_return": activities.return_ambulance()
		"ranks", "stats": menu = "info_" + a; changed.emit(); return
	menu = ""
	changed.emit()

# ================================================================ actions
func apply_job() -> void:
	if employed(): return
	if _online():
		var r: Dictionary = await account.call_rpc("job_apply", {"job": D.JOB_HOSPITAL})
		if r.has("error"): toast.emit(r.error); return
		apply_server_state(r); toast.emit("تم تعيينك: " + rank_name()); return
	job_id = D.JOB_HOSPITAL; rank = 0; xp = 0; on_duty = false; duty_active_s = 0.0
	toast.emit("تم تعيينك: %s - توجّه إلى غرفة الملابس لبدء المناوبة" % rank_name())
	save_offline()

func quit_job() -> void:
	if not employed(): return
	if on_duty: set_duty(false)
	if _online():
		var r: Dictionary = await account.call_rpc("job_quit", {})
		if r.has("error"): toast.emit(r.error); return
		apply_server_state(r)
	else:
		job_id = ""; rank = -1; xp = 0
		save_offline()
	toast.emit("لقد استقلت من المستشفى")

func set_duty(on: bool) -> void:
	if not employed() or on == on_duty: return
	if _online():
		var r: Dictionary = await account.call_rpc("duty_set", {"on": on})      # server checks the player is at the lockers
		if r.has("error"): toast.emit(r.error); return
		apply_server_state(r)
	else:
		on_duty = on
		if not on: duty_active_s = 0.0                                     # unfinished paycheck period is lost
	if not on_duty: activities.end_shift()
	apply_uniform()
	toast.emit(("بدأت المناوبة: " + rank_name()) if on_duty else "انتهت المناوبة")
	save_offline()
	changed.emit()

# reward from a finished task (patient, ambulance call). Online the server already paid: only mirror.
func reward(pay: int, gained_xp: int, what: String) -> void:
	idle_t = 0.0
	if _online(): return
	money += pay; xp += gained_xp
	stats[what] = int(stats.get(what, 0)) + 1
	toast.emit("+%d دج  ·  +%d خبرة" % [pay, gained_xp])
	_check_promotion()
	save_offline()
	changed.emit()

func _check_promotion() -> void:
	while rank + 1 < D.RANKS.size() and bool(D.RANKS[rank + 1]["sp_auto"]) and xp >= int(D.RANKS[rank + 1]["xp"]):
		rank += 1
		toast.emit("ترقية! أصبحت: " + rank_name())
		apply_uniform()

# ================================================================ per-frame (call ONCE per frame from main._process)
func tick(dt: float) -> void:
	if main.player == null: return
	var me: Vector3 = main.car.global_position if (main.in_car and main.car) else main.player.global_position
	if me.distance_to(_last_pos) > 0.5: idle_t = 0.0; _last_pos = me
	else: idle_t += dt
	if menu != "" and not menu.begins_with("info_") and near_point() != menu: menu = ""
	if on_duty and not _online():
		if idle_t < D.AFK_LIMIT:
			duty_active_s += dt
			if duty_active_s >= D.PAY_INTERVAL:
				duty_active_s -= D.PAY_INTERVAL
				var sal: int = D.RANKS[rank]["salary"]
				money += sal; stats["paychecks"] = int(stats.get("paychecks", 0)) + 1
				toast.emit("استلمت راتبك: %d دج" % sal)
				save_offline()
	activities.tick(dt)
	_save_t += dt
	if _save_t > 30.0: _save_t = 0.0; save_offline()

func pay_left() -> float:
	return max(0.0, D.PAY_INTERVAL - duty_active_s)

func afk() -> bool:
	return on_duty and idle_t >= D.AFK_LIMIT

# ================================================================ uniform
# Until real uniform models exist (Rocketbox has profession avatars to check; any CC0/MIT/CC-BY model works),
# the clothes of the current avatar are recoloured. Called after set_model() too (character button).
func apply_uniform() -> void:
	if main.model == null: return
	var tint: Color = D.RANKS[rank]["uniform"] if (on_duty and employed()) else Color.WHITE
	for mi in main.model.find_children("*", "MeshInstance3D", true, false):
		var m3 := mi as MeshInstance3D
		for i in m3.mesh.get_surface_count():
			var mat := m3.get_surface_override_material(i)
			if not (mat is StandardMaterial3D): continue
			var n := String(m3.mesh.surface_get_material(i).resource_name if m3.mesh.surface_get_material(i) else "").to_lower()
			if _is_body_part(n): continue
			var sm := mat as StandardMaterial3D
			if not sm.has_meta("orig_col"): sm.set_meta("orig_col", sm.albedo_color)
			sm.albedo_color = (sm.get_meta("orig_col") as Color) * tint if tint != Color.WHITE else sm.get_meta("orig_col")

func _is_body_part(n: String) -> bool:
	for k in ["skin", "head", "eye", "brow", "lash", "hair", "teeth", "tongue", "body", "short02", "opacity"]:
		if n.contains(k): return true
	return false

# ================================================================ online mirror
func _online() -> bool:
	return account != null and account.online

func apply_server_state(s: Dictionary) -> void:
	# s = {"employment": {...}, "wallet": {"dzd": n}} as returned by the server RPCs
	if s.has("employment"):
		var e: Dictionary = s.employment
		job_id = e.get("job_id", ""); rank = int(e.get("rank", -1)); xp = int(e.get("xp", 0))
		on_duty = bool(e.get("on_duty", false)); duty_active_s = float(e.get("duty_active_s", 0.0))
		stats = e.get("stats", stats)
	if s.has("wallet"): money = int(s.wallet.get("dzd", money))
	if s.has("character"): female = s.character.get("gender", "m") == "f"
	apply_uniform()
	changed.emit()

# ================================================================ single-player save (no account data, no passwords)
const SAVE_PATH := "user://save_offline.json"

func to_dict() -> Dictionary:
	return {"v": 1, "job_id": job_id, "rank": rank, "xp": xp, "on_duty": on_duty, "duty_active_s": duty_active_s,
		"money": money, "female": female, "stats": stats}

func from_dict(d: Dictionary) -> void:
	job_id = d.get("job_id", ""); rank = int(d.get("rank", -1)); xp = int(d.get("xp", 0))
	on_duty = bool(d.get("on_duty", false)); duty_active_s = float(d.get("duty_active_s", 0.0))
	money = int(d.get("money", D.START_MONEY)); female = bool(d.get("female", false)); stats = d.get("stats", stats)

func save_offline() -> void:
	if _online(): return
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(to_dict())); f.close()

func load_offline() -> void:
	if not FileAccess.file_exists(SAVE_PATH): return
	var d = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
	if d is Dictionary: from_dict(d)
	on_duty = false                                   # every session starts off duty
	call_deferred("apply_uniform")
