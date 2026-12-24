extends Node
## Madinati3D - in-game content packs (DRAFT for Godot 4.8, not yet wired into the project).
##
## Install as an autoload named "Content" (Project Settings > Globals > Autoload, path res://content_loader.gd).
## Android export preset must have permissions/internet=true.
##
## Flow:
##   1. At boot, BEFORE the world is built:   await Content.mount_installed()
##      -> every pack already in user://content/ is size-checked and mounted with load_resource_pack().
##   2. Then (non-blocking):                   Content.check_updates()
##      -> fetches manifest.json from the public GitHub release, emits `updates_available(packs, bytes)`.
##   3. When the player accepts (or walks to the hospital): Content.download(["hospital"])
##      -> chunked HTTP Range download to *.part (resumable), retry with backoff, SHA-256 verify,
##         rename, mount. Emits progress for the Arabic UI (ContentUI below).
##
## Manifest format (manifest.json, uploaded as a release asset next to the packs):
## {
##   "format": 1, "engine": "4.8", "min_app_code": 36,
##   "packs": [
##     {"name": "hospital", "version": 3, "title_ar": "المستشفى",
##      "file": "hospital-3.zip", "size": 27123456, "sha256": "ab12...",
##      "url": "https://github.com/dranis-crypto/madinati3d-content/releases/download/content-3/hospital-3.zip",
##      "requires": [], "auto": true},
##     {"name": "characters", "version": 1, "title_ar": "الشخصيات", ...}
##   ]
## }
## Order of "packs" = mount order (a later pack overrides files of an earlier one, so patches go last).

signal updates_available(packs: Array, total_bytes: int)
signal progress(pack_name: String, done_bytes: int, total_bytes: int)
signal pack_ready(pack_name: String)
signal failed(pack_name: String, message_ar: String)
signal all_done(restart_needed: bool)

var manifest_url := "https://github.com/dranis-crypto/madinati3d-content/releases/latest/download/manifest.json"
const APP_CODE := 36                       # keep equal to export_presets version/code
const ENGINE := "4.8"
const DIR := "user://content/"
const STATE := DIR + "installed.json"
const CHUNK := 4 * 1024 * 1024             # bytes per ranged request (keeps memory low on phones)
const MAX_RETRY := 6

var manifest: Dictionary = {}
var installed: Dictionary = {}             # name -> {"version", "file", "size", "sha256"}
var mounted: Dictionary = {}               # name -> version mounted in this session
var busy := false
var _http: HTTPRequest

func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(DIR)
	_http = HTTPRequest.new()
	_http.use_threads = true               # network I/O off the main thread
	_http.timeout = 30.0
	_http.max_redirects = 8                # github.com -> release-assets.githubusercontent.com
	add_child(_http)
	_load_state()

# ------------------------------------------------------------------ boot
func has_pack(name: String) -> bool:
	return mounted.has(name)

## Mount everything that is already downloaded. Call before loading any res:// path that lives in a pack.
func mount_installed() -> void:
	var order: Array = installed.keys()
	order.sort_custom(func(a, b): return int(installed[a].get("order", 0)) < int(installed[b].get("order", 0)))
	for name in order:
		var e: Dictionary = installed[name]
		var path: String = DIR + String(e.file)
		# cheap boot check (size only); the full SHA-256 was verified once after download
		if not FileAccess.file_exists(path) or _file_len(path) != int(e.size):
			push_warning("content: %s missing or damaged, will re-download" % name)
			installed.erase(name)
			continue
		if ProjectSettings.load_resource_pack(path, true):
			mounted[name] = int(e.version)
		else:
			push_warning("content: load_resource_pack failed for " + path)
			installed.erase(name)
	_save_state()

# ------------------------------------------------------------------ manifest
## Fetch the manifest; emits updates_available() with the packs that are new or newer than installed.
func check_updates() -> Array:
	_http.download_file = ""
	var err := _http.request(manifest_url, PackedStringArray(["Cache-Control: no-cache"]))
	if err != OK: return []
	var r: Array = await _http.request_completed
	if r[0] != HTTPRequest.RESULT_SUCCESS or r[1] != 200: return []
	var m = JSON.parse_string((r[3] as PackedByteArray).get_string_from_utf8())
	if typeof(m) != TYPE_DICTIONARY or int(m.get("format", 0)) != 1: return []
	if String(m.get("engine", "")) != ENGINE: return []          # packs must be built with the same Godot version
	manifest = m
	if int(m.get("min_app_code", 0)) > APP_CODE:
		failed.emit("", "يتوفر إصدار جديد من اللعبة، يرجى تحديث التطبيق")
		return []
	var todo: Array = []; var total := 0
	for p in m.get("packs", []):
		var name := String(p.name)
		if not installed.has(name) or int(installed[name].version) < int(p.version):
			todo.append(p); total += int(p.size)
	if not todo.is_empty(): updates_available.emit(todo, total)
	return todo

func pack_info(name: String) -> Dictionary:
	for p in manifest.get("packs", []):
		if String(p.name) == name: return p
	return {}

