# test_runner.gd - the actual tests (a Node, so bridge tests can await frames). See run_tests.gd.
extends Node

const JobSystem := preload("res://jobs/job_system.gd")
const SaveStore := preload("res://jobs/save_store.gd")
const EmsJob := preload("res://jobs/ems_job.gd")
const Bridge := preload("res://jobs/jobs_bridge.gd")
const R := JobSystem.Result

const DATA := "res://jobs/data/"
const P := "local"
var LICENCE := Vector3(22.0, 8.45, -149.7)
var DUTY := Vector3(44.0, 8.45, -148.4)
var MMU := Vector3(19.0, 3.85, -154.2)
var ER := Vector3(57.0, 9.45, -132.15)

var passed := 0
var failed := 0
var tmp_dir := ""

func check(name: String, cond: bool, info := "") -> void:
	if cond: passed += 1; print("PASS  ", name)
	else: failed += 1; print("FAIL  ", name, ("  (" + info + ")") if info != "" else "")

func base_cfg() -> Dictionary:
	return JobSystem.load_json(DATA + "jobs_config.json")

func merged_cfg() -> Dictionary:
	return JobSystem.merge_external(base_cfg(), JobSystem.load_json(DATA + "factions.json"), {})

func ems_cfg() -> Dictionary:
	return JobSystem.load_json(DATA + "ems_config.json")

func new_js(cfg := {}) -> JobSystem:
	var js := JobSystem.new(merged_cfg() if cfg.is_empty() else cfg)
	js.add_player(P)
	return js

func idx(js: JobSystem, rid: String) -> int: return js.rank_index("ems", rid)

func _ready() -> void:
	tmp_dir = ProjectSettings.globalize_path("res://.test_tmp")
	_rm_tree(tmp_dir)
	DirAccess.make_dir_recursive_absolute(tmp_dir)
	print("=== Madinati3D jobs tests (Godot %s) ===" % Engine.get_version_info()["string"])
	t_config(); t_licence(); t_access(); t_duty_pay(); t_xp(); t_vehicle(); t_authority()
	t_save(); t_ems_flow(); t_ems_edges(); t_reward(); t_multi_player()
	await t_bridge()
	_rm_tree(tmp_dir)
	print("RESULT: %s  (%d passed, %d failed)" % ["ALL PASS" if failed == 0 else "FAILURES", passed, failed])
	get_tree().quit(0 if failed == 0 else 1)

func _rm_tree(path: String) -> void:
	if not DirAccess.dir_exists_absolute(path): return
	var d := DirAccess.open(path)
	for f in d.get_files(): d.remove(f)
	for sub in d.get_directories(): _rm_tree(path.path_join(sub))
	DirAccess.remove_absolute(path)

# ------------------------------------------------------------------ config
func t_config() -> void:
	check("config: shipped jobs_config.json validates", JobSystem.validate_config(base_cfg()).is_empty(), str(JobSystem.validate_config(base_cfg())))
	var fac := JobSystem.load_json(DATA + "factions.json")
	var hosp: Dictionary = {}
	for f: Dictionary in fac["factions"]: if f["id"] == "hospital": hosp = f
	var m := merged_cfg()
	check("config: merged with factions.json validates", JobSystem.validate_config(m).is_empty(), str(JobSystem.validate_config(m)))
	var ranks: Array = m["jobs"]["ems"]["ranks"]
	check("config: rank count comes from factions.json (%d)" % (hosp["ranks"] as Array).size(), ranks.size() == (hosp["ranks"] as Array).size())
	check("config: top rank id leader = مدير المستشفى", ranks.back()["id"] == "leader" and ranks.back()["name_ar"] == "مدير المستشفى" and ranks.back()["name_f_ar"] == "مديرة المستشفى")
	var perms: Dictionary = m["jobs"]["ems"]["perms"]
	check("config: perm table built from factions perms", perms["garage"] == "paramedic" and perms["door_or"] == "doctor" and perms["door_chief"] == "chief" and perms["lift_1"] == "trainee")
	check("config: perms not in factions keep config (staff, fire)", perms["staff"] == "trainee" and perms["fire"] == "leader")
	check("config: owner override wins over factions.json (ambulance perm + min rank = trainee)", perms["ambulance"] == "trainee" and m["jobs"]["ems"]["vehicles"]["ambulance"]["min_rank"] == "trainee")
	var no_ov := base_cfg(); (no_ov["jobs"]["ems"] as Dictionary).erase("owner_overrides")
	no_ov["jobs"]["ems"]["perms"]["ambulance"] = "paramedic"; no_ov["jobs"]["ems"]["vehicles"]["ambulance"]["min_rank"] = "nurse"
	var mo := JobSystem.merge_external(no_ov, fac, {})
	check("config: without the override factions.json decides (ambulance paramedic)", mo["jobs"]["ems"]["perms"]["ambulance"] == "paramedic" and mo["jobs"]["ems"]["vehicles"]["ambulance"]["min_rank"] == "paramedic")
	var bad_ov := base_cfg(); bad_ov["jobs"]["ems"]["owner_overrides"]["perms"]["ambulance"] = "no_such_rank"
	check("config: owner override with unknown rank is reported", not JobSystem.validate_config(bad_ov).is_empty())
	var fac_only := JobSystem.load_json(DATA + "factions.json")
	var hosp_ids := []
	for f2: Dictionary in fac_only["factions"]: if f2["id"] == "hospital": for r2: Dictionary in f2["ranks"]: hosp_ids.append(r2["id"])
	check("config: factions snapshot = agents/world v0.3 hospital ranks", hosp_ids.size() == 11 and hosp_ids[0] == "trainee" and hosp_ids[1] == "paramedic" and hosp_ids.back() == "leader")
	var appointed_auto := false
	for r: Dictionary in ranks: if r["xp"] == -1 and r["auto"]: appointed_auto = true
	check("config: appointed ranks are never automatic", not appointed_auto)
	var bad := base_cfg(); bad["jobs"]["ems"]["perms"]["door_or"] = "no_such_rank"
	check("config: unknown rank id is reported", not JobSystem.validate_config(bad).is_empty())
	var js := JobSystem.new(bad); js.add_player(P); js.grant_licence(P, "ems"); js.set_rank(P, "ems", js.rank_count("ems") - 1)
	check("config: perm with unknown rank is denied even for the top rank", not js.door_allowed(P, 7))
	var eco := {"salaries": {"hospital": {"trainee": 777}}}
	var me := JobSystem.merge_external(base_cfg(), fac, eco)
	check("config: economy.json salary overrides placeholder", int(me["jobs"]["ems"]["ranks"][0]["salary"]) == 777 and not me["jobs"]["ems"]["ranks"][0]["placeholder_pay"])

