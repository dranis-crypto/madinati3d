# Madinati3D UI kit (Control-based, Arabic RTL, touch)

A self-contained UI module for `main.gd`. It uses plain `Control` nodes, builds its theme in code, emits signals for every action, and keeps no global state (you pass in one kit object and one host). Tested with **Godot 4.8 stable** on the Mobile renderer (Vulkan), with 62 headless checks passing.

| File | What it is |
|---|---|
| `ui_kit.gd` | Theme and palette, factories, widgets: `Host`, `Sheet` (modal window), `Dialog`, `Bubble` (prompt), toasts, `Cycler` (`< n/N >`), `ListRow`, `Icon` (drawn glyphs), `Photo` (photo or placeholder) |
| `licence_office_ui.gd` | Licence office: requirements list, get licence (fee confirm), start / end duty, several jobs per office via the cycler |
| `real_estate_ui.gd` | Real estate office: property cards (photo, price, district, buy, map pin), type/district filters, **ممتلكاتي** tab |
| `integration/main_gd_ui_kit.patch` | The exact `main.gd` changes (unified diff, `patch -p1`) |
| `integration/main_patched.gd` | Today's `main.gd` with the patch applied (parses in Godot 4.8 with `--check-only`) |
| `screenshots/*.png` | Renders from the test project (1280x720, Mobile renderer) |
| `test_project/` | Standalone test project: `run.sh` (copies the 3 scripts in, runs the tests, renders the screenshots) |

The UX designer's flows and mockups (`/home/claude/agents/ux/`) did not exist yet. Until they arrive, everything visual below is a **default** taken from the game itself: the Hud colours, the map legend's cycler and panel radius, and the `#E0A21B` owned-property gold from CITY_PLAN 2.3. See "Open questions".

---

## 1. Integration into main.gd

Copy the three scripts to `res://ui/` (the screens find `ui_kit.gd` by relative `preload`, so any folder works as long as the three stay together). The font path `res://fonts/IBMPlexSansArabic-Bold.ttf` is already in the game.

Then apply `integration/main_gd_ui_kit.patch` (`cd game && patch -p1 < .../main_gd_ui_kit.patch`; `--dry-run` passes against the current file), or add these lines by hand:

**a) After `var credits_label: Label = null` (line 243):**
```gdscript
# ---- UI kit (res://ui/): Control-based screens, dialogs, toasts, prompt bubble
const UiKit := preload("res://ui/ui_kit.gd")
const LicenceOfficeUI := preload("res://ui/licence_office_ui.gd")
const RealEstateUI := preload("res://ui/real_estate_ui.gd")
var kit: UiKit = null
var ui_host: UiKit.Host = null
```

**b) At the end of `make_ui()`, after the `cr.set_anchors_preset(...)` line (1429):**
```gdscript
	kit = UiKit.new()                                   # loads res://fonts/IBMPlexSansArabic-Bold.ttf
	var kit_layer := CanvasLayer.new(); kit_layer.layer = 5; add_child(kit_layer)     # above the Hud layer (1)
	ui_host = kit.make_host(); kit_layer.add_child(ui_host)
	ui_host.modal_changed.connect(func(is_open: bool) -> void:     # drop held sticks / buttons when a screen opens
		if is_open: joy_id = -1; joy_vec = Vector2.ZERO; look_id = -1; sprint = false; auto_run = false; car_held.clear())
	get_tree().set_quit_on_go_back(false)               # Android back closes the top screen instead of quitting
```

**c) First line of `_input(e)` (line 1431):**
```gdscript
	if ui_host and ui_host.captures(e): return          # touches on an open screen / dialog / bubble belong to the UI
```
This line is required. `_input()` runs **before** the GUI, so without it the joystick, camera look and Hud buttons would react to taps that land on an open screen.

**d) Opening screens.** The patch also appends `open_licence_office()` / `open_real_estate()` with the signals wired and `TODO` data. The game has no money or licence state yet, and `jobs.gd` from the jobs draft is the natural owner. Typical use near an office door, in `_process`:
```gdscript
	if near_office: ui_host.show_bubble("اضغط لدخول مكتب العقارات", cam.unproject_position(door_pos + Vector3.UP * 2.2), &"house")
	else: ui_host.hide_bubble()
# once, in make_ui():  ui_host.bubble_pressed.connect(open_real_estate)
```

