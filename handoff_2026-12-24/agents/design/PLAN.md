# Madinati3D – design plan for the next public places

Author: level/map design agent · Date: 2026-12-22 · Status: proposal. No game files were changed.

Files in `/home/claude/agents/design/`:

| file | what it is |
|---|---|
| `site_plan.png` | **The proposed town-centre layout** (lots, streets, square, entrances) over the real PLATEAU roofs, Godot coordinates |
| `site_overview.png` | 700 m × 700 m top view around the hospital, 50 m grid in Godot x / z |
| `site_zoom.png` | 300 m × 390 m top view, 20 m grid, no proposals (the clean "before" view) |
| `icons.png` | Map-icon mock-up: all 9 types at large size and at true minimap/full-map size, with Arabic names |
| `poi_icon_snippet.gd` | Proposed GDScript for `poi_icon()`, generated from the same geometry table as `icons.png` |
| `sites.json` | The lot / street / building rectangles used for `site_plan.png` (Godot x, z) |
| `tools/*.py` | Scripts that made the images: triangle extraction from `g11.glb`/`b11.glb` (Blender bpy), PIL rendering, building lookup |

---

## 0. What I found in the world (why the plan looks the way it does)

* **Coordinates.** Godot = map (x east, y north) as `(x, height, -y)`. The hospital lot is map (28,150) ±38/39 m → **Godot x −10…66, z −189…−111**, and `HOSP_POS = (28, 8.45, −150)`. The entrance faces south (+z), and the hospital's own site plan puts "الشارع" in front of it at Godot z ≈ −102…−109.
* **Spawn.** `tokyo_spawn()` casts rays outward from (0,0), and (0,0) is open ground, so **players spawn at Godot ≈ (0, 7.7, 0)**, 140 m south of the hospital door. Everything near spawn is what new players see first.
* **There is a large free area.** Between the Tokyo-station tracks (west) and the Yaesu blocks (east) the data holds **no buildings in about 160 m × 160 m south of the hospital** (Godot x −45…125, z −100…+50). There is also a smaller free strip north of the hospital (x 15…85, z −238…−196). Ground there is the PLATEAU DEM and is **almost flat: y 7.4–8.0** (one DEM dip to 6.0 at x 105, z −104). No PLATEAU buildings have to be deleted, apart from one 3 m-high canopy (see the garage lot).
* **No roads exist.** The ground is a single asphalt DEM surface, so "streets" are only the gaps between buildings. The new places therefore need a small street network of their own (kerbs, sidewalks, markings), built the same way as the hospital grounds in `exterior.py`.
* **The access problem north of the hospital.** The gap between the hospital lot (x 66) and the next PLATEAU block is only **about 4 m** (a 32 m tower at x 69–93, z −170…−140). The north strip cannot be reached by car without deleting part of a tower, so I keep it as a **future** lot.
* **APK budget is already the main risk.** The APK grew from 116 MB (v0.32) to **191 MB (v0.35)**, mostly from the hospital (`hospital_props.glb` 25 MB plus 1K PBR maps for every Sketchfab prop). 8 more places at hospital cost would be about 700 MB, so every place below has a hard size budget (§4).

---

## 1. Ranked list of the next 8 public places

Ranking uses three questions: (a) does roleplay need it, (b) which jobs does it unlock, (c) does it link to what exists (hospital, car, characters)? Cost decides the *build order* in §4, which is not exactly the same as this ranking.

