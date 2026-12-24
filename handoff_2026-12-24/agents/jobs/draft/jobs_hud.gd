# jobs_hud.gd - HUD drawing + touch for jobs (Godot 4.8). DRAFT.
# Intended location: res://jobs/jobs_hud.gd. Not a Control: it draws INTO main.gd's Hud (one CanvasItem, one
# queue_redraw per frame, like the rest of the HUD) so the style stays identical: dark translucent circles,
# thin white rings, gold = active, teal = enabled, grey = locked, IBM Plex Sans Arabic for Arabic text.
#   Hud._draw():      main.jobs_hud.draw(self)               (after lift_menu_draw / before the map check)
#   Hud.minimap():    main.jobs_hud.draw_markers(self, to_mini, r)
#   Hud.full_map():   main.jobs_hud.draw_markers(self, <world->screen>, Rect2(), true)
#   main._input():    if jobs_hud.touch(e): return            (first thing for InputEventScreenTouch when not map_full)
extends RefCounted

const D := preload("res://jobs/jobs_data.gd")

var main
var jobs
var font: Font
var toasts: Array = []          # [[text, time_left]]
var _hold_index := -1           # touch index holding a treatment step

const C_PANEL := Color(0.05, 0.07, 0.09, 0.82)
const C_BTN := Color(0.16, 0.45, 0.55, 0.85)
const C_LOCK := Color(0.3, 0.3, 0.3, 0.5)
const C_GOLD := Color(1, 0.78, 0.25, 0.55)
const C_LINE := Color(1, 1, 1, 0.35)
const C_RED := Color(0.85, 0.16, 0.18)

func _init(m, j) -> void:
	main = m; jobs = j
	font = load("res://fonts/IBMPlexSansArabic-Bold.ttf")
	jobs.toast.connect(func(t: String): toasts.append([t, 3.2]))

func vs() -> Vector2:
	return main.get_viewport().get_visible_rect().size

# ---------------------------------------------------------------- what the context button would do now
# Priority (same slot as car / lift, btn_pos("enter")): car > lift > treatment > job point
func context() -> Dictionary:
	if main.near_car() or main.near_lift() != 0 or not jobs.activities.treat.is_empty(): return {}
	if jobs.on_duty and not jobs.activities.near_patient().is_empty(): return {"act": "treat_patient", "label": "علاج المريض", "icon": "cross"}
	if jobs.on_duty and jobs.activities.near_call(): return {"act": "treat_call", "label": "إسعاف المصاب", "icon": "cross"}
	var p: String = jobs.near_point()
	if p != "": return {"act": "point", "point": p, "label": D.POINTS[p].label, "icon": D.POINTS[p].icon}
	return {}

# ================================================================ draw
func draw(h: CanvasItem) -> void:
	var dt: float = main.get_process_delta_time()
	if main.map_full: return
	_money(h)
	if jobs.employed(): _job_chip(h)
	if not jobs.activities.ecall.is_empty(): _call_card(h)
	if not main.in_car:
		var c := context()
		if not c.is_empty(): _context_btn(h, c)
	if jobs.menu != "": _menu(h)
	if not jobs.activities.treat.is_empty(): _treat(h)
	_toasts(h, dt)

func _panel(h: CanvasItem, r: Rect2, col := C_PANEL) -> void:
	h.draw_rect(r, col); h.draw_rect(r, C_LINE, false, 2.0)

func _text(h: CanvasItem, s: String, center: Vector2, size: int, col := Color.WHITE, width := -1.0) -> void:
	# centred Arabic text (TextServer shapes and orders RTL by itself, as in lift_menu_draw)
	var w := font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	if width > 0: w = min(w, width)
	h.draw_string(font, center + Vector2(-w / 2, size * 0.35), s, HORIZONTAL_ALIGNMENT_LEFT, width, size, col)

func _money(h: CanvasItem) -> void:
	var s := "%s دج" % _thousands(jobs.money)
	var r := Rect2(Vector2(vs().x - 250, 12), Vector2(160, 40))     # left of the camera/character buttons column
	_panel(h, r, Color(0.05, 0.07, 0.09, 0.55))
	_text(h, s, r.get_center(), 22, Color(0.75, 1.0, 0.75))

