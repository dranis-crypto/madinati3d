# save_store.gd - Madinati3D profile persistence (Godot 4.8, typed GDScript).
# Implements: agents/jobs/DESIGN.md 2.3 (single-player save) and 2.4 (offline save is never trusted online).
#
# The game talks only to SaveStore. SaveStore talks to a Backend:
#   LocalJsonBackend  - now: user://saves/<pid>.json, atomic write (tmp -> rename) with a .bak copy
#   OnlineBackendStub - later: Nakama storage / RPC. Same callback interface, so swapping is one line.
# All backend calls are callback-based (done.call(...)) because network calls are asynchronous; the local
# backend simply calls back immediately.
#
# Never stores secrets: every dictionary is passed through sanitize(), which drops keys that look like
# passwords, tokens, e-mails or keys (recursively) and reports them. Account tokens belong in the account
# module (encrypted, DESIGN 2.1), never in a game save.
extends RefCounted

signal saved(pid: String, ok: bool)
signal loaded(pid: String, ok: bool, data: Dictionary)

const SCHEMA_VERSION := 2
const FORBIDDEN_KEY_PARTS: Array[String] = ["password", "passwd", "secret", "token", "api_key", "apikey",
	"private_key", "credential", "email", "e_mail", "session_key", "refresh"]

# ------------------------------------------------------------------ backend interface
class Backend extends RefCounted:
	func backend_name() -> String: return "none"
	# true when the backend is the source of truth (server). The client must then send intents, not results.
	func is_authoritative() -> bool: return false
	# done.call(ok: bool, data: Dictionary). ok = true and data = {} means "no save yet".
	func load_profile(_pid: String, done: Callable) -> void: done.call(false, {})
	# done.call(ok: bool)
	func save_profile(_pid: String, _data: Dictionary, done: Callable) -> void: done.call(false)
	func delete_profile(_pid: String, done: Callable) -> void: done.call(false)

