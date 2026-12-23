# jobs_hud.gd - minimal jobs/EMS HUD drawn INTO main.gd's existing Hud control (same palette as the lift menu).
# No game logic here: it only reads the bridge and calls bridge/EmsJob actions. Draw calls must happen from the
# Hud's _draw() (bridge.draw(self)). Touch: bridge.touch(e) at the top of main.gd _input().
# Elements: job chip (top centre), money (top right), call card (+ accept / decline), treatment step buttons
# (hold step_hold_s), reception menu, context button in the "enter" slot, toasts, map markers.
extends RefCounted

const EmsJob := preload("res://jobs/ems_job.gd")
const JobSystem := preload("res://jobs/job_system.gd")

const C_DARK := Color(0.08, 0.09, 0.1, 0.62)
const C_RING := Color(1, 1, 1, 0.28)
const C_GOLD := Color(1, 0.78, 0.25, 0.55)
const C_TEAL := Color(0.16, 0.45, 0.55, 0.85)
const C_RED := Color(0.72, 0.12, 0.14, 0.88)
const C_GREY := Color(0.3, 0.3, 0.3, 0.5)

var b                                # jobs_bridge.gd
var font: Font = null
var toasts: Array = []               # [[text, seconds_left]]
var hold: Dictionary = {}            # {"touch": idx, "step": id, "t": 0.0, "rect": Rect2}
var _rects: Dictionary = {}          # action name -> Rect2 (rebuilt every draw, used by touch)
var _vs := Vector2(1280, 720)
var v2 := false                      # HUD v2 (res://ui/hud_v2.gd) draws money, job status and the context chip itself

func _init(bridge) -> void:
	b = bridge

func _font() -> Font:
	if font == null:
		var path := "res://fonts/IBMPlexSansArabic-Bold.ttf"
		font = load(path) if ResourceLoader.exists(path) else ThemeDB.fallback_font
	return font

var toast_sink: Callable = Callable()   # set by bridge.set_toast_sink(): UI kit toasts replace ours

func toast(text: String, kind: StringName = &"info") -> void:
	if text == "": return
	if toast_sink.is_valid(): toast_sink.call(text, kind); return
	toasts.append([text, 3.0])
	if toasts.size() > 3: toasts.pop_front()

func tick(dt: float, _cx) -> void:
	for t in toasts: t[1] = float(t[1]) - dt
	toasts = toasts.filter(func(t: Array) -> bool: return float(t[1]) > 0.0)
	if not hold.is_empty():
		if b.ems.state(b.PID) != EmsJob.S.TREATING: hold = {}; return
		hold["t"] = float(hold["t"]) + dt
		if float(hold["t"]) >= float(b.ems_cfg.get("treatment", {}).get("step_hold_s", 1.1)):
			b.ems.press_step(b.PID, String(hold["step"]))
			hold = {}

static func mmss(s: float) -> String:
	var t := maxi(0, int(ceil(s)))
	return "%02d:%02d" % [t / 60, t % 60]

static func money_text(v: int) -> String:
	var s := str(absi(v)); var out := ""
	while s.length() > 3: out = "," + s.right(3) + out; s = s.left(s.length() - 3)
	return ("-" if v < 0 else "") + s + out

# ------------------------------------------------------------------ markers for minimap / full map
# [{pos: Vector3, color: Color, kind: String}]
func markers(cx) -> Array:
	var out: Array = []
	var jd: Dictionary = b.jobs.job_def(b.JOB)
	out.append({"pos": JobSystem.vec3(jd.get("licence", {}).get("pos")), "color": Color(0.2, 0.8, 0.4), "kind": "job"})
	if b.jobs.has_licence(b.PID, b.JOB):
		out.append({"pos": JobSystem.vec3(jd.get("duty_point", {}).get("pos")), "color": Color(0.2, 0.8, 0.4), "kind": "duty"})
		if b.jobs.is_on_duty(b.PID, b.JOB):
			out.append({"pos": JobSystem.vec3(b.ems_cfg.get("mmu_point", {}).get("pos")), "color": Color(0.2, 0.8, 0.4), "kind": "mmu"})
	var tg: Dictionary = b.ems.target(b.PID, cx.pos)
	if not tg.is_empty():
		out.append({"pos": tg["pos"], "color": Color(1, 0.2, 0.2) if tg["kind"] == "patient" else Color(0.25, 0.55, 1.0), "kind": tg["kind"]})
	if cx.has_vehicle and not cx.in_vehicle:
		out.append({"pos": cx.vehicle_pos, "color": Color(1, 1, 1), "kind": "ambulance"})
	return out