func _job_chip(h: CanvasItem) -> void:
	var r := Rect2(Vector2(vs().x / 2 - 190, 10), Vector2(380, 44))
	_panel(h, r, Color(0.05, 0.07, 0.09, 0.62))
	var dot := Color(0.3, 0.9, 0.4) if jobs.on_duty else Color(0.6, 0.6, 0.6)
	if jobs.afk(): dot = Color(1, 0.7, 0.2)
	h.draw_circle(r.position + Vector2(r.size.x - 22, 22), 7, dot)
	var s: String = jobs.rank_name()
	if jobs.on_duty:
		var t := int(jobs.pay_left())
		s += "  ·  " + ("متوقف (عدم نشاط)" if jobs.afk() else "الراتب بعد %02d:%02d" % [t / 60, t % 60])
	else:
		s += "  ·  خارج المناوبة"
	_text(h, s, r.get_center() - Vector2(10, 0), 19)

func _call_card(h: CanvasItem) -> void:
	var c: Dictionary = jobs.activities.ecall
	var r := Rect2(Vector2(vs().x / 2 - 190, 60), Vector2(380, 44))
	_panel(h, r, Color(0.45, 0.05, 0.06, 0.75))
	var me: Vector3 = main.car.global_position if main.in_car else main.player.global_position
	var target: Vector3 = c.pos if c.state == "go" else main.HOSP_POS + D.ER_DROP[0]
	var t := int(c.t_left)
	var what: String = ("نداء: " + c.case.name) if c.state == "go" else "إلى الاستعجالات"
	_text(h, "%s  ·  %d م  ·  %02d:%02d" % [what, int(me.distance_to(target)), t / 60, t % 60], r.get_center(), 19)

func _context_btn(h: CanvasItem, c: Dictionary) -> void:
	var p: Vector2 = main.btn_pos("enter")
	h.draw_circle(p, 40, Color(0.08, 0.09, 0.1, 0.38)); h.draw_arc(p, 40, 0, TAU, 48, Color(1, 1, 1, 0.28), 2.0, true)
	match c.icon:
		"cross", "ambulance":
			h.draw_rect(Rect2(p + Vector2(-5, -17), Vector2(10, 34)), Color.WHITE)
			h.draw_rect(Rect2(p + Vector2(-17, -5), Vector2(34, 10)), Color.WHITE)
		"locker":
			h.draw_rect(Rect2(p + Vector2(-12, -18), Vector2(24, 36)), Color.WHITE, false, 3)
			h.draw_line(p + Vector2(0, -18), p + Vector2(0, 18), Color.WHITE, 2)
			h.draw_circle(p + Vector2(-4, 0), 2.5, Color.WHITE); h.draw_circle(p + Vector2(4, 0), 2.5, Color.WHITE)
		_:   # desk / clipboard
			h.draw_rect(Rect2(p + Vector2(-13, -16), Vector2(26, 34)), Color.WHITE, false, 3)
			h.draw_rect(Rect2(p + Vector2(-6, -20), Vector2(12, 7)), Color.WHITE)
			for k in 3: h.draw_line(p + Vector2(-7, -6 + k * 8), p + Vector2(7, -6 + k * 8), Color.WHITE, 2.5)
	_text(h, c.label, p + Vector2(0, 58), 16, Color(1, 1, 1, 0.9), 220)

# ---- job point menu: same geometry and colours as the lift menu (main.lift_btn_rect)
func menu_rect(i: int) -> Rect2:
	return main.lift_btn_rect(i)

func _menu(h: CanvasItem) -> void:
	if jobs.menu.begins_with("info_"): _info(h); return
	var items: Array = jobs.menu_items(jobs.menu)
	if items.is_empty(): return
	var r0 := menu_rect(0)
	_panel(h, Rect2(r0.position - Vector2(14, 56), Vector2(r0.size.x + 28, 88 * items.size() + 64)))
	_text(h, D.POINTS[jobs.menu].label, r0.position + Vector2(r0.size.x / 2, -26), 26)
	for i in items.size():
		var r := menu_rect(i)
		h.draw_rect(r, C_BTN if items[i][2] else C_LOCK); h.draw_rect(r, C_LINE, false, 2.0)
		_text(h, items[i][1], r.get_center(), 22, Color.WHITE, r.size.x - 20)

