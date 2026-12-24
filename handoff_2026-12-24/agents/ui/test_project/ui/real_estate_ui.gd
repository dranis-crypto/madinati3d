extends Control
## Real estate office screen (مكتب العقارات): property cards + "ممتلكاتي" (my properties).
##
## Displays state only: buy / preview / route are requests; the game answers by calling
## set_data() again (success: the id is now in `owned`) or fail(msg).
##
##   var scr := RealEstateUI.new(kit, host)
##   scr.set_data(money, listings, owned)
##   host.open(scr)
##
## listing: { id: String, kind: "villa"|"mansion"|"flat", title: String, district: String,
##            price: int, area_m2: int, floors: int, garden: bool, photo: Texture2D (optional) }
## owned:   { id: String, kind: String, title: String, district: String, distance_m: float }

const UiKit := preload("ui_kit.gd")

signal buy_requested(id: String)
signal preview_requested(id: String)      ## show this property on the map
signal route_requested(id: String)        ## GPS route to an owned property
signal close_requested

enum Tab { LISTINGS, OWNED }

const S := {
	"office": "مكتب العقارات",
	"tab_list": "العروض",
	"tab_owned": "ممتلكاتي",
	"balance": "الرصيد: %s",
	"all": "الكل",
	"district": "الحي",
	"type": "النوع",
	"buy": "شراء",
	"owned": "مملوك",
	"poor": "رصيد غير كافٍ",
	"buying": "جارٍ الشراء...",
	"empty_list": "لا توجد عروض بهذه المواصفات",
	"empty_owned": "لا تملك أي عقار بعد",
	"empty_owned_sub": "تصفح العروض واختر بيتك الأول",
	"browse": "تصفح العروض",
	"go": "اذهب",
	"confirm_t": "تأكيد الشراء",
	"confirm_m": "شراء %s في %s بسعر %s؟\nسيبقى لك %s.",
	"confirm_ok": "شراء",
	"cancel": "إلغاء",
	"area": "%d م²",
	"floors_1": "طابق واحد",
	"floors_2": "طابقان",
	"floors_n": "%d طوابق",
	"garden": "حديقة",
	"m": "%d م",
	"km": "%.1f كم",
	"villa": "فيلا",
	"mansion": "قصر",
	"flat": "شقة",
}
const KINDS := ["villa", "mansion", "flat"]

var kit: UiKit
var host: UiKit.Host
var sheet: UiKit.Sheet
var money := 0
var listings: Array[Dictionary] = []
var owned: Array[Dictionary] = []
var pending_id := ""
var tab := Tab.LISTINGS

var _tab_list: Button
var _tab_owned: Button
var _page_list: VBoxContainer
var _page_owned: VBoxContainer
var _balance: PanelContainer
var _f_district: UiKit.Cycler
var _f_district_label: Label
var _f_type: UiKit.Cycler
var _f_type_label: Label
var _districts: Array[String] = []
var _cards_scroll: ScrollContainer
var _cards: HBoxContainer
var _empty_list: Label
var _owned_list: VBoxContainer
var _owned_empty: VBoxContainer
var _error: Label
var _group_idx := {}                      # kind -> index shown in that ممتلكاتي row


