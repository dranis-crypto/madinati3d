extends SceneTree
## Headless functional tests:  godot --headless -s res://tests/test_ui.gd
## Taps go through the real viewport (push_input), so hit-testing and layout are exercised.

const UiKit := preload("res://ui/ui_kit.gd")
const Licence := preload("res://ui/licence_office_ui.gd")
const Estate := preload("res://ui/real_estate_ui.gd")
const F := preload("res://tests/fixtures.gd")

var kit: UiKit
var host: UiKit.Host
var fails := 0
var checks := 0
var got: Array = []                 # signals received: [name, args...]


func _initialize() -> void:
	_run.call_deferred()


func ok(cond: bool, what: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		print("FAIL: ", what)


func frames(n := 3) -> void:
	for i in n: await process_frame


func tap(c: Control) -> void:
	await frames(2)                          # let containers lay out first (rects are stale right after a rebuild)
	var p := c.get_global_rect().get_center()
	for pressed in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT; e.pressed = pressed
		e.position = p; e.global_position = p
		root.push_input(e)
		await process_frame
	await frames(2)


func touch(p: Vector2) -> InputEventScreenTouch:
	var e := InputEventScreenTouch.new(); e.pressed = true; e.position = p
	return e


func check_touch_targets(where: Node, label: String) -> void:
	var small := []
	for b in where.find_children("*", "BaseButton", true, false):
		var bb := b as BaseButton
		if bb.is_visible_in_tree() and (bb.size.x < UiKit.MIN_TOUCH - 0.5 or bb.size.y < UiKit.MIN_TOUCH - 0.5):
			small.append("%s %s" % [bb.text, bb.size])
	ok(small.is_empty(), "%s: buttons under 64 px: %s" % [label, small])


func _run() -> void:
	root.size = Vector2i(1280, 720)          # the headless window is 64x64: taps would all miss
	kit = UiKit.new(null, true)
	host = kit.make_host()
	var layer := CanvasLayer.new(); root.add_child(layer)
	layer.add_child(host)
	var modal_log: Array[bool] = []
	host.modal_changed.connect(func(m: bool) -> void: modal_log.append(m))
	await frames()

	# ---------------- kit basics
	ok(UiKit.group_digits(1250000) == "1,250,000", "group_digits")
	ok(UiKit.group_digits(-500) == "-500", "group_digits negative")
	ok(kit.money(450000) == "450,000 دج", "money format")
	ok(not host.is_blocking(), "host idle not blocking")
	ok(not host.captures(touch(Vector2(600, 300))), "idle host captures nothing")

	# ---------------- licence office: LOCKED
	var lic := Licence.new(kit, host)
	for s in ["licence_requested", "duty_requested", "job_shown"]:
		lic.connect(s, func(a: String, b: Variant = null) -> void: got.append([s, a, b]))
	lic.set_jobs([F.mechanic(false)])
	host.open(lic)
	await frames()
	ok(host.is_blocking() and modal_log == [true], "open screen -> modal_changed(true)")
	ok(host.captures(touch(Vector2(100, 650))), "modal captures touches everywhere")
	ok(lic.state() == Licence.State.LOCKED, "locked state")
	ok(lic._action.disabled, "locked: action disabled")
	check_touch_targets(lic, "licence")
	# RTL: close button on the left half, title text block on the right
	var fr := lic.sheet.frame.get_global_rect()
	ok(lic.sheet.close_btn.get_global_rect().get_center().x < fr.get_center().x, "RTL: close button on the left")
	ok(lic.sheet.title_label.get_global_rect().end.x > fr.get_center().x + 200, "RTL: title on the right")
	ok(lic._action.get_global_rect().get_center().x < fr.get_center().x, "RTL: primary action at the end (left)")
	await tap(lic._action)
	ok(got.is_empty(), "locked: tap emits nothing")

	# ---------------- ELIGIBLE with fee -> confirm dialog -> cancel / confirm
	lic.set_jobs([F.mechanic(true)])
	ok(lic.state() == Licence.State.ELIGIBLE and not lic._action.disabled, "eligible state")
	await tap(lic._action)
	var dlg := host.dialogs.get_child(0) as UiKit.Dialog
	ok(dlg != null, "fee -> confirm dialog")
	if dlg:
		check_touch_targets(dlg, "dialog")
		ok(dlg.confirm_btn.get_global_rect().position.x < dlg.cancel_btn.get_global_rect().position.x, "RTL: dialog confirm on the left")
		await tap(dlg.cancel_btn)
	ok(got.is_empty() and lic.state() == Licence.State.ELIGIBLE, "cancel -> no request")
	await tap(lic._action)
	dlg = host.dialogs.get_child(-1) as UiKit.Dialog
	if dlg: await tap(dlg.confirm_btn)
	ok(got.size() == 1 and got[0][0] == "licence_requested" and got[0][1] == "mechanic", "confirm -> licence_requested(mechanic) %s" % [got])
	ok(lic.state() == Licence.State.PENDING and lic._action.disabled, "pending after request")
	got.clear()

	# refused
	lic.fail("رصيدك غير كافٍ")
	ok(lic.state() == Licence.State.ELIGIBLE and lic._error.visible, "fail -> back to eligible + error")

	# ---------------- licensed: duty on / off
	lic.set_jobs([F.mechanic(true, true, false)])
	ok(lic.state() == Licence.State.OFF_DUTY, "off duty state")
	await tap(lic._action)
	ok(got.size() == 1 and got[0] == ["duty_requested", "mechanic", true], "start duty -> duty_requested(true) %s" % [got])
	got.clear()
	lic.set_jobs([F.mechanic(true, true, true)])
	ok(lic.state() == Licence.State.ON_DUTY and lic._action.text == "إنهاء المناوبة", "on duty state")
	await tap(lic._action)
	ok(got.size() == 1 and got[0] == ["duty_requested", "mechanic", false], "end duty -> duty_requested(false)")
	got.clear()
	var elsewhere := F.mechanic(true, true, false); elsewhere["duty_here"] = false
	lic.set_jobs([elsewhere])
	ok(lic._action.disabled, "duty_here=false disables duty button")

	# ---------------- multi-job cycler
	lic.set_jobs([F.mechanic(true), F.warehouse()], 0)
	ok(lic._cycler.visible, "cycler visible with 2 jobs")
	await tap(lic._cycler.next_btn)
	ok(lic.index == 1 and got.size() == 1 and got[0][0] == "job_shown" and got[0][1] == "warehouse", "cycler next -> job_shown(warehouse) idx=%d %s" % [lic.index, got])
	await tap(lic._cycler.next_btn)
	ok(lic.index == 0, "cycler wraps")
	got.clear()

	# ---------------- back / close
	ok(host.back(), "back closes screen (dialogs=%d screens=%d)" % [host.dialogs.get_child_count(), host.screens.get_child_count()])
	await frames()
	ok(not host.is_blocking() and modal_log == [true, false], "closed -> modal_changed(false) %s" % [modal_log])

	# ---------------- real estate
	var est := Estate.new(kit, host)
	for s in ["buy_requested", "preview_requested", "route_requested"]:
		est.connect(s, func(a: String) -> void: got.append([s, a]))
	est.set_data(1500000, F.listings(), [F.owned()[0]])
	host.open(est)
	await frames(5)
	check_touch_targets(est, "estate list")
	ok(est._cards.get_child_count() == 5, "5 cards")
	var first := est._cards.get_child(0) as Control
	var vis := est._cards_scroll.get_global_rect()
	ok(vis.encloses(first.get_global_rect().grow(-2)), "RTL: first card fully visible at the start")
	ok(first.get_global_rect().get_center().x > vis.get_center().x, "RTL: first card on the right")
	var card_of := func(id: String) -> Control:
		for c in est._cards.get_children(): if c.get_meta(&"id") == id: return c
		return null
	var mansion: Control = card_of.call("h103")
	ok((mansion.get_meta(&"buy") as Button).disabled, "too expensive -> disabled")
	ok((card_of.call("h104").get_meta(&"buy") as Button).text == "مملوك", "owned card shows مملوك")
	# filters
	await tap(est._f_type.next_btn)              # villa
	ok(est.filtered().size() == 2, "type filter villa -> 2")
	est._f_type.set_count(4, 0); est._rebuild_cards()
	await tap(est._f_district.next_btn)          # first district alphabetically: BROOKLYN
	ok(est.filtered().size() == 2, "district filter BROOKLYN -> 2")
	await tap(est._f_type.prev_btn)              # flat (wraps to last)
	ok(est.filtered().size() == 1, "BROOKLYN + flat -> 1")
	await tap(est._f_type.prev_btn)              # mansion: none in BROOKLYN
	ok(est._empty_list.visible and not est._cards_scroll.visible, "empty filter state")
	est._f_type.set_count(4, 0); est._f_district.set_count(est._districts.size() + 1, 0); est._rebuild_cards()
	await frames(3)
	# buy flow
	var villa: Control = card_of.call("h101")
	await tap(villa.get_meta(&"map"))
	ok(got.size() == 1 and got[0] == ["preview_requested", "h101"], "map pin -> preview_requested")
	got.clear()
	await tap(villa.get_meta(&"buy"))
	var d2 := host.dialogs.get_child(-1) as UiKit.Dialog
	ok(d2 != null and host.is_blocking(), "buy -> confirm dialog")
	if d2: await tap(d2.confirm_btn)
	ok(got.size() == 1 and got[0] == ["buy_requested", "h101"], "confirm -> buy_requested(h101) %s" % [got])
	ok(est.pending_id == "h101", "pending buy")
	var any_enabled := false
	for c in est._cards.get_children():
		var b := c.get_meta(&"buy") as Button
		if not b.disabled and b.text == "شراء": any_enabled = true
	ok(not any_enabled, "all buy buttons disabled while pending")
	got.clear()
	est.set_data(250000, F.listings(), [F.owned()[0], {"id": "h101", "kind": "villa", "district": "BROOKLYN", "distance_m": 15.0}])
	await frames(3)
	ok((card_of.call("h101").get_meta(&"buy") as Button).text == "مملوك", "bought -> مملوك")
	# owned tab
	await tap(est._tab_owned)
	ok(est.tab == Estate.Tab.OWNED and est._page_owned.visible, "owned tab")
	await frames(2)
	check_touch_targets(est, "estate owned")
	var row := est._owned_list.get_child(0) as UiKit.ListRow
	ok(row != null and est._owned_list.get_child_count() == 1, "2 villas grouped into 1 row")
	if row:
		var go := row.trailing.get_child(2) as Button
		await tap(go)
		ok(got.size() == 1 and got[0][0] == "route_requested", "go -> route_requested %s" % [got])
		var cyc := row.trailing.get_child(0) as UiKit.Cycler
		await tap(cyc.next_btn)
		got.clear()
		await tap(go)
		ok(got.size() == 1 and got[0][1] != "h104", "cycler moves the go target %s" % [got])
	got.clear()
	est.set_data(250000, F.listings(), [])
	ok(est._owned_empty.visible, "owned empty state")
	host.close(est)
	await frames()

	# ---------------- bubble + toast
	var bp := [0]
	host.bubble_pressed.connect(func() -> void: bp[0] += 1)
	host.show_bubble("اضغط لدخول مكتب العقارات", Vector2(990, 340), &"house")
	await frames(3)
	var br := host.bubble.get_global_rect()
	ok(br.end.y <= 340.0 and br.has_point(Vector2(990, br.get_center().y)), "bubble sits above its anchor")
	ok(host.captures(touch(br.get_center())), "bubble captures its own touch")
	ok(not host.captures(touch(Vector2(200, 500))), "bubble does not capture elsewhere")
	await tap(host.bubble)
	ok(bp[0] == 1, "bubble_pressed")
	host.open(est)
	ok(not host.bubble.visible, "opening a screen hides the bubble")
	host.close(est)
	host.toast("أول", &"ok"); host.toast("ثاني", &"error")
	await frames(2)
	ok(host.toast_visible() == "أول", "toast queue: first shown")
	await create_timer(UiKit.T_TOAST + 0.3).timeout
	await frames(2)
	ok(host.toast_visible() == "ثاني", "toast queue: second after first")
	ok(not host.captures(touch(Vector2(640, 40))), "toasts never capture touches")

	lic.free(); est.free()                   # closed screens are kept alive by design: free them here
	print("%d checks, %d failed" % [checks, fails])
	quit(1 if fails > 0 else 0)
