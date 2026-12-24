# Madinati3D - HUD and UX specification (v2, visual polish pass)

Author: UX designer agent. Scope: new HUD (walking + driving), phone hub, licence office, real estate.
Canvas: 1280x720, landscape, Android touch, Arabic RTL, IBM Plex Sans Arabic.
Mockups: `/home/claude/agents/ux/mockups/make_mockups.py` writes 7 PNGs (section 9).

v2 changes only the visuals, at the owner's request («احترافية اكثر وواقعية اكثر»). **Every functional decision from v1 is kept**: what shows when, the interaction rules, hold-to-buy, the exit rule, the phone apps and the flows. Positions moved by a few pixels to sit on an 8 px grid. The new numbers below replace v1.

> Status: the v2 script has **not been run by this agent** (no shell). v1 rendered fine with libraqm, according to the coordinator.

---

## 0. ملخص لصاحب اللعبة (بالعربية)

بدّلنا **الشكل** وأبقينا الوظائف كما هي. الهدف واجهة هادئة واحترافية تشبه الألعاب الكبيرة، وكل الألوان والتصاميم من عندنا، لا منقولة من أي لعبة.

- **ألوان هادئة:** لوحات زجاجية داكنة (رمادي فحمي) تُظهر صورة اللعبة خلفها مضببة، مع ظلال ناعمة وخطوط رفيعة. فيه لون مميز واحد هو **الفيروزي** للتفاعل والاختيار. **الذهبي** للمال فقط، و**الأحمر** للإغلاق والأخطاء فقط.
- **خط أوضح:** عناوين وأرقام بأحجام مدروسة. أرقام المال والسرعة والوقت بعرض ثابت، فلا «يرقص» الرقم وهو يتغير.
- **أيقونات موحدة:** مجموعة واحدة مرسومة بخط رفيع (1.5 بكسل)، بلا رسوم كرتونية.
- **الخريطة الصغيرة:** دائرية الآن، وحولها **حلقة بوصلة** فيها تدريجات وحروف الجهات (ش بالفيروزي، ق، ج، غ)، والمسار بالفيروزي. تحتها اسم الشارع والمسافة إلى الوجهة.
- **الرصيد:** مكتوب مثل رصيد البنك. كلمة «الرصيد» صغيرة، تحتها المبلغ كبيراً بالذهبي، ثم «دج»، بلا كبسولة ملونة. تحته وظيفتك وحالتك.
- **التفاعل:** علامة صغيرة فوق الشيء نفسه في العالم (رمز + مسافة)، ومعها **بطاقة فعل** فوق زر القفز فيها: مربع فيروزي بالرمز، والفعل («اركب السيارة»)، وسطر صغير يوضح («سيارتك - داسيا لوغان»).
- **عداد سرعة حقيقي:** قوس يمتلئ بالفيروزي مع التدريجات، والرقم في الوسط مع «كم/سا»، وتحته ناقل الحركة P R N D.
- **الهاتف:** يشبه هاتفاً حقيقياً: إطار رفيع، وزرّا الصوت والتشغيل، وكاميرا أمامية صغيرة، وشريط حالة (الساعة، الشبكة، الواي فاي، البطارية)، وخلفية مأخوذة من صورة للمدينة.
- **العقارات:** بطاقات بصور حقيقية من اللعبة، عليها نوع العقار، والسعر بالذهبي، وحالته (متاح / ينقصك / مملوك).

**ملاحظة عن الخط:** عندنا في اللعبة الوزن **العريض (Bold)** فقط من خط IBM Plex Sans Arabic. الخط مجاني (رخصة OFL). إذا أضفنا الأوزان الأخرى (Regular وMedium وSemiBold) في مجلد `fonts` تصير الواجهة أرقى، والسكربت يستعملها تلقائياً.

**قرار جديد يحتاج موافقتك:** الخريطة الصغيرة صارت **دائرية** لأن حلقة البوصلة تحتاج دائرة. الشكل المربع ما زال ممكناً (القسم 10، القرار D1).

---

## 1. Principles (unchanged from v1)
1. Show only what's useful right now (progressive disclosure).
2. One contextual action slot.
3. Colour has meaning, and colour is never the only signal.
4. Text is mirrored (RTL), physical controls are not.
5. Realistic surfaces, no toy look, no copied competitor layouts.
6. Costly actions are deliberate: press-and-hold.

## 2. Visual system v2

