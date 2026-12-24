# job_system.gd - Madinati3D jobs core (Godot 4.8, typed GDScript). Pure logic: no nodes, no UI, no main.gd access.
# Implements: agents/jobs/DESIGN.md sections 3.1-3.5 (ranks, pay, duty, uniform, permissions) and
#             agents/design/CITY_PLAN.md section 2.2 (work licence per job office).
# All numbers come from res://jobs/data/jobs_config.json. Positions are Godot world coordinates.
#
# Multiplayer-ready: every call takes a player id (pid). Single-player uses "local".
# Online later the server owns this state; the client keeps a mirror with load_player(pid, server_dict)
# and sets local_authority = false so mutators refuse to change state locally (they emit `intent` instead).
#
# Usage: const JobSystem := preload("res://jobs/job_system.gd"); var js := JobSystem.new(JobSystem.load_json("res://jobs/data/jobs_config.json"))
extends RefCounted

signal licence_changed(pid: String, job_id: String, has_licence: bool)
signal duty_changed(pid: String, job_id: String, on_duty: bool)
signal money_changed(pid: String, money: int, delta: int, reason: String)
signal xp_changed(pid: String, job_id: String, xp: int, delta: int)
signal rank_changed(pid: String, job_id: String, rank: int, old_rank: int)
signal paycheck(pid: String, job_id: String, amount: int)
signal pay_paused(pid: String, paused: bool)
signal intent(pid: String, action: String, args: Dictionary)   # local_authority == false: send this to the server

enum Result { OK, NO_SUCH_JOB, NO_SUCH_PLAYER, NO_LICENCE, ALREADY, EXCLUSIVE_CONFLICT, NOT_AT_POINT, NO_MONEY,
	NOT_ON_DUTY, RANK_TOO_LOW, NOT_AUTHORITY, BAD_VALUE }

const SAVE_VERSION := 2
const LOCAL := "local"

class PlayerRec:
	var money: int = 0
	var female: bool = false
	var licences: Dictionary = {}       # job_id -> {"since": int unix time}
	var careers: Dictionary = {}        # job_id -> {"rank": int, "xp": int, "stats": Dictionary}  (kept after quitting)
	var duty_job: String = ""           # "" = off duty. Never saved: sessions always start off duty
	var duty_active_s: float = 0.0      # active seconds inside the current pay period
	var idle_s: float = 0.0             # seconds since the last movement or task
	var anchor: Vector3 = Vector3.ZERO  # AFK detection: position where the last movement was registered
	var has_anchor: bool = false
	var paused: bool = false            # pay timer paused (AFK)
	var extra: Dictionary = {}          # unknown save keys, kept so newer saves are not destroyed by older code

var cfg: Dictionary = {}
var local_authority: bool = true
var _players: Dictionary = {}           # pid -> PlayerRec

func _init(config: Dictionary = {}) -> void:
	if not config.is_empty(): setup(config)

