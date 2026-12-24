# Soho – Placement Plan (v1 draft, for the builders)

Level design agent · 2026-12-23 · **Plan and data only. Nothing in `/home/claude/godot/` was changed.**

---

## ملخص للمالك

**سوهو هو حيّ التسوّق القديم على النهر:** متاجر عامة، محلات ملابس، وسهرات المقاهي في المساء. فوقه يمرّ الطريق السريع المتعدّد الطوابق.

**الأماكن (16 مكاناً، كلها عملية، موزّعة على الحيّ وغير متلاصقة):**

| الفئة في الدليل | المكان |
|---|---|
| المتاجر | **3 متاجر عامة** (شمال، شرق قرب الدوّار، جنوب غرب) |
| المتاجر | **3 محلات ملابس** (المحلّ الرئيسي غرباً، شرقاً، جنوباً) |
| المتاجر | حلاقان (**وافقت على الإبقاء عليهما**) |
| المال | صرافان آليان |
| السيارات | محطة وقود (مظلّة وكشك، لا بناية) |
| السيارات | 3 مواقف مكشوفة. الحظيرة متعددة الطوابق الوحيدة في ميدتاون |
| المتاجر | **مقهى ومطعم قرب دوّار سوهو** (وافقت عليه، تحت المتاجر) |
| الوظائف الرئيسية | **مكتب توصيل الدراجات النارية** (قاعدتك الجديدة): موظف يعطي الرخصة ومهمات التوصيل من المتاجر والمقهى إلى المنازل، و8 دراجات أمام الباب |

**ما تغيّر:**
* متجر "مالقة" كان على بعد 60 م من محل ملابس، فصار مبنى عادياً.
* الموقف الصغير تحت الطريق السريع صار حديقة صغيرة.
* المواقف ذات الطوابق صارت مكشوفة.
* محطة الوقود لم تعد بناية من 6 طوابق.

**المكاتب القديمة تصبح حدائق:** حسب قاعدتك، كل مبنى كان مكتباً ولم نستعمله مكاناً عملياً يتحوّل إلى حديقة. البرنامج يعدّها ويرسمها بالأخضر على الخريطة. إن كانت كثيرة جداً سيفقد الحيّ طابعه المزدحم، فالقرار لك (السؤال 3).

**الحياة الليلية (بدون خمر ولا ملاهٍ):**
* **ممشى سوهو الليلي:** أطول شارع للمشاة، بأضواء معلّقة وتراسات مقاهٍ ومقاعد.
* **نافورة مضاءة** في وسط الدوّار.

**الوظائف في سوهو:** مكتب واحد هو **توصيل الدراجات**، لأنه يناسب حيّاً مزدحماً بالمتاجر. لا مصنع ولا مستودع ولا مستودع بيع. قراراتك (مصنع واحد، ولكل عمل جانبي مستودعه) لا تمسّ سوهو.

**بعد فحص الطرق الجديدة:** قطعت الطرق 4 مبانٍ (المتجر الشرقي، الحلاق الجنوبي، الصرافان). البرنامج ينقل كل واحد منها تلقائياً إلى **أقرب مبنى سليم بحجم مشابه** في نفس الحيّ.

**قرار واحد ينتظرك:** كم من المكاتب القديمة تصبح حدائق: كلها، أو فقط الصغيرة والمطلّة على الشوارع الكبيرة.

---

## 1. Files

| file | content |
|---|---|
| `PLAN_SOHO.md` | this document |
| `soho_places.json` | **source**: places (building id, PLATEAU id, footprint, legend, tier, interior, icon, parking/delivery rules), removals/retypes, open areas (Night Walk, pocket garden, roundabout island) |
| `district_plans.py` | generic check + plan script: `nice -n 10 python3 /home/claude/agents/level/district_plans.py soho` |
| `soho_places_final.json` | *(script)* **the file builders use**: every entrance resolved (`pos` + `heading_deg`), the café building picked, the Night Walk street picked |
| `soho_places_check.json` | *(script)* per place: building exists, edge candidates with distance to the road, road id/class at the door, verdict; pick candidate lists |
| `soho_office_gardens.json` | *(script)* every former office (`restored_from = office_removed`) not reused as a place → garden, with area and garden kind |
| `plan_soho_overview.png` | *(script)* top-down plan: roads, buildings, former offices in green, expressway decks in gold, places with doors, Night Walk |