| # | Place | Arabic name (UI) | Map type key | Core RP value | Jobs enabled |
|---|---|---|---|---|---|
| 1 | Police station | **مركز الشرطة** | `police` | Law and order. Partner service to the hospital (EMS + police), arrests, jail, crime RP | شرطي (officer), رئيس المركز (chief), عون الاستقبال/المناوبة (desk/dispatcher); gives criminals a reason to play |
| 2 | Town hall | **البلدية** | `town_hall` | Identity, papers and the **job centre (وكالة التشغيل)** where players pick a job. That is the system `is_staff()` is waiting for (its TODO says "when jobs/login exist"). Weddings at the mairie are a big Algerian RP moment | رئيس البلدية (mayor), موظف الحالة المدنية (clerk), عون أمن (guard) |
| 3 | Supermarket | **سوبر ماركت** (colloquial: سوبيرات) | `supermarket` | Main buy loop: food, drinks, basic items. Robbery target | قابض/قابضة (cashier), عامل رفوف (stocker), سائق توصيل (delivery) |
| 4 | Gas station | **محطة الوقود** | `fuel` | Fuel for the existing car (adds a fuel gauge to the car UI), quick social stop, robbery target | pompiste (attendant; in Algeria an attendant fills your car), قابض (kiosk cashier), later tanker driver |
| 5 | Bank | **البنك** (signage: بنك المدينة) | `bank` | Salaries, accounts, ATM in the façade, **vault robbery**, the biggest police scenario | موظف بنك (teller), مدير الوكالة (manager), عون أمن (guard), سائق نقل الأموال (cash van) |
| 6 | Mechanic + car dealer | **ميكانيك ومعرض السيارات** | `garage` | Buy cars (today there is one Logan), repair/tow damaged cars | ميكانيكي (mechanic), بائع سيارات (salesman), سائق شاحنة القطر (tow driver) |
| 7 | Café | **مقهى الساحة** | `cafe` | Social hub on the spawn square: sit, talk, football on TV. Very Algerian | قهواجي (waiter/barista), صاحب المقهى (owner) |
| 8 | Clothes shop | **محل الملابس** (colloquial: بوتيك) | `clothes` | Change outfit or character (connects to the existing `CHARS` / `set_model()` / `dress()` system) | بائع/بائعة (shop assistant) |

Later candidates (not ranked): **مكتب البريد** (post office: cash and CCP accounts, very Algerian, but must use no Algérie Poste branding), **مدرسة تعليم السياقة** (driving school: licences), **مسجد** (mosque: culturally central; if built, make it a no-crime safe zone and treat it respectfully), and **عمارات سكنية** (apartments, for the north future lot).

### 1.1 Police station – مركز الشرطة
* **Lot** 40 × 45 m. **Building** 32 × 18 m, **2 floors** + flat roof (floor-to-floor 3.8 m, same as the hospital so the lift code can be reused).
* **Ground floor (public + custody):** entrance hall and public reception counter (الاستقبال / إيداع الشكاوى), waiting benches, 2 interview rooms (غرفة الاستجواب, one with one-way glass), booking/fingerprint room, **3 holding cells + cell corridor (الزنزانات)**, equipment room (staff only), lockers + showers, WC, stairs.
* **First floor (staff):** chief's office (مكتب رئيس المركز), operations/dispatch room with a CCTV screen wall (غرفة العمليات), briefing room, archive, break room.
* **Exterior:** forecourt on Street A with a flagpole and a lit "الشرطة" sign, 2 public bays. **Secure rear yard** with 6 police-car bays and a sally port into the custody area, plus a **staff-only barrier gate** onto Street D (reuse `barrier_update()` with a police role).
* **Priority:** interior 60 / exterior 40. Do the reception and cells first, because that is where RP happens. The first floor can stay locked for the first APK.

### 1.2 Town hall – البلدية
* **Lot** 44 × 52 m. **Building** 24 × 32 m, **GF + 2 floors**, with a central entrance bay and a short clock/flag tower (a classic Algerian mairie silhouette: white walls, arches or colonnade, flags).
* **GF:** main hall (البهو) with **4 service windows**: الحالة المدنية (civil status / birth certificate), بطاقة التعريف وجواز السفر (ID), رخصة السياقة (licences), **وكالة التشغيل (job centre: choose or quit a job)**. Ticket screen, waiting chairs, information desk, WC.
* **1F:** wedding hall (قاعة الزواج والحفلات), council chamber (قاعة المداولات), mayor's office (مكتب رئيس البلدية) + secretary.
* **2F:** offices / archive. Not enterable at first (windows only).
* **Exterior:** wide steps and a colonnade facing **east onto the spawn square**, 2–3 Algerian flagpoles, a low hedge, staff parking at the back (west).
* **Priority:** exterior 60 / interior 40. It is the first thing a new player sees from spawn. Build the GF counters with the job-centre interaction early, and the 1F wedding hall in a later APK.

