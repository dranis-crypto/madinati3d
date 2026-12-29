# hud_v2.gd - Madinati3D HUD "UX v2" (spec: agents/ux/UX.md v2, mockups 01, 02, 07).
# Draws INTO main.gd's Hud control: main's Hud._draw() calls hud2.draw(self) and returns.
# Display only: no game state is owned here. Actions call main's existing functions
# (toggle_car, sit_toggle, door_toggle, lift menu flag, jobs_bridge.context_do).
# Geometry is the 1280x720 design canvas, anchored to corners (stretch "expand": vs may be wider).
extends RefCounted

# ---- v2 palette (UX.md 2.2)
const GLASS := Color(14 / 255.0, 16 / 255.0, 19 / 255.0, 0.62)       # no real blur: tint fallback (UX 12), a bit denser than 0.59
const GLASS_PANEL := Color(14 / 255.0, 16 / 255.0, 19 / 255.0, 0.86)
const HAIR := Color(1, 1, 1, 0.11)
const HILITE := Color(1, 1, 1, 0.09)
const SOLID := Color8(0x1E, 0x22, 0x26)
const ACC := Color8(0x2E, 0xC4, 0xD6)
const ACC_DEEP := Color8(0x0F, 0x5F, 0x69)
const GOLD := Color8(0xDE, 0xB8, 0x5C)
const RED := Color8(0xCC, 0x40, 0x40)
const TXT := Color8(0xF2, 0xF5, 0xF7)
const TXT2 := Color8(0xA0, 0xAA, 0xB2)
const INK := Color8(0x08, 0x14, 0x18)
const SHADOW := Color(0, 0, 0, 0.31)

const FONT_DIR := "res://fonts/IBMPlexSansArabic-%s.ttf"
const MAP_SPAN_WALK := 420.0
const MAP_SPAN_FAST := 600.0       # above 40 km/h

var main                                    # main.gd (untyped: it is the scene root script)
var f_reg: Font; var f_med: Font; var f_sb: Font; var f_bold: Font
var n_sb: Font                              # SemiBold with tabular numerals (money, speed, distances)
var n_reg: Font
var _boxes := {}
var _circle := PackedVector2Array()         # unit circle, 64 points

# animated values
var money_shown := -1.0
var money_target := 0
var money_from := 0.0
var money_t := 1.0
var speed_arc := 0.0
var speed_txt := 0
var speed_tick := 0.0
var map_span := MAP_SPAN_WALK

# current contextual action (rebuilt every draw; read by do_action / hit)
var action := {}                            # {kind, label, sub, icon, locked, target: Vector3}
var chip_rect := Rect2()


func _init(p_main) -> void:
	main = p_main
	f_bold = _load_font("Bold")
	f_reg = _load_font("Regular", f_bold); f_med = _load_font("Medium", f_bold); f_sb = _load_font("SemiBold", f_bold)
	n_sb = _tnum(f_sb); n_reg = _tnum(f_reg)
	for i in 64: _circle.append(Vector2.from_angle(TAU * i / 64.0))


func _load_font(w: String, fallback: Font = null) -> Font:
	var p := FONT_DIR % w
	if ResourceLoader.exists(p): return load(p) as Font
	return fallback if fallback != null else ThemeDB.fallback_font


func _tnum(base: Font) -> Font:                          # tabular figures: numbers do not "dance" while changing
	var v := FontVariation.new(); v.base_font = base
	var ts := TextServerManager.get_primary_interface()
	v.opentype_features = {ts.name_to_tag("tnum"): 1}
	return v


func t(s: String) -> String:                             # every visible string goes through the translation server
	return TranslationServer.translate(s)


# =====================================================================  primitives
func _box(key: String, bg: Color, radius: float, border := HAIR, shadow := true) -> StyleBoxFlat:
	var k := "%s|%s|%s|%s|%s" % [key, bg.to_html(), radius, border.to_html(), shadow]
	if not _boxes.has(k):
		var b := StyleBoxFlat.new()
		b.bg_color = bg; b.set_corner_radius_all(int(radius)); b.anti_aliasing = true
		b.corner_detail = 12
		if border.a > 0.0: b.border_color = border; b.set_border_width_all(1)
		if shadow: b.shadow_color = SHADOW; b.shadow_size = 14; b.shadow_offset = Vector2(0, 6)
		_boxes[k] = b
	return _boxes[k]


func glass_rect(c: CanvasItem, r: Rect2, radius: float, active := false, tint := GLASS) -> void:
	c.draw_style_box(_box("g", Color(ACC_DEEP, 0.78) if active else tint, radius, Color(ACC, 0.86) if active else HAIR), r)
	if not active:      # 1 px top highlight
		c.draw_line(r.position + Vector2(radius, 1.5), Vector2(r.end.x - radius, r.position.y + 1.5), HILITE, 1.0, true)


func glass_circle(c: CanvasItem, p: Vector2, r: float, active := false, tint := GLASS) -> void:
	glass_rect(c, Rect2(p - Vector2(r, r), Vector2(r, r) * 2.0), r, active, tint)
	if not active: c.draw_arc(p, r - 1.5, PI * 1.15, PI * 1.85, 24, HILITE, 1.0, true)