> **Status, read first:**
> * Soho has **no generated roads yet** (no roadgen WKB). The script builds the road footprint from `roads.json` (carriageway width/2 + sidewalk). That is accurate enough to choose the door face; exact door points must be re-checked once roadgen makes `soho_footprint.wkb`. The script switches to the WKB automatically and also reports `removed_by_roads`, as in Midtown.
> * I can't run Python in my sessions, so the `soho_places_final.json` / check / PNG outputs appear after one run of the command above.
> * In `soho_places.json`, `entrance.pos = null` means the script fills it in from the nearest road-facing footprint edge. That is the method Midtown's check validated.

## 2. Character and distribution

Soho spans x 130…900, z −1150…−150 (district polygon in the JSON `meta`). It is an old commercial quarter cut by the river, with the stacked junctions ix6 (665,−584) and ix8 (801,−389) overhead and the central roundabout j733 (727,−900).

* **Shopping:** 3 general stores + 3 clothes stores, about 300–400 m apart, one of each in every part of the district, so a player is never more than about 250 m from a shop.
* **Evening life:** a café by the roundabout and the Night Walk. Algerian evening-café culture (سهرات), no alcohol and no clubs.
* **Offices → gardens:** gives the dense quarter some green pockets.

| part | places |
|---|---|
| North (z −1150…−1050) | general store Bergen, barber N, Parking North; Parking North-East |
| Centre-east (z −900…−670) | general store Napoli, roundabout j733 + café (proposed), ATM, fuel, Parking East |
| West (z −510) | Fashion Geneva (flagship) |
| South-west (z −390) | general store Milano |
| South / south-east (z −430…−200) | Fashion Toronto, ATM South, barber S, Fashion Lisbon |

## 3. Places

| id | UI name | legend | building | icon | interior | notes |
|---|---|---|---|---|---|---|
| so_store_north | متجر | المتاجر | b02025 keep (16 fl.) | (406.1, −1105.1) | template | loading on the 2nd road edge |
| so_store_east | متجر | المتاجر | b02026 keep (11 fl.) | (684.4, −857.9) | template | 45 m from roundabout j733 |
| so_store_southwest | متجر | المتاجر | b02027 keep (15 fl.) | (346.6, −389.0) | template | |
| so_clothes_west | متجر ملابس | المتاجر | b01821 keep (store in the podium of a 107 m tower) | (274.3, −508.6) | yes | flagship |
| so_clothes_east | متجر ملابس | المتاجر | b01822 new infill | (746.2, −429.2) | template | |
| so_clothes_south | متجر ملابس | المتاجر | b01823 keep | (550.9, −204.1) | template | |
| so_barber_north / _south | حلاق | المتاجر (tier 3) | b01819 / b01820 keep | (468.5, −1066.0) / (672.7, −300.9) | later | **pending Q2** |
| so_atm_north / _south | صراف آلي | المال | b01817 / b01818 wall ATMs | (692.7, −719.9) / (748.1, −336.7) | no | |
| so_fuel | محطة وقود | السيارات | b01824 lot → canopy + kiosk | (763.2, −682.4) | template | IN on the best road edge, OUT on the 2nd if it faces a road |
| so_parking_north / _northeast / _east | موقف سيارات | السيارات | b02021 / b02022 / b02023 → surface lots (20 / 30 / 40 bays) | (324.6, −1129.0) / (679.9, −1116.6) / (759.8, −770.7) | no | |
| **so_scooter** | توصيل بالدراجة | **الوظائف الرئيسية** (owner rule: every main job has an office) | picked by rule: kept decor building ≤ 8 floors, 200–900 m², within 160 m of (520,−760), else (470,−680), else (600,−1000), with a road-facing edge ≤ 3 m | = chosen centroid | yes (counter + order board) | NPC desk 4 m inside the door (auto); **8 scooters** in a rack on the sidewalk 3 m out from the door; missions: pick up at the 3 general stores / café, deliver to homes |
| so_cafe | مقهى | الترفيه (**new item, Q1**) | picked by rule: nearest kept decor building ≤ 6 floors, 150–900 m², within 90 m of j733, with a road-facing edge ≤ 3 m | = chosen centroid | later | 6 m terrace on the sidewalk |

**Doors:** each door is on the footprint edge (≥ 6 m long) whose outside is closest to a road, 0.5 m out from the wall, facing outward. The script records the road id, class and parking lane at each door, and flags doors under an expressway deck (pillars and headroom).

**Removed or retyped:**
* b02028 shop Malaga → decor (cluster)
* b02024 parking (257 m², under ix6) → pocket garden
* b02021, b02022, b02023 → surface lots
* b01824 → canopy lot
* all unused former offices → gardens

## 4. Open areas

**Soho Night Walk:** the longest pedestrian road inside Soho, picked by the script (`final.open_areas.night_walk.chosen`: road id, length, polyline).

