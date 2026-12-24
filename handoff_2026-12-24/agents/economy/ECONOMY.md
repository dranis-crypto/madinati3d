# اقتصاد مدينتي (Madinati3D Economy) v0.1

> الأرقام كلها في `economy.json`. المحاكي: `sim.py` (يقرأ `economy.json` ويرسم المخططات في `charts/`).
> **تنبيه:** كُتبت هذه الملفات دون تشغيل Python، لأن جلسة الكتابة لم يكن فيها سطر أوامر. شغّل `python3 sim.py --check` أولاً: هو يعيد حساب كل الجداول من المعادلات ويقارنها بملفي `factions.json` و`vehicles.json`.

---

## الملخص بالعربية

**العملة:** «دينار مدينتي» (د.م)، والاسم قابل للتغيير من ملف الإعدادات. لا كسور. مثال: `5,000 د.م`. كل لاعب جديد يبدأ بـ **5,000 د.م**.

**الفصائل (المستشفى، الشرطة، الحماية المدنية، الحكومة، الجيش، الصحافة):**
- الراتب كل 10 دقائق مناوبة نشطة: `W(r) = round50(600 × (3200/600)^(r/(N−1)))`، من 600 لأدنى رتبة إلى 3,200 لأعلاها.
- الدخل المستهدف في الساعة (الراتب + مكافآت المهام والنداءات): من **6,000** إلى **26,000**.
- الترقية التلقائية مسموحة حتى رتبة لا يتجاوز دخلها **16,000 في الساعة**. ما فوق ذلك بالتعيين فقط، وبعدد مقاعد محدود في كل سيرفر: 1 لأعلى رتبة، ثم 2، ثم 3، ثم 4، ثم 6.
- **تعارض يحتاج قرارك:** رتبة «طبيب مختص» في المستشفى مكتوبة تلقائية في ملف الفصائل، لكن دخلها 16,700 في الساعة، أي فوق الحد. أقترح جعلها بالتعيين.

**الوظائف الرئيسية (9 وظائف، 10 رتب تلقائية):** ميكانيكي، سائق أجرة، سائق شاحنة، عامل مصنع (مصنع واحد)، عامل نظافة، سائق حافلة، كهربائي، توصيل بالدراجة، موزع طرود.
- الراتب من 300 إلى 1,000 كل 10 دقائق، ومضاعف المهام من 1.0 إلى 3.33.
- الدخل: نحو **4,300 إلى 4,800 في الساعة** في البداية، وحتى **16,000 في الساعة** في الرتبة العاشرة.
- عامل المصنع لا يحتاج رخصة، فهو أول عمل آمن للاعب الجديد.

**الأعمال الجانبية (الفلاحة، المنجم، الخشب، الصيد):**
- البيع في المستودعات بسعر كامل حتى **25,000 في اليوم**، ثم 60% حتى 50,000، ثم 30% بعدها. الحد مشترك بين كل المستودعات حتى لا يُتحايل عليه بالتنقل بينها.
- سعر السيرفر ينزل كلما كثر البيع، لكنه لا ينزل أبداً تحت **60%** من السعر الأساسي.
- السمك والخضر تفسد مع الوقت، وهناك حدود للحمل حسب المركبة.
- الدخل الصافي نحو **6,500 إلى 8,000 في الساعة** بالسعر الكامل.

**الرخص:** سيارة 6,000، دراجة صغيرة 2,500، دراجة نارية 8,000، وزن ثقيل 25,000، حافلة 30,000، سيارة أجرة 10,000، صيد 2,000، فلاحة 3,000، قطع أشجار 4,000، منجم 4,000. رخصة العمل مجانية.

**المركبات:** 21 مركبة للبيع، من الدراجة الصغيرة بـ **12,000** إلى السيارة الخارقة «Falak S» بـ **2,500,000**. رسوم التسجيل 3%، والمعرض يشتري المركبة بـ 60% من ثمنها. مركبات الفصائل والوظائف لا تُباع أبداً.

**المساكن:** السعر = الأساس (شقة 120 ألف، فيلا 500 ألف، قصر 2 مليون) × معامل الحي (Docklands 0.85 إلى Manhattan 1.5) × معامل المساحة (0.8 إلى 1.3).
- الموثق 3%، والبيع للعقارات بـ 70%، ومسكنان كحد أقصى للاعب.
- الصيانة اليومية تُدفع مسبقاً: 0.10% من السعر يومياً للشقة، و0.12% للفيلا، و0.15% للقصر.
- إذا انتهى الرصيد المدفوع يُقفل المسكن ولا يضيع. يُسترجع بعد 60 يوماً من عدم الدفع.

