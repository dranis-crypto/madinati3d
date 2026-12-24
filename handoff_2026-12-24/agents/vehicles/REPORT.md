# Madinati3D — Vehicles report (vehicle specialist)

![lineup](previews/lineup.jpg)

*True-scale lineup (50 px = 1 m, front to the left). All hero renders: `previews/all_vehicles.jpg`; 4-view brand audit of every vehicle: `previews/audit/`; driver-seat X-ray checks: `previews/seats/`.*

## ملخص للمالك (بالعربية)

- **39 مركبة جاهزة** لـ Godot 4.8 (هاتف، Mobile): الإسعاف، الحماية المدنية (إطفاء + إنقاذ)، الشرطة، الجيش، الصحافة، الطاكسي، الحافلة، شاحنتا النظافة، دراجة التوصيل، سيارة التوصيل، شاحنة حاويات + رأس قاطرة ومقطورة، شاحنة إغاثة الطرق، شاحنة صيانة، شاحنة الكهربائي، و**20 مركبة مدنية** في ثلاث فئات (بطيئة 4، عادية 10، سريعة 6 منها 3 دراجات نارية).
- **الترخيص:** كل النماذج **CC BY 4.0** مع اسم المؤلف ورابط Sketchfab في `out/CREDITS_vehicles.txt`.
- **قيادة واقعية لكل مركبة (حسب قرارك):** التسارع والسرعة القصوى والفرامل معايرة داخل Godot 4.8 نفسه بالكود الذي سيُستعمل في اللعبة: كل المركبات الـ38 القابلة للقيادة تحقق زمن 0-100 (أو 0-60 للشاحنات) بدقة ±0.3 ث، والسرعة القصوى بدقة 2%، والكبح بقوة واقعية لكل فئة (سيارة رياضية 1.0g، سيارة عادية 0.85g، شاحنة 0.55g، حافلة 0.5g). الرجوع للخلف محدود بـ 25 كم/س.
- **الدراجات:** أضفت نظام توازن (ميلان في المنعطفات + بقاء الدراجة واقفة عند التوقف). تم اختباره: لا تسقط في التعرج ولا عند الوقوف.
- **الشعارات:** أُزيلت آخر الآثار (شارات GT-R وGT، كتابات NR وHONDA، شعار UAZ على البوخانكا وعلى سيارة الجيش، شعار وكتابة فيات). **راجعت صور قريبة من 4 جهات لكل المركبات الـ39**: لم يبق أي شعار أو اسم تجاري مقروء. (أشكال بعض السيارات تبقى قريبة من السيارات الحقيقية، مثل اللوغان الحالية.)
- **الجلوس والدخول/الخروج:** حسبت مكان المقعد وباب الدخول لكل مركبة بالنسبة لقيم اللوغان في `main.gd`، وتحققت منها بصور شفافة. الحافلة والشاحنات تحتاج تعديل صغير في `main.gd` (المسافة تُقاس من الباب وليس من مركز المركبة) — موجود في `INTEGRATION.md`.
- **التركيب في اللعبة:** `INTEGRATION.md` فيه الكود الدقيق: دالة `make_vehicle(id, pos, ry)` وتعديلات أسطر `main.gd` v0.39، وتغيير سطر واحد في `jobs_bridge.gd` لاستبدال سيارة الإسعاف المؤقتة (اللوغان) بسيارة الإسعاف الحقيقية. الكود تم فحصه داخل Godot 4.8.
- **تصحيح صريح:** في الجولة الأولى كانت دراجة التوصيل مقلوبة الاتجاه (الصندوق في الأمام). تم تصحيحها وإعادة معايرتها.

## 1. Deliverables (`/home/claude/agents/vehicles/`)

