# Madinati3D: player character package (animation, interactions, appearance)

## ملخص للمالك (بالعربية)

**ما الذي تغيّر؟** الشخصية الآن تتحرك بحركات حقيقية مسجّلة من ممثلين (motion capture)، وليست حركات كرتونية:

- **المشي والجري:** ست سرعات حقيقية (مشي بطيء، مشي، مشي سريع، هرولة، جري، عدو) مأخوذة من مكتبة Microsoft Rocketbox، مع مزامنة الخطوات أثناء الانتقال بين السرعات. لم تعد الساقان "تتقاطعان" عند التسارع.
- **التوقف بعد الجري:** لقطة توقف حقيقية (خطوتان للفرملة) بدل التوقف المفاجئ.
- **الاستدارة في المكان:** عند دفع العصا للخلف وهو واقف، يستدير بقدميه (90° أو 180°) بدل الدوران كالمسمار.
- **الميلان في المنعطفات:** ميلان خفيف للجسم أثناء الجري في المنعطفات.
- **وقفة الانتظار:** حركة تنفّس وتحويل وزن، ومن حين لآخر يتلفّت أو يحكّ رأسه أو ينتظر.
- **رمش العينين:** يرمش بشكل طبيعي.
- **القفز:** قفزة حقيقية من قاعدة CMU (انحناء ثم دفع ثم هبوط بامتصاص الصدمة). أما القفزة أثناء الجري فتحافظ على شكل الخطوة.
- **السقوط من حافة:** وضعية سقوط بدل استمرار المشي في الهواء.
- **الجلوس (جديد):** نظام "نقطة جلوس" عام (`SitPoint`) للكراسي والمقاعد والكنبات في المستشفى. يمشي إلى المقعد، يستدير، يجلس بحركة حقيقية، يضبط ارتفاع المقعد تلقائياً، ثم يقوم.
- **السيارة (Logan):**
  - **الدخول:** يمشي إلى الباب، يفتحه بيده من المقبض، يجلس على المقعد، يُدخل ساقيه، ثم يغلق الباب من الداخل.
  - **القيادة:** يداه على المقود وقدماه على الدواسات.
  - **الخروج:** بالعكس من جهة السائق، ثم يغلق الباب.
  - **في النسخة القديمة** كان يقفز فجأة إلى الباب، والباب يُفتح وحده، والجسم يخترق الباب.
- **الشكل:**
  - مواد أفضل على Mobile: خشونة من خريطة Rocketbox، وحواف شعر أنعم، وإلغاء الوجهين غير الضروري (أخف على الهاتف).
  - شخصيات جديدة مناسبة لمدينة جزائرية/مغاربية: رجل بهودي، رجل بقميص طويل وطاقية، امرأة بلباس عصري، امرأة بحجاب وفستان طويل.
  - أزياء مهنية جاهزة كأساس للفصائل: طبيبة، طبيب، شرطي.
- **التراخيص:** كل المصادر مسموحة: Rocketbox (MIT)، CMU (مجاني)، Quaternius (CC0). لا يوجد Mixamo.

**الأدلة:** فيديوهات "قبل/بعد" جنباً إلى جنب في `renders/video/before_after_*.mp4` (المشي والجري، القفز، السيارة، الدرج)، وفيديو الجلوس `new_sit.mp4`، وصور المقارنة في `renders/`.

**للتطبيق:** خطوات دقيقة في `INTEGRATION.md` (حوالي 10 تعديلات في `main.gd`). لم يُلمس أي ملف من ملفات اللعبة.

**نقاط ما زالت مفتوحة (بصراحة):**
- المقود جزء من جسم السيارة، فلا يدور. يجب فصله في ملف السيارة.
- لا توجد لقطات صعود درج حقيقية في المكتبات المسموحة. الدرج يعمل بتثبيت القدمين (IK) كما كان.
- لم أختبر على هاتف حقيقي. كل الصور من محرك Godot 4.8 بنمط Mobile على المعالج.
- يبقى تصميم الأزياء النهائية للفصائل (الشرطة، الحماية المدنية...) عملاً فنياً. الخطة أدناه.

---

## 1. Audit of the current character (before), with evidence

The bench (`test_project/bench.gd`) runs a line-for-line copy of main.gd's movement code. `--mode=old` reproduces
`set_model()`, `FootPlacer`, `dress()` and the car `car_state` code exactly. Videos: `renders/video/old_*.avi`, side
by side with the new version in `renders/video/before_after_*.mp4`. Stills: `renders/video/s_old_*.jpg`.

