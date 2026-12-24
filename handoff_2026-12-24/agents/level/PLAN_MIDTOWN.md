# Midtown – Placement Plan (rev2, for the builders)

Level design agent · rev1 2026-12-22, **rev2 2026-12-23** · **Plan and data only. Nothing in `/home/claude/godot/` was changed.**

> **rev2 changes:**
> * 7 entrances fixed from the WKB check
> * the car park moves off the 99 m tower to an 8-storey building
> * plaza promenade and gardens paths re-routed
> * fewer trees
> * script: building-survival check, auto-resolved `midtown_places_final.json`, drawing fixes
> * owner's city-wide rules recorded (one factory; a depot per side job)
>
> See §8.

---

## ملخص للمالك

**ميدتاون هو مركز المدينة المدني ونقطة البداية.** يظهر اللاعب الجديد في الساحة المركزية أمام المستشفى، وكل ما يحتاجه في أول دقيقة قريب منه.

**الأماكن في ميدتاون (13 مكاناً على الخريطة، كلها عملية):**

| الفئة في الدليل | المكان | المبنى |
|---|---|---|
| الفصائل | مستشفى المدينة (رخصة العمل عند الاستقبال) | كما هو، لا يتحرك |
| الفصائل | مركز الحماية المدنية (الوحيد في المدينة، رخصة العمل في الداخل) | مبنى PLATEAU محفوظ |
| الوظائف الرئيسية | **سيارات الأجرة**: انتقلت إلى الساحة المركزية، على بعد 64 م من نقطة البداية (مكتب رخصة + 6 مواقف للسيارات) | مبنى PLATEAU محفوظ |
| الوظائف الرئيسية | محطة الحافلات = مكتب سائق الحافلة | مبنى محفوظ |
| الوظائف الرئيسية | شركة الكهرباء = مكتب الكهربائي | البرج ذو 99 م (الطابق الأرضي فقط) |
| السيارات | الحظيرة متعددة الطوابق (الوحيدة في المدينة) | **نُقلت** إلى مبنى من 8 طوابق (28 م، حوالي 150 مكاناً في كل طابق) في جنوب غرب ميدتاون قرب مايفير. البرج ذو 99 م عاد مبنى عادياً |
| السيارات | محطة وقود + موقفان مكشوفان (بدون بناية) | قطع أرض |
| المال | صرافان آليان: واحد في الساحة بجانب نقطة البداية، وواحد في الشمال | — |
| المتاجر | متجران عامّان: شمالاً وجنوباً | مباني محفوظة |

**ما تغيّر ولماذا:**
* في الجنوب كانت **4 أيقونات متلاصقة** (متجر، ملابس، صراف، أجرة) في 50 متراً. القاعدة: لا تكدّس. بقي المتجر وحده هناك. انتقلت الأجرة والصراف إلى الساحة. محل الملابس عاد مبنى عادياً، لأن الملابس من طابع مايفير وسوهو.
* المواقف ذات الطوابق الثلاثة صارت **مواقف مكشوفة**، لأن المدينة فيها حظيرة متعددة الطوابق واحدة فقط. الموقف الصغير الثالث صار حديقة صغيرة.
* لا مكاتب ولا مساكن في الدليل. المساكن تُشترى من مكتب العقارات، وهو ليس في ميدتاون.

**الساحة المركزية (أمام المستشفى، حوالي 1.3 هكتار):**
* نقطة البداية (0,0) دائرة نظيفة نصف قطرها 8 م.
* ممشى المستشفى بعرض 8 م تحفّه نخيل التمر، يقود مباشرة إلى ممر المشاة والمستشفى.
* نافورة دائرية (نصف القطر 5.5 م) في ممشى النافورة نحو مكتب الأجرة.
* مقاعد ومصابيح وعشب وأشجار ظل.
* موقف أجرة من 6 سيارات أمام المستشفى، ومواقف لسيارة اللاعب.

**حدائق المحطة (على خطوط السكة القديمة، حوالي 5 هكتارات):**
* تقابل الساحة عبر الشارع.
* ممشى رئيسي بعرض 10 م وطول حوالي 400 م بين صفّين من الأشجار.
* نافورة كبيرة في الوسط.
* ممرات جانبية و6 مداخل.
* موقف أجرة جانبي من 6 سيارات.