# ------------------------------------------------------------------ config
static func load_json(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		push_error("job_system: config missing: " + path); return {}
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not (v is Dictionary):
		push_error("job_system: config is not a JSON object: " + path); return {}
	return v

func setup(config: Dictionary) -> void:
	cfg = apply_owner_overrides(config)
	for e in validate_config(cfg): push_warning("job_system config: " + e)

# jobs.<id>.owner_overrides = owner decisions that win over factions.json / economy.json (applied after the merge,
# so copying a newer agents/world/factions.json over res://jobs/data/ never undoes them). Shape:
#   {"perms": {perm: rank_ref}, "vehicles": {vehicle_id: {"min_rank": rank_ref, "duty": bool}}}
# Idempotent: setup() and merge_external() both call it.
static func apply_owner_overrides(c: Dictionary) -> Dictionary:
	var out := c
	for jid: String in c.get("jobs", {}):
		var j: Dictionary = c["jobs"][jid]
		var ov: Variant = j.get("owner_overrides", null)
		if not (ov is Dictionary): continue
		if out == c: out = c.duplicate(true); j = out["jobs"][jid]
		var perms: Dictionary = j.get("perms", {})
		for p: String in (ov as Dictionary).get("perms", {}): perms[p] = ov["perms"][p]
		j["perms"] = perms
		var veh: Dictionary = j.get("vehicles", {})
		for v: String in (ov as Dictionary).get("vehicles", {}):
			if not veh.has(v): veh[v] = {}
			(veh[v] as Dictionary).merge(ov["vehicles"][v], true)
		j["vehicles"] = veh
	return out

# returns a list of problems (empty = fine). Tests assert it is empty for the shipped config.
static func validate_config(c: Dictionary) -> Array[String]:
	var errs: Array[String] = []
	if not c.has("jobs") or not (c["jobs"] is Dictionary): errs.append("missing jobs{}"); return errs
	for jid: String in c["jobs"]:
		var j: Dictionary = c["jobs"][jid]
		var ranks: Array = j.get("ranks", [])
		if ranks.is_empty(): errs.append(jid + ": no ranks")
		var last := -1
		for i in ranks.size():
			var r: Dictionary = ranks[i]
			for k in ["id", "name_ar", "salary", "xp"]:
				if not r.has(k): errs.append("%s rank %d: missing %s" % [jid, i, k])
			var x := int(r.get("xp", 0))
			if i == 0 and x != 0: errs.append(jid + ": first rank must need 0 xp")
			if x >= 0 and x <= last and i > 0: errs.append("%s rank %d: xp must increase" % [jid, i])
			if x >= 0: last = x
		for p: String in j.get("perms", {}):
			if resolve_rank_ref(j, j["perms"][p]) < 0: errs.append("%s perm %s: unknown rank %s" % [jid, p, str(j["perms"][p])])
		for v: String in j.get("vehicles", {}):
			if resolve_rank_ref(j, j["vehicles"][v].get("min_rank", 0)) < 0: errs.append("%s vehicle %s: unknown rank" % [jid, v])
		for p: String in j.get("duty_perms", []):
			if not j.get("perms", {}).has(p): errs.append("%s duty perm %s not in perms" % [jid, p])
		var acc: Dictionary = j.get("access", {})
		for z: String in acc.get("zone_perm", {}):
			var perm: String = acc["zone_perm"][z]
			if perm != "" and not j.get("perms", {}).has(perm): errs.append("%s zone %s -> unknown perm %s" % [jid, z, perm])
		for d: String in acc.get("door_zone", {}):
			if not acc.get("zone_perm", {}).has(acc["door_zone"][d]): errs.append("%s door %s -> unknown zone" % [jid, d])
		for gv: String in acc.get("garage_vehicle_perm", {}):
			if not j.get("perms", {}).has(String(acc["garage_vehicle_perm"][gv])): errs.append("%s garage vehicle %s -> unknown perm" % [jid, gv])
		var ov: Variant = j.get("owner_overrides", {})
		if ov is Dictionary:
			for p: String in (ov as Dictionary).get("perms", {}):
				if resolve_rank_ref(j, ov["perms"][p]) < 0: errs.append("%s owner override perm %s: unknown rank" % [jid, p])
			for v: String in (ov as Dictionary).get("vehicles", {}):
				if ov["vehicles"][v].has("min_rank") and resolve_rank_ref(j, ov["vehicles"][v]["min_rank"]) < 0: errs.append("%s owner override vehicle %s: unknown rank" % [jid, v])
	for s: String in c.get("sites", {}):
		if not c["jobs"].has(c["sites"][s].get("job", "")): errs.append("site %s -> unknown job" % s)
	return errs

# A rank reference is a rank id ("paramedic"), "@top" (last rank) or an int index. Returns -1 if unknown,
# so a permission whose rank vanished after a data change is denied, never granted to everyone.
static func resolve_rank_ref(job: Dictionary, ref: Variant) -> int:
	var ranks: Array = job.get("ranks", [])
	if ref is String:
		if ref == "@top": return ranks.size() - 1
		for i in ranks.size():
			if String(ranks[i].get("id", "")) == ref: return i
		return -1
	if ref is int or ref is float:
		var i := int(ref)
		return i if i >= 0 and i < ranks.size() else -1
	return -1

func rank_index(job_id: String, rank_id: String) -> int:
	return resolve_rank_ref(job_def(job_id), rank_id)

# Overrides the fallback data with the owner's data files when they exist (both arguments may be {}):
#  factions.json (agents/world, final): factions[].id == job.faction_id ->
#     ranks: order, id, title_ar_m / title_ar_f, appointed, legacy_level. The NUMBER of ranks comes from here.
#     permission table: each rank's "perms" lists the perms that rank FIRST unlocks -> perm = that rank id.
#        Perms not listed there (staff, hire, promote, fire) keep the jobs_config value.
#     vehicles[].min_rank_id -> vehicles.<id>.min_rank / duty (only for vehicles this job already defines).
#     xp, salary and uniform are kept from jobs_config by rank id (factions.json has hints only).
#  economy.json (agents/economy, schema not final): salary by rank id at economy.salaries.<job|faction>.<rank_id>
#     or economy.jobs.<job|faction>.ranks[i].salary; optional economy.jobs.<job>.pay_interval_s.
static func merge_external(c: Dictionary, factions: Dictionary, economy: Dictionary) -> Dictionary:
	var out := c.duplicate(true)
	for jid: String in out.get("jobs", {}):
		var j: Dictionary = out["jobs"][jid]
		var fid := String(j.get("faction_id", jid))
		var old_ranks: Array = j.get("ranks", [])
		for f: Variant in factions.get("factions", []):
			if not (f is Dictionary) or String(f.get("id", "")) != fid: continue
			var fr: Array = (f.get("ranks", []) as Array).duplicate()
			if fr.is_empty(): break
			fr.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return int(x.get("order", 0)) < int(y.get("order", 0)))
			var nr: Array = []
			var last_u: Dictionary = old_ranks[0].get("uniform", {}) if not old_ranks.is_empty() else {}
			var perm_table: Dictionary = {}
			for i in fr.size():
				var r: Dictionary = fr[i]
				var rid := String(r.get("id", "rank_%d" % i))
				var old := {}
				for o: Dictionary in old_ranks:
					if String(o.get("id", "")) == rid: old = o
				if old.has("uniform"): last_u = old["uniform"]
				var appointed := bool(r.get("appointed", false))
				var xpv := int(old.get("xp", -1))
				if i == 0: xpv = 0
				if appointed: xpv = -1
				var nd := {"id": rid,
					"name_ar": String(r.get("title_ar_m", r.get("name_ar", r.get("name", old.get("name_ar", rid))))),
					"name_f_ar": String(r.get("title_ar_f", r.get("name_f_ar", r.get("name_f", old.get("name_f_ar", rid))))),
					"salary": int(old.get("salary", 0)), "xp": xpv, "auto": not appointed and xpv >= 0,
					"uniform": old.get("uniform", last_u), "placeholder_pay": true}
				if r.get("legacy_level", null) != null: nd["legacy_level"] = int(r["legacy_level"])
				nr.append(nd)
				for pk: Variant in r.get("perms", []):
					if not perm_table.has(String(pk)): perm_table[String(pk)] = rid
			j["ranks"] = nr
			var perms: Dictionary = j.get("perms", {})
			perms.merge(perm_table, true)
			j["perms"] = perms
			for fv: Variant in f.get("vehicles", []):
				if fv is Dictionary and j.get("vehicles", {}).has(String(fv.get("id", ""))):
					var vd: Dictionary = j["vehicles"][String(fv["id"])]
					if fv.has("min_rank_id"): vd["min_rank"] = String(fv["min_rank_id"])
					if fv.has("on_duty"): vd["duty"] = bool(fv["on_duty"])
		var jobs_e: Dictionary = economy.get("jobs", {}) if economy.get("jobs", {}) is Dictionary else {}
		var sal_e: Dictionary = economy.get("salaries", {}) if economy.get("salaries", {}) is Dictionary else {}
		var eco_job: Variant = jobs_e.get(jid, jobs_e.get(fid, null))
		var sal: Variant = sal_e.get(jid, sal_e.get(fid, null))
		var ranks: Array = j.get("ranks", [])
		for i in ranks.size():
			var rid := String(ranks[i].get("id", ""))
			var v: Variant = null
			if sal is Dictionary and sal.has(rid): v = sal[rid]
			elif eco_job is Dictionary and eco_job.get("ranks", null) is Array and i < (eco_job["ranks"] as Array).size():
				v = (eco_job["ranks"][i] as Dictionary).get("salary", null)
			if v != null:
				ranks[i]["salary"] = int(v); ranks[i]["placeholder_pay"] = false
		if eco_job is Dictionary and eco_job.has("pay_interval_s"): j["pay_interval_s"] = float(eco_job["pay_interval_s"])
	return apply_owner_overrides(out)