### 2.1 Grid, safe area, anchoring
- **8 px spacing grid.** Margins, gaps and component sizes are multiples of 8. Centres of round controls may land on 4 when that's needed to keep an 8-multiple diameter on a column edge.
- Safe margins `SX = max(48, cutout_x + 16)` and `SY = max(24, cutout_y + 8)`. The values below assume 48/24. Corner-anchored, canvas `expand` (wider phones add width in the middle).
- Hit areas: visual rect `grow(8)`, or round `r + 8`. Adjacent controls (pedals, steering pair, action chip vs jump) split at the midpoint.

### 2.2 Colour (restrained)
| token | value | use |
|---|---|---|
| Graphite glass (HUD) | `rgba(14,16,19,0.59)` over an 18 px real blur of the game frame (saturation ×0.7), 1 px hairline `rgba(255,255,255,0.11)`, 1 px top highlight `rgba(255,255,255,0.09)` | HUD buttons, chips |
| Graphite glass (panel) | same tint at 0.77, 24 px blur | full panels |
| Graphite solid | `#1E2226` | icon tiles, hold-button base |
| ACC (the only accent) | `#2EC4D6` | selection bar, route, waypoint, progress, active pedal hairline, N on the compass, gear D, action key tile, badges |
| ACC_DEEP | `#0F5F69` | hold-progress fill, active button tint |
| GOLD (muted) | `#DEB85C` | money amounts and «مملوك/ة» only |
| RED | `#CC4040` | close buttons and error lines only |
| TXT / TXT2 | `#F2F5F7` / `#A0AAB2` | primary / secondary |
| INK | `#081418` | glyphs on cyan |
| Scrims | top 0-176 px black 47 % → 0; bottom 496-720 px 0 → 38 % | legibility of HUD text on the bright world without boxing it |
| Shadows | blur 14, y + 6, black 31 % (HUD). Panels: blur 18-28, y + 10-14, 59-67 % | |

### 2.3 Typography
IBM Plex Sans Arabic. The planned weights are Regular for secondary text and captions, Medium for labels and buttons, SemiBold for titles and amounts, and Bold as the fallback. **Only Bold is in the repo** (`game/fonts`). IBM Plex is SIL OFL, so add `IBMPlexSansArabic-{Regular,Medium,SemiBold}.ttf` to `game/fonts/`, and the mockup script also looks in `/home/claude/agents/ux/fonts/`. Without those files everything renders in Bold, and the hierarchy relies on size and colour alone.

| role | size | weight | colour |
|---|---|---|---|
| Screen title | 28-32 | SemiBold | TXT |
| Detail title | 26-30 | SemiBold | TXT |
| Amount (HUD / phone / panel) | 30 / 36 / 20-26 | SemiBold, **tabular** | GOLD |
| Speed | 40 | SemiBold, tabular | TXT |
| Action label, list title | 22 | SemiBold / Bold | TXT |
| Body, table label | 18 | Regular | TXT2 |
| Overline («الرخصة المحددة», «تأكيد الشراء») | 16 | Medium | ACC |
| Secondary metadata, captions | 16 (minimum for words) | Regular | TXT2 |
| Compass letters, gear letters, badges, unit «كم/سا» | 13-15 | - | - |

- **Tabular numerals** (`tnum` OpenType feature) for money, speed, time and distances. In Godot: `FontVariation.opentype_features = {"tnum": 1}` on the font used by numeric labels.
- Currency is split from the amount: the amount is GOLD SemiBold, and «دج» sits 8 px to its left in TXT2 at 60 % of the size. Thousands separator is a comma, never a space (bidi reversal, see v1).
- Text sitting directly on the 3D world (balance, location) gets a soft shadow: blur 3, y + 1, black 75 %. There's no outline stroke.

### 2.4 Icon set
A custom line set on a 24-unit grid: **1.5 px stroke**, round caps and joins, 1-2.5 unit corner radii, no fills except 1-2 unit dots. Optical sizing: 1.5 px up to 28 px glyphs, 2 px for 32 px and larger. Glyphs: phone, camera, jump, wheel, door, exit, card (licence), seat, map, briefcase, house, bank, gear, x, check, lock, medical cross, wrench, box, chevrons, pin. They're defined in `icon()` in the script. The ui-programmer should export the same paths as SVG for Godot (`draw_polyline` with `antialiased=true` also works).

### 2.5 Motion and feedback (unchanged)
- Fade in/out: 120 / 100 ms.
- Pressed state: ACC_DEEP tint plus an ACC hairline.
- Haptics: 10 ms on press. For holds, a tick at the start and 30 ms on completion. Releasing early drains the progress over 200 ms.
- Toasts: top centre, glass, 2.5 s.

## 3. Walking HUD (`01_hud_walk.png`)