`set_quit_on_go_back(false)` is a game-wide choice: Android back will no longer quit the game anywhere. If you want back to quit while no screen is open, keep the default and drop that line. The host already closes the top dialog or screen on `NOTIFICATION_WM_GO_BACK_REQUEST`, but with quit enabled the app would also quit.

---

## 2. API

### Kit (`UiKit.new(font: Font = null, reduce_motion := false)`)
| Member | Notes |
|---|---|
| `theme: Theme` | Built in code; `Host` applies it to everything under it |
| `reduce_motion: bool` | `true`: no fades (motion preference). Wire it to a settings toggle |
| `signal ui_sound(event: StringName)` | `tap`, `open`, `close`, `confirm`, `error`, `toast`. Connect it to the audio event system; the kit never plays sounds itself |
| `t(s) -> String` | `TranslationServer.translate`. **All** kit text goes through it; the Arabic strings are the keys |
| `money(n) -> "1,250,000 دج"`, `UiKit.group_digits(n)` | |
| `UiKit.isolate(s)` | Wraps a name of unknown direction in FSI…PDI before mixing it into Arabic text (see §4) |
| `label(text, variant, align, wrap)`, `ltr_label(...)`, `ellipsis(label)` | Variants: `TitleLabel` `HeadLabel` `BigLabel` `SmallLabel` `DimLabel` `PriceLabel` |
| `button(text, variant, min_w)` / `icon_button(glyph, variant, side)` | Always >= 64x64. Variants: `Button` (teal) `AccentButton` (purple) `DangerButton` (red) `GhostButton` `OwnedButton` (gold) `TabButton` (toggle) |
| `panel(variant, min)` | `CardPanel` `RowPanel` `ChipPanel` `ToastPanel` `BubblePanel`, or the default window panel |
| `chip(text, dot)` / `set_chip(...)` | Status pill |
| `cycler(count, index) -> Cycler` | `signal changed(index)`, `set_count(n, i)`, `step(±1)`, wraps, disabled at count <= 1 |
| `list_row(glyph, text, sub, color) -> ListRow` | `.trailing` HBox for a cycler, buttons or a status icon; `set_texts()` |
| `icon(glyph, side, color) -> Icon` | Glyph names or a `Texture2D`: `licence check cross close house owned money person clock pin route car job lock star tools next prev dot` |
| `UiKit.Photo.new(texture, kind)` | `texture` drawn "cover"; null draws a placeholder for `villa` / `mansion` / `flat` |
| `sheet(title, glyph, min_size) -> Sheet` | Dimmer + rounded window: `.body`, `.header_extra`, `.close_btn`, `signal close_requested` |
| `make_host() -> Host` | |

### Host (one, on its own CanvasLayer)
`open(screen)`, `close(screen)` (keeps the screen alive so it can be reopened), `close_all()`, `top_screen()`, `confirm(title, msg, yes, no, variant) -> Dialog` (`signal closed(confirmed)`), `alert(title, msg)`, `toast(text, &"info"|&"ok"|&"error")` (queued, 2.6 s, never takes touches), `show_bubble(text, anchor, glyph)` / `hide_bubble()` (`signal bubble_pressed`), `is_blocking()`, `captures(event)`, `back()`, `signal modal_changed(is_open)`.

### LicenceOfficeUI (`.new(kit, host)`)
- In: `set_jobs(list, index := -1)`. Each entry has `id, title, glyph, pay, fee, has_licence, on_duty, duty_here, duty_hint, requirements[{text, met, glyph, detail}]` (documented at the top of the file). Also `set_pending(bool)` and `fail(message)`.
- Out: `licence_requested(job_id)`, `duty_requested(job_id, on)`, `job_shown(job_id)`, `close_requested`.
- States: `LOCKED` (button disabled, "أكمل الشروط أولاً (2/4)") → `ELIGIBLE` (if `fee > 0`, a confirm dialog comes first) → **PENDING** → game calls `set_jobs()` (`OFF_DUTY` "بدء المناوبة" / `ON_DUTY` "إنهاء المناوبة", red) or `fail(msg)` (back to the previous state with a red message). With `duty_here: false` the duty button is disabled and `duty_hint` is shown.