# old saves stored a 0..5 level (DESIGN draft): map it to today's rank via legacy_level (nearest lower match)
func rank_from_legacy(job_id: String, level: int) -> int:
	var best := 0
	var rs: Array = job_def(job_id).get("ranks", [])
	for i in rs.size():
		if rs[i].has("legacy_level") and int(rs[i]["legacy_level"]) <= level: best = i
	return best

func _d(key: String, fallback: Variant) -> Variant:
	return cfg.get("defaults", {}).get(key, fallback)

func job_ids() -> Array:
	return cfg.get("jobs", {}).keys()

func has_job(job_id: String) -> bool:
	return cfg.get("jobs", {}).has(job_id)

func job_def(job_id: String) -> Dictionary:
	return cfg.get("jobs", {}).get(job_id, {})

func rank_count(job_id: String) -> int:
	return job_def(job_id).get("ranks", []).size()

func rank_def(job_id: String, rank: int) -> Dictionary:
	var rs: Array = job_def(job_id).get("ranks", [])
	return rs[rank] if rank >= 0 and rank < rs.size() else {}

func rank_name(job_id: String, rank: int, female := false) -> String:
	var r := rank_def(job_id, rank)
	if r.is_empty(): return "مواطن"
	return String(r.get("name_f_ar", r["name_ar"])) if female else String(r["name_ar"])