| path | content |
|---|---|
| `out/<id>.glb` | 39 normalised vehicles |
| `out/vehicles.json` | specs + Godot parameters + seat/door/pedal/steering-wheel + two-wheeler balance + `sim_check` (measured) + source/credit |
| `out/CREDITS_vehicles.txt` | attribution (CC BY 4.0, author + URL) |
| `godot_kit/vehicle_kit.gd` | runtime kit: `spawn`, `drive_step`, `stability_step`, `balance_step` (the code that was tested) |
| `INTEGRATION.md` | exact main.gd / jobs_bridge.gd code for `make_vehicle(id, pos, ry)` |
| `godot_test/` | headless Godot 4.8 tests: `kit_test.tscn` (spawn→accel→top speed→brake→reverse, bikes slalom), `test.tscn`, `logan.tscn`, `bike_dbg.tscn` |
| `cfg/` | `vehicles_cfg.json` (pipeline incl. emblem removal), `seat_calib.json` |
| `previews/` | `lineup.jpg`, `all_vehicles.jpg`, `<id>.png`, `side/`, `audit/` (4 views × 39), `seats/` (X-ray seat checks), `badges/` |
| `scripts/` | Blender pipeline (`normalize.py`), liveries, spec generation, calibration (engine, brakes), seat calibration, audits |

## 2. Vehicles

Budgets: cars/vans ≤ 25k tris, trucks/bus ≤ 40k, two-wheelers ≤ 10k; textures ≤ 1024 px (2048 only for the bus and trailer livery atlases). All within budget. "(sim)" = measured in headless Godot 4.8 with `vehicle_kit.gd`.