# ------------------------------------------------------------------ licence
func two_faction_cfg() -> Dictionary:
	var c := merged_cfg()
	var pol: Dictionary = (c["jobs"]["ems"] as Dictionary).duplicate(true)
	pol["sites"] = []; pol["licence"]["pos"] = [0, 0, 0]
	c["jobs"]["police"] = pol
	var taxi: Dictionary = pol.duplicate(true); taxi["exclusive"] = false; taxi["licence"]["fee"] = 300
	c["jobs"]["taxi"] = taxi
	return c

func t_licence() -> void:
	var js := new_js()
	check("licence: refused away from the office", js.grant_licence(P, "ems", Vector3.ZERO) == R.NOT_AT_POINT)
	check("licence: floor above/below the office does not count", js.grant_licence(P, "ems", LICENCE + Vector3(0, 4.0, 0)) == R.NOT_AT_POINT)
	check("licence: granted at the office", js.grant_licence(P, "ems", LICENCE) == R.OK and js.has_licence(P, "ems"))
	check("licence: starts at the first rank", js.rank(P, "ems") == 0 and js.rank_name("ems", 0) == "مسعف متدرب")
	check("licence: second grant = ALREADY", js.grant_licence(P, "ems") == R.ALREADY)
	check("licence: unknown job", js.grant_licence(P, "nope") == R.NO_SUCH_JOB)
	var j2 := new_js(two_faction_cfg())
	j2.grant_licence(P, "ems")
	check("licence: second exclusive faction refused", j2.grant_licence(P, "police") == R.EXCLUSIVE_CONFLICT)
	var m0 := j2.money(P)
	check("licence: non-exclusive job allowed, fee paid", j2.grant_licence(P, "taxi") == R.OK and j2.money(P) == m0 - 300)
	var j3 := new_js(two_faction_cfg()); j3.debit(P, j3.money(P), "test")
	check("licence: fee without money refused", j3.grant_licence(P, "taxi") == R.NO_MONEY)
	js.set_duty(P, "ems", true)
	js.revoke_licence(P, "ems")
	check("licence: quitting ends the shift and access", not js.is_on_duty(P) and not js.is_staff(P))
	js.grant_licence(P, "ems")
	check("licence: re-applying keeps the career", js.has_licence(P, "ems") and js.rank(P, "ems") == 0)

# ------------------------------------------------------------------ access (replaces is_staff)
func t_access() -> void:
	var js := new_js()
	check("access: citizen is not staff", not js.is_staff(P))
	check("access: citizen lift 0 yes, 1 / -1 no", js.can_lift(P, 0) and not js.can_lift(P, 1) and not js.can_lift(P, -1))
	check("access: citizen public door yes, treatment door no", js.door_allowed(P, 0) and not js.door_allowed(P, 1))
	check("access: citizen garage closed (foot and vehicle)", not js.garage_ok(P, false) and not js.garage_ok(P, true))
	check("access: unknown lift level closed", not js.can_lift(P, 7))
	js.grant_licence(P, "ems")
	check("access: trainee is staff, lifts open", js.is_staff(P) and js.can_lift(P, 1) and js.can_lift(P, -1))
	check("access: trainee treatment + staff doors open, OR / lab closed", js.door_allowed(P, 2) and js.door_allowed(P, 16) and not js.door_allowed(P, 7) and not js.door_allowed(P, 5))
	check("access: trainee garage on foot yes, private car no", js.garage_ok(P, false) and not js.garage_ok(P, true))
	check("access: trainee in the ambulance off duty: garage closed", not js.garage_ok(P, true, "hospital", "ambulance"))
	js.set_duty(P, "ems", true)
	check("access: trainee on duty in the ambulance: garage opens (owner decision)", js.garage_ok(P, true, "hospital", "ambulance"))
	check("access: trainee on duty in a private car: garage still closed", not js.garage_ok(P, true) and not js.garage_ok(P, true, "hospital", "taxi"))
	js.set_duty(P, "ems", false)
	check("access: unknown door id uses the staff zone", js.door_zone(99) == "staff" and js.door_allowed(P, 99))
	js.set_rank(P, "ems", idx(js, "paramedic"))
	check("access: paramedic garage in vehicle yes", js.garage_ok(P, true))
	js.set_rank(P, "ems", idx(js, "doctor"))
	check("access: doctor OR + offices yes, director's office no", js.door_allowed(P, 7) and js.door_allowed(P, 11) and not js.door_allowed(P, 9))
	js.set_rank(P, "ems", idx(js, "chief"))
	check("access: chief director's office yes", js.door_allowed(P, 9))
	check("access: access perms do not need duty", not js.is_on_duty(P) and js.door_allowed(P, 7))

