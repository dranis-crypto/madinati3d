#!/usr/bin/env python3
# Rebuilds main_patched_v2.gd = current main.gd + UI kit hunks + jobs hunks, and main_gd_v2.patch (unified diff).
# Every anchor must match exactly once, otherwise it stops (no silent fuzz).
# Usage: python3 -I build_v2.py   (reads v2/main_current.gd = copy of /home/claude/godot/game/main.gd)
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
src = open(os.path.join(HERE, "main_current.gd"), encoding="utf-8").read()
s = src

def rep(a, b):
    global s
    n = s.count(a)
    if n != 1: sys.exit("anchor found %d times: %r" % (n, a[:80]))
    s = s.replace(a, b)

# ---------------------------------------------------------------- UI kit (agents/ui/integration/main_gd_ui_kit.patch, rebased)
rep('''var credits_label: Label = null                    # touch index -> [start position, moved]
''', '''var credits_label: Label = null                    # touch index -> [start position, moved]
# ---- UI kit (res://ui/): Control-based screens, dialogs, toasts, prompt bubble
const UiKit := preload("res://ui/ui_kit.gd")
const LicenceOfficeUI := preload("res://ui/licence_office_ui.gd")
const RealEstateUI := preload("res://ui/real_estate_ui.gd")
var kit: UiKit = null
var ui_host: UiKit.Host = null
''')
rep('''	cr.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); cr.position = Vector2(12, -20); layer.add_child(cr); credits_label = cr
''', '''	cr.set_anchors_preset(Control.PRESET_BOTTOM_LEFT); cr.position = Vector2(12, -20); layer.add_child(cr); credits_label = cr
	kit = UiKit.new()                                   # loads res://fonts/IBMPlexSansArabic-Bold.ttf
	var kit_layer := CanvasLayer.new(); kit_layer.layer = 5; add_child(kit_layer)     # above the Hud layer (1)
	ui_host = kit.make_host(); kit_layer.add_child(ui_host)
	ui_host.modal_changed.connect(func(is_open: bool) -> void:     # drop held sticks / buttons when a screen opens
		if is_open: joy_id = -1; joy_vec = Vector2.ZERO; look_id = -1; sprint = false; auto_run = false; car_held.clear())
	get_tree().set_quit_on_go_back(false)               # Android back closes the top screen instead of quitting
	# ---- jobs (res://jobs/): licences, duty, ranks, pay, EMS calls, staff access
	jobs_bridge = JobsBridge.new(); jobs_bridge.name = "Jobs"
	jobs_bridge.setup(self)                             # loads res://jobs/data/*.json and user://saves/local.json
	add_child(jobs_bridge)
	jobs_bridge.set_toast_sink(func(t: String, k: StringName) -> void: ui_host.toast(t, k))   # one toast system: the UI kit's

func _notification(what: int) -> void:
	if jobs_bridge and (what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST):
		jobs_bridge.on_app_paused()                     # save the profile when Android sends the app to background
''')
rep('''func _input(e: InputEvent) -> void:
	var vs := get_viewport().get_visible_rect().size
''', '''func _input(e: InputEvent) -> void:
	if ui_host and ui_host.captures(e): return          # touches on an open screen / dialog / bubble belong to the UI
	if jobs_bridge and not map_full and not lift_menu and jobs_bridge.touch(e): return   # call card, treatment, job context button
	var vs := get_viewport().get_visible_rect().size
''')
s = s.rstrip("\n") + '''

# ------------------------------------------------------------------ UI kit screens
func open_licence_office() -> void:                  # hospital reception desk (opened by the jobs context button)
	var scr := LicenceOfficeUI.new(kit, ui_host)
	scr.set_jobs(jobs_bridge.licence_office_jobs())
	scr.licence_requested.connect(func(job_id: String) -> void:
		var err: String = jobs_bridge.request_licence(job_id)
		if err == "": scr.set_jobs(jobs_bridge.licence_office_jobs())
		else: scr.fail(err))
	scr.duty_requested.connect(func(job_id: String, on: bool) -> void:
		var err: String = jobs_bridge.request_duty(job_id, on)
		if err == "": scr.set_jobs(jobs_bridge.licence_office_jobs())
		else: scr.fail(err))
	ui_host.open(scr)

func open_real_estate() -> void:                     # example wiring (not opened anywhere yet)
	var scr := RealEstateUI.new(kit, ui_host)
	scr.set_data(0, [], [])                             # TODO: money, listings (buildings.json homes), owned
	scr.buy_requested.connect(func(id: String) -> void:
		pass)                                           # TODO: buy -> scr.set_data(...) + ui_host.toast(...), or scr.fail(...)
	scr.preview_requested.connect(func(id: String) -> void:
		pass)                                           # TODO: close the screen, open the full map centred on the property
	scr.route_requested.connect(func(id: String) -> void:
		pass)                                           # TODO: route_dest / route_build() to the property, ui_host.close(scr)
	ui_host.open(scr)
'''

