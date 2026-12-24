# Madinati3D: jobs core + EMS job (مسعف)

Godot 4.8, typed GDScript, Android. Standalone modules for the lead to integrate into `main.gd`.
Status (v2, 2026-12-23): **176/176 headless tests PASS on Godot 4.8-stable.** `integration/main_patched_v2.gd` (current main.gd with CharacterRig + UI kit + jobs) passes `--check-only` in a scratch project. It has **not** been run inside the real game.

> **v2 integration: use section 4b.** The old `main_gd_jobs.patch` / `main_patched.gd` / `main_with_ui_kit.gd` were made against the pre-CharacterRig main.gd and are superseded.

---

## ملخص للمالك (بالعربية)

**ما الذي صُنع؟** نظام الوظائف الأساسي، وأول وظيفة كاملة: **المسعف**.

- **رخصة العمل:** يذهب اللاعب إلى **مكتب الاستقبال** في المستشفى ويحصل على الرخصة (مجاناً حالياً). يصبح عندها **مسعف متدرب**. لا يمكن الانضمام إلى فصيلين في الوقت نفسه (المستشفى والشرطة مثلاً)، أما الوظائف العادية فيمكن جمعها.
- **الرتب:** 11 رتبة للمستشفى، من **مسعف متدرب** إلى **مدير المستشفى**. تُقرأ من ملف الفصائل `factions.json`، ولا يوجد عدد ثابت في الكود. إذا تغيّر عدد الرتب أو ترتيبها لا يتغير الكود. الخبرة ترقّي اللاعب تلقائياً حتى **طبيب مختص**. الرتب الأعلى (رئيس مصلحة، رئيس الأطباء، المدير) **بالتعيين فقط**.
- **المناوبة والراتب:** تبدأ المناوبة وتنتهي في **غرفة الملابس**. كل 10 دقائق من المناوبة الفعلية يحصل اللاعب على راتب رتبته. إذا وقف 3 دقائق بلا حركة يتوقف العدّاد (منع الاستغلال). إنهاء المناوبة يُسقط الجزء غير المكتمل. **الأرقام مؤقتة** حتى يصدر ملف الاقتصاد `economy.json`، وعندها تُستبدل تلقائياً.
- **الصلاحيات:** يحل هذا محل `is_staff()` القديمة التي كانت تفتح كل شيء للجميع. الآن:
  - المصعد إلى الطابق 1 والكراج: للطاقم فقط.
  - أبواب غرف العلاج: من مسعف متدرب.
  - المخبر والقاعة: من ممرض.
  - غرف العمليات والمكاتب: من طبيب عام.
  - مكتب المدير: من رئيس الأطباء.
  - دخول الكراج بسيارة: من مسعف.
  - الأبواب المقفلة صلبة (لا يمكن عبورها).
- **وظيفة المسعف (من رتبة مسعف):**
  1. تبدأ المناوبة، ثم تستلم **سيارة الإسعاف** من الوحدة الطبية المتنقلة في الكراج.
  2. يصلك **نداء**: «نداء: حادث سير · 420 م». تقبله أو ترفضه (30 ثانية للرد).
  3. تقود إلى المكان. يظهر **مصاب ملقى على الأرض** (شكل مؤقت) وفوقه عمود ضوء أحمر يُرى من بعيد.
  4. تنزل وتضغط «إسعاف المصاب»: أزرار خطوات العلاج، تضغط مطوّلاً على الخطوة الصحيحة بالترتيب. كل خطأ يُنقص المكافأة 20%.
  5. «نقل المصاب إلى السيارة»، ثم تقود إلى **باب الاستعجالات** وتتوقف وتضغط «تسليم المريض».
  6. تحصل على **مال + خبرة**، ومكافأة سرعة تصل إلى +50%. المهلة 7 دقائق: إذا انتهت قبل نقل المصاب يفشل النداء، وإذا انتهت أثناء النقل تحصل على نصف المبلغ.
- **الحفظ:** محلي على الهاتف الآن. صُمم ليُستبدل بالخادم (Nakama) لاحقاً بسطر واحد. **لا يُحفظ أبداً** أي كلمة سر أو رمز دخول أو بريد إلكتروني، والكود يحذفها تلقائياً إن وُجدت.
- **الواجهة:** تستعمل شاشة «مكتب التوظيف» ورسائل التنبيه من مجموعة الواجهة الجديدة (UI kit)، أي نظام رسائل واحد.