# ------------------------------------------------------------------ duty + pay
func walk(js: JobSystem, seconds: float, start := Vector3.ZERO, move := true) -> void:
	var t := 0.0; var p := start
	while t < seconds:
		if move: p += Vector3(1.0, 0, 0)        # 1 m per tick: always "moving"
		js.tick(P, 0.5, p); t += 0.5

func t_duty_pay() -> void:
	var js := new_js()
	check("duty: needs licence", js.set_duty(P, "ems", true) == R.NO_LICENCE)
	js.grant_licence(P, "ems")
	check("duty: refused away from lockers", js.set_duty(P, "ems", true, Vector3.ZERO) == R.NOT_AT_POINT)
	var got := []
	js.duty_changed.connect(func(_p: String, _j: String, on: bool) -> void: got.append(on))
	check("duty: starts at lockers", js.set_duty(P, "ems", true, DUTY) == R.OK and js.is_on_duty(P, "ems") and got == [true])
	var m0 := js.money(P)
	var sal := int(js.rank_def("ems", 0)["salary"])
	var iv := js.pay_interval("ems")
	walk(js, iv - 1.0)
	check("pay: nothing before the interval", js.money(P) == m0)
	walk(js, 1.5)
	check("pay: salary of the rank after one interval (%d)" % sal, js.money(P) == m0 + sal, "money %d" % js.money(P))
	check("pay: paycheck stat counted", js.stat(P, "ems", "paychecks") == 1)
	var afk := float(js.cfg["defaults"]["afk_limit_s"])
	var before := js.pay_remaining_s(P)
	walk(js, afk + 60.0, Vector3(5, 0, 5), false)
	check("pay: AFK pauses the timer", js.is_pay_paused(P) and absf(js.pay_remaining_s(P) - (before - afk)) < 1.01, "remaining %.1f" % js.pay_remaining_s(P))
	walk(js, 1.0, Vector3(50, 0, 50))
	check("pay: moving resumes the timer", not js.is_pay_paused(P))
	js.notify_activity(P)
	var m1 := js.money(P)
	js.tick(P, 100000.0, Vector3(99, 0, 99))
	check("pay: huge dt (resume from background) is clamped", js.money(P) == m1 and js.pay_remaining_s(P) > iv - 2.0 - afk - 60)
	js.set_duty(P, "ems", false)
	js.set_duty(P, "ems", true)
	check("pay: ending the shift drops the unfinished period", absf(js.pay_remaining_s(P) - iv) < 0.01)
	check("duty: second start = ALREADY", js.set_duty(P, "ems", true) == R.ALREADY)
	js.set_duty(P, "ems", false)
	var m2 := js.money(P)
	walk(js, iv * 2)
	check("pay: no pay off duty", js.money(P) == m2)

# ------------------------------------------------------------------ xp / ranks
func t_xp() -> void:
	var js := new_js()
	check("xp: needs licence", js.add_xp(P, "ems", 10) == R.NO_LICENCE)
	js.grant_licence(P, "ems")
	var ups := []
	js.rank_changed.connect(func(_p: String, _j: String, r: int, o: int) -> void: ups.append([o, r]))
	var need1 := js.xp_for_next("ems", 0)
	js.add_xp(P, "ems", need1 - 1)
	check("xp: below threshold no promotion", js.rank(P, "ems") == 0)
	js.add_xp(P, "ems", 1)
	check("xp: auto promotion to paramedic", js.rank(P, "ems") == idx(js, "paramedic") and ups.size() == 1)
	js.add_xp(P, "ems", 1000000)
	var top_auto := 0
	for i in js.rank_count("ems"): if js.rank_def("ems", i)["auto"]: top_auto = i
	check("xp: huge xp climbs every automatic rank, stops before appointed ones (%s)" % js.rank_def("ems", top_auto)["id"], js.rank(P, "ems") == top_auto)
	check("xp: one rank_changed signal per add_xp", ups.size() == 2)
	check("xp: negative refused", js.add_xp(P, "ems", -5) == R.BAD_VALUE)
	check("rank: appoint leader", js.set_rank(P, "ems", idx(js, "leader")) == R.OK and js.rank_name("ems", js.rank(P, "ems"), true) == "مديرة المستشفى")
	check("rank: out of range refused", js.set_rank(P, "ems", 99) == R.BAD_VALUE)
	check("rank: leader may fire", js.has_perm(P, "fire"))

# ------------------------------------------------------------------ vehicles + uniform
func t_vehicle() -> void:
	var js := new_js()
	check("vehicle: citizen no ambulance", js.can_use_vehicle(P, "ambulance") == R.NO_LICENCE)
	js.grant_licence(P, "ems")
	check("vehicle: trainee off duty refused", js.can_use_vehicle(P, "ambulance") == R.NOT_ON_DUTY)
	js.set_duty(P, "ems", true)
	check("vehicle: trainee on duty may drive the ambulance (owner decision)", js.can_use_vehicle(P, "ambulance") == R.OK)
	js.set_duty(P, "ems", false)
	var strict := base_cfg(); (strict["jobs"]["ems"] as Dictionary).erase("owner_overrides"); strict["jobs"]["ems"]["vehicles"]["ambulance"]["min_rank"] = "paramedic"
	var js2 := new_js(strict); js2.grant_licence(P, "ems"); js2.set_duty(P, "ems", true)
	check("vehicle: min_rank still enforced when data asks for paramedic", js2.can_use_vehicle(P, "ambulance") == R.RANK_TOO_LOW)
	js.set_rank(P, "ems", idx(js, "paramedic"))
	check("vehicle: paramedic off duty refused", js.can_use_vehicle(P, "ambulance") == R.NOT_ON_DUTY)
	check("uniform: none off duty", js.uniform(P).is_empty())
	js.set_duty(P, "ems", true)
	check("vehicle: paramedic on duty OK", js.can_use_vehicle(P, "ambulance") == R.OK)
	var u := js.uniform(P)
	check("uniform: rank uniform on duty", u.get("rank", -1) == idx(js, "paramedic") and u["color"] is Color)

