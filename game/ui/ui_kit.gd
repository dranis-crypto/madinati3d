extends RefCounted
## Madinati3D UI kit: plain Control widgets, a theme built in code, Arabic RTL.
##
## No global state. Create ONE kit and ONE Host, and pass them to the screens:
##     const UiKit := preload("res://ui/ui_kit.gd")
##     var kit := UiKit.new()                      # loads res://fonts/IBMPlexSansArabic-Bold.ttf
##     var host := kit.make_host()                 # full-rect Control, put it on a CanvasLayer
##
## Every visible string goes through kit.t() (TranslationServer). With no translation
## loaded the Arabic source text is shown as-is, so the Arabic strings are the keys.
##
## Sizes are design pixels at the game's 1280x720 canvas_items stretch.
## Every tappable control is at least MIN_TOUCH (64 px) in both directions.

signal ui_sound(event: StringName)     ## "tap", "open", "close", "confirm", "error", "toast". Hook to the audio event system.

const FONT_PATH := "res://fonts/IBMPlexSansArabic-Bold.ttf"
const FONT_PATH_SB := "res://fonts/IBMPlexSansArabic-SemiBold.ttf"   # UX v2: SemiBold when present, Bold otherwise
const MIN_TOUCH := 64.0

# ---- palette: UX v2 (agents/ux/UX.md 2.2). One accent (ACC cyan), GOLD only for money, RED only for close / errors
const C_PANEL := Color(14 / 255.0, 16 / 255.0, 19 / 255.0, 0.93)   # graphite glass (panel), tint fallback
const C_CARD := Color(1, 1, 1, 0.05)
const C_ROW := Color(1, 1, 1, 0.045)
const C_LINE := Color(1, 1, 1, 0.11)                # hairline
const C_DIM_BG := Color(0, 0, 0, 0.63)
const C_TEXT := Color8(0xF2, 0xF5, 0xF7)            # TXT
const C_TEXT_DIM := Color8(0xA0, 0xAA, 0xB2)        # TXT2
const C_HEAD := Color8(0x2E, 0xC4, 0xD6)            # ACC (overlines, headings accents)
const C_PRIMARY := Color8(0x1E, 0x22, 0x26)         # graphite solid buttons
const C_ACCENT := Color8(0x2E, 0xC4, 0xD6)          # ACC
const C_DANGER := Color8(0xCC, 0x40, 0x40)          # RED
const C_PRESSED := Color8(0x0F, 0x5F, 0x69)         # ACC_DEEP pressed tint (+ ACC hairline)
const C_DISABLED := Color(0.12, 0.13, 0.15, 0.7)
const C_GOOD := Color8(0x2E, 0xC4, 0xD6)            # ACC (state OK); meaning always also in text
const C_BAD := Color8(0xCC, 0x40, 0x40)
const C_OWNED := Color8(0xDE, 0xB8, 0x5C)           # GOLD (money, owned)
const C_INK := Color8(0x08, 0x14, 0x18)             # glyphs / text on ACC

# ---- motion (defaults until the UX spec gives timings)
const T_FADE := 0.12
const T_TOAST := 2.5

var font: Font
var theme: Theme
var reduce_motion := false        ## true: no tweens, things appear/disappear instantly


func _init(p_font: Font = null, p_reduce_motion := false) -> void:
	font = p_font if p_font != null else load(FONT_PATH_SB if ResourceLoader.exists(FONT_PATH_SB) else FONT_PATH) as Font
	reduce_motion = p_reduce_motion
	theme = _build_theme()


# =====================================================================  text helpers
func t(s: String) -> String:
	return TranslationServer.translate(s)


## Wrap a name of unknown direction (district "MAYFAIR", player name...) in Unicode isolates
## (FSI ... PDI) before mixing it into Arabic text. Without it, bidi rule W7 glues a following
## number to the Latin word: "MAYFAIR · 1.2 كم" shows as "كم MAYFAIR · 1.2".
static func isolate(s: String) -> String:
	return String.chr(0x2068) + s + String.chr(0x2069)