func _init(p_kit: UiKit, p_host: UiKit.Host) -> void:
	kit = p_kit; host = p_host
	name = "RealEstateUI"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet = kit.sheet(S.office, &"house", Vector2(1180, 600))
	sheet.close_requested.connect(func() -> void: close_requested.emit())
	add_child(sheet)
	close_requested.connect(func() -> void: host.close(self))

	var group := ButtonGroup.new()
	_tab_list = kit.button(S.tab_list, &"TabButton", 170)
	_tab_owned = kit.button(S.tab_owned, &"TabButton", 170)
	for b: Button in [_tab_list, _tab_owned]:
		b.toggle_mode = true; b.button_group = group
		sheet.header_extra.add_child(b)
	_tab_list.button_pressed = true
	_tab_list.pressed.connect(show_tab.bind(Tab.LISTINGS))
	_tab_owned.pressed.connect(show_tab.bind(Tab.OWNED))
	sheet.header_extra.add_child(kit.spacer())

	# ---- listings page
	_page_list = kit.vbox(10)
	_page_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sheet.body.add_child(_page_list)
	var filters := kit.hbox(10)
	_balance = kit.chip("", kit.C_HEAD)
	(_balance.get_meta(&"dot") as UiKit.Icon).set_glyph(&"money", kit.C_HEAD)
	(_balance.get_meta(&"dot") as UiKit.Icon).custom_minimum_size = Vector2(26, 26)
	(_balance.get_meta(&"dot") as UiKit.Icon).side = 26
	filters.add_child(_balance)
	filters.add_child(kit.spacer())
	_f_type_label = _filter_label()
	_f_type = kit.cycler(KINDS.size() + 1)
	_f_type.changed.connect(func(_i: int) -> void: _rebuild_cards())
	filters.add_child(_f_type_label); filters.add_child(_f_type)
	_f_district_label = _filter_label()
	_f_district = kit.cycler(1)
	_f_district.changed.connect(func(_i: int) -> void: _rebuild_cards())
	filters.add_child(_f_district_label); filters.add_child(_f_district)
	_page_list.add_child(filters)

	_cards_scroll = ScrollContainer.new()
	_cards_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_cards_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_cards = kit.hbox(14)
	_cards_scroll.add_child(_cards)
	_page_list.add_child(_cards_scroll)
	_empty_list = kit.label(S.empty_list, &"DimLabel", HORIZONTAL_ALIGNMENT_CENTER)
	_empty_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_empty_list.visible = false
	_page_list.add_child(_empty_list)

	# ---- owned page
	_page_owned = kit.vbox(8)
	_page_owned.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_page_owned.visible = false
	sheet.body.add_child(_page_owned)
	var oscroll := ScrollContainer.new()
	oscroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	oscroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_owned_list = kit.vbox(6)
	_owned_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	oscroll.add_child(_owned_list)
	_page_owned.add_child(oscroll)
	_owned_empty = kit.vbox(12)
	_owned_empty.alignment = BoxContainer.ALIGNMENT_CENTER
	_owned_empty.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var big := kit.icon(&"owned", 72, kit.C_OWNED); big.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_owned_empty.add_child(big)
	_owned_empty.add_child(kit.label(S.empty_owned, &"BigLabel", HORIZONTAL_ALIGNMENT_CENTER))
	_owned_empty.add_child(kit.label(S.empty_owned_sub, &"DimLabel", HORIZONTAL_ALIGNMENT_CENTER))
	var browse := kit.button(S.browse, &"Button", 260)
	browse.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	browse.pressed.connect(func() -> void: show_tab(Tab.LISTINGS))
	_owned_empty.add_child(browse)
	_page_owned.add_child(_owned_empty)

	_error = kit.label("", &"SmallLabel", HORIZONTAL_ALIGNMENT_CENTER)
	_error.add_theme_color_override(&"font_color", kit.C_BAD)
	_error.visible = false
	sheet.body.add_child(_error)


func _filter_label() -> Label:
	var l := kit.label("", &"SmallLabel", HORIZONTAL_ALIGNMENT_RIGHT)
	l.custom_minimum_size = Vector2(150, 0)
	return l