**المراجعة الثانية (بعد توسيع الطرق):**
* صُحّحت 7 مداخل لتواجه الطريق فعلاً، منها باب المستشفى وأبواب شاحنات الحماية المدنية ومخارج محطة الوقود والمواقف.
* قلّلنا الأشجار: في الساحة من حوالي 165 إلى حوالي 75، وفي الحدائق من حوالي 355 إلى حوالي 180. هكذا تبقى مساحات مفتوحة والهاتف خفيفاً.
* مرّت ممرات الحديقة حول مبنيين قديمين داخلها.
* قراراتك الجديدة مسجّلة للمدينة كلها: **مصنع واحد فقط** (والمستودعات الأخرى مبانٍ عادية خارج الدليل)، و**لكل عمل جانبي مستودعه**: سوق الفلاحة (شراء البذور وبيع المحصول)، مستودع المعادن، مستودع الخشب، مستودع السمك. لا يوجد أيّ منها في ميدتاون.

**مكاتب الوظائف (قاعدتك الجديدة):** لكل وظيفة رئيسية مكتب بأيقونتها، وفيه موظف (NPC) يعطي الرخصة والمهمات. في ميدتاون ثلاثة مكاتب متباعدة:

| الوظيفة | المكتب | مركبات العمل |
|---|---|---|
| **سائق أجرة** | مكتب الأجرة في الساحة | 6 مواقف للأجرة |
| **سائق حافلة** | محطة الحافلات (أُعيد بناؤها بطابقين لأن الطريق الجديد قطع المبنى القديم) | 3 مواقف للحافلات |
| **كهربائي** | شركة الكهرباء في البرج ذي الـ99 م قرب الدوّار | 5 شاحنات صغيرة أمام المبنى |

* **مهمات الكهربائي:** إصلاح أعمدة الإنارة وإشارات المرور.
* **توصيل الدراجات** في سوهو، و**عامل النظافة** مقترح في بروكلين.

**المراجعة الثالثة (بعد فحص الطرق العريضة):**
* الطريق الجديد قطع مبنى **الحماية المدنية** ومبنى **محطة الحافلات**. سيُبنى كل منهما **من جديد في نفس المكان**، بطابقين، على ما بقي من القطعة.
* صُحّح مدخل الحظيرة ومداخل المواقف.
* نُقلت شاحنات الكهربائي إلى الساحة الشرقية للمبنى.
* **قراراتك طُبّقت:** المقهى والحلاق تحت المتاجر، والمصنع الوحيد b00788 في دوكلاندز.

**قرارات تنتظر موافقتك (في آخر الوثيقة):**
1. نقل الأجرة إلى الساحة.
2. إخراج محل الملابس من ميدتاون.
3. قرب الحماية المدنية من محطة الحافلات.
4. حذف سقيفة قديمة داخل حدائق المحطة.

---

## 1. What is in this folder

| file | content |
|---|---|
| `PLAN_MIDTOWN.md` | this document |
| `midtown_places.json` | **source of truth**: every place (building id, PLATEAU id, footprint, entrance point + heading, parking/delivery, interior, legend category, icon position), what was removed or retyped, and the full design data for both open areas |
| `midtown_plans.py` | checks the plan against the real road footprint (`midtown_footprint.wkb`, shapely) and draws the PNGs. Run: `nice -n 10 python3 /home/claude/agents/level/midtown_plans.py` (no `-I`: shapely lives in the user site) |
| `midtown_places_check.json` | *(written by the script)* for every entrance: distance to the road footprint, and the **suggested door** on the footprint edge that best faces a road. Verdict OK / REVIEW / BLOCKER. A `buildings` list says whether each chosen building still exists after the pass-2 road cut (`removed_by_roads`, the same rule as `roadint/cut_glb.py`: hull ∩ footprint > 4 m²) |
| `midtown_places_final.json` | *(written by the script)* **the file builders use**: the plan with every remaining REVIEW entrance replaced by the checked road-facing door |
| `midtown_open_areas_resolved.json` | *(written by the script)* exact plaza and gardens polygons (roads and buildings cut out), area, paved/lawn/water m², and **every tree, bench and lamp instance** |
| `plan_midtown_overview.png`, `plan_central_plaza.png`, `plan_station_gardens.png` | *(written by the script)* top-down plans over the road footprint |