func pay_interval(job_id: String) -> float:
	return float(job_def(job_id).get("pay_interval_s", _d("pay_interval_s", 600.0)))

func xp_for_next(job_id: String, rank: int) -> int:     # -1 = no automatic next rank
	var r := rank_def(job_id, rank + 1)
	if r.is_empty() or int(r.get("xp", -1)) < 0 or not bool(r.get("auto", true)): return -1
	return int(r["xp"])

static func vec3(a: Variant, fallback := Vector3.ZERO) -> Vector3:
	if a is Array and (a as Array).size() >= 3: return Vector3(float(a[0]), float(a[1]), float(a[2]))
	return fallback

# point = {"pos": [x,y,z], "r": radius, "ytol": optional}. Horizontal radius + vertical tolerance, so a point in the
# garage is not reachable from the floor above.
static func near_point(pos: Vector3, point: Dictionary, default_ytol := 2.5) -> bool:
	if point.is_empty(): return false
	var p := vec3(point.get("pos"))
	var dx := Vector2(pos.x - p.x, pos.z - p.z).length()
	return dx <= float(point.get("r", 2.5)) and absf(pos.y - p.y) <= float(point.get("ytol", default_ytol))

# ------------------------------------------------------------------ players
func add_player(pid: String, data: Dictionary = {}) -> void:
	var p := PlayerRec.new()
	p.money = int(_d("start_money", 0))
	_players[pid] = p
	if not data.is_empty(): load_player(pid, data)

func remove_player(pid: String) -> void:
	_players.erase(pid)

func has_player(pid: String) -> bool:
	return _players.has(pid)

func _p(pid: String) -> PlayerRec:
	return _players.get(pid) as PlayerRec

# Only whitelisted gameplay fields are written: no account data, no tokens, no position. See save_store.gd.
func save_dict(pid: String) -> Dictionary:
	var p := _p(pid)
	if p == null: return {}
	var out := p.extra.duplicate(true)
	var careers := {}
	for j: String in p.careers:
		var c: Dictionary = p.careers[j]
		var rid := String(rank_def(j, int(c["rank"])).get("id", c.get("rank_id", "")))
		careers[j] = {"rank_id": rid, "xp": int(c["xp"]), "stats": (c["stats"] as Dictionary).duplicate(true)}
	out.merge({"v": SAVE_VERSION, "money": p.money, "female": p.female,
		"licences": p.licences.duplicate(true), "careers": careers}, true)
	return out