# ------------------------------------------------------------------ data in
func set_data(p_money: int, p_listings: Array, p_owned: Array) -> void:
	money = p_money
	listings.clear(); for l in p_listings: listings.append(l as Dictionary)
	owned.clear(); for o in p_owned: owned.append(o as Dictionary)
	pending_id = ""
	_error.visible = false
	kit.set_chip(_balance, kit.t(S.balance) % kit.money(money), kit.C_HEAD)
	(_balance.get_meta(&"dot") as UiKit.Icon).set_glyph(&"money", kit.C_HEAD)
	var keep := _districts[_f_district.index - 1] if _f_district.index > 0 and _f_district.index <= _districts.size() else ""
	_districts.clear()
	for l in listings:
		var d := str(l.get("district", ""))
		if d != "" and not d in _districts: _districts.append(d)
	_districts.sort()
	_f_district.set_count(_districts.size() + 1, _districts.find(keep) + 1 if keep != "" else 0)
	_tab_owned.text = kit.t(S.tab_owned) + ("  %d" % owned.size() if owned.size() > 0 else "")
	_rebuild_cards()
	_rebuild_owned()


func set_pending(id: String) -> void:
	pending_id = id
	_rebuild_cards()


func fail(message: String) -> void:
	pending_id = ""
	_error.text = kit.t(message)
	_error.visible = message != ""
	_rebuild_cards()


func show_tab(t: Tab) -> void:
	tab = t
	_tab_list.set_pressed_no_signal(t == Tab.LISTINGS)
	_tab_owned.set_pressed_no_signal(t == Tab.OWNED)
	_page_list.visible = t == Tab.LISTINGS
	_page_owned.visible = t == Tab.OWNED


func is_owned(id: String) -> bool:
	for o in owned:
		if str(o.get("id", "")) == id: return true
	return false


func filtered() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var d := _districts[_f_district.index - 1] if _f_district.index > 0 else ""
	var k: String = KINDS[_f_type.index - 1] if _f_type.index > 0 else ""
	for l in listings:
		if d != "" and str(l.get("district", "")) != d: continue
		if k != "" and str(l.get("kind", "")) != k: continue
		out.append(l)
	return out


# ------------------------------------------------------------------ view
func _kind_name(k: String) -> String:
	return kit.t(S[k]) if S.has(k) else k


func _floors(n: int) -> String:
	if n <= 1: return kit.t(S.floors_1)
	if n == 2: return kit.t(S.floors_2)
	return kit.t(S.floors_n) % n


func distance(m: float) -> String:
	return kit.t(S.m) % int(round(m)) if m < 1000.0 else kit.t(S.km) % (m / 1000.0)


func _rebuild_cards() -> void:
	_f_type_label.text = kit.t(S.type) + ": " + (_kind_name(KINDS[_f_type.index - 1]) if _f_type.index > 0 else kit.t(S.all))
	_f_district_label.text = kit.t(S.district) + ": " + (_districts[_f_district.index - 1] if _f_district.index > 0 else kit.t(S.all))
	for c in _cards.get_children(): c.queue_free()
	var list := filtered()
	_empty_list.visible = list.is_empty()
	_cards_scroll.visible = not list.is_empty()
	for l in list: _cards.add_child(_card(l))
	_scroll_to_start.call_deferred()


## Godot's ScrollContainer starts at scroll 0 (the LEFT end) even in RTL, which hides the
## first cards behind the right edge. Jump to the reading start once the layout is known.
func _scroll_to_start() -> void:
	if not is_inside_tree(): return
	await get_tree().process_frame
	if not is_instance_valid(_cards_scroll): return
	var bar := _cards_scroll.get_h_scroll_bar()
	_cards_scroll.scroll_horizontal = int(bar.max_value) if is_layout_rtl() else 0