**التكاليف الأخرى:** الوقود 30 للتر. التصليح = نسبة الضرر × 12% من ثمن المركبة. فاتورة المستشفى لا تتجاوز 5,000 ولا 20% من الرصيد. غرامات ثابتة من 300 إلى 10,000. الحجز: 1,500 + 300 لكل يوم. لا ضريبة على الدخل ولا فوائد بنكية.

**لا دفع مقابل الفوز:** لا يمكن شراء المال أو المركبات أو المساكن أو الرتب بأموال حقيقية.

**تقديرات أولية (المحاكي يعطي الأرقام الدقيقة):**
- اللاعب العادي (ساعة يومياً، سائق أجرة): أول سيارة نحو اليوم 15، وشقة نحو اليوم 30، ونحو 1.2 مليون مكسب حتى اليوم 120.
- اللاعب المكثف (5 ساعات يومياً، شرطة + صيد): نحو 50 ألف يومياً بعد اليوم 17، وفيلا نحو اليوم 27، وقصر نحو اليوم 100.

**أهم التحذيرات:**
1. ما يُشترى في اللعبة محدود: نحو 15 مليون تكفي لامتلاك كل شيء. بعدها يتراكم المال بلا نهاية، فنحتاج «مصارف» متكررة قبل اللعب الجماعي (لوحات خاصة، أثاث، مشاريع المدينة، مزاد القصور).
2. القصور 60 فقط في كل سيرفر: أقترح قصراً واحداً لكل لاعب، ومزاداً أسبوعياً، واسترجاع القصر المهجور.
3. الترقية التلقائية في الحكومة والصحافة تتوقف عند 11,500 في الساعة، بينما يصل سائق الأجرة إلى 15,600. هذا يحتاج قرارك.

---

## 0. Status and how to verify

| File | What it is |
|---|---|
| `economy.json` | Every number, in machine-readable form. Game code and the server (`main.ts`) should read prices from it rather than hard-coding them. |
| `sim.py` | Validator and day-by-day simulator. `python3 sim.py --check` validates only. `python3 sim.py` runs 120 days and writes `charts/*.png`, `charts/daily_<profile>.csv` and `charts/summary.txt`. |
| `ECONOMY.md` | This document. |

I computed every table by hand (half-up rounding) because the authoring session had no shell. `sim.py --check` recomputes them from the formulas. It also checks:
- table weights sum to 100;
- expected values match the drop and catch tables;
- every faction rank id matches `factions.json`;
- every vehicle in `vehicles.json` either has a price or is marked service-only.

**Every projection in §11 is a hand estimate until the simulator has been run.**

---

## 1. Currency

| Key | Value |
|---|---|
| Name / short (AR) | دينار مدينتي / د.م (configurable: `currency.name_ar`, `currency.short_ar`) |
| Name / short (EN) | Madinati Dinar / MD |
| Decimals | 0 (integers only) |
| Display | `5,000 د.م`, with the symbol after the number |
| Wallet key | proposed `cash` (the jobs draft uses `dzd` and the label `دج`; it should switch to the configurable label) |

---

## 2. Faucets and sinks map

**Faucets** (where new money enters the game):

| Faucet | Rate | Limit |
|---|---|---|
| Faction wage + task pay | 6,000 to 26,000 per active hour | AFK pause 180 s; ranks above 16k/h are appointed, with slots |
| Main-job wage + task pay | 4,300 to 16,000 per active hour | AFK pause; proposed soft cap of 6 paid hours/day (×0.5 after that) |
| Side-job sales | about 8,000 to 13,000 sale value per hour | Daily DR (100/60/30%), server price floor 60%, spoilage, carry and storage limits |
| Starting money | 5,000 once | — |

Money that only moves between players is a transfer, not a faucet: taxi meter fares from player passengers, and P2P transfers (taxed at 5%).

**Sinks** (where money leaves the game):

| Sink | Size | Exhaustible? |
|---|---|---|
| Vehicle purchases (+3% registration) | 12k to 2.5M; the 21 vehicles sum to 9.34M | **Yes.** Resale at 60% returns part of it |
| Home purchases (+3% notary) | 82k to 3.9M | **Yes.** Max 2 homes; sell back at 70% |
| Licences and tools | 2k to 30k each | **Yes**, except tool wear (repeatable) |
| Home upkeep | 0.10 to 0.15% of price per day | Repeatable |
| Vehicle road tax | 0.05% of list price per day (min 10) | Repeatable |
| Repairs | damage × 12% × list price | Repeatable; scales with car value |
| Fuel | 30/L, about 1% of income | Repeatable, small |
| Fines, hospital, impound | fixed tables with caps | Repeatable; tied to behaviour |
| Side-job inputs | seeds, plot rent, bait, tool wear | Repeatable |
| Proposed late-game sinks | plates, paint, furniture, garage extensions, city projects, mansion auctions | Mostly repeatable (§13) |