# ---------------------------------------------------------------- jobs (main_gd_jobs.patch, rebased)
rep('''const MAP_RECT := Rect2(14, 14, 230, 230)
''', '''const MAP_RECT := Rect2(14, 14, 230, 230)
# ---- jobs core (res://jobs/, see agents/gameplay/README.md): licences, duty, ranks, pay, EMS calls, staff access
const JobsBridge := preload("res://jobs/jobs_bridge.gd")
var jobs_bridge: JobsBridge = null
''')
rep('''func is_staff() -> bool:
	return true          # TODO: when jobs/login exist, only hospital members (doctors, nurses) return true
''', '''func is_staff() -> bool:
	return jobs_bridge != null and jobs_bridge.is_staff()          # hospital (EMS) licence holder, any rank

func can_lift(level: int) -> bool:                                 # floor 0 public, 1 and -1 staff (jobs_config.json access.lift)
	return jobs_bridge != null and jobs_bridge.can_lift(level)

func garage_ok() -> bool:                                          # staff garage: on foot any staff; private car paramedic+; ambulance its driver
	return jobs_bridge != null and jobs_bridge.garage_ok()
''')
rep('''	if level == -1 and not is_staff(): return
''', '''	if not can_lift(level): return
''')
rep('''	var want := 1.0 if (is_staff() and who.distance_to(bp + Vector3(0, 0, -3.2)) < 11.0) else 0.0
''', '''	var want := 1.0 if (garage_ok() and who.distance_to(bp + Vector3(0, 0, -3.2)) < 11.0) else 0.0
''')
rep('''var swing_doors: Array = []      # [node, base_rot_y, sign, centre(global), t]
''', '''var swing_doors: Array = []      # [node, base_rot_y, sign, centre(global), t, door id, blocker CollisionShape3D]
''')
rep('''			swing_doors.append([m, m.rotation.y, -1.0 if parts[3].begins_with("n") else 1.0, c, 0.0])
''', '''			# jobs: invisible blocker, solid only while this door is locked for the player (doors have no collision)
			var blk := StaticBody3D.new(); var bcs := CollisionShape3D.new(); var bbx := BoxShape3D.new()
			var ab0 := m.mesh.get_aabb(); bbx.size = (ab0.size * m.scale.abs()).max(Vector3(0.15, 0.15, 0.15))
			bcs.shape = bbx; bcs.disabled = true; blk.add_child(bcs); m.add_child(blk); blk.position = ab0.get_center()
			blk.scale = Vector3.ONE / m.scale.abs().max(Vector3(0.001, 0.001, 0.001))
			swing_doors.append([m, m.rotation.y, -1.0 if parts[3].begins_with("n") else 1.0, c, 0.0, int(parts[1]), bcs])
''')
rep('''	if model.state == CharacterRig.S.SIT: return true
	return model.state == CharacterRig.S.GROUND and nearest_seat() != null
''', '''	if model.state == CharacterRig.S.SIT: return true
	if jobs_bridge and jobs_bridge.context_code() != "": return false     # a job action (reception, lockers, MMU, patient) owns the "enter" slot
	return model.state == CharacterRig.S.GROUND and nearest_seat() != null
''')
rep('''	for d in swing_doors:
		var want := 1.0 if (not in_car and pp.distance_to(d[3]) < 2.3) else 0.0
''', '''	for d in swing_doors:
		var ok: bool = jobs_bridge == null or jobs_bridge.door_allowed(d[5])
		(d[6] as CollisionShape3D).disabled = ok
		var want := 1.0 if (ok and not in_car and pp.distance_to(d[3]) < 2.3) else 0.0
''')
rep('''		var want2 := 1.0 if (is_staff() and who.distance_to(roll_door.global_position) < (14.0 if in_car else 7.0)) else 0.0
''', '''		var want2 := 1.0 if (garage_ok() and who.distance_to(roll_door.global_position) < (14.0 if in_car else 7.0)) else 0.0
''')
rep('''	model.setup(entry[0], entry[1])
''', '''	model.setup(entry[0], entry[1])
	if jobs_bridge: jobs_bridge.apply_uniform(entry)     # uniform model while on duty (no-op until uniform models exist)
''')
rep('''		arrow(r.get_center(), heading(), 11)
''', '''		if m.jobs_bridge:                                               # job points, patient, ER, ambulance (stick to the edge)
			for mk in m.jobs_bridge.markers():
				var mp: Vector2 = to_mini.call(mk.pos)
				m.jobs_bridge.hud.draw_marker(self, mp.clamp(r.position + Vector2(10, 10), r.end - Vector2(10, 10)), mk, 6.0)
		arrow(r.get_center(), heading(), 11)
''')
rep('''		if m.car and not m.in_car: draw_rect(Rect2(o + map_px(m.car.global_position) * k - Vector2(6, 6), Vector2(12, 12)), Color(0.25, 0.6, 1.0))
''', '''		if m.jobs_bridge:
			for mk in m.jobs_bridge.markers(): m.jobs_bridge.hud.draw_marker(self, o + map_px(mk.pos) * k, mk, 9.0)
		if m.car and not m.in_car: draw_rect(Rect2(o + map_px(m.car.global_position) * k - Vector2(6, 6), Vector2(12, 12)), Color(0.25, 0.6, 1.0))
''')
rep('''			var locked: bool = lv == -1 and not main.is_staff()
''', '''			var locked: bool = not main.can_lift(lv)
''')
rep('''		minimap()
		if main.in_car:
''', '''		minimap()
		if main.jobs_bridge: main.jobs_bridge.draw(self)                 # job chip, money, call card, treatment, context button
		if main.in_car:
''')

open(os.path.join(OUT, "main_patched_v2.gd"), "w", encoding="utf-8").write(s)
d = subprocess.run(["diff", "-u", "--label", "a/main.gd", "--label", "b/main.gd", os.path.join(HERE, "main_current.gd"),
                    os.path.join(OUT, "main_patched_v2.gd")], capture_output=True, text=True).stdout
open(os.path.join(OUT, "main_gd_v2.patch"), "w", encoding="utf-8").write(d)
print("ok: %d hunks" % d.count("\n@@"))