| element | anchor | geometry | notes |
|---|---|---|---|
| Minimap | top-left | centre (152,128), outer R104 (208), map disc r86 | **Compass ring** r86-104: ticks every 10° (major every 30°), cardinal letters ش (ACC) ق ج غ. North-up, with the player arrow rotating (heading-up is an option in Settings). The player is a white arrow on a dark puck (r15). Span 420 m. Route ACC 4 px over a 7 px dark casing, waypoint dot r6. Tap opens the full map |
| Location | top-left | centred x 152: street name y 252 (18), «الوجهة: 350 م» y 276 (16, tabular) | text with shadow, no box. Distance only while a route is set |
| Balance | top-right | right edge x 1120: «الرصيد» y 38 (16 Regular TXT2), amount y 70 (30 SemiBold GOLD tabular), «دج» left of it | no pill. Counts up or down over 600 ms on change |
| Job status | top-right | right edge x 1104 (dot at 1116), y 106, 16 Medium | ACC dot + «سائق أجرة - في الخدمة». Only while on duty |
| Phone | top-right | rect (1144,24)-(1232,112), r24, glass | 28 px icon. Badge: ACC dot r10 at (1224,30) with an INK numeral |
| Camera | right | centre (1188,176), r40 (80) | glass |
| Joystick | bottom-left | base centre (200,536), r96, very light glass + 1.5 px hairline. Knob r40, light glass with soft shadow and a centre ring | no direction arrows (toy look removed). Floating zone and sprint lock unchanged |
| Jump | bottom-right | centre (1168,608), r52 (104) | |
| Action chip | bottom-right | right edge x 1232, y 448-528 (80 high), width = content | section 5. Hidden when nothing is near |

Removed (unchanged from v1): fist, character, FPS and credits.

## 4. Driving HUD (`02_hud_drive.png`)

| element | geometry | notes |
|---|---|---|
| Minimap, location, balance, phone, camera | as walking | span 600 m above 40 km/h |
| Exit | centre (1188,296), r44 (88) | hold ring r49, 3 px, ACC on a 16 % white track |
| Exit hint | rect (872,272)-(1128,320), r24 | «استمر بالضغط للنزول» 18 Medium. Shown only during a hold |
| Steer left / right | centres (160,592) and (328,592), r64 (128) | 40 px chevrons, 2 px stroke. 40 px gap, slide transfers between them |
| Brake / reverse | rect (952,552)-(1088,656), r20 | wide pedal, three hairline ribs |
| Gas | rect (1112,440)-(1232,656), r20 | tall pedal, six ribs. **Pressed:** ACC hairline + ACC_DEEP tint |
| Speedometer | centre (640,604), glass disc r88 | **Analog arc:** r76, 4 px, 270° sweep from 135° (opening at the bottom), track white 16 %, fill ACC up to the current speed, white dot at the tip. Scale 0-180 km/h with ticks every 20 (major every 60, no numbers). **Digital** speed 40 SemiBold tabular at y 594, «كم/سا» 15 at y 626. **Gear** row «P R N D» 14 px at y 664: the current gear in ACC, the others at 35 % white. R lights while reversing (replaces the v1 «خلفي» chip). Speed text updates at 10 Hz; the arc is smoothed at 8/s |

The exit rule is unchanged: tap at ≤ 10 km/h; above that, hold 0.6 s, then auto-brake and exit.

## 5. Interaction prompts (`07_interact_prompts.png`)

Functionally unchanged: one slot, the same targets, ranges, scoring, hysteresis and locked behaviour as v1. The visual form is now **world marker + compact action chip**.