### 1.3 Supermarket – سوبر ماركت
* **Lot** 40 × 40 m. **Store** 34 × 21 m, **1 floor** (5 m clear), flat roof with AC units.
* **Rooms:** sales floor with 6 shelf aisles, fresh fruit & veg, **bakery corner (خبز / مخبزة)**, chilled wall fridges (dairy, drinks), 3 checkouts, trolley bay at the entrance, storeroom, manager office, staff WC, rear loading dock.
* **Exterior:** 16 front parking bays on Street A (one disabled bay, like the hospital), entrance canopy, illuminated generic sign, trolley shelter.
* **Priority:** interior 70 / exterior 30. Products must be cheap: baked shelf texture cards or a MultiMesh of a few low-poly packs, not thousands of real models.

### 1.4 Gas station – محطة الوقود
* **Lot** 30 × 33 m. **Canopy** 20 × 12 m over 2 islands × 2 pumps. **Kiosk** 14 × 8 m, **1 floor**.
* **Kiosk rooms:** small shop (counter, 2 shelves, drinks fridge), WC, storeroom.
* **Exterior:** canopy with emissive underside lights, 4 pumps showing بنزين / مازوت / **سيرغاز (GPL)**, a price totem with prices in **دج** (generic name "وقود المدينة", **no Naftal**), air/water point, in and out driveways onto Street A, optional car-wash bay (غسيل السيارات).
* **Priority:** exterior 85 / interior 15. This is the cheapest place, so it is a good quick win.

### 1.5 Bank – البنك (in the shop row)
* **Unit** 17 × 14 m at the **east end of the shop row** (next to Street B: a getaway route and an armoured-van bay at the back). **GF + 1F**.
* **GF:** banking hall with 3 teller windows behind glass (شبابيك), waiting chairs + ticket screen, **ATM in the façade (outside)**, manager's office, CCTV/security room, staff corridor to the **vault (الخزنة)** with a heavy round door and safe-deposit boxes.
* **1F:** offices and staff room (can stay closed at first).
* **Priority:** interior 80 / exterior 20. The façade is shared with the shop-row building.

### 1.6 Mechanic + car dealer – ميكانيك ومعرض السيارات
* **Lot** 41 × 45 m. **Showroom** 26 × 13 m: glass box, 1 tall floor + mezzanine sales office, 3–4 display cars inside. **Workshop** 30 × 19 m, **1 floor**: 3 repair bays (one with a car lift), 2 roll-up doors (reuse the hospital `Roll` door code), parts store, office, WC.
* **Exterior:** outdoor display/customer parking strip along Street B, a tow-truck bay, and a forecourt on Street A.
* **Priority:** showroom/exterior 60, workshop 40. The dealer needs **more car models**: CC0 or CC-BY generic cars with any logo/badge textures removed.
* **Site note:** the lot covers a **3.2 m low canopy** at Godot x −5…21, z −74…−56 (a PLATEAU component in `b11.glb`). It must be deleted in the same step that cuts the ground under the lots.

### 1.7 Café – مقهى الساحة (in the shop row)
* **Unit** 14 × 14 m at the **west end of the shop row**, GF only, plus a **6 m terrace on the square** (in front of the unit, facing spawn and the town hall).
* **Rooms:** bar counter with an espresso machine and a cake vitrine, 8 tables, wall TV (football), back kitchen/storage, WC.
* **Priority:** exterior/terrace 50 / interior 50. The terrace is visible from spawn, so it brings the square to life.

### 1.8 Clothes shop – محل الملابس (in the shop row)
* **Unit** 17 × 14 m, **middle of the shop row**, GF only.
* **Rooms:** sales floor with clothes racks and wall shelves, mirrors, **2 fitting rooms (where the outfit/character menu opens)**, cashier, stockroom.
* **Priority:** interior 70 / exterior 30.

**Why the three shops share one building ("عمارة المحلات"):** one 50 × 14 m two-storey building with an **arcade (أروقة) along the front**, a nod to the arcaded streets of Algiers. It gives one exterior model, one material set and one collision set for three places, about a third of the cost of three separate buildings. The upper floor can later become apartments or offices.

---

## 2. Locations (Godot world coordinates)

See **`site_plan.png`**. North is up (−z). The hospital (done) is at the top.

### 2.1 The street skeleton (build this first; everything plugs into it)