| id | in-game name | tier | source → author | tris | max tex | surfaces | wheels | glass | top km/h | 0-100 / 0-60 s (sim) | brake g (sim) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `ambulance` | إسعاف المدينة — Ambulance | service | Rettungswagen / Krankenwagen /  Ambulance → GRIP420 | 24250 | 1024 | 11 | 4 | yes | 140 | 19.0 (0-100) / 19.1 | 0.74 |
| `rescue_van` | الحماية المدنية — Rescue van | service | Rettungswagen / Krankenwagen /  Ambulance → GRIP420 | 24250 | 1024 | 11 | 4 | yes | 135 | 21.0 (0-100) / 21.1 | 0.74 |
| `police` | شرطة — Patrol sedan | service | Generic civil service vehicles pack → comrade1280 | 10190 | 1024 | 9 | 4 | yes | 210 | 8.5 (0-100) / 8.6 | 0.86 |
| `fire_truck` | الحماية المدنية — Fire engine | service | Generic civil service vehicles pack → comrade1280 | 13618 | 1024 | 9 | 4 | yes | 100 | 22.0 (0-60) / 22.0 | 0.53 |
| `army_truck` | Army 6x6 cargo truck | service | Kamaz 5330 → davidbroutian | 19620 | 1024 | 16 | 6 | yes | 90 | 26.0 (0-60) / 26.0 | 0.52 |
| `army_jeep` | Army light 4x4 | service | UAZ 001 УАЗ → hawol | 10618 | 1024 | 5 | 4 | baked | 115 | 32.0 (0-100) / 32.1 | 0.72 |
| `press_van` | صحافة — Press minivan | service | Generic passenger car pack → comrade1280 | 9370 | 1024 | 8 | 4 | yes | 175 | 12.5 (0-100) / 12.6 | 0.79 |
| `taxi` | طاكسي — Taxi saloon | service | 1994 Peugeot 405 GLX (facelift version) → Mehrdad995GTa | 24468 | 1024 | 14 | 4 | baked | 175 | 11.5 (0-100) / 11.5 | 0.84 |
| `bus` | حافلات المدينة — City bus | service | Low-Poly Stadtbus mit Interieur → VIS-All | 13958 | 2048 | 25 | 4 | yes | 80 | 20.0 (0-60) / 20.0 | 0.49 |
| `garbage_truck` | نظافة المدينة — Refuse truck 2-axle | service | Maintenance vehicles → ondrasaur | 7678 | 1024 | 6 | 4 | baked | 90 | 28.0 (0-60) / 28.0 | 0.53 |
| `garbage_truck_xl` | نظافة المدينة — Refuse truck 3-axle | service | Maintenance vehicles → ondrasaur | 7578 | 1024 | 8 | 6 | baked | 85 | 34.0 (0-60) / 34.1 | 0.56 |
| `delivery_scooter` | توصيل — Delivery scooter 125 | service | Yellow scooter → Pavlo_Holubov | 9711 | 1024 | 4 | 2 | baked | 95 | 7.5 (0-60) / 7.6 | 0.72 |
| `courier_van` | توصيل سريع — Courier van | service | Generic civil service vehicles pack → comrade1280 | 7429 | 1024 | 8 | 4 | yes | 160 | 15.0 (0-100) / 15.1 | 0.74 |
| `cargo_truck` | النور للنقل — Container truck 6x4 | job_truck | Maintenance vehicles → ondrasaur | 6316 | 1024 | 8 | 6 | baked | 90 | 30.0 (0-60) / 30.0 | 0.56 |
| `semi_tractor` | النور للنقل — Tractor unit 6x4 | job_truck | Scania truck → PusztaiAndras | 38800 | 1024 | 31 | 6 | yes | 90 | 25.0 (0-60) / 25.0 | 0.55 |
| `semi_trailer` | Semi-trailer (2-axle box) | job_truck | Truck Trailer → cmitche1 | 8338 | 2048 | 7 | 4 | baked | 90 | - | - |
| `tow_truck` | إغاثة الطرق — Flatbed tow truck | service | Generic civil service vehicles pack → comrade1280 | 8853 | 1024 | 9 | 4 | yes | 100 | 18.0 (0-60) / 18.1 | 0.59 |
| `service_pickup` | صيانة متنقلة — Mechanic service pickup | service | Generic civil service vehicles pack → comrade1280 | 8976 | 1024 | 9 | 4 | yes | 150 | 16.0 (0-100) / 16.1 | 0.79 |
| `utility_platform` | كهرباء المدينة — Electrician platform pickup | service | Maintenance vehicles → ondrasaur | 3392 | 1024 | 6 | 4 | baked | 140 | 17.0 (0-100) / 17.1 | 0.79 |
| `civ_bukhanka` | Atlas Qafila (van) | civ_slow | Uaz 452 → egelsky | 7970 | 1024 | 6 | 4 | yes | 105 | 30.0 (0-100) / 30.0 | 0.63 |
| `civ_504_break` | Nakhla Rihla (estate) | civ_slow | Peugeot 504 break → medraphc | 9739 | colours | 22 | 4 | yes | 150 | 16.5 (0-100) / 16.6 | 0.69 |
| `civ_404_pickup` | Nakhla Hamal (pick-up) | civ_slow | Peugeot 404 Pick-up → medraphc | 16181 | colours | 21 | 4 | yes | 125 | 24.0 (0-100) / 24.1 | 0.63 |
| `civ_compact` | Rimal Mini (city car) | civ_slow | Generic passenger car pack → comrade1280 | 7257 | 1024 | 7 | 4 | yes | 150 | 14.5 (0-100) / 14.6 | 0.83 |
| `civ_hatchback` | Badr Hatch 1.4 | civ_normal | Generic passenger car pack → comrade1280 | 6808 | 1024 | 7 | 4 | yes | 178 | 11.8 (0-100) / 11.9 | 0.84 |
| `civ_sedan` | Badr Saloon 1.6 | civ_normal | Generic passenger car pack → comrade1280 | 7122 | 1024 | 7 | 4 | yes | 185 | 11.0 (0-100) / 11.1 | 0.85 |
| `civ_wagon` | Badr Break 1.6 | civ_normal | Generic passenger car pack → comrade1280 | 6982 | 1024 | 7 | 4 | yes | 180 | 12.4 (0-100) / 12.5 | 0.84 |
| `civ_punto` | Hilal GT (hot hatch) | civ_normal | (FREE) 1995 Fiat Punto GT → lionsharp | 24249 | 1024 | 13 | 4 | yes | 200 | 8.2 (0-100) / 8.3 | 0.91 |
| `civ_suv` | Saqr 4x4 (SUV) | civ_normal | Generic passenger car pack → comrade1280 | 7950 | 1024 | 11 | 4 | yes | 180 | 10.5 (0-100) / 10.6 | 0.81 |
| `civ_offroad` | Jabal 4x4 (off-roader) | civ_normal | Generic passenger car pack → comrade1280 | 6502 | 1024 | 7 | 4 | yes | 160 | 13.5 (0-100) / 13.6 | 0.75 |
| `civ_pickup` | Saqr Double-Cab (pick-up) | civ_normal | Generic passenger car pack → comrade1280 | 6917 | 1024 | 7 | 4 | yes | 170 | 12.8 (0-100) / 12.9 | 0.8 |
| `civ_l200` | Atlas Pick-up 4x4 | civ_normal | Mitsubishi L200 → David_Holiday | 24164 | 512 | 38 | 4 | yes | 165 | 12.0 (0-100) / 12.1 | 0.8 |
| `civ_evoque` | Majd Coupe-SUV (luxury) | civ_normal | Range Rover Evoque → minghau | 24249 | 1024 | 8 | 4 | yes | 213 | 8.0 (0-100) / 8.1 | 0.92 |
| `moto_cb750` | Ghazal 750 Classic (motorbike) | civ_normal | Honda CB 750 F Super Sport 1970💛 → Alex.Ka. | 9700 | 1024 | 27 | 2 | baked | 200 | 5.5 (0-100) / 5.3 | 0.85 |
| `civ_coupe` | Najm Coupe 2.0 | civ_fast | Generic passenger car pack → comrade1280 | 6022 | 1024 | 7 | 4 | yes | 230 | 6.8 (0-100) / 6.8 | 1.02 |
| `civ_930` | Qamar Turbo (classic sports) | civ_fast | Porsche 911 (930) Turbo 1975 → Lexyc16 | 24249 | 1024 | 23 | 4 | baked | 260 | 5.2 (0-100) / 5.2 | 1.04 |
| `civ_r34` | Raad GT (AWD coupe) | civ_fast | Nissan Skyline R34 GT-R → Lexyc16 | 24249 | 1024 | 22 | 4 | baked | 250 | 4.9 (0-100) / 4.9 | 1.01 |
| `civ_sport` | Falak S (supercar) | civ_fast | Generic passenger car pack → comrade1280 | 6268 | 1024 | 7 | 4 | yes | 300 | 3.6 (0-100) / 3.6 | 1.02 |
| `moto_z1000` | Assifa 1000 (naked bike) | civ_fast | Z1000 2014 → EmanuelRestrepoVelez | 9700 | 1024 | 15 | 2 | yes | 245 | 3.0 (0-100) / 3.0 | 0.97 |
| `moto_nr750` | Barq 750R (sport bike) | civ_fast | Honda NR750 1994 → comrade1280 | 9700 | 1024 | 14 | 2 | yes | 260 | 3.2 (0-100) / 3.2 | 0.98 |