**Balance verdict: NOT balanced in the long run yet.** Daily recurring sinks are roughly 2% (casual) to 15% (a hardcore player with a supercar and mansion) of daily income. The big sinks are one-off purchases from a catalogue that runs out (about 15M per player). Once a player has bought everything, only the recurring sinks remain, so balances grow without limit. One repeatable sink has to exist before online launch (§13).

---

## 3. Factions

### 3.1 Formulas

- `W(r) = round50(600 × (3200/600)^(r/(N−1)))`: wage per 600 s of active duty. `r` is the rank order (0-based) and `N` is the rank count (10 to 12).
- `H(r) = round100(6000 × (26000/6000)^(r/(N−1)))`: target total income per active hour.
- `T(r) = H(r) − 6·W(r)`: the task/call pay an average player should earn per hour. Tune per-task rewards (patients, calls, arrests, fires, articles) so the average lands here.
- **Automatic** only if `H(r) ≤ 16,000` AND `factions.json` has `appointed=false`. Everything else is appointed.
- **Slots per server** for appointed ranks: top rank 1, top−1 2, top−2 3, top−3 4, any lower appointed rank 6.
- The car licence is required from rank 1 (patrol car, ambulance, fire engine).
- Pacing proposal: auto ranks are reached after 0, 3, 8, 15, 24, 35, 48 and 64 cumulative duty hours (orders 0 to 7). XP values belong to game-designer.

### 3.2 Worked values

Each cell is wage per 10 min / target per hour. **Bold** means appointed.

| order | N=12 (police, civil prot., army) | N=11 (hospital) | N=10 (government, media) |
|---|---|---|---|
| 0 | 600 / 6,000 | 600 / 6,000 | 600 / 6,000 |
| 1 | 700 / 6,900 | 700 / 6,900 | 700 / 7,100 |
| 2 | 800 / 7,800 | 850 / 8,000 | 850 / 8,300 |
| 3 | 950 / 9,000 | 1,000 / 9,300 | 1,050 / 9,800 |
| 4 | 1,100 / 10,200 | 1,150 / 10,800 | 1,250 / 11,500 |
| 5 | 1,300 / 11,700 | 1,400 / 12,500 | **1,500 / 13,600** |
| 6 | 1,500 / 13,400 | 1,650 / 14,500 | **1,850 / 15,900** |
| 7 | 1,750 / 15,300 (auto in civil prot. only) | **1,950 / 16,700** | **2,200 / 18,800** |
| 8 | **2,050 / 17,400** | **2,300 / 19,400** | **2,650 / 22,100** |
| 9 | **2,350 / 19,900** | **2,700 / 22,500** | **3,200 / 26,000** |
| 10 | **2,750 / 22,800** | **3,200 / 26,000** | — |
| 11 | **3,200 / 26,000** | — | — |

Task share of income goes from 40% at rank 0 (2,400 of 6,000) to 26% at the top (6,800 of 26,000).

**Last automatic rank per faction:**

| Faction | Last auto rank | Its target per hour |
|---|---|---|
| Hospital | doctor (6) | 14,500 |
| Police | chief_inspector (6) | 13,400 |
| Civil protection | adjutant (7) | 15,300 |
| Army | adjutant (6) | 13,400 |
| Government | senior_inspector (4) | 11,500 |
| Media | senior_reporter (4) | 11,500 |

For police, army, government and media, the stricter `appointed` flags in `factions.json` stop auto promotion before the 16k cap would.

**Change to the jobs draft:** `DESIGN.md §3.2` and `jobs_data.gd` pay hospital legacy levels 600 / 900 / 1,200 / 1,800 / 2,500 / 3,200. The new 11-rank table gives the same ranks 600 (trainee), 700 (paramedic), 1,000 (nurse), 1,650 (doctor), 2,700 (chief) and 3,200 (leader). `jobs_data.gd` and `main.ts RANKS` need to read from `economy.json`.

---

## 4. Main jobs

### 4.1 Formulas

