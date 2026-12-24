# account.gd - accounts and server calls via the Nakama REST API (Godot 4.8). DRAFT.
# Intended location: res://net/account.gd, added as an Autoload named "Account" (Project Settings -> Autoload)
# or created by main.gd. It uses only HTTPRequest + JSON, so it does not depend on the Nakama GDScript addon
# (last release 3.4.0, not yet verified on Godot 4.8). The addon can replace it later for the realtime socket.
#
# Security rules followed here:
#  * The password is only ever sent over HTTPS to the server (which stores a bcrypt hash). It is never saved,
#    logged or kept in a variable after the request.
#  * Only the session token + refresh token are stored, in an encrypted file in user:// (obfuscation against
#    casual copying; the real protection is that tokens expire and can be revoked by logout).
#  * The server key below is NOT a secret (it is shipped in every APK). Real secrets (runtime http_key,
#    console password, e-mail API key) live only on the server.
extends Node

signal state_changed(state: String)    # "offline" | "connecting" | "need_login" | "need_character" | "ready" | "error"
signal server_state(s: Dictionary)     # {"character", "employment", "wallet"} from the server

# ---- server address: set once the VPS + domain exist (Phase 3). HTTPS is required: Android blocks cleartext.
const HOST := "api.example.dz"         # placeholder, e.g. the domain pointed at the Hetzner VPS (Caddy in front)
const SCHEME := "https"
const SERVER_KEY := "madinati-client"  # = socket.server_key in nakama local.yml

const SESSION_FILE := "user://session.dat"
const DEVICE_FILE := "user://device.id"

var online := false                    # true once a valid session exists and the player chose online play
var state := "offline"
var token := ""
var refresh_token := ""
var user_id := ""
var is_guest := true
var last_error := ""

# ================================================================ start-up
func start() -> void:
	# called by the login screen on launch
	_load_session()
	if token != "" and _exp(token) > Time.get_unix_time_from_system() + 60:
		await _after_login()
	elif refresh_token != "" and _exp(refresh_token) > Time.get_unix_time_from_system() + 60:
		if await _refresh(): await _after_login()
		else: _set_state("need_login")
	else:
		_set_state("need_login")

func play_offline() -> void:
	online = false; _set_state("offline")

# ================================================================ auth flows
func play_guest() -> Dictionary:
	_set_state("connecting")
	var r: Dictionary = await _req(HTTPClient.METHOD_POST, "/v2/account/authenticate/device?create=true", {"id": _device_id()}, true)
	if r.has("error"): _set_state("need_login"); return r
	_take_session(r); is_guest = true
	await _after_login()
	return {}

func sign_up(email: String, password: String) -> Dictionary:
	var v := _validate(email, password)
	if v != "": return {"error": v}
	_set_state("connecting")
	var r: Dictionary
	if token != "" and is_guest:
		# upgrade the guest account in place: progress is kept, the device stays linked as a second login
		r = await _req(HTTPClient.METHOD_POST, "/v2/account/link/email", {"email": email.strip_edges().to_lower(), "password": password})
		password = ""
		if r.has("error"): _set_state("need_login"); return r
		is_guest = false; _save_session(); await _after_login(); return {}
	r = await _req(HTTPClient.METHOD_POST, "/v2/account/authenticate/email?create=true", {"email": email.strip_edges().to_lower(), "password": password}, true)
	password = ""
	if r.has("error"): _set_state("need_login"); return r
	_take_session(r); is_guest = false
	await _after_login()
	return {}

func log_in(email: String, password: String) -> Dictionary:
	var v := _validate(email, password)
	if v != "": return {"error": v}
	_set_state("connecting")
	var r: Dictionary = await _req(HTTPClient.METHOD_POST, "/v2/account/authenticate/email?create=false", {"email": email.strip_edges().to_lower(), "password": password}, true)
	password = ""
	if r.has("error"): _set_state("need_login"); return r
	_take_session(r); is_guest = false
	await _after_login()
	return {}

