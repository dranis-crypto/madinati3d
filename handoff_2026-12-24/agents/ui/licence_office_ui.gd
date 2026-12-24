extends Control
## Licence office screen (رخصة العمل): requirements list, get licence, go on / off duty.
##
## Displays state only. It never changes game state: it emits requests and waits for the
## game to answer with set_jobs() (success) or fail(msg) (refused). Between the two it is PENDING.
##
##   var scr := LicenceOfficeUI.new(kit, host)
##   scr.set_jobs([{ "id": "mechanic", "title": "ميكانيكي", ... }])
##   host.open(scr)
##
## Job entry (Dictionary), all keys optional except id/title:
##   id: String              job id, echoed in the signals
##   title: String           "ميكانيكي"
##   glyph: StringName|Texture2D   header icon (default &"job")
##   pay: String             free text shown in the status row, e.g. "900 دج / 10 دقائق"
##   fee: int                licence price in DZD (0 = free, no confirm dialog)
##   has_licence: bool
##   on_duty: bool
##   duty_here: bool         false = duty is toggled elsewhere (e.g. hospital lockers); default true
##   duty_hint: String       shown when duty_here is false
##   requirements: Array of { text: String, met: bool, glyph: StringName, detail: String }

const UiKit := preload("ui_kit.gd")

signal licence_requested(job_id: String)
signal duty_requested(job_id: String, on: bool)
signal job_shown(job_id: String)          ## the cycler moved to another job of this office
signal close_requested

enum State { LOCKED, ELIGIBLE, OFF_DUTY, ON_DUTY, PENDING }

const S := {
	"office": "مكتب التوظيف",
	"req": "الشروط",
	"no_req": "لا توجد شروط لهذه الوظيفة",
	"lic_none": "بدون رخصة",
	"lic_ok": "رخصة عمل سارية",
	"duty_on": "في المناوبة",
	"duty_off": "خارج المناوبة",
	"get": "الحصول على الرخصة",
	"get_fee": "الحصول على الرخصة (%s)",
	"start": "بدء المناوبة",
	"stop": "إنهاء المناوبة",
	"wait": "جارٍ المعالجة...",
	"hint_locked": "أكمل الشروط أولاً (%d/%d)",
	"hint_ok": "كل الشروط مستوفاة",
	"hint_off": "ابدأ المناوبة لتتقاضى الراتب",
	"hint_on": "أنت الآن في المناوبة",
	"duty_elsewhere": "تبدأ المناوبة من مكان العمل",
	"confirm_t": "تأكيد",
	"confirm_m": "ستدفع %s للحصول على رخصة العمل: %s.",
	"pay": "ادفع",
	"cancel": "إلغاء",
}

var kit: UiKit
var host: UiKit.Host
var sheet: UiKit.Sheet
var jobs: Array[Dictionary] = []
var index := 0
var pending := false

var _cycler: UiKit.Cycler
var _lic_chip: PanelContainer
var _duty_chip: PanelContainer
var _pay_label: Label
var _req_list: VBoxContainer
var _hint: Label
var _error: Label
var _action: Button


func _init(p_kit: UiKit, p_host: UiKit.Host) -> void:
	kit = p_kit; host = p_host
	name = "LicenceOfficeUI"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet = kit.sheet(S.office, &"job", Vector2(880, 640))
	sheet.close_requested.connect(func() -> void: close_requested.emit())
	add_child(sheet)
	close_requested.connect(func() -> void: host.close(self))

	_cycler = kit.cycler(1)
	_cycler.visible = false
	_cycler.changed.connect(_on_cycle)
	sheet.header_extra.add_child(_cycler)

	var status := kit.hbox(10)
	_lic_chip = kit.chip(S.lic_none, kit.C_BAD)
	_duty_chip = kit.chip(S.duty_off, Color(0.6, 0.6, 0.6))
	status.add_child(_lic_chip); status.add_child(_duty_chip)
	status.add_child(kit.spacer())
	_pay_label = kit.label("", &"DimLabel", HORIZONTAL_ALIGNMENT_RIGHT)
	_pay_label.clip_text = false
	status.add_child(_pay_label)
	sheet.body.add_child(status)

	sheet.body.add_child(kit.label(S.req, &"HeadLabel"))
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_req_list = kit.vbox(6)
	_req_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_req_list)
	sheet.body.add_child(scroll)

	var bar := kit.hbox(16)
	var hints := kit.vbox(0)
	hints.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hints.alignment = BoxContainer.ALIGNMENT_CENTER
	_hint = kit.ellipsis(kit.label("", &"DimLabel"))
	_error = kit.ellipsis(kit.label("", &"SmallLabel"))
	_error.add_theme_color_override(&"font_color", kit.C_BAD)
	_error.visible = false
	hints.add_child(_hint); hints.add_child(_error)
	bar.add_child(hints)
	_action = kit.button(S.get, &"AccentButton", 320)
	_action.pressed.connect(_on_action)
	bar.add_child(_action)                                   # end side = left in RTL
	sheet.body.add_child(bar)