# Loads a save or a server snapshot. Values are clamped, so an edited file cannot produce impossible states.
func load_player(pid: String, d: Dictionary) -> void:
	if not _players.has(pid): add_player(pid)
	var p := _p(pid)
	p.extra = {}
	for k: String in d:
		if not k in ["v", "money", "female", "licences", "careers"]: p.extra[k] = d[k]
	p.money = maxi(0, int(d.get("money", p.money)))
	p.female = bool(d.get("female", false))
	p.licences = {}
	var lic: Variant = d.get("licences", {})
	if lic is Dictionary:
		for j: String in lic:
			p.licences[j] = {"since": int((lic[j] as Dictionary).get("since", 0)) if lic[j] is Dictionary else 0}
	p.careers = {}
	var car: Variant = d.get("careers", {})
	if car is Dictionary:
		for j: String in car:
			if not (car[j] is Dictionary): continue
			var c: Dictionary = car[j]
			var rk := 0
			if c.has("rank_id") and has_job(j):
				rk = maxi(0, rank_index(j, String(c["rank_id"])))       # unknown id (rank removed) -> lowest rank
			elif c.has("rank") and has_job(j):
				rk = rank_from_legacy(j, int(c["rank"]))                 # v1 / draft saves: old 0..5 level
			if has_job(j): rk = clampi(rk, 0, rank_count(j) - 1)
			p.careers[j] = {"rank": maxi(0, rk), "rank_id": String(c.get("rank_id", "")), "xp": maxi(0, int(c.get("xp", 0))),
				"stats": (c.get("stats", {}) as Dictionary).duplicate(true) if c.get("stats", {}) is Dictionary else {}}
	p.duty_job = ""; p.duty_active_s = 0.0; p.idle_s = 0.0; p.paused = false; p.has_anchor = false

func set_female(pid: String, female: bool) -> void:
	var p := _p(pid)
	if p: p.female = female

func is_female(pid: String) -> bool:
	var p := _p(pid)
	return p != null and p.female

# ------------------------------------------------------------------ money (moves to a wallet module / Nakama wallet later)
func money(pid: String) -> int:
	var p := _p(pid)
	return p.money if p else 0

func credit(pid: String, amount: int, reason: String) -> int:
	var p := _p(pid)
	if p == null: return Result.NO_SUCH_PLAYER
	if amount < 0: return Result.BAD_VALUE
	if not local_authority: intent.emit(pid, "credit", {"amount": amount, "reason": reason}); return Result.NOT_AUTHORITY
	p.money += amount
	money_changed.emit(pid, p.money, amount, reason)
	return Result.OK

func debit(pid: String, amount: int, reason: String) -> int:
	var p := _p(pid)
	if p == null: return Result.NO_SUCH_PLAYER
	if amount < 0: return Result.BAD_VALUE
	if not local_authority: intent.emit(pid, "debit", {"amount": amount, "reason": reason}); return Result.NOT_AUTHORITY
	if p.money < amount: return Result.NO_MONEY
	p.money -= amount
	money_changed.emit(pid, p.money, -amount, reason)
	return Result.OK

# ------------------------------------------------------------------ licence (رخصة العمل)
func has_licence(pid: String, job_id: String) -> bool:
	var p := _p(pid)
	return p != null and p.licences.has(job_id) and has_job(job_id)

func licences(pid: String) -> Array:
	var p := _p(pid)
	return p.licences.keys() if p else []

# pos: pass the player position to require standing at the job office; pass null to skip the check (admin / server).
func can_get_licence(pid: String, job_id: String, pos: Variant = null) -> int:
	var p := _p(pid)
	if p == null: return Result.NO_SUCH_PLAYER
	if not has_job(job_id): return Result.NO_SUCH_JOB
	if p.licences.has(job_id): return Result.ALREADY
	var j := job_def(job_id)
	if pos is Vector3 and not near_point(pos, j.get("licence", {})): return Result.NOT_AT_POINT
	if bool(j.get("exclusive", false)):
		for other: String in p.licences:
			if other != job_id and bool(job_def(other).get("exclusive", false)): return Result.EXCLUSIVE_CONFLICT
	if p.money < int(j.get("licence", {}).get("fee", 0)): return Result.NO_MONEY
	return Result.OK