func _info(h: CanvasItem) -> void:
	var v := vs(); var r := Rect2(Vector2(v.x / 2 - 300, 70), Vector2(600, v.y - 140))
	_panel(h, r)
	var y := r.position.y + 40
	if jobs.menu == "info_ranks":
		_text(h, "رتب المستشفى", Vector2(r.get_center().x, y), 26); y += 50
		for i in D.RANKS.size():
			var rk: Dictionary = D.RANKS[i]
			var col := C_GOLD if i == jobs.rank else Color(1, 1, 1, 0.08)
			h.draw_rect(Rect2(Vector2(r.position.x + 20, y - 20), Vector2(r.size.x - 40, 40)), col)
			var need := "بالتعيين" if int(rk.xp) < 0 else "%d خبرة" % int(rk.xp)
			_text(h, "%s  ·  %d دج للراتب  ·  %s" % [D.rank_name(i, jobs.female), int(rk.salary), need], Vector2(r.get_center().x, y), 20)
			y += 46
	else:
		var st: Dictionary = jobs.stats
		_text(h, "سجلي في المستشفى", Vector2(r.get_center().x, y), 26); y += 56
		var nx := D.xp_for_next(jobs.rank)
		for line in ["الرتبة: " + jobs.rank_name(), "الخبرة: %d%s" % [jobs.xp, (" / %d" % nx) if nx > 0 else ""],
				"المرضى المعالَجون: %d" % int(st.get("patients", 0)), "نداءات الإسعاف: %d" % int(st.get("calls", 0)),
				"الرواتب المستلمة: %d" % int(st.get("paychecks", 0))]:
			_text(h, line, Vector2(r.get_center().x, y), 21); y += 42
	_close_x(h, r)

func _close_x(h: CanvasItem, r: Rect2) -> void:
	var xc := r.position + Vector2(30, 30)
	h.draw_circle(xc, 22, Color(0, 0, 0, 0.6))
	h.draw_line(xc + Vector2(-8, -8), xc + Vector2(8, 8), Color.WHITE, 3); h.draw_line(xc + Vector2(8, -8), xc + Vector2(-8, 8), Color.WHITE, 3)

# ---- treatment overlay: options as big buttons in a row near the bottom (thumbs), hold to perform
func treat_rect(i: int, n: int) -> Rect2:
	var v := vs(); var w := 200.0; var gap := 14.0
	var x0 := v.x / 2 - (n * w + (n - 1) * gap) / 2
	return Rect2(Vector2(x0 + i * (w + gap), v.y - 190), Vector2(w, 96))

func treat_panel() -> Rect2:
	var v := vs(); return Rect2(Vector2(v.x / 2 - 470, v.y - 300), Vector2(940, 230))

func _treat(h: CanvasItem) -> void:
	var t: Dictionary = jobs.activities.treat
	var p := treat_panel(); _panel(h, p)
	_text(h, "%s  ·  الخطوة %d من %d" % [t.case.name, int(t.done) + 1, t.case.steps.size()], Vector2(p.get_center().x, p.position.y + 34), 24)
	var n: int = t.options.size()
	for i in n:
		var r := treat_rect(i, n)
		h.draw_rect(r, C_GOLD if int(t.hold) == i else C_BTN); h.draw_rect(r, C_LINE, false, 2.0)
		_text(h, D.STEPS[t.options[i]], r.get_center(), 19, Color.WHITE, r.size.x - 12)
		if int(t.hold) == i:
			var k: float = clamp(float(t.hold_t) / D.STEP_HOLD, 0.0, 1.0)
			h.draw_rect(Rect2(r.position + Vector2(0, r.size.y - 8), Vector2(r.size.x * k, 8)), Color(0.3, 0.9, 0.4))
	# finished steps as ticks along the top of the panel
	for k in t.case.steps.size():
		var c := Vector2(p.position.x + 40 + k * 34, p.position.y + 34)
		h.draw_circle(c, 11, Color(0.3, 0.9, 0.4) if k < int(t.done) else Color(1, 1, 1, 0.2))
	_close_x(h, Rect2(p.position + Vector2(p.size.x - 60, 0), Vector2(60, 60)))