**World marker** (rendered in 3D at the target's interact point + 1.2 m, size kept constant on screen):
- an anchor dot r3 in ACC on the object, with a 1.5 px white stem of 22 px
- a glass disc r22 with a 20 px icon, inside an ACC 1.5 px ring at r27
- the distance in metres to the right of the disc («2 م», 15 tabular, text with shadow)
- it fades in at range + 1.5 m, so it's visible before the chip appears

**Action chip** (screen space): right edge x 1232, y 448-528, glass r20.
- At the right (RTL start) sits a 56x56 **ACC key tile**, r14, with a 28 px INK icon. This is the strongest affordance on screen.
- Then the label (22) and a context line (16 Regular TXT2), for example «اركب السيارة / سيارتك - داسيا لوغان», «ادخل / مدخل المستشفى», «مكتب الرخص / شباك الرخص المهنية», «اجلس / مقعد عمومي».
- The whole chip is the tap target (minimum 80 px high, about 220-320 px wide). There's a 28 px gap to the jump button.
- Locked targets: the key tile is graphite, the icon is the lock in TXT2, and the context line gives the reason.

## 6. Phone hub (`03_phone_home.png`)

| element | geometry | notes |
|---|---|---|
| Device | (176,64)-(1104,656), r44, near-black body, 1.5 px metal-grey edge + 1 px inner edge | volume (860-940) and power (964-1004) keys on the top edge, 5 px |
| Screen | (186,74)-(1094,646), r34 (10 px bezel) | wallpaper = a game shot (soho region) at 75 % brightness + 43 % dark overlay. Punch-hole camera r7 at (206,360) |
| Status bar | y 92 | right: «14:32» 16 SemiBold tabular. Left: battery, Wi-Fi arcs, signal bars, drawn 1.2-1.5 px |
| Close | (80,64)-(160,144), r24, RED, 32 px X | also Android Back, or a tap outside the device |
| Balance widget | glass (648,120)-(1070,248), r24 | «الرصيد المتاح» 16 → amount 36 GOLD tabular + «دج» → last transaction 16 TXT2 |
| Job widget | glass (210,120)-(632,248), r24 | «الوظيفة» 16 → job 26 SemiBold → ACC dot «في الخدمة». Holdings at the left |
| Apps | 88x88 glass tiles r22, centres x 976/808/640/472/304, y 280-368. Label 18 Medium at y 392 | from the right: الخريطة، الوظائف، العقارات، البنك، الإعدادات. 32 px icons |
| Notifications | header y 428. Rows glass (210,444+64i)-(1070,500+64i), r16 | 36 px graphite icon tile at the right, text 18 Medium, time 15 tabular at the left |
| Home indicator | (576,630)-(704,635) | |

Apps use the same device frame with a solid graphite screen (`app=True`).

## 7. Settings and About (unchanged from v1)
Tabs, right to left: التحكم · الشخصية · الصورة · الصوت · سهولة الاستعمال · حول اللعبة.
- The character picker lives under الشخصية.
- The FPS toggle lives under الصورة and is off by default.
- Credits live under حول اللعبة.
- New: a minimap option «الشمال للأعلى / اتجاه اللاعب للأعلى».

## 8. Purchase flows (functionally unchanged)

### 8.1 Licence office (`04_licence_office.png`)
- Panel: glass (64,40)-(1216,680), r28, 24 px blur.
- Title 32 SemiBold at x 1176, y 86. Subtitle 18 at y 122.
- Close: RED (96,56)-(176,136).
- Balance block: right edge x 400 («رصيدك» y 78, amount 26 y 110).
- Hairline at y 152.
- **List** x 680-1176, rows y 168+112i, h 104:
  - no row fill except the selected row, which gets a 5 % white fill plus a 4 px **ACC bar on its right edge** (RTL start)
  - hairline separators between rows
  - a 56 px graphite icon tile at x 1096-1152
  - title 22 SemiBold at x 1080, subtitle 16 Regular
  - state at x 704 (left): price GOLD tabular / «مملوكة» GOLD + check / «مقفلة» TXT2 + lock
- **Detail** x 104-640:
  - overline «الرخصة المحددة» 16 ACC at y 184
  - title 30 at y 220
  - body 18 TXT2 at y 264/292/320
  - facts table with hairlines at y 360/408/456/504; rows at y 384/432/480; labels at the right, values GOLD tabular at the left
- **Hold button** (104,528)-(640,608), r16:
  - graphite base with an ACC 1.5 px hairline
  - ACC_DEEP progress fill from the right, with a 2 px ACC leading edge
  - label 22, white text
  - hint at y 636
- Placeholder content (names, wages, prices) still has to be confirmed by game-designer.

### 8.2 Real estate list (`05_realestate_list.png`)
- Header:
  - back button (990,104)-(1070,184), RTL chevron pointing right
  - title 28 at x 970, y 132
  - count line 16 at y 164
  - balance block with its right edge at x 400
- Filter: a **segmented control** (726,196)-(1070,252) with 4 segments of 86x56 starting from the right. The selected segment gets a 13 % white fill and TXT; the others are TXT2. Sort label at the left (x 210).
- Cards: 264x344 at y 272-616, x1 = 1070/790/510.
  - Solid graphite `#181B1E`, hairline border; owned cards get a GOLD hairline.
  - **Real game-shot photo** (x0+8, 280)-(x1-8, 432), r12, with a glass type tag («محل/شقة/مرآب») at the top-right.
  - Title 20 SemiBold at y 458, subtitle 16 at y 486, hairline at y 508.
  - Price GOLD 22 tabular + «دج» at y 540.
  - Status at y 580: ACC dot «متاح للشراء» / RED «ينقصك X دج» / owned: «مملوك» GOLD + check and «اضغط للإدارة».

### 8.3 Real estate confirm (`06_realestate_confirm.png`)
- Screen dimmed 63 %.
- Modal (300,140)-(980,620), r24, graphite `#16191C`, 1 px hairline, shadow blur 18 at y + 10.
- Photo (324,164)-(580,324).
- Text at x 956: overline «تأكيد الشراء» ACC at y 176, title 26 at y 210, details 18 at y 244/272.
- Facts rows at y 366/410/454 with hairlines.
- Hold button (540,500)-(956,580) on the right. «إلغاء» (324,500)-(524,580) is a neutral 1.5 px outline. Hint at y 600.
- The 1.0 s hold and all edge cases are as in v1.

## 9. Mockups and backgrounds
Run `python3 /home/claude/agents/ux/mockups/make_mockups.py`. It writes `01_hud_walk`, `02_hud_drive`, `03_phone_home`, `04_licence_office`, `05_realestate_list`, `06_realestate_confirm` and `07_interact_prompts` as PNGs in `mockups/`.

The new backgrounds `bg/plaza.png`, `bg/walk_street.png` and `bg/soho.png` **still contain the "1 FPS" label and the credits line**, and `soho.png` also contains the whole old HUD.
- Full-screen backgrounds (`clean_bg`) patch the FPS area from neighbouring pixels and crop off the credits strip, keeping 16:9. Walking uses plaza, driving uses walk_street, and panels use plaza or walk_street blurred.
- All photo, wallpaper and tile crops come only from regions without the old HUD. Property photos: plaza shopfronts, soho brick block, walk_street building base. Phone wallpaper: soho (300,60)-(1160,544).
- Tiles in `07` are 1:1 crops (sharp). Each tile stands for the screen region (624..1240, 372..704), so the chip and jump sit at their real positions. The car tile still uses the old `build/v024_door.jpg` because no clean frame has a car in it, so it's softer. A clean capture next to the Dacia would fix this.
- Ask whoever captures frames to hide `fps_label` and `credits_label` (or apply `--shot` after the HUD change), so the patching becomes unnecessary.

## 10. Open decisions for the owner
- **D1 Minimap shape (changed default):**
  - **Circle with compass ring (Recommended for v2):** the compass ring and cardinal letters only read properly on a circle, and it's the more "instrument-like" look the owner asked for. It shows about 21 % less map than a square of the same size, and the 420 m span compensates.
  - **Rounded square (v1):** more map area, but no proper compass ring.
- D2 Money always visible (Recommended), D3 hold → auto-brake → exit (Recommended) and D4 phone while driving: unchanged from v1 and still waiting for the owner.

## 11. Accessibility checklist (v2 delta)
- Minimum word size is now **16 px** for secondary metadata (it was 18 in v1), so the hierarchy can breathe. Body and actions stay at ≥ 18. The «حجم النص» option (up to 130 %) must apply to all of them. **Escalate to accessibility-specialist for sign-off.**
- Contrast:
  - TXT2 `#A0AAB2` on graphite glass is about 7:1 on a dark blur. Over bright sky the scrims and text shadow keep it ≥ 4.5:1, but this needs checking in-engine on plaza.png's sky.
  - INK on ACC is about 10:1.
  - White on ACC_DEEP is about 6:1.
- 1.5 px icons: their meaning is always backed by a text label (chip, app labels, list titles). The icon-only HUD buttons (phone, camera, jump, exit, steering, pedals) use 28-40 px glyphs, with a 2 px stroke at 32 px and above.
- Everything else is unchanged from v1: no colour-only states, double-tap alternative to holds, HUD scale and opacity, gear and pedals differ by letters and shape.

## 12. Implementation notes for ui-programmer (additions to v1)
- Glass: use a `BackBufferCopy` + a blur shader (`textureLod(SCREEN_TEXTURE, uv, 3.0)` with mipmaps) behind each panel, then the tint. If blur is too costly on low-end devices, fall back to the tint at alpha 0.75. Shadows are a 9-slice texture.
- Scrims: two gradient `TextureRect`s, top and bottom, `mouse_filter = IGNORE`.
- Speedometer: `draw_arc` for the track and fill (smooth the value), ticks with `draw_line`, label with tnum.
- Minimap: circular mask shader on the existing `map_tex`. Draw the compass ring once into a cached texture.
- World marker: a `Sprite3D` (billboard, `fixed_size = true`, no depth test) at the target point, or project to the screen and draw it in `Hud._draw()`.