func grant_licence(pid: String, job_id: String, pos: Variant = null) -> int:
	var r := can_get_licence(pid, job_id, pos)
	if r != Result.OK: return r
	if not local_authority: intent.emit(pid, "grant_licence", {"job": job_id}); return Result.NOT_AUTHORITY
	var p := _p(pid)
	var fee := int(job_def(job_id).get("licence", {}).get("fee", 0))
	if fee > 0: debit(pid, fee, "licence_" + job_id)
	p.licences[job_id] = {"since": int(Time.get_unix_time_from_system())}
	if not p.careers.has(job_id): p.careers[job_id] = {"rank": 0, "xp": 0, "stats": {}}
	licence_changed.emit(pid, job_id, true)
	return Result.OK

# quitting or being fired. Career (rank/xp) is kept so re-applying restores it (DESIGN open point, see README).
func revoke_licence(pid: String, job_id: String) -> int:
	var p := _p(pid)
	if p == null: return Result.NO_SUCH_PLAYER
	if not p.licences.has(job_id): return Result.NO_LICENCE
	if not local_authority: intent.emit(pid, "revoke_licence", {"job": job_id}); return Result.NOT_AUTHORITY
	if p.duty_job == job_id: set_duty(pid, job_id, false)
	p.licences.erase(job_id)
	licence_changed.emit(pid, job_id, false)
	return Result.OK

# ------------------------------------------------------------------ ranks / xp
func rank(pid: String, job_id: String) -> int:      # -1 = no licence
	var p := _p(pid)
	if p == null or not has_licence(pid, job_id): return -1
	return int(p.careers.get(job_id, {}).get("rank", 0))

func xp(pid: String, job_id: String) -> int:
	var p := _p(pid)
	return int(p.careers.get(job_id, {}).get("xp", 0)) if p else 0

func stat_add(pid: String, job_id: String, key: String, n := 1) -> void:
	var p := _p(pid)
	if p == null or not p.careers.has(job_id): return
	var st: Dictionary = p.careers[job_id]["stats"]
	st[key] = int(st.get(key, 0)) + n

func stat(pid: String, job_id: String, key: String) -> int:
	var p := _p(pid)
	if p == null or not p.careers.has(job_id): return 0
	return int(p.careers[job_id]["stats"].get(key, 0))

# adds xp and promotes automatically through every rank whose threshold is reached (ranks with auto=false or xp=-1 stop it)
func add_xp(pid: String, job_id: String, amount: int) -> int:
	var p := _p(pid)
	if p == null: return Result.NO_SUCH_PLAYER
	if not has_licence(pid, job_id): return Result.NO_LICENCE
	if amount < 0: return Result.BAD_VALUE
	if not local_authority: intent.emit(pid, "add_xp", {"job": job_id, "amount": amount}); return Result.NOT_AUTHORITY
	var c: Dictionary = p.careers[job_id]
	c["xp"] = int(c["xp"]) + amount
	xp_changed.emit(pid, job_id, int(c["xp"]), amount)
	var old := int(c["rank"])
	var nx := xp_for_next(job_id, int(c["rank"]))
	while nx >= 0 and int(c["xp"]) >= nx:
		c["rank"] = int(c["rank"]) + 1
		nx = xp_for_next(job_id, int(c["rank"]))
	if int(c["rank"]) != old: rank_changed.emit(pid, job_id, int(c["rank"]), old)
	return Result.OK

# appointments / demotions (leader, admins, server). Does not touch xp.
func set_rank(pid: String, job_id: String, new_rank: int) -> int:
	var p := _p(pid)
	if p == null: return Result.NO_SUCH_PLAYER
	if not has_licence(pid, job_id): return Result.NO_LICENCE
	if new_rank < 0 or new_rank >= rank_count(job_id): return Result.BAD_VALUE
	if not local_authority: intent.emit(pid, "set_rank", {"job": job_id, "rank": new_rank}); return Result.NOT_AUTHORITY
	var old := int(p.careers[job_id]["rank"])
	if old == new_rank: return Result.ALREADY
	p.careers[job_id]["rank"] = new_rank
	rank_changed.emit(pid, job_id, new_rank, old)
	return Result.OK

