# مدينتي 3D: حالة المشروع (24 ديسمبر 2026)

## آخر نسخة شغّالة
- **v0.39.2** (code 45): الواجهة الجديدة + وضع الطيران. الكود في `game/` (commit caf51d6).
- مفاتيح التوقيع **ماهيش في GitHub** (`/home/claude/godot/keys` في مساحة العمل برك).

## جاهز وما دخلش للعبة (الملفات في هذا المجلد)
| الحاجة | المجلد | ملاحظة |
|---|---|---|
| 39 مركبة + الإسعاف الحقيقي | `deliver_vehicles/` (+ `kit/`, `INTEGRATION.md` في `agents/vehicles/`) | كود الدمج بدا في `game_wip/main_WIP_vehicles.gd` و `game_wip/jobs/` (**ما تجرّبش**) |
| عمارات ميدتاون الجداد (172) | `deliver_buildings_midtown/` | `agents/buildings/INTEGRATION.md`؛ 24 قطعة طايرة لازم تتنحّى |
| الأرياف: أرض + 25,941 شجرة تتقطع + 47 قطعة فلاحية | `deliver_countryside/` | `agents/terrain/REPORT.md`؛ طبقة الخريطة تتلصق في (2342, 33) |
| طرقات دوكلاندز (العقدة ج + القنطرة) + تصليح سوهو | `deliver_roads/` | `deliver_roads/REPORT_docklands.md` §12 = قائمة الملفات؛ g02/g12 الجداد **لازمين** |
| المستشفى الجديد (301k مثلث، 141 باب، 204 كرسي) | `deliver_hospital2/` | `agents/hospital2/INTEGRATION.md`؛ اللافتة «المستشفى»، الكتابة في الوسط |
| عمارات دوكلاندز (88) + المصنع | `deliver_buildings_docklands/` | `INTEGRATION_docklands.md`؛ مربعات العمارات الجداد في `deliver_buildings_midtown/tiles_v4/` (نحّاو 275 قطعة طايرة) |

## قرارات المالك (لازم تبقى)
- السياقة على اليمين. الطرقات ما تضيقش؛ العمارة اللي في الطريق تتنحّى.
- الخريطة = خريطة المصمم، والرموز غير للبلايص المبنية.
- الأبواب: غير المدخل الرئيسي (والاستعجالات) أوتوماتيك؛ الباقي بالزر.
- الاستقبال مسكّر، بابو من داخل رواق الطاقم، والزوار يتعاملو من الشباك.
- جناح المدير والنواب فوق السطح: «رئيس» وما فوق + النواب المعيّنين. اللافتات بالعربية برك.
- الخريطة الصغيرة دايرية بالبوصلة. وضع الطيران موجود.
- أصول CC0 / CC BY / MIT برك، ومكتوبين في CREDITS. ما كاش ماركات حقيقية ولا شعارات دول.
- ما نبدّلو والو بلا ما نتفقو. صور قبل كل APK، وGitHub قبل ما نبعث.

## الخطوات الجاية
1. ندمج المركبات (نكمّل `game_wip`)، العمارات، الأرياف، سوهو، دوكلاندز، المستشفى.
2. نجرّب كل حاجة بالصور، من بعد APK v0.40.
3. طرقات الأحياء الـ7 الباقية، قناطر الأرياف، لبسة الرتب، مكاتب المهن، أرقام الاقتصاد.

## Technical notes (English)
- Build: Godot 4.8 at /home/claude/godot; `--headless --import`, `--export-release Android build/raw.apk`, `../zipalign.py`, `../sign_apk.py ... ../keys`, `apksigtool verify`.
- Parse check: `timeout 300 $G --headless -- --trace | grep -c "SCRIPT ERROR"` (must be 0). Test hooks: --drive --walk --fly --fullmap --licence --nohud --hudv1.
- Machine has 8 GB shared: render one Godot job at a time, nice -n 10.
- Agent docs/scripts copied under `agents/` (text only, <5 MB each). Full working dirs stay in the cloud workspace (kept up to ~30 days, sometimes less).

## تحديث 29 ديسمبر 2026: فرع `wip/2026-12-29`
- `main` فيه **v0.39.2** (آخر APK مبني ومشي). الفرع هذا فيه **الخدمة الجاهزة مدموجة في شجرة اللعبة** ماشي مجرّبة على التيليفون:
  - المركبات (`game/vehicles/`، 39 مركبة) + الإسعاف الحقيقي في `jobs/jobs_bridge.gd` + زر المركبات في `ui/hud_v2.gd`.
  - عمارات ميدتاون v3 (`world/tokyo/midtown_buildings*.glb`) مع `midtown_buildings()` في `main.gd`.
  - الأرياف (`world/countryside/`) مع سكريبت التحميل في `main.gd`، ومقطع الشجر يتبع اللاعب.
  - كريدي المركبات (CC BY) والخط (OFL) في `CREDITS.txt`.
- **Parse check:** 0 SCRIPT ERROR (`--import` ثم `--trace`). **ماهيش مجرّبة** بالصور ولا على تيليفون.
- ما دخلوش للفرع بعد: المستشفى الجديد، طرقات دوكلاندز والعقدة، عمارات دوكلاندز، طرقات سوهو المصلّحة، الـ24 قطعة الطايرة (ماشي مدمجين في الألعاب إلا في ملفات الوكلاء).
- الملفات الكبيرة لدوكلاندز والمستشفى في `handoff_2026-12-24/deliver_*`.