# ------------------------------------------------------------------ download
## Download (or update) the given packs, plus their "requires". Returns true if all succeeded.
func download(names: Array) -> bool:
	if busy: return false
	if manifest.is_empty(): await check_updates()
	if manifest.is_empty():
		failed.emit("", "تعذر الاتصال بالخادم. تحقق من الإنترنت ثم أعد المحاولة"); return false
	busy = true
	var list := _resolve(names)
	var need := 0
	for p in list: need += int(p.size)
	var free := DirAccess.open(DIR).get_space_left()
	if free > 0 and free < need * 1.2:
		busy = false
		failed.emit("", "لا توجد مساحة كافية على الجهاز (مطلوب %s)" % mb(need)); return false
	var restart := false
	for p in list:
		var ok := await _download_one(p)
		if not ok: busy = false; return false
		var name := String(p.name)
		var path := DIR + String(p.file)
		var old: Dictionary = installed.get(name, {})
		installed[name] = {"version": int(p.version), "file": String(p.file), "size": int(p.size),
			"sha256": String(p.sha256), "order": _order_of(name)}
		_save_state()
		if mounted.has(name):
			# an older version is already mounted and its resources may be cached: the new files
			# override on disk, but a clean restart is the only safe way to drop the old ones
			restart = true
			ProjectSettings.load_resource_pack(path, true)
		elif ProjectSettings.load_resource_pack(path, true):
			mounted[name] = int(p.version)
		if not old.is_empty() and String(old.file) != String(p.file):
			DirAccess.remove_absolute(DIR + String(old.file))   # free the space of the previous version
		pack_ready.emit(name)
	busy = false
	all_done.emit(restart)
	return true

func _resolve(names: Array) -> Array:
	var out: Array = []; var seen := {}
	var add := func(n: String, f: Callable) -> void:
		if seen.has(n): return
		seen[n] = true
		var p := pack_info(n)
		if p.is_empty(): return
		for r in p.get("requires", []): f.call(String(r), f)
		if not installed.has(n) or int(installed[n].version) < int(p.version): out.append(p)
	for n in names: add.call(String(n), add)
	return out

func _download_one(p: Dictionary) -> bool:
	var name := String(p.name); var total := int(p.size)
	var final_path := DIR + String(p.file); var part := final_path + ".part"
	if FileAccess.file_exists(final_path) and _file_len(final_path) == total and await _sha256(final_path) == String(p.sha256):
		return true                                               # already complete (e.g. state file lost)
	var done := _file_len(part) if FileAccess.file_exists(part) else 0
	if done > total: DirAccess.remove_absolute(part); done = 0
	var tries := 0
	while done < total:
		var last: int = min(done + CHUNK, total) - 1
		_http.download_file = ""
		var err := _http.request(String(p.url), PackedStringArray(["Range: bytes=%d-%d" % [done, last]]))
		var r: Array = [HTTPRequest.RESULT_CANT_CONNECT, 0, [], PackedByteArray()]
		if err == OK: r = await _http.request_completed
		var body: PackedByteArray = r[3]
		var code: int = r[1]
		var good: bool = int(r[0]) == HTTPRequest.RESULT_SUCCESS and (code == 206 or code == 200)
		if good and code == 200:
			# server ignored Range: it sent the whole file -> keep it only if we asked from 0
			if done != 0 or body.size() != total: good = false; DirAccess.remove_absolute(part); done = 0
		elif good and body.size() != last - done + 1:
			good = false
		if not good:
			tries += 1
			if tries > MAX_RETRY:
				failed.emit(name, "فشل التنزيل. سيُستأنف من حيث توقف عند إعادة المحاولة"); return false
			await get_tree().create_timer(min(2.0 * pow(2.0, tries - 1), 30.0)).timeout   # 2,4,8,16,30 s
			continue
		tries = 0
		var f := FileAccess.open(part, FileAccess.READ_WRITE if FileAccess.file_exists(part) else FileAccess.WRITE)
		if f == null: failed.emit(name, "تعذر حفظ الملف على الجهاز"); return false
		f.seek_end(); f.store_buffer(body); f.close()
		done += body.size()
		progress.emit(name, done, total)
	if await _sha256(part) != String(p.sha256):
		DirAccess.remove_absolute(part)
		failed.emit(name, "الملف تالف، أعد المحاولة"); return false
	if FileAccess.file_exists(final_path): DirAccess.remove_absolute(final_path)
	return DirAccess.rename_absolute(part, final_path) == OK

# ------------------------------------------------------------------ helpers
func _sha256(path: String) -> String:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null: return ""
	var h := HashingContext.new(); h.start(HashingContext.HASH_SHA256)
	var n := 0
	while f.get_position() < f.get_length():
		h.update(f.get_buffer(1024 * 1024))
		n += 1
		if n % 8 == 0: await get_tree().process_frame          # keep the UI responsive
	f.close()
	return h.finish().hex_encode()

func _file_len(path: String) -> int:
	var f := FileAccess.open(path, FileAccess.READ)
	return f.get_length() if f else 0