# Password reset, two steps, handled by the server (Nakama has no built-in reset; see server/main.ts):
#  1. request_reset(email): the server e-mails a 6-digit code (valid 15 min) if the address exists.
#  2. confirm_reset(email, code, new_password): the server checks the code and sets the new password hash.
# Both calls need a session, so a guest session is created on this device first if there is none.
func request_reset(email: String) -> Dictionary:
	if not _email_ok(email): return {"error": "اكتب بريداً إلكترونياً صحيحاً"}
	if token == "":
		var g: Dictionary = await _req(HTTPClient.METHOD_POST, "/v2/account/authenticate/device?create=true", {"id": _device_id()}, true)
		if g.has("error"): return g
		_take_session(g)
	return await call_rpc("pw_reset_request", {"email": email.strip_edges().to_lower()})

func confirm_reset(email: String, code: String, new_password: String) -> Dictionary:
	var v := _validate(email, new_password)
	if v != "": return {"error": v}
	var r: Dictionary = await call_rpc("pw_reset_confirm", {"email": email.strip_edges().to_lower(), "code": code.strip_edges(), "password": new_password})
	if r.has("error"): return r
	return await log_in(email, new_password)

func log_out() -> void:
	if token != "":
		await _req(HTTPClient.METHOD_POST, "/v2/session/logout", {"token": token, "refresh_token": refresh_token})
	token = ""; refresh_token = ""; user_id = ""; online = false
	if FileAccess.file_exists(SESSION_FILE): DirAccess.remove_absolute(SESSION_FILE)
	_set_state("need_login")

# ================================================================ character
func create_character(char_name: String, gender: String, model_idx: int) -> Dictionary:
	var n := char_name.strip_edges()
	if n.length() < 3 or n.length() > 20: return {"error": "الاسم يجب أن يكون بين 3 و 20 حرفاً"}
	var r: Dictionary = await call_rpc("character_create", {"name": n, "gender": gender, "model": model_idx})
	if r.has("error"): return r
	server_state.emit(r); _set_state("ready")
	return r

func fetch_state() -> Dictionary:
	var r: Dictionary = await call_rpc("state_get", {})
	if r.has("error"): return r
	server_state.emit(r)
	_set_state("need_character" if (r.get("character", {}) as Dictionary).is_empty() else "ready")
	return r

# one-time import of the single-player save into a NEW online character; the server clamps it (DESIGN.md 2.5)
func import_offline(save: Dictionary) -> Dictionary:
	return await call_rpc("import_offline_save", save)

# ================================================================ RPC
func call_rpc(id: String, payload: Dictionary) -> Dictionary:
	# Nakama REST RPC: POST /v2/rpc/<id>, body = the payload JSON encoded AS A JSON STRING; reply {"payload": "<json>"}
	if token != "" and _exp(token) < Time.get_unix_time_from_system() + 30:
		await _refresh()
	var r: Dictionary = await _req(HTTPClient.METHOD_POST, "/v2/rpc/" + id, JSON.stringify(JSON.stringify(payload)))
	if r.get("code", 0) == 16 and await _refresh():                      # token revoked/expired: one retry
		r = await _req(HTTPClient.METHOD_POST, "/v2/rpc/" + id, JSON.stringify(JSON.stringify(payload)))
	if r.has("error"): return r
	var p = JSON.parse_string(String(r.get("payload", "{}")))
	return p if p is Dictionary else {}

# ================================================================ internals
func _after_login() -> void:
	online = true
	await fetch_state()

func _refresh() -> bool:
	if refresh_token == "": return false
	var r: Dictionary = await _req(HTTPClient.METHOD_POST, "/v2/account/session/refresh", {"token": refresh_token}, true)
	if r.has("error"):
		token = ""; refresh_token = ""; online = false
		return false
	_take_session(r)
	return true

func _take_session(r: Dictionary) -> void:
	token = r.get("token", ""); refresh_token = r.get("refresh_token", refresh_token)
	var claims := _claims(token)
	user_id = claims.get("uid", "")
	_save_session()