Tiers: **slow** bukhanka, 504 break, 404 pick-up, compact; **normal** hatchback, sedan, wagon, Punto GT, SUV, off-roader, pickup, L200, Evoque, CB750; **fast** coupe, 930, R34, supercar, Z1000, NR750. In-game names are fictional; real model names only in credits.

## 3. Sources, licences, network

- All 22 source models are **CC BY 4.0**, verified twice: Objaverse metadata (licence at mirror time) **and** the live Sketchfab API (2026-12-23). Full list with URLs: `out/CREDITS_vehicles.txt`, raw data `dl/sources.json`.
- **How they were obtained without a Sketchfab login:** the public Sketchfab search API (no login) was used for scouting (≈1 500 candidates, CC BY/CC0, downloadable only); the files themselves came from the **Objaverse** mirror on Hugging Face (`allenai/objaverse`), which redistributes Sketchfab models under their original CC licences. *Lead: please confirm you are fine with this route; the attribution is unchanged (Sketchfab author + URL).*
- Network results: Poly Haven API OK (no drivable vehicles; only `covered_car`, tyres, rims — usable as props), ambientCG OK (no vehicles), Sketchfab API OK, Hugging Face OK, quaternius.com OK (stylised low-poly → excluded, owner wants realistic), opengameart.org reachable (not mined: quality too low for the target). **Blocked:** kenney.nl 403, poly.pizza 403, free3d.com 403, api.github.com 403 (github.com 400), Wikimedia Commons 429 (rate-limited).
- CC0 vehicles of acceptable realism were not found in the reachable CC0 libraries.

## 4. Pipeline conventions (unchanged, match car_logan.glb)

Forward = +Z (Godot), driver/left = +X, metres, origin on the ground; wheels `Wheel_FL/FR/RL/RR` (+`RL2/RR2`, `Wheel_F/R` for bikes) at the wheel centre; `Glass` separate on 28 of 39; `Livery` decals (alpha scissor); markers `Seat_Driver`/`DoorHinge_FL` (superseded by `vehicles.json → godot.seat`). No source has opening doors; only the 504 has a separate steering wheel.

## 5. This round (owner decisions)

