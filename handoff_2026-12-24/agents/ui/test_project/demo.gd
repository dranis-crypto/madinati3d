extends Node
## Screenshot driver:  godot -- --case=NAME --shot=out.png
## Cases: licence_locked licence_confirm licence_on_duty estate_list estate_confirm estate_owned estate_owned_empty hud_bubble_toast

const UiKit := preload("res://ui/ui_kit.gd")
const Licence := preload("res://ui/licence_office_ui.gd")
const Estate := preload("res://ui/real_estate_ui.gd")
const F := preload("res://tests/fixtures.gd")

var kit: UiKit
var host: UiKit.Host


class Backdrop extends Control:             # stand-in for the 3D view + Hud
	func _draw() -> void:
		var s := size
		for i in 24:
			var k := float(i) / 23.0
			draw_rect(Rect2(0, s.y * 0.55 * k, s.x, s.y * 0.55 / 23.0 + 1), Color(0.45, 0.62, 0.8).lerp(Color(0.78, 0.84, 0.9), k))
		draw_rect(Rect2(0, s.y * 0.55, s.x, s.y * 0.45), Color(0.33, 0.33, 0.35))
		var x := 0.0; var n := 0
		while x < s.x:
			var w := 90.0 + float((n * 53) % 70); var h := 140.0 + float((n * 97) % 180)
			draw_rect(Rect2(x, s.y * 0.55 - h, w - 6, h), Color(0.72, 0.68, 0.6).darkened(float(n % 3) * 0.12))
			for r in int(h / 34):
				for c in int(w / 30):
					draw_rect(Rect2(x + 8 + c * 28, s.y * 0.55 - h + 10 + r * 34, 14, 18), Color(0.25, 0.3, 0.38))
			x += w; n += 1
		draw_rect(Rect2(14, 14, 230, 230), Color(0.2, 0.22, 0.24)); draw_rect(Rect2(14, 14, 230, 230), Color(1, 1, 1, 0.5), false, 2)
		draw_circle(Vector2(190, s.y - 165), 92, Color(0.08, 0.09, 0.1, 0.28)); draw_circle(Vector2(190, s.y - 165), 40, Color(0.92, 0.92, 0.92, 0.85))
		draw_circle(Vector2(s.x - 150, s.y - 230), 58, Color(0.08, 0.09, 0.1, 0.38))
		draw_circle(Vector2(s.x - 290, s.y - 330), 40, Color(0.08, 0.09, 0.1, 0.38))


func _ready() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else ""
	var bg := Backdrop.new(); bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var layer := CanvasLayer.new(); layer.layer = 5; add_child(layer)
	kit = UiKit.new(null, true)                # reduce_motion: screenshots without fades
	host = kit.make_host()
	layer.add_child(host)
	await get_tree().process_frame
	await build(str(args.get("case", "licence_locked")))
	for i in 8: await get_tree().process_frame
	var shot := str(args.get("shot", ""))
	if shot != "":
		get_viewport().get_texture().get_image().save_png(shot)
		print("saved ", shot)
		get_tree().quit()


func build(c: String) -> void:
	match c:
		"licence_locked", "licence_confirm":
			var l := Licence.new(kit, host)
			l.set_jobs([F.mechanic(c == "licence_confirm")])
			host.open(l)
			if c == "licence_confirm":
				await get_tree().process_frame
				l._action.pressed.emit()
		"licence_on_duty":
			var l2 := Licence.new(kit, host)
			l2.set_jobs([F.mechanic(true, true, false), F.warehouse()], 1)
			host.open(l2)
		"estate_list", "estate_confirm":
			var e := Estate.new(kit, host)
			e.set_data(1500000, F.listings(), [F.owned()[0]])
			host.open(e)
			if c == "estate_confirm":
				await get_tree().process_frame
				(e._cards.get_child(0).get_meta(&"buy") as Button).pressed.emit()
		"estate_owned", "estate_owned_empty":
			var e2 := Estate.new(kit, host)
			e2.set_data(1500000, F.listings(), F.owned() if c == "estate_owned" else [])
			e2.show_tab(e2.Tab.OWNED)
			host.open(e2)
		"hud_bubble_toast":
			host.show_bubble("اضغط لدخول مكتب العقارات", Vector2(1280 - 290, 720 - 380), &"house")
			host.toast("تم شراء الفيلا بنجاح", &"ok")
