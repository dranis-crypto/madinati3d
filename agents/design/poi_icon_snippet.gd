# proposal: replaces the match in poi_icon(); geometry in units of s (half the icon size), y down
const POI_COL := {
	"hospital": Color(0.85, 0.16, 0.18),
	"police": Color(0.13, 0.33, 0.75),
	"town_hall": Color(0.45, 0.33, 0.70),
	"supermarket": Color(0.16, 0.60, 0.32),
	"fuel": Color(0.93, 0.50, 0.08),
	"bank": Color(0.04, 0.48, 0.46),
	"garage": Color(0.36, 0.40, 0.47),
	"cafe": Color(0.52, 0.33, 0.18),
	"clothes": Color(0.82, 0.24, 0.54),
}

func poi_icon(c: Vector2, kind: String, s: float) -> void:
	if poi_box == null:
		poi_box = StyleBoxFlat.new(); poi_box.anti_aliasing = true
		poi_box.shadow_color = Color(0, 0, 0, 0.35); poi_box.shadow_size = 3; poi_box.shadow_offset = Vector2(0, 1)
		poi_box.border_color = Color(1, 1, 1, 0.95); poi_box.set_border_width_all(1)
	poi_box.set_corner_radius_all(int(s * 0.45))
	var bg: Color = POI_COL.get(kind, Color(0.4, 0.4, 0.4)); poi_box.bg_color = bg
	draw_style_box(poi_box, Rect2(c - Vector2(s, s), Vector2(s, s) * 2))
	var W := Color.WHITE
	match kind:
		"hospital":
			draw_string(ThemeDB.fallback_font, c + Vector2(-s * 0.42, s * 0.5), "H", HORIZONTAL_ALIGNMENT_LEFT, -1, int(s * 1.45), W)
		"police":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.58, -0.58) * s, c + Vector2(0.00, -0.76) * s, c + Vector2(0.58, -0.58) * s, c + Vector2(0.52, 0.08) * s, c + Vector2(0.00, 0.72) * s, c + Vector2(-0.52, 0.08) * s]), W)
			draw_colored_polygon(PackedVector2Array([c + Vector2(0.00, -0.38) * s, c + Vector2(0.10, -0.12) * s, c + Vector2(0.36, -0.12) * s, c + Vector2(0.15, 0.04) * s, c + Vector2(0.23, 0.30) * s, c + Vector2(0.00, 0.14) * s, c + Vector2(-0.23, 0.30) * s, c + Vector2(-0.15, 0.04) * s, c + Vector2(-0.36, -0.12) * s, c + Vector2(-0.10, -0.12) * s]), bg)
		"town_hall":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.72, -0.28) * s, c + Vector2(0.00, -0.72) * s, c + Vector2(0.72, -0.28) * s]), W)
			draw_rect(Rect2(c + Vector2(-0.72, 0.46) * s, Vector2(1.44, 0.18) * s), W)
			draw_rect(Rect2(c + Vector2(-0.58, -0.20) * s, Vector2(0.18, 0.60) * s), W)
			draw_rect(Rect2(c + Vector2(-0.24, -0.20) * s, Vector2(0.18, 0.60) * s), W)
			draw_rect(Rect2(c + Vector2(0.06, -0.20) * s, Vector2(0.18, 0.60) * s), W)
			draw_rect(Rect2(c + Vector2(0.40, -0.20) * s, Vector2(0.18, 0.60) * s), W)
		"supermarket":
			draw_polyline(PackedVector2Array([c + Vector2(-0.74, -0.56) * s, c + Vector2(-0.48, -0.56) * s, c + Vector2(-0.26, 0.26) * s, c + Vector2(0.52, 0.26) * s]), W, max(1.0, 0.13 * s), true)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.42, -0.40) * s, c + Vector2(0.70, -0.40) * s, c + Vector2(0.54, 0.10) * s, c + Vector2(-0.29, 0.10) * s]), W)
			draw_circle(c + Vector2(-0.16, 0.52) * s, 0.14 * s, W)
			draw_circle(c + Vector2(0.42, 0.52) * s, 0.14 * s, W)
		"fuel":
			draw_rect(Rect2(c + Vector2(-0.56, -0.62) * s, Vector2(0.70, 1.28) * s), W)
			draw_rect(Rect2(c + Vector2(-0.43, -0.47) * s, Vector2(0.44, 0.34) * s), bg)
			draw_polyline(PackedVector2Array([c + Vector2(0.14, -0.08) * s, c + Vector2(0.42, -0.08) * s, c + Vector2(0.42, 0.40) * s, c + Vector2(0.60, 0.40) * s, c + Vector2(0.60, -0.38) * s, c + Vector2(0.40, -0.60) * s]), W, max(1.0, 0.12 * s), true)
		"bank":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.74, -0.44) * s, c + Vector2(0.74, -0.44) * s, c + Vector2(0.74, 0.44) * s, c + Vector2(-0.74, 0.44) * s]), W)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.60, -0.30) * s, c + Vector2(0.60, -0.30) * s, c + Vector2(0.60, 0.30) * s, c + Vector2(-0.60, 0.30) * s]), bg)
			draw_circle(c + Vector2(0.00, 0.00) * s, 0.20 * s, W)
			draw_circle(c + Vector2(-0.42, 0.00) * s, 0.07 * s, W)
			draw_circle(c + Vector2(0.42, 0.00) * s, 0.07 * s, W)
		"garage":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.72, 0.00) * s, c + Vector2(-0.50, -0.46) * s, c + Vector2(0.50, -0.46) * s, c + Vector2(0.72, 0.00) * s, c + Vector2(0.72, 0.42) * s, c + Vector2(-0.72, 0.42) * s]), W)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.42, -0.10) * s, c + Vector2(-0.32, -0.33) * s, c + Vector2(0.32, -0.33) * s, c + Vector2(0.42, -0.10) * s]), bg)
			draw_rect(Rect2(c + Vector2(-0.66, 0.42) * s, Vector2(0.28, 0.22) * s), W)
			draw_rect(Rect2(c + Vector2(0.38, 0.42) * s, Vector2(0.28, 0.22) * s), W)
			draw_circle(c + Vector2(-0.48, 0.16) * s, 0.10 * s, bg)
			draw_circle(c + Vector2(0.48, 0.16) * s, 0.10 * s, bg)
		"cafe":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.62, -0.16) * s, c + Vector2(0.34, -0.16) * s, c + Vector2(0.27, 0.44) * s, c + Vector2(-0.55, 0.44) * s]), W)
			draw_polyline(PackedVector2Array([c + Vector2(0.30, -0.04) * s, c + Vector2(0.52, -0.02) * s, c + Vector2(0.56, 0.16) * s, c + Vector2(0.46, 0.30) * s, c + Vector2(0.28, 0.30) * s]), W, max(1.0, 0.11 * s), true)
			draw_rect(Rect2(c + Vector2(-0.72, 0.52) * s, Vector2(1.20, 0.11) * s), W)
			draw_polyline(PackedVector2Array([c + Vector2(-0.36, -0.32) * s, c + Vector2(-0.28, -0.66) * s]), W, max(1.0, 0.09 * s), true)
			draw_polyline(PackedVector2Array([c + Vector2(-0.06, -0.32) * s, c + Vector2(0.02, -0.66) * s]), W, max(1.0, 0.09 * s), true)
		"clothes":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.24, -0.62) * s, c + Vector2(-0.12, -0.48) * s, c + Vector2(0.12, -0.48) * s, c + Vector2(0.24, -0.62) * s, c + Vector2(0.72, -0.38) * s, c + Vector2(0.54, -0.04) * s, c + Vector2(0.38, -0.14) * s, c + Vector2(0.38, 0.64) * s, c + Vector2(-0.38, 0.64) * s, c + Vector2(-0.38, -0.14) * s, c + Vector2(-0.54, -0.04) * s, c + Vector2(-0.72, -0.38) * s]), W)
