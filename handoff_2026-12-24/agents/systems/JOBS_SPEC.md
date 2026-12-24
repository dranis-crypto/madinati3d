# Madinati3D: Civilian Jobs Specification (main jobs + side jobs)

Author: systems-designer · 2026-12-23 · Status: **spec + data only.** Nothing outside `/home/claude/agents/systems/` was changed and Godot was not run.
Built on the existing job core (`agents/gameplay/jobs/`, 157 tests passing), `agents/jobs/DESIGN.md`, `agents/world/WORLD_BIBLE.md` + `factions.json`, and `agents/design/CITY_PLAN.md` v4 (`buildings.json`, `zones.json`).
The economy proposal (`agents/economy/`) **does not exist yet**. Every DZD value is a **placeholder** in an `economy_fallback` block that uses the same keys `economy.json` will use.

---

## ملخص للمالك (بالعربية)

**ما هذا؟** مواصفات كاملة وجاهزة للبرمجة لكل الوظائف المدنية بعد المسعف. لكل وظيفة ملف بيانات خاص بها، والمبرمج يكتب لها وحدة صغيرة على نمط وظيفة المسعف. كل الأرقام (الأجور والأسعار والأوقات) موجودة في ملفات البيانات وليست في الكود، والأجور **مؤقتة** إلى أن يصدر ملف الاقتصاد.

**قراراتك المطبّقة:**
- **وظيفة مصنع واحدة فقط** (عامل مصنع) في مصنع دوكلاندز 1. المستودعات الثلاثة والمصنع الثاني بلا وظيفة، وتبقى وجهات لتوصيل الشاحنات.
- **لكل وظيفة جانبية مستودعها الخاص:**
  - المزارع يشتري البذور ويبيع المحصول في **سوق الفلاحة**.
  - عامل المنجم يبيع في **مستودع المعادن**.
  - الحطاب يبيع في **مستودع الخشب**.
  - الصياد يبيع في **مستودع السمك**.
- **عامل النظافة** وظيفة رئيسية جديدة.
- **وظائف جديدة معتمدة:** سائق حافلة، وكهربائي الإنارة والإشارات، وعامل التوصيل بالدراجة.
- **حُذفت المقترحات الأخرى:** القطر والحجز، والبستنة، والبناء.
- **لكل وظيفة رئيسية مكتبها الخاص** بنفس أيقونتها على الخريطة. في كل مكتب **شخصية (NPC)** هي رئيس العمل أو الموزّع:
  - يتكلم معها اللاعب ليأخذ **الرخصة** ويبدأ المناوبة أو ينهيها.
  - يختار **مهمة** من قائمة حسب رتبته (المهام الأعلى رمادية مع الرتبة المطلوبة)، ثم ينطلق.
  - المهام الصغيرة أثناء العمل تصله **بالراديو** من الشخصية نفسها، فلا يرجع بعد كل مهمة.
  - أجر كل مهمة صغيرة يُدفع فوراً، لكن **مكافأة المهمة** لا تُدفع إلا عند الرجوع إلى الشخصية و«تقديم التقرير»، مع إرجاع مركبة الشركة.
  - لكل شخصية اسم ولقب وجمل حوار قصيرة بالعربية (والدارجة خفيفة).

**الوظائف الرئيسية (10 رتب لكل وظيفة، بصيغتي المذكر والمؤنث):**

| الوظيفة | مكتب الرخصة | ماذا يفعل اللاعب |
|---|---|---|
| ميكانيكي | ورشة دوكلاندز | يصلح سيارات الزبائن (عجلة، بطارية، فرامل، محرك، طلاء) بأزرار خطوات مثل المسعف. ابتداءً من رتبة «ميكانيكي متنقل» يقطر السيارات المعطلة بشاحنة مسطحة. يصلح سيارات اللاعبين بفاتورة يحسبها الخادم. |
| سائق أجرة | شركة الأجرة (ميدتاون) | يأخذ زبائن من المحطات أو من الرصيف، والعداد يحسب الأجرة. راحة الراكب تتأثر بالاصطدام والسرعة والفرملة العنيفة، فإن نقصت كثيراً ينزل الراكب غاضباً. توجد أيضاً **الأجرة الجماعية** وسيارة فاخرة لكبار الزبائن. |
| سائق شاحنة | مستودع الشاحنات | يختار عقداً من لوحة العقود: بضائع للمتاجر، خشب، معادن، حاويات من الميناء، سمك مبرد، وقود، سيارات جديدة. كل اصطدام يتلف الحمولة وينقص الأجر، وإذا تلفت كثيراً يفشل العقد. |
| عامل مصنع | مصنع دوكلاندز 1 | دورة عمل: يأخذ المادة الخام، يضبط توقيت الآلة، يراقب الجودة، يغلّف، ثم يشحن. في الرتب العليا: الرافعة الشوكية وصيانة الآلات. |
| موزع الطرود | مكتب البريد | جولة طرود بدراجة نارية ثم بفان، فيها طرود سريعة ومضمونة وهشة، وجولات في الأرياف للرتب العليا. |
| عامل النظافة | مستودع النظافة البلدي (موقع مقترح) | يمر على حاويات الحي ويفرغها في الشاحنة ثم في **مركز الردم التقني** (موقع مقترح). في الرتب العليا: إعادة التدوير والنفايات الكبيرة وجولات الليل. |
| سائق حافلة | محطة الحافلات | خطوط ثابتة من المحطة عبر الأحياء: يتوقف في كل محطة، يفتح الأبواب، يصعد الركاب وينزلون. **دقة المواعيد** وراحة الركاب ترفعان المكافأة. يأتي لاحقاً النقل المدرسي والحافلة المفصلية والخط الريفي عبر E6. |
| كهربائي الإنارة والإشارات | مصلحة الإنارة العمومية (موقع مقترح) | تذاكر أعطال: مصابيح طافية، إشارات مرور معطلة، أعمدة صدمتها السيارات، وعطل محطة تحويل يطفئ حياً كاملاً. **السلامة إجبارية:** الأقماع أولاً ثم قطع التيار، ومن يلمس الأسلاك قبل قطع التيار يتعرض لصعقة ويخسر المكافأة. |
| عامل التوصيل | مكتب التوصيل السريع (موقع مقترح) | وردية طلبيات: يأخذ الوجبة من المطبخ أو من متجر، ويوصلها بالسكوتر إلى الباب **وهي ساخنة**. في الرتب العليا: حقيبة حرارية، ودفعات من 3 طلبيات، وطلبيات المتاجر، والطلبيات المميزة. |

**الوظائف الجانبية (5 مستويات لكل وظيفة، بلا مناوبة ولا راتب، والدخل من البيع فقط):**

| الوظيفة | الرخصة | العمل | البيع |
|---|---|---|---|
| مزارع | مكتب مزارع توسكانا | يكتري قطعة أرض، يحرث ويزرع بالجرار، يسقي، ينتظر النضج (20 إلى 35 دقيقة)، ثم يحصد. يقطف أيضاً من الحقول الجاهزة باليد. | سوق الفلاحة (يشتري البذور منه أيضاً) |
| حطاب | مخيم الحطابين | يقطع الصنوبر ثم الأرز، ويقطّعه جذوعاً ويحمّلها. في المستويات العليا: **نزع الفلين** وإعادة الغرس. | مستودع الخشب |
| عامل منجم | مكتب منجم كورنوال | **خوذة السلامة إجبارية.** يكسر عروق الحجر والحديد والفوسفات والنحاس، وفي أعمق مصطبة فرصة صغيرة للذهب. في أعلى مستوى: التفجير بعد إخلاء المكان. | مستودع المعادن |
| صياد | رصيف الصيد | قصبة وطعم: رمي، انتظار، ضربة، ثم سحب مع الحفاظ على شد الخيط. الأسماك: سردين، بوقة، ماكرو، كلامار، دوراد، قاروص. السمك يفقد طزاجته مع الوقت. | مستودع السمك |

**منع الغش والاستغلال:**
- **الخادم وحده** يحسب المال والخبرة، ويتحقق من المكان والوقت.
- الراتب الصغير للوظائف الرئيسية **لا يُدفع إلا إذا أنجز اللاعب مهمة** خلال الفترة، فلا مال لمن يقف بلا عمل.
- في الوظائف الجانبية:
  - لكل مورد وقت عودة (الشجرة والعرق والحقل والسمك).
  - **حد يومي:** بعده يصبح السعر نصفاً، ثم يُرفض البيع.
  - **السعر ينخفض** إذا باع الجميع كثيراً في الوقت نفسه، ثم يعود تدريجياً.
- أجرة التاكسي وفاتورة الميكانيكي بين لاعبين **يحسبهما الخادم** ولهما سقف، والزبون يوافق قبل الدفع. هذا يمنع تمرير المال بين الأصدقاء.

**قرارات تحتاج موافقتك** (القسم 16). أهمها:
1. هل يبقى الراتب الصغير مشروطاً بالعمل في الوظائف الرئيسية؟ (مستحسن: نعم)
2. هل تكون الرتبة العليا في كل وظيفة مدنية بالتعيين في اللعب الجماعي، شخصاً واحداً لكل سيرفر؟ (مستحسن: نعم)
3. أين يكون مستودع السمك: في سوق السمك الحالي، أم مبنى جديد قرب الرصيف؟
4. **أربعة مواقع جديدة** تحتاج مصمم المستوى: مستودع النظافة، ومركز الردم، ومصلحة الإنارة، ومكتب التوصيل. وضعتُ لها مواقع مؤقتة، وتحتاج أيضاً **أيقونات جديدة** على الخريطة.
5. هل يبقى الذهب في المنجم؟ هو نادر وله حد يومي صغير.

---

## 1. Files

All files are in `/home/claude/agents/systems/`.

| File | What |
|---|---|
| `JOBS_SPEC.md` | This document |
| `data/jobs_common.json` | Shared formulas, anti-farming, item provenance, work vehicles, duty rules, server checks SC1–SC12, economy key schema, hourly targets |
| `data/mechanic.json` | Mechanic |
| `data/taxi.json` | Taxi driver |
| `data/trucker.json` | Truck driver |
| `data/factory_worker.json` | Factory worker (the only factory/warehouse job) |
| `data/courier.json` | Courier / postman |
| `data/garbage_collector.json` | Garbage collector (owner addition) |
| `data/bus_driver.json` | Bus driver (approved) |
| `data/electrician.json` | Electrician / street and traffic lights (approved) |
| `data/delivery_rider.json` | Scooter delivery (approved) |
| `data/farmer.json` | Farmer (side) |
| `data/logger.json` | Logger (side) |
| `data/miner.json` | Miner (side) |
| `data/fisher.json` | Fisher (side) |

**Shape of every job file.** Keys are kept identical to `gameplay/jobs/data/*.json`, so `JobSystem` can load each file unchanged:

