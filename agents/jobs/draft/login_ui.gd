# login_ui.gd - start screens: welcome, log in, sign up, guest, password reset, character creation (Godot 4.8). DRAFT.
# Intended location: res://net/login_ui.gd. Created by main.make_ui() on its own CanvasLayer above the HUD:
#     login = LoginScript.new(); login.main = self; login.account = account; layer2.add_child(login)
# main._input() must return early while login.visible (Godot calls _input BEFORE GUI controls get the touch).
# Real Controls (LineEdit) are used here because of the Android keyboard, copy/paste and RTL cursor.
extends Control

signal done(mode: String)          # "online" | "offline"

var main
var account
var font: Font
var box: VBoxContainer
var status: Label
var _model_i := 0
var _gender := "m"
var _email := ""                   # kept only to pre-fill the reset form; never the password

func _ready() -> void:
	font = load("res://fonts/IBMPlexSansArabic-Bold.ttf")
	set_anchors_preset(Control.PRESET_FULL_RECT)
	layout_direction = Control.LAYOUT_DIRECTION_RTL
	mouse_filter = Control.MOUSE_FILTER_STOP
	var th := Theme.new(); th.default_font = font; th.default_font_size = 26
	theme = th
	var bg := ColorRect.new(); bg.color = Color(0.05, 0.07, 0.09, 0.9); bg.set_anchors_preset(Control.PRESET_FULL_RECT); add_child(bg)
	var panel := PanelContainer.new()
	var sb := StyleBoxFlat.new(); sb.bg_color = Color(0.08, 0.09, 0.1, 0.92); sb.set_corner_radius_all(10)
	sb.border_color = Color(1, 1, 1, 0.28); sb.set_border_width_all(2); sb.set_content_margin_all(28)
	panel.add_theme_stylebox_override("panel", sb)
	panel.set_anchors_preset(Control.PRESET_CENTER); panel.custom_minimum_size = Vector2(560, 0)
	panel.grow_horizontal = Control.GROW_DIRECTION_BOTH; panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	add_child(panel)
	box = VBoxContainer.new(); box.add_theme_constant_override("separation", 14); panel.add_child(box)
	account.state_changed.connect(_on_state)
	show_screen("loading")
	account.start()

func _on_state(s: String) -> void:
	match s:
		"need_login": show_screen("welcome")
		"need_character": show_screen("character")
		"ready": visible = false; done.emit("online")
		"connecting": _status("جارٍ الاتصال...")

# ---------------------------------------------------------------- widgets in the existing HUD palette
func _clear() -> void:
	for c in box.get_children(): c.queue_free()

func _title(t: String) -> void:
	var l := Label.new(); l.text = t; l.add_theme_font_size_override("font_size", 34)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; box.add_child(l)

func _btn(t: String, cb: Callable, primary := true) -> Button:
	var b := Button.new(); b.text = t; b.custom_minimum_size = Vector2(0, 74)
	for st in ["normal", "hover", "pressed", "focus"]:
		var s := StyleBoxFlat.new()
		s.bg_color = (Color(0.16, 0.45, 0.55, 0.85) if primary else Color(0.3, 0.3, 0.3, 0.5)) if st != "pressed" else Color(1, 0.78, 0.25, 0.55)
		s.border_color = Color(1, 1, 1, 0.35); s.set_border_width_all(2)
		b.add_theme_stylebox_override(st, s)
	b.pressed.connect(cb); box.add_child(b); return b

func _field(placeholder: String, secret := false, kb := LineEdit.KEYBOARD_TYPE_DEFAULT) -> LineEdit:
	var e := LineEdit.new(); e.placeholder_text = placeholder; e.secret = secret
	e.virtual_keyboard_type = kb; e.custom_minimum_size = Vector2(0, 64)
	e.structured_text_bidi_override = TextServer.STRUCTURED_TEXT_EMAIL if kb == LineEdit.KEYBOARD_TYPE_EMAIL_ADDRESS else TextServer.STRUCTURED_TEXT_DEFAULT
	if kb == LineEdit.KEYBOARD_TYPE_EMAIL_ADDRESS: e.text_direction = Control.TEXT_DIRECTION_LTR   # e-mails read left to right
	box.add_child(e); return e

func _status(t: String, err := false) -> void:
	if status == null or not is_instance_valid(status): return
	status.text = t; status.modulate = Color(1, 0.55, 0.5) if err else Color(1, 1, 1, 0.8)

func _status_label() -> void:
	status = Label.new(); status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; status.add_theme_font_size_override("font_size", 20)
	box.add_child(status)

func _result(r: Dictionary) -> void:
	if r.has("error"): _status(r.error, true)