### RealEstateUI (`.new(kit, host)`)
- In: `set_data(money, listings, owned)`. listing = `{id, kind, title, district, price, area_m2, floors, garden, photo?}`, owned = `{id, kind, title, district, distance_m}`. Also `set_pending(id)`, `fail(message)`, `show_tab(Tab.LISTINGS|Tab.OWNED)`.
- Out: `buy_requested(id)` (after the confirm dialog), `preview_requested(id)` (map pin), `route_requested(id)` ("اذهب"), `close_requested`.
- Card button states: **شراء** / **رصيد غير كافٍ** (disabled) / **جارٍ الشراء...** (all buy buttons locked while one purchase is pending) / **مملوك** (gold, opens ممتلكاتي). There is an empty state for a filter with no results. ممتلكاتي groups properties by type, legend style: one row per type with a `< n/N >` cycler, plus map-pin and "اذهب" buttons that act on the property shown. It has an empty state with a "تصفح العروض" button.
- Cards are rebuilt on every `set_data` and filter change. Fine for dozens of listings; for hundreds, pass a curated "for sale" subset (all 1,163 homes at once would be slow to build).

---

## 3. Screenshots (`screenshots/`, regenerate with `test_project/run.sh shots`)

| | |
|---|---|
| `licence_locked.png`: requirements 2/4, button disabled | `licence_confirm.png`: all met, fee confirm dialog |
| `licence_on_duty.png`: 2 jobs (cycler 2/2), licence and duty chips green, red end-duty button | `estate_list.png`: cards from right to left, balance, type/district cyclers, buy / no funds / owned |
| `estate_confirm.png`: buy confirm with remaining balance | `estate_owned.png`: ممتلكاتي, 2 villas in one row with a cycler |
| `estate_owned_empty.png`: empty state | `hud_bubble_toast.png`: prompt bubble over the action button, success toast |

---

## 4. RTL notes (problems found in the renders, fixed and now covered by tests)
- **Alignment.** `Host.layout_direction = RTL` and every kit label inherits it, so `HORIZONTAL_ALIGNMENT_LEFT` means "start" (right edge). HBoxes lay out right to left: title on the right, close button on the far left, primary action at the end (left), dialog confirm on the left.
- **ScrollContainer** starts at scroll 0 (the left end) even in RTL, which hid the first card. `real_estate_ui.gd` jumps to the reading start after layout.
- **Paragraph direction.** Labels use `TEXT_DIRECTION_INHERITED`, not `AUTO`; `AUTO` turned "MAYFAIR · 1.2 كم" into an LTR paragraph. Latin names mixed into Arabic go through `UiKit.isolate()`, because bidi rule W7 otherwise glues the number to the Latin word.
- **Number labels** (`3/7`) are forced LTR. Cycler: "previous" is on the right and points right, so the row reads `< n/N >`.
- **Ellipsis.** A trimming Label has a minimum width of 0 and disappeared inside chips. Only labels that expand get `kit.ellipsis()`.

## 5. Testing
`test_project/run.sh` (`test`, `shots` or `all`). `tests/test_ui.gd` taps through the real viewport (`push_input`, emulated to touch as in the game) and checks: every visible button >= 64x64 in both screens and the dialog, RTL placement, all state transitions and signals above, cancel paths, filters and the empty state, pending lockout, `captures()` (modal / bubble / toast), `modal_changed`, the back button, and toast queueing. Note: the headless root window is 64x64, so the test sets `root.size = 1280x720`. Without that every tap misses.

## 6. Open questions for UX / lead
1. **Visual defaults to confirm with ux-designer / art-director:** fade 0.14 s, toast 2.6 s at top centre, window sizes (880x640 and 1180x600), button colours (purple = pay/buy, teal = neutral, red = close / end duty), primary action on the left.
2. **Duty location:** jobs/DESIGN.md puts the duty toggle at the hospital lockers, not the office. The screen supports both (`duty_here`); which applies per job?
3. **Licence fee:** is there one, and is a confirm dialog wanted when it is free? (Currently: confirm only when `fee > 0`.)
4. **Toasts twice:** `jobs/draft/jobs_hud.gd` draws its own toasts in the Hud. Pick one; `ui_host.toast()` is ready if this kit is used.
5. **Strings:** all text uses Arabic source strings as translation keys via `TranslationServer`. If the project moves to ID keys (`LICENCE_GET`), only the `S` tables change.
6. **Gamepad:** not done (the brief says touch only). Buttons keep their focus style, but no focus neighbours or initial focus are set.