- `J(r) = round50(300 × (1000/300)^(r/9))` gives **300, 350, 400, 450, 500, 600, 650, 750, 850, 1,000** per 10 min.
- `m(r) = (10/3)^(r/9)` gives **1.000, 1.143, 1.307, 1.494, 1.708, 1.952, 2.231, 2.551, 2.916, 3.333**.
- `hourly(r) = 6·J(r) + task_base_per_hour × m(r)`. Every `task_base_per_hour` is ≤ 3,000, so no job passes 16,000/h at rank 9. That is the same ceiling as automatic faction ranks: above 16k/h always takes an appointment.
- Ranks are automatic at 0, 2, 5, 9, 14, 20, 28, 38, 50 and 65 cumulative worked hours. Hardcore (5 h/day) reaches rank 9 in about 13 days; casual (1 h/day) in about 65.
- Fuel for the employer's vehicle is free. Damage to the job vehicle can take up to 30% off that task's pay.

### 4.2 Jobs

| Job | Licence | Vehicle | Task pay × tasks/h | Base/h | Hourly r0 | Hourly r9 |
|---|---|---|---|---|---|---|
| factory_worker (ONE factory) | none | — | 250 × 10 | 2,500 | 4,300 | 14,333 |
| mechanic | none (car from rank 3) | service_pickup, tow_truck from r5 | 450 × 6 | 2,700 | 4,500 | 15,000 |
| scooter_delivery | scooter | delivery_scooter | 150 × 18 | 2,700 | 4,500 | 15,000 |
| courier | car | courier_van | 350 × 8 | 2,800 | 4,600 | 15,332 |
| taxi_driver | car + taxi permit | taxi | 360 × 8 | 2,880 | 4,680 | 15,599 |
| electrician | car | utility_platform | 580 × 5 | 2,900 | 4,700 | 15,666 |
| garbage_collector | truck | garbage_truck, xl from r5 | 1,000 × 3 | 3,000 | 4,800 | 15,999 |
| bus_driver | bus | bus | 1,500 × 2 | 3,000 | 4,800 | 15,999 |
| trucker | truck | cargo_truck, semi from r5 | 1,500 × 2 | 3,000 | 4,800 | 15,999 |

Licensed jobs pay slightly more, so the licence fee (a sink) pays for itself in a few hours.

`CITY_PLAN §2.2` also lists docker, fishmonger, warehouse worker and a second factory. They are not in the owner's job list, so I have not priced them.

---

## 5. Side jobs

### 5.1 Rules

- **Daily diminishing returns (DR), per player, combined across all four depots.** Payout is 100% up to 25,000 of sale value, 60% from 25,000 to 50,000, and 30% after that. It resets at 00:00 Africa/Algiers.
  - Farming sales count at 50% toward the bands (`dr_weight 0.5`). Farming turns over a lot of money on a thin margin, and without the weight the cap would wipe out its profit first.
  - Worked example (weight 1.0): selling 60,000 in one day pays 25,000 + 15,000 + 3,000 = **43,000**.
- **Server price:** `price_mult = max(0.60, 1 − 0.40 × sold_value_last_6h / reference_6h)`. The depot shows the current price. It is off in single-player.
- **Carry and storage limits:**
  - On foot: 30 kg.
  - Vehicles: 20 kg (motorbikes) to 800 kg (Atlas 4x4 pick-up).
  - Homes: 500 / 1,500 / 4,000 kg for flat / villa / mansion.
  - Mining needs at least 300 kg of cargo, logging 450 kg, farming 200 kg. Fishing can be done on foot.
- **Spoilage** (real hours):
  - Fish: full value for 1 h, 40% at 6 h, rotten at 12 h. A coolbox doubles these windows.
  - Tomato: full value for 4 h, 50% at 24 h, rotten at 48 h.
  - Watermelon: full value for 8 h, 50% at 48 h.
  - Potato: full value for 24 h, 50% at 96 h.
  - Wheat, ore and logs do not spoil. Storage caps how much of them a player can stockpile to sell over several days.

### 5.2 Fishing (licence 2,000; rod 1,500, wears out after 400 casts; bait 10 per cast)

About 59 casts per hour with an 85% bite chance gives 50 catches per hour.

| Output | Rate | Price | Notes |
|---|---|---|---|
| sardine سردين | 44% | 60 | |
| bream دنيس | 30% | 150 | |
| sea bass قاروص | 15% | 280 | |
| red mullet سلطان إبراهيم | 8% | 400 | |
| tuna تونة | 2% | 1,500 | pity: guaranteed by catch 150 |
| junk خردة | 1% | 0 | |
| **Total** | **100%** | **EV 175.4 per catch** | 8,770 sale value/h; costs 811/h |