# ------------------------------------------------------------------ duty + pay
func duty_job(pid: String) -> String:
	var p := _p(pid)
	return p.duty_job if p else ""

func is_on_duty(pid: String, job_id := "") -> bool:
	var p := _p(pid)
	if p == null or p.duty_job == "": return false
	return job_id == "" or p.duty_job == job_id

# pos: player position (must stand at the job's duty point); null skips the check.
func set_duty(pid: String, job_id: String, on: bool, pos: Variant = null) -> int:
	var p := _p(pid)
	if p == null: return Result.NO_SUCH_PLAYER
	if not has_job(job_id): return Result.NO_SUCH_JOB
	if on and not has_licence(pid, job_id): return Result.NO_LICENCE
	if on == (p.duty_job == job_id): return Result.ALREADY
	if pos is Vector3 and not near_point(pos, job_def(job_id).get("duty_point", {})): return Result.NOT_AT_POINT
	if not local_authority: intent.emit(pid, "set_duty", {"job": job_id, "on": on}); return Result.NOT_AUTHORITY
	if on and p.duty_job != "": set_duty(pid, p.duty_job, false)     # one shift at a time
	p.duty_job = job_id if on else ""
	p.duty_active_s = 0.0                 # DESIGN 3.2: ending a shift drops the unfinished pay period
	p.idle_s = 0.0; p.has_anchor = false
	if p.paused: p.paused = false; pay_paused.emit(pid, false)
	duty_changed.emit(pid, job_id, on)
	return Result.OK

# a finished task or a button press counts as activity (resets the AFK timer)
func notify_activity(pid: String) -> void:
	var p := _p(pid)
	if p == null: return
	p.idle_s = 0.0
	if p.paused: p.paused = false; pay_paused.emit(pid, false)

# call once per frame for each player. pos = player (or vehicle) world position.
func tick(pid: String, dt: float, pos: Vector3) -> void:
	var p := _p(pid)
	if p == null or p.duty_job == "": return
	dt = clampf(dt, 0.0, float(_d("max_tick_s", 0.5)))    # a resume after minutes in background pays nothing extra
	if not p.has_anchor or pos.distance_to(p.anchor) > float(_d("afk_move_eps_m", 0.75)):
		p.anchor = pos; p.has_anchor = true; notify_activity(pid)
	else:
		p.idle_s += dt
	var afk := p.idle_s >= float(_d("afk_limit_s", 180.0))
	if afk != p.paused:
		p.paused = afk; pay_paused.emit(pid, afk)
	if afk: return
	p.duty_active_s += dt
	var interval := pay_interval(p.duty_job)
	if p.duty_active_s >= interval:
		p.duty_active_s -= interval
		var amount := int(rank_def(p.duty_job, rank(pid, p.duty_job)).get("salary", 0))
		if local_authority:
			credit(pid, amount, "salary_" + p.duty_job)
			stat_add(pid, p.duty_job, "paychecks")
			paycheck.emit(pid, p.duty_job, amount)

func pay_remaining_s(pid: String) -> float:
	var p := _p(pid)
	if p == null or p.duty_job == "": return -1.0
	return maxf(0.0, pay_interval(p.duty_job) - p.duty_active_s)

func is_pay_paused(pid: String) -> bool:
	var p := _p(pid)
	return p != null and p.paused

# ------------------------------------------------------------------ permissions
# granted when a licensed job lists the perm and rank >= its minimum; duty perms also need that job on duty
func has_perm(pid: String, perm: String, job_id := "") -> bool:
	var p := _p(pid)
	if p == null: return false
	for j: String in p.licences:
		if job_id != "" and j != job_id: continue
		var jd := job_def(j)
		var perms: Dictionary = jd.get("perms", {})
		if not perms.has(perm): continue
		var need := resolve_rank_ref(jd, perms[perm])
		if need < 0 or rank(pid, j) < need: continue
		if perm in jd.get("duty_perms", []) and p.duty_job != j: continue
		return true
	return false