static func group_digits(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out


func money(n: int) -> String:
	return "%s %s" % [group_digits(n), t("دج")]


# =====================================================================  theme
func _box(bg: Color, radius := 12, border := Color(0, 0, 0, 0), bw := 0, margin := Vector4(18, 10, 18, 10)) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = bg
	b.set_corner_radius_all(radius)
	b.anti_aliasing = true
	b.border_color = border
	b.set_border_width_all(bw)
	b.content_margin_left = margin.x; b.content_margin_top = margin.y
	b.content_margin_right = margin.z; b.content_margin_bottom = margin.w
	return b


func _button_type(th: Theme, type: StringName, bg: Color, fg := C_TEXT) -> void:
	if type != &"Button":
		th.set_type_variation(type, &"Button")
	var border := Color(1, 1, 1, 0.11) if bg.a > 0.05 else Color(1, 1, 1, 0.2)
	var normal := _box(bg, 16, border, 1)
	th.set_stylebox(&"normal", type, normal)
	th.set_stylebox(&"hover", type, normal)                 # touch: no sticky hover after a tap
	th.set_stylebox(&"pressed", type, _box(C_PRESSED, 16, C_ACCENT, 1))
	th.set_stylebox(&"hover_pressed", type, _box(C_PRESSED, 16, C_ACCENT, 1))
	th.set_stylebox(&"disabled", type, _box(C_DISABLED, 16, Color(1, 1, 1, 0.08), 1))
	var focus := _box(Color(0, 0, 0, 0), 16, C_ACCENT, 2)
	focus.draw_center = false
	th.set_stylebox(&"focus", type, focus)
	for c in [&"font_color", &"font_hover_color", &"font_focus_color", &"font_hover_pressed_color"]:
		th.set_color(c, type, fg)
	th.set_color(&"font_pressed_color", type, C_TEXT)
	th.set_color(&"font_disabled_color", type, Color(1, 1, 1, 0.45))
	th.set_color(&"icon_normal_color", type, fg)


func _build_theme() -> Theme:
	var th := Theme.new()
	th.default_font = font
	th.default_font_size = 22
	# labels
	th.set_color(&"font_color", &"Label", C_TEXT)
	for v: Array in [[&"TitleLabel", 28, C_TEXT], [&"HeadLabel", 22, C_HEAD], [&"DimLabel", 18, C_TEXT_DIM],
			[&"PriceLabel", 26, C_OWNED], [&"SmallLabel", 18, C_TEXT], [&"BigLabel", 24, C_TEXT]]:
		th.set_type_variation(v[0], &"Label")
		th.set_font_size(&"font_size", v[0], v[1])
		th.set_color(&"font_color", v[0], v[2])
	# buttons
	_button_type(th, &"Button", C_PRIMARY)
	_button_type(th, &"AccentButton", C_ACCENT, C_INK)
	_button_type(th, &"DangerButton", C_DANGER)
	_button_type(th, &"GhostButton", Color(1, 1, 1, 0.04))
	_button_type(th, &"OwnedButton", Color(C_OWNED, 0.9), C_INK)
	th.set_type_variation(&"TabButton", &"Button")
	var tab_off := _box(Color(1, 1, 1, 0.04), 16, Color(1, 1, 1, 0.11), 1)
	var tab_on := _box(Color(1, 1, 1, 0.13), 16, Color(1, 1, 1, 0.2), 1)
	for s in [&"normal", &"hover", &"disabled"]: th.set_stylebox(s, &"TabButton", tab_off)
	for s in [&"pressed", &"hover_pressed"]: th.set_stylebox(s, &"TabButton", tab_on)
	var tfocus := _box(Color(0, 0, 0, 0), 16, C_ACCENT, 2); tfocus.draw_center = false
	th.set_stylebox(&"focus", &"TabButton", tfocus)
	for c in [&"font_color", &"font_hover_color", &"font_focus_color"]: th.set_color(c, &"TabButton", C_TEXT_DIM)
	for c in [&"font_pressed_color", &"font_hover_pressed_color"]: th.set_color(c, &"TabButton", C_TEXT)
	# panels
	th.set_stylebox(&"panel", &"PanelContainer", _box(C_PANEL, 28, C_LINE, 1, Vector4(24, 20, 24, 20)))
	for v: Array in [[&"CardPanel", _box(C_CARD, 14, Color(1, 1, 1, 0.1), 1, Vector4(12, 12, 12, 12))],
			[&"RowPanel", _box(C_ROW, 10, Color(0, 0, 0, 0), 0, Vector4(12, 6, 12, 6))],
			[&"ChipPanel", _box(Color(1, 1, 1, 0.07), 22, Color(1, 1, 1, 0.14), 1, Vector4(16, 6, 16, 6))],
			[&"ToastPanel", _box(Color(14 / 255.0, 16 / 255.0, 19 / 255.0, 0.88), 24, Color(1, 1, 1, 0.11), 1, Vector4(22, 10, 22, 10))],
			[&"BubblePanel", _box(Color(14 / 255.0, 16 / 255.0, 19 / 255.0, 0.88), 18, Color(1, 1, 1, 0.11), 1, Vector4(14, 6, 20, 6))]]:
		th.set_type_variation(v[0], &"PanelContainer")
		th.set_stylebox(&"panel", v[0], v[1])
	# scroll bars: thin, touch scrolls by dragging the content anyway
	for sb in [&"HScrollBar", &"VScrollBar"]:
		th.set_stylebox(&"scroll", sb, _box(Color(1, 1, 1, 0.05), 4, Color(0, 0, 0, 0), 0, Vector4(0, 0, 0, 0)))
		var g := _box(Color(1, 1, 1, 0.3), 4, Color(0, 0, 0, 0), 0, Vector4(3, 3, 3, 3))
		for s in [&"grabber", &"grabber_highlight", &"grabber_pressed"]: th.set_stylebox(s, sb, g)
	th.set_stylebox(&"panel", &"ScrollContainer", StyleBoxEmpty.new())
	th.set_constant(&"separation", &"HBoxContainer", 10)
	th.set_constant(&"separation", &"VBoxContainer", 10)
	return th


# =====================================================================  factories
## Label. `align` is START-relative: LEFT = start (right edge in RTL), RIGHT = end, CENTER = centre.
## (Godot mirrors LEFT/RIGHT inside an RTL layout; the kit relies on that.)
func label(text: String, variant: StringName = &"", align := HORIZONTAL_ALIGNMENT_LEFT, wrap := false) -> Label:
	var l := Label.new()
	l.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED     # already translated by t()
	l.text = t(text)
	l.theme_type_variation = variant
	# paragraph direction from the layout (RTL under Host), not guessed from the first letter:
	# "MAYFAIR · 1.2 كم" would otherwise become an LTR paragraph and put كم on the wrong side
	l.text_direction = Control.TEXT_DIRECTION_INHERITED
	l.horizontal_alignment = align
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


## Let a label shrink below its text width and end in "..." (only for labels that EXPAND / FILL:
## a trimming label has a minimum width of 0 and would vanish inside a shrinking HBox).
func ellipsis(l: Label) -> Label:
	l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	l.clip_text = true
	return l


## Label for numbers / Latin ("3/7", "1,200 m") that must not be reordered by Arabic context.
func ltr_label(text: String, variant: StringName = &"", align := HORIZONTAL_ALIGNMENT_CENTER) -> Label:
	var l := label(text, variant, align)
	l.text_direction = Control.TEXT_DIRECTION_LTR
	return l


func button(text: String, variant: StringName = &"Button", min_w := 0.0) -> Button:
	var b := Button.new()
	b.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	b.text = t(text)
	b.theme_type_variation = variant
	b.custom_minimum_size = Vector2(maxf(min_w, MIN_TOUCH), MIN_TOUCH)
	b.clip_text = true
	b.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	b.pressed.connect(func() -> void: ui_sound.emit(&"tap"))
	return b


## Square button with a drawn glyph (close, arrows, map pin...). `glyph` = Icon glyph name.
func icon_button(glyph: StringName, variant: StringName = &"GhostButton", side := MIN_TOUCH) -> Button:
	var b := button("", variant)
	b.custom_minimum_size = Vector2(side, side)
	var ic := Icon.new(glyph, side * 0.42)
	ic.set_anchors_preset(Control.PRESET_FULL_RECT)
	ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(ic)
	b.set_meta(&"icon", ic)
	return b


func icon(glyph: Variant, side := 40.0, color := C_TEXT) -> Icon:
	var ic := Icon.new(glyph, side, color)
	ic.custom_minimum_size = Vector2(side, side)
	return ic


func panel(variant: StringName = &"", min_size := Vector2.ZERO) -> PanelContainer:
	var p := PanelContainer.new()
	p.theme_type_variation = variant
	p.custom_minimum_size = min_size
	return p


func hbox(sep := 10) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override(&"separation", sep)
	return h


func vbox(sep := 10) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override(&"separation", sep)
	return v


func spacer(expand_h := true) -> Control:
	var c := Control.new()
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if expand_h: c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	else: c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return c


## Pill "chip": coloured dot + text (status displays).
func chip(text: String, dot: Color) -> PanelContainer:
	var p := panel(&"ChipPanel")
	var h := hbox(8)
	var d := Icon.new(&"dot", 14, dot); d.custom_minimum_size = Vector2(14, 14)
	h.add_child(d)
	var l := label(text, &"SmallLabel"); l.clip_text = false
	h.add_child(l)
	p.add_child(h)
	p.set_meta(&"label", l); p.set_meta(&"dot", d)
	return p


func set_chip(c: PanelContainer, text: String, dot: Color) -> void:
	(c.get_meta(&"label") as Label).text = t(text)
	var d := c.get_meta(&"dot") as Icon
	d.color = dot; d.queue_redraw()


func cycler(count := 1, index := 0) -> Cycler:
	return Cycler.new(self, count, index)


func list_row(glyph: Variant, text: String, sub := "", glyph_color := C_TEXT) -> ListRow:
	return ListRow.new(self, glyph, text, sub, glyph_color)


func make_host() -> Host:
	return Host.new(self)


func sheet(title: String, glyph: Variant = null, min_size := Vector2(900, 560)) -> Sheet:
	return Sheet.new(self, title, glyph, min_size)


## Fade a control in/out (instant when reduce_motion). Returns the Tween or null.
func fade(c: CanvasItem, to: float, dur := T_FADE) -> Tween:
	if reduce_motion or not c.is_inside_tree():
		c.modulate.a = to
		return null
	var tw := c.create_tween()
	tw.tween_property(c, "modulate:a", to, dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	return tw


# =====================================================================  Icon: drawn glyphs (no texture assets needed)
## `glyph`: a Texture2D (drawn fitted) or one of
## &"licence" &"check" &"cross" &"close" &"house" &"owned" &"money" &"person" &"clock" &"pin"
## &"car" &"job" &"lock" &"next" &"prev" &"dot" &"route" &"star" &"tools"
## &"next"/&"prev" follow the reading direction (&"next" points left in RTL).
class Icon extends Control:
	var glyph: Variant
	var color: Color
	var side: float

	func _init(p_glyph: Variant = &"dot", p_side := 40.0, p_color := Color(1, 1, 1, 0.96)) -> void:
		glyph = p_glyph; side = p_side; color = p_color
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func set_glyph(g: Variant, c := color) -> void:
		glyph = g; color = c; queue_redraw()

	func _draw() -> void:
		var s := minf(side, minf(size.x, size.y)) if size.x > 0.0 else side
		var o := (size - Vector2(s, s)) / 2.0
		if glyph is Texture2D:
			draw_texture_rect(glyph, Rect2(o, Vector2(s, s)), false, Color(1, 1, 1, color.a))
			return
		var k := s / 24.0                                # glyphs are authored on a 24x24 grid
		var P := func(x: float, y: float) -> Vector2: return o + Vector2(x, y) * k
		var w := maxf(2.0, 2.2 * k)
		var c := color
		var g: StringName = glyph if glyph is StringName else StringName(str(glyph))
		var rtl := is_layout_rtl()
		match g:
			&"dot":
				draw_circle(P.call(12, 12), 12 * k, c)
			&"check":
				draw_polyline(PackedVector2Array([P.call(4, 12.5), P.call(9.5, 18), P.call(20, 6.5)]), c, w * 1.3, true)
			&"cross", &"close":
				draw_line(P.call(5, 5), P.call(19, 19), c, w * 1.3, true); draw_line(P.call(19, 5), P.call(5, 19), c, w * 1.3, true)
			&"next", &"prev":
				var left := (g == &"next") == rtl            # next points along the reading direction
				var pts := PackedVector2Array([P.call(15, 4), P.call(7, 12), P.call(15, 20)]) if left else PackedVector2Array([P.call(9, 4), P.call(17, 12), P.call(9, 20)])
				draw_polyline(pts, c, w * 1.4, true)
			&"licence":
				draw_rect(Rect2(P.call(2, 5), Vector2(20, 14) * k), c, false, w)
				draw_circle(P.call(8, 11), 2.6 * k, c)
				draw_line(P.call(5, 16), P.call(11, 16), c, w)
				draw_line(P.call(13, 9.5), P.call(19, 9.5), c, w); draw_line(P.call(13, 13.5), P.call(18, 13.5), c, w)
			&"house", &"owned":
				draw_polyline(PackedVector2Array([P.call(2, 12), P.call(12, 3), P.call(22, 12)]), c, w, true)
				draw_polyline(PackedVector2Array([P.call(5, 10), P.call(5, 21), P.call(19, 21), P.call(19, 10)]), c, w, true)
				if g == &"owned":                            # house + key
					draw_arc(P.call(10, 15), 2.6 * k, 0, TAU, 16, c, w * 0.8, true)
					draw_line(P.call(12.6, 15), P.call(17, 15), c, w * 0.8); draw_line(P.call(16, 15), P.call(16, 17.5), c, w * 0.8)
				else:
					draw_rect(Rect2(P.call(10, 14), Vector2(4, 7) * k), c)
			&"money":
				draw_rect(Rect2(P.call(2, 6), Vector2(20, 12) * k), c, false, w)
				draw_arc(P.call(12, 12), 3.2 * k, 0, TAU, 20, c, w, true)
				draw_circle(P.call(5.5, 12), 1.2 * k, c); draw_circle(P.call(18.5, 12), 1.2 * k, c)
			&"person":
				draw_circle(P.call(12, 7.5), 4.2 * k, c)
				draw_colored_polygon(PackedVector2Array([P.call(4, 21), P.call(6, 14), P.call(18, 14), P.call(20, 21)]), c)
			&"clock":
				draw_arc(P.call(12, 12), 9 * k, 0, TAU, 32, c, w, true)
				draw_line(P.call(12, 12), P.call(12, 6.5), c, w); draw_line(P.call(12, 12), P.call(16, 14), c, w)
			&"pin", &"route":
				draw_arc(P.call(12, 9), 6 * k, 0, TAU, 28, c, w, true)
				draw_polyline(PackedVector2Array([P.call(6.6, 11.5), P.call(12, 21.5), P.call(17.4, 11.5)]), c, w, true)
				draw_circle(P.call(12, 9), 2 * k, c)
			&"car":
				draw_polyline(PackedVector2Array([P.call(2, 16), P.call(2, 12), P.call(6, 11), P.call(8.5, 6), P.call(15.5, 6), P.call(18, 11), P.call(22, 12), P.call(22, 16), P.call(2, 16)]), c, w, true)
				draw_circle(P.call(7, 17), 2.4 * k, c); draw_circle(P.call(17, 17), 2.4 * k, c)
			&"job":
				draw_rect(Rect2(P.call(2, 8), Vector2(20, 13) * k), c, false, w)
				draw_polyline(PackedVector2Array([P.call(8, 8), P.call(8, 4.5), P.call(16, 4.5), P.call(16, 8)]), c, w)
				draw_line(P.call(2, 13), P.call(22, 13), c, w * 0.7)
			&"lock":
				draw_rect(Rect2(P.call(5, 11), Vector2(14, 10) * k), c)
				draw_arc(P.call(12, 11), 4.6 * k, PI, TAU, 16, c, w, true)
			&"star":
				var pts2 := PackedVector2Array()
				for i in 10:
					var r := (10.0 if i % 2 == 0 else 4.2) * k
					var a := -PI / 2 + i * PI / 5
					pts2.append(P.call(12, 12.5) + Vector2(cos(a), sin(a)) * r)
				draw_colored_polygon(pts2, c)
			&"tools":
				draw_line(P.call(5, 19), P.call(15, 9), c, w * 1.5, true)
				draw_arc(P.call(17, 7), 4 * k, -PI * 0.25, PI * 1.25, 16, c, w, true)
			_:
				draw_circle(P.call(12, 12), 4 * k, c)


# =====================================================================  Photo: picture or drawn placeholder
## texture != null: drawn "cover" (cropped to fill). Else a placeholder sky/ground with a
## silhouette for kind &"villa" / &"mansion" / &"flat" (anything else: villa).
class Photo extends Control:
	var texture: Texture2D
	var kind: StringName
	var radius := 10.0

	func _init(p_texture: Texture2D = null, p_kind: StringName = &"villa", min_size := Vector2(260, 140)) -> void:
		texture = p_texture; kind = p_kind
		custom_minimum_size = min_size
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		if texture:
			var ts := texture.get_size()
			var k := maxf(size.x / ts.x, size.y / ts.y)
			var src := Rect2((ts - size / k) / 2.0, size / k)
			draw_texture_rect_region(texture, r, src)
			return
		var sky := StyleBoxFlat.new()
		sky.set_corner_radius_all(int(radius)); sky.anti_aliasing = true
		sky.bg_color = Color(0.32, 0.47, 0.62)
		draw_style_box(sky, r)
		var gy := size.y * 0.72
		var ground := StyleBoxFlat.new()
		ground.bg_color = Color(0.29, 0.42, 0.25)
		ground.corner_radius_bottom_left = int(radius); ground.corner_radius_bottom_right = int(radius)
		ground.anti_aliasing = true
		draw_style_box(ground, Rect2(0, gy, size.x, size.y - gy))
		draw_circle(Vector2(size.x * 0.82, size.y * 0.24), size.y * 0.09, Color(1, 0.93, 0.7, 0.9))
		var wall := Color(0.9, 0.87, 0.8); var roof := Color(0.55, 0.27, 0.2); var win := Color(0.25, 0.32, 0.4)
		var cx := size.x * 0.45
		match kind:
			&"flat":
				var w := size.y * 0.55; var h := size.y * 0.62
				var x0 := cx - w / 2.0
				draw_rect(Rect2(x0, gy - h, w, h), wall)
				for row in 4:
					for col in 3:
						draw_rect(Rect2(x0 + 8 + col * (w - 16) / 3.0, gy - h + 8 + row * (h - 12) / 4.0, (w - 16) / 3.0 - 6, (h - 12) / 4.0 - 7), win)
			&"mansion":
				var w2 := size.y * 1.25; var h2 := size.y * 0.32
				var x1 := cx - w2 / 2.0
				draw_rect(Rect2(x1, gy - h2, w2, h2), wall)
				draw_colored_polygon(PackedVector2Array([Vector2(x1 - 6, gy - h2), Vector2(cx, gy - h2 - size.y * 0.2), Vector2(x1 + w2 + 6, gy - h2)]), roof)
				for col in 5:
					draw_rect(Rect2(x1 + 10 + col * (w2 - 20) / 5.0, gy - h2 + 9, (w2 - 20) / 5.0 - 10, h2 * 0.42), win)
				draw_rect(Rect2(cx - 8, gy - h2 * 0.5, 16, h2 * 0.5), roof)
			_:
				var w3 := size.y * 0.8; var h3 := size.y * 0.3
				var x2 := cx - w3 / 2.0
				draw_rect(Rect2(x2, gy - h3, w3, h3), wall)
				draw_colored_polygon(PackedVector2Array([Vector2(x2 - 8, gy - h3), Vector2(cx, gy - h3 - size.y * 0.22), Vector2(x2 + w3 + 8, gy - h3)]), roof)
				draw_rect(Rect2(x2 + 10, gy - h3 + 8, w3 * 0.25, h3 * 0.4), win)
				draw_rect(Rect2(x2 + w3 * 0.62, gy - h3 + 8, w3 * 0.25, h3 * 0.4), win)
				draw_rect(Rect2(cx - 7, gy - h3 * 0.55, 14, h3 * 0.55), roof)
				draw_circle(Vector2(x2 + w3 + size.y * 0.22, gy - size.y * 0.12), size.y * 0.12, Color(0.2, 0.36, 0.2))


# =====================================================================  Cycler: "< n/N >"
## Prev / count / next. In RTL the "previous" button is on the right and points right.
## Wraps around. Buttons are disabled while count <= 1.
class Cycler extends HBoxContainer:
	signal changed(index: int)
	var count := 1
	var index := 0
	var prev_btn: Button
	var next_btn: Button
	var num: Label

	func _init(kit: RefCounted, p_count := 1, p_index := 0) -> void:
		add_theme_constant_override(&"separation", 4)
		prev_btn = kit.icon_button(&"prev")
		next_btn = kit.icon_button(&"next")
		num = kit.ltr_label("", &"SmallLabel")
		num.custom_minimum_size = Vector2(64, 0)
		add_child(prev_btn); add_child(num); add_child(next_btn)       # RTL: prev ends up on the right
		prev_btn.pressed.connect(step.bind(-1))
		next_btn.pressed.connect(step.bind(1))
		set_count(p_count, p_index)

	func set_count(n: int, i := 0) -> void:
		count = maxi(n, 0)
		index = clampi(i, 0, maxi(count - 1, 0))
		_refresh()

	func step(d: int) -> void:
		if count <= 1: return
		index = posmod(index + d, count)
		_refresh()
		changed.emit(index)

	func _refresh() -> void:
		num.text = "%d/%d" % [index + 1, count] if count > 0 else "0/0"
		prev_btn.disabled = count <= 1
		next_btn.disabled = count <= 1


# =====================================================================  ListRow: icon + text (+ sub line) + trailing slot
## Trailing slot (`trailing`, an HBox at the end side) takes a cycler, a status icon or buttons.
class ListRow extends PanelContainer:
	var icon: Icon
	var title: Label
	var sub: Label
	var trailing: HBoxContainer

	func _init(kit: RefCounted, glyph: Variant, text: String, sub_text := "", glyph_color := Color(1, 1, 1, 0.96)) -> void:
		theme_type_variation = &"RowPanel"
		custom_minimum_size = Vector2(0, 64)
		var h: HBoxContainer = kit.hbox(14)
		add_child(h)
		icon = kit.icon(glyph, 34, glyph_color)
		icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(icon)
		var col: VBoxContainer = kit.vbox(0)
		col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		col.alignment = BoxContainer.ALIGNMENT_CENTER
		h.add_child(col)
		title = kit.ellipsis(kit.label(text))
		col.add_child(title)
		sub = kit.ellipsis(kit.label(sub_text, &"DimLabel"))
		sub.visible = sub_text != ""
		col.add_child(sub)
		trailing = kit.hbox(8)
		trailing.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(trailing)

	func set_texts(kit: RefCounted, text: String, sub_text := "") -> void:
		title.text = kit.t(text)
		sub.text = kit.t(sub_text)
		sub.visible = sub_text != ""


# =====================================================================  Sheet: modal window (dimmer + rounded panel + header)
## body: VBoxContainer to fill. header_extra: HBox between the title and the close button.
class Sheet extends Control:
	signal close_requested
	var kit: RefCounted
	var frame: PanelContainer
	var title_label: Label
	var title_icon: Icon
	var header_extra: HBoxContainer
	var close_btn: Button
	var body: VBoxContainer

	func _init(p_kit: RefCounted, title: String, glyph: Variant = null, min_size := Vector2(900, 560)) -> void:
		kit = p_kit
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_STOP
		var dim := ColorRect.new()
		dim.color = kit.C_DIM_BG
		dim.set_anchors_preset(Control.PRESET_FULL_RECT)
		dim.mouse_filter = Control.MOUSE_FILTER_STOP
		add_child(dim)
		var center := CenterContainer.new()
		center.set_anchors_preset(Control.PRESET_FULL_RECT)
		center.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(center)
		frame = kit.panel(&"", min_size)
		center.add_child(frame)
		var v: VBoxContainer = kit.vbox(12)
		frame.add_child(v)
		var head: HBoxContainer = kit.hbox(12)
		v.add_child(head)
		if glyph != null:
			title_icon = kit.icon(glyph, 36, kit.C_HEAD)
			title_icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			head.add_child(title_icon)
		title_label = kit.ellipsis(kit.label(title, &"TitleLabel"))
		title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		head.add_child(title_label)
		header_extra = kit.hbox(8)
		head.add_child(header_extra)
		close_btn = kit.icon_button(&"close", &"DangerButton")
		close_btn.pressed.connect(func() -> void: close_requested.emit())
		head.add_child(close_btn)                                      # RTL: far left
		var line := ColorRect.new()
		line.color = kit.C_LINE; line.custom_minimum_size = Vector2(0, 1)
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(line)
		body = kit.vbox(10)
		body.size_flags_vertical = Control.SIZE_EXPAND_FILL
		v.add_child(body)

	func set_title(s: String) -> void:
		title_label.text = kit.t(s)


# =====================================================================  Dialog: confirm / alert
class Dialog extends Control:
	signal closed(confirmed: bool)
	var kit: RefCounted
	var confirm_btn: Button
	var cancel_btn: Button
	var frame: PanelContainer

	func _init(p_kit: RefCounted, title: String, message: String, confirm_text := "موافق", cancel_text := "إلغاء", confirm_variant: StringName = &"AccentButton") -> void:
		kit = p_kit
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_STOP
		var dim := ColorRect.new(); dim.color = Color(0, 0, 0, 0.5)
		dim.set_anchors_preset(Control.PRESET_FULL_RECT); dim.mouse_filter = Control.MOUSE_FILTER_STOP
		add_child(dim)
		var center := CenterContainer.new(); center.set_anchors_preset(Control.PRESET_FULL_RECT)
		center.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(center)
		frame = kit.panel(&"", Vector2(560, 0))
		center.add_child(frame)
		var v: VBoxContainer = kit.vbox(16)
		frame.add_child(v)
		v.add_child(kit.label(title, &"TitleLabel"))
		var msg: Label = kit.label(message, &"", HORIZONTAL_ALIGNMENT_LEFT, true)
		msg.custom_minimum_size = Vector2(520, 0)
		v.add_child(msg)
		var row: HBoxContainer = kit.hbox(12)
		v.add_child(row)
		# primary action at the END side (left in RTL), like the screens' action bars
		if cancel_text != "":
			cancel_btn = kit.button(cancel_text, &"GhostButton", 200)
			cancel_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			cancel_btn.pressed.connect(finish.bind(false))
			row.add_child(cancel_btn)
		confirm_btn = kit.button(confirm_text, confirm_variant, 200)
		confirm_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		confirm_btn.pressed.connect(finish.bind(true))
		row.add_child(confirm_btn)

	func finish(ok: bool) -> void:
		if is_queued_for_deletion(): return
		kit.ui_sound.emit(&"confirm" if ok else &"close")
		closed.emit(ok)
		queue_free()


# =====================================================================  Bubble: tappable prompt ("press to enter ...") with a tail
## Place with show_at(anchor): the tail tip touches `anchor` (screen position), body above it.
class Bubble extends PanelContainer:
	signal pressed
	var kit: RefCounted
	var icon: Icon
	var text_label: Label
	var anchor := Vector2.ZERO
	const TAIL := 14.0

	func _init(p_kit: RefCounted) -> void:
		kit = p_kit
		theme_type_variation = &"BubblePanel"
		custom_minimum_size = Vector2(0, 64)
		mouse_filter = Control.MOUSE_FILTER_STOP
		var h: HBoxContainer = kit.hbox(10)
		h.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(h)
		icon = kit.icon(&"pin", 30, kit.C_HEAD)
		icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(icon)
		text_label = kit.label("", &"BigLabel")
		text_label.clip_text = false
		text_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(text_label)
		resized.connect(_place)

	func set_content(text: String, glyph: Variant = &"pin") -> void:
		text_label.text = kit.t(text)
		icon.set_glyph(glyph, kit.C_HEAD)
		reset_size()

	func show_at(p: Vector2) -> void:
		anchor = p
		_place()

	func _place() -> void:
		var vp := get_viewport_rect().size if is_inside_tree() else Vector2(1280, 720)
		var pos := anchor - Vector2(size.x / 2.0, size.y + TAIL)
		pos.x = clampf(pos.x, 8.0, vp.x - size.x - 8.0)
		pos.y = clampf(pos.y, 8.0, vp.y - size.y - 8.0)
		position = pos
		queue_redraw()

	func _draw() -> void:                                            # tail below the panel, pointing at the anchor
		var tip := anchor - position
		var bx := clampf(tip.x, 22.0, size.x - 22.0)
		var y := size.y - 1.0
		draw_colored_polygon(PackedVector2Array([Vector2(bx - 12, y), Vector2(bx + 12, y), Vector2(bx, y + TAIL)]), Color(0.05, 0.07, 0.09, 0.88))
		draw_polyline(PackedVector2Array([Vector2(bx - 12, y + 1), Vector2(bx, y + TAIL), Vector2(bx + 12, y + 1)]), Color(1, 1, 1, 0.3), 2.0, true)

	func _gui_input(e: InputEvent) -> void:
		if (e is InputEventMouseButton and not e.pressed and e.button_index == MOUSE_BUTTON_LEFT):
			kit.ui_sound.emit(&"tap")
			pressed.emit()
			accept_event()


# =====================================================================  Host: the one root for screens, dialogs, toasts, bubble
## Put it on its own CanvasLayer above the Hud. It never takes touches itself
## (mouse_filter IGNORE): only open screens/dialogs and the bubble do.
class Host extends Control:
	signal modal_changed(is_open: bool)         ## a screen/dialog opened (true) or the last one closed (false)
	signal bubble_pressed
	var kit: RefCounted
	var screens: Control
	var dialogs: Control
	var toasts: VBoxContainer
	var bubble: Bubble
	var _queue: Array[Array] = []               # [text, kind]
	var _toast_busy := false
	var _was_modal := false

	func _init(p_kit: RefCounted) -> void:
		kit = p_kit
		name = "UiHost"
		theme = kit.theme
		layout_direction = Control.LAYOUT_DIRECTION_RTL
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		screens = _layer("Screens")
		bubble = Bubble.new(kit)
		bubble.visible = false
		bubble.pressed.connect(func() -> void: bubble_pressed.emit())
		add_child(bubble)
		dialogs = _layer("Dialogs")
		toasts = kit.vbox(8)
		toasts.name = "Toasts"
		toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
		toasts.set_anchors_preset(Control.PRESET_CENTER_TOP)
		toasts.grow_horizontal = Control.GROW_DIRECTION_BOTH
		toasts.position.y = 22
		add_child(toasts)

	func _layer(n: String) -> Control:
		var c := Control.new()
		c.name = n
		c.set_anchors_preset(Control.PRESET_FULL_RECT)
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(c)
		c.child_exiting_tree.connect(func(_n: Node) -> void: _check_modal.call_deferred())
		return c

	# ---- screens
	## Show a screen (any Control). If it has a `close_requested` signal, the host closes it on that signal.
	func open(screen: Control) -> void:
		if screen.get_parent() != screens:
			screens.add_child(screen)
		screen.visible = true
		screen.modulate.a = 0.0
		kit.fade(screen, 1.0)
		kit.ui_sound.emit(&"open")
		hide_bubble()
		_check_modal()

	func close(screen: Control) -> void:
		if screen == null or screen.get_parent() != screens: return
		kit.ui_sound.emit(&"close")
		screens.remove_child(screen)                                  # kept alive: the caller may reopen it
		_check_modal()

	func close_all() -> void:
		for d in dialogs.get_children(): d.queue_free()
		for s in screens.get_children(): screens.remove_child(s)
		_check_modal()

	func top_screen() -> Control:
		return screens.get_child(-1) as Control if screens.get_child_count() > 0 else null

	# ---- dialogs
	func confirm(title: String, message: String, confirm_text := "موافق", cancel_text := "إلغاء", variant: StringName = &"AccentButton") -> Dialog:
		var d := Dialog.new(kit, title, message, confirm_text, cancel_text, variant)
		dialogs.add_child(d)
		d.frame.modulate.a = 0.0
		kit.fade(d.frame, 1.0)
		kit.ui_sound.emit(&"open")
		_check_modal()
		return d

	func alert(title: String, message: String) -> Dialog:
		return confirm(title, message, "حسناً", "", &"Button")

	# ---- toasts (queued, one at a time, never take touches)
	## kind: &"info", &"ok", &"error"
	func toast(text: String, kind: StringName = &"info") -> void:
		_queue.append([text, kind])
		if not _toast_busy: _next_toast()

	func _next_toast() -> void:
		if _queue.is_empty():
			_toast_busy = false
			return
		_toast_busy = true
		var item: Array = _queue.pop_front()
		var p: PanelContainer = kit.panel(&"ToastPanel")
		p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var h: HBoxContainer = kit.hbox(10)
		var col: Color = {&"ok": kit.C_GOOD, &"error": kit.C_BAD}.get(item[1], kit.C_HEAD)
		var gl: StringName = {&"ok": &"check", &"error": &"cross"}.get(item[1], &"dot")
		var ic: Icon = kit.icon(gl, 22 if gl != &"dot" else 12, col)
		ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(ic)
		var l: Label = kit.label(item[0], &"BigLabel"); l.clip_text = false
		h.add_child(l)
		p.add_child(h)
		toasts.add_child(p)
		kit.ui_sound.emit(&"error" if item[1] == &"error" else &"toast")
		p.modulate.a = 0.0
		kit.fade(p, 1.0)
		var timer := get_tree().create_timer(kit.T_TOAST) if is_inside_tree() else null
		if timer == null:
			p.queue_free(); _toast_busy = false; return
		await timer.timeout
		var tw: Tween = kit.fade(p, 0.0)
		if tw: await tw.finished
		p.queue_free()
		_next_toast()

	func toast_visible() -> String:
		for p in toasts.get_children():
			if not p.is_queued_for_deletion():
				return ((p.get_child(0) as HBoxContainer).get_child(1) as Label).text
		return ""

	# ---- prompt bubble
	func show_bubble(text: String, anchor: Vector2, glyph: Variant = &"pin") -> void:
		if is_blocking(): return
		var was := bubble.visible
		bubble.set_content(text, glyph)
		bubble.visible = true
		bubble.show_at(anchor)
		if not was:
			bubble.modulate.a = 0.0
			kit.fade(bubble, 1.0)

	func hide_bubble() -> void:
		bubble.visible = false

	# ---- input gate for main.gd's _input()
	func is_blocking() -> bool:
		return screens.get_child_count() > 0 or _live_dialogs() > 0

	## true = this touch belongs to the UI; main.gd's _input() should return without handling it.
	func captures(e: InputEvent) -> bool:
		if not is_visible_in_tree(): return false
		if is_blocking():
			return e is InputEventScreenTouch or e is InputEventScreenDrag or e is InputEventMouse
		if bubble.visible and e is InputEventScreenTouch and e.pressed:
			return bubble.get_global_rect().grow(6).has_point(e.position)
		return false

	func _live_dialogs() -> int:
		var n := 0
		for d in dialogs.get_children():
			if not d.is_queued_for_deletion(): n += 1
		return n

	func _check_modal() -> void:
		if not is_inside_tree(): return
		var m := is_blocking()
		if m != _was_modal:
			_was_modal = m
			modal_changed.emit(m)

	# ---- Android back / Escape: close the topmost dialog, else the top screen
	func back() -> bool:
		for i in range(dialogs.get_child_count() - 1, -1, -1):
			var d := dialogs.get_child(i)
			if d is Dialog and not d.is_queued_for_deletion():
				(d as Dialog).finish(false); return true
		var s := top_screen()
		if s:
			if s.has_signal(&"close_requested"): s.emit_signal(&"close_requested")
			else: close(s)
			return true
		return false

	func _notification(what: int) -> void:
		if what == NOTIFICATION_WM_GO_BACK_REQUEST:
			back()

	func _unhandled_input(e: InputEvent) -> void:
		if e.is_action_pressed(&"ui_cancel") and is_blocking():
			back()
			get_viewport().set_input_as_handled()