**قرارات تحتاج موافقتك:** القائمة في القسم 6 أدناه. أهمها:
1. ~~المتدرب لا يستطيع قيادة الإسعاف~~ **تم (قرار المالك):** المتدرب في المناوبة يقود الإسعاف ويدخل بها الكراج. سيارته الخاصة لا تدخل الكراج إلا من رتبة مسعف.
2. لا يوجد زر **استقالة** في شاشة مكتب التوظيف الجديدة.
3. الزي الرسمي لا يظهر بعد: النماذج الحالية تجمع الجلد والملابس في مادة واحدة، فنحتاج نماذج بزي جاهز.

---

## 1. Files

| Path | What |
|---|---|
| `jobs/job_system.gd` | Pure logic: job definitions loaded from data, licence per player, duty, ranks/XP, pay ticks with AFK pause, vehicle and uniform permissions, staff access (`is_staff` / `can_lift` / `door_allowed` / `garage_ok`). Multi-player keyed by `pid`. |
| `jobs/save_store.gd` | `SaveStore` facade + `Backend` interface. `LocalJsonBackend` (user://saves, atomic write + `.bak`), `OnlineBackendStub` (Nakama mapping documented). Secret-key filter, migration of old saves. |
| `jobs/ems_job.gd` | EMS street calls: explicit state machine, ambulance checkout, call offers, treatment steps, loading, ER delivery, rewards. Pure logic. |
| `jobs/jobs_bridge.gd` | The only file that touches `main.gd`: per-frame context, ambulance spawn and `main.car` swap, downed-NPC placeholder + beacon, access helpers, save on pause, UI kit hooks. |
| `jobs/jobs_hud.gd` | Draws into the existing `Hud`: job chip, money, call card (accept/decline), treatment hold-buttons, context button in the `enter` slot, map markers. Toasts go to the UI kit when present. |
| `jobs/data/jobs_config.json` | Jobs, ranks (fallback copy), salaries (**placeholder**), xp (**placeholder**), perms by rank **id**, door/lift/garage access tables, job points. |
| `jobs/data/ems_config.json` | EMS numbers: timers, radii, ER point, MMU point, cases, steps, rewards (**placeholder**), 7 incident points on real Midtown roads. |
| `jobs/data/factions.json` | Snapshot of `/home/claude/agents/world/factions.json` (final). Rank ids, titles, order, `appointed`, `legacy_level`, `perms`. |
| `integration/main_gd_jobs.patch` | Unified diff, **to apply after** `agents/ui/integration/main_gd_ui_kit.patch`. |
| `integration/main_with_ui_kit.gd` / `main_patched.gd` | Before/after of that patch (for review). |
| `test_project/` | Headless test project. `run_tests.sh` → `test_output.log`. `ui/` and `fonts/` are copies of the UI kit, used only by the tests and the compile check. |

## 2. Design summary

### Data flow
```
jobs_config.json ─┐
factions.json ────┼─► JobSystem.merge_external() ─► JobSystem ◄──── SaveStore (LocalJsonBackend now, Nakama later)
economy.json? ────┘                                  ▲   │ signals
ems_config.json ─────────────────────────────► EmsJob ┘   ▼
                                         JobsBridge (Node, child of main) ──► JobsHud (draws in Hud) / UI kit toasts + licence screen
                                              ▲ reads main.player / main.car / main.in_car every frame
```
- **Rank references are ids** (`"paramedic"`, or `"@top"`), never indices. The number of ranks comes from `factions.json`. Its `perms` field (the perms each rank first unlocks) builds the permission table. Perms not listed there (`staff`, `hire`, `promote`, `fire`) keep the `jobs_config.json` value. If a perm points to an unknown rank id it is **denied** and reported by `validate_config()`.
- **Saves store `rank_id`.** Old saves with 0–5 levels (DESIGN draft, `"job_id": "hospital"`) are converted via each rank's `legacy_level`. An unknown rank id falls back to the lowest rank.
- **Licence = employment.** Faction jobs are `exclusive` (one faction at a time). The career (rank/xp/stats) is kept after quitting, so re-applying restores it.
- **Duty:** toggled only at the job's duty point (lockers). Sessions always start off duty (duty is never saved). One shift at a time.
- **Pay:** salary of the current rank every `pay_interval_s` (600) of active duty. The timer pauses after `afk_limit_s` (180) without moving `afk_move_eps_m` or doing a task. Ending a shift drops the partial period. `dt` is clamped (`max_tick_s`), so resuming from background pays nothing extra.
- **Access perms** (doors, lift, garage) need only the licence. **Duty perms** (`ambulance`) also need on-duty.
- **Online later:** `JobSystem.local_authority = false` makes every mutator emit `intent(pid, action, args)` instead of changing state. `load_player(pid, server_dict)` applies server snapshots. `SaveStore` with an authoritative backend sets this automatically.

### EMS state machine (`ems_job.gd`, `TRANSITIONS`)
```
NONE ─offer─► OFFERED ─accept─► EN_ROUTE ─treat─► TREATING ─all steps─► STABLE ─load─► TRANSPORT ─deliver─► NONE (+pay +xp)
                 │ decline/expire     │ timeout         │ cancel → EN_ROUTE    │ timeout        │ timeout → late flag (½ pay)
                 └───────► NONE ◄─────┴──── off duty / ambulance returned or lost / demoted ───┘
```
Illegal transitions are refused with `push_error`.

Preconditions:
- **Take the ambulance:** at the MMU point, horizontal radius + vertical tolerance (so not from the floor above), on duty, rank ≥ `paramedic`.
- **Treat:** on foot, within 3 m of the patient.
- **Load:** patient stable, player and ambulance within 9 m.
- **Deliver:** ambulance within 12 m of the ER doorway (57, 9.45, −132.15), speed ≤ 2 m/s.

Reward:
- `pay × max(0.2, 1 − 0.2·wrong) × (1 + 0.5·time_left/time_total)`.
- Late delivery: `× 0.5`, no bonus.
- XP is not reduced by wrong steps.

All of these numbers are in `ems_config.json`.

### Edge cases handled (all covered by tests)
| Edge case | Handling |
|---|---|
| Going off duty mid-call | Call abandoned, ambulance removed |
| Licence revoked | Shift ends, then same as going off duty |
| Demoted below paramedic | Ambulance dropped |
| Ambulance returned or destroyed mid-call | Call abandoned |
| Offer not answered | Expires after 30 s |
| Time runs out before loading | Call fails, no pay |
| Time runs out during transport | Late flag, ½ pay |
| Treatment cancelled | Progress and options are kept |
| Unknown step | Ignored |
| Deliver while moving / far from the ER | Refused with a toast |
| Player inside the ambulance when it must despawn | Despawn waits until they get out |
| Corrupt save | Falls back to `.bak`; if both are bad, starts fresh |
| Secret-looking keys or non-JSON values in a save | Dropped and reported |
| Player id with path tricks | Hashed file name |
| Huge `dt` | Clamped |
| Second player | State isolated |

## 3. API

### `job_system.gd` (`const JobSystem := preload("res://jobs/job_system.gd")`)
| Call | Returns / notes |
|---|---|
| `JobSystem.new(cfg)`, `load_json(path)`, `validate_config(cfg) -> Array[String]`, `merge_external(cfg, factions, economy)` | Static helpers |
| `add_player(pid, save_dict={})`, `load_player(pid, d)`, `save_dict(pid)`, `remove_player(pid)` | `save_dict` returns whitelisted fields only |
| `grant_licence(pid, job, pos=null)`, `can_get_licence(...)`, `revoke_licence(pid, job)`, `has_licence`, `licences` | `pos` = player position for the office check; `null` = skip (admin/server) |
| `set_duty(pid, job, on, pos=null)`, `is_on_duty(pid, job="")`, `duty_job`, `tick(pid, dt, pos)`, `notify_activity(pid)`, `pay_remaining_s`, `is_pay_paused` | |
| `rank(pid, job)` (−1 = no licence), `rank_index(job, id)`, `rank_name(job, i, female)`, `rank_count`, `xp`, `add_xp`, `set_rank`, `xp_for_next`, `stat_add`, `stat` | |
| `money`, `credit(pid, n, reason)`, `debit(...)` | Moves to a wallet / Nakama wallet later |
| `has_perm(pid, perm, job="")`, `is_staff(pid, site="hospital")`, `can_lift(pid, level)`, `door_allowed(pid, door_id)`, `door_zone(id)`, `garage_ok(pid, in_vehicle)`, `can_use_vehicle(pid, vehicle_id)`, `uniform(pid)` | |
| Signals: `licence_changed`, `duty_changed`, `money_changed`, `xp_changed`, `rank_changed`, `paycheck`, `pay_paused`, `intent` | |
| `Result` enum + `result_text(r)` | Arabic reason; `""` for OK |

### `ems_job.gd`
`EmsJob.new(job_system, ems_cfg, seed=-1)`. Per frame: `tick(pid, dt, Ctx)`, where `Ctx(pos, in_vehicle, vehicle_pos, has_vehicle, vehicle_speed)`.

Actions:
- `take_ambulance(pid, pos)`, `return_ambulance(pid, ctx)`, `ambulance_lost(pid)`
- `accept_call` / `decline_call`
- `start_treatment(pid, ctx)`, `press_step(pid, step) -> Step.OK|WRONG|DONE|INVALID`, `cancel_treatment`
- `load_patient(pid, ctx)`, `deliver(pid, ctx)`
- `context_action(pid, ctx)` + `do_action(pid, action, ctx)` for a single context button

Queries: `state`, `current_call`, `target(pid, from)`, `reward_for(call)`, `set_incident_ground(pid, y)`, `debug_offer(pid, point_i, case_i, from)`.

Signals: `state_changed`, `call_offered`, `call_finished(pid, outcome, reward)`, `ambulance_changed`, `notice(pid, code, text_ar)`.

Outcomes: `delivered`, `late_delivered`, `failed_timeout`, `offer_expired`, `declined`, `abandoned_off_duty`, `abandoned_vehicle`.

### `save_store.gd`
- `SaveStore.new(backend, provider)`
- `load_profile(pid, cb(ok, data))`, `load_now(pid)` (local only), `save_profile(pid, data, cb(ok))`
- `mark_dirty(pid)`, `tick(dt)` (autosave every 30 s), `flush()`, `is_authoritative()`
- `sanitize(v)` with `last_dropped`, `migrate(d)`
- Backend interface: `load_profile(pid, done)`, `save_profile(pid, data, done)`, `delete_profile(pid, done)`, `is_authoritative()`

### `jobs_bridge.gd` (what main.gd calls)
- Setup: `setup(main, data_dir="res://jobs/data", save_dir="user://saves")`
- Access: `is_staff()`, `can_lift(level)`, `door_allowed(id)`, `garage_ok()`
- HUD: `draw(hud)`, `touch(e) -> bool`, `markers()`, `hud.draw_marker(canvas, pos, mk, size)`
- Uniform: `apply_uniform()`
- Saving: `on_app_paused()`
- Toasts: `set_toast_sink(callable)`
- Licence office: `licence_office_jobs()`, `request_licence(job)`, `request_duty(job, on)` (each returns `""` or a reason)
- Context: `context_code()`, `context_label()`, `context_do()`

## 4. Integration into main.gd (exact steps)

1. **Copy files.** `gameplay/jobs/` → `res://jobs/`: all `.gd`, their `.gd.uid`, and `data/`. Copy the latest `/home/claude/agents/world/factions.json` over `res://jobs/data/factions.json`. When the economy designer delivers `economy.json`, copy it to `res://jobs/data/economy.json` (it is optional and loaded if present).
2. **Apply the UI kit first** (agents/ui README): copy `res://ui/*.gd`, then `patch main.gd < /home/claude/agents/ui/integration/main_gd_ui_kit.patch`.
3. **Apply the jobs patch.** `cd /home/claude/godot/game && patch main.gd < /home/claude/agents/gameplay/integration/main_gd_jobs.patch`. Verified: pristine `main.gd` (md5 `436b6303…`) + UI kit patch + this patch == `integration/main_patched.gd`.

   The patch has 13 hunks. Line numbers below refer to the UI-kit-patched file:

   | # | Where | Change |
   |---|---|---|
   | 1 | after `const MAP_RECT` (36) | `const JobsBridge := preload(...)`, `var jobs_bridge` |
   | 2 | `is_staff()` (507) | Calls the bridge. Adds `can_lift(level)` and `garage_ok()` |
   | 3 | `lift_go()` (524) | `if not can_lift(level): return`. This also gates floor 1, fixing the old label mismatch |
   | 4 | `barrier_update()` (540) | `is_staff()` → `garage_ok()` (vehicle needs paramedic) |
   | 5 | `hospital_props()` (560) | Each `SD_<id>` door gets its id + an invisible blocker collider (doors had no collision) |
   | 6 | `props_update()` (578) | Door opens only if `door_allowed(id)`; blocker solid while locked. Roll door uses `garage_ok()` |
   | 7 | end of `set_model()` (870) | `jobs_bridge.apply_uniform()` |
   | 8 | `Hud.minimap()` (after POIS loop) | Job markers |
   | 9 | `Hud.full_map()` (after POIS loop) | Job markers |
   | 10 | `Hud.lift_menu_draw()` | `locked = not main.can_lift(lv)` |
   | 11 | `Hud._draw()` after `minimap()` | `main.jobs_bridge.draw(self)`. Before the `in_car` return, so the call card shows while driving |
   | 12 | end of `make_ui()` | Create the bridge; `set_toast_sink(ui_host.toast)` (one toast system); new `_notification()` saves on `NOTIFICATION_APPLICATION_PAUSED` / close |
   | 13 | `_input()` after `ui_host.captures` | `jobs_bridge.touch(e)` |
   | + | `open_licence_office()` | The UI kit's TODO body is replaced by `licence_office_jobs()` / `request_licence()` / `request_duty()` |

4. **Run in the editor and check:**
   1. A new player cannot use lift −1/1, the garage, or the treatment doors (they are solid).
   2. Reception → context button → licence screen → get licence.
   3. Lockers → «بدء المناوبة».
   4. For a quick test, promote with `jobs_bridge.jobs.set_rank("local", "ems", jobs_bridge.jobs.rank_index("ems", "paramedic"))`.
   5. Garage MMU → take the ambulance. A call arrives after 20–40 s.
   6. Drive there, treat, load, drive to the ER doorway, deliver. Money and XP go up.
   7. Background the app and reopen: the progress is still there.
5. **Calibrate with `--shot`** the points marked `calibrate` in the JSON `_notes`: reception, lockers, MMU, ambulance spawn. CITY_PLAN §4.4 moves the staff ramp to the back gate (66, −183); the barrier code follows it, and the MMU/spawn may need to move too.

## 4b. v2 integration (current main.gd: CharacterRig, map2.json POIS, street props, roads, light layers)

One combined patch replaces both old patches (UI kit + jobs), rebased by `integration/v2/build_v2.py` (string anchors that must match exactly once, no fuzz).

- Base: `/home/claude/godot/game/main.gd` md5 `dc37e92090ff8518837926f368f6e087` (snapshot in `integration/v2/main_current.gd`).
- `integration/main_gd_v2.patch`: 15 hunks. `patch main.gd < main_gd_v2.patch` gives exactly `integration/main_patched_v2.gd`.
- Compile check: `integration/v2/check_v2.sh` (scratch project in `integration/v2/scratch_check/`, plus a negative control).

**Copy into res:// (in this order), then apply the patch:**

| From | To res:// |
|---|---|
| `agents/gameplay/jobs/*.gd` + `*.gd.uid` (5 scripts) | `res://jobs/` |
| `agents/gameplay/jobs/data/jobs_config.json`, `ems_config.json`, `factions.json` | `res://jobs/data/` |
| `agents/ui/ui_kit.gd`, `licence_office_ui.gd`, `real_estate_ui.gd` | `res://ui/` |
| (`res://fonts/IBMPlexSansArabic-Bold.ttf` already exists in the game) | |
| then: `cd /home/claude/godot/game && patch main.gd < /home/claude/agents/gameplay/integration/main_gd_v2.patch` | |

Changes against the old jobs patch:
- `set_model()` now takes a CHARS entry `[glb, anim_lib]` (CharacterRig). The hook is `jobs_bridge.apply_uniform(entry)`. A uniform swap uses the player's own anim library, waits while driving / getting in / seated, and survives the character button.
- `can_sit_toggle()`: a job action owns the `enter` slot. While seated the stand-up button keeps it, because the bridge returns no context while `model.is_busy()` on foot.
- Minimap / full-map markers are re-anchored to the new POIS loops (`arrow(...)`, car square).
- The UI kit `open_real_estate()` is unchanged (example wiring, not opened anywhere).
- The ambulance is still a **PLACEHOLDER**: Logan + `ems_config.json` `ambulance_livery` (white tint, blue light bar, green stripes, child node `Ambulance_PLACEHOLDER_Logan`, white map marker). `agents/vehicles/out/ambulance.glb` is not used. main.gd hardcodes the Logan `SEAT`/`DOOR` rig offsets, wheel radius, collision box and engine force, and the glb's seat/door markers are estimates that need `--carside` calibration. That belongs to the Phase 2 per-vehicle data.

## 5. Tests

`cd /home/claude/agents/gameplay/test_project && ./run_tests.sh`. It runs `nice -n 10` Godot 4.8 headless, keeps every Godot side file inside the folder (XDG dirs → `.home/`), prints `PASS`/`FAIL` per check and a `RESULT:` line, and exits non-zero on any FAIL or engine script error. Result: **176 passed, 0 failed.** The expected `WARNING`/`ERROR` lines in the log come from the negative tests (corrupt save, refused secrets, illegal transition).

Coverage:
- config / merge with factions.json / economy override
- licence and faction exclusivity
- every access rule
- duty, pay, AFK, dt clamp
- XP auto-promotion stopping before appointed ranks
- vehicle permissions and uniform
- online-mirror intents
- save round trip, secret filtering, corrupt files, legacy migration
- full EMS flow and every EMS edge case, reward formula, two players
- bridge with a mock `main` (ambulance spawn and car swap, downed NPC snapped to ground by ray, HUD drawn and tapped, off-duty cleanup, save and reload)
- the real UI kit licence screen driving the bridge

Compile check of the v2 main.gd: `integration/v2/check_v2.sh` → exit 0 (and the broken copy used as a negative control fails).

## 6. Open decisions and deviations (need owner / game-designer)

1. **Trainee dead end. RESOLVED in v2 (owner decision):** `jobs_config.json` `jobs.ems.owner_overrides` sets `perms.ambulance` and `vehicles.ambulance.min_rank` to `trainee`. It is applied *after* the factions.json merge, so copying a newer world factions.json keeps it. New `access.garage_vehicle_perm: {ambulance: ambulance}`: whoever may drive the ambulance passes the garage barrier / roll door in it; a private car still needs `garage` (paramedic). Original note: factions.json gives the ambulance to `paramedic`. The only XP source in this delivery is EMS calls, so a new trainee cannot progress. Fix options:
   - (a) implement DESIGN §3.7 A in-hospital NPC patients for trainees (next task), or
   - (b) temporarily set `vehicles.ambulance.min_rank` and `perms.ambulance` to `"trainee"`. This is data only, but note that the factions.json merge sets the `ambulance` perm from factions, so with (b) the factions file would also need the change.
2. **Appointed ranks in single-player.** `head_of_department`, `chief` and `leader` are `appointed: true` in factions.json (DESIGN had chief automatic). Offline nobody can appoint, so the single-player ceiling is `specialist`. An admin/SP rule is needed.
3. **No resign in the UI kit licence screen.** With the UI kit, reception opens that screen, which has no quit action. My built-in fallback menu (with a quit confirmation) only shows when the UI kit is absent. I'm asking ui-programmer for a `resign_requested` signal; `jobs_bridge.jobs.revoke_licence()` is ready.
4. **Late policy.** Timeout before loading = fail; after loading = ½ pay, no bonus. The spec only says "within 7 minutes → pay + speed bonus". Tunable via `rewards.late_pay_mult`.
5. **Faction exclusivity.** One faction licence at a time (`exclusive: true`); civilian jobs can stack. The career is kept after quitting. Both are my readings of DESIGN §3.1, not explicit owner decisions.
6. **Uniform not visible.** Rocketbox avatars use one atlas material for skin and clothes (`m007_body`), so tinting would tint the skin. The uniform is therefore a **model swap** (`ranks[].uniform.model`, empty for now). Real uniform models are needed (asset task).
7. **Placeholders.** Salaries, XP thresholds and call rewards are marked in the JSON (`placeholders`). economy.json overrides salaries (`salaries.<job|faction>.<rank_id>` or `jobs.<job>.ranks[i].salary`) and call rewards (`activities.ems.<case_id>.pay|xp`). **That schema is my guess**; the economy designer should confirm or tell me theirs.
8. **Behaviour change (owner-confirmed).** Today `is_staff()` returns `true` for everyone. After integration, unemployed players lose lift 1/−1, the garage and staff doors, as designed.
9. **One `car` in main.gd.** The bridge swaps `main.car` to the nearest vehicle the player may use, and restores `car_door`. This is an interim step until DESIGN Phase 2 (vehicles array). The ambulance is a white Logan with a blue light bar and green stripes (no red cross/crescent, WORLD_BIBLE C3).
10. **Not verified in the real game.** The incident ground ray takes the first hit from 400 m (the points are on non-bridge road segments), the door blockers use the mesh AABB like the existing prop colliders, and the HUD layout has not been seen on a phone. One `--shot` pass is recommended before an APK.
11. **Existing issue (not changed):** `props_update` / `barrier_update` run in both `_physics_process` and `_process`. Harmless for the jobs hooks, but should be fixed once (DESIGN Phase 0).