static func draw_marker(canvas: CanvasItem, p: Vector2, mk: Dictionary, s := 7.0) -> void:
	var col: Color = mk["color"]
	if mk["kind"] in ["patient", "er"]:
		var pulse := 1.0 + 0.25 * sin(Time.get_ticks_msec() / 160.0)
		canvas.draw_circle(p, s * 1.6 * pulse, Color(col, 0.3))
	canvas.draw_circle(p, s, col)
	canvas.draw_rect(Rect2(p - Vector2(s * 0.6, s * 0.18), Vector2(s * 1.2, s * 0.36)), Color.WHITE)
	canvas.draw_rect(Rect2(p - Vector2(s * 0.18, s * 0.6), Vector2(s * 0.36, s * 1.2)), Color.WHITE)

# ------------------------------------------------------------------ drawing
func _panel(c: CanvasItem, r: Rect2, col: Color) -> void:
	c.draw_rect(r, col); c.draw_rect(r, Color(1, 1, 1, 0.3), false, 2.0)

func _text(c: CanvasItem, r: Rect2, t: String, size := 22, col := Color.WHITE) -> void:
	var f := _font()
	var y := r.position.y + (r.size.y + f.get_ascent(size) - f.get_descent(size)) / 2.0
	c.draw_string(f, Vector2(r.position.x, y), t, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, size, col)

func _button(c: CanvasItem, name: String, r: Rect2, t: String, col := C_TEAL, size := 22) -> void:
	_panel(c, r, col); _text(c, r, t, size); _rects[name] = r