> **Status:**
> * The current PNGs and check files come from a **pass-1** run of the rev1 script. I can't run Python in my sessions; someone else ran it.
> * **rev2 needs one more run on the pass-2 footprint**, using the command above. That run confirms the fixes, checks that every chosen building survived the road cut, and writes `midtown_places_final.json`.
> * Points marked `checked (WKB pass 1)` come from that check. Points marked `estimated` are not verified yet; at the moment that is only the new car-park door.

Conventions: Godot metres, points `[x, z]`, north = −z. `heading_deg = atan2(dx, dz)` of the outward door normal (same as `midtown_props.json`). y comes from the terrain or road surface at build time.

## 2. Midtown character and distribution

Midtown runs as a 1.8 km strip (z −1100…700). It is the **civic centre + arrival hub**: hospital, civil protection, taxi, bus, the city car park. Shops and fashion belong to Soho and Mayfair, homes to Montmartre and Brooklyn. Places are spread along the strip:

| zone (z) | places |
|---|---|
| North (−860…−560) | fuel, surface parking, ATM, general store Oslo |
| South-west edge (+310…+410, x −376…−290) | multi-storey car park (r02466), on the Mayfair side |
| Hospital east (−290…−250) | surface parking (hospital overflow) |
| **Core (−200…+70)** | **hospital, Central Plaza / spawn, taxi company, plaza ATM, Station Gardens** |
| Centre-south (+180…+245) | civil protection, bus terminal |
| South (+480…+500) | general store Porto |

## 3. Places (summary; full data in `midtown_places.json`)

| id | place (UI) | legend | building | main entrance [x,z] / heading | parking / delivery | interior | icon |
|---|---|---|---|---|---|---|---|
| mt_hospital | مستشفى | الفصائل | b01349, existing | (22, −111.8) / 0°, gate in the site wall from h_front; drop-off in (10,−110), out (34,−110), ER (58,−110), staff gate (66,−183) | ER bay x 54.5–61.5 z −128.2…−124.8; visitors in site; supplies via staff gate | done | (22, −138) |
| mt_civil_protection | مركز الحماية المدنية | الفصائل | b01347 keep (PLATEAU 53394611:tbfd2712) | (130.1, 180.5) / 153.2°, 3 bay doors on the NE face (1.7 m to the road) | KEEP CLEAR box on the carriageway; 6 crew bays on the 15 m east forecourt | later (ground floor) | (117.7, 186.5) |
| mt_taxi | سيارات الأجرة | الوظائف الرئيسية | **b01362 retyped decor → taxi** (53394611:tbfd1002, 5 floors) | (89.7, 14.6) / 62.2° on the east street; plaza door (63.7, 0.2) / −118.9° | 6 TAXI ONLY bays, east street west lane (96.5,−6)→(83,30) | yes (small office template) | (79.5, 4.4) |
| mt_bus_terminal | سائق حافلة (محطة الحافلات) | **الوظائف الرئيسية** (rev3) | b01345 keep | (114.2, 233.7) / 63.0° | 3 bus bays 15 m = job bus spawn | yes (counter) | (93.0, 224.1) |
| mt_electric | كهربائي (شركة الكهرباء) | الوظائف الرئيسية (rev3) | **b01516** (the 99 m tower; ground floor only) | (97.5, −502.7) / 162.7° | 5 van bays on the forecourt = job van spawn | yes (counter) | (97.0, −490.0) |
| mt_car_park | حظيرة متعددة الطوابق | السيارات | **r02466 retyped decor → car park** (53394611:tkjp200084, 8 floors, 28.2 m, 4,716 m²); b01516 tower → decor | (−310.5, 319.4) / 149.3°, ramp on the north face (estimated) | 8 decks × ~150 bays | later (ramp + 2 decks min.) | (−333.7, 357.3) |
| mt_fuel | محطة وقود | السيارات | b01348 new lot | IN from the east road (−1.5,−768); kiosk (−5.0, −756.4) / 73.7°; **OUT onto the south road (−13.4, −787.5) / 166°** | 4 pump positions, 3 kiosk bays; tanker (−24,−770) | template | (−16.6, −753.8) |
| mt_store_north | متجر | المتاجر | b01517 keep | (40.8, −569.0) / −16.4° | walk-in; loading door on the west face (−12.7, −604.4) | template | (22.1, −593.8) |
| mt_store_south | متجر | المتاجر | b01518 keep | (−69.6, 484.5) / −130.9° | 4 kerb bays; loading (−57, 503.5) | template | (−58.1, 493.0) |
| mt_atm_north | صراف آلي | المال | b01343 wall ATM | (149.9, −835.3) / 107.4° on the east face (avenue); if b01343 was cut by the roads: kiosk at (151.5, −835.8) | – | no | (142.6, −838.0) |
| mt_atm_plaza | صراف آلي | المال | **new kiosk** | kiosk (14, −4.5), user faces north | – | no | (14, −4.5) |
| mt_parking_north | موقف سيارات | السيارات | b01513 → surface lot | (−10.1, −804.0) / −15.9°, north tip straight onto the road | 36 bays | no | (2.4, −824.4) |
| mt_parking_east | موقف سيارات | السيارات | b01514 → surface lot | (137.7, −284.9) / 153.4° | 16 bays | no | (133.9, −273.9) |