func _req(method: int, path: String, body, basic := false) -> Dictionary:
	var http := HTTPRequest.new(); http.timeout = 15.0; add_child(http)
	var headers := PackedStringArray(["Content-Type: application/json", "Accept: application/json"])
	if basic: headers.append("Authorization: Basic " + Marshalls.utf8_to_base64(SERVER_KEY + ":"))
	elif token != "": headers.append("Authorization: Bearer " + token)
	var data: String = body if body is String else JSON.stringify(body)
	var err := http.request("%s://%s%s" % [SCHEME, HOST, path], headers, method, data)
	if err != OK:
		http.queue_free(); return _err(0, "تعذّر الاتصال بالخادم")
	var res: Array = await http.request_completed            # [result, response_code, headers, body]
	http.queue_free()
	if res[0] != HTTPRequest.RESULT_SUCCESS: return _err(0, "تعذّر الاتصال بالخادم. تحقّق من الإنترنت")
	var txt := (res[3] as PackedByteArray).get_string_from_utf8()
	var j = JSON.parse_string(txt) if txt != "" else {}
	if not (j is Dictionary): j = {}
	if int(res[1]) >= 400: return _err(int(j.get("code", 0)), String(j.get("message", "")))
	return j

func _err(code: int, server_msg: String) -> Dictionary:
	# gRPC status codes used by Nakama: 3 invalid, 5 not found, 6 already exists, 7 denied, 8 rate limit, 16 unauthenticated
	var msg := server_msg
	if not _has_arabic(server_msg):                     # our own server RPCs already answer in Arabic
		match code:
			3: msg = "بيانات غير صالحة"
			5: msg = "لا يوجد حساب بهذا البريد"
			6: msg = "هذا البريد أو الاسم مستخدم من قبل"
			7: msg = "غير مسموح"
			8: msg = "محاولات كثيرة، حاول بعد قليل"
			16: msg = "البريد الإلكتروني أو كلمة المرور غير صحيحة"
			_: msg = server_msg if server_msg != "" else "حدث خطأ في الخادم"
	last_error = msg
	return {"error": msg, "code": code}

func _validate(email: String, password: String) -> String:
	if not _email_ok(email): return "اكتب بريداً إلكترونياً صحيحاً"
	if password.length() < 8: return "كلمة المرور يجب أن تكون 8 أحرف على الأقل"
	if password.length() > 128: return "كلمة المرور طويلة جداً"
	return ""

func _email_ok(email: String) -> bool:
	var re := RegEx.create_from_string("^[^@\\s]+@[^@\\s]+\\.[^@\\s]{2,}$")
	return re.search(email.strip_edges()) != null

func _has_arabic(s: String) -> bool:
	for i in s.length():
		var c := s.unicode_at(i)
		if c >= 0x0600 and c <= 0x06FF: return true
	return false

func _claims(jwt: String) -> Dictionary:
	var parts := jwt.split(".")
	if parts.size() < 2: return {}
	var b := parts[1].replace("-", "+").replace("_", "/")
	while b.length() % 4 != 0: b += "="
	var j = JSON.parse_string(Marshalls.base64_to_utf8(b))
	return j if j is Dictionary else {}

func _exp(jwt: String) -> float:
	return float(_claims(jwt).get("exp", 0))

func _device_id() -> String:
	# random id generated once per install (not the Android ID). Lost on uninstall -> the UI asks guests to add an e-mail.
	if FileAccess.file_exists(DEVICE_FILE): return FileAccess.get_file_as_string(DEVICE_FILE).strip_edges()
	var id := "md-" + Crypto.new().generate_random_bytes(16).hex_encode()
	var f := FileAccess.open(DEVICE_FILE, FileAccess.WRITE); f.store_string(id); f.close()
	return id

func _key() -> String:
	return "madinati-session:" + OS.get_unique_id()

func _save_session() -> void:
	var f := FileAccess.open_encrypted_with_pass(SESSION_FILE, FileAccess.WRITE, _key())
	if f == null: return
	f.store_string(JSON.stringify({"t": token, "r": refresh_token, "g": is_guest})); f.close()

func _load_session() -> void:
	if not FileAccess.file_exists(SESSION_FILE): return
	var f := FileAccess.open_encrypted_with_pass(SESSION_FILE, FileAccess.READ, _key())
	if f == null: return
	var j = JSON.parse_string(f.get_as_text()); f.close()
	if j is Dictionary:
		token = j.get("t", ""); refresh_token = j.get("r", ""); is_guest = j.get("g", true)
		user_id = _claims(token).get("uid", "")

func _set_state(s: String) -> void:
	state = s; state_changed.emit(s)