func t_authority() -> void:
	var js := new_js()
	js.local_authority = false
	var intents := []
	js.intent.connect(func(_p: String, a: String, _args: Dictionary) -> void: intents.append(a))
	check("online mirror: grant becomes an intent, no local change", js.grant_licence(P, "ems") == R.NOT_AUTHORITY and not js.has_licence(P, "ems") and intents == ["grant_licence"])
	js.load_player(P, {"money": 10, "licences": {"ems": {}}, "careers": {"ems": {"rank_id": "nurse", "xp": 500}}})
	check("online mirror: server snapshot applied", js.has_licence(P, "ems") and js.rank(P, "ems") == idx(js, "nurse") and js.money(P) == 10)
	check("online mirror: credit refused locally", js.credit(P, 5, "x") == R.NOT_AUTHORITY and js.money(P) == 10)

# ------------------------------------------------------------------ save
func t_save() -> void:
	var dir := tmp_dir.path_join("saves")
	var st := SaveStore.new(SaveStore.LocalJsonBackend.new(dir))
	var js := new_js()
	js.grant_licence(P, "ems"); js.set_rank(P, "ems", idx(js, "nurse")); js.add_xp(P, "ems", 42); js.credit(P, 1234, "t")
	js.set_duty(P, "ems", true)
	var res := {}
	st.save_profile(P, js.save_dict(P), func(ok: bool) -> void: res["ok"] = ok)
	check("save: local write ok", res.get("ok", false))
	var raw := FileAccess.get_file_as_string(SaveStore.LocalJsonBackend.new(dir).path_for(P))
	check("save: rank stored by id", raw.contains("\"rank_id\": \"nurse\""))
	check("save: duty is not saved (sessions start off duty)", not raw.contains("duty"))
	var js2 := new_js(); js2.load_player(P, st.load_now(P)["data"])
	check("save: round trip (money, rank, xp, licence)", js2.money(P) == js.money(P) and js2.rank(P, "ems") == idx(js2, "nurse") and js2.xp(P, "ems") == 42 and not js2.is_on_duty(P))
	var evil := js.save_dict(P)
	evil["password"] = "x"; evil["Auth_Token"] = "y"; evil["profile"] = {"email": "a@b.c", "nick": "ok", "list": [{"refresh_token": "z"}]}
	evil["node"] = Node.new()
	st.save_profile(P, evil)
	var raw2 := FileAccess.get_file_as_string(SaveStore.LocalJsonBackend.new(dir).path_for(P))
	check("save: secrets never written (password/token/email, nested)", not raw2.contains("password") and not raw2.to_lower().contains("token") and not raw2.contains("a@b.c") and raw2.contains("nick"))
	check("save: non-JSON values dropped and reported", not raw2.contains("Object") and st.last_dropped.size() == 5, str(st.last_dropped))
	(evil["node"] as Node).free()
	var main_path := SaveStore.LocalJsonBackend.new(dir).path_for(P)
	var f := FileAccess.open(main_path, FileAccess.WRITE); f.store_string("{broken"); f.close()
	var r1 := st.load_now(P)
	check("save: corrupt file falls back to .bak", r1["ok"] and int(r1["data"].get("money", -1)) == js.money(P))
	f = FileAccess.open(main_path + ".bak", FileAccess.WRITE); f.store_string("nope"); f.close()
	check("save: both corrupt -> ok=false, fresh start", not st.load_now(P)["ok"])
	check("save: missing profile -> ok with empty data", st.load_now("nobody")["ok"] and st.load_now("nobody")["data"].is_empty())
	var k := SaveStore.LocalJsonBackend.file_key("../../etc/x")
	check("save: player id cannot escape the save folder", not k.contains("/") and not k.contains(".."))
	var v0 := SaveStore.migrate({"v": 1, "job_id": "hospital", "rank": 3, "xp": 900, "on_duty": true, "money": 50})
	var j0 := new_js(); j0.load_player(P, v0)
	check("save: draft save (hospital level 3) -> ems doctor via legacy_level", j0.has_licence(P, "ems") and j0.rank(P, "ems") == idx(j0, "doctor") and j0.xp(P, "ems") == 900, "rank %d" % j0.rank(P, "ems"))
	var j1 := new_js(); j1.load_player(P, {"licences": {"ems": {}}, "careers": {"ems": {"rank": 4, "xp": 1}}})
	check("save: old numeric level 4 -> chief", j1.rank(P, "ems") == idx(j1, "chief"))
	var j4 := new_js(); j4.load_player(P, {"licences": {"ems": {}}, "careers": {"ems": {"rank_id": "removed_rank", "xp": 1}}, "money": -50})
	check("save: unknown rank id -> lowest rank, negative money clamped", j4.rank(P, "ems") == 0 and j4.money(P) == 0)
	var j5 := new_js(); j5.load_player(P, {"future_field": {"a": 1}})
	check("save: unknown keys from newer versions are kept", j5.save_dict(P).has("future_field"))
	var dirty := SaveStore.new(SaveStore.LocalJsonBackend.new(dir), func(pid: String) -> Dictionary: return js.save_dict(pid))
	dirty.autosave_s = 1.0; dirty.mark_dirty(P); dirty.tick(0.5)
	check("save: autosave waits for the interval", dirty.is_dirty(P))
	dirty.tick(0.6)
	check("save: autosave writes dirty profiles", not dirty.is_dirty(P))
	var on := SaveStore.new(SaveStore.OnlineBackendStub.new())
	check("save: online stub is authoritative (client sends intents)", on.is_authoritative() and not on.load_now(P)["ok"])