| Key | Meaning |
|---|---|
| `job_def` | Drop-in for `jobs_config.json → jobs.<job>`: `name_ar, kind, exclusive, sites, licence, duty_point, pay_interval_s, ranks[], perms, duty_perms, vehicles` |
| `npc` (main jobs) | The office NPC: name, role, position, menu, Arabic lines, missions by rank, report rule (§2.9) |
| `activity` | Like `ems_config.json`: points, timers, radii, mini-game numbers, formulas as strings for reference |
| `economy_fallback` | Same tree as `economy.json` (`salaries`, `activities`, `prices`, `caps`, `rates`, `fees`). Used only when `economy.json` lacks the key |
| `server_checks` | Job-specific authority checks |
| `_notes`, `placeholders` | Calibration and placeholder markers, same convention as the EMS files |

**Validation status.** This session had **no shell tool**, so I could not run `python3 -m json.tool` myself. All files were written by hand as strict JSON: no comments, no trailing commas, double quotes only. Run this before using them:
```
cd /home/claude/agents/systems/data && for f in *.json; do nice -n 10 python3 -I -m json.tool "$f" > /dev/null && echo "OK $f" || echo "FAIL $f"; done
```

---

## 2. Shared rules (`jobs_common.json`)

### 2.1 Job kinds
| Kind | Licence | Duty | Income | Ranks |
|---|---|---|---|---|
| `faction` (existing) | Exclusive | Duty point | Salary | 10–12 from factions.json |
| `main` | Stackable | Duty at the job office (`duty_here: true`; factory: workers' room) | Per-task pay + a small **task-gated retainer** | 10, mostly automatic |
| `side` | Stackable | **None**. Works only while the player is not on duty in any job (WORLD_BIBLE 7.1) | Selling at the job's own depot | 5 tiers |

One shift at a time across all jobs (this is already a JobSystem rule). Exactly one company vehicle at a time per player.

### 2.2 Formulas

**F1. Rank XP threshold**

`xp_total(r) = round_to(xp_base × r^xp_exp, xp_round)`

| Symbol | Type | Range | Description |
|---|---|---|---|
| r | int | 0–9 (main), 0–4 (side) | Rank order |
| xp_base | float | 40–100 | Main 60, side 80 |
| xp_exp | float | 1.3–1.9 | Main 1.6, side 1.5 |
| xp_round | int | 5 | Rounding step |
| xp_total | int | 0–2020 (main), 0–640 (side) | Total XP needed to reach rank r |

- **Output range:** bounded. Min 0 at r = 0. Max 2020 at r = 9 (main) and 640 at r = 4 (side). The curve is monotonic, with no division and no negative values.
- **Worked example:** main rank 4 = 60 × 4^1.6 = 60 × 9.19 = 551.4 → **550**.
- **Pacing:** main tasks give ~250–300 XP/h, so the top rank comes after about 7–8 h of active play. That matches EMS (specialist at 1900). To slow every job down, raise `xp_base`.

**F2. Rank pay multiplier (main jobs only)**

`rank_mult(r) = 1 + rank_pay_step × r`

| Symbol | Type | Range | Description |
|---|---|---|---|
| r | int | 0–9 | Rank order |
| rank_pay_step | float | 0.02–0.08 | Default 0.05 |
| rank_mult | float | 1.00–1.45 | Multiplier on every per-task pay |

- **Output range:** 1.0 at r = 0, 1.45 at r = 9 (default step).
- **Worked example:** rank 4 → 1 + 0.05 × 4 = **1.20**.

**F3. Retainer (task-gated salary)**

`retainer_paid = (tasks_in_period ≥ min_tasks_per_period) ? salaries.<job>.<rank_id> : 0`

| Symbol | Type | Range | Description |
|---|---|---|---|
| tasks_in_period | int | 0–∞ | Tasks completed in the current `pay_interval_s` (600 s) of active duty |
| min_tasks_per_period | int | 1 | Gate |
| salaries.<job>.<rank_id> | int | 300–700 (placeholder) | DZD per period |
| retainer_paid | int | 0 or 300–700 | Paid at the period end |

- **Output range:** 0 when no task was done, otherwise the rank's salary.
- **Worked example:** a taxi `driver` (330) finishes 3 fares in a 10-minute period → paid **330**. In the next period they finish 0 → paid **0**, even though they were moving.

**F4. Quality** (same rule as EMS)

`quality_mult = max(q_min, 1 − wrong_penalty × wrong_steps)`

| Symbol | Type | Range | Description |
|---|---|---|---|
| wrong_steps | int | 0–∞ | Wrong taps in a step overlay |
| wrong_penalty | float | 0.2 | Per wrong step |
| q_min | float | 0.2 | Floor |
| quality_mult | float | 0.2–1.0 | Multiplier |

- **Output range:** 1.0 with no mistakes, 0.2 from 4 mistakes on.
- **Worked example:** 1 wrong step → **0.8**.

**F5. Timing**

`time_mult = t_used ≤ t_limit ? 1 + bonus_max × clamp((t_limit − t_used)/t_limit, 0, 1) : late_mult`

| Symbol | Type | Range | Description |
|---|---|---|---|
| t_used | float s | ≥ 0 | Server-measured time |
| t_limit | float s | > 0 | From the job's `time_limit_formula` |
| bonus_max | float | 0.25 | Max speed bonus |
| late_mult | float | 0.5 | Late multiplier |
| time_mult | float | 0.5, or 1.0–1.25 | Result |

- **Output range:** 1.0 to 1.25 when on time, 0.5 when late. t_limit is always > 0, because every formula adds a constant.
- **Worked example:** t_limit 600 s, used 300 s → 1 + 0.25 × 0.5 = **1.125**.

**F6. Selling with anti-farming** (all side jobs)

`unit_price = floor(base_price × quality × fresh × player_mult(n) × market_mult(S))`

| Symbol | Type | Range | Description |
|---|---|---|---|
| base_price | int | `prices.<cat>.<item>` | Placeholder per item |
| quality | float | 0.7–1.3 | Item quality (fish size, cedar 1.0, master logger +10%) |
| fresh | float | 0.4–1.0 | F7, otherwise 1 |
| n | int | 1–∞ | Units of this category sold by this character in the rolling 24 h, including this unit |
| player_mult | float | 1.0, 0.5, or refused | n ≤ soft → 1; soft < n ≤ hard → 0.5; n > hard → sale refused |
| S | float | ≥ 0 | Server-wide decayed sales at this depot and category: `S(t) = S(t0)·0.5^((t−t0)/1800) + units` |
| S_ref | int | `caps.<job>.<cat>.market_ref` | Saturation reference |
| market_mult | float | 0.6–1.0 | `clamp(1 − 0.5·S/S_ref, 0.6, 1)` |
| unit_price | int | 0 – floor(base × 1.3) | DZD per unit |

- **Output range:** max = floor(base × 1.3) (largest fish, no saturation). Min non-refused = floor(base × 0.7 × 0.4 × 0.5 × 0.6) ≈ 0.084 × base. That can floor to 0 for 25-DZD items, so the depot shows «سعر منخفض جداً» and still pays a minimum of 1 DZD.
- **Batch rule:** S is read once at the start of the batch and updated after it. n advances per unit.
- **Worked example:** a logger sells 20 pine logs (base 45). 140 were already sold today (soft 150, hard 300). S = 400, S_ref = 800 → market_mult = 0.75.
  - Units 141–150: floor(45 × 0.75) = 33 each, ×10 = 330.
  - Units 151–160: floor(45 × 0.5 × 0.75) = 16 each, ×10 = 160.
  - **Total 490 DZD.** Afterwards S = 420; after 30 minutes with no sales it decays to 210.

**F7. Freshness**

`fresh(age) = age ≤ fresh_s ? 1 : max(fresh_min, 1 − (1 − fresh_min)·(age − fresh_s)/(spoil_s − fresh_s))`

| Symbol | Type | Range | Description |
|---|---|---|---|
| age | float s | ≥ 0 | Server now − `t_minted` |
| fresh_s | float s | > 0 | Full-price window (fish 900, ×2 with ice) |
| spoil_s | float s | > fresh_s | Reaches the floor |
| fresh_min | float | 0.4–0.5 | Floor |
| fresh | float | fresh_min–1.0 | Multiplier |

- **Output range:** bounded. spoil_s > fresh_s is enforced by the loader, which prevents a division by zero.
- **Worked example:** a fish aged 1800 s → 1 − 0.6 × 900/2700 = **0.80**.

### 2.3 Hourly targets (guide for the economy designer, not read by code)
EMS paramedic today earns about 8,500 DZD/h. Targets: main rank 0 ≈ 6,000/h, main rank 9 ≈ 9,000/h, side tier 0 ≈ 5,000/h, side tier 4 ≈ 8,500/h before caps. The placeholder numbers were sized against these by walking each loop (estimates are in each job section). **Known overshoot:** high-tier side vehicles (log truck, mine tipper) reach about 11–13k/h before caps. The daily soft cap (≈ 7–10k DZD of goods) bounds the total. The tuning levers are `cargo_capacity` and `soft`.

### 2.4 Feedback loops
| Loop | Type | Intent | Damping |
|---|---|---|---|
| Rank → higher pay → more tasks → more XP | Positive | Yes (progression) | rank_mult capped at 1.45; XP curve exponent 1.6 |
| Many sellers → lower depot price | Negative | Yes (stops server-wide flooding) | Recovers with a 30-minute half-life; floor 0.6 |
| Player sells a lot today → half price → refusal | Negative | Yes (no 10-hour grind) | 24 h rolling window |
| Node depletion → longer waits (fishing) / respawn timers | Negative | Yes (players spread out) | Regenerates |
| Side goods → depot stock → trucker contracts (phase 2) | Positive coupling between players | Yes (economy chain, WORLD_BIBLE 8) | Contracts cap at stock |
| Mechanic: crashes → repairs → mechanic income | Neutral transfer | Yes | Invoice capped by real damage; parts + shop cut are a money sink |

### 2.5 Required JobSystem extensions (small, data-driven)
| # | Extension | Where | Size |
|---|---|---|---|
| E1 | `pay_gate: "task"`: count `tasks_in_period`, reset each period, skip the paycheck if 0 | `tick()` + `notify_task(pid)` | ~10 lines |
| E2 | `ranks[].req_stats`: auto-promotion also needs `stat(key) ≥ value` (`avg_*_x100` = running average × 100, kept by the module) | `add_xp()` loop | ~8 lines |
| E3 | `ranks[].appointed_online`: auto by XP when `local_authority`, appointed only on the server | `add_xp()` | ~3 lines |
| E4 | `licence.fee_key` read through the economy merge; `licence.requirements[]` with `enforced` (shown in the UI kit's requirements list) | `merge_external`, `can_get_licence` | ~15 lines |
| E5 | `kind: side` / `duty: "none"`: no duty, no salary; `can_harvest(pid)` = licence AND not `is_on_duty(pid)` | new helper | ~6 lines |
| E6 | Economy merge for `prices`, `caps`, `rates`, `fees` from `economy.json`, falling back to the job file's `economy_fallback` | `merge_external` | ~20 lines |
| E7 | Load extra job files: `JobSystem.merge_job_file(cfg, path)` copies `job_def` into `cfg.jobs[job]` | static helper | ~10 lines |

### 2.6 New shared module: `inventory.gd`
- Containers: `hands` (1 bulky item), `backpack`, `vehicle_cargo:<vehicle_uid>`, `cooler`.
- An item is `{uid, item_id, qty, quality, t_minted, source_node, minted_by_pid, job}`. Only the authority mints and deletes items.
- API: `mint`, `move(uid, to_container)` (with radius and capacity checks), `consume(uid)`, `sell(pid, depot_id, uids)` (applies F6/F7 and returns a receipt), `list(container)`.
- Rules: an item is sold once. There is no player trade in v1. Cargo is lost if its vehicle is lost (with a toast warning first).
- Saved in the profile (local now, Nakama storage with server-only write later).

### 2.7 Vehicle contract needed by mechanic, taxi, trucker and garbage
After the DESIGN phase-2 `vehicles` array refactor, each vehicle exposes:
- `condition {engine 0–100, body 0–100, flats 0–4}`, saved per owned vehicle.
- A signal `collision(impulse: float)`, emitted at most 3 times/s.
- `speed_mps`.

Damage proposal (for the vehicle programmer):
- `body −= max(0, impulse − 1500) / 400`
- `engine −= max(0, impulse − 3000) / 800` (front hits only)
- A tyre goes flat at impulse > 12000 on a wheel contact (20% chance).
- At engine < 15 the car runs at most 8 m/s. At engine 0 it does not start, which creates tow calls.

### 2.8 Common failure cases (every main job)
- Going off duty, licence revoked, the company vehicle lost or returned, or leaving the vehicle beyond `abandon_dist_m` for `abandon_s` → the current task is abandoned and completed parts are kept.
- Demotion below a vehicle's `min_rank` → the vehicle is taken back after the player gets out.
- App backgrounded → dt is clamped. Online, the task timer keeps running on server time.
- A second request while one is pending → refused (rate limits).

### 2.9 Office NPC per main job (owner rule)

Every main job has **its own office**, with the job's own map icon. In it stands one NPC, the job's boss or dispatcher. Through this NPC the player gets the licence, toggles duty, picks a mission, and reports back. The data lives in each job's `npc` block; the shared schema and flow are in `jobs_common.json → npc_rules`.

**Flow:**
1. Walk within `talk_radius_m` (2.5 m) → prompt bubble «تحدث مع <role_ar>».
2. Tap → **NPC dialogue sheet**. The line depends on the player's state.
3. The menu has these entries:
   - «الرخصة» opens `LicenceOfficeUI` for this job.
   - «بدء / إنهاء المناوبة».
   - «المهام»: the mission list.
   - «تقديم التقرير»: only shown when a mission is done or expired.
   - «الرتب»: info panel.
   - «الاستقالة»: confirm dialog. This also fixes the missing resign button noted in gameplay README 6.3.
4. **Accept** a mission (one active mission per player across all jobs) → the NPC line `mission_accept` → go. During the mission, field offers (taxi passengers, tow calls, delivery orders, urgent electrical faults) arrive **by radio from the same NPC**, shown as the usual call card with the NPC's name.
5. Field tasks pay on completion (server).
6. The **mission bonus** is paid only at **«تقديم التقرير»** at the NPC, within `report_window_s`, with company vehicles returned. Formula: `bonus = round(bonus_base × completed/total × quality_avg)`, or 0 if the mission failed or broke safety rules.
7. Missing the window → the bonus is lost and the mission closes as `unreported`.

**F8. Mission bonus**
| Symbol | Type | Range | Description |
|---|---|---|---|
| bonus_base | int | 150–800 (placeholder keys per job) | `activities.<job>.mission_bonus` / `shift_bonus` / `round` / `quota` / `route_bonus` / `line_bonus.<line>` |
| completed / total | float | 0–1 | Share of the mission's tasks done |
| quality_avg | float | 0.2–1.0 | Mean of the job's per-task quality (punctuality × comfort for the bus, temperature for delivery, integrity for trucks) |
| bonus | int | 0 – bonus_base × 1.3 (articulated bus) | Paid at the NPC |

- **Output range:** 0 when nothing was completed or on failure; at most bonus_base (× 1.3 for the articulated bus).
- **Worked example:** courier round bonus 200, 5 of 6 parcels delivered, quality 0.9 → round(200 × 0.833 × 0.9) = **150**.

**The NPCs:**

| Job | NPC | Role (shown) | Office / map icon | Position (calibrate) |
|---|---|---|---|---|
| Mechanic | المعلّم رابح | صاحب الورشة | Docklands Garage / mechanic | (1027, −7) |
| Taxi | سي كمال | مسؤول المحطة | City Taxi / taxi | (−72, 522) |
| Trucker | عمي سليمان | موزّع الحمولات | Truck depot / truck_depot | (1170, −304) |
| Factory worker | السيدة نادية | مسؤولة الإنتاج | Factory Docklands 1 / factory | (1426, 237) |
| Courier | السيدة فريدة | رئيسة قاعة الفرز | City Post / post_office | (−504, −548) |
| Garbage collector | عمي الطاهر | رئيس فرقة النظافة | Sanitation depot (proposed) / **new icon** | (1482, −147) |
| Bus driver | سي مراد | مراقب الحركة في المحطة | Bus terminal / bus_terminal | (96, 228) |
| Electrician | المهندس ياسين | مهندس المناوبة | Utility depot (proposed) / **new icon** | (182, 124) |
| Delivery rider | أمين | مسؤول الطلبيات | Delivery office (proposed) / **new icon** | (132, 644) |

**Missions by rank** are listed in each file's `npc.missions`, each with `min_rank`; locked missions are greyed with «تحتاج رتبة: …». Each job section below summarises them.

**Dialogue sample** (taxi, from `taxi.json`): «السلام! تحب تخدم طاكسي؟ لازم تعرف المدينة مليح.» → after the licence: «مبروك! السيارة الصفراء في الموقف. احترم الزبون وما تجريش بزاف.» → report: «الزبائن راضين عليك. هذي مكافأة الوردية.» The lines are short MSA with light Algerian dialect (WORLD_BIBLE 1 welcomes darija). The writer can polish them; the keys stay the same.

**UI (new screen, built from UI kit parts):** `NpcDialogUI`:
- A `Sheet` titled with name + role and a portrait (`UiKit.Photo` placeholder).
- A dialogue line (`BigLabel`).
- Menu buttons (`kit.button`).
- The mission list: `ListRow` per mission with title, sub text, and a «قبول» button or a lock with the needed rank.
- The report summary: tasks done, quality, bonus (`PriceLabel`), «استلام المكافأة».

Signals: `licence_requested`, `duty_requested`, `mission_accepted(id)`, `report_requested`, `resign_requested`, `close_requested`. Like `LicenceOfficeUI`, it displays state only and waits for `set_state()` or `fail(msg)`.

**Server checks:**
- NPC-S1: every NPC action requires the player's server position within `talk_radius_m` of the NPC.
- NPC-S2: one active mission per player.
- NPC-S3: the bonus is paid once per mission id, only via report, within the window.
- NPC-S4: the mission list is generated by the server per rank. A client cannot accept a mission it was not offered.

**Tests:**

| id | Case | Expected |
|---|---|---|
| NPC-01 | Talk from 4 m | Refused / no bubble |
| NPC-02 | Line by state (no licence / off duty / on duty / mission done) | Correct line key |
| NPC-03 | Accept a mission above rank | Refused, `refuse_rank` line |
| NPC-04 | Accept 2 missions (same or other job) | Second refused, `busy` |
| NPC-05 | Report before the mission is done | Report entry hidden |
| NPC-06 | Report after `report_window_s` | Bonus 0, outcome unreported |
| NPC-07 | Report twice | Bonus once |
| NPC-08 | Report with the company vehicle not returned | Refused: «أرجع المركبة أولاً» |
| NPC-09 | F8 example | 150 |
| NPC-10 | Resign from the NPC | Confirm → licence revoked, career kept |

---

## 3. Mechanic (`mechanic.json`, `mechanic_job.gd`)

**Licence:** «مكتب ورشة الميكانيك», Docklands Garage (1025.5, −8.7). Free (`fees.licence.mechanic`), no requirements. Duty at the same counter.

**Loop (workshop):**
1. Start duty at the office.
2. An NPC car appears on a free bay every 45–90 s (at most 3 waiting, patience 6 min). Its 1–2 faults are drawn by weight among the faults the player's rank allows.
3. Walk to the car → context button «إصلاح السيارة» → step overlay. This reuses the EMS hold-button overlay: hold 1.4 s per step, plus 1–2 decoys.
4. All faults done → pay + XP → the car drives off.

**Loop (tow / roadside, rank `mobile_mechanic`):** take the tow truck at the yard → call card «سيارة معطلة تحتاج القطر · 640 م» (accept within 30 s) → drive there → stop (≤ 1 m/s) within 6 m → hold 3 s «تحميل السيارة» → the car snaps onto the flatbed (no rope physics) → drive to the yard (≤ 2 m/s, 12 m radius) → pay. A roadside call is a street repair (tyre, battery or overheating) with pay × 1.2.

**Loop (player repair, rank `mechanic`):** a damaged player car within 6 m and stopped → «فاتورة إصلاح» → the mechanic picks an amount inside the band → the customer gets a dialog «الميكانيكي يطلب 7,000 دج لإصلاح سيارتك» (60 s) → on accept, the mechanic holds the repair (0.5 s per labour minute, max 20 s) → the server repairs the car and moves the money.

**NPC counter** «شباك الإصلاح الآلي»: always available. It costs `npc_price`, and the car is locked in the yard for `npc_wait_s`. Player mechanics are always cheaper or equal, and faster.

**Ranks**
| # | id | Title (m / f) | Unlocks |
|---|---|---|---|
| 0 | apprentice | متربص ميكانيك / متربصة ميكانيك | Bays, tyre, battery |
| 1 | helper | مساعد ميكانيكي / مساعدة ميكانيكية | Oil service, parts counter |
| 2 | mechanic | ميكانيكي / ميكانيكية | Brakes, dents, **player invoices** |
| 3 | mobile_mechanic | ميكانيكي متنقل / ميكانيكية متنقلة | Tow truck, tow + roadside calls (needs 15 repairs) |
| 4 | senior_mechanic | ميكانيكي أول / ميكانيكية أولى | Overheating, service van |
| 5 | diagnostician | تقني تشخيص / تقنية تشخيص | Diagnostic tool, engine faults (60 repairs) |
| 6 | body_specialist | مختص هياكل وطلاء / مختصة هياكل وطلاء | Full paint, heavy body |
| 7 | master_mechanic | معلّم ميكانيك / معلّمة ميكانيك | Mentor bonus, +10% quality (150 repairs) |
| 8 | workshop_foreman | رئيس الورشة / رئيسة الورشة | Assign cars, see workshop invoices |
| 9 | garage_manager | مدير الورشة / مديرة الورشة | Online appointed: price band (can only lower), hire/fire |

**Pay hooks:**
- `activities.mechanic.<fault>.pay|xp`
- `activities.mechanic.tow.pay|per_km|xp`
- `activities.mechanic.player_repair.xp`
- `prices.parts.*`
- `rates.mechanic.{npc_parts_markup, npc_labour_per_min, player_cap_mult, shop_cut}`
- `salaries.mechanic.<rank>`

**M1. NPC repair pay:** `pay = round(Σ_faults pay_f × rank_mult(r) × quality_mult)`. Example: brakes 420 at rank 2 (×1.10) with 1 wrong step (×0.8) → **370**. Range: 0.2 × 200 = 40 (battery, 4 wrong steps, rank 0) up to (850 + 700) × 1.45 = 2,248 (two top faults, rank 9).

**M2. Tow pay:** `pay = round((pay_tow + per_km × route_km) × rank_mult × time_mult)`, where `route_km = dist(pickup, yard) × 1.3 / 1000`. Example: 600 m straight → 0.78 km → (300 + 62) × 1.15 × 1.125 = **469**. Range over spawn 250–900 m: about 320 to 760 at rank 3. When late (×0.5): about 160 to 340.

**M3. Player repair invoice**
| Symbol | Type | Range | Description |
|---|---|---|---|
| h_engine, h_body | int | 0–100 | Server copy of the condition |
| flats | int | 0–4 | Flat tyres |
| price_full_c | int | `prices.parts.engine_full` 6000, `body_full` 4000; tyre 600 | Cost of replacing a fully broken part |
| full_labour_min_c | float | engine 30, body 25, tyre 4 | Minutes |
| parts_cost | int | 0–12,400 | Σ (1 − h/100) × price_full + flats × tyre |
| labour_min | float | 0–71 | Σ (1 − h/100) × full_labour + flats × 4 |
| npc_price | int | 0–17,630 | round(parts × 1.25 + labour × 30) |
| I | int | [parts_cost, npc_price × player_cap_mult] | Invoice chosen by the mechanic, clamped by the server |
| mechanic_net | int | 0 – (npc_price − parts) × 0.9 | round((I − parts) × (1 − shop_cut)) |

- **Output range:** I is bounded on both sides. If parts_cost is 0 (no damage), the invoice button is hidden.
- **Worked example:** engine 60, body 30, 1 flat.
  - parts = 0.4 × 6000 + 0.7 × 4000 + 600 = **5,800**
  - labour = 12 + 17.5 + 4 = **33.5 min**
  - npc_price = 7,250 + 1,005 = **8,255**; npc_wait = 60 + 33.5 × 8 = **328 s**
  - The mechanic asks 7,000 → mechanic gets (1,200 × 0.9) = **1,080**; money sink 5,800 + 120; the customer saves 1,255 and 5 minutes.

**Vehicles / tools:** `tow_truck` (flatbed, `mobile_mechanic`), `service_van` (`senior_mechanic`). The diagnostic tool is a perm, not an item.

**Failure cases:**
- NPC patience expires → the car leaves, no pay.
- Call offer expires, or `call_time_s` (600) runs out before attaching → the call fails.
- Time runs out after attaching → late multiplier.
- Customer declines or the invoice times out → nothing happens, and an audit line is written.
- Customer drives off mid-repair → repair cancelled, no money moves.
- Tow truck lost while loaded → the call is abandoned, and the NPC car is returned to the pool.

**Anti-cheat:** MECH-S1…S7 + SC1–SC12. The key ones:
- The invoice band comes from the **server's** condition copy.
- XP for player repairs requires ≥ 15% damage, with at most 3 per customer pair per hour.
- The manager can only lower the price cap.

**UI:**
- Licence office screen (UI kit `LicenceOfficeUI`, `duty_here: true`).
- Bay markers and a context button «إصلاح السيارة».
- Step overlay = EMS treatment overlay (`jobs_hud`).
- Call card = EMS call card with a tow icon.
- Invoice: new small `Sheet` with an amount slider showing min / NPC price and «إرسال الفاتورة». The customer side is `Host.confirm()`.
- NPC counter: `Host.confirm()` showing price and wait, then a HUD chip «سيارتك جاهزة بعد 05:28».
- Toasts through `ui_host.toast`.

**Tests**
| id | Case | Expected |
|---|---|---|
| MECH-01 | Licence at office / away from office | OK / NOT_AT_POINT |
| MECH-02 | Apprentice offered faults | Only tyre_change / battery |
| MECH-03 | Full repair, 0 / 1 / 5 wrong steps | Pay ×1 / ×0.8 / ×0.2, XP unchanged |
| MECH-04 | Step held 1.0 s with hold 1.4 | Refused |
| MECH-05 | NPC patience expiry | Car removed, no pay, slot freed |
| MECH-06 | Retainer with 0 tasks in the period | 0 paid; 1 task → salary paid |
| MECH-07 | Tow at rank 2 | Vehicle refused (`tow_truck` min mobile_mechanic) |
| MECH-08 | Attach at 7 m or at 3 m/s | Refused; at 5 m, 0.5 m/s, 3 s → loaded |
| MECH-09 | Tow delivered late | ×0.5, no bonus |
| MECH-10 | Invoice above NPC price / below parts | Clamped to the band |
| MECH-11 | Customer declines | No wallet change, audit line written |
| MECH-12 | 4th XP repair for the same customer within 1 h | Money OK, XP 0 |
| MECH-13 | Invoice on an undamaged car | Button hidden / server BAD_VALUE |
| MECH-14 | NPC counter worked example | 8,255 DZD, wait 328 s |
| MECH-15 | Off duty mid-tow | Call abandoned, truck despawns after exit |
| MECH-16 | Promotion to mobile_mechanic at 350 XP with 14 repairs | Not promoted; 15 → promoted |

---

## 4. Taxi driver (`taxi.json`, `taxi_job.gd`)

**Licence:** «مكتب سيارات الأجرة», City Taxi Midtown (−74.1, 520.7). Requirements (shown, not enforced yet): driving licence, and a clean record of road offences. Duty at the office.

**Loop:**
1. Duty on → take a company taxi at the company car park.
2. An offer card appears every 25–60 s: «زبون في محطة الحافلات · 1.4 كم» (25 s to accept). From rank `driver`, street hails also appear 60–200 m away while the roof light is free.
3. Drive to the pickup, stop within 12 m (≤ 1.5 m/s) → the NPC boards in 2.5 s → the meter starts.
4. Drive to the destination door (any icon building, or a random home). The HUD meter shows fare and comfort live.
5. Stop within 15 m → the passenger pays fare + tip → the next offer comes.

**Comfort** (start 100):
- −15 per collision with impulse > 1500.
- −1.5/s above 19.5 m/s.
- −4 per hard brake (> 8 m/s²).
- At < 20 the passenger asks to stop and pays half the fare so far, with no tip.
- Premium passengers: penalties ×1.5.

**Collective taxi** (rank 5): a fixed line between two stands (bus ↔ station, bus ↔ hospital), up to 4 NPC seats at a fixed `seat_fare`. It departs when 2 seats are filled or after 90 s.

**Player passengers** (rank 2): a real player boards → the meter runs on server distance → at drop-off the passenger confirms the server fare. The driver cannot type a price. A 10% company cut goes to the sink.

**Ranks**
| # | id | Title (m / f) | Unlocks |
|---|---|---|---|
| 0 | trainee_driver | سائق أجرة متربص / سائقة أجرة متربصة | Taxi, nearby stands, trips ≤ 1.5 km |
| 1 | driver | سائق أجرة / سائقة أجرة | Street hails, ≤ 3 km |
| 2 | licensed_driver | سائق أجرة معتمد / سائقة أجرة معتمدة | Player fares, central station stand |
| 3 | senior_driver | سائق أجرة أول / سائقة أجرة أولى | Hospital stand, no distance limit (40 fares) |
| 4 | city_expert | سائق خبير بالمدينة / سائقة خبيرة بالمدينة | Rural fares, tip +5% |
| 5 | collective_driver | سائق أجرة جماعية / سائقة أجرة جماعية | Collective taxi (120 fares) |
| 6 | premium_driver | سائق سيارة فاخرة / سائقة سيارة فاخرة | Premium car, fares ×1.6 (avg comfort ≥ 85) |
| 7 | instructor | مدرّب السائقين / مدرّبة السائقين | Mentor bonus +10% |
| 8 | dispatcher | مسؤول التوزيع / مسؤولة التوزيع | Dispatch player taxi requests (online) |
| 9 | company_manager | مدير شركة الأجرة / مديرة شركة الأجرة | Online appointed, hire/fire |

**Pay hooks:**
- `activities.taxi.fare.{flag_fall, per_km, per_wait_min, xp, xp_per_km}`
- `activities.taxi.collective.{seat_fare, xp_per_leg}`
- `rates.taxi.company_cut`
- `salaries.taxi.<rank>`

**T1. Fare**
| Symbol | Type | Range | Description |
|---|---|---|---|
| d_driven | float m | ≥ 0 | Integrated from server-accepted positions |
| d_straight | float m | 400 – ~3,500 (city) | Pickup → destination |
| road_factor, detour_cap | float | 1.3, 1.15 | Allowed route length = d_straight × 1.495 |
| d_bill | float m | 0 – 1.495 × d_straight | min(d_driven, d_straight × 1.495) |
| t_wait_min | float | 0–2 | Stopped time with the passenger aboard, capped at 120 s |
| fare | int | 100 + … | round(flag 100 + 100 × d_bill/1000 + 10 × t_wait_min) |

- **Output range:** min 100 (flag fall only), max ≈ 100 + 100 × 5.2 + 20 ≈ **640** for a 3.5 km trip.
- **NPC pay:** `pay = round(fare × rank_mult × comfort_mult) + tip`, where `comfort_mult = comfort ≥ 50 ? 1 : 0.5 + comfort/100` (range 0.7–1, continuous at 50).
- **Tip:** `round(fare × 0.25 × (comfort − 70)/30)` when comfort ≥ 70 and on time.
- **Worked example:** straight 1,400 m, driven 2,000 m (allowed 2,093 → billed 2.0 km), wait 30 s.
  - fare = 100 + 200 + 5 = **305**
  - rank `driver` ×1.05, comfort 85 → tip = 305 × 0.25 × 15/30 = 38 → **pay 358**.
- **Hourly estimate (rank 0):** ~15 trips × ~290 + retainer 1,800 ≈ 6,100/h.

**Vehicles:** `taxi_city` (3 seats), `collective_taxi` (4), `premium_car` (3). All are company vehicles, on duty only.

**Failure cases:**
- Offer expires.
- Passenger patience (180 s) runs out before pickup.
- Comfort < 20 → angry exit, half pay.
- Driver gets out or swaps cars with a passenger aboard → passenger leaves, fare 0.
- Off duty → trip abandoned.
- Player passenger refuses the fare → no money moves, audit line written (an RP dispute for police / City Hall).

**Anti-cheat:** TAXI-S1…S7. Circling does not pay (d_bill cap). Drop-off faster than trip_m / 30 is refused. Collision events come from the server snapshot. Player fares are computed and confirmed by the server, with XP capped at 2 per pair per hour.

**UI:**
- LicenceOfficeUI.
- Offer card = EMS call card (accept/decline).
- **Meter chip** (new HUD element under the job chip): «العداد 305 دج · 2.0 كم · راحة الراكب ●●●●○».
- Comfort warnings as toasts («الراكب منزعج من السرعة»).
- Player fare: `Host.confirm()` on the passenger's screen.
- Collective: a seats chip «2/4».

**Tests**
| id | Case | Expected |
|---|---|---|
| TAXI-01 | Trainee offered a 2 km trip | Never (max 1,500) |
| TAXI-02 | Pickup at 2 m/s | Refused; at 1 m/s for 2.5 s → boarded |
| TAXI-03 | Worked fare example | 305; pay 358 |
| TAXI-04 | Drive 6 km for a 1.4 km trip | Billed 2,093 m |
| TAXI-05 | Wait 5 minutes stopped | Billed 2 minutes |
| TAXI-06 | 6 collisions → comfort 10 | Angry exit at the next stop, half fare, no tip |
| TAXI-07 | Comfort 60, on time | Tip 0, comfort_mult 1 |
| TAXI-08 | Drop-off faster than trip_m / 30 | Refused, flagged |
| TAXI-09 | Collective departs with 1 seat before 90 s | No; at 90 s → yes |
| TAXI-10 | Premium offer in a normal taxi | Never |
| TAXI-11 | Player fare above the cap / driver-typed price | Impossible: server fare only |
| TAXI-12 | Passenger refuses | No wallet change, audit |
| TAXI-13 | Off duty with a passenger | Passenger leaves, pay 0 |
| TAXI-14 | Promotion to senior_driver with 39 fares | Blocked until 40 |

---

## 5. Truck driver (`trucker.json`, `trucker_job.gd`)

**Licence:** «مكتب مستودع الشاحنات», Docklands Truck Depot (1172.5, −307.6). Driving licence shown, not enforced (a heavy licence can gate rank 3+ later). Duty at the dispatch counter.

**Loop:**
1. Duty on → contract board «لوحة العقود»: 5 offers (refresh 180 s, at least 2 for your rank), each showing cargo, from → to, distance, estimated pay and a time limit if any.
2. Accept → take the matching truck at the yard (each cargo needs its exact vehicle).
3. Drive to the origin → stop (≤ 0.5 m/s) in the zone → hold 6 s «تحميل».
4. Drive to the destination, protecting cargo integrity.
5. Hold 6 s «تفريغ» → pay + XP → return the truck or take another contract.

**Places:**
- Depot, port.
- The side-job depots (farm market, timber depot, ore depot, fish depot).
- The factory.
- 3 warehouses (destinations only).
- 6 listed shops (the loader may append the other 12).
- 4 fuel stations, 2 car dealers.

**Cargo**
| id | Arabic | Truck | Min rank | Route | Fragility | Fail below |
|---|---|---|---|---|---|---|
| general | بضائع عامة | van | trainee | depot/warehouses → shops | 1.0 | 0.30 |
| food | مواد غذائية (مهلة) | box_truck | light_driver | factory/warehouse → shops | 1.2 | 0.35 |
| produce | محاصيل فلاحية | flatbed | medium_driver | farm market → factory/shops | 1.1 | 0.35 |
| timber | خشب | flatbed | medium_driver | timber depot → factory/port | 0.6 | 0.20 |
| ore | خام المعادن | tipper | heavy_driver | ore depot → port/factory | 0.4 | 0.15 |
| container | حاوية | container_truck | semi_driver | port → warehouses | 0.8 | 0.25 |
| fresh_fish | سمك طازج (مهلة) | reefer | reefer_driver | fish depot → factory/shops | 1.0 | 0.30 |
| fuel | وقود (خطرة) | fuel_tanker | tanker_driver | port → fuel stations | 1.5 | 0.40 + spill fine |
| cars | سيارات جديدة | car_carrier | carrier_driver | port → dealers | 1.8 | 0.50 |

**Ranks:**

| # | id | Title (m / f) | Unlocks |
|---|---|---|---|
| 0 | trainee | سائق متربص / سائقة متربصة | Van, general goods |
| 1 | light_driver | سائق شاحنة خفيفة / سائقة شاحنة خفيفة | Box truck, food |
| 2 | medium_driver | سائق شاحنة متوسطة / سائقة شاحنة متوسطة | Flatbed, timber, produce |
| 3 | heavy_driver | سائق شاحنة ثقيلة / سائقة شاحنة ثقيلة | Tipper, ore (20 deliveries) |
| 4 | semi_driver | سائق شاحنة بمقطورة / سائقة شاحنة بمقطورة | Containers |
| 5 | reefer_driver | سائق شاحنة مبردة / سائقة شاحنة مبردة | Reefer, fresh fish |
| 6 | tanker_driver | سائق صهريج / سائقة صهريج | Fuel (80 deliveries, avg integrity ≥ 85%) |
| 7 | carrier_driver | سائق ناقلة سيارات / سائقة ناقلة سيارات | Car carrier |
| 8 | fleet_supervisor | مشرف الأسطول / مشرفة الأسطول | Convoy contracts (online, +10%) |
| 9 | depot_manager | مدير مستودع الشاحنات / مديرة مستودع الشاحنات | Online appointed, hire/fire |

**Pay hooks:**
- `activities.trucker.<cargo>.{pay, per_km, xp}`
- `activities.trucker.xp_per_km`
- `fees.fine.fuel_spill`
- `fees.deposit.<truck>`
- `salaries.trucker.<rank>`

**TR1. Integrity:** each hit does `dI = max(0, impulse − 2000)/40000 × fragility`; a rollover costs −0.5.
`integrity_mult = I ≥ 0.98 ? 1 : (I < fail ? 0 → contract fails : (I − fail)/(1 − fail))`

| Symbol | Type | Range | Description |
|---|---|---|---|
| impulse | float N·s | 0–∞ | Per collision (server snapshot) |
| fragility | float | 0.4–1.8 | Per cargo |
| I | float | 0–1 | Integrity, starts at 1 |
| fail | float | 0.15–0.5 | Per cargo |
| integrity_mult | float | 0–1 | Pay multiplier |

- **Output range:** bounded [0, 1]. There is a step at 0.98 (forgives scratches).

**TR2. Pay:** `pay = round((pay_c + per_km_c × route_km) × rank_mult × integrity_mult × time_mult)`, where `route_km = dist2d × 1.3 / 1000`.
- **Worked example:** general goods, depot → Shop Kyoto: 1,008 m straight → 1.311 km → base 250 + 197 = 447.
  - Two hits (12,000 and 6,000) → I = 1 − 0.25 − 0.10 = 0.65 → mult (0.65 − 0.3)/0.7 = 0.5 → **pay 223**.
  - With a clean drive: **447**. t_min = 1311/30 = 44 s.
- **Range:** a 600 m minimum route as a trainee pays ≈ 367. A port → dealer car run (~1.3 km straight, rank 7) pays ≈ (560 + 405) × 1.35 ≈ 1,300. Failure pays 0.
- **Hourly estimate (rank 0):** ~8–9 runs × ~450 + retainer ≈ 5,800/h.

**Failure cases:**
- Integrity below `fail` → immediate failure (toast «الحمولة تالفة»), pay 0, XP 0. Fuel also gets the spill fine (later: a civil-protection call).
- Swapping trucks / leaving the truck too long / going off duty → abandoned, with a 60 s cooldown before the next accept.
- Timed cargo late → ×0.5.
- Board reroll spam → limited to one refresh every 180 s.

**Anti-cheat:** TRK-S1…S6. Offers are server-generated per player, route_m comes from data, t_min is enforced, integrity is computed from the server snapshot, and there is one contract at a time.

**Link with side jobs (phase 2):** side-job sales raise the depot's stock. Contracts from that depot are offered only while stock ≥ one load, and each delivery consumes it. This creates the WORLD_BIBLE 8 economic chain without changing the loop.

**UI:**
- LicenceOfficeUI.
- **Contract board**: `Sheet` with 5 `ListRow`s (cargo icon, «خشب · مستودع الخشب ← المصنع», sub «1.3 كم · ~620 دج · بلا مهلة», trailing «قبول» button; locked rows greyed with «رتبة: سائق شاحنة متوسطة»).
- Cargo chip «الحمولة 65% · إلى متجر كيوتو 820 م».
- Map marker for the destination; toasts for hits («-10% حمولة»).

**Tests**
| id | Case | Expected |
|---|---|---|
| TRK-01 | Board for a trainee | Only `general` offers, ≥ 2 |
| TRK-02 | Accept 2 contracts | Second refused |
| TRK-03 | Load with the wrong truck | Refused |
| TRK-04 | Load while moving at 1 m/s | Refused |
| TRK-05 | Worked example with 2 hits | 223 |
| TRK-06 | Hit below `fail` | Fails immediately, pay 0 |
| TRK-07 | Fuel spill | Fail + fine debited |
| TRK-08 | Deliver faster than t_min | Refused, flagged |
| TRK-09 | Food late | ×0.5 |
| TRK-10 | Take another truck mid-contract | Abandoned |
| TRK-11 | Refresh the board twice within 180 s | Second ignored |
| TRK-12 | tanker_driver promotion with avg integrity 80 | Blocked |

---

## 6. Factory worker (`factory_worker.json`, `factory_job.gd`). Only one job (owner)

**Licence:** «مكتب المصنع», Factory Docklands 1 (1424, 234.5). The licence and duty go through the NPC السيدة نادية. Stations sit in the yard until the interior exists.

**NPC missions:** food quota (trainee) · wood quota (operator) · metal quota (machine_operator) · forklift shift (rank 3) · QC shift (rank 4) · maintenance shift (rank 5) · cannery quota (rank 6). Report → quota bonus.

**Cycle (one unit):**
1. «رصيف المواد الخام»: hold 2 s → carry the raw material on foot.
2. Machine for the line: a needle sweeps (1.6 s); tap in the green zone 2–3 times. Perfect = 1.0, green = 0.8, a miss means retry; 3 misses scrap the unit.
3. QC: the unit shows a defect or not; tap «قبول» / «رفض». A correct reject pays a bonus; a wrong accept ships the unit at quality 0.5.
4. Packing: hold 2 s.
5. Output dock: hold 1 s → pay.

Every 4 shipped units form a pallet, which a forklift (rank 3) moves to the loading dock for a bonus. Machines break down (4% per unit); a maintenance tech fixes them with steps, and single-player auto-fixes after 90 s. Shift quota: 20 units in 30 minutes → quota bonus.

**Lines:**
- Food packing: trainee.
- Furniture (wood): operator.
- Metal parts: machine_operator, 3 taps.
- Cannery: line_lead, 3 taps.

**Ranks:**

| # | id | Title (m / f) | Unlocks |
|---|---|---|---|
| 0 | trainee | عامل متربص / عاملة متربصة | Food packing |
| 1 | operator | عامل إنتاج / عاملة إنتاج | Wood line |
| 2 | machine_operator | مشغّل آلة / مشغّلة آلة | Metal line |
| 3 | forklift_operator | سائق رافعة شوكية / سائقة رافعة شوكية | Forklift pallets (60 units) |
| 4 | quality_inspector | مراقب الجودة / مراقبة الجودة | QC station bonus |
| 5 | maintenance_tech | تقني صيانة / تقنية صيانة | Machine repairs (200 units) |
| 6 | line_lead | مسؤول خط الإنتاج / مسؤولة خط الإنتاج | Cannery, bigger quota |
| 7 | team_lead | رئيس فريق / رئيسة فريق | Mentor bonus |
| 8 | shift_supervisor | مشرف الوردية / مشرفة الوردية | Team quota (online) |
| 9 | plant_manager | مدير المصنع / مديرة المصنع | Online appointed |

**Pay hooks:**
- `activities.factory_worker.{food_pack, wood, metal, cannery, qc_reject, pallet, repair, quota}.pay|xp`
- `salaries.factory_worker.<rank>`

**FW1. Unit pay:** `pay = round(base_line × rank_mult × quality)`, where `quality = max(0.3, acc) × (defect_shipped ? 0.5 : 1)` and `acc = (perfect × 1.0 + green × 0.8)/taps`.

| Symbol | Type | Range | Description |
|---|---|---|---|
| base_line | int | 60–95 | Per line |
| acc | float | 0.8–1.0 for a completed unit | Tap accuracy (misses only retry) |
| quality | float | 0.4–1.0 | 0.4 = acc 0.8 with a defect shipped |
| pay | int | 24 – 138 | DZD per unit |

- **Worked example:** food pack, rank 0, 1 perfect + 1 green → acc 0.9 → **54**.
- **Hourly estimate:** cycle ~45 s (min 18 s enforced) → 80 units × ~58 + retainer + pallets ≈ 6,000/h.

**Failure cases:**
- 3 misses → unit scrapped (no pay, raw material consumed).
- Machine breakdown blocks the line until fixed.
- Walking away with a carried unit for more than 40 m → unit dropped.
- Off duty → carried unit lost.

**Anti-cheat:** FAC-S1…S6. Steps must follow in order per unit uid, the needle phase is server-seeded, a cycle cannot be faster than 18 s, and the forklift stays inside the yard box.

**UI:**
- NpcDialogUI → LicenceOfficeUI.
- **Timing bar overlay** (new, small: bar + needle + green band, drawn in `jobs_hud` beside the step overlay).
- QC two-button dialog (`Host.confirm` styled «قبول / رفض» with a defect icon).
- Quota chip «الحصة 12/20 · 14:10».

**Tests:**

| id | Case | Expected |
|---|---|---|
| FAC-01 | Skip QC | Ship refused |
| FAC-02 | Two units carried | Refused |
| FAC-03 | 3 misses | Scrapped |
| FAC-04 | Worked example | 54 |
| FAC-05 | Defect accepted | Quality ×0.5 |
| FAC-06 | Cycle in 10 s | Refused |
| FAC-07 | Forklift leaves the yard | Despawns |
| FAC-08 | Breakdown blocks the line; repair by a rank-5 tech | Unblocked + pay |
| FAC-09 | Quota 20 in 30 minutes | Bonus once |
| FAC-10 | Trainee on the metal machine | Refused |

---

## 7. Courier / postman (`courier.json`, `courier_job.gd`). Fits the plan (post office exists)

**Licence:** «شباك مكتب البريد», City Post (−506.8, −550.2) (interior planned "yes"). Duty at the same counter.

**Loop:**
1. Duty on → parcel shelf: start a round (4–14 parcels by rank, loading 0.8 s per parcel).
2. Take the scooter (or the van from rank 2) → numbered markers.
3. Park within 30 m → walk to the door (2.5 m) → hold 1.5 s «تسليم الطرد». Registered mail waits for an NPC at the door (4 s).
4. All delivered (or time over) → round bonus → return the vehicle.

**Parcel kinds:**
- Standard.
- Big: van only.
- Express: has its own limit.
- Registered.
- Fragile: 2 vehicle hits break it.

Rural rounds (rank 6) go to the farm office, logging camp, mine office and side depots, with extra pay per km.

**Ranks:**

| # | id | Title (m / f) | Unlocks |
|---|---|---|---|
| 0 | trainee | موزع متربص / موزعة متربصة | Scooter, 4 parcels ≤ 800 m |
| 1 | courier | موزع طرود / موزعة طرود | 6 parcels ≤ 1.5 km |
| 2 | van_courier | موزع بشاحنة صغيرة / موزعة بشاحنة صغيرة | Van, 10 parcels, big parcels |
| 3 | express_courier | موزع البريد السريع / موزعة البريد السريع | Express (60 parcels) |
| 4 | registered_mail | موزع البريد المضمون / موزعة البريد المضمون | Registered |
| 5 | senior_courier | موزع أول / موزعة أولى | 14 parcels, fragile |
| 6 | rural_courier | موزع الأرياف / موزعة الأرياف | Rural rounds (250 parcels) |
| 7 | route_planner | مخطط الجولات / مخططة الجولات | +15% round bonus for an optimal order |
| 8 | dispatch_head | رئيس مصلحة التوزيع / رئيسة مصلحة التوزيع | Player parcels (online) |
| 9 | postmaster | مدير مكتب البريد / مديرة مكتب البريد | Online appointed |

**Pay hooks:**
- `activities.courier.{standard, big, express, registered, fragile, round}.pay|xp`
- `activities.courier.rural.per_km`
- `salaries.courier.<rank>`

**C1. Round pay:** `Σ round(base_kind × rank_mult) + round(round_bonus × delivered/size × time_mult)`, with `t_limit = 120 + Σleg/9 + 25 × parcels`.
- **Worked example:** courier (rank 1, ×1.05), 6 standard parcels (6 × 84 = 504), legs 4,200 m → t_limit 737 s, used 516 s (70%) → bonus 200 × 1.075 = 215 → **719**.
- **Range for a 6-parcel round:** 504 + 0 (all late and none delivered → 0) up to 504 + 250.
- **Hourly estimate:** ~5–6 rounds/h ≈ 4,000 + retainer 1,980 ≈ 6,000/h.

**Failure cases:**
- Fragile parcel broken → that parcel pays 0.
- Express late → ×0.5.
- Round time over → the remaining parcels can still be delivered without bonus, until the vehicle is returned.
- Off duty / vehicle lost → delivered parcels are kept, the rest are cancelled.

**Anti-cheat:** COU-S1…S5. Rounds are server-generated, the door radius uses server positions, the minimum time between drops is leg/30, and the round bonus is paid once.

**UI:**
- LicenceOfficeUI.
- Round chip «الطرود 3/6 · 08:12».
- Numbered map markers.
- Context button «تسليم الطرد».
- Round summary `Host.alert` at the end.

**Tests:**

| id | Case | Expected |
|---|---|---|
| COU-01 | Trainee round size and distance | 4 parcels ≤ 800 m |
| COU-02 | Drop from inside the vehicle | Refused |
| COU-03 | Drop at the wrong door | Refused |
| COU-04 | Worked example | 719 |
| COU-05 | Fragile, 2 hits | Parcel fails, round continues |
| COU-06 | Big parcel on a scooter | Never generated |
| COU-07 | Two drops 600 m apart within 5 s | Second refused |
| COU-08 | Bonus claimed twice | Once |

---

## 8. Farmer (`farmer.json`, `farm_job.gd`). Side

**Licence:** «مكتب مزارع توسكانا» (2140, 560). The office gives the licence, **rents plots** (`fees.plot_rent.farmer`) and lends vehicles (with a deposit). **Seeds are bought and the harvest is sold at «سوق الفلاحة»** (Trade Yard, 1530, 100), per the owner's decision.

**Plot loop** (32 arable plots from `zones.json`, 130 × 90 m):
1. Rent a plot (max 1 / 1 / 2 / 2 / 3 by tier). It is released after 1 h without progress.
2. Plough: drive the tractor over the plot until coverage ≥ 85% (10 m cells, counted by the server from positions).
3. Sow: needs one seed bag for that crop (bought at the market) and a second coverage pass.
4. Water: hold 6 s at the plot valve. A second watering between 30–70% of growth gives +20% yield (tier 1).
5. Wait `grow_s`, on server time: wheat 20 min, potatoes and onions 25, tomatoes 30, watermelon 35. Ripe plots glow on the map.
6. Harvest pass → crates go into the tractor trailer (20), the pickup (30), or the combine for wheat (+25%). Leftovers stay on the plot.
7. Drive to the market → «بيع المحصول» (F6 + F7 for tomatoes and watermelon).
8. Ripe and not harvested for 2 h → withered (yield ×0.3). Harvested → fallow for 10 minutes → free.

**Harvest-field loop** (15 public fields, with crops such as olives, wheat and onions): each field has 6 sections × 4 crates. Pick on foot: hold 3 s → 1 crate in hand → load into your vehicle within 15 m. A section respawns after 15 minutes. Olives need tier 3.

**Tiers:** novice (1 plot, small tractor, wheat/potatoes, field picking) · farmer (onions/tomatoes, pickup, second watering) · skilled_farmer (2 plots, big tractor, watermelon) · expert_farmer (combine, olives) · estate_owner (3 plots, improved seeds +15%).

**Pay hooks:**
- `prices.crops.*`, `prices.seeds.*`, `prices.items.ice_crate`
- `caps.farmer.crops.{soft 120, hard 240, market_ref 600}`
- `fees.plot_rent.farmer`, `fees.deposit.*`
- `activities.farmer.*.xp`

**FA1. Yield:** `crates = floor(base_yield × water_mult × seed_mult × combine_mult)`.

| Symbol | Type | Range | Description |
|---|---|---|---|
| base_yield | int | 14–24 | Per crop |
| water_mult | float | 1.0 / 1.2 | Second watering |
| seed_mult | float | 1.0 / 1.15 | Improved seeds |
| combine_mult | float | 1.0 / 1.25 | Wheat with the combine |
| withered | float | ×0.3 | If left over 2 h |
| crates | int | 4–41 | Result |

- **Output range:** min floor(14 × 0.3) = 4 (withered watermelon), max floor(24 × 1.2 × 1.15 × 1.25) = 41 (wheat).
- **Worked example:** wheat with a second watering → 28 sacks × 70 = 1,960 gross (no saturation). Minus seeds 300 and rent 200 → **1,460 net** for about 10 minutes of active work, plus the growth wait. With market saturation at 0.75: 1,372 − 500 = 872.

**Failure cases:**
- Plot released on idle.
- Crop withered.
- Wrong crop for the tier.
- No seed bag.
- Tractor lost → deposit kept, cargo lost.
- Over the hard cap → sale refused («بلغت الحد اليومي للبيع»).

**Anti-cheat:**
- FARM-S1…S6. Only the claim owner can act on a plot.
- Coverage comes from server samples.
- Growth uses server time. Single-player uses a capped wall clock, so a clock change cannot give more than one cycle.
- Crates carry provenance; seeds are paid before they are minted.

**UI:**
- LicenceOfficeUI, plus a **plot rental sheet**: `Sheet` + `ListRow` per free plot with distance, a «استئجار» button and a map pin.
- **Market sheet** (shared side-depot sell screen, see 12.1) with a «شراء البذور» tab.
- Coverage progress chip «الحرث 62%».
- Plot state chip «قمح · ينضج بعد 12:40».
- Map: owned plots in gold, ripe plots pulsing.

**Tests:**

| id | Case | Expected |
|---|---|---|
| FARM-01 | Rent a 2nd plot as novice | Refused |
| FARM-02 | Sow without a seed bag | Refused |
| FARM-03 | Coverage 80% | Not ploughed; 85% → ploughed |
| FARM-04 | Another player ploughs your plot | Refused |
| FARM-05 | Harvest before grow_s | Refused |
| FARM-06 | Second watering at 20% growth | Refused (window 30–70%) |
| FARM-07 | Ripe + 2 h | Withered ×0.3 |
| FARM-08 | Worked example | 28 sacks, 1,460 net |
| FARM-09 | Sell unit 121 / unit 241 of the day | Half price / refused |
| FARM-10 | Harvest-field section picked twice within 15 minutes | Empty |
| FARM-11 | Farming while on duty in a faction | Refused |
| FARM-12 | Sell 10 s after harvest, 800 m away | Refused (travel plausibility) |

---

## 9. Logger (`logger.json`, `logging_job.gd`). Side

**Licence:** «مخيم الحطابين - الغابة السوداء» (2080, −620). Tools are bought at the camp. **Sells at «مستودع الخشب»** (1560, −50).

**Loop:**
1. Take the forest pickup (6 logs).
2. Pick a marked tree (≤ 400 fell-able nodes within 60 m of the dirt tracks).
3. «قطع الشق» (hold 2 s) → «القطع الخلفي» (hold 3 s) → the tree falls (2 s). Standing in the fall zone (14 × 3 m) costs a 20 s stun and a warning.
4. «تقطيع» 1.5 s per log (3–5 logs for pine, 5–7 for cedar).
5. Carry 1 log at a time (walk ×0.6) to the vehicle within 8 m. The log truck's crane loads from 12 m.
6. Sell at the timber depot.

The stump regrows in 40 minutes (20 minutes if replanted by a forester). The cork oak is not felled: strip cork in 4 s, and the bark regrows in 60 minutes. The axe is ×1.5 slower than the chainsaw.

**Tiers:** novice (axe, pine, pickup) · logger (chainsaw) · skilled_logger (cedar, 16-log crane truck) · forester (replanting, cork) · master_logger (+10% quality, +25% daily cap).

**Pay hooks:**
- `prices.timber.{log_pine 45, log_cedar 75, cork 120}`
- `prices.tools.{axe, chainsaw}`
- `caps.logger.timber.{150, 300, 800}`
- `fees.deposit.{forest_pickup, log_truck}`

**Hourly estimate:** pickup: 6 logs × 45 per ~3.5 minutes ≈ 4,600/h (tier 0). Crane truck ≈ 11–12k/h before caps (known overshoot, §2.3).

**Failure cases:**
- Tree claimed by another player (60 s lock).
- Node respawning.
- Vehicle full.
- Fall-zone stun.
- No tool / wrong tier for cedar.
- Cap reached.

**Anti-cheat:** LOG-S1…S5. Holds are checked against the tool multiplier. Log uids are minted per buck up to the rolled count. Loading needs the vehicle nearby. Sales go through caps and the travel check.

**UI:**
- Licence screen.
- Tool shop sheet (`ListRow` + buy, `kit.money`).
- Step hold overlay.
- Fall-direction arrow decal on the ground (3D, not UI).
- Cargo chip «جذوع 4/6».
- Shared depot sell sheet.

**Tests:**

| id | Case | Expected |
|---|---|---|
| LOG-01 | Cedar as novice | Refused |
| LOG-02 | Axe hold 2.5 s on a 3 s step | Refused (needs 4.5 × 0.9) |
| LOG-03 | Buck more logs than rolled | Refused |
| LOG-04 | Load a 7th log into the pickup | Refused |
| LOG-05 | Tree respawn | 2,400 s; replanted 1,200 s |
| LOG-06 | Stand in the fall zone | 20 s stun |
| LOG-07 | Cork twice within 60 minutes | Refused |
| LOG-08 | F6 worked example | 490 DZD for 20 logs |
| LOG-09 | Claim lock against a second player | Greyed for 60 s |

---

## 10. Miner (`miner.json`, `mining_job.gd`). Side

**Licence:** «مكتب منجم كورنوال» (2820, −60). **The safety helmet is required** inside the pit (bought at the office, enforced on every action). **Sells at «مستودع المعادن»** (1625, 40).

**Loop:**
1. Helmet on, take the mine pickup (8 sacks).
2. Go down to a bench node. Strike mini-game: a crack glows for 0.5 s at random gaps; a tap in the glow is a full hit, outside it 0.4. Hits needed: limestone 6, iron 8, phosphate 8, copper 10, with the jackhammer ×0.6.
3. Sacks drop as progress fills (limestone 3–5, iron 2–4, phosphate 3–4, copper 2–3).
4. Carry 1 sack at a time to the vehicle.
5. Sell at the ore depot. Nodes respawn after 15 minutes.
6. Foreman: 3% chance per node spawn of a gold vein on the deepest bench (1 sack).
7. Blaster: places a charge (5 s hold, 600 DZD) on a rich vein; after a 10 s fuse, if **no player** is within 25 m, it yields 12 sacks. Cooldown 20 minutes; the blast is cancelled if someone is inside.

**Tiers:** novice (pickaxe, limestone/iron, pickup) · miner (phosphate, lower benches) · skilled_miner (jackhammer, copper, 20-sack tipper) · foreman (gold chance) · blaster (blasting).

**Pay hooks:**
- `prices.ore.{limestone 25, iron_ore 70, phosphate 85, copper_ore 110, gold_ore 600}`
- `prices.tools.{helmet, pickaxe, jackhammer, blast_charge}`
- `caps.miner.ore.{140, 280, 900}`, `caps.miner.gold.{4, 8, 20}`

**MI1. Hits needed:** `hits = ceil(node.hits × tool.hits_mult)`; progress per tap = 1 (glow) or 0.4 (outside). Range: limestone with the jackhammer = 4 taps (perfect) up to copper with the pickaxe = 25 taps (all weak).
**Hourly estimate:** pickup ≈ 6,400/h; tipper ≈ 11–12k/h before caps (known overshoot).

**Failure cases:**
- No helmet («ارتدِ خوذة السلامة»).
- Bench not allowed for the tier.
- Node respawning or claimed.
- Blast cancelled (player inside the radius).
- Gold over its tiny cap.

**Anti-cheat:** MIN-S1…S5. The glow schedule is server-seeded and scored server-side, taps are capped at 4/s, the gold roll happens once per spawn, and the evacuation check uses all players' server positions.

**UI:**
- Licence screen with the helmet requirement row (`requirements[]`, `met` false until bought).
- Tool shop.
- **Strike overlay** (glow ring on the node + tap button; reuses the timing-bar code).
- Blast countdown chip «تفجير بعد 07 · ابتعد 25 م».
- Shared depot sell sheet.

**Tests:**

| id | Case | Expected |
|---|---|---|
| MIN-01 | Strike without a helmet | Refused |
| MIN-02 | Copper as miner | Refused |
| MIN-03 | 10 taps/s | Excess dropped |
| MIN-04 | Jackhammer limestone | 4 perfect taps |
| MIN-05 | Gold rolled at spawn, not per hit | Deterministic for a seed |
| MIN-06 | Blast with a player at 20 m | Cancelled, cooldown halved |
| MIN-07 | Gold sale #9 in 24 h | Refused |
| MIN-08 | Tipper capacity | 20 |

---

## 11. Fisher (`fisher.json`, `fishing_job.gd`). Side

**Licence:** «رصيف الصيد - دوكلاندز» (1255, 1150). A shop on the pier sells rods, coolers, bait and ice. **Sells at «مستودع السمك»**. Default location: the existing fish market building (900, 767); see Q6.

**Loop:**
1. Buy a rod, a cooler and bait.
2. Stand on a pier spot (novice) or any shore point by the water (angler+).
3. Hold to cast (up to 18 m, or 30 m with the pro rod). The bobber must land inside the `z_fishing` water.
4. Wait for a bite (12–30 s × the stock factor) → strike within 0.9 s.
5. Reel: hold to raise tension, release to lower it. Keep the needle in green until progress fills (3 + 4 × strength s). Over the limit for 0.6 s breaks the line; slack for 2 s lets the fish escape.
6. The fish goes into the cooler (20 / 40). Freshness F7: 15 minutes full, 60 minutes to the 0.4 floor, ice ×2.
7. Sell at the fish depot.

**Fish stock:** 20 m cells, 12 fish each, +1 per 120 s. Wait = rand × (1 + 2 × (1 − stock/12)). An empty cell → «لا يوجد سمك هنا، جرّب مكاناً آخر».

**Species** (weight / strength):
- Common: سردين 40 / 0.1 · بوقة 25 / 0.2 · ماكرو 18 / 0.35 · كلامار 8 / 0.3
- Rare: دوراد 6 / 0.6 · قاروص 3 / 0.8

Good bait ×1.5 on rare species; expert ×1.3 more. Size factor 0.7–1.3 multiplies the price.

**Tiers:** novice (basic rod, small cooler, pier) · angler (shore, good bait) · skilled_angler (pro rod, big cooler) · expert_angler (rare bonus, ice) · sea_fisher (boat proposed, +25% cap).

**Pay hooks:**
- `prices.fish.{sardine 25, bogue 35, mackerel 50, squid 80, sea_bream 180, sea_bass 250}`
- `prices.tools.*` (bait 5/15 per strike)
- `caps.fisher.fish.{120, 240, 700}`

**FI1. Species probability:** `P(s) = w_s × m_s / Σ w × m`, where `m_s = rare ? rare_mult(bait) × (expert ? 1.3 : 1) : 1`.

| Symbol | Type | Range | Description |
|---|---|---|---|
| w_s | int | 3–40 | Base weight |
| rare_mult | float | 1.0 / 1.5 | Bait |
| P(s) | float | 0–1, sums to 1 | Chance per bite |

- **Worked example:** with basic bait, P(sea_bass) = 3/100 = 3%. With good bait as an expert: rare weights become 6 × 1.95 = 11.7 and 3 × 1.95 = 5.85 → total 91 + 17.55 = 108.55 → P(sea_bass) = **5.4%**.
- **Hourly estimate:** ~110 catches/h × ~52 avg − bait ≈ 5,200/h (tier 0), before travel and caps.

**Failure cases:**
- Line break.
- Escape.
- Missed strike (bait used).
- Cast onto land (free retry).
- Cooler full.
- Spoiled fish (price floor 0.4).
- Empty cell.

**Anti-cheat:** FSH-S1…S5. Bite time, species and size are rolled by the server at the cast. The strike window has a 150 ms latency grace. Reeling needs at least 0.9 × reel_s. Stock is decremented server-side.

**UI:**
- Licence screen; pier shop sheet.
- **Fishing overlay** (new): cast power bar, «!» strike prompt, tension gauge with a green band, progress ring.
- Cooler chip «المبرد 12/20 · طازج 09:40».
- Catch toast «قاروص 1.4 كغ!».
- Shared depot sell sheet listing fish with freshness.

**Tests:**

| id | Case | Expected |
|---|---|---|
| FSH-01 | Cast from the shore as novice | Refused (pier only) |
| FSH-02 | Strike at 1.2 s | Missed, bait consumed |
| FSH-03 | Reel completed in 0.5 × reel_s | Refused |
| FSH-04 | Empty cell | No bite + hint after 40 s |
| FSH-05 | FI1 example | 5.4% |
| FSH-06 | Freshness at 1,800 s | 0.80 |
| FSH-07 | 21st fish in the small cooler | Refused |
| FSH-08 | Sell #241 | Refused |

---

## 12. Garbage collector (`garbage_collector.json`, `garbage_job.gd`). Main job (owner addition)

**Sites (both PROPOSED, need level-designer):**
- «مستودع النظافة البلدي», placeholder (1480, −150) near the Trade Yard: licence, duty, trucks, sorting station.
- «مركز الردم التقني» (landfill), placeholder (2250, 150) by the E6 valley exit, away from homes.
- Both need a map icon «النظافة» under الوظائف الرئيسية.
- Narratively this is the city sanitation service, but it is a civilian main job, not a City Hall rank.

**Loop:**
1. Duty on → take a garbage truck → the server generates a route of N filled bins in one district (2 districts for route_driver), shown in order. Any order is accepted.
2. At each bin: stop the truck within 8 m (≤ 0.5 m/s) → walk to the bin → hold 2 s «سحب الحاوية» → the bin rolls to the truck rear → auto lift 3 s → pay per bin.
3. Truck full (10 / 18) or route done → drive to the landfill → stop → hold 6 s «تفريغ» → pay per load (distance) → continue or return.
4. Online crew: a second player rides the rear step and does the bin steps while the driver stays in the cab. Both are paid, +10%.

**Ranks:**

| # | id | Title (m / f) | Unlocks |
|---|---|---|---|
| 0 | trainee | عامل نظافة متربص / عاملة نظافة متربصة | Small truck, 8-bin routes |
| 1 | collector | عامل جمع / عاملة جمع | 10 bins, crew ride |
| 2 | driver | سائق شاحنة القمامة / سائقة شاحنة القمامة | Big truck, 14 bins |
| 3 | route_driver | سائق جولة كاملة / سائقة جولة كاملة | 2 districts, route bonus ×1.2 (150 bins) |
| 4 | recycling_collector | عامل الفرز وإعادة التدوير / عاملة الفرز وإعادة التدوير | Recycling bins + sorting station |
| 5 | bulky_waste | عامل النفايات الكبيرة / عاملة النفايات الكبيرة | Crane truck, bulky items (400 bins) |
| 6 | night_crew | طاقم الليل | Night routes ×1.25 (needs day/night) |
| 7 | crew_chief | رئيس الطاقم / رئيسة الطاقم | Mentor bonus |
| 8 | sector_supervisor | مشرف القطاع / مشرفة القطاع | Assign districts (online) |
| 9 | sanitation_manager | مدير مصلحة النظافة / مديرة مصلحة النظافة | Online appointed |

**Pay hooks:**
- `activities.garbage_collector.{bin, recycling_bin, bulky_item, sort, unload}`
- `unload.per_km`
- `salaries.garbage_collector.<rank>`

**G1. Pay:**
- `pay_bin = round(base_bin × rank_mult × night_mult)`
- `pay_unload = round((base_unload + per_km × route_km) × rank_mult × time_mult)`

`t_limit = 120 + route_m/8 + 30 × bins`; `route_m = Σ straight legs (depot → bins → landfill) × 1.3`.

| Symbol | Type | Range | Description |
|---|---|---|---|
| base_bin | int | 45–60 | Household / recycling |
| night_mult | float | 1.0 / 1.25 | Night routes |
| route_km | float | ~2–6 | Including the landfill leg |
| pay_unload | int | ~200 – ~1,500 | Per landfill visit |

- **Output range:** route_km > 0 always, because the landfill leg exists. Late gives ×0.5.
- **Worked example:** trainee, 8 bins = 8 × 45 = 360. Route 3.5 km, on time at 60% of t_limit → unload (250 + 420) × 1 × 1.1 = 737 → **1,097** for ~10 minutes ≈ 6,000/h with the retainer.

**Failure cases:**
- Truck full mid-route → go to the landfill and continue (not a failure).
- Bin not in the route → refused.
- Time over → unload ×0.5.
- Truck lost → cargo lost, emptied bins still paid.
- Off duty → route abandoned.

**Anti-cheat:** GAR-S1…S5. Routes and bins are server-generated, the truck must be stopped near the bin, capacity is enforced, the minimum time between landfill visits applies, the crew rider must stay within 4 m of the rear, and night routes are disabled until a day/night cycle exists.

**UI:**
- LicenceOfficeUI.
- Route chip «الحاويات 5/8 · الشاحنة 60%».
- Numbered bin markers.
- Sorting overlay: 3 category buttons, reusing the step overlay.
- Landfill marker when full.

**Tests:**

| id | Case | Expected |
|---|---|---|
| GAR-01 | Empty a bin outside the route | Refused |
| GAR-02 | Truck moving at 1 m/s | Refused |
| GAR-03 | 11th bin in the small truck | Must unload first |
| GAR-04 | Worked example | 1,097 |
| GAR-05 | Unload away from the landfill | Refused |
| GAR-06 | Crew rider 10 m away | No crew bonus, bin refused for the rider |
| GAR-07 | Recycling bin for a rank-3 player | Never generated |
| GAR-08 | Night route without a day/night cycle | Disabled |

---

## 13. Proposed extra jobs (owner approval needed, short on purpose)

Each would reuse an existing module, so the cost is mostly data and placement.

| Job | Arabic | Base / licence | Loop in one line | Reuses | Needs |
|---|---|---|---|---|---|
| Bus driver | سائق حافلة | Bus terminal (93, 224) | Fixed lines terminal → district stops → terminal; stop ≤ 1.5 m/s at each stop, NPCs board and leave; pay per stop + line bonus; comfort as in taxi | taxi comfort + garbage route code | Bus stops placed per line (level-designer), bus model |
| Tow / impound | القطر والحجز | Impound lot (WORLD_BIBLE C7: a Docklands car park) | Police (`senior_officer`+) flags a car → the tow operator loads it on the flatbed → impound; the owner pays the release fee at the lot | mechanic tow code | C7 impound site; police perm hook. Could instead be a mechanic rank-3 branch (cheaper) |
| Gardener / street cleaner | عامل البستنة والحدائق | City Hall service yard / Hyde Park | Park and plaza work markers (mow coverage like farm ploughing, litter pick holds, hedge trim steps); district sections respawn | farm coverage + harvest_node | Park markers; mower vehicle |
| Food delivery | توصيل الأكل | A shop or restaurant (none in CITY_PLAN; could use shops) | Order → pick up the bag at the shop → scooter → door; food cools (freshness F7) → tip | courier + freshness | A restaurant POI decision |
| Construction worker | عامل البناء | New building site(s) | Site stages (foundation → walls → roof); carry materials, timing pours, crane at higher rank; stage progress shared by players; finished sites reset | factory cycle + truck deliveries to sites | Site props with stages; ties to the trucker (deliver materials) |
| Electrician / utility | كهربائي الإنارة والإشارات | City Hall service yard | Random street light / traffic light failures → service van → step repair (ladder, fuse, test); faults left too long increase accidents later | mechanic step overlay + call cards | A fault flag on light props |

Recommendation for after approval: bus driver and electrician first (best reuse, visible city life), then gardener. Construction is the largest (staged props).

---

## 14. Decisions needed (owner / game-designer)

| # | Question | Options | Recommended (applied in the data) |
|---|---|---|---|
| Q1 | Main-job income model | (a) per-task + task-gated retainer; (b) salary only, like EMS; (c) per-task only | **(a)**: rewards real work, stops AFK pay, keeps a "job" feel |
| Q2 | Top rank of civilian jobs | (a) online appointed, one per server, auto in single-player; (b) auto everywhere | **(a)**: gives RP leaders without blocking single-player |
| Q3 | Side-job progression | (a) 5 tiers; (b) 10 ranks like main jobs | **(a)**: side jobs are casual, and fewer tiers keep the tool unlocks meaningful |
| Q4 | Farm plots | (a) rented claim per player; (b) free for all | **(a)**: prevents griefing, allows RP crop theft later |
| Q5 | Towing | (a) flatbed snap; (b) rope/joint physics | **(a)**: stable and cheap on phones |
| Q6 | Fish depot location | (a) existing fish market (900, 767); (b) new depot near the pier | **(a)** for now (no new building). Choose (b) if a dedicated depot is wanted |
| Q7 | Garbage depot + landfill | Placeholders (1480, −150) and (2250, 150) | Needs level-designer placement |
| Q8 | Gold in the mine | Keep (rare, tiny cap) / remove | Keep |
| Q9 | Fuel spill penalty | Fine / pay 0 only | Fine (risk matches pay) |
| Q10 | Licence fees | All 0 now (`fees.licence.*`) | Economy designer decides; the UI already shows a confirm dialog when the fee is > 0 |
| Q11 | Unlicensed side work | Blocked in v1 / allowed as an offence for police | Blocked in v1; the offence comes with police gameplay |

---

## 15. Implementation plan (small, testable steps)

Each step follows the gameplay README pattern: a pure-logic module plus headless tests, with only the bridge touching `main.gd`.

1. JobSystem extensions E1–E7 + tests (retainer gate, req_stats, appointed_online, side kind, economy merge for prices/caps/fees, job file loading).
2. `inventory.gd` + `sell()` with F6/F7 + tests (caps, saturation decay, provenance, double sell).
3. **Taxi**: needs only the vehicle swap that already exists plus an NPC placeholder. Best first civilian job.
4. **Courier**, then **garbage collector** (route + markers; garbage waits for the sites).
5. **Trucker** (needs vehicle collision signals, §2.7).
6. **Factory worker** (yard stations, timing bar).
7. **Mechanic** (needs vehicle condition, §2.7).
8. **Fisher**: works on the existing map today (existing water).
9. Farmer, logger, miner: after the countryside pack (CITY_PLAN step 10).
10. Online: move rewards into the Nakama match and RPCs following SC1–SC12; players as taxi passengers and repair customers.

Calibrate every `calibrate` position with `--shot` once its site exists.

## 16. Cross-system entities to register

These are new shared facts that more than one system will use: the economy key schema (`prices.*`, `caps.*`, `rates.*`, `fees.*`), the item ids (crops, logs, ore, fish), the vehicle ids, the depot ids (`farm_market`, `timber_depot`, `ore_depot`, `fish_depot`, `landfill`), and the formulas F1–F7. Madinati3D has no entity registry yet (the only `entities.yaml` on disk belongs to another template project). I recommend the producer create one; `jobs_common.json` can serve as the source until then.