**Licence offices** (owner rule: every job has one, with the job's icon):
* EMS: hospital reception (22, −149.7)
* civil protection: recruitment desk (128.3, 184.1)
* taxi: counter (86.2, 12.7)
* bus driver: counter (110.6, 231.9)
* electrician: counter (96.3, −498.9)

See §9 for the full job-office table.

**Removed or retyped:**
* b01346 clothes → decor
* b01344 ATM → decor
* b01519 taxi → decor
* b01362 decor → taxi
* b01515 parking (251 m²) → pocket garden
* b01513 and b01514 → surface lots
* b01516 (99 m tower) → electricity company / electrician office (rev3); r02466 → car park (rev2)
* r01720 shed in the gardens → proposed delete (Q6)

The reasons are listed in the JSON.

**How the entrance points were made:** the door sits on the midpoint of the footprint edge that faces the `frontage` road, 0.5 m outside the wall, facing out along the edge normal (I computed it from the CCW footprint edges). The hospital points and the plaza features come straight from the data (`h_*` streets, hospital model points). For the others, I read which side the road is on from the roadgen plan images, so they are marked `estimated`. The script re-derives the best road-facing edge from the WKB and flags any door more than 2 m from that suggestion, or more than 12 m from a road.

## 4. Central Plaza (spawn): الساحة المركزية

**Block:**
* north: Hospital Avenue `h_front` (centre z −99; south kerb z −89.5; sidewalk to z −85.5)
* west: the Plaza link avenue (`h_j715` / `h_sw`)
* south: the SW diagonal road (kerb about (−40,20) → (60,72))
* east: taxi building b01362, lowrise home b01363 and the east street

Traced design outline: about x −44…112, z −85.5…68, **about 13,000 m²**. The script computes the exact face (the road-free block containing (0,0), minus the buildings) and its area.

| element | position / size |
|---|---|
| **Spawn disc** | centre (0,0), r 8 m, nothing inside (paving inlay only). The nearest kerb is about 38 m west and 40 m south |
| **Hospital Promenade** | centreline (0,−8) → **(14,−87)** (rev2), 8 m wide, 80 m long. It ends at the h_front north-west corner and crossing, then reaches the hospital gate (22,−111.8). The sightline from spawn to the hospital front stays open. rev1 ended at (4,−85.5) and ran 125 m² over the Plaza-link sidewalk where the plaza edge slants |
| Palms | 16 date palms, ±6 m from the promenade centreline every 9 m, z −16…−79 (trunks clear to 5 m, so the sightline is kept). rev2: re-spaced on the new line; 3 palms and 1 bench used to fall outside the plaza |
| **Fountain** | basin centre (34,0), r 5.5 m, 0.45 m rim seat, 4 m central jet + 8 ring jets; paved ring r 10 m; 4 benches at (34±6, ±6) facing the basin |
| Fountain Walk | 6 m wide, (8,0)→(24,0) and (44,0)→(62.5,0), ending at the taxi office plaza door (63.7,0.2) |
| ATM kiosk | (14,−4.5), 1.2 × 0.8 × 2.2 m, user at (14,−1.5) facing north |
| Gardens path | 5 m, (−7,3)→(−40,17), to the south-junction zebras → Station Gardens gate G2 |
| Car path | 4 m, (0,8)→(8,41) → **3 player-car bays** on the SW road's north kerb around (8,44) |
| Front walk | 4 m along the h_front sidewalk, x 4…66 |
| **Plaza taxi rank** | 6 bays × 6 × 2.5 m in h_front's south parking lane, x 20…56, z −91.25, vehicles facing east (90°); sign at (18,−87.5) |
| Benches | 16: 8 along the promenade (z −20.5/−38.5/−56.5/−74.5, both sides), 4 at the fountain, 2 on the gardens path, 2 on the car path; exact positions and headings in the JSON |
| Shade trees | plane/ficus on a **13 m** staggered grid on the lawns, ≥ 3 m from paths, ≥ 12 m from spawn (generated). Pass 1 used 9 m and got 165 trees, an orchard; 13 m gives about 75 |
| Lamps | 4.5 m lanterns every 18 m along paths, alternating sides, none within 9 m of spawn (generated) |
| Surfaces | limestone 60 × 60 on paths and discs; the rest is lawn with granite edging |

**Pacing / flow:** the player spawns facing north. The hospital is straight ahead at the end of a palm-lined axis. The fountain and the taxi office (first job) are to the right, the ATM is 14 m away, the gardens are to the left and the player's car is behind. Each of these is a single visible goal within 70 m, with no maze.

## 5. Station Gardens: حدائق المحطة

**Area:**
* the `a_station_gardens` polygon (old station tracks, x −199…−53, z −453…−4)
* **plus an east wedge** up to the west sidewalk of the Plaza link avenue, so the gardens face the plaza across one avenue

The two areas together form the "two open areas in front of the hospital". The rough area is about 5 ha; the script gives the exact figure. Only two Manhattan avenues touch the NW tip (roads.json `osm_way` 286703470 / 287006578, about z −390…−453). The script cuts them out, and every other road from roads.json too.

| element | position / size |
|---|---|
| **Old Tracks Walk** (spine) | 10 m, (−56,−72) → (−90,−110) → (−115,−180) → (−120,−245) → (−115,−320) → (−95,−395) → (−75,−440), about 400 m |
| Tree alley | plane trees ±8 m from the spine, every **12 m** (gaps at the fountain and the path junctions) |
| **Fountain** | basin (−120,−245), r 8 m, 0.5 m rim seat, 3 jets in a row (a nod to the old platforms); paved plaza r 16 m; 6 benches at r 13 m facing the basin |
| Cross paths | 4 m: W1 (−115,−180)→(−196,−150); E1 (−120,−245)→(−66,−252); **W2 (−115,−320)→(−140,−372)→(−176,−386)** (rev2: rev1 ran through the kept shed r01720) |
| South walk | 5 m, **(−90,−110)→(−96,−60)→(−84,−20)→(−76,10)** (rev2: now 8 m east of a kept sliver building at x −118…−92, z −40…4) |
| West loop | 3.5 m, (−115,−180)→(−160,−110)→(−180,−60)→(−150,−20)→(−125,−55)→(−96,−60) |
| **Gates** | **G1 main (−50,−82)** at the existing Plaza-link zebras → plaza; G2 (−76,10) south; G3 (−72,−446) north; G4 (−196,−150) west; G5 **(−176,−386)** north-west; G6 (−66,−252) east |
| **Gardens taxi rank** | lay-by on the west side of the Plaza link avenue, 6 bays × 6 × 3 m from (−53.5,−64) to (−59.5,−28) with 8 m tapers; sign (−57,−68). The check must confirm it touches the carriageway and stays clear of the zebra at z ≈ −82 |
| Groves | olive / carob / Aleppo pine on a **17 m** grid on the lawns. Pass 1 gave 355 trees in the gardens; rev2 gives about 180 |
| Benches | every 25 m along the spine, alternating sides, plus fountain and gates |
| Lamps | park lanterns every 20 m along all paths |
| Surfaces | stabilised beige gravel on the paths, limestone at the gates and the fountain, lawn elsewhere |

**Phone budget:** trees go in as MultiMesh with LOD cards. The expected total is about 150–200 trees for both areas; the exact count is in `_resolved.json`. Benches and lamps are instanced.

## 6. Build order for the gameplay programmer

1. Run `midtown_plans.py`, then open `midtown_places_check.json`. For every `REVIEW`, take the `suggested` door, or confirm by eye on the PNG.
2. Apply the retypes and removals (§3) to the building data.
3. Central Plaza: paving, spawn disc, fountain, palms, benches, ATM kiosk, taxi rank markings (from `_resolved.json`).
4. Taxi office (b01362): door, licence counter, fleet bays.
5. Station Gardens: paths, fountain, trees, the taxi lay-by (kerb cut into the roadgen sidewalk).
6. Remaining places: doors, bays, POIs into `pois.json` with the `icon_pos` and tier above.

## 7. Open questions for the owner

* **Q1: Taxi to the plaza** (recommended). The alternative is to keep it at b01519 (z 521) and drop it from the cluster some other way.
* **Q2: Clothes store out of Midtown.** City count goes 7 → 6, or a Mayfair lot takes it over.
* ~~Q3: Car park in a 99 m tower~~ **Decided by the owner (rev2):** the car park moves to r02466 (8 floors, 28.2 m). The fallback is r02436 (10 floors, 35 m, east of the plaza), but only if the check shows it survived the road cut. It also sits 55 m from the taxi office.
* **Q4: Civil protection and bus terminal are 45 m apart.** Keep, or move the bus terminal next to the Station Gardens taxi lay-by (one transport hub at the gardens).
* **Driving side:** the taxi rank headings assume right-hand traffic. Flip them if the game chooses left (roadgen README open point).
* **Q6: Shed r01720 in Station Gardens** (Manhattan id, 1 floor, 4.9 m, 1,074 m², an old platform structure). Recommended: delete it and turn it into lawn. The rev2 paths already avoid it, so keeping it also works.

## 8. rev2 log (2026-12-23)

**Entrances.** Pass 1 flagged 7 of them; the fixes below take the checked road-facing edge from `midtown_places_check.json`.

| place | rev1 problem | rev2 |
|---|---|---|
| hospital | gate point on the sidewalk footprint | (22, −111.8), 0.8 m inside the site wall |
| civil protection | east face 15 m from any road | NE face (130.1, 180.5), 153.2°, 1.7 m to the road; crew parking moves to the east forecourt |
| fuel | (flag only) south edge touches a road | one-way flow: IN east, OUT south (−13.4, −787.5) |
| store north | door on a vertex | (40.8, −569.0), −16.4°; loading moves to the west face (the east face is 22.6 m from any road) |
| ATM north | west face 11 m from the road | east face (149.9, −835.3), 107.4°; kiosk fallback if the building was cut |
| parking north | driveway across the sidewalk | north tip (−10.1, −804.0), touches the road |
| parking east | west edge 16.7 m from the road | north edge (137.7, −284.9), 153.4°, 2.1 m |

**Open areas:** promenade re-aligned (no road overlap, all 16 palms and 16 benches inside); gardens W2, south walk and west loop re-routed around 2 kept buildings; trees cut to about 75 (plaza) and about 180 (gardens). Pass 1 confirmed the rest:
* the plaza taxi rank lies fully in the h_front parking lane (90 m² on the road)
* the gardens taxi lay-by touches the carriageway (3.4 m² on the road, the rest cut into the gardens)
* the spawn disc has 30 m of clearance

**Car park:** b01516 (99 m) → decor; r02466 → car park.

**Script:**
* `removed_by_roads` check per chosen building (and the car-park fallback); a removed building turns its place into a BLOCKER (red on the PNG)
* `midtown_places_final.json` auto-replaces any remaining REVIEW door with the checked edge if that edge is ≤ 6 m from a road
* entrance verdict relaxed: OK ≤ 6 m, "forecourt" ≤ 12 m, REVIEW beyond (rev1 also flagged good doors that were simply not on the nearest edge)
* path checks ignore the path ends where they meet a sidewalk
* drawing fixes: separate side panel; paved pieces drawn one by one (rev1 blanked the lawn inside the west loop); buildings drawn after the open areas (rev1 hid r01720)

**Owner's city-wide rules (rev2), recorded in the JSON `meta`:**
* ONE factory (factory-worker job); all other warehouses and factories are decor and not in the legend
* each side job has its own depot: farming market (buy seeds, sell harvest), mining depot, timber depot, fish depot

None of these is in Midtown, so no Midtown place changes.

## 9. Job offices (rev3, owner rule 2026-12-23)

Every main job has its own office building with its job icon and an NPC desk (licence + missions). Desk rule, as in `job_offices.json`:
* NPC desk 4 m inside the door
* NPC 0.8 m behind the desk, facing the door
* player spot 1.2 m in front of the desk

| job | office | door [x,z] / heading | NPC desk | NPC stands / faces | player spot | job vehicles |
|---|---|---|---|---|---|---|
| سائق أجرة | b01362 (plaza) | (89.7, 14.6) / 62.2° | (86.2, 12.7) | (85.5, 12.3) / 62.2° | (87.3, 13.3) | 6 TAXI ONLY kerb bays, east street (96.5,−6)→(83,30) |
| سائق حافلة | b01345 bus terminal | (114.2, 233.7) / 63.0° | (110.6, 231.9) | (109.9, 231.5) / 63.0° | (111.7, 232.4) | 3 × 15 m kerb lay-by (111.3,257.4)→(131.7,217.4), buses facing −27°; *estimated* kerb offset |
| كهربائي | b01516 tower, ground floor | (97.5, −502.7) / 162.7° | (96.3, −498.9) | (96.1, −498.1) / 162.7° | (96.7, −500.1) | 5 vans 6.5 × 2.5 m parallel to the north face (82.6,−509.1)→(113.6,−499.5), facing 72.7°; driveway at the east end |

* **Electrician missions:** targets come from the roadgen props (317 street lights, 84 traffic lights in Midtown), so the job uses what is already built.
* **Spread:** taxi–bus 220 m, taxi–electrician 495 m, bus–electrician 714 m.
* **Script:** `midtown_plans.py` now checks that each NPC desk is inside its building and that each spawn row sits where it should: on the kerb lane for buses, on the forecourt and off the road for vans. It draws desks (blue dot) and spawn rows (blue line).

**City-wide** (`job_offices.json`):

| job | where |
|---|---|
| scooter delivery | Soho, building auto-picked |
| courier | post office, Manhattan |
| mechanic, trucker, factory | Docklands. ONE factory: b00788 recommended; b00789 → decor |
| garbage collector | **to place in east Brooklyn**: yard ≥ 2,500 m² on an avenue, ≥ 400 m from other offices, search centre (1300, −800) |

**Question:** docker, fishmonger and warehouse worker are not in the owner's new list. Proposed: the fish market becomes the fish depot, the warehouses become decor, and the port job is dropped unless wanted.

## 10. rev3 log (2026-12-23, after the pass-2 check run)

The pass-2 run (wider roads) found these; each is fixed in `midtown_places.json` and the script.

| item | check result | rev3 fix |
|---|---|---|
| civil protection b01347 | **cut by the roads** (65 m² overlap; gone from tile 11) | **new purpose-built 2-storey station on the rest of the plot** (original minus road + 1 m, about 570 m²), same location. Door, NPC desk and bays are computed on the new footprint (`midtown_places_final.json`) |
| bus terminal b01345 | **cut by the roads** (19 m²); bus row was off the road (0 m² on the footprint) | **new 2-storey terminal hall on the rest of the plot** (about 880 m²). Bus row is now computed from the WKB: walk out from the door to the road, then sidewalk 5 m + half a bay, 3 × 15 m along the face, buses with the building on their right |
| car park r02466 | survives; estimated north door was 26.8 m from any road | **south face (−355.7, 397.6), −30.5°**, 8.7 m forecourt |
| parking north b01513 | the new road crosses the lot (448 m²) | lot clipped to road + 0.5 m; driveway auto on the clipped road edge |
| fuel b01348 | lot overlaps the road by 39 m² | lot clipped the same way; flow unchanged |
| electrician b01516 | survives; the north forecourt shrank to ~2 m | vans moved to the **east yard** (20 m deep): 4 bays (123.3,−490.7)→(115.7,−465.8), facing 163° |
| car-park fallback r02436 | cut by the roads | dropped as the fallback |
| plaza | 1 palm 0.4 m from the edge | dropped (15 palms) |
| gardens | south walk grazed the sliver building (50 m²) | moved 4–5 m east |
| `district_plans.py midtown` | crashed (`vehicle_spawn` was a text note) | type-guarded |

Unchanged and confirmed by the run: hospital, taxi, general stores, both ATMs, east parking, plaza (15,031 m², 30 m clear around spawn), gardens (52,382 m²), and both taxi ranks.

**Owner decisions applied:**
* café = مقهى under المتاجر (Soho)
* barbers kept under المتاجر
* ONE factory = b00788 (Docklands); b00789 → decor (`job_offices.json`)

**Still to do:** one run of `midtown_plans.py` on the pass-2 footprint. Then:
* act on any BLOCKER (building cut by the roads)
* confirm the car-park door (the only `estimated` point left)
* look at the three new PNGs