1. **Brand traces removed and re-audited.** R34 GT-R/GT badges (separate meshes deleted), NR750 NR/HONDA (painted out in base colour **and** ORM/normal maps — the relief survived in those maps before), bukhanka UAZ emblem (a decal polygon overlapping the panel: deleted by UV region), UAZ jeep grille emblem (texture clone-fill from the grille pattern), Punto Fiat bars and "Punto GT" lettering (decal polygons deleted). New tools in `normalize.py`: `erase_faces`, `erase_uv`, `erase_box`, `tex_paint` (all maps of a material, flat-normal for normal maps, clone fill), `tex_recolor`. **4-view close-ups of all 39 reviewed** (`previews/audit/`): no readable brand mark remains.
2. **Realistic driving for every vehicle.** Engine force + linear damping calibrated to the real 0-100/0-60 and top speed; brakes calibrated to class decelerations; all verified through `vehicle_kit.gd` in headless Godot 4.8 — 38/38 pass (acceleration ±0.3 s, top speed ≥ 97 %, deceleration ±6 %, upright at the end).
3. **Two-wheeler balance helper** (`balance_step`): roll PD controller toward the physical lean angle `atan(v²·tan(δ)/(wheelbase·g))`, clamped to `max_lean_deg`; steering limited to what that lean allows at the current speed; upright "kickstand" hold below 1.6 m/s; parked bikes balanced every frame (`vehicles_idle`). Tested: 8 s slalom at speed, lean 8–20°, never falls; gains above kp 30 made the bike oscillate and fall (tested and rejected).
4. **Seat / door calibrated against the Logan** (`SEAT`/`DOOR` in main.gd): vertical ray columns at the driver position on each GLB and on the Logan (rig root 0.733 m under the measured cushion, door spot 0.25 m+ outside the collision box, seat x = 0.466 × half-width); class rules for hollow cabins; checked with X-ray renders (`previews/seats/`). Found and fixed: the bus/trucks could never be entered with the current 3.5 m-from-origin test (bus door 5.1 m from origin) → measure to the door spot (INTEGRATION.md §3).
5. **INTEGRATION.md** with the exact main.gd v0.39 edits, `make_vehicle(id, pos, ry)`, and the jobs-bridge change for the real ambulance. Snippets parse-checked with Godot 4.8 `--check-only`.
6. **Correction:** `delivery_scooter` was oriented backwards in round 1 (box over the front wheel); flipped, livery rebuilt, re-calibrated.

## 6. Integration (summary — details in INTEGRATION.md)

Copy `out/*.glb`, `out/vehicles.json`, `godot_kit/vehicle_kit.gd` to `res://vehicles/`; add `make_vehicle()`, `seat_pos()/door_pos()`, `vehicles_idle()`, `set_hands_for_car()`; replace the Logan-only throttle block with `VK.drive_step(...)`, mass-scale `car_stability()` (identical for the Logan), measure entry distance to the door spot; in `jobs_bridge.gd` spawn `main.make_vehicle("ambulance", …)` instead of the Logan placeholder. The Logan path keeps working unchanged (no meta → Logan constants).

## 7. Sketchfab models the lead should download (better European/Maghrebi fits, CC BY, not available in the mirror or too heavy for the 2 GB limit here)