# ------------------------------------------------------------------ EMS
func ems_setup(seed_v := 7) -> Array:
	var js := new_js()
	js.grant_licence(P, "ems"); js.set_rank(P, "ems", idx(js, "paramedic")); js.set_duty(P, "ems", true)
	var e := EmsJob.new(js, ems_cfg(), seed_v)
	return [js, e]

func ctx(pos: Vector3, in_v := false, vpos := Vector3.ZERO, has_v := true, spd := 0.0) -> EmsJob.Ctx:
	return EmsJob.Ctx.new(pos, in_v, vpos, has_v, spd)

func run_until(e: EmsJob, c: EmsJob.Ctx, state: int, max_s := 400.0) -> bool:
	var t := 0.0
	while t < max_s:
		e.tick(P, 0.5, c); t += 0.5
		if e.state(P) == state: return true
	return false

func t_ems_flow() -> void:
	var a := ems_setup(); var js: JobSystem = a[0]; var e: EmsJob = a[1]
	check("ems: take ambulance away from MMU refused", e.take_ambulance(P, Vector3.ZERO) == EmsJob.R.NOT_AT_POINT)
	check("ems: take ambulance from the floor above refused", e.take_ambulance(P, MMU + Vector3(0, 4.6, 0)) == EmsJob.R.NOT_AT_POINT)
	check("ems: no call without the ambulance", not run_until(e, ctx(MMU, false, MMU, false), EmsJob.S.OFFERED, 300))
	var amb := []
	e.ambulance_changed.connect(func(_p: String, t: bool) -> void: amb.append(t))
	check("ems: take ambulance at MMU", e.take_ambulance(P, MMU) == EmsJob.R.OK and e.has_ambulance(P) and amb == [true])
	check("ems: context offers nothing while waiting at MMU", e.context_action(P, ctx(MMU, true, MMU)) == "")
	var offered := []
	e.call_offered.connect(func(_p: String, c: Dictionary) -> void: offered.append(c))
	check("ems: call offered after the first delay", run_until(e, ctx(MMU, true, MMU), EmsJob.S.OFFERED, 60) and offered.size() == 1)
	var call := e.current_call(P)
	var d := Vector2(call["pos"].x - MMU.x, call["pos"].z - MMU.z).length()
	check("ems: incident inside spawn distance (%.0f m)" % d, d >= 150.0 and d <= 550.0)
	check("ems: accept", e.accept_call(P) == EmsJob.R.OK and e.state(P) == EmsJob.S.EN_ROUTE)
	var pp: Vector3 = call["pos"]
	check("ems: treat from inside the vehicle refused", e.start_treatment(P, ctx(pp, true, pp)) == EmsJob.R.IN_VEHICLE)
	check("ems: treat from 10 m refused", e.start_treatment(P, ctx(pp + Vector3(10, 0, 0), false, pp)) == EmsJob.R.TOO_FAR)
	check("ems: context says treat next to the patient", e.context_action(P, ctx(pp + Vector3(1, 0, 0), false, pp + Vector3(5, 0, 0))) == "treat")
	check("ems: treatment starts on foot next to patient", e.start_treatment(P, ctx(pp + Vector3(1, 0, 0), false, pp)) == EmsJob.R.OK)
	var steps: Array = call["steps"]; var opts: Array = call["options"]
	check("ems: options = steps + 1..2 decoys", opts.size() >= steps.size() + 1 and opts.size() <= steps.size() + 2)
	var wrong := ""
	for o in opts: if not o in steps: wrong = o
	check("ems: wrong step penalised", e.press_step(P, wrong) == EmsJob.Step.WRONG and int(call["wrong"]) == 1)
	check("ems: step not offered is invalid", e.press_step(P, "nonexistent") == EmsJob.Step.INVALID)
	check("ems: cancel keeps progress", e.cancel_treatment(P) == EmsJob.R.OK and e.state(P) == EmsJob.S.EN_ROUTE and int(call["wrong"]) == 1)
	e.start_treatment(P, ctx(pp, false, pp))
	check("ems: options stay the same after restart", call["options"] == opts)
	var last := -1
	for s in steps: last = e.press_step(P, s)
	check("ems: right order -> patient stable", last == EmsJob.Step.DONE and e.state(P) == EmsJob.S.STABLE)
	check("ems: load with ambulance 30 m away refused", e.load_patient(P, ctx(pp, false, pp + Vector3(30, 0, 0))) == EmsJob.R.TOO_FAR)
	check("ems: load while seated refused", e.load_patient(P, ctx(pp, true, pp)) == EmsJob.R.IN_VEHICLE)
	check("ems: load with ambulance alongside", e.load_patient(P, ctx(pp, false, pp + Vector3(4, 0, 0))) == EmsJob.R.OK and e.state(P) == EmsJob.S.TRANSPORT)
	check("ems: deliver far from ER refused", e.deliver(P, ctx(pp, true, pp)) == EmsJob.R.NOT_AT_POINT)
	var near_er := ER + Vector3(0, -0.8, 7.0)
	check("ems: deliver while moving refused", e.deliver(P, ctx(near_er, true, near_er, true, 6.0)) == EmsJob.R.TOO_FAST)
	var m0 := js.money(P); var x0 := js.xp(P, "ems")
	var expect := e.reward_for(call)
	var fin := []
	e.call_finished.connect(func(_p: String, o: String, rw: Dictionary) -> void: fin.append([o, rw]))
	check("ems: deliver stopped at the ER doorway", e.deliver(P, ctx(near_er, true, near_er, true, 0.5)) == EmsJob.R.OK)
	check("ems: outcome delivered", fin.size() == 1 and fin[0][0] == "delivered")
	check("ems: pay credited (%d دج incl. speed bonus, -20%% for 1 wrong step)" % int(expect["pay"]), js.money(P) == m0 + int(expect["pay"]) and int(expect["pay"]) > 0)
	check("ems: xp credited (+%d)" % int(expect["xp"]), js.xp(P, "ems") == x0 + int(expect["xp"]))
	check("ems: calls stat counted", js.stat(P, "ems", "calls") == 1)
	check("ems: back to NONE with cooldown, ambulance kept", e.state(P) == EmsJob.S.NONE and e.has_ambulance(P) and e.session(P).cooldown > 0)
	var spawn := Vector3(23.8, 4.55, -154.2)
	check("ems: return ambulance far from garage refused", e.return_ambulance(P, ctx(ER, false, ER)) == EmsJob.R.NOT_AT_POINT)
	check("ems: return ambulance in the garage", e.return_ambulance(P, ctx(spawn + Vector3(2, 0, 0), false, spawn)) == EmsJob.R.OK and not e.has_ambulance(P))