| element | Godot rect (x0, z0 → x1, z1) | role |
|---|---|---|
| **Street A** – شارع الاستقلال | (−45, −110) → (130, −98), 12 m | Main east–west street in front of the hospital (its plan already calls this "الشارع"). Every lot south of it faces north onto it |
| **Street B** – شارع أول نوفمبر | (40, −98) → (52, 58), 12 m | North–south street from Street A down past the square |
| **Street D** | (−62, −48) → (40, −36), 12 m | Back street: police yard gate, separates the "main street" lots from the square |
| **City square** – ساحة المدينة | (−15, −32) → (36, 20) | **Spawn (0,0) stays here**: paving, a fountain, trees, benches, lamps. The town hall, café terrace and shops face it |
| Future lot | (15, −238) → (85, −196) | North of the hospital. No car access yet (4 m gap), so reserve it for apartments later |

Street names are suggestions; any common Algerian street name works.

### 2.2 Lots

Origin convention: same as the hospital. Build in Blender with x east, y north, z up around the lot centre, and place in Godot at `POS + (x, z, −y)`. Origin height = highest DEM point in the lot + ~0.1 m (the DEM is 7.4–8.0 here). Cut the ground faces under each lot like `cut_ground.py` did for the hospital.

| # | place | lot rect (Godot x0,z0 → x1,z1) | size | origin POS | entrance faces | map pin (POIS pos) | walk from spawn / hospital door |
|---|---|---|---|---|---|---|---|
| 1 | مركز الشرطة | (−48, −95) → (−8, −50) | 40 × 45 | (−28, 7.8, −72.5) | north → Street A | (−28, 7.8, −93) | 78 m / 82 m |
| 6 | ميكانيك ومعرض السيارات | (−4, −95) → (37, −50) | 41 × 45 | (16.5, 7.9, −72.5) | north → Street A (workshop doors east → Street B) | (12, 7.9, −93) | 74 m / 70 m |
| 3 | سوبر ماركت | (55, −96) → (95, −56) | 40 × 40 | (75, 8.0, −76) | north → parking → Street A | (75, 8.0, −80) | 107 m / 82 m |
| 4 | محطة الوقود | (98, −97) → (128, −64) | 30 × 33 | (113, 8.0, −80.5) | north → Street A (in/out driveways) | (113, 8.0, −86) | 139 m / 108 m |
| 2 | البلدية | (−62, −30) → (−18, 22) | 44 × 52 | (−40, 7.7, −4) | east → square | (−30, 7.7, −4) | 40 m / 149 m |
| 7 | مقهى الساحة | shop row (−15, 24) → (38, 50); unit x −13…1 | 14 × 14 + terrace | row POS (11.5, 7.9, 37) | north → square | (−6, 7.9, 30) | 32 m / 170 m |
| 8 | محل الملابس | shop row, unit x 2…19 | 17 × 14 | (same row) | north → square | (10.5, 7.9, 32) | 34 m / 170 m |
| 5 | البنك | shop row, unit x 20…37 | 17 × 14 | (same row) | north → square; van bay east → Street B | (28.5, 7.9, 32) | 43 m / 172 m |

**Why these spots**
* **Street A "main street" (police, garage, market, fuel):** all four face the hospital across one street. Emergency services sit together (police 80 m from the ER), and cars can drive into all of them from one road. Fuel takes the **east corner**, where cars come in from the open east side. The market has its own front car park. All four lots are on empty, flat ground (0 % PLATEAU buildings, except the canopy on the garage lot).
* **Square around spawn (town hall, café, clothes, bank):** these are walk-in, social places, so they belong where players appear. Each is within **40 m of spawn**. The town hall's façade is the "postcard" view from spawn, and the café terrace fills the square with people. The bank is at the row end next to Street B, so robbers can escape and the police can block one street.
* **Distances fit the movement speeds** (walk 1.5 m/s, run 5.8 m/s): spawn → any place takes ≤ 25 s running, and spawn → hospital about 25 s.
* **Parking:** police yard 6 bays, market 16 bays, fuel 4 pump stands, garage display + customer strip, town hall staff parking. Kerbside parking on Streets B and D serves the shop row.

### 2.3 Site sketches (local layout, north at the top, not exactly to scale)