func text(c: CanvasItem, f: Font, pos: Vector2, s: String, size: int, col: Color, align := HORIZONTAL_ALIGNMENT_RIGHT, width := -1.0, shadow := false) -> float:
	# pos.x is the RIGHT edge for RIGHT, the centre for CENTER, the left edge for LEFT. Returns the width.
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var x := pos.x - w if align == HORIZONTAL_ALIGNMENT_RIGHT else (pos.x - w / 2.0 if align == HORIZONTAL_ALIGNMENT_CENTER else pos.x)
	if width > 0.0 and w > width:                        # too long: shrink to fit (localisation-safe)
		size = int(size * width / w); w = width
		x = pos.x - w if align == HORIZONTAL_ALIGNMENT_RIGHT else (pos.x - w / 2.0 if align == HORIZONTAL_ALIGNMENT_CENTER else pos.x)
	if shadow:          # soft text shadow on the 3D world (UX 2.3), no outline stroke
		c.draw_string(f, Vector2(x, pos.y + 2), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0, 0, 0, 0.32))
		c.draw_string(f, Vector2(x, pos.y + 1), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0, 0, 0, 0.5))
	c.draw_string(f, Vector2(x, pos.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)
	return w


func vscrim(c: CanvasItem, y0: float, y1: float, a0: float, a1: float, w: float) -> void:
	c.draw_polygon(PackedVector2Array([Vector2(0, y0), Vector2(w, y0), Vector2(w, y1), Vector2(0, y1)]),
		PackedColorArray([Color(0, 0, 0, a0), Color(0, 0, 0, a0), Color(0, 0, 0, a1), Color(0, 0, 0, a1)]))


# ---- line icon set (same paths as make_mockups.py icon(), 24-unit grid, 1.5 / 2 px stroke)
func icon(c: CanvasItem, name: String, p: Vector2, size: float, col := TXT) -> void:
	var k := size / 24.0
	var sw := 1.5 if size <= 28.0 else 2.0
	var L := func(pts: Array, closed := false) -> void:
		var a := PackedVector2Array()
		for q in pts: a.append(p + Vector2(q[0], q[1]) * k)
		if closed: a.append(a[0])
		c.draw_polyline(a, col, sw, true)
	var R := func(x0: float, y0: float, x1: float, y1: float, _r: float) -> void:
		L.call([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], true)
	var C := func(x: float, y: float, r: float, fill := false) -> void:
		if fill: c.draw_circle(p + Vector2(x, y) * k, r * k, col)
		else: c.draw_arc(p + Vector2(x, y) * k, r * k, 0, TAU, 32, col, sw, true)
	match name:
		"phone": R.call(-6.5, -10.5, 6.5, 10.5, 2.5); L.call([[-2, 7.5], [2, 7.5]])
		"camera": R.call(-10.5, -6, 3.5, 6, 2); L.call([[3.5, -2], [10, -5.5], [10, 5.5], [3.5, 2]])
		"jump": L.call([[-7, 1], [0, -6], [7, 1]]); L.call([[-7, 7.5], [7, 7.5]])
		"wheel": C.call(0, 0, 9.5); C.call(0, 0, 2.5); L.call([[-9.5, 0], [-2.5, 0]]); L.call([[2.5, 0], [9.5, 0]]); L.call([[0, 2.5], [0, 9.5]])
		"door": R.call(-6, -10, 6, 10, 1); C.call(3, 0.5, 1.1, true); L.call([[-9, 10], [9, 10]])
		"exit": L.call([[1, -9], [-8, -9], [-8, 9], [1, 9]]); L.call([[-3, 0], [9, 0]]); L.call([[5, -4], [9, 0], [5, 4]])
		"card": R.call(-10, -7, 10, 7, 1.5); R.call(2, -3, 7, 3, 0.8); L.call([[-7, -2], [-1, -2]]); L.call([[-7, 2], [-3, 2]])
		"seat": L.call([[-6, -9], [-6, 3], [7, 3]]); L.call([[-6, 3], [-6, 9]]); L.call([[7, 3], [7, 9]])
		"brief": R.call(-10, -5, 10, 8, 1.5); L.call([[-4, -5], [-4, -8], [4, -8], [4, -5]]); L.call([[-10, 1], [10, 1]])
		"x": L.call([[-6, -6], [6, 6]]); L.call([[6, -6], [-6, 6]])
		"lock":
			R.call(-6, -1, 6, 9, 1.5); c.draw_arc(p + Vector2(0, -4) * k, 4 * k, PI, TAU, 16, col, sw, true)
			L.call([[-4, -4], [-4, -1]]); L.call([[4, -4], [4, -1]])
		"cross": L.call([[-2.5, -9], [2.5, -9], [2.5, -2.5], [9, -2.5], [9, 2.5], [2.5, 2.5], [2.5, 9], [-2.5, 9], [-2.5, 2.5], [-9, 2.5], [-9, -2.5], [-2.5, -2.5]], true)
		"lift": R.call(-8, -10, 8, 10, 1.5); L.call([[-4, -2], [0, -6], [4, -2]]); L.call([[-4, 2], [0, 6], [4, 2]])
		"chev_l": L.call([[3, -7], [-4, 0], [3, 7]])
		"chev_r": L.call([[-3, -7], [4, 0], [-3, 7]])
		"plane": L.call([[0, -10], [1.6, -4], [9, 1], [9, 3], [1.6, 1], [1, 6], [4, 8.5], [4, 10], [0, 8.5], [-4, 10], [-4, 8.5], [-1, 6], [-1.6, 1], [-9, 3], [-9, 1], [-1.6, -4]], true)
		"up": L.call([[-7, 4], [0, -4], [7, 4]])
		"down": L.call([[-7, -4], [0, 4], [7, -4]])
		"fast": L.call([[-7, -6], [-1, 0], [-7, 6]]); L.call([[1, -6], [7, 0], [1, 6]])
		"land": L.call([[0, -9], [0, 4]]); L.call([[-5, -1], [0, 4], [5, -1]]); L.call([[-8, 9], [8, 9]])
		"user": C.call(0, -4, 4); L.call([[-8, 9], [-7, 4], [-3, 1.5], [3, 1.5], [7, 4], [8, 9]])
		"pin": L.call([[0, 9], [-6, 1], [-6.5, -3], [-4, -8], [0, -9.5], [4, -8], [6.5, -3], [6, 1]], true); C.call(0, -3, 2.2)


# =====================================================================  geometry (shared with main._input via hit())
func vsz() -> Vector2:
	return main.get_viewport().get_visible_rect().size


func btn_pos(n: String) -> Vector2:
	var vs := vsz()
	match n:
		"jump": return Vector2(vs.x - 112, vs.y - 112)
		"cam": return Vector2(vs.x - 92, 176)
		"char": return Vector2(vs.x - 92, 264)
		"fly": return Vector2(vs.x - 92, 344)
		"veh": return Vector2(vs.x - 92, 424)
		"fly_up": return Vector2(vs.x - 112, vs.y - 280)
		"fly_dn": return Vector2(vs.x - 112, vs.y - 112)
		"fly_land": return Vector2(vs.x - 280, vs.y - 280)
		"fly_fast": return Vector2(vs.x - 280, vs.y - 112)
		"phone": return Vector2(vs.x - 92, 68)
		"enter": return chip_rect.get_center() if chip_rect.size.x > 0 else Vector2(vs.x - 160, vs.y - 232)
		"act": return Vector2(vs.x - 160, vs.y - 232)
		"run": return Vector2(vs.x - 112, vs.y - 112)
		"c_left": return Vector2(160, vs.y - 128)
		"c_right": return Vector2(328, vs.y - 128)
		"c_exit": return Vector2(vs.x - 92, 296)
		"c_brake": return brake_rect().get_center()
		"c_gas": return gas_rect().get_center()
	return Vector2.ZERO


func phone_rect() -> Rect2: return Rect2(vsz().x - 136, 24, 88, 88)
func brake_rect() -> Rect2: var vs := vsz(); return Rect2(vs.x - 328, vs.y - 168, 136, 104)
func gas_rect() -> Rect2: var vs := vsz(); return Rect2(vs.x - 168, vs.y - 280, 120, 216)
func map_centre() -> Vector2: return Vector2(152, 128)
func joy_rest() -> Vector2: return Vector2(200, vsz().y - 184)


func minimap_hit(p: Vector2) -> bool:
	return p.distance_to(map_centre()) <= 104.0 + 8.0


func hit(n: String, p: Vector2) -> bool:
	# hit areas: visual + 8 px; neighbours split at their midpoint (UX 2.1)
	var vs := vsz()
	match n:
		"jump": return p.distance_to(btn_pos(n)) < 52 + 8
		"cam": return p.distance_to(btn_pos(n)) < 40 + 8
		"char": return p.distance_to(btn_pos(n)) < 32 + 8
		"fly": return p.distance_to(btn_pos(n)) < 32 + 8
		"veh": return p.distance_to(btn_pos(n)) < 32 + 8
		"fly_up", "fly_dn": return p.distance_to(btn_pos(n)) < 48 + 8
		"fly_land", "fly_fast": return p.distance_to(btn_pos(n)) < 40 + 8
		"phone": return phone_rect().grow(8).has_point(p)
		"enter": return not action.is_empty() and chip_rect.grow(8).has_point(p) and p.y < vs.y - 112 - 52 - 14
		"c_left": return p.distance_to(btn_pos(n)) < 64 + 8 and p.x < 244
		"c_right": return p.distance_to(btn_pos(n)) < 64 + 8 and p.x >= 244
		"c_brake": return brake_rect().grow(8).has_point(p) and p.x < vs.x - 180
		"c_gas": return gas_rect().grow(8).has_point(p) and p.x >= vs.x - 180
		"c_exit": return p.distance_to(btn_pos(n)) < 44 + 8
	return false


# =====================================================================  contextual action (one slot, UX 5)
func _job_target(pos: Vector3) -> Vector3:
	var best := Vector3.INF; var bd := 8.0
	if main.jobs_bridge:
		for mk in main.jobs_bridge.markers():
			var d: float = (mk.pos as Vector3).distance_to(pos)
			if d < bd: bd = d; best = mk.pos
	return best


func refresh_action() -> void:
	# same priority as main._input: car > lift > job context > sit > door. Nothing near -> no chip.
	action = {}
	var m = main
	if m.player == null or m.in_car or m.map_full or m.lift_menu or m.car_state != "" or m.get("fly") == true: return
	var me: Vector3 = m.player.global_position
	if m.near_car():
		action = {"kind": "car", "label": t("اركب السيارة"), "sub": t("سيارتك"), "icon": "wheel", "locked": false,
			"target": m.car.global_transform * m.DOOR + Vector3(0, 1.2, 0)}
		return
	var lv: int = m.near_lift()
	if lv != 0:
		action = {"kind": "lift", "label": t("المصعد"), "sub": t("اختر الطابق"), "icon": "lift", "locked": false, "target": Vector3.INF}
		return
	var code := ""
	if m.jobs_bridge and int(m.jobs_bridge.ems.state(m.jobs_bridge.PID)) != 3:     # 3 = EmsJob.S.TREATING (treatment overlay owns the screen)
		code = m.jobs_bridge.context_code()
	if code != "" and code != "treating":
		var sub := t("مهمة الإسعاف")
		var ic := "cross"
		if code == "menu": sub = t("شباك الرخص المهنية"); ic = "card"
		elif code.begins_with("duty"): sub = t("المناوبة"); ic = "brief"
		action = {"kind": "job", "label": m.jobs_bridge.context_label(), "sub": sub, "icon": ic, "locked": false, "target": _job_target(me)}
		return
	if m.can_sit_toggle():
		var sitting: bool = m.model.state == CharacterRig.S.SIT
		var s = m.nearest_seat()
		action = {"kind": "sit", "label": t("قف") if sitting else t("اجلس"), "sub": t("اترك المقعد") if sitting else t("مقعد"),
			"icon": "seat", "locked": false, "target": (s.global_position + Vector3(0, 1.2, 0)) if (s != null and not sitting) else Vector3.INF}
		return
	var di: int = m.near_door()
	if di >= 0:
		var d: Array = m.swing_doors[di]
		var locked: bool = m.jobs_bridge != null and not m.jobs_bridge.door_allowed(d[5])
		action = {"kind": "door", "label": t("أغلق الباب") if d[7] else t("افتح الباب"),
			"sub": t("خاص بالطاقم") if locked else t("باب"), "icon": "door", "locked": locked, "target": (d[3] as Vector3) + Vector3(0, 1.2, 0)}


func do_action() -> void:
	var m = main
	match String(action.get("kind", "")):
		"car": m.toggle_car()
		"lift": m.lift_menu = not m.lift_menu
		"job": m.jobs_bridge.context_do()
		"sit": m.sit_toggle()
		"door": m.door_toggle()


func phone_tap() -> void:
	# The phone hub (UX 6) is not built yet: say so instead of doing nothing.
	if main.ui_host: main.ui_host.toast(t("الهاتف غير متوفر بعد"))


# =====================================================================  draw entry
func draw(c: CanvasItem) -> void:
	var m = main
	var vs: Vector2 = c.size
	var dt := c.get_process_delta_time()
	if m.map_full and m.map_tex:
		full_map(c); return
	vscrim(c, 0, 176, 0.47, 0.0, vs.x)
	vscrim(c, vs.y - 224, vs.y, 0.0, 0.38, vs.x)
	minimap(c, dt)
	balance(c, dt)
	glass_rect(c, phone_rect(), 24); icon(c, "phone", phone_rect().get_center(), 28)
	if m.get("fly") != true:
		glass_circle(c, btn_pos("cam"), 40); icon(c, "camera", btn_pos("cam"), 28, TXT if not m.cam_far else ACC)
	if m.jobs_bridge: m.jobs_bridge.draw(c)          # call card, treatment, reception menu (money / job chip / context are ours)
	if m.in_car:
		car_hud(c, dt); lift_menu(c); return
	refresh_action()
	joystick(c)
	if m.get("fly") != null:                         # fly mode (free camera): button under the character button
		glass_circle(c, btn_pos("fly"), 32, m.fly); icon(c, "plane", btn_pos("fly"), 24)
		if m.fly:
			fly_controls(c); lift_menu(c); return
	glass_circle(c, btn_pos("char"), 32); icon(c, "user", btn_pos("char"), 24)
	if m.has_method("pick_next_vehicle"):            # vehicles button (test phase): next vehicle in front of you
		glass_circle(c, btn_pos("veh"), 32); icon(c, "wheel", btn_pos("veh"), 24)
	glass_circle(c, btn_pos("jump"), 52); icon(c, "jump", btn_pos("jump"), 32)
	action_chip(c)
	world_marker(c)
	lift_menu(c)


# =====================================================================  minimap (round, compass ring)
func minimap(c: CanvasItem, dt: float) -> void:
	var m = main
	if m.map_tex == null or m.player == null or m.map_info.is_empty(): return
	var cc := map_centre(); var R := 104.0; var rm := 86.0
	var me: Vector3 = m.car.global_position if (m.in_car and m.car) else m.player.global_position
	var kmh: float = abs(m.car.linear_velocity.dot(m.car.global_basis.z)) * 3.6 if m.in_car else 0.0
	map_span = lerpf(map_span, MAP_SPAN_FAST if kmh > 40.0 else MAP_SPAN_WALK, 1.0 - exp(-2.0 * dt))
	glass_circle(c, cc, R, false, Color(GLASS, 0.72))
	var mpp: float = float(m.map_info.mpp)
	var kk: float = 2.0 * rm / (map_span / mpp)                 # screen px per map px
	var ctr: Vector2 = c.map_px(me)
	var ts: Vector2 = m.map_tex.get_size()
	var pts := PackedVector2Array(); var uvs := PackedVector2Array(); var cols := PackedColorArray()
	for u in _circle:
		var sp := cc + u * rm
		pts.append(sp); uvs.append((ctr + (sp - cc) / kk) / ts); cols.append(Color(0.82, 0.82, 0.82))
	c.draw_polygon(pts, cols, uvs, m.map_tex)                  # map clipped to a disc by its UVs (no mask shader needed)
	c.draw_arc(cc, rm, 0, TAU, 64, Color(1, 1, 1, 0.2), 1.0, true)
	var to_mini := func(w: Vector3) -> Vector2: return cc + (c.map_px(w) - ctr) * kk
	var disc := PackedVector2Array()
	for u in _circle: disc.append(cc + u * (rm - 2))
	# route: ACC 4 px over a 7 px dark casing, clipped to the disc
	if m.route_pts.size() >= 2:
		var rp := PackedVector2Array()
		for q in m.route_pts: rp.append(to_mini.call(Vector3(q.x, 0, q.y)))
		for seg in Geometry2D.intersect_polyline_with_polygon(rp, disc):
			c.draw_polyline(seg, Color(4 / 255.0, 30 / 255.0, 36 / 255.0, 0.86), 7.0, true)
			c.draw_polyline(seg, ACC, 4.0, true)
	if m.car and not m.in_car:                                  # your car
		var cp: Vector2 = to_mini.call(m.car.global_position)
		if cp.distance_to(cc) < rm - 8: c.draw_circle(cp, 6, Color(0.1, 0.12, 0.14)); icon(c, "wheel", cp, 10, TXT)
	for pi in m.POIS.size():
		var poi: Dictionary = m.POIS[pi]
		if m.legend_hidden.get(poi.cat, false) and pi != m.route_dest: continue
		var pc: Vector2 = to_mini.call(poi.pos)
		if pi == m.route_dest:                                  # waypoint sticks to the rim
			var off := pc - cc
			if off.length() > rm - 10: pc = cc + off.normalized() * (rm - 10)
			c.draw_circle(pc, 7.5, TXT); c.draw_circle(pc, 6, ACC)
		elif pc.distance_to(cc) < rm - 10 and poi.tier <= 2: c.poi_icon(pc, poi.type, 7.0)
	if m.jobs_bridge:
		for mk in m.jobs_bridge.markers():
			var mp: Vector2 = to_mini.call(mk.pos)
			var o2 := mp - cc
			if o2.length() > rm - 10: mp = cc + o2.normalized() * (rm - 10)
			m.jobs_bridge.hud.draw_marker(c, mp, mk, 5.5)
	# compass ring (north-up): ticks every 10 deg, major every 30, cardinal letters, N in ACC
	for a in range(0, 360, 10):
		if a % 90 == 0: continue
		var u2 := Vector2.from_angle(deg_to_rad(a - 90))
		var r0 := 90.0 if a % 30 == 0 else 93.0
		c.draw_line(cc + u2 * r0, cc + u2 * 100.0, Color(1, 1, 1, 0.55 if a % 30 == 0 else 0.27), 1.0, true)
	for e in [[0, "ش", ACC], [90, "ق", TXT2], [180, "ج", TXT2], [270, "غ", TXT2]]:
		var u3 := Vector2.from_angle(deg_to_rad(float(e[0]) - 90))
		text(c, f_sb, cc + u3 * 95.0 + Vector2(0, 5), t(e[1]), 13, e[2], HORIZONTAL_ALIGNMENT_CENTER)
	# player: white arrow on a dark puck
	c.draw_circle(cc, 15, Color(14 / 255.0, 16 / 255.0, 19 / 255.0, 0.92)); c.draw_arc(cc, 15, 0, TAU, 32, Color(1, 1, 1, 0.24), 1.0, true)
	var h: Vector2 = c.heading()
	var ang := h.angle() + PI / 2                                # heading (+y = south on screen) -> rotation of an "up" arrow
	var ar := PackedVector2Array()
	for q in [Vector2(0, -11), Vector2(7.5, 8.5), Vector2(0, 4), Vector2(-7.5, 8.5)]: ar.append(cc + q.rotated(ang))
	c.draw_colored_polygon(ar, TXT)
	# location under the map: district (no street names in the map data yet) + distance to the destination
	var place := _place_name(me)
	if place != "": text(c, f_sb, Vector2(cc.x, 252 + 6), place, 18, TXT, HORIZONTAL_ALIGNMENT_CENTER, 220, true)
	if m.route_dest >= 0 and m.route_pts.size() >= 2:
		var dist := 0.0
		for i in m.route_pts.size() - 1: dist += (m.route_pts[i] as Vector2).distance_to(m.route_pts[i + 1])
		var ds := (t("الوجهة: %s كم") % ("%.1f" % (dist / 1000.0))) if dist >= 1000.0 else (t("الوجهة: %d م") % int(round(dist / 10.0) * 10))
		text(c, n_reg, Vector2(cc.x, 276 + 6), ds, 16, TXT2, HORIZONTAL_ALIGNMENT_CENTER, 220, true)


func _place_name(me: Vector3) -> String:
	var best := ""; var bd := INF
	for dd in main.DISTRICTS:
		var d := Vector2(float(dd[1]), float(dd[2])).distance_to(Vector2(me.x, me.z))
		if d < bd: bd = d; best = String(dd[0])
	if best == "": return ""
	return String.chr(0x2068) + best.capitalize() + String.chr(0x2069)    # Latin name isolated inside RTL text


# =====================================================================  balance + job status (top right, no pill)
func balance(c: CanvasItem, dt: float) -> void:
	var m = main
	if m.jobs_bridge == null: return
	var js = m.jobs_bridge.jobs; var pid: String = m.jobs_bridge.PID; var job: String = m.jobs_bridge.JOB
	var v: int = js.money(pid)
	if money_shown < 0.0: money_shown = v; money_target = v
	if v != money_target: money_from = money_shown; money_target = v; money_t = 0.0
	money_t = minf(money_t + dt / 0.6, 1.0)
	money_shown = lerpf(money_from, money_target, 1.0 - pow(1.0 - money_t, 3.0)) if money_t < 1.0 else float(money_target)
	var x := vsz().x - 160.0
	text(c, f_reg, Vector2(x, 38 + 5), t("الرصيد"), 16, TXT2, HORIZONTAL_ALIGNMENT_RIGHT, -1, true)
	var w := text(c, n_sb, Vector2(x, 70 + 10), _group(int(round(money_shown))), 30, GOLD, HORIZONTAL_ALIGNMENT_RIGHT, -1, true)
	text(c, f_med, Vector2(x - w - 8, 70 + 10), t("دج"), 18, TXT2, HORIZONTAL_ALIGNMENT_RIGHT, -1, true)
	if js.has_licence(pid, job) and js.is_on_duty(pid, job):
		var rn: String = js.rank_name(job, js.rank(pid, job), js.is_female(pid))
		var paused: bool = js.is_pay_paused(pid)
		c.draw_circle(Vector2(x - 4, 106), 4, TXT2 if paused else ACC)
		text(c, f_med, Vector2(x - 16, 106 + 6), rn + " - " + (t("متوقف") if paused else t("في الخدمة")), 16, TXT, HORIZONTAL_ALIGNMENT_RIGHT, 360, true)


static func _group(n: int) -> String:
	var s := str(absi(n)); var out := ""
	while s.length() > 3: out = "," + s.right(3) + out; s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out


# =====================================================================  walking controls
func joystick(c: CanvasItem) -> void:
	var m = main
	var base: Vector2 = m.joy_base()
	var on: bool = m.joy_id >= 0
	c.draw_circle(base, 96, Color(14 / 255.0, 16 / 255.0, 19 / 255.0, 0.26 if on else 0.18))
	c.draw_arc(base, 96, 0, TAU, 72, Color(1, 1, 1, 0.24 if on else 0.16), 1.5, true)
	var knob: Vector2 = base + m.joy_vec * m.JR * 0.62
	for i in 3: c.draw_circle(knob + Vector2(0, 3 + i * 2), 40 + 2 - i, Color(0, 0, 0, 0.08))   # soft shadow
	c.draw_circle(knob, 40, Color(0.92, 0.93, 0.94, 0.9 if on else 0.78))
	c.draw_arc(knob, 12, 0, TAU, 32, Color(0.35, 0.38, 0.41, 0.7), 1.5, true)
	if on or m.auto_run:                               # sprint lock (behaviour unchanged): restyled
		var top: Vector2 = m.sprint_icon()
		var lit: bool = m.sprint or m.auto_run
		glass_circle(c, top, 26, lit)
		c.runner(top + Vector2(0, 2), 0.62, TXT)
		for k in 2:
			var y: float = base.y - m.JR - 14 - k * 11
			c.draw_polyline(PackedVector2Array([Vector2(base.x - 10, y + 5), Vector2(base.x, y), Vector2(base.x + 10, y + 5)]), Color(ACC, 0.95 if lit else 0.5), 2.0, true)


func action_chip(c: CanvasItem) -> void:
	chip_rect = Rect2()
	if action.is_empty(): return
	var vs := vsz()
	var label: String = action.label; var sub: String = action.sub
	var tw := maxf(f_sb.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x, f_reg.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x)
	var w := clampf(12 + 56 + 16 + tw + 24, 220, 360)
	var right := vs.x - 48
	chip_rect = Rect2(right - w, vs.y - 272, w, 80)
	glass_rect(c, chip_rect, 20)
	var key := Rect2(right - 12 - 56, chip_rect.position.y + 12, 56, 56)
	var locked: bool = action.locked
	c.draw_style_box(_box("k", SOLID if locked else ACC, 14, Color(0, 0, 0, 0), false), key)
	icon(c, "lock" if locked else String(action.icon), key.get_center(), 28, TXT2 if locked else INK)
	var tx := key.position.x - 16
	text(c, f_sb, Vector2(tx, chip_rect.position.y + 38), label, 22, TXT, HORIZONTAL_ALIGNMENT_RIGHT, tx - chip_rect.position.x - 16)
	text(c, f_reg, Vector2(tx, chip_rect.position.y + 64), sub, 16, TXT2, HORIZONTAL_ALIGNMENT_RIGHT, tx - chip_rect.position.x - 16)


func world_marker(c: CanvasItem) -> void:
	# anchor dot + stem + glass disc with the icon in an ACC ring + distance (UX 5). Projected, constant screen size.
	if action.is_empty() or not (action.target is Vector3) or not (action.target as Vector3).is_finite(): return
	var cam: Camera3D = main.get_viewport().get_camera_3d()
	if cam == null: return
	var wp: Vector3 = action.target
	if cam.is_position_behind(wp): return
	var top := cam.unproject_position(wp)
	var vs := vsz()
	if not Rect2(Vector2(40, 40), vs - Vector2(80, 80)).has_point(top): return
	var disc := top - Vector2(0, 0)
	var stem_end := disc + Vector2(0, 27)
	var dot := stem_end + Vector2(0, 22)                 # 22 px stem (UX 5)
	c.draw_line(stem_end, dot, Color(1, 1, 1, 0.9), 1.5, true)
	c.draw_circle(dot, 3, ACC)
	glass_circle(c, disc, 22)
	c.draw_arc(disc, 27, 0, TAU, 48, ACC, 1.5, true)
	icon(c, "lock" if action.locked else String(action.icon), disc, 20)
	var d: float = main.player.global_position.distance_to(wp - Vector3(0, 1.2, 0))
	text(c, n_reg, disc + Vector2(36, 5), t("%d م") % maxi(1, int(round(d))), 15, TXT, HORIZONTAL_ALIGNMENT_LEFT, -1, true)


func fly_controls(c: CanvasItem) -> void:
	# fly mode (added upstream after UX v2; not in the spec): same functions, v2 tokens. Labels 16 Medium under the buttons.
	var m = main
	var held: Array = m.fly_held.values()
	glass_circle(c, btn_pos("fly_up"), 48, "fly_up" in held); icon(c, "up", btn_pos("fly_up"), 32)
	glass_circle(c, btn_pos("fly_dn"), 48, "fly_dn" in held); icon(c, "down", btn_pos("fly_dn"), 32)
	glass_circle(c, btn_pos("fly_fast"), 40, m.fly_fast); icon(c, "fast", btn_pos("fly_fast"), 28)
	glass_circle(c, btn_pos("fly_land"), 40); icon(c, "land", btn_pos("fly_land"), 28)
	text(c, f_med, btn_pos("fly_land") + Vector2(0, 66), t("انزل هنا"), 16, TXT, HORIZONTAL_ALIGNMENT_CENTER, -1, true)
	text(c, f_med, btn_pos("fly_fast") + Vector2(0, 66), t("سريع"), 16, TXT, HORIZONTAL_ALIGNMENT_CENTER, -1, true)
	text(c, f_med, btn_pos("fly") + Vector2(-48, 6), t("وضع الطيران"), 16, TXT, HORIZONTAL_ALIGNMENT_RIGHT, -1, true)


func lift_menu(c: CanvasItem) -> void:
	var m = main
	if not m.lift_menu: return
	var cur: int = m.near_lift() - 10
	var labels := [["1", t("الطابق 1 - الإدارة والطاقم")], ["0", t("الطابق الأرضي - الاستقبال")], ["-1", t("الكراج - خاص بالطاقم")]]
	var r0: Rect2 = m.lift_btn_rect(0)
	glass_rect(c, Rect2(r0.position - Vector2(24, 64), Vector2(r0.size.x + 48, 88 * 3 + 80)), 24, false, GLASS_PANEL)
	text(c, f_sb, Vector2(r0.end.x, r0.position.y - 22), t("المصعد"), 26, TXT)
	for i in 3:
		var lv := 1 - i
		var r: Rect2 = m.lift_btn_rect(i)
		var here := lv == cur
		var locked: bool = not m.can_lift(lv)
		c.draw_style_box(_box("lr", Color(1, 1, 1, 0.07) if here else SOLID, 16, Color(ACC, 0.9) if here else HAIR, false), r)
		if here: c.draw_rect(Rect2(r.end.x - 4, r.position.y + 12, 4, r.size.y - 24), ACC)
		text(c, n_sb, Vector2(r.position.x + 40, r.position.y + 50), labels[i][0], 32, ACC if here else TXT, HORIZONTAL_ALIGNMENT_CENTER)
		text(c, f_med, Vector2(r.end.x - 20, r.position.y + 45), labels[i][1], 20, TXT2 if locked else TXT, HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 110)
		if locked: icon(c, "lock", r.position + Vector2(82, r.size.y / 2), 20, TXT2)


# =====================================================================  driving HUD (UX 4)
func car_hud(c: CanvasItem, dt: float) -> void:
	var m = main
	var held: Array = m.car_held.values()
	for b in ["c_left", "c_right"]:
		var p := btn_pos(b)
		glass_circle(c, p, 64, b in held)
		icon(c, "chev_l" if b == "c_left" else "chev_r", p, 40)
	pedal(c, brake_rect(), 3, "c_brake" in held)
	pedal(c, gas_rect(), 6, "c_gas" in held)
	glass_circle(c, btn_pos("c_exit"), 44); icon(c, "exit", btn_pos("c_exit"), 32)
	# speedometer
	var v: float = m.car.linear_velocity.dot(m.car.global_basis.z)
	var kmh: float = abs(v) * 3.6
	speed_arc = lerpf(speed_arc, kmh, 1.0 - exp(-8.0 * dt))
	speed_tick -= dt
	if speed_tick <= 0.0: speed_tick = 0.1; speed_txt = int(round(kmh))
	var vs := vsz(); var cc := Vector2(vs.x / 2, vs.y - 116)
	glass_circle(c, cc, 88)
	var a0 := deg_to_rad(135.0); var sweep := deg_to_rad(270.0)
	c.draw_arc(cc, 76, a0, a0 + sweep, 72, Color(1, 1, 1, 0.16), 4, true)
	for s in range(0, 181, 20):
		var u := Vector2.from_angle(a0 + sweep * s / 180.0)
		var major := s % 60 == 0
		c.draw_line(cc + u * (66.0 if major else 69.0), cc + u * 72.0, Color(1, 1, 1, 0.6 if major else 0.3), 1.5 if major else 1.0, true)
	var k := clampf(speed_arc / 180.0, 0.0, 1.0)
	if k > 0.003:
		c.draw_arc(cc, 76, a0, a0 + sweep * k, maxi(4, int(72 * k)), ACC, 4, true)
	c.draw_circle(cc + Vector2.from_angle(a0 + sweep * k) * 76, 4, TXT)
	text(c, n_sb, Vector2(cc.x, cc.y - 10 + 14), str(speed_txt), 40, TXT, HORIZONTAL_ALIGNMENT_CENTER)
	text(c, f_reg, Vector2(cc.x, cc.y + 22 + 5), t("كم/سا"), 15, TXT2, HORIZONTAL_ALIGNMENT_CENTER)
	var gear := "D"
	if v < -0.3: gear = "R"
	elif abs(v) < 0.3 and not ("c_gas" in held): gear = "P"
	var gx := cc.x - 33
	for g in ["P", "R", "N", "D"]:
		text(c, n_sb, Vector2(gx, cc.y + 60 + 5), g, 14, ACC if g == gear else Color(1, 1, 1, 0.35), HORIZONTAL_ALIGNMENT_CENTER)
		gx += 22


func pedal(c: CanvasItem, r: Rect2, ribs: int, on: bool) -> void:
	glass_rect(c, r, 20, on)
	var gap := r.size.y / (ribs + 1)
	for i in ribs:
		var y := r.position.y + gap * (i + 1)
		c.draw_line(Vector2(r.position.x + r.size.x * 0.3, y), Vector2(r.end.x - r.size.x * 0.3, y), Color(1, 1, 1, 0.75), 1.5, true)


# =====================================================================  full-screen map (same layout & input as before, v2 colours)
func full_map(c: CanvasItem) -> void:
	var m = main; var vs: Vector2 = c.size; var lf := ThemeDB.fallback_font
	c.draw_rect(Rect2(Vector2.ZERO, vs), Color(0.07, 0.07, 0.08))
	var ts: Vector2 = m.map_tex.get_size(); var k: float = m.map_fit() * m.map_zoom
	var hv: Vector2 = vs / (2.0 * k)
	m.map_pan = Vector2(clamp(m.map_pan.x, -ts.x / 2 + hv.x, ts.x / 2 - hv.x), clamp(m.map_pan.y, -ts.y / 2 + hv.y, ts.y / 2 - hv.y))
	var o: Vector2 = vs / 2 - (ts / 2 + m.map_pan) * k
	c.draw_texture_rect(m.map_tex, Rect2(o, ts * k), false)
	var me: Vector3 = m.car.global_position if (m.in_car and m.car) else m.player.global_position
	var dfs := int(clamp(14.0 + m.map_zoom * 1.5, 16.0, 30.0))
	for dd in m.DISTRICTS:
		var dp: Vector2 = o + c.map_px(Vector3(dd[1], 0, dd[2])) * k
		text(c, lf, dp, String(dd[0]), dfs, Color(0.75, 0.78, 0.83, 0.75), HORIZONTAL_ALIGNMENT_CENTER)
	if m.route_pts.size() >= 2:
		var pts := PackedVector2Array()
		for q in m.route_pts: pts.append(o + c.map_px(Vector3(q.x, 0, q.y)) * k)
		c.draw_polyline(pts, Color(4 / 255.0, 30 / 255.0, 36 / 255.0, 0.86), 9.0, true); c.draw_polyline(pts, ACC, 6.0, true)
	var taken := {}
	for tier in [1, 2, 3]:
		for i in m.POIS.size():
			var pp: Dictionary = m.POIS[i]
			if pp.tier != tier or m.legend_hidden.get(pp.cat, false): continue
			var pc: Vector2 = o + c.map_px(pp.pos) * k
			if pc.x < -20 or pc.y < -20 or pc.x > vs.x + 20 or pc.y > vs.y + 20: continue
			var cell := Vector2i(floori(pc.x / 22.0), floori(pc.y / 22.0))
			if taken.has(cell) and i != m.map_sel: continue
			taken[cell] = true
			if i == m.map_sel: c.draw_circle(pc, 21, Color(ACC, 0.35)); c.draw_arc(pc, 21, 0, TAU, 40, ACC, 1.5, true)
			c.poi_icon(pc, pp.type, 12.0)
			if i == m.route_dest: c.draw_arc(pc, 17, 0, TAU, 40, ACC, 2.0, true)
	if m.jobs_bridge:
		for mk in m.jobs_bridge.markers(): m.jobs_bridge.hud.draw_marker(c, o + c.map_px(mk.pos) * k, mk, 9.0)
	if m.car and not m.in_car:
		var cp: Vector2 = o + c.map_px(m.car.global_position) * k
		c.draw_circle(cp, 10, Color(0.1, 0.12, 0.14)); icon(c, "wheel", cp, 15, TXT)
	var pc2: Vector2 = o + c.map_px(me) * k
	c.draw_circle(pc2, 17, Color(14 / 255.0, 16 / 255.0, 19 / 255.0, 0.92)); c.draw_arc(pc2, 17, 0, TAU, 32, Color(1, 1, 1, 0.3), 1.0, true)
	var ang: float = (c.heading() as Vector2).angle() + PI / 2
	var ar := PackedVector2Array()
	for q in [Vector2(0, -12), Vector2(8, 9), Vector2(0, 4.5), Vector2(-8, 9)]: ar.append(pc2 + q.rotated(ang))
	c.draw_colored_polygon(ar, TXT)
	# scale bar (tabular numbers)
	var bar := 1000.0 if k < 0.35 else (500.0 if k < 0.7 else (200.0 if k < 1.8 else 100.0))
	var km := bar / float(m.map_info.mpp) * k
	var sb0 := Vector2(vs.x / 2 - km / 2, vs.y - 24)
	c.draw_line(sb0 + Vector2(0, 1), sb0 + Vector2(km, 1), Color(0, 0, 0, 0.6), 4); c.draw_line(sb0, sb0 + Vector2(km, 0), TXT, 2)
	text(c, n_sb, sb0 + Vector2(km / 2, -8), t("1 كم") if bar >= 1000.0 else (t("%d م") % int(bar)), 15, TXT, HORIZONTAL_ALIGNMENT_CENTER, -1, true)
	# close: RED rounded square, top-left (same rect and hit as before)
	var xr: Rect2 = m.map_close_rect()
	c.draw_style_box(_box("x", RED, 16, Color(1, 1, 1, 0.14)), xr); icon(c, "x", xr.get_center(), 32)
	text(c, lf, Vector2(vs.x - 380, vs.y - 10), "Roads: © OpenStreetMap contributors (ODbL)", 12, Color(1, 1, 1, 0.55), HORIZONTAL_ALIGNMENT_LEFT)
	legend(c); card(c)


func _chev(c: CanvasItem, p: Vector2, open: bool, col := TXT) -> void:
	var pts := PackedVector2Array([p + Vector2(-6, -3), p + Vector2(0, 3), p + Vector2(6, -3)]) if open else PackedVector2Array([p + Vector2(3, -6), p + Vector2(-3, 0), p + Vector2(3, 6)])
	c.draw_polyline(pts, col, 2.0, true)


func legend(c: CanvasItem) -> void:
	var m = main
	var rows: Array = m.legend_layout()
	var last: Rect2 = rows[-1][0]
	var lp: Rect2 = m.legend_panel()
	if m.legend_open and last.end.y > lp.end.y: last = Rect2(lp.position + Vector2(10, 0), Vector2(0, lp.size.y - 10))
	glass_rect(c, Rect2(rows[0][0].position - Vector2(10, 10), Vector2(rows[0][0].size.x + 20, last.end.y - rows[0][0].position.y + 20)), 20, false, GLASS_PANEL)
	for row in rows:
		var r: Rect2 = row[0]
		match row[1]:
			"head":
				text(c, f_sb, Vector2(r.end.x - 16, r.position.y + 31), t("دليل الخريطة"), 22, TXT)
				_chev(c, r.position + Vector2(26, 23), m.legend_open)
			"cat":
				if r.position.y < 134 or r.end.y > lp.end.y: continue
				c.draw_line(r.position + Vector2(8, 0), r.position + Vector2(r.size.x - 8, 0), HAIR, 1)
				var ci: int = row[2]; var t0: String = m.CAT_TYPES[ci][0]
				c.poi_icon(r.position + Vector2(r.size.x - 26, 22), t0, 10.0)
				text(c, f_sb, Vector2(r.end.x - 50, r.position.y + 29), t(m.MAP_CATS[ci]), 19, TXT, HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 150)
				_chev(c, r.position + Vector2(18, 22), m.legend_cat_open.get(ci, false), TXT2)
				var on: bool = not m.legend_hidden.get(ci, false)            # on/off switch (same hit area as before)
				var sw := Rect2(r.position + Vector2(36, 12), Vector2(40, 22))
				c.draw_style_box(_box("sw", ACC_DEEP if on else SOLID, 11, Color(ACC, 0.9) if on else HAIR, false), sw)
				c.draw_circle(sw.position + Vector2(29 if on else 11, 11), 8, TXT if on else TXT2)
				text(c, n_reg, r.position + Vector2(84, 29), str(m.cat_count(ci)), 16, TXT2, HORIZONTAL_ALIGNMENT_LEFT)
			"item":
				if r.position.y < 134 or r.end.y > lp.end.y: continue
				c.draw_style_box(_box("it", Color(1, 1, 1, 0.04), 10, Color(0, 0, 0, 0), false), r)
				var list: Array = m.pois_of(row[2]); var kk: int = m.legend_idx.get(row[2], 0)
				c.poi_icon(r.position + Vector2(r.size.x - 28, 22), row[2], 11.0)
				text(c, f_med, Vector2(r.end.x - 54, r.position.y + 28), t(String(m.TYPE_AR.get(row[2], row[2])).split(" (")[0]), 18, TXT, HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 180)
				icon(c, "chev_l", r.position + Vector2(18, 22), 20, TXT)
				text(c, n_reg, r.position + Vector2(53, 29), "%d/%d" % [kk + 1, list.size()], 17, TXT2, HORIZONTAL_ALIGNMENT_CENTER)
				icon(c, "chev_r", r.position + Vector2(88, 22), 20, TXT)


func card(c: CanvasItem) -> void:
	var m = main
	if m.map_sel < 0: return
	var r: Rect2 = m.map_card_rect()
	glass_rect(c, r, 20, false, GLASS_PANEL)
	c.poi_icon(r.position + Vector2(r.size.x - 34, 32), m.POIS[m.map_sel].type, 13.0)
	text(c, f_sb, Vector2(r.end.x - 62, r.position.y + 42), String(m.POIS[m.map_sel].name), 22, TXT, HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 80)
	var b: Rect2 = m.map_route_btn(); var on: bool = m.route_dest == m.map_sel
	if on: c.draw_style_box(_box("rb0", SOLID, 14, Color(1, 1, 1, 0.3), false), b)
	else: c.draw_style_box(_box("rb1", ACC, 14, Color(0, 0, 0, 0), false), b)
	text(c, f_sb, Vector2(b.get_center().x, b.position.y + 31), t("إلغاء المسار") if on else t("تحديد المسار"), 20, TXT if on else INK, HORIZONTAL_ALIGNMENT_CENTER)