func _order_of(name: String) -> int:
	var i := 0
	for p in manifest.get("packs", []):
		if String(p.name) == name: return i
		i += 1
	return i

func _load_state() -> void:
	if not FileAccess.file_exists(STATE): return
	var d = JSON.parse_string(FileAccess.get_file_as_string(STATE))
	if typeof(d) == TYPE_DICTIONARY: installed = d

func _save_state() -> void:
	var tmp := STATE + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null: return
	f.store_string(JSON.stringify(installed)); f.close()
	DirAccess.rename_absolute(tmp, STATE)                       # atomic-ish replace

static func mb(bytes: int) -> String:
	return "%.1f م.ب" % (bytes / 1048576.0)


# ================================================================== Arabic download panel
## Usage from main.gd:
##   var ui := Content.ContentUI.new(); add_child(ui); ui.ask(["hospital"])
class ContentUI extends CanvasLayer:
	var panel: PanelContainer
	var title: Label
	var info: Label
	var bar: ProgressBar
	var btn_ok: Button
	var btn_later: Button
	var names: Array = []
	var font: Font

	func _ready() -> void:
		layer = 50
		font = load("res://fonts/IBMPlexSansArabic-Bold.ttf")
		panel = PanelContainer.new()
		panel.set_anchors_preset(Control.PRESET_CENTER)
		panel.custom_minimum_size = Vector2(560, 0)
		panel.position = Vector2(-280, -130)
		add_child(panel)
		var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 14); panel.add_child(v)
		title = _label(30); v.add_child(title)
		info = _label(22); v.add_child(info)
		bar = ProgressBar.new(); bar.min_value = 0; bar.max_value = 100; bar.show_percentage = false
		bar.custom_minimum_size = Vector2(0, 26); bar.fill_mode = ProgressBar.FILL_END_TO_BEGIN   # RTL fill
		v.add_child(bar)
		var h := HBoxContainer.new(); h.alignment = BoxContainer.ALIGNMENT_CENTER; h.add_theme_constant_override("separation", 20); v.add_child(h)
		btn_ok = _button("تنزيل"); h.add_child(btn_ok); btn_ok.pressed.connect(_start)
		btn_later = _button("لاحقاً"); h.add_child(btn_later); btn_later.pressed.connect(func(): visible = false)
		var c = Engine.get_main_loop().root.get_node("/root/Content")
		c.progress.connect(_on_progress); c.failed.connect(_on_failed); c.all_done.connect(_on_done)
		visible = false

	func _label(size: int) -> Label:
		var l := Label.new(); l.add_theme_font_override("font", font); l.add_theme_font_size_override("font_size", size)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.text_direction = Control.TEXT_DIRECTION_RTL
		return l

	func _button(t: String) -> Button:
		var b := Button.new(); b.text = t; b.add_theme_font_override("font", font); b.add_theme_font_size_override("font_size", 26)
		b.custom_minimum_size = Vector2(180, 64)
		return b

	## Show the offer for the given packs (sizes come from the manifest).
	func ask(pack_names: Array) -> void:
		var c = Engine.get_main_loop().root.get_node("/root/Content")
		if c.manifest.is_empty(): await c.check_updates()
		names = pack_names
		var total := 0; var titles: PackedStringArray = []
		for n in names:
			var p: Dictionary = c.pack_info(n)
			if p.is_empty() or c.has_pack(n) and int(c.installed[n].version) >= int(p.version): continue
			total += int(p.size); titles.append(String(p.get("title_ar", n)))
		if total == 0: return
		title.text = "محتوى جديد: " + "، ".join(titles)
		info.text = "حجم التنزيل: %s\nيُنصح باستخدام شبكة Wi-Fi" % c.mb(total)
		bar.value = 0; bar.visible = false
		btn_ok.text = "تنزيل"; btn_ok.disabled = false; btn_later.visible = true
		visible = true

	func _start() -> void:
		btn_ok.disabled = true; btn_later.visible = false; bar.visible = true
		info.text = "جارٍ التنزيل…"
		var c = Engine.get_main_loop().root.get_node("/root/Content")
		await c.download(names)

	func _on_progress(_name: String, done: int, total: int) -> void:
		bar.value = 100.0 * done / max(total, 1)
		info.text = "جارٍ التنزيل… %d٪  (%s / %s)" % [int(bar.value), Engine.get_main_loop().root.get_node("/root/Content").mb(done), Engine.get_main_loop().root.get_node("/root/Content").mb(total)]

	func _on_failed(_name: String, msg: String) -> void:
		info.text = msg
		btn_ok.text = "إعادة المحاولة"; btn_ok.disabled = false; btn_later.visible = true

	func _on_done(restart: bool) -> void:
		if restart:
			info.text = "اكتمل التحديث. أعد تشغيل اللعبة لتطبيقه"
		else:
			info.text = "اكتمل التنزيل ✓"
		btn_ok.visible = false; btn_later.text = "متابعة"; btn_later.visible = true