# ------------------------------------------------------------------ data in
func set_jobs(list: Array, idx := -1) -> void:
	jobs.clear()
	for j in list: jobs.append(j as Dictionary)
	index = clampi(idx if idx >= 0 else index, 0, maxi(jobs.size() - 1, 0))
	pending = false
	_error.visible = false
	_cycler.set_count(jobs.size(), index)
	_cycler.visible = jobs.size() > 1
	_refresh()


func set_pending(on: bool) -> void:
	pending = on
	_refresh()


## The game refused the last request: leave PENDING and show why.
func fail(message: String) -> void:
	pending = false
	_error.text = kit.t(message)
	_error.visible = message != ""
	_refresh()


func current() -> Dictionary:
	return jobs[index] if index < jobs.size() else {}


func state() -> State:
	var j := current()
	if pending: return State.PENDING
	if j.get("has_licence", false):
		return State.ON_DUTY if j.get("on_duty", false) else State.OFF_DUTY
	return State.ELIGIBLE if _met_count(j) == _reqs(j).size() else State.LOCKED


# ------------------------------------------------------------------ view
func _reqs(j: Dictionary) -> Array:
	return j.get("requirements", []) as Array


func _met_count(j: Dictionary) -> int:
	var n := 0
	for r: Dictionary in _reqs(j):
		if r.get("met", false): n += 1
	return n


func _refresh() -> void:
	var j := current()
	if j.is_empty(): return
	sheet.set_title(kit.t(S.office) + " - " + kit.t(str(j.get("title", ""))))
	if sheet.title_icon: sheet.title_icon.set_glyph(j.get("glyph", &"job"), kit.C_HEAD)
	_pay_label.text = kit.t(str(j.get("pay", "")))
	var lic: bool = j.get("has_licence", false)
	var duty: bool = j.get("on_duty", false)
	kit.set_chip(_lic_chip, S.lic_ok if lic else S.lic_none, kit.C_GOOD if lic else kit.C_BAD)
	kit.set_chip(_duty_chip, S.duty_on if duty else S.duty_off, kit.C_GOOD if duty else Color(0.6, 0.6, 0.6))
	_duty_chip.visible = lic
	_build_requirements(j)

	var st := state()
	var fee: int = j.get("fee", 0)
	_action.disabled = false
	match st:
		State.LOCKED, State.ELIGIBLE:
			_action.text = kit.t(S.get_fee) % kit.money(fee) if fee > 0 else kit.t(S.get)
			_action.theme_type_variation = &"AccentButton"
			_action.disabled = st == State.LOCKED
			_hint.text = kit.t(S.hint_locked) % [_met_count(j), _reqs(j).size()] if st == State.LOCKED else kit.t(S.hint_ok)
		State.OFF_DUTY:
			_action.text = kit.t(S.start); _action.theme_type_variation = &"Button"
			_hint.text = kit.t(S.hint_off)
		State.ON_DUTY:
			_action.text = kit.t(S.stop); _action.theme_type_variation = &"DangerButton"
			_hint.text = kit.t(S.hint_on)
		State.PENDING:
			_action.text = kit.t(S.wait); _action.disabled = true
	if lic and not j.get("duty_here", true) and st != State.PENDING:
		_action.disabled = true
		_hint.text = kit.t(str(j.get("duty_hint", S.duty_elsewhere)))


func _build_requirements(j: Dictionary) -> void:
	for c in _req_list.get_children(): c.queue_free()
	var reqs := _reqs(j)
	if reqs.is_empty():
		_req_list.add_child(kit.label(S.no_req, &"DimLabel"))
		return
	for r: Dictionary in reqs:
		var met: bool = r.get("met", false)
		var row := kit.list_row(r.get("glyph", &"check"), str(r.get("text", "")), str(r.get("detail", "")),
				kit.C_TEXT if met else kit.C_TEXT_DIM)
		var mark := kit.icon(&"check" if met else &"cross", 30, kit.C_GOOD if met else kit.C_BAD)
		row.trailing.add_child(mark)
		_req_list.add_child(row)


# ------------------------------------------------------------------ actions
func _on_cycle(i: int) -> void:
	index = i
	_error.visible = false
	_refresh()
	job_shown.emit(str(current().get("id", "")))


func _on_action() -> void:
	var j := current()
	var id := str(j.get("id", ""))
	match state():
		State.ELIGIBLE:
			var fee: int = j.get("fee", 0)
			if fee <= 0:
				_request_licence(id)
				return
			var d := host.confirm(S.confirm_t, kit.t(S.confirm_m) % [kit.money(fee), kit.t(str(j.get("title", "")))], S.pay, S.cancel)
			d.closed.connect(func(ok: bool) -> void: if ok: _request_licence(id))
		State.OFF_DUTY:
			set_pending(true); duty_requested.emit(id, true)
		State.ON_DUTY:
			set_pending(true); duty_requested.emit(id, false)


func _request_licence(id: String) -> void:
	set_pending(true)
	licence_requested.emit(id)