func draw(c: CanvasItem, cx) -> void:
	_rects.clear()
	_vs = c.get_viewport_rect().size if c.is_inside_tree() else _vs
	var vs := _vs
	var main = b.main
	if main.map_full: return
	var js = b.jobs; var pid: String = b.PID; var job: String = b.JOB
	# money
	if not v2: _text(c, Rect2(vs.x - 330, 12, 230, 34), "%s %s" % [money_text(js.money(pid)), js._d("currency_ar", "دج")], 24, Color(0.9, 1, 0.9))
	# job chip
	if js.has_licence(pid, job) and not v2:
		var rn: String = js.rank_name(job, js.rank(pid, job), js.is_female(pid))
		var t := rn + " · خارج المناوبة"; var dot := Color(0.6, 0.6, 0.6)
		if js.is_on_duty(pid, job):
			if js.is_pay_paused(pid): t = rn + " · متوقف (عدم نشاط)"; dot = Color(1, 0.6, 0.1)
			else: t = rn + " · الراتب بعد " + mmss(js.pay_remaining_s(pid)); dot = Color(0.2, 0.85, 0.4)
		var r := Rect2(vs.x / 2 - 210, 10, 420, 38)
		_panel(c, r, C_DARK); c.draw_circle(r.position + Vector2(r.size.x - 20, 19), 7, dot); _text(c, r.grow_individual(0, 0, -30, 0), t, 20)
	# call card
	var st: int = b.ems.state(pid)
	var call: Dictionary = b.ems.current_call(pid)
	if st != EmsJob.S.NONE and not call.is_empty():
		var tg: Dictionary = b.ems.target(pid, cx.pos)
		var r2 := Rect2(vs.x / 2 - 240, 56, 480, 44)
		var line := ""
		match st:
			EmsJob.S.OFFERED: line = "نداء: %s · %d م · %s" % [call["name_ar"], int(tg.get("dist", 0)), mmss(float(call["offer_left"]))]
			EmsJob.S.TRANSPORT: line = "إلى الاستعجالات · %d م · %s" % [int(tg.get("dist", 0)), ("متأخر" if call["late"] else mmss(float(call["time_left"])))]
			_: line = "%s · %d م · %s" % [call["name_ar"], int(tg.get("dist", 0)), mmss(float(call["time_left"]))]
		_panel(c, r2, C_RED); _text(c, r2, line, 21)
		if st == EmsJob.S.OFFERED:
			_button(c, "accept", Rect2(vs.x / 2 - 240, 106, 235, 52), "قبول النداء", Color(0.15, 0.55, 0.3, 0.9))
			_button(c, "decline", Rect2(vs.x / 2 + 5, 106, 235, 52), "رفض", C_GREY)
	# treatment overlay
	if st == EmsJob.S.TREATING:
		var steps: Array = call["steps"]; var opts: Array = call["options"]
		var top := Rect2(vs.x / 2 - 300, vs.y - 285, 600, 40)
		_panel(c, top, C_DARK); _text(c, top, "%s · الخطوة %d من %d" % [call["name_ar"], int(call["done"]) + 1, steps.size()], 21)
		var w := 210.0; var gap := 12.0
		var x0 := vs.x / 2 - (opts.size() * w + (opts.size() - 1) * gap) / 2
		for i in opts.size():
			var rr := Rect2(x0 + i * (w + gap), vs.y - 235, w, 70)
			_button(c, "step:" + String(opts[i]), rr, b.ems.step_label(String(opts[i])), C_TEAL, 19)
			if not hold.is_empty() and hold["step"] == opts[i]:
				var k := clampf(float(hold["t"]) / float(b.ems_cfg.get("treatment", {}).get("step_hold_s", 1.1)), 0.0, 1.0)
				c.draw_rect(Rect2(rr.position + Vector2(0, rr.size.y - 8), Vector2(rr.size.x * k, 8)), Color(0.3, 0.95, 0.4))
		_button(c, "cancel_treat", Rect2(vs.x / 2 + 310, vs.y - 285, 40, 40), "×", C_RED, 26)
	# reception menu
	if b.menu_open:
		var items: Array = b.menu_items()
		var r0 := Rect2(vs.x / 2 - 190, vs.y / 2 - 40 * items.size() - 30, 380, 74)
		_panel(c, Rect2(r0.position - Vector2(14, 56), Vector2(r0.size.x + 28, 86 * items.size() + 66)), Color(0.05, 0.07, 0.09, 0.82))
		_text(c, Rect2(r0.position - Vector2(0, 50), Vector2(r0.size.x, 40)), String(b.jobs.job_def(job).get("licence", {}).get("label_ar", "")), 26)
		for i in items.size():
			var ri := Rect2(r0.position + Vector2(0, i * 86), r0.size)
			if String(items[i][1]) == "": _panel(c, ri, C_DARK); _text(c, ri, String(items[i][0]), 20)
			else: _button(c, "menu:" + String(items[i][1]), ri, String(items[i][0]), C_RED if String(items[i][1]) == "quit_yes" else C_TEAL)
	# context button in main's "enter" slot (car and lift keep priority there)
	var label: String = b.context_label(cx)
	var slot_free: bool = not main.near_car() and main.near_lift() == 0
	if label != "" and slot_free and st != EmsJob.S.TREATING and not v2:
		var p: Vector2 = main.btn_pos("enter")
		c.draw_circle(p, 40, C_GOLD); c.draw_arc(p, 40, 0, TAU, 48, C_RING, 2.0, true)
		c.draw_rect(Rect2(p - Vector2(16, 5), Vector2(32, 10)), Color.WHITE); c.draw_rect(Rect2(p - Vector2(5, 16), Vector2(10, 32)), Color.WHITE)
		var lr := Rect2(p.x - 130, p.y + 44, 260, 30)
		_panel(c, lr, C_DARK); _text(c, lr, label, 17)
		_rects["context"] = Rect2(p - Vector2(44, 44), Vector2(88, 88))
	# toasts
	for i in toasts.size():
		var tr := Rect2(vs.x / 2 - 260, 170 + i * 46, 520, 40)
		_panel(c, tr, Color(0.05, 0.07, 0.09, 0.8 * clampf(float(toasts[i][1]), 0.0, 1.0))); _text(c, tr, String(toasts[i][0]), 20)

# ------------------------------------------------------------------ touch. Returns true when consumed.
func touch(e: InputEvent) -> bool:
	if b.main == null or b.main.map_full: return false
	if e is InputEventScreenTouch:
		var st := e as InputEventScreenTouch
		if not st.pressed:
			if not hold.is_empty() and int(hold["touch"]) == st.index: hold = {}; return true
			return false
		return press_at(st.position, st.index)
	if e is InputEventScreenDrag and not hold.is_empty() and int(hold["touch"]) == (e as InputEventScreenDrag).index:
		if not (hold["rect"] as Rect2).has_point((e as InputEventScreenDrag).position): hold = {}
		return true
	return false

# also used by tests (no real touch needed)
func press_at(pos: Vector2, index := 0) -> bool:
	for name: String in _rects:
		var r: Rect2 = _rects[name]
		if not r.has_point(pos): continue
		if name == "accept": b.ems.accept_call(b.PID)
		elif name == "decline": b.ems.decline_call(b.PID)
		elif name == "cancel_treat": b.ems.cancel_treatment(b.PID); hold = {}
		elif name.begins_with("step:"): hold = {"touch": index, "step": name.substr(5), "t": 0.0, "rect": r}
		elif name.begins_with("menu:"): b.menu_do(name.substr(5))
		elif name == "context": b.context_do()
		return true
	if b.menu_open: b.menu_do("close"); return true      # tap outside closes the menu
	return false