Expected acquisition:
- Red mullet: every 12.5 catches (about 15 min).
- Tuna: every 50 catches (about 1 h). The pity timer guarantees one by catch 150 (about 3 h).

### 5.3 Mining (permit 4,000; pickaxe 3,000, wears out after 300 units)

About 36 units per hour, including hauling.

| Output | Rate | Price | Notes |
|---|---|---|---|
| iron ore | 70% | 150 | |
| copper ore | 25% | 260 | |
| silver ore | 4.5% | 900 | |
| gold nugget | 0.5% | 4,000 | pity: guaranteed by unit 400 |
| **Total** | **100%** | **EV 230.5 per unit** | about 8,300/h; costs 360/h |

Expected acquisition:
- Silver or gold: every 20 units (about 33 min).
- Gold: every 200 units (about 5.6 h). The pity timer guarantees one by unit 400 (about 11 h).

### 5.4 Logging (permit 4,000; chainsaw 6,000, wears out after 250 logs; 0.2 L fuel per log)

About 30 logs per hour. Trees regrow after 30 min.

| Output | Rate | Price | Notes |
|---|---|---|---|
| pine log | 70% | 200 | |
| oak log | 25% | 350 | |
| walnut log | 5% | 900 | pity: guaranteed by log 60 |
| **Total** | **100%** | **EV 272.5 per log** | 8,175/h; costs 900/h |

Walnut comes every 20 logs on average (about 40 min).

### 5.5 Farming (licence 3,000; plot rent 300 per cycle; max 4 plots per player; 32 plots per server)

Farming has no randomness: the yield is fixed.

| Crop | Seeds | Grow time | Yield × price | Net per plot-hour | Spoils |
|---|---|---|---|---|---|
| wheat قمح | 400 | 20 min | 10 × 120 | 1,500 | no |
| potato بطاطا | 700 | 30 min | 12 × 170 | 2,080 | slow |
| tomato طماطم | 900 | 35 min | 15 × 160 | 2,057 | fast |
| watermelon دلاع | 1,200 | 45 min | 10 × 300 | 2,000 | medium |

Wheat is the safe, low-margin crop; the crops that spoil pay more. With 4 plots: about 13,000 sale value per hour, 6,400 costs, 6,600 net.

**Online scarcity:** 32 plots per server is tight. With a 4-plot cap, only 8 farmers can farm at full capacity at once. Plots should be released when a player logs off.

---

## 6. Licences

| Licence | Price | Requires |
|---|---|---|
| car | 6,000 | — |
| scooter | 2,500 | — |
| motorcycle (covers scooter) | 8,000 | — |
| truck | 25,000 | car |
| bus | 30,000 | car |
| taxi_permit | 10,000 | car |
| fishing / farming / logging / mining | 2,000 / 3,000 / 4,000 / 4,000 | — |
| work (at each job office) | 0 | — |

If a licence is revoked, the re-test costs 50% of its price.

Starting money of 5,000 covers the scooter licence but not the car licence. That is intentional: the first job is the factory worker or the mechanic, neither of which needs a licence. A casual player has the car licence on day 2.

---

## 7. Vehicles

| Tier | Vehicle (id) | Price | Licence | L/100 km | Cargo kg |
|---|---|---|---|---|---|
| T0 | Scooter 125, civilian (`civ_scooter`, PROPOSED) | 12,000 | scooter | 2.5 | 40 |
| T1 | Rimal Mini (`civ_compact`) | 45,000 | car | 5.5 | 200 |
| T1 | Nakhla Rihla estate (`civ_504_break`) | 60,000 | car | 8.0 | 450 |
| T1 | Nakhla Hamal pick-up (`civ_404_pickup`) | 70,000 | car | 9.0 | 700 |
| T1 | Atlas Qafila van (`civ_bukhanka`) | 85,000 | car | 13.0 | 700 |
| T2 | Badr Hatch 1.4 (`civ_hatchback`) | 120,000 | car | 6.0 | 300 |
| T2 | Ghazal 750 Classic (`moto_cb750`) | 140,000 | motorcycle | 5.5 | 20 |
| T2 | Badr Saloon 1.6 (`civ_sedan`) | 145,000 | car | 7.0 | 350 |
| T2 | Badr Break 1.6 (`civ_wagon`) | 160,000 | car | 7.5 | 450 |
| T3 | Saqr Double-Cab (`civ_pickup`) | 230,000 | car | 10.0 | 600 |
| T3 | Atlas Pick-up 4x4 (`civ_l200`) | 260,000 | car | 10.5 | 800 |
| T3 | Saqr 4x4 SUV (`civ_suv`) | 320,000 | car | 10.0 | 400 |
| T3 | Jabal 4x4 (`civ_offroad`) | 380,000 | car | 12.0 | 450 |
| T4 | Hilal GT hot hatch (`civ_punto`) | 240,000 | car | 7.5 | 250 |
| T4 | Barq 750R (`moto_nr750`) | 420,000 | motorcycle | 6.5 | 20 |
| T4 | Najm Coupe 2.0 (`civ_coupe`) | 480,000 | car | 9.0 | 150 |
| T4 | Assifa 1000 (`moto_z1000`) | 520,000 | motorcycle | 6.5 | 20 |
| T5 | Majd Coupe-SUV (`civ_evoque`) | 650,000 | car | 9.5 | 300 |
| T5 | Raad GT (`civ_r34`) | 1,100,000 | car | 12.5 | 150 |
| T5 | Qamar Turbo (`civ_930`) | 1,400,000 | car | 13.0 | 100 |
| T6 | Falak S supercar (`civ_sport`) | 2,500,000 | car | 16.0 | 50 |