```
 1  POLICE  مركز الشرطة   (lot 40 x 45)                 STREET A (hospital across) 
 +--------------------------------------------+ z -95
 |  [P][P]   forecourt  (flag)  ▲ entrance  [sign]
 | +----------------------------------------+ |
 | | reception / | interview | interview |WC| |   building 32 x 18, GF
 | | waiting     |    1      |    2      |  | |   1F: chief, dispatch/CCTV,
 | |-------------+-----------+-----------+--| |       briefing, archive, break
 | | booking | cells x3 + corridor | lockers|stairs
 | +--------------------[sally port]--------+ |
 | secure yard: [P][P][P][P][P][P]            |
 +----------------------[=gate=]--------------+ z -50
                       STREET D
```
```
 6  GARAGE + DEALER  ميكانيك ومعرض السيارات (lot 41 x 45)
 +------------------------------------------+ z -95   STREET A
 |  forecourt        ▲                      | S
 | +-------------------------------+ display| T
 | | SHOWROOM (glass) 3-4 cars     | cars / | R
 | | mezzanine: sales office       | custom.| E
 | +-------------------------------+ parking| E
 |   (old 3 m canopy removed here)          | T
 | +------------------------------------+   |
 | | WORKSHOP: bay1(lift) bay2 bay3     |=roll doors=> B
 | | parts | office | WC                |   |
 | +------------------------------------+   |
 +------------------------------------------+ z -50
```
```
 3  SUPERMARKET  سوبر ماركت (lot 40 x 40)      4  FUEL  محطة الوقود (lot 30 x 33)
 +--------------------------------------+     +----------------------------+  STREET A
 | P P P P P P P P   in/out   P P P P P P |    |  IN ↓              ↑ OUT    |
 | P P P P P P P P            P P P P P P |    |  +----- canopy 20x12 ---+   |
 |      trolley ▲ entrance canopy        |     |  | [pump][pump]         |   |
 | +----------------------------------+  |     |  | [pump][pump]         |   |
 | | checkouts x3 | bakery | veg      |  |     |  +----------------------+   |
 | | aisles 1..6                       |  |    | air/water    +-kiosk-+ wash |
 | | fridges (dairy / drinks)  office |  |     | price totem  |shop|WC|     |
 | +---------------- storeroom / dock-+  |     |              +-------+      |
 +--------------------------------------+     +----------------------------+
```
```
 2  TOWN HALL  البلدية (lot 44 x 52)                 SQUARE ساحة المدينة (spawn)
 +-------------------------------------+      +--------------------------------+
 | staff     +--------------------+    |      |  trees      benches     trees  |
 | parking   | GF: hall + windows |    |      |                                |
 |           |  1 civil status    |    |      |      (fountain)    * spawn     |
 |           |  2 ID / passport   | steps ▶    |                                |
 |           |  3 licences        | flags|     |  lamps                 lamps   |
 |           |  4 JOB CENTRE      |    |      +--------------------------------+
 |           | 1F: wedding hall,  |    |      | café terrace (tables, parasols)|
 |           |  council, mayor    |    |      +=========== arcade =============+
 |           +--[clock/flag tower]+    |      | CAFÉ 14 | CLOTHES 17 | BANK 17 |=> ST B
 +-------------------------------------+      | bar,TV  | racks,     | tellers, |
                                               | 8 tables| 2 fitting  | ATM,vault|
                                               +--------------------------------+
                                                  rear service lane / cash-van bay
```

---

## 3. Map icons (consistent with the hospital)

Same style as the current hospital pin in `poi_icon()`: **flat rounded square, white 1 px border, soft drop shadow, white glyph**, size `s` = 9 on the minimap and 12 on the full map. Every glyph is drawn with `draw_colored_polygon` / `draw_rect` / `draw_circle` / `draw_polyline` (no emoji, no extra font), so it works on every phone. Mock-up: **`icons.png`**. Ready-to-paste code: **`poi_icon_snippet.gd`** (generated from the same geometry table).

| type key | Arabic name (label) | colour (Godot `Color`) | glyph |
|---|---|---|---|
| `hospital` | مستشفى المدينة | (0.85, 0.16, 0.18) red | "H" (unchanged) |
| `police` | مركز الشرطة | (0.13, 0.33, 0.75) blue | shield with a star cut-out |
| `town_hall` | البلدية | (0.45, 0.33, 0.70) purple | classical building: pediment, 4 columns, base |
| `supermarket` | سوبر ماركت | (0.16, 0.60, 0.32) green | shopping trolley |
| `fuel` | محطة الوقود | (0.93, 0.50, 0.08) orange | fuel pump with hose |
| `bank` | البنك | (0.04, 0.48, 0.46) teal | banknote (frame + centre coin) |
| `garage` | ميكانيك ومعرض السيارات | (0.36, 0.40, 0.47) slate | car seen from the front |
| `cafe` | مقهى الساحة | (0.52, 0.33, 0.18) brown | coffee cup with steam |
| `clothes` | محل الملابس | (0.82, 0.24, 0.54) pink | T-shirt |