func site_job(site: String) -> String:
	return String(cfg.get("sites", {}).get(site, {}).get("job", ""))

func _site_access(site: String) -> Dictionary:
	return job_def(site_job(site)).get("access", {})

# replaces main.gd is_staff(): member of the job that owns the site (hospital -> ems)
func is_staff(pid: String, site := "hospital") -> bool:
	var j := site_job(site)
	return j != "" and has_perm(pid, "staff", j)

func can_lift(pid: String, level: int, site := "hospital") -> bool:
	var perm: Variant = _site_access(site).get("lift", {}).get(str(level), null)
	if perm == null: return false                  # unknown floor: closed
	return String(perm) == "" or has_perm(pid, String(perm), site_job(site))

func door_zone(door_id: int, site := "hospital") -> String:
	var acc := _site_access(site)
	return String(acc.get("door_zone", {}).get(str(door_id), acc.get("unknown_door", "staff")))

func door_allowed(pid: String, door_id: int, site := "hospital") -> bool:
	var perm := String(_site_access(site).get("zone_perm", {}).get(door_zone(door_id, site), "door_staff"))
	return perm == "" or has_perm(pid, perm, site_job(site))

# staff garage barrier / roll door: on foot any staff (garage_on_foot), in a private car the garage_in_vehicle perm.
# In a job vehicle listed in access.garage_vehicle_perm (ambulance) the perm to drive it is enough, so whoever may
# drive the ambulance (owner decision: trainee and up, on duty) can also leave and return to the garage with it.
func garage_ok(pid: String, in_vehicle: bool, site := "hospital", vehicle_id := "") -> bool:
	var acc := _site_access(site)
	var perm := String(acc.get("garage_in_vehicle" if in_vehicle else "garage_on_foot", "staff"))
	if in_vehicle and vehicle_id != "" and acc.get("garage_vehicle_perm", {}).has(vehicle_id):
		perm = String(acc["garage_vehicle_perm"][vehicle_id])
	return has_perm(pid, perm, site_job(site))

func vehicle_job(vehicle_id: String) -> String:
	for j: String in job_ids():
		if job_def(j).get("vehicles", {}).has(vehicle_id): return j
	return ""

func can_use_vehicle(pid: String, vehicle_id: String) -> int:
	var j := vehicle_job(vehicle_id)
	if j == "": return Result.BAD_VALUE
	if not has_licence(pid, j): return Result.NO_LICENCE
	var v: Dictionary = job_def(j)["vehicles"][vehicle_id]
	var need := resolve_rank_ref(job_def(j), v.get("min_rank", 0))
	if need < 0 or rank(pid, j) < need: return Result.RANK_TOO_LOW
	if bool(v.get("duty", true)) and not is_on_duty(pid, j): return Result.NOT_ON_DUTY
	return Result.OK

# uniform of the current shift: {"job", "rank", "color": Color, "model": String}; {} when off duty
func uniform(pid: String) -> Dictionary:
	var j := duty_job(pid)
	if j == "": return {}
	var u: Dictionary = rank_def(j, rank(pid, j)).get("uniform", {})
	var c: Array = u.get("color", [1, 1, 1])
	return {"job": j, "rank": rank(pid, j), "color": Color(float(c[0]), float(c[1]), float(c[2])), "model": String(u.get("model", ""))}

static func result_text(r: int) -> String:
	match r:
		Result.OK: return ""
		Result.NO_LICENCE: return "تحتاج رخصة العمل لهذه الوظيفة"
		Result.ALREADY: return "تم ذلك مسبقاً"
		Result.EXCLUSIVE_CONFLICT: return "لا يمكنك الانضمام لفصيلين: استقل من الفصيل الحالي أولاً"
		Result.NOT_AT_POINT: return "اذهب إلى المكان المخصص لذلك"
		Result.NO_MONEY: return "لا تملك مالاً كافياً"
		Result.NOT_ON_DUTY: return "ابدأ المناوبة أولاً"
		Result.RANK_TOO_LOW: return "رتبتك لا تسمح بذلك بعد"
		Result.NOT_AUTHORITY: return "جارٍ الإرسال إلى الخادم..."
	return "غير متاح"