- Registration is 3% at purchase. The dealer buys back at 60%. Road tax is 0.05% of list price per day (Hatch 60/day, Falak S 1,250/day).
- Garage slots: 1 with no home, +2 for a flat, +4 for a villa, +8 for a mansion. The maximum is 13.
- The 19 service and job vehicles in `vehicles.json` (ambulance, police, taxi, bus, trucks, etc.) are **never sold**. They are provided on duty.
- `civ_scooter` is not in `vehicles.json`. My proposal is to reuse `delivery_scooter.glb` without the delivery box; the vehicles agent would need to add it.
- Cargo capacity is functional, not just status: side jobs need a pick-up or van. The cheapest useful work vehicle is the Nakhla Hamal at 70k.

---

## 8. Homes

- `price = round1000(base × district × size)`, where `size = clamp(floor_area / median_area_of_type, 0.8, 1.3)` from `buildings.json`.
- Bases: flat 120,000, villa 500,000, mansion 2,000,000.
- District multipliers: Docklands 0.85, rural 0.90, Montmartre 0.95, Soho 1.00, Brooklyn 1.05, Midtown 1.15, Marina 1.25, Mayfair 1.30, Chelsea 1.35, Hyde Park 1.40, Manhattan 1.50.
- Price ranges: flat 82k to 234k, villa 340k to 975k, mansion 1.36M to 3.9M.
- The buyer pays a 3% notary fee. Selling back to the agency returns 70% of the price paid (the notary fee is not refunded). Max 2 homes per player; max 1 mansion (proposed).

| Type | Garage | Storage | Upkeep per day | Example |
|---|---|---|---|---|
| flat | +2 | 500 kg | 0.10% (min 100) | base flat 120k → 120/day |
| villa | +4 | 1,500 kg | 0.12% | base villa 500k → 600/day |
| mansion | +8 | 4,000 kg | 0.15% | base mansion 2M → 3,000/day; Manhattan XL 3.9M → 5,850/day |

**Upkeep:**
- Prepaid, up to 30 days ahead, and charged per real day.
- When the prepaid balance runs out, the home is **locked**: no entry, no garage, no spawn. Nothing is lost.
- Arrears stop accruing after 7 days.
- After 60 lapsed days the home is repossessed. The owner receives the sell-back value minus arrears, and any vehicles inside go to the pound for free.
- This protects returning casual players from debt and stops inactive players hoarding homes.

**Mansion scarcity (online):** there are 60 mansions per server.
- Proposal: max 1 mansion per player.
- Free mansions are sold through a **weekly sealed-bid auction**, with the formula price as the reserve. The premium above the reserve is a sink.
- Repossession returns abandoned mansions to the auction.
- Single-player has no scarcity.

---

## 9. Running costs, penalties, taxes