| element | spec |
|---|---|
| String lights | across the street every 8 m, 5.5 m high, 2700 K, on 19:00–05:00 game time |
| Terraces | 2.5 m strip along both building lines where there is a shop band; tables in pairs every 6 m |
| Benches | every 30 m, alternating sides, in the middle 2 m strip |
| Trees | none (narrow street); 1.2 × 1.2 m planters every 15 m |
| Paving | dark basalt setts, 2 m limestone centre strip |
| Audio | night crowd murmur and café clatter, 12 m wide zone along the street |

**Pocket garden (b02024, 643.9, −606.8):** lawn, 5 olive trees, 2 benches facing the river, 1 lamp, a 0.8 m hedge on the road side.

**Roundabout j733 island (727.2, −900.1):** fountain basin r 7 m, 6 low palms on r 11 m, lit at night. This fills roadgen's `roundabout_monument` slot.

## 5. Owner rules applied

| rule | Soho result |
|---|---|
| every place functional, no decor offices | 16 functional places; former offices → gardens (script list) |
| every main job has its own office (NPC desk, licence, missions, job vehicles) | **scooter delivery office** in central-west Soho (auto-picked building, auto desk, 8-scooter rack). City-wide register: `job_offices.json` |
| ONE factory; other warehouses/factories decor | none in Soho |
| a depot per side job (farming market: seeds + harvest; mining; timber; fish) | none in Soho (Docklands / Trade Yard) |
| shops merged into general stores + clothes | 3 general + 3 clothes (from 4 + 3) |
| 1 multi-storey car park | in Midtown (r02466); Soho lots are surface lots |
| homes only via مكتب العقارات | no homes in the legend |

## 6. Open questions

* ~~Q1, Q2~~ **Decided by the owner (2026-12-23):** café added under المتاجر; barbers kept under المتاجر. The original question texts follow for the record.
* **Q1: Café (مقهى) as a new legend item under الترفيه** (recommended). It gives Soho its evening identity and a social RP spot, and later sells food and drink for a hunger/thirst system. Alternative: no new item; the Night Walk is ambience only.
* **Q2: Barbers.** They were not in your reduced list. Option A: keep 2 in Soho (tier 3, street zoom only). Option B (recommended if you want a clean legend): remove all barbers city-wide; haircuts move into the clothes store (character menu).
* **Q3: Former offices → gardens.** The script reports how many Soho buildings this affects and their total area.
  * Option A: all become gardens.
  * Option B (recommended if more than about 15 % of Soho's buildings are affected): only former offices under 2,500 m² on boulevard/avenue frontage become plaza gardens; the larger ones stay as facade-upgraded buildings, so the shopping streets keep their walls.
* **Note (Midtown):** the Midtown car park (r02466), and its fallback r02436, are former offices reused as a functional place. That fits "every place functional", but tell me if you want strictly every former office to be a garden.

## 6b. rev2 (2026-12-23, after the first check run)

A Soho road footprint now exists, so the check also reports which buildings the roads cut.

| item | check result | rev2 fix |
|---|---|---|
| so_store_east b02026 | cut by the roads | `if_removed`: nearest surviving decor building, 250–2,000 m², within 150 m of the old icon |
| so_barber_south b01820 | cut | same rule, 120–1,000 m², within 120 m |
| so_atm_north b01817, so_atm_south b01818 | cut | wall ATM moves to the nearest surviving building within 80 m whose face is ≤ 1.5 m from the road |
| so_cafe | no building matched (≤ 6 floors within 90 m: Soho's blocks there are taller) | **owner approved; legend المتاجر**. Pick widened: ground floor of any surviving building ≤ 16 floors, 120–2,000 m², within 140 m of roundabout j733, then (640,−820), then (770,−990) |
| barbers | — | **owner approved**, kept under المتاجر |
| scooter office | picked r02059 (survives) | unchanged |
| lots (fuel, 3 parking) | — | clipped to road + 0.5 m; driveway on the clipped road edge |

**Script:**
* `district_plans.py` now picks only buildings that survive the road cut (the same > 4 m² rule).
* Cut buildings are replaced automatically, or rebuilt on the cut plot (`mode: rebuild_on_cut_plot`). Replacements and their candidates are listed under `replacements` in the check.
* Lots are clipped.
* The `district_plans.py midtown` crash is fixed.

## 7. Next steps

1. Run `district_plans.py soho`. Read `soho_places_check.json` (REVIEW/BLOCKER), `soho_office_gardens.json` and the PNG.
2. Owner answers Q1–Q3. Then I update the JSON: barbers, café, which offices become gardens.
3. When roadgen generates Soho, re-run the script (it switches to the WKB) and finalise the doors.
4. Detailed plaza-scale plans (like Midtown's) for the Night Walk and the roundabout once the street is picked.