# ---------------------------------------------------------------- screens
func show_screen(s: String) -> void:
	_clear(); visible = true
	match s:
		"loading":
			_title("مدينتي 3D"); _status_label(); _status("جارٍ التحميل...")
		"welcome":
			_title("مرحباً بك في مدينتي")
			_btn("تسجيل الدخول", func(): show_screen("login"))
			_btn("إنشاء حساب جديد", func(): show_screen("signup"))
			_btn("اللعب كضيف", func(): _result(await account.play_guest()), false)
			_btn("اللعب بدون إنترنت", func(): account.play_offline(); visible = false; done.emit("offline"), false)
			_status_label()
		"login":
			_title("تسجيل الدخول")
			var em := _field("البريد الإلكتروني", false, LineEdit.KEYBOARD_TYPE_EMAIL_ADDRESS); em.text = _email
			var pw := _field("كلمة المرور", true, LineEdit.KEYBOARD_TYPE_PASSWORD)
			_btn("دخول", func():
				_email = em.text
				var r: Dictionary = await account.log_in(em.text, pw.text)
				pw.text = ""; _result(r))
			_btn("نسيت كلمة المرور؟", func(): _email = em.text; show_screen("reset1"), false)
			_btn("رجوع", func(): show_screen("welcome"), false)
			_status_label()
		"signup":
			_title("حساب جديد")
			if account.is_guest and account.token != "":
				var l := Label.new(); l.text = "سيتم حفظ تقدّمك الحالي كضيف في هذا الحساب"; l.add_theme_font_size_override("font_size", 19); box.add_child(l)
			var em := _field("البريد الإلكتروني", false, LineEdit.KEYBOARD_TYPE_EMAIL_ADDRESS)
			var pw := _field("كلمة المرور (8 أحرف على الأقل)", true, LineEdit.KEYBOARD_TYPE_PASSWORD)
			var pw2 := _field("أعد كتابة كلمة المرور", true, LineEdit.KEYBOARD_TYPE_PASSWORD)
			_btn("إنشاء الحساب", func():
				if pw.text != pw2.text: _status("كلمتا المرور غير متطابقتين", true); return
				_email = em.text
				var r: Dictionary = await account.sign_up(em.text, pw.text)
				pw.text = ""; pw2.text = ""; _result(r))
			_btn("رجوع", func(): show_screen("welcome"), false)
			_status_label()
		"reset1":
			_title("استعادة كلمة المرور")
			var em := _field("البريد الإلكتروني", false, LineEdit.KEYBOARD_TYPE_EMAIL_ADDRESS); em.text = _email
			_btn("إرسال رمز التحقق", func():
				_email = em.text
				var r: Dictionary = await account.request_reset(em.text)
				if r.has("error"): _status(r.error, true)
				else: show_screen("reset2"))
			_btn("رجوع", func(): show_screen("login"), false)
			_status_label()
		"reset2":
			_title("أدخل الرمز")
			var l := Label.new(); l.text = "إذا كان البريد مسجّلاً، وصلك رمز من 6 أرقام (صالح 15 دقيقة)"
			l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.add_theme_font_size_override("font_size", 19); box.add_child(l)
			var code := _field("الرمز", false, LineEdit.KEYBOARD_TYPE_NUMBER); code.max_length = 6
			var pw := _field("كلمة المرور الجديدة", true, LineEdit.KEYBOARD_TYPE_PASSWORD)
			_btn("تغيير كلمة المرور", func():
				var r: Dictionary = await account.confirm_reset(_email, code.text, pw.text)
				pw.text = ""; _result(r))
			_btn("رجوع", func(): show_screen("login"), false)
			_status_label()
		"character":
			_title("إنشاء الشخصية")
			var nm := _field("اسم الشخصية (3 إلى 20 حرفاً)")
			nm.max_length = 20
			var row := HBoxContainer.new(); box.add_child(row)
			for g in [["m", "ذكر"], ["f", "أنثى"]]:
				var b := Button.new(); b.text = g[1]; b.toggle_mode = true; b.button_pressed = _gender == g[0]
				b.custom_minimum_size = Vector2(0, 64); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				b.pressed.connect(func(): _gender = g[0]; show_screen("character"))
				row.add_child(b)
			var row2 := HBoxContainer.new(); box.add_child(row2)
			var prev := Button.new(); prev.text = "السابق"; prev.custom_minimum_size = Vector2(150, 64); row2.add_child(prev)
			var lab := Label.new(); lab.text = "الشكل %d / %d" % [_model_i + 1, main.CHARS.size()]
			lab.size_flags_horizontal = Control.SIZE_EXPAND_FILL; lab.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; row2.add_child(lab)
			var nxt := Button.new(); nxt.text = "التالي"; nxt.custom_minimum_size = Vector2(150, 64); row2.add_child(nxt)
			prev.pressed.connect(func(): _pick_model(-1); lab.text = "الشكل %d / %d" % [_model_i + 1, main.CHARS.size()])
			nxt.pressed.connect(func(): _pick_model(1); lab.text = "الشكل %d / %d" % [_model_i + 1, main.CHARS.size()])
			_btn("ابدأ اللعب", func():
				var r: Dictionary = await account.create_character(nm.text, _gender, _model_i)
				_result(r))
			_status_label()

func _pick_model(step: int) -> void:
	# preview on the real player avatar behind the panel (later: a turntable camera on the left half of the screen)
	_model_i = posmod(_model_i + step, main.CHARS.size())
	main.char_i = _model_i
	main.set_model(main.CHARS[_model_i])