func _card(l: Dictionary) -> PanelContainer:
	var id := str(l.get("id", ""))
	var p := kit.panel(&"CardPanel", Vector2(290, 0))
	var v := kit.vbox(6)
	p.add_child(v)
	v.add_child(UiKit.Photo.new(l.get("photo", null), StringName(str(l.get("kind", "villa")))))
	var title := str(l.get("title", "")) if l.get("title", "") != "" else _kind_name(str(l.get("kind", "")))
	v.add_child(kit.ellipsis(kit.label(title, &"BigLabel")))
	var loc := kit.hbox(6)
	loc.add_child(kit.icon(&"pin", 20, kit.C_TEXT_DIM))
	var dl := kit.ellipsis(kit.label(str(l.get("district", "")), &"DimLabel"))
	dl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	loc.add_child(dl)
	v.add_child(loc)
	var bits: PackedStringArray = [kit.t(S.area) % int(l.get("area_m2", 0)), _floors(int(l.get("floors", 1)))]
	if l.get("garden", false): bits.append(kit.t(S.garden))
	v.add_child(kit.ellipsis(kit.label(" · ".join(bits), &"SmallLabel")))
	v.add_child(kit.label(kit.money(int(l.get("price", 0))), &"PriceLabel"))
	var row := kit.hbox(8)
	var price: int = l.get("price", 0)
	var buy: Button
	if is_owned(id):
		buy = kit.button(S.owned, &"OwnedButton")
		buy.pressed.connect(func() -> void: show_tab(Tab.OWNED))
	elif pending_id == id:
		buy = kit.button(S.buying, &"AccentButton"); buy.disabled = true
	else:
		var poor := price > money
		buy = kit.button(S.poor if poor else S.buy, &"AccentButton")
		buy.disabled = poor or pending_id != ""
		buy.pressed.connect(_ask_buy.bind(l))
	buy.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(buy)
	var mapb := kit.icon_button(&"pin")
	mapb.pressed.connect(func() -> void: preview_requested.emit(id))
	row.add_child(mapb)
	v.add_child(row)
	p.set_meta(&"id", id); p.set_meta(&"buy", buy); p.set_meta(&"map", mapb)
	return p


func _ask_buy(l: Dictionary) -> void:
	var id := str(l.get("id", ""))
	var price: int = l.get("price", 0)
	var title := str(l.get("title", "")) if l.get("title", "") != "" else _kind_name(str(l.get("kind", "")))
	var msg := kit.t(S.confirm_m) % [UiKit.isolate(kit.t(title)), UiKit.isolate(str(l.get("district", ""))), kit.money(price), kit.money(money - price)]
	var d := host.confirm(S.confirm_t, msg, S.confirm_ok, S.cancel)
	d.closed.connect(func(ok: bool) -> void:
		if ok:
			set_pending(id)
			buy_requested.emit(id))


func _rebuild_owned() -> void:
	for c in _owned_list.get_children(): c.queue_free()
	_owned_empty.visible = owned.is_empty()
	_owned_list.get_parent().visible = not owned.is_empty()
	var groups := {}                                     # kind -> Array[Dictionary], legend style: one row per kind
	for o in owned:
		var k := str(o.get("kind", "villa"))
		if not groups.has(k): groups[k] = []
		(groups[k] as Array).append(o)
	for k: String in groups:
		var items: Array = groups[k]
		var i: int = clampi(_group_idx.get(k, 0), 0, items.size() - 1)
		var row := kit.list_row(&"owned", "", "", kit.C_OWNED)
		var cyc := kit.cycler(items.size(), i)
		cyc.visible = items.size() > 1
		var mapb := kit.icon_button(&"pin")
		var go := kit.button(S.go, &"Button", 120)
		row.trailing.add_child(cyc); row.trailing.add_child(mapb); row.trailing.add_child(go)
		var show := func(n: int) -> void:
			_group_idx[k] = n
			var o: Dictionary = items[n]
			var t := str(o.get("title", "")) if o.get("title", "") != "" else _kind_name(k)
			row.set_texts(kit, t, "%s · %s" % [UiKit.isolate(str(o.get("district", ""))), distance(float(o.get("distance_m", 0.0)))])
		show.call(i)
		cyc.changed.connect(show)
		mapb.pressed.connect(func() -> void: preview_requested.emit(str(items[cyc.index].get("id", ""))))
		go.pressed.connect(func() -> void: route_requested.emit(str(items[cyc.index].get("id", ""))))
		_owned_list.add_child(row)