Colours are chosen to be distinguishable from each other and from the dark map (#34383E) and grey roofs. Red stays reserved for the hospital/emergency, and orange (fuel) is clearly warmer and lighter than the hospital red.

Small code notes for whoever implements it (proposals only):
1. **Generalise `POIS`** into one `PLACES` table per place: `{type, name, pos (pin), origin, foot: [Rect2...], doors, role}`. `hosp_foot_draw()` then loops over all places, because our buildings are not in the baked `map.png`, and `is_staff()` becomes `has_role(place.role)`.
2. **Minimap declutter:** the minimap is 420 m across 230 px (0.55 px/m), so the 3 shop-row pins (17–20 m apart, about 10 px) would overlap 18 px icons. Rule: draw pins nearest-first and skip one whose centre is within `1.6*s` of a pin already drawn. The full map shows all of them when zoomed.
3. **Label centring on the full map:** the label is drawn at a fixed `x − 46`. Long names like "ميكانيك ومعرض السيارات" need `ar_font.get_string_size()` to centre them.
4. The corner radius becomes `s * 0.45` (= 4 px at s = 9, the current look) so the icons scale cleanly at s = 12.

---

## 4. Step order (small steps, images before every APK)

Use the same rhythm as the hospital: **2D plan image → Blender render(s) → in-game build → screenshots → APK**. The team approves each image before the next step. One APK should never contain more than one new place, so problems stay easy to pin down.

**Budget per place, checked before every APK:** exterior + interior glb ≤ **4 MB**, props glb ≤ **4 MB**, new textures ≤ **2 MB** (1K max, 512 for small props, reuse the hospital/ambientCG set first). **APK growth ≤ 8 MB per place**, and record APK size + FPS at spawn in each release note.

### Phase 0 – shared ground work (2 APKs)
1. **Plan images:** this plan's `site_plan.png` → the team approves the lot rectangles and street widths.
2. **Code refactor only (no art):** `PLACES` table, icons from `poi_icon_snippet.gd`, minimap declutter, `foot` drawing for every place. Image: full-map screenshot with placeholder pins at all 8 pin positions → **APK A**.
3. **Town-centre streets + square** (one `town_streets.glb`, built like `exterior.py`: kerbs, sidewalks, markings, zebra crossings, lamps, trees, benches, fountain). Also **one ground-cut script for all lots** (extend `cut_ground.py` to a list of rectangles; keep `g11` backed up) and **delete the 3 m canopy** at x −5…21, z −74…−56. Images: Blender top view + 2 eye-level renders from spawn → **APK B**.

### Phase 1 – police + town hall (the two systems RP needs)
4. Police: 2D floor plans (GF/1F) → Blender exterior render (2 views) → **APK: exterior + pin**.
5. Police GF interior (reception, interviews, cells) + staff gate (`barrier_update` with role) → interior renders → **APK**. The 1F follows in a later APK.
6. Town hall: plan → exterior render from spawn (this is the "postcard") → **APK: exterior**.
7. Town hall GF (4 windows; the job-centre window is the hook for the jobs system) → renders → **APK**. The 1F wedding hall comes later.

### Phase 2 – quick win + economy
8. Gas station (exterior almost entirely; generic brand, DA prices) → renders → **APK**. Optional: fuel gauge in the car HUD.
9. Supermarket exterior + parking → **APK**. Then the interior with shelf cards/MultiMesh and checkouts → **APK**.

### Phase 3 – shop row (3 places, 1 building)
10. Shop-row exterior with arcade + café terrace on the square → renders from spawn → **APK**.
11. Bank interior (tellers, ATM, vault door) → **APK**.
12. Café interior → **APK**. 13. Clothes shop interior + fitting-room hook to `set_model()`/`dress()` → **APK**.

### Phase 4 – cars
14. Showroom + workshop exterior, roll doors → **APK**. 15. Workshop interior + 2–3 new licence-clean car models → **APK**.

Every step: render images at ≤ 1200 px with Eevee/Workbench (only 2 CPU cores), no Godot editor runs on the build machine except for the export, and add a CREDITS.txt entry in the same commit as each new asset.

---

## 5. Risks and mitigations

### Performance on phones (Mobile renderer, 0.8 render scale, MSAA off)
* **The spawn view becomes the heaviest view.** Town hall, shop row, square and Street A lots are all visible from (0,0), on top of the hospital. Mitigations: exterior ≤ 60k triangles per building; interiors on the `In_` naming convention with `visibility_range_end` 60–90 m (as in the hospital); props 50–70 m; trees as cards (already done).
* **Collision cost:** the hospital creates a **trimesh shape for every exterior mesh**. For new places, export simple `Col_` box meshes and create `BoxShape3D`s from them. Use trimesh only for floors/ramps.
* **Lights:** the Mobile renderer supports only a few omni/spot lights per mesh (8 + 8) and they are expensive. Rely on emissive ceiling panels plus a few `L_` marker lights with distance fade (the existing system), no omni shadows, and split interior meshes per room so each mesh sees ≤ 8 lights.
* **Draw calls / memory:** merge static interior meshes per room and material, put shelf products on texture cards or a MultiMesh, and share one material cache across all places (extend `h_mat`'s cache). Everything is loaded in `_ready()` today, so with 8 places add **lazy loading of interiors and props** (`ResourceLoader.load_threaded_request` when the player is within ~120 m) to protect 3–4 GB RAM phones. Occlusion culling (`OccluderInstance3D`) is worth one test on a real phone before relying on it.
* **FPS check:** read `fps_label` at spawn, in the square, and inside each new interior on the slowest test phone after every APK, and stop if it drops.

### APK size
* Already **191 MB (v0.35)**. Google Play's limit for the base download is 200 MB (beyond that you need Play Asset Delivery), and Algerian players often download over mobile data. **Phase 0 should include a size clean-up before any new art**: duplicate prop texture variants, unused 1K normal/ARM maps for tiny props (use 512 or drop normals), unused files. A separate perf agent already lists orphan textures in `/home/claude/agents/perf/orphan_textures.txt`.
* Reuse one shared prop library (chairs, counters, shelves, plants, lamps, doors) for all 8 places instead of new Sketchfab packs per place. Hold each place to the ≤ 8 MB APK growth budget, or it does not ship.

### Legal / assets
* **No real brands anywhere:** fuel (no Naftal/Sonatrach), banks (no BNA, CPA, BEA, BADR, CNEP, Algérie Poste/CCP), supermarkets (no Uno, Ardis, Carrefour), phone operators (no Mobilis/Djezzy/Ooredoo ads), drinks/food on shelves (no Hamoud Boualem, Ifri, Coca-Cola labels), coffee brands, and car badges (**the existing Dacia Logan model's badges/logos should be checked and removed**). Use invented names: بنك المدينة، وقود المدينة، سوبر ماركت المدينة.
* **Police identity:** do not copy the official DGSN emblem or real uniforms/insignia exactly. Use the generic word "الشرطة" + an invented badge, in dark blue/white. Town hall: the national flag is fine; avoid reproducing official state seals. "بلدية المدينة" on the façade is enough.
* **Asset licences:** prefer CC0 (Poly Haven, ambientCG, Quaternius, Kenney). CC BY (Sketchfab) is fine with a CREDITS.txt line, as done for the hospital. **Reject CC BY-NC, "editorial" and ND models**, and anything ripped from other games. Re-check the licence on the model page at download time.
* **PLATEAU (CC BY 4.0):** attribution must stay in the credits. Cutting ground or deleting buildings is allowed under the licence.
* **Content:** robbery and arrest RP is fine but should stay non-graphic for the store rating. If a mosque is added later, make it a protected no-crime zone.

### Design risks
* **No road access to the north lot** (4 m gap at x 66–70). Leave it as "future" or delete part of the PLATEAU tower; do not route cars through the hospital grounds.
* **The west lots are about 1.5 m lower at the track side** (police and town hall DEM 6.2–7.7 at the far west edge). Put the slab at the lot's high point and add a low retaining edge or steps on the west side.
* **The DEM dip at Godot (105, −104)** on Street A in front of the fuel station: the street slab must cover it (do not follow the DEM).
* **Spawn must stay on open ground:** keep the square at (0,0) free of collision objects, or `tokyo_spawn()` will move players onto the nearest open ground somewhere else. A fixed spawn marker in the square would be safer.