func offer_now(e: EmsJob) -> Dictionary:
	e.debug_offer(P, 0, 1, MMU)
	return e.current_call(P)

func t_ems_edges() -> void:
	var a := ems_setup(); var js: JobSystem = a[0]; var e: EmsJob = a[1]
	e.take_ambulance(P, MMU)
	var outs := []
	e.call_finished.connect(func(_p: String, o: String, _r: Dictionary) -> void: outs.append(o))
	offer_now(e)
	run_until(e, ctx(MMU, true, MMU), EmsJob.S.NONE, 40)
	check("ems edge: unanswered offer expires", outs.back() == "offer_expired")
	offer_now(e); e.decline_call(P)
	check("ems edge: decline", outs.back() == "declined" and e.state(P) == EmsJob.S.NONE)
	var m0 := js.money(P)
	offer_now(e); e.accept_call(P)
	run_until(e, ctx(MMU, true, MMU), EmsJob.S.NONE, 500)
	check("ems edge: time runs out before loading -> failed, no pay", outs.back() == "failed_timeout" and js.money(P) == m0)
	var c := offer_now(e); e.accept_call(P)
	var pp: Vector3 = c["pos"]
	e.start_treatment(P, ctx(pp, false, pp))
	for s in c["steps"]: e.press_step(P, s)
	e.load_patient(P, ctx(pp, false, pp))
	for i in 900: e.tick(P, 0.5, ctx(pp, true, pp))
	check("ems edge: time runs out during transport -> still TRANSPORT, late", e.state(P) == EmsJob.S.TRANSPORT and c["late"])
	var exp_late := e.reward_for(c)
	var on_time := c.duplicate(); on_time["late"] = false; on_time["time_left"] = 0.0
	e.deliver(P, ctx(ER, true, ER))
	check("ems edge: late delivery pays late_pay_mult, no bonus", outs.back() == "late_delivered" and js.money(P) == m0 + int(exp_late["pay"]) and int(exp_late["pay"]) == int(round(int(c["pay"]) * 0.5)))
	offer_now(e); e.accept_call(P)
	js.set_duty(P, "ems", false)
	check("ems edge: going off duty abandons the call and returns the ambulance", outs.back() == "abandoned_off_duty" and e.state(P) == EmsJob.S.NONE and not e.has_ambulance(P))
	js.set_duty(P, "ems", true)
	e.take_ambulance(P, MMU); offer_now(e); e.accept_call(P)
	e.ambulance_lost(P)
	check("ems edge: ambulance destroyed abandons the call", outs.back() == "abandoned_vehicle" and not e.has_ambulance(P))
	e.take_ambulance(P, MMU)
	js.set_rank(P, "ems", 0)
	check("ems edge: demotion to trainee keeps the ambulance (owner decision)", e.has_ambulance(P))
	js.revoke_licence(P, "ems")
	check("ems edge: losing the licence drops the ambulance", not e.has_ambulance(P))
	check("ems edge: without licence the ambulance is refused", e.take_ambulance(P, MMU) == EmsJob.R.NOT_ALLOWED)
	js.grant_licence(P, "ems"); js.set_duty(P, "ems", true)
	check("ems edge: trainee on duty takes the ambulance at the MMU", e.take_ambulance(P, MMU) == EmsJob.R.OK and e.has_ambulance(P))
	js.set_duty(P, "ems", false)
	check("ems edge: illegal transition refused (NONE -> TRANSPORT)", not e._go(P, EmsJob.S.TRANSPORT) and e.state(P) == EmsJob.S.NONE)
	check("ems edge: accept with no offer", e.accept_call(P) == EmsJob.R.WRONG_STATE)
	check("ems edge: press step outside treatment", e.press_step(P, "check") == EmsJob.Step.INVALID)
	check("ems edge: transition table covers every state", EmsJob.TRANSITIONS.size() == EmsJob.S.size())