| Item | Rule |
|---|---|
| Fuel | 30/L. A Hatch costs about 27 for 15 km. This sink is small on purpose (realism, not balance). |
| Repairs | `max(200, damage × 0.12 × list price)`. A full wreck costs 14.4k for the Hatch and 300k for the Falak S. Repair bills are a sink; the mechanic's task pay is a separate faucet. |
| Hospital | minor 300, moderate 1,200, severe 3,000, waking up without treatment 1,500. Capped at min(5,000, 20% of cash+bank), and never takes the player below 1,000. |
| Fines | parking 300, minor speeding 500, red light 800, major speeding 1,500, army-base trespass 2,000, unlicensed fishing 2,000, dangerous driving 2,500, driving without a licence 3,000, unlicensed logging/mining 4,000, hit-and-run 5,000, assault 5,000, smuggling 10,000. Unlicensed gathering and smuggling also lose the goods. |
| Unpaid fines | double after 72 h, and block licence purchases, vehicle registration and home purchases. |
| Fine revenue | goes to the treasury (a sink). Officers earn a fixed 150 per documented stop, **never a share of the fine**, so there is no incentive to fine-farm. |
| Impound | tow 1,500 + 0.5% of list price, storage 300/day, max 14 days. After that the car is scrapped and the owner gets 30% of list minus dues. |
| Taxes | notary 3%, vehicle registration 3%, online P2P transfers 5%. **No income tax, no bank interest** (interest would be an uncontrolled faucet). |

**No pay-to-win:** there is no real-money route to currency, vehicles, homes, ranks, licences, tools or side-job yield. Any store, cosmetic or otherwise, is a creative-director decision and is not designed here.

---

## 10. Hours of play to afford

Costs include registration or notary. Hours are at gross income.

| Item | Cost | at 4,800/h (new job) | at 10,000/h (mid) | at 16,000/h (auto cap) | at 26,000/h (top) |
|---|---|---|---|---|---|
| Car licence | 6,000 | 1.3 | 0.6 | 0.4 | 0.2 |
| Scooter | 12,360 | 2.6 | 1.2 | 0.8 | 0.5 |
| Rimal Mini | 46,350 | 9.7 | 4.6 | 2.9 | 1.8 |
| Nakhla Hamal pick-up | 72,100 | 15.0 | 7.2 | 4.5 | 2.8 |
| Flat, Docklands | 105,060 | 21.9 | 10.5 | 6.6 | 4.0 |
| Badr Hatch / base flat | 123,600 | 25.8 | 12.4 | 7.7 | 4.8 |
| Saqr SUV | 329,600 | 68.7 | 33.0 | 20.6 | 12.7 |
| Base villa | 515,000 | 107 | 51.5 | 32.2 | 19.8 |
| Majd Coupe-SUV | 669,500 | 140 | 67.0 | 41.8 | 25.8 |
| Raad GT | 1,133,000 | 236 | 113 | 70.8 | 43.6 |
| Qamar Turbo | 1,442,000 | 300 | 144 | 90.1 | 55.5 |
| Base mansion | 2,060,000 | 429 | 206 | 129 | 79.2 |
| Falak S | 2,575,000 | 536 | 258 | 161 | 99.0 |
| Mansion Manhattan XL | 4,017,000 | 837 | 402 | 251 | 155 |

To get sessions, divide by hours per day: 1 for casual, 5 for hardcore. `sim.py` prints this table for every item and draws it as `charts/hours_to_afford.png`.

---

## 11. Projections: casual vs hardcore (HAND ESTIMATES, run `sim.py` for real numbers)

The simulator uses expected values: online market multiplier 0.85, efficiency 0.85 (casual) / 0.95 (hardcore), 15 km/h of personal driving, 2% damage per 100 km, and 100/h of fines plus hospital bills.

**Casual: 1 h/day, taxi driver** (factory worker until the car licence and taxi permit are bought)

| Milestone | Approx. day |
|---|---|
| Car licence | 2 |
| Taxi permit | 5 |
| Rimal Mini | 15 |
| Flat, Docklands | 30 |
| Badr Saloon | 50 |
| Saqr SUV | 75 |
| Taxi rank 9 (about 13,300/h net) | about 71 |
| Villa | about 118 to 125 |
| Total earned by day 120 | about 1.2M |

**Hardcore: 5 h/day, police 3 h + fishing 2 h**

| Milestone | Approx. day |
|---|---|
| Police rank 6 (13,400/h) | 17 |
| Income after day 17 | about 50k/day (police 38k + fishing 12.6k net; never hits the DR) |
| Hatch | 4 to 5 |
| Flat, Midtown | 8 |
| SUV | 14 |
| Villa, Chelsea | 27 |
| Coupe | 37 |
| Raad GT | 60 |
| Mansion | about 100 |
| Falak S | just after day 120 |
| Total earned by day 120 | about 5.8M |

**Ratios:** at the plateau the hardcore player earns about 3.8× the casual per day for 5× the hours. The casual player earns *more per hour* by day 120 (13.3k vs about 10k), because police auto-promotion stops at 13.4k/h. Long sessions are not rewarded per hour, which suits a casual-friendly game.