| role | UID | title (author) | tris | tex |
|---|---|---|---|---|
| fire truck (EU) | `403fbe45460041c2a97031d0635634cf` | German Ladder Fire Truck, MAN TGA (cm_dp) | 50k | 2048 |
| box truck | `b0e8788b6b774fe3a18eda1895a2b8fe` | Box-truck (CristianRus) | 31k | 2048 |
| box truck alt | `610d6cb8a1194bd4b7312814f2fce80e` | 2010 MAN TGX Rigid Box (tonielpro520) | 51k | 128 |
| semi tractor (EU, lighter) | `34ce748d9a4b4de7b035cfe5cb97f5d1` | MAN TGX 2010 V8 (DevPoly3D) | 38k | 1024 |
| semi tractor alt | `314722c6a2f9471c99289d4ae55ef232` | Mercedes-Benz Actros MP4 2016 (szymonpasterczyk) | 136k | 4096 |
| courier/press van (EU) | `f69de1315bb049c8946d57f6006acd73` | Mercedes Benz Sprinter 2006 (Max-7215) — in mirror but 26×4096 textures | 38k | 4096 |
| courier van | `30003fba5b074d6eb7bc74fd5e1e7d19` | Iveco Daily Van 2014 (Max-7215) | 90k | 4096 |
| courier van | `0b2f1ad95a79419f9a092420024d329c` | European Delivery Van (evan.hiltz) | 21k | 4096 |
| small van | `f5ba0e1aeb2a4fb58e7c3a6264fec7c7` | Renault Kangoo 1997 (zapkolenko07) | 22k | 1024 |
| police (Maghreb-style) | `e79da4a4738542e5874e6f6675456480` | Skoda Rapid Spaceback Algeria (belmihoubm1) | 264k | 2048 |
| police/gendarmerie | `0b2f13be68734710b620a87088b82ad3` | Ford Focus MK1 Gendarmerie (szymonpasterczyk) | 80k | – |
| city bus (EU) | `6a5c6c970ab34a869c2be6b34c678aea` | Mercedes-Benz Citaro (vj32621) | 21k | 2048 |
| SUV (Maghreb) | `aa2e9feeda3a4aceb1405c41df5d4539` | Dacia Duster MK1 (szymonpasterczyk) | 121k | 2048 |
| family car | `afa4fcce8b1245b587ef42a70ae6b973` | Peugeot 508 MK1 (szymonpasterczyk) | 89k | 2048 |
| city car | `b3c8e76124c641e9ba30015a14929218` | Kia Picanto MK1 (szymonpasterczyk) | 29k | – |
| army jeep alt | `0fbbc07768a5456c9f6f8c9c7e048d28` | Land Rover Defender 110 Double Cab (ddiaz-design) | 111k | 2048 |
| army truck alt | `6348951a604144f084ae059dfd227b6b` | Unimog U1350L (KojfDiscord) | 22k | 2048 |
| delivery scooter | `c98a5ae880134148a2a9d6ff5c400879` | Yamaha NMAX 155 (arabacaruby20) | 85k | 2048 |
| delivery scooter | `07e1bc00d26f44958c0fa8062ce94e36` | Honda SH 125 (steveconrad82) | 92k | 4096 |
| delivery scooter | `c2f8e53e5ce54c2786e7b95e4ee93f58` | Piaggio Vespa 125 LX (axlvisual) | 100k | 8192 |

All are CC BY ("CC Attribution" on the Sketchfab API). Put the downloaded `.glb` in `dl/glb/<uid>.glb`, add an entry in `cfg/vehicles_cfg.json`, and run `scripts/run_all.sh <id>`, `scripts/liveries.py <id>`, `scripts/gen_vehicles_json.py`, `scripts/calibrate.py` — or hand them back to me. Real-brand models need the emblem pass (§4).

## 8. Remaining issues (honest list)

- **Bike lean under-tracks** the ideal angle (≈ half; stable); the car enter/exit animation is used for bikes too (needs mount/dismount clips). High-cab vehicles (trucks, bus, Sprinter, bukhanka) reuse the Logan `sit_in` lerp: the rider rises from the ground to a 1.2–1.6 m seat (a climb-in clip would look better).
- **Pedal IK** in the rig is hard-coded for cars; trucks/bus feet are ~0.10 m too far forward unless the optional rig patch (INTEGRATION.md §5) is applied.
- **Semi-trailer hitch** not implemented/tested (gameplay code): the trailer GLB has its own wheels and specs; a joint at the kingpin is needed.
- **US styling** (fire truck, police, courier van, tow, service pickup) and the **container truck** instead of a closed box truck — European replacements in §7.
- Real car **shapes** remain recognisable (as with the Logan); no emblems, badges, brand text or real plates remain.
- **Liveries/colours are placeholders** for art-director (`scripts/liveries.py → PAL`). Faint shading remains where the Punto badges were (not readable).
- Calibration was done on flat ground without driver/passenger mass (not measured with a rider). If the game adds rider mass to the body, two-wheelers and small cars will be slower: re-run `calibrate.py` / `calibrate_brakes.py` / the kit test with that mass.
- No `docs/engine-reference/` in the project: VehicleBody3D behaviour (engine force per traction wheel, damping as drag) was verified on the pinned Godot 4.8 binary.