func t_reward() -> void:
	var e: EmsJob = ems_setup()[1]
	var base := {"pay": 1000, "xp": 30, "wrong": 0, "late": false, "time_left": 420.0, "time_total": 420.0}
	check("reward: instant perfect = pay x (1 + speed_bonus_max)", e.reward_for(base)["pay"] == 1500)
	var half := base.duplicate(); half["time_left"] = 210.0
	check("reward: half time left = half bonus", e.reward_for(half)["pay"] == 1250)
	var bad := base.duplicate(); bad["wrong"] = 50; bad["time_left"] = 0.0
	check("reward: many wrong steps floored at min_reward_mult", e.reward_for(bad)["pay"] == 200)
	check("reward: xp not reduced by wrong steps (xp_uses_penalty=false)", e.reward_for(bad)["xp"] == 30)

func t_multi_player() -> void:
	var js := new_js()
	js.add_player("p2")
	js.grant_licence(P, "ems"); js.set_rank(P, "ems", idx(js, "paramedic")); js.set_duty(P, "ems", true)
	var e := EmsJob.new(js, ems_cfg(), 3)
	e.take_ambulance(P, MMU); e.debug_offer(P, 0, 0, MMU)
	check("multi: second player unaffected", not js.has_licence("p2", "ems") and e.state("p2") == EmsJob.S.NONE and not e.has_ambulance("p2"))
	check("multi: p2 cannot take the ambulance", e.take_ambulance("p2", MMU) == EmsJob.R.NOT_ALLOWED)

# ------------------------------------------------------------------ bridge + HUD with a mock main.gd
class DrawProbe extends Control:
	var bridge
	var draws := 0
	func _process(_dt: float) -> void: queue_redraw()      # main.gd does ui.queue_redraw() every frame
	func _draw() -> void:
		if bridge: bridge.draw(self); draws += 1

func t_bridge() -> void:
	var ground := StaticBody3D.new(); ground.name = "Ground_test"
	var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(3000, 1, 3000); cs.shape = bx; ground.add_child(cs)
	ground.position = Vector3(0, 1.5, 0); add_child(ground)
	var main := Node3D.new(); main.set_script(load("res://tests/mock_main.gd")); add_child(main)
	var br: Bridge = Bridge.new()
	br.setup(main, "res://jobs/data", tmp_dir.path_join("bridge_saves"), 11)
	main.add_child(br)
	var layer := CanvasLayer.new(); add_child(layer)
	var probe := DrawProbe.new(); probe.bridge = br; probe.size = Vector2(1280, 720); layer.add_child(probe)
	await get_tree().physics_frame; await get_tree().physics_frame
	check("bridge: fresh player is not staff", not br.is_staff() and not br.can_lift(-1) and not br.garage_ok())
	main.player.global_position = LICENCE
	await get_tree().process_frame
	check("bridge: reception context = menu", br.context_code() == "menu" and br.context_label() == "مكتب الاستقبال")
	br.context_do()
	check("bridge: menu opens with apply item", br.menu_open and br.menu_items()[0][1] == "apply")
	br.menu_do("apply")
	check("bridge: applied -> staff (replaces is_staff)", br.is_staff() and br.can_lift(-1) and br.door_allowed(2) and not br.door_allowed(7))
	main.player.global_position = DUTY
	await get_tree().process_frame
	check("bridge: lockers context = duty_on", br.context_code() == "duty_on")
	br.context_do()
	check("bridge: on duty", br.jobs.is_on_duty(br.PID))
	main.player.global_position = MMU
	await get_tree().process_frame
	check("bridge: MMU context = take_ambulance", br.context_code() == "take_ambulance")
	br.context_do()
	check("bridge: ambulance spawned, civilian car door kept", is_instance_valid(br.ambulance) and main.get_node_or_null("Ambulance") != null and main.car_door == br.civ_door)
	main.player.global_position = br.ambulance.global_position + Vector3(2, 0, 0)
	await get_tree().process_frame
	check("bridge: main.car switches to the nearby ambulance", main.car == br.ambulance)
	check("bridge: ambulance is the marked placeholder (Logan + livery from ems_config)", br.ambulance.get_node_or_null("Ambulance_PLACEHOLDER_Logan") != null and br.ambulance.get_node_or_null("LightBar") != null)
	check("bridge: trainee on foot: garage open, private-car rule untouched", br.garage_ok())
	main.in_car = true
	check("bridge: trainee driving the ambulance: garage opens", br.garage_ok())
	main.car = br.civ_car
	check("bridge: trainee driving the private car: garage closed", not br.garage_ok())
	main.car = br.ambulance; main.in_car = false
	main.model.busy = true
	check("bridge: seated -> no job context (stand-up button keeps the slot)", br.context_code() == "")
	main.model.busy = false
	br.jobs.set_rank(br.PID, "ems", br.jobs.rank_index("ems", "paramedic"))
	br.ems.debug_offer(br.PID, 2, 1, MMU)
	for i in 3: await get_tree().process_frame
	check("bridge: offer card drawn with accept button", probe.draws > 0 and br.hud._rects.has("accept"))
	if not br.hud._rects.has("accept"): return
	br.hud.press_at((br.hud._rects["accept"] as Rect2).get_center())
	for i in 3: await get_tree().physics_frame
	await get_tree().process_frame
	check("bridge: accepted via HUD -> downed NPC placeholder spawned", br.ems.state(br.PID) == EmsJob.S.EN_ROUTE and br.incident_view != null)
	check("bridge: patient snapped to the ground (y=2)", br.incident_view != null and absf(br.incident_view.global_position.y - 2.0) < 0.05 and br.ems.current_call(br.PID)["y_known"])
	check("bridge: markers include patient", br.markers().any(func(m: Dictionary) -> bool: return m["kind"] == "patient"))
	main.player.global_position = br.ems.current_call(br.PID)["pos"]
	await get_tree().process_frame
	check("bridge: context = treat at the patient", br.context_code() == "treat")
	br.context_do()
	for i in 2: await get_tree().process_frame
	var c: Dictionary = br.ems.current_call(br.PID)
	var first: String = c["steps"][0]
	check("bridge: treatment buttons drawn", br.hud._rects.has("step:" + first))
	br.hud.press_at((br.hud._rects["step:" + first] as Rect2).get_center())
	br.hud.tick(2.0, br.ctx())
	check("bridge: holding a step button completes it", int(c["done"]) == 1)
	main.player.global_position = DUTY
	await get_tree().process_frame
	br.context_do()     # duty_off
	for i in 2: await get_tree().process_frame
	check("bridge: off duty -> call abandoned, ambulance removed, car restored", br.ems.state(br.PID) == EmsJob.S.NONE and br.ambulance == null and main.car == br.civ_car and br.incident_view == null)
	br.on_app_paused()
	var path := SaveStore.LocalJsonBackend.new(tmp_dir.path_join("bridge_saves")).path_for(br.PID)
	var raw := FileAccess.get_file_as_string(path)
	check("bridge: profile saved on pause with licence and rank id", raw.contains("\"ems\"") and raw.contains("paramedic"))
	var br2: Bridge = Bridge.new()
	br2.setup(main, "res://jobs/data", tmp_dir.path_join("bridge_saves"), 1)
	check("bridge: reload restores the career, off duty", br2.jobs.rank(br2.PID, "ems") == br2.jobs.rank_index("ems", "paramedic") and not br2.jobs.is_on_duty(br2.PID))
	br2.free()
	await t_uniform(main, br)
	await t_ui_kit(main, br)
	probe.queue_free(); main.queue_free(); ground.queue_free()
	await get_tree().process_frame