**Stress test (appointed police, 5 h/day):** appointment adds only about +6k/day within 120 days (lieutenant around day 37, chief_lieutenant around day 87). Appointed leadership matters to the economy after day 120.

**Hardcore repair cost:** once the Falak S is the daily car, expected repairs are about 5.7k/day (95 km × 2% × 12% × 2.5M). That is a real late-game sink, but it may feel punishing. Tune `repair_coef` or `damage_per_100km` after a playtest.

---

## 12. Economic health metrics (for the analytics engineer)

| Metric | Healthy range (proposal) | Action if outside |
|---|---|---|
| Income per active hour, by cohort (day 1-7, 30, 90) | 4-7k / 8-12k / 12-16k | Retune task pay toward `T(r)` |
| Median days to first owned car (1 h/day players) | 10-20 | Cheaper starter car or a scooter promotion |
| Sink ratio over 30 days = (recurring + purchases − resale) / earned, top 10% wealth | ≥ 60% | Add repeatable sinks (§13) |
| Wealth Gini, or top 1% share of all cash | top 1% < 25% | Mansion auctions, city projects |
| Share of side players reaching DR band 2 per day | < 30% | Prices too high: lower base prices |
| Average server price multiplier per resource | 0.8-1.0 | < 0.75 often means the reference volume is too low or too many players are on it |
| Mansion occupancy / auction premium | 70-95% / 0-50% | Adjust reserve prices |
| Unpaid fines older than 72 h | < 10% of fined players | Fines too high |
| Cash stockpile of 120-day players | track the trend | If it rises linearly after catalogue exhaustion, the sinks are missing |

---

## 13. Flags, risks, open decisions

1. **Late-game sinks (blocking for online).** The catalogue is finite: about 15M buys 2 homes and 13 garage slots full of the best cars. After that a 5 h/day player keeps about 40-45k/day.
   - Proposed sinks, prices in `economy.json → late_game_sinks`:
     - personal plates, 25k-500k;
     - paint and wraps, 5k-60k, repeatable;
     - furniture packs, 20k-400k per home;
     - garage extensions, 150k for +2 slots;
     - weekly mansion auctions;
     - server-wide **city projects** with a donor board (the cleanest infinite sink);
     - business ownership with a weekly fee.
   - Event prices go to live-ops once events exist.
2. **Mansion scarcity.** 60 per server. Proposal: max 1 per player, weekly sealed-bid auction, repossession after 60 lapsed days.
3. **Faction auto-cap vs jobs.** Government and media stop auto promotion at 11.5k/h and police/army at 13.4k/h, while every main job reaches 14.3-16k/h. Options:
   - (a) accept: factions are about RP and the appointed path to 26k;
   - (b) make government/media office_head and head automatic (still ≤ 16k);
   - (c) add a seniority bonus inside the top auto rank (+5% per 20 duty hours, max +15%, never above 16k). **(c) is my recommendation.**
4. **Hospital `specialist` conflict.** `factions.json` has it as automatic, but its 16.7k/h is above the cap. My recommendation is to mark it appointed.
5. **Sync with the jobs draft.** Hospital wages change (§3.2). The wallet key `dzd` and the label `دج` should become `cash` and the configurable label. `jobs_data.gd` and `main.ts` should read from `economy.json`.
6. **`civ_scooter`** needs a civilian livery in `vehicles.json` (vehicles agent).
7. **Upkeep while offline.** Upkeep is charged per real day; casual players are protected by the lock-without-loss rule and the 7-day arrears cap. Alternative: charge only on days the player logs in. That is kinder, but it lets players dodge upkeep by not logging in.
8. **Stockpiling.** Wheat, ore and logs can be sold over several days to beat the DR. Storage caps (500/1,500/4,000 kg) limit this to roughly 5-15k per day. Acceptable.
9. **Farming plots online.** 32 plots with a 4-plot cap means 8 full farmers per server. Release plots when a player logs off.
10. **Daily soft cap of 6 paid hours (×0.5 after)** is a proposal against macros and AFK farming. It does not touch casual or 5 h players.
11. **Monetization.** Nothing is designed here. No real money for any gameplay resource.
12. **Entity registry.** The currency, the side-job resources (fish, ore, logs, crops) and the tools appear in jobs, world and economy docs. I could not write outside `economy/`, so they are not registered yet. They should go into the project registry when one exists; the only registry found, `/home/claude/ext/ccgs/design/registry/entities.yaml`, is a framework template.