| # | State | Problem found | Evidence |
|---|---|---|---|
| 1 | Walk/run blend | `BlendSpace1D` with only idle / walk_fast 1.5 / sprint 5.84 and `sync=true`. In Godot, sync keeps clips running in absolute time; it does **not** phase-match a 1.07 s walk to a 0.60 s sprint. Every speed between 1.5 and 5.8 is a walk/sprint mix with mismatched feet; there is no jog. | `s_old_loco_a.jpg` 4.3 s: running legs with walking arms |
| 2 | Stop | Deceleration 16 m/s², with the blend falling straight to idle. A sprint stops in ~0.35 s: a pop and skating. No stop clip. | `s_old_loco_a.jpg` 7.05→7.2 s |
| 3 | Start | Acceleration 8 m/s² to 1.5 m/s in 0.19 s; feet slide on the first step. Time scale is clamped at ≥0.65 below walk speed, so slow speeds slide. | `old_loco.avi` 1.5–1.8 s |
| 4 | Turning | `model.rotation.y` lerps at rate 20 (90° in ~0.1 s). He spins on the spot; no turn-in-place, no lean. | `old_loco.avi` 14.5 s |
| 5 | Idle | One 2.77 s breathing loop, repeated forever. No variations, no blinking. | `old_*` idle segments |
| 6 | Jump | One 1.8 s UAL clip as a OneShot, which is a stylised, athletic jump (arms flung out). Take-off happens 0.06 s after the press while the clip is still in its crouch, so he leaves the ground standing straight. The landing is not tied to touch-down; a running jump leans back into a sitting pose. | `s_old_jump.jpg` 1.1 / 1.3 / 1.6 / 5.3 s |
| 7 | Falling | No air state: walking off a ledge keeps the walk cycle in the air. | code (`_physics_process`) |
| 8 | Retarget | UAL sit/drive/jump clips went through `char/mp_retarget.py`, a landmark (MediaPipe-style) retarget. Clavicles, wrists and fingers are frozen to the idle pose, so hands are stiff when driving and jumping. Every clip also bakes translation and scale for all 80 bones (240 channels), so each avatar carries its own copy of every clip with that avatar's proportions baked in. | `pose/ual2json.py`, `rb/work/rb_build.py`, `rb_all.sh` |
| 9 | Car enter | He snaps up to 3.5 m to the door spot in one frame. The door opens by itself with his back to it. He slides sideways DOOR→SEAT while a chair "sit" clip plays, his body passes through the door and the door closes into him. Foot IK is switched off. | `s_old_car.jpg` 0.8→1.0 s, 1.8–2.6 s |
| 10 | Driving | Feet are on the pedals (IK). Hands are not on the wheel (no arm IK); the UAL drive pose floats near it. | `old_car.avi` 3–12 s |
| 11 | Car exit | Slides SEAT→DOOR through the closing door, then is placed at DOOR+0.15 m with no check that the spot is free. | `s_old_car.jpg` 13.0–14.2 s |
| 12 | Sitting | No sitting at all (the hospital has many chairs, benches and sofas). | — |
| 13 | Stairs/slopes | Two-bone foot IK and hip drop work. Occasional high back-kick of the trailing foot on stairs. | `s_stairs_old_top_new_bottom.jpg` 10.5 s |
| 14 | Materials | Body and head are imported double-sided and `dress()` keeps cull disabled (about 2× fragment cost, back faces lit wrong). There is no roughness map (constant 0.8/0.62, so skin and clothes have the same sheen) and the Rocketbox specular maps go unused. The face uses a rim-light hack. Hair is alpha-scissored at 0.35 with no alpha-to-coverage, so edges are jagged at the game's 2× MSAA. | `rb_12.glb` materials, `dress()` |
| 15 | Eyes | Eyelid bones exist but are never animated: no blinks. | skeleton has `Bip01 LEyeBlinkTop` etc. |
| 16 | Engine warning | In 4.8, `add_blend_point()` without a name prints a deprecation warning, 3 times per character change. | bench log |
| 17 | Credits | "Motion: CMU Graphics Lab" was credited although no CMU motion was in the shipped clips. The Rocketbox animations (MIT) were not credited as motion, and the MIT licence text was missing. | `CREDITS.txt`, `make_ui()` |