class LocalJsonBackend extends Backend:
	var dir: String
	func _init(base_dir := "user://saves") -> void:
		dir = base_dir
	func backend_name() -> String: return "local_json"
	func path_for(pid: String) -> String:
		return dir.path_join(file_key(pid) + ".json")
	# player ids become file names: keep [A-Za-z0-9_-], otherwise use a hash (no path tricks like "../")
	static func file_key(pid: String) -> String:
		var ok := pid.length() > 0 and pid.length() <= 64
		for ch in pid:
			if not (ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"): ok = false; break
		return pid if ok else "h_" + pid.sha256_text().substr(0, 24)
	func _read(path: String) -> Variant:
		if not FileAccess.file_exists(path): return null
		var j := JSON.new()          # instance parse: a corrupt file is a normal case, not an engine error
		if j.parse(FileAccess.get_file_as_string(path)) != OK: return null
		return j.data if j.data is Dictionary else null
	func load_profile(pid: String, done: Callable) -> void:
		var p := path_for(pid)
		var v: Variant = _read(p)
		if v == null and FileAccess.file_exists(p):
			push_warning("save_store: corrupt save, trying backup: " + p)
			v = _read(p + ".bak")
			if v == null: done.call(false, {}); return       # both broken: caller starts fresh, file is kept for support
		if v == null: v = _read(p + ".bak")                  # main file missing (crash between renames)
		done.call(true, v if v != null else {})
	func save_profile(pid: String, data: Dictionary, done: Callable) -> void:
		if DirAccess.make_dir_recursive_absolute(dir) != OK and not DirAccess.dir_exists_absolute(dir):
			done.call(false); return
		var p := path_for(pid)
		var tmp := p + ".tmp"
		var f := FileAccess.open(tmp, FileAccess.WRITE)
		if f == null: done.call(false); return
		f.store_string(JSON.stringify(data, "\t", true))
		var err := f.get_error()
		f.close()
		if err != OK: DirAccess.remove_absolute(tmp); done.call(false); return
		if FileAccess.file_exists(p):
			if FileAccess.file_exists(p + ".bak"): DirAccess.remove_absolute(p + ".bak")
			DirAccess.rename_absolute(p, p + ".bak")
		done.call(DirAccess.rename_absolute(tmp, p) == OK)
	func delete_profile(pid: String, done: Callable) -> void:
		var p := path_for(pid)
		for s in ["", ".bak", ".tmp"]:
			if FileAccess.file_exists(p + s): DirAccess.remove_absolute(p + s)
		done.call(true)

# Placeholder for the Nakama phase (DESIGN 3.x, Phase 4). Mapping to implement:
#   load_profile -> RPC "state_get" (returns character + jobs/employment + wallet), done.call(true, dict)
#   save_profile -> NOT a blind write: the server owns money/rank/xp. Only client-owned settings may be
#                   written (storage collection "settings", permissionWrite 1). Gameplay changes travel as
#                   JobSystem.intent signals -> RPCs (job_apply, duty_set, treat_done ...).
#   is_authoritative() -> true, so the bridge sets JobSystem.local_authority = false.
class OnlineBackendStub extends Backend:
	func backend_name() -> String: return "online_stub"
	func is_authoritative() -> bool: return true
	func load_profile(_pid: String, done: Callable) -> void: done.call(false, {})
	func save_profile(_pid: String, _data: Dictionary, done: Callable) -> void: done.call(false)

# ------------------------------------------------------------------ facade
var backend: Backend
var autosave_s: float = 30.0
var last_dropped: Array[String] = []            # keys removed by the last sanitize() (for tests / logs)
var _dirty: Dictionary = {}                     # pid -> true
var _t: float = 0.0
var _provider: Callable                         # provider.call(pid) -> Dictionary (what to save)

func _init(b: Backend = null, provider := Callable()) -> void:
	backend = b if b != null else LocalJsonBackend.new()
	_provider = provider

func set_provider(provider: Callable) -> void:
	_provider = provider

func is_authoritative() -> bool:
	return backend.is_authoritative()

func load_profile(pid: String, done := Callable()) -> void:
	backend.load_profile(pid, func(ok: bool, data: Dictionary) -> void:
		var d: Dictionary = migrate(sanitize(data) as Dictionary) if ok and not data.is_empty() else {}
		loaded.emit(pid, ok, d)
		if done.is_valid(): done.call(ok, d))

# local backend only: synchronous convenience (the callback runs before this returns)
func load_now(pid: String) -> Dictionary:
	var out := {"ok": false, "data": {}}
	load_profile(pid, func(ok: bool, d: Dictionary) -> void: out["ok"] = ok; out["data"] = d)
	return out

func save_profile(pid: String, data: Dictionary, done := Callable()) -> void:
	var clean: Dictionary = sanitize(data)
	if not last_dropped.is_empty(): push_warning("save_store: refused to save secret-looking keys: %s" % [last_dropped])
	clean["v"] = SCHEMA_VERSION
	clean["saved_at"] = int(Time.get_unix_time_from_system())
	backend.save_profile(pid, clean, func(ok: bool) -> void:
		if ok: _dirty.erase(pid)
		saved.emit(pid, ok)
		if done.is_valid(): done.call(ok))

func mark_dirty(pid: String) -> void:
	_dirty[pid] = true

func is_dirty(pid: String) -> bool:
	return _dirty.has(pid)

# saves every dirty profile at most once per autosave_s
func tick(dt: float) -> void:
	_t += dt
	if _t < autosave_s: return
	_t = 0.0
	flush()

func flush() -> void:
	if not _provider.is_valid(): return
	for pid: String in _dirty.keys():
		save_profile(pid, _provider.call(pid))

static func is_forbidden_key(k: String) -> bool:
	var low := k.to_lower()
	for part in FORBIDDEN_KEY_PARTS:
		if low.contains(part): return true
	return false

# deep copy without secret-looking keys; also drops non-JSON values (Objects, Callables)
func sanitize(v: Variant, path := "") -> Variant:
	if path == "": last_dropped = []
	if v is Dictionary:
		var out := {}
		for k: Variant in v:
			var ks := str(k)
			if is_forbidden_key(ks): last_dropped.append(path + ks); continue
			var c: Variant = sanitize(v[k], path + ks + ".")
			if c != null or v[k] == null: out[ks] = c
		return out
	if v is Array:
		var arr := []
		for i in (v as Array).size(): arr.append(sanitize(v[i], path + str(i) + "."))
		return arr
	if v is String or v is int or v is float or v is bool or v == null: return v
	if v is StringName: return String(v)
	last_dropped.append(path + "<" + type_string(typeof(v)) + ">")
	return null

# upgrades old saves. DESIGN draft save_offline.json (job_id/rank/xp at top level) -> licences/careers with
# the old 0..5 level kept in careers.<job>.rank; JobSystem.load_player maps it via legacy_level. v2 = rank_id.
static func migrate(d: Dictionary) -> Dictionary:
	if d.has("job_id"):              # DESIGN draft save_offline.json (its own "v": 1) has job_id at top level
		var j := String(d["job_id"])
		if j == "hospital": j = "ems"
		if j != "" and int(d.get("rank", -1)) >= 0:
			d["licences"] = {j: {"since": 0}}
			d["careers"] = {j: {"rank": int(d.get("rank", 0)), "xp": int(d.get("xp", 0)), "stats": d.get("stats", {})}}
		for k in ["job_id", "rank", "xp", "on_duty", "duty_active_s", "stats"]: d.erase(k)
	d["v"] = SCHEMA_VERSION
	return d
