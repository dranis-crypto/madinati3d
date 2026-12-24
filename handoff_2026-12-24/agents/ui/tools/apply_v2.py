# applies the HUD v2 hooks to <game>/main.gd and <game>/jobs/jobs_hud.gd (idempotency: fails if anchors are missing)
import sys
g=sys.argv[1]
def patch(p, pairs):
    s=open(p).read()
    for a,b in pairs:
        assert s.count(a)==1, (p, a[:80], s.count(a)); s=s.replace(a,b)
    open(p,'w').write(s)
patch(g+'/main.gd', [
('const RealEstateUI := preload("res://ui/real_estate_ui.gd")\n',
 'const RealEstateUI := preload("res://ui/real_estate_ui.gd")\n# ---- HUD v2 (UX v2) BEGIN\nconst HudV2 := preload("res://ui/hud_v2.gd")\nvar hud2: HudV2 = null                # null = old HUD (run with --hudv1)\nfunc hit(n: String, p: Vector2, r: float) -> bool:      # button hit test: v2 geometry, else the old round buttons\n\treturn hud2.hit(n, p) if hud2 else p.distance_to(btn_pos(n)) < r\n# ---- HUD v2 END\n'),
('''	func _draw() -> void:
		lift_menu_draw()
''','''	func _draw() -> void:
		if main.hud2: main.hud2.draw(self); return      # HUD v2
		lift_menu_draw()
'''),
('''	if joy_id >= 0: return joy_origin
	var vs := get_viewport().get_visible_rect().size
''','''	if joy_id >= 0: return joy_origin
	if hud2: return hud2.joy_rest()                    # HUD v2
	var vs := get_viewport().get_visible_rect().size
'''),
('''func btn_pos(n: String) -> Vector2:
	var vs := get_viewport().get_visible_rect().size
''','''func btn_pos(n: String) -> Vector2:
	if hud2: return hud2.btn_pos(n)                    # HUD v2
	var vs := get_viewport().get_visible_rect().size
'''),
('''	jobs_bridge.set_toast_sink(func(t: String, k: StringName) -> void: ui_host.toast(t, k))   # one toast system: the UI kit's
''','''	jobs_bridge.set_toast_sink(func(t: String, k: StringName) -> void: ui_host.toast(t, k))   # one toast system: the UI kit's
	if not "--hudv1" in OS.get_cmdline_user_args():     # HUD v2: money, job status and the context chip are drawn by hud_v2
		hud2 = HudV2.new(self); jobs_bridge.hud.v2 = true
		fps_label.visible = false
'''),
('''			if map_tex and MAP_RECT.has_point(e.position):''','''			if map_tex and (hud2.minimap_hit(e.position) if hud2 else MAP_RECT.has_point(e.position)):'''),
('''			if in_car:
				for b in ["c_left", "c_right", "c_gas", "c_brake"]:
					if e.position.distance_to(btn_pos(b)) < 75: car_held[e.index] = b; return
				if e.position.distance_to(btn_pos("c_exit")) < 50: car_held.clear(); toggle_car(); return''','''			if hud2 and hud2.hit("phone", e.position): hud2.phone_tap(); return     # HUD v2
			if in_car:
				for b in ["c_left", "c_right", "c_gas", "c_brake"]:
					if hit(b, e.position, 75): car_held[e.index] = b; return
				if hit("c_exit", e.position, 50): car_held.clear(); toggle_car(); return'''),
('''			if e.position.distance_to(btn_pos("fly")) < 38 and (fly or can_fly()): fly_toggle(); return''','''			if hit("fly", e.position, 38) and (fly or can_fly()): fly_toggle(); return'''),
('''					if e.position.distance_to(btn_pos(b)) < 55: fly_held[e.index] = b; return
				if e.position.distance_to(btn_pos("fly_fast")) < 50: fly_fast = not fly_fast; return
				if e.position.distance_to(btn_pos("fly_land")) < 50: fly_land(); return''','''					if hit(b, e.position, 55): fly_held[e.index] = b; return
				if hit("fly_fast", e.position, 50): fly_fast = not fly_fast; return
				if hit("fly_land", e.position, 50): fly_land(); return'''),
('''			if not fly and e.position.distance_to(btn_pos("jump")) < 48:''','''			if not fly and hit("jump", e.position, 48):'''),
('''			if not fly and e.position.distance_to(btn_pos("cam")) < 38: cam_far = not cam_far; return
			if not fly and e.position.distance_to(btn_pos("char")) < 38:''','''			if not fly and hit("cam", e.position, 38): cam_far = not cam_far; return
			if not fly and hit("char", e.position, 38):'''),
('''			if not fly and near_car() and e.position.distance_to(btn_pos("enter")) < 44: toggle_car(); return''','''			if not fly and hud2 and hud2.hit("enter", e.position): hud2.do_action(); return     # HUD v2: the one action chip (car > lift > job > sit > door)
			if not fly and near_car() and e.position.distance_to(btn_pos("enter")) < 44: toggle_car(); return'''),
('''	if fps_label: fps_label.text = "%d FPS" % Engine.get_frames_per_second(); fps_label.visible = not map_full''','''	if fps_label: fps_label.text = "%d FPS" % Engine.get_frames_per_second(); fps_label.visible = not map_full and (hud2 == null or "--fps" in OS.get_cmdline_user_args())'''),
])
patch(g+'/jobs/jobs_hud.gd', [
('''var _vs := Vector2(1280, 720)
''','''var _vs := Vector2(1280, 720)
var v2 := false                      # HUD v2 (res://ui/hud_v2.gd) draws money, job status and the context chip itself
'''),
('''	# money
	_text(''','''	# money
	if not v2: _text('''),
('''	if js.has_licence(pid, job):
		var rn''','''	if js.has_licence(pid, job) and not v2:
		var rn'''),
('''	if label != "" and slot_free and st != EmsJob.S.TREATING:''','''	if label != "" and slot_free and st != EmsJob.S.TREATING and not v2:'''),
])
print("ok")