**How the current characters were made** (for the record): `/home/claude/rb/work/rb_build.py` +
`rb_export.py` + `rb_all.sh` (Rocketbox FBX → Blender → GLB with idle/walk/run baked per avatar), then
`/home/claude/char/mp_retarget.py` fed by `/home/claude/pose/ual2json.py` (UAL clips → landmark JSON → avatar).

**Fine as-is:** scale (1.81 m men, correct), no T-pose, capsule 0.3 × 1.8 m, triangle counts (6.7–8.7k, good for
mobile), and generated LODs on import.

## 2. What was built

### 2.1 Animation library (`test_project/lib/anims_m.res`, `anims_f.res`)

These are shared `AnimationLibrary` resources: one for all men, one for all women (Rocketbox men share one skeleton,
leg 0.7957 m, and women another, 0.8265 m, so the fit is exact). They hold rotation tracks only, plus `root`/`pelvis`
position tracks; bones that never leave the rest pose are dropped, so each face keeps its own rest. Sizes: 636 KB
(36 clips) and 568 KB (35 clips).

| Group | Clips (source) |
|---|---|
| Locomotion loops | walk_slow 0.82, walk 1.01, walk_fast 1.50, jog 2.41, run 2.88, sprint 5.84 m/s (Rocketbox mocap; women 0.89–5.38) |
| Transitions | walk_start, walk_stop, run_start, run_stop, walk_to_run, run_to_walk (Rocketbox, root motion) |
| Turns | turn_l90, turn_r90, turn_l180, turn_r180 (Rocketbox, root-motion yaw) |
| Idle | idle_neutral (11.7 s base), idle, idle_look, idle_scratch, idle_shift, idle_wait (Rocketbox) |
| Jump | jump_start, jump_air, jump_land (CMU 16_01, real vertical jump, split by phase) |
| Sit | sit_down, stand_up (root motion 0.46 m), sit_idle, sit_idle_neutral, sit_look (Rocketbox) |
| Other | drive, interact (UAL, CC0, proper rotation retarget with fingers), phone_talk (male), door_pull (Rocketbox) |

Metadata on the library (`lib.get_meta("clips")`) holds each clip's ground speed, root distance and yaw, its gait
phase (left heel-strike) and the seated pelvis height.

### 2.2 `CharacterRig` (`test_project/src/character_rig.gd`): drop-in controller and animation-tree builder

- **Phase-synced locomotion.** One gait phase drives all six loops; each loop is seeked to the same normalised phase,
  aligned to its own heel strike. Blends between any two speeds keep the feet in step. Outside clip speeds, the
  stride rate scales (0.45–1.6×).
- **Start / stop.** First step from standing starts on the right push-off; walk accel 4 m/s², walk stop 0.25 s. Stopping above
  2.2 m/s plays `run_stop` with root motion (the body decelerates exactly as the mocap did).
- **Turn in place.** Standing still with the stick pushed more than 100° away plays the Rocketbox turn clip (90 or 180) at 1.7×, with
  the yaw taken from root motion, so the feet stay planted. Verified by trace: yaw −180°→−7° in 0.8 s, body drift under 0.2 m.
- **Lean.** Spine roll into turns, proportional to turn rate × speed (max 9° at sprint).
- **Jump.** States are start → air → land. The take-off delay returned to main.gd matches the crouch (0.29 s standing).
  A running jump skips the crouch and keeps the stride in the air with the phase slowed to 30%. Walking off a ledge goes to the air state after 0.22 s.
- **Idle variations** every 7–14 s, cross-faded 0.7 s; **blinks** every 2–6 s.
- **Foot IK** (two-bone IK and hip drop, the same proven approach as main.gd) with influence fading in and out per state; **pedal IK** in the car;
  **arm IK** for door handles and the steering wheel.
- **`SitPoint` API** (`src/sit_point.gd`). `rig.sit(point)` walks up to 5 m to the seat, turns, sits with root motion,
  matches the seat height (sofa 0.40 → body lowered 0.09 m) and plays seated idles; `rig.stand()` reverses it. `occupant`
  prevents double booking.