# uniform swap through main.gd set_model([glb, lib]) (CharacterRig signature), deferred while driving
func t_uniform(main: Node3D, br: Bridge) -> void:
	var u_path := "res://fonts/IBMPlexSansArabic-Bold.ttf"       # any existing resource stands in for a uniform glb
	var rk := maxi(0, br.jobs.rank(br.PID, "ems"))
	if not br.jobs.has_licence(br.PID, "ems"): br.jobs.grant_licence(br.PID, "ems")
	rk = maxi(0, br.jobs.rank(br.PID, "ems"))
	br.jobs.rank_def("ems", rk)["uniform"] = {"color": [1, 1, 1], "model": u_path}
	main.jobs_bridge = br
	main.set_model_calls.clear()
	main.in_car = true
	br.jobs.set_duty(br.PID, "ems", true, null)
	check("uniform: swap waits while driving", main.set_model_calls.is_empty())
	main.in_car = false
	await get_tree().process_frame
	check("uniform: on duty -> set_model([uniform, own anim lib])", main.set_model_calls.size() == 1 and main.set_model_calls[0] == [u_path, "res://lib_m.res"])
	main.set_model(main.CHARS[1])                                   # character button while on duty
	check("uniform: character button -> new own model, uniform put back on", main.set_model_calls.back() == [u_path, "res://lib_f.res"])
	br.jobs.set_duty(br.PID, "ems", false, null)
	check("uniform: off duty -> back to the player's own CHARS entry", main.set_model_calls.back() == main.CHARS[1])
	br.jobs.rank_def("ems", rk)["uniform"] = {"color": [1, 1, 1], "model": ""}
	main.jobs_bridge = null
	await get_tree().process_frame

# real agents/ui kit (copied into res://ui/): licence office screen driven by the bridge, one toast system
func t_ui_kit(main: Node3D, br: Bridge) -> void:
	var UiKit = load("res://ui/ui_kit.gd")
	var LicenceOfficeUI = load("res://ui/licence_office_ui.gd")
	get_tree().root.size = Vector2i(1280, 720)
	var kit = UiKit.new()
	var layer := CanvasLayer.new(); layer.layer = 5; add_child(layer)
	var host = kit.make_host(); layer.add_child(host)
	main.ui_host = host
	br.set_toast_sink(func(t: String, k: StringName) -> void: host.toast(t, k))
	br.hud.toasts.clear()
	br.jobs.revoke_licence(br.PID, "ems")
	main.player.global_position = LICENCE
	await get_tree().process_frame
	br.context_do()
	check("ui kit: reception opens open_licence_office() instead of the built-in menu", main.licence_opened == 1 and not br.menu_open)
	var scr = LicenceOfficeUI.new(kit, host)
	scr.set_jobs(br.licence_office_jobs())
	scr.licence_requested.connect(func(job_id: String) -> void:
		var err := br.request_licence(job_id)
		if err == "": scr.set_jobs(br.licence_office_jobs())
		else: scr.fail(err))
	host.open(scr)
	await get_tree().process_frame
	check("ui kit: screen shows EMS as eligible", scr.state() == LicenceOfficeUI.State.ELIGIBLE and scr.current()["id"] == "ems")
	scr._on_action()
	await get_tree().process_frame
	check("ui kit: licence granted through the screen -> OFF_DUTY", br.jobs.has_licence(br.PID, "ems") and scr.state() == LicenceOfficeUI.State.OFF_DUTY)
	check("ui kit: duty is at the lockers (duty_here false)", scr.current()["duty_here"] == false)
	check("ui kit: toast went to the UI kit, not the built-in HUD", host.toast_visible() != "" and br.hud.toasts.is_empty())
	main.player.global_position = Vector3.ZERO
	check("ui kit: request away from the desk returns the Arabic reason", br.request_duty("ems", true) != "")
	host.close_all()
	main.ui_host = null
	layer.queue_free()
	await get_tree().process_frame