func _toasts(h: CanvasItem, dt: float) -> void:
	if toasts.is_empty(): return
	toasts[0][1] -= dt
	if toasts[0][1] <= 0.0: toasts.pop_front(); return
	var a: float = clamp(toasts[0][1] / 0.4, 0.0, 1.0)
	var s: String = toasts[0][0]
	var w: float = font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x + 40
	var r := Rect2(Vector2(vs().x / 2 - w / 2, vs().y * 0.2), Vector2(w, 48))
	h.draw_rect(r, Color(0.05, 0.07, 0.09, 0.8 * a))
	_text(h, s, r.get_center(), 22, Color(1, 1, 1, a))

# ---------------------------------------------------------------- map markers (minimap + full map)
func draw_markers(h: CanvasItem, to_screen: Callable, clip: Rect2, big := false) -> void:
	var s := 12.0 if big else 8.0
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 220.0)
	for mk in jobs.activities.markers():
		var p: Vector2 = to_screen.call(mk.pos)
		if clip.size.x > 0: p = p.clamp(clip.position + Vector2(12, 12), clip.end - Vector2(12, 12))   # stick to the edge
		match mk.kind:
			"call", "patient", "er":
				var col := C_RED if mk.kind != "er" else Color(0.2, 0.55, 0.95)
				h.draw_circle(p, s * (1.6 + pulse * 0.6), Color(col, 0.25))
				h.draw_circle(p, s, col); h.draw_arc(p, s, 0, TAU, 24, Color.WHITE, 1.5, true)
				h.draw_rect(Rect2(p + Vector2(-s * 0.18, -s * 0.6), Vector2(s * 0.36, s * 1.2)), Color.WHITE)
				h.draw_rect(Rect2(p + Vector2(-s * 0.6, -s * 0.18), Vector2(s * 1.2, s * 0.36)), Color.WHITE)
			_:
				if not big and mk.kind != "point_reception": continue          # minimap: only the job ad, less clutter
				h.draw_circle(p, s * 0.8, Color(0.15, 0.6, 0.35)); h.draw_arc(p, s * 0.8, 0, TAU, 24, Color.WHITE, 1.5, true)
		if big and main.map_zoom > 1.6: h.draw_string(font, p + Vector2(-46, s + 22), mk.label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color.WHITE)

# ================================================================ touch: returns true if the touch was used
func touch(e: InputEventScreenTouch) -> bool:
	var act = jobs.activities
	if not e.pressed:
		if e.index == _hold_index: act.release_step(); _hold_index = -1; return true
		return false
	var pos := e.position
	if not act.treat.is_empty():
		var n: int = act.treat.options.size()
		for i in n:
			if treat_rect(i, n).has_point(pos): act.press_step(i); _hold_index = e.index; return true
		var p := treat_panel()
		if pos.distance_to(p.position + Vector2(p.size.x - 30, 30)) < 30: act.cancel_treat(); return true
		return p.has_point(pos)                     # touches on the panel do not move the camera
	if jobs.menu.begins_with("info_"):
		jobs.menu = ""; return true
	if jobs.menu != "":
		var items: Array = jobs.menu_items(jobs.menu)
		for i in items.size():
			if menu_rect(i).has_point(pos):
				if items[i][2]: jobs.do_action(items[i][0])
				return true
		jobs.menu = ""; return true
	if main.in_car: return false
	var c := context()
	if not c.is_empty() and pos.distance_to(main.btn_pos("enter")) < 44:
		match c.act:
			"treat_patient": act.start_treat("patient")
			"treat_call": act.start_treat("call")
			"point": jobs.menu = c.point
		return true
	return false

static func _thousands(n: int) -> String:
	var s := str(abs(n)); var out := ""
	while s.length() > 3: out = "," + s.substr(s.length() - 3) + out; s = s.substr(0, s.length() - 3)
	return ("-" if n < 0 else "") + s + out