- **Car sequence** (`enter_car` / `exit_car`). The steps are:
  1. Walk to a spot clear of the door, facing the car.
  2. Reach the handle (hand IK follows the door's real handle position, taken from the door mesh AABB) while the door opens.
  3. Step into the gap with his back to the seat.
  4. `sit_down` with root motion into the seat.
  5. Swing the legs in and face forward while blending to `drive`, with the pedal IK fading in.
  6. Left hand to the inner handle while the door closes.
  7. DRIVE, with the hands at 10 and 2 o'clock on the rim.

  Exit runs the reverse, on the driver's side: open, swing out, stand up, step clear, push the door shut. The signals
  `car_entered` and `car_exited(position, yaw)` hand control back.
- **Ownership contract with main.gd.** `has_control()` covers stop and turn: main uses `control_velocity()` (root motion) with
  normal physics. `is_busy()` covers sit, car and drive: the rig moves the body itself, turns its collision off and restores it after.

### 2.3 Appearance (`test_project/src/character_look.gd`, avatar builder `tools/rb_avatar.py`)

- Skin and clothes back-face culled (they were double-sided); roughness map derived from the Rocketbox specular map
  (skin 0.42–0.78, cloth 0.45–0.95); head uses Lambert-wrap diffuse (softer terminator; screen-space SSS is not
  available on the Mobile renderer); skin specular 0.45.
- Hair, brows and lashes: alpha scissor 0.5 plus alpha-to-coverage (smooth edges with the game's 2× MSAA).
- Avatars rebuilt from the original Rocketbox FBX: transforms applied (metres, identity rig), a `root` bone for root motion,
  game bone names kept, 1024 px colour/normal maps, no animation inside.
- Result (`renders/lineup_old_vs_new.png`, `lineup_face_old_vs_new.png`): full body, the change is modest (slightly richer
  cloth sheen). The face close-up shows the real difference: skin now has a specular response from the Rocketbox map,
  where before it was flat with a rim-lit edge. The forehead reads a little glossy. To tune it for the art director, raise
  the head roughness floor in `rb_avatar.py` (`lo, hi = (0.42, 0.78)` → `(0.5, 0.8)`), a one-line rebuild.

**Characters prepared** (`test_project/chars/`, all Rocketbox MIT), see `renders/lineup_candidates.png`, `lineup_current5.png`:

| id | Avatar | Look | Tris | GLB |
|---|---|---|---|---|
| m12 m16 m17 m06 m04 | Male_Adult_12/16/17/06/04 | the 5 current men, rebuilt | 6.7k–8.7k | 3.3–5.5 MB |
| m20 | Male_Adult_20 | hoodie and jeans (very common for young men in Algiers/Oran) | 7.1k | 3.6 MB |
| m14 | Male_Adult_14 | light kamis-style top with prayer cap (Friday / older man) | 6.8k | 3.6 MB |
| f09 | Female_Adult_09 | casual cardigan, dark trousers | 9.0k | 5.4 MB |
| f06 | Female_Adult_06 | white hijab, long khaki dress | 7.0k | 4.5 MB |
| med_f02 / med_m01 | Medical_Female_02 / Medical_Male_01 | hospital doctors (white coat, stethoscope) | 9.3k / 7.6k | 4.8 / 5.2 MB |
| pol_m01 | Police_Male_01 | blue police uniform (base for a faction retexture) | 8.7k | 6.3 MB |

Not chosen: Male_Adult_19/21 (Gulf thobe and shemagh, which reads as Gulf rather than Maghrebi) and Female_Adult_16
(blue burqa, which reads as Afghan). Female_Adult_10 (black jilbab) is a good later addition.

### 2.4 Faction uniforms: plan

1. **Base avatar per faction from the Rocketbox Professions set** (same skeleton, so the same library):
   - Police: Police_Male_01–07, Police_Female_01.
   - Gendarmerie / army: Military_*.
   - Civil protection: Fire_*.
   - Health: Medical_*.
   - Security: Security_*.
2. **Retexture, not remodel.** Paint faction colours and *fictional* insignia on each avatar's own body UV (Krita/GIMP over
   the 2048 px Rocketbox source). Do not copy real Algerian state emblems; use invented badges and generic "POLICE" text.
3. **At runtime,** `CharacterLook.set_body_albedo(model, faction_tex, tint)` swaps the body colour map per instance, so one
   avatar can carry several uniforms.
4. **Two texture sizes:** 1024 for the player, 512 for NPCs, with ETC2/ASTC VRAM compression (already enabled in the project).

## 3. Verification

| Check | Result | Evidence |
|---|---|---|
| All scenarios run without script errors (headless, 4.8) | pass | `bench.gd` smoke runs, new and old modes |
| Locomotion: idle → walk → sprint → run_stop → curve → stop → turn → walk | pass, no visible skating on the 1 m checker | `before_after_loco.mp4`, `s_new_loco_*.jpg` |
| Turn in place triggers and rotates by root motion | pass (trace) | loco trace 14.5–15.5 s |
| Standing jump: crouch / air / landing timed to physics | pass | `before_after_jump.mp4`, `s_new_jump.jpg` |
| Running jump keeps the stride | fixed after a first failure (landing check fired on the take-off frame) | `new_jump.avi` 5.0–6.0 s |
| Sit on chair and sofa, stand, walk between | pass, after two fixes (approach walk added; stand state bug) | `new_sit.mp4`, trace |
| Car enter / drive / exit sequence, door synced | pass | `before_after_car.mp4`, `s_new_car_*.jpg` |
| Stairs and ramp | parity with the current game (IK-only) | `before_after_stairs.mp4` |
| Female library on female avatars | pass (idle on f09, f06, med_f02); seat height and gait phases measured | `renders/lineup_candidates.png` |
| Retarget quality, UAL drive/interact and CMU jump | checked on pose sheets. First CMU pass had shrugged shoulders and palms-out wrists; fixed. | `renders/chk_*.png`, `chk_jump_cmu.png` |

**Not verified** (honest limits):
- No device test on a phone, and no GPU profiler numbers. All renders are lavapipe (software Vulkan) with the Mobile renderer.
- Expected CPU cost: one AnimationTree with about 30 nodes, 6 loops evaluated together plus 4 SkeletonModifier3D. That is fine for the
  player, but too heavy for crowds. For NPCs, use a plain AnimationPlayer with the same library (idle, walk and sit only).
- Driving hands: the IK targets were placed from measurements of the Logan model, and the strips look right at small size,
  but there is no close-up check of the grip.
- The blink axis was chosen from the Rocketbox eyelid bone convention and is not checked in a close-up.
- The car exit does not check whether the stand spot is blocked (same as before: a wall beside the driver's door).
- `door_pull`, `phone_talk`, `walk_start/stop`, `walk_to_run` and `run_to_walk` are in the library but not yet used by the rig.

## 4. Engine-version notes (Godot 4.8)

The engine reference in `/home/claude/ext/ccgs/docs/engine-reference/godot` covers 4.7, not 4.8. Every API used here
was exercised on the 4.8 binary in the bench: `TwoBoneIK3D` (already used by main.gd), `SkeletonModifier3D._process_modification`,
`AnimationTree.root_motion_track` with `get_root_motion_position()/rotation()`, `AnimationNodeTimeSeek`, `AnimationNodeTransition`
and `Animation.compress()`.

Gotchas found on the way:
- A new `AnimationNodeTransition` outputs the bind pose until its first `transition_request`.
- The glTF importer strips a `_loop` suffix from clip names (so `jump_loop` became `jump`, now named `jump_air`).
- `add_blend_point()` without a name prints a deprecation warning.

## 5. Files

```
/home/claude/agents/character/
  REPORT.md, INTEGRATION.md, CREDITS_ADDITIONS.txt
  test_project/                 standalone Godot 4.8 bench (Mobile renderer settings copied from the game)
    src/character_rig.gd        controller + AnimationTree builder + IK/lean/blink layers
    src/character_look.gd       Mobile materials for Rocketbox avatars, faction texture hook
    src/sit_point.gd            SitPoint marker
    lib/anims_m.res, anims_f.res  animation libraries
    chars/*.glb                 12 avatars
    bench.gd / bench.tscn       scenarios, old vs new
    tools/                      make_lib.gd (packer), posesheet.gd, lineup.gd
  tools/                        rb_avatar.py, rb_anims.py, ual_retarget.py, cmu_retarget.py, clips.py,
                                build_libs.sh, render_all.sh, strip.sh, rb_fetch.sh, godot.sh
  renders/                      pose sheets, lineups, video/ (avi, before_after_*.mp4, strips)
  src/rb/                       downloaded Rocketbox sources (MIT); src/rb_meta/LICENSE.md
```

Could not fetch: nothing blocking. GitHub API access is disabled in this session, but raw.githubusercontent.com served
every Rocketbox file needed. `f_cell_phone_talk_01` does not exist in the Rocketbox repo, so women have no phone clip.
