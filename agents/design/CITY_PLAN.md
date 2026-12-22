# Madinati3D – City Plan v2 (whole-map redesign, owner revisions applied)

Author: level/map design agent (working as level designer, art director, game designer and UX designer together) · 2026-12-22 · Status: **plan + data only. No game file was changed.** The main assistant applies it step by step after the owner approves.

**Changes since v1**
* **Highways:** real expressway network with interchanges, elevated decks and ramps, plus a designed cloverleaf, a riverside expressway, a "West Ring" that closes the loop, curvy Hyde Park drives, and 5 central roundabouts.
* **Map legend:** in Arabic.
* **Building programme:** fewer, purposeful places, ~1,300 homes as villas / mansions / low-rise, and gardens on the freed land.

The earlier `PLAN.md` (everything clustered south of the hospital) is obsolete.

## Deliverables (all in `/home/claude/agents/design/`)

| file | content |
|---|---|
| `CITY_PLAN.md` | this document |
| `roads.json` | **3,894 road segments, 1,464 junctions, 15 interchanges, 9 ramp terminals**, Godot coords. Expressway, ramp and park-road points are `[x, z, h]` (h = deck height above terrain, negative = tunnel). OSM attribution inside. |
| `buildings.json` | **2,027 functional buildings** (id, district, type, name, name_ar, footprint, plot, icon_pos, area, floors, height, frontage, tier, interior), the type table with Arabic names, `areas` (parks, plaza, 1,716 gardens), `road_changes` |
| `buildings_deleted.json` | **6,966 PLATEAU buildings to delete** (source id `<tile>:<OBJ material>` + reason) |
| `district_map.png` | districts, kept / rebuilt / new buildings, garden plots, expressways, roundabouts |
| `buildings_keep_delete.png` | grey kept · blue PLATEAU plot rebuilt as low-rise · green new · red/orange/magenta deleted · dark green gardens |
| `map_highways.png` | expressway network by level, ramps, interchanges, roundabouts, park drives, with zoomed insets of the cloverleaf and a central roundabout |
| `map_mock_full.png` | full map, overview zoom, new style |
| `map_mock_full_legend.png` | full map with the **Arabic accordion legend panel** (all categories collapsed, search box, show/hide switches) |
| `map_legend_open.png` | the panel with "الوظائف" expanded and an item tapped: map centred and highlighted, info card with a GPS button |
| `map_mock_full_zoom.png` | street-level zoom over the R1/E1/E6 junction and the river (elevated decks over streets and water) |
| `map_mock_mini.png`, `map_mock_mini_soho.png` | minimap (230 px = 420 m, drawn at 2×) |
| `map_legend_ar.png` | complete Arabic legend: every road style and every building type with its Arabic name |
| `icons_all.png`, `map_icons_atlas.png` + `.json` | the final 34-icon set and the atlas (64 px cells) for Godot |
| `hospital_area.png` | the hospital's surroundings: front avenue, east street, back street, gate, new staff ramp |
| `ref_osm_overlay.png` | OSM roads over the PLATEAU buildings (alignment check) |
| `tools/` | all scripts. Re-run order: `osm_parse → osm_water → bldg_parse → roads_build → city → highways → program → hospital_fix → atlas → map_mock → highway_map → district_map → hospital_area` (`city.py`, `highways.py` and `program.py` each read the previous stage's saved copy in `osm/`) |

---

## 0. Assumptions

1. **Playable area = the whole ground rectangle** already in the game: Godot x −1700…1690, z −1395…1375 (3.4 × 2.8 km).
2. **Georeference.** PLATEAU EPSG:6677 origin (−5841.84, −35602.87) → Godot (0,0) = **35.67908 N, 139.76880 E** (the Yaesu side of Tokyo Station). Area 35.6656–35.6921 N, 139.7487–139.7878 E (mesh 533946xx).
3. **Real street and expressway network, fictional identity.**
   * District names are foreign city/district names, **Latin script only on the map**.
   * Buildings have **no text on the map**, icons only.
   * No Japanese, Algerian, political or brand names.
4. **Owner's programme is binding.** Where the owner gave a number I used it. Where he gave a range I picked the value shown in §2.
5. **Phone budget is the hard constraint.** The base APK shrinks and districts become downloadable packs (perf report).

---

## 1. Districts

Image: `district_map.png`. Polygons and label points: `tools/districts.py`.

| District | Real area | Character | Bldgs |
|---|---|---|---|
| **Manhattan** | Marunouchi / Otemachi | Downtown: City Hall, Police HQ, the bank, post office, Central Station, office towers, villas/mansions on the park edge | 109 |
| **Midtown** | Yaesu | Civic centre and **spawn**: Central Plaza, hospital, Station Gardens (old tracks), fire station, taxi company, bus terminal, multi-storey car park | 177 |
| **Soho** | Nihonbashi | Commercial: 4 shops, 3 clothes shops, offices, low-rise homes, the E1/E6/R1 junction over the river | 212 |
| **Mayfair** | Ginza / Kyobashi | Shopping avenue: 4 shops, 3 clothes shops, cinema, offices, R1 in an open cut | 293 |
| **Montmartre** | Hatchobori / Kayabacho | Low-rise homes (280), schools, mosque, barbers, a central roundabout | 297 |
| **Brooklyn** | North-east (new) | Residential: villas, mansions, low-rise, 3 fuel stations, 2 mosques, 2 schools | 474 |
| **Chelsea** | Shimbashi / Hibiya side | Villas and mansions next to Hyde Park, offices; the **West Ring** viaduct | 312 |
| **Marina** | Tsukiji riverside | Waterfront villas, fish market, low-rise | 81 |
| **Docklands** | East bank + Tsukishima | Port, 5 job sites (3 warehouses, 2 factories), truck depot, mechanic, 2 car dealers, **Riverside Expressway + cloverleaf**; freed land becomes yards/gardens | 71 |
| **Hyde Park** | Palace grounds + moats | Park, lakes, **stadium**, curvy scenic drives | 3 |

**Player flow:**
* **Spawn** is in Central Plaza, with the hospital and Central Station's façade in view.
* **Expressways** wrap the centre as a ring (R1 + West Ring), with spurs E1, E5, E6, E9 and the Riverside Expressway. Every district is 1–3 minutes away by expressway.
* **Landmarks for orientation:** Manhattan towers, the station dome, the stacked junction over the Soho river, the Mayfair cinema avenue, the Docklands cloverleaf and port, and the Hyde Park stadium.
* **Everyday services in every district:**
  * fuel: 11 in 7 districts
  * ATMs: 15, max 2 per district
  * parking lots: 34
  * shops: 18 in 9 districts
* **Rare and unique places** (bank, City Hall, Police HQ, post office, mechanic, car dealers, port, stadium, cinema, gym) give players reasons to cross the map.

---

## 2. Buildings (owner's programme)

### 2.1 Counts table (final, from `buildings.json`)

| Type | Arabic (legend / UI) | Count | Where | Interior |
|---|---|---|---|---|
| hospital | مستشفى | 1 | Midtown | done |
| police_hq | مقر الشرطة | 1 | Manhattan | **yes** |
| city_hall | دار المدينة | 1 | Manhattan | **yes** |
| fire_station | مركز الحماية المدنية | 1 | Midtown | later |
| post_office | مكتب البريد (job: parcel delivery) | 1 | Manhattan | **yes** |
| bank | البنك | 1 | Manhattan | **yes** |
| atm | صراف آلي | 15 | max 2 per district | – |
| **shop** (generic, sells everything) | متجر | **18** | Soho 4, Mayfair 4, Midtown 2, Montmartre 2, Brooklyn 2, Manhattan 1, Chelsea 1, Marina 1, Docklands 1 | **yes** (1 template for all) |
| **clothes** (+ shoes + jewellery) | متجر ملابس | **7** | Soho 3, Mayfair 3, Midtown 1 | **yes** (1 template) |
| fuel | محطة وقود | 11 | Brooklyn 3, Docklands 3, and one each in Manhattan, Midtown, Soho, Mayfair, Chelsea | **yes** (kiosk template) |
| parking (surface lots) | موقف سيارات | 34 | every district | – |
| parking_garage (multi-storey) | حظيرة سيارات متعددة الطوابق | 1 | Midtown | – |
| mechanic (job) | ميكانيك | 1 | Docklands, by the cloverleaf | **yes** |
| car_dealer (showroom) | معرض سيارات | 2 | Docklands | **yes** |
| taxi (job / depot) | شركة سيارات الأجرة | 1 | Midtown | later |
| truck_depot (job) | مستودع الشاحنات | 1 | Docklands | later |
| warehouse (job site) | مستودع | 3 | Docklands | later |
| factory (job site) | مصنع | 2 | Docklands | later |
| gym | قاعة رياضة | 1 | Manhattan | later |
| cinema | سينما | 1 | Mayfair | later |
| central_station | المحطة المركزية | 1 | Manhattan / Midtown edge | later |
| bus_terminal | محطة الحافلات | 1 | Midtown | – |
| port | الميناء | 1 | Docklands | – |
| stadium | الملعب | 1 | Hyde Park | – |
| fish_market | سوق السمك | 1 | Marina | later |
| mosque | مسجد | 3 | Montmartre 1, Brooklyn 2 | later |
| school | مدرسة | 5 | Montmartre 2, Brooklyn 2, Marina 1 | later |
| barber | حلاق | 8 | Montmartre 3, Brooklyn 3, Soho 2 | later |
| real_estate | وكالة عقارية | 4 | Brooklyn 2, Montmartre 1, Mayfair 1 | later |
| **mansion** (palace, garden + wall) | قصر بحديقة وسور | **60** | Chelsea 26, Brooklyn 22, Manhattan 9, Marina 3: near Hyde Park and the waterfront | shared home |
| **villa** | فيلا | **330** | Brooklyn 150, Chelsea 125, Marina 21, Docklands 20, Manhattan 14 | shared home |
| **low-rise** (2–4 floors) | عمارة صغيرة | **910** | Montmartre 280, Brooklyn 280, Mayfair 120, Soho 80, Chelsea 78, Marina 50, Docklands 30, Midtown 20 | shared home |
| office | مكاتب | 440 | Mayfair, Midtown, Soho, Chelsea, Manhattan (2 removed east of the hospital for the new east street) | – |
| office_tower | برج مكاتب | 158 | Manhattan 53, Chelsea 37, Midtown/Soho 21 each, Mayfair 20 | – |
| **Total** | | **2,027** | residential **1,300**, offices 598, places/services 129 | |

**Deleted types (owner):** clinics, pharmacies, the 7 district police stations (only the HQ stays), hotels, car washes, electronics, jewellery shops, malls, bakeries, cafés, restaurants, fast food, supermarkets, convenience stores and shoe shops.
* Supermarket, convenience, electronics, bakery, café, restaurant and fast food are merged into **shop / متجر**.
* Shoes and jewellery are sold in the **clothes shop / متجر ملابس**.

**Offices (not specified by the owner).** I kept 600, down from 947: the tallest PLATEAU buildings in the business districts, weighted Manhattan > Midtown > Soho > Mayfair > Chelsea. This keeps the downtown skyline without overfilling. Mid-rise PLATEAU buildings in residential areas were either rebuilt as low-rise or removed.

**How the residential mix was placed:**
* **Mansions:** 2–3 adjacent new lots merged into one plot (≥ 1,800 m²), chosen by distance to Hyde Park or to water. The house is ~34 × 22 m in a walled garden. `plot` = garden outline, `walls: true`.
* **Villas:** single lots of 350–2,200 m² near the park or water, house ~15 × 12 m, walled garden plot.
* **Low-rise:** street-front plots first. **716 of them are PLATEAU plots whose Japanese building is deleted and rebuilt** as a new 2–4-floor building on the same plot (`action: "replace"`), which keeps the streets lined. The rest are new lots.
* **Freed land:** **1,716 garden / open-space areas** (`areas`, type `garden`): courtyards, villa gardens, pocket parks and Docklands yards.

### 2.2 What happens to the Japanese buildings

Of the 7,635 PLATEAU buildings (one OBJ material block = one building):
* **650 kept** and used.
* **6,966 deleted** (incl. 2 for the hospital's east street):

  | reason | count |
  |---|---|
  | small, replaced by infill | 4,045 |
  | tiny | 1,362 |
  | **rebuilt as low-rise** | 716 |
  | **programme reduction** (no purpose any more) | 628 |
  | blocks a road | 129 |
  | under the West Ring viaduct | 33 |
  | rail platforms / viaduct | 31 |
  | odd shape | 13 |
  | central roundabouts | 7 |

* The remaining ~19 are minor leftovers; keep them as scenery or delete them in the same pass.

Deletions per tile:

| tile | b00 | b01 | b02 | b10 | b11 | b12 | b20 | b21 | b22 |
|---|---|---|---|---|---|---|---|---|---|
| deleted | 1,102 | 1,964 | 1,486 | 0 | 784 | 996 | 11 | 437 | 184 |

The Tokyo Station building (`53394611:tkjp200019`) is kept as Central Station.

### 2.3 Interiors

| value | meaning | count |
|---|---|---|
| `done` | hospital | 1 |
| `yes` | **build first**, one per type: Police HQ, City Hall, bank, post office, shop, clothes, fuel kiosk, mechanic, car dealer | 9 |
| `template` | other buildings of those types re-use the template | 34 |
| `later` | fire station, taxi, truck depot, job sites, gym, cinema, station, fish market, mosques, schools, barbers, real estate | 32 |
| `shared_home` | 3 home templates (villa, mansion, flat) for all 1,300 homes, entered by door teleport | 1,300 |
| `no` | offices, parking, ATMs, port, stadium, bus terminal: façade only | 653 |

That is about 15 interior templates for the whole city.

---

## 3. Roads and highways

Source: **real OpenStreetMap data**, © OpenStreetMap contributors, ODbL 1.0.
* Overpass was down (`overpass-api.de` closed the connection; two mirrors returned "database missing"), so I downloaded 12 tiles from the main OSM API.
* Add the attribution to `CREDITS.txt` and the full map (it is in the mock-ups).
* `roads.json` is a derived database: if it ships inside the game it must stay available under ODbL.

### 3.1 Surface hierarchy

Lengths: boulevards 43 km, avenues 30 km, streets 42 km, locals 105 km, pedestrian 8 km.

| class | carriageway | lanes | sidewalk | parking lane | median | speed |
|---|---|---|---|---|---|---|
| boulevard | 30 m (15 m per carriageway where dual) | 3+3 | 5 m | – | 4 m planted | 60 |
| avenue | 19 m | 2+2 | 4 m | both sides | – | 50 |
| street | 12.5 m | 1+1 | 3 m | both sides | – | 40 |
| local | 7.5 m (or narrow one-way) | 1+1 | 2 m | – | – | 30 |
| pedestrian | 8 m | – | – | – | – | – |
| **park_road** (new) | 6.5 m, curvy | 1+1 | 2 m | – | – | 30 |

* **Width rule:** min(class target, real building gap − 2 × 1.5 m). The gap is measured every 6 m.
* **Narrow segments:** where large kept buildings constrain the road it is flagged `narrow` (606 segments).
* **Dropped:** service roads, footways, alleys narrower than 4.5 m and short dead ends.

### 3.2 Expressways (new): real Shuto network, made into a loop

**From OSM:** motorway + motorway_link, clipped to the map, pieces under 400 m dropped.
* **Names:** fictional, in `name`: R1 Inner Ring, E1 North, E5 North-West, E6 East, E9 Docklands.
* **Size:** 85 expressway pieces + 65 ramps, **21.8 km expressway + 7.9 km ramps**.
* **`level` per segment:**
  * **82 elevated:** deck height from OSM layer. Layer 1 → 7 m, 2 → 12 m, 3 → 17 m, 4 → 22 m, 5 → 27 m. Decks pass over streets and the Soho/Nihonbashi river.
  * **50 at grade / open cut:** R1 south through Mayfair, which really runs in a trench. Build it at ground level with walls.
  * **18 tunnel:** h = −8, drawn dashed on the map. Not drivable in the first builds.
* **Deck heights per point** (`pts[i][2]`): ramps climb linearly from 0 at their street end to the deck. Layer changes between pieces blend over 60 m.

**Designed additions** (`source: "design"`):
* **R1 West Ring** (3.5 km, `d_west_ring`). The real ring runs off-map west of the palace, so this closes it inside the map and makes **one drivable loop**. It runs at grade along the west edge of Hyde Park, then as a **12 m viaduct riding above existing Chelsea boulevards/avenues** (control points snapped to them, climbs ≤ 6 %), and joins R1 south near Mayfair.
  * 33 PLATEAU and 27 new buildings under it were removed.
* **Riverside Expressway** (2.0 km, `d_riverside`). A curving waterfront viaduct (9 m deck) that follows the east bank of the river along Docklands and Marina, linked at its north end to E6 by `d_riverside_link`.
* **Docklands Cloverleaf** (`ix_clover`, Godot (1191, 18)). A full cloverleaf where the Riverside Expressway crosses the Docklands boulevard: 4 loop ramps (R 38 m) + 4 outer ramps, deck 9 m over the boulevard. 31 new lots were cleared.
* **Hyde Park drives:** Lakeside Drive, Stadium Loop and Palace Garden Way, 4.4 km of curvy splines. Control points are nudged out of the moats; short 3 m bridges where they cross water.

**Interchanges (`interchanges`, 15):**
* **5 real stacked junctions (JCT)** from OSM:
  * ix6, Soho (665, −584): R1/E1/E6 over the river
  * ix8, Soho (801, −389): R1/E1
  * ix5, north edge (−656, −1305): R1/E5
  * ix13, Hyde Park NW (−1410, −1253): R1/E5
  * ix2, Mayfair (119, 1049)
* **9 merge/diverge points.**
* **The designed cloverleaf.**
* **9 ramp terminals** where ramps meet streets; all signalised.

### 3.3 Junctions and roundabouts

1,457 junctions: **514 signalised**, 277 stop-on-minor, 649 give-way, **17 roundabouts**.

**5 new central roundabouts** on major boulevard junctions, one per central district. Ring radius 26 m, with a fountain or monument island. Everything within 40 m was removed: **10 buildings (7 PLATEAU + 3 new)**, listed in `buildings.json → road_changes`.

| junction | district | Godot (x, z) |
|---|---|---|
| j859 | Midtown | (197.6, −501.6) |
| j1183 | Manhattan | (−642.7, −904.3) |
| j733 | Soho | (727.2, −900.1) |
| j305 | Mayfair | (530.4, 1021.7) |
| j754 | Montmartre | (438.1, 67.0) |

**12 roundabouts at the edges** (Hyde Park ×4, Brooklyn ×5, Docklands ×3), at junctions with ≥ 30 m clear of buildings.

### 3.4 Around the hospital (fixed site, new east and back streets)

See `hospital_area.png`; data in `roads.json → hospital_site`.

**The site stays intact.** Hospital site = local x −38…38, y −39…39 around HOSP_POS (28, 8.45, −150) → **Godot x −10…66, z −189…−111**. No public road or building is inside it; only the hospital's own grounds (drop-off loop, visitor parking, garden, ER road, staff ramp).
* **Removed:** 14 OSM avenue pieces of the real Yaesu street layout that crossed the site (r1843, r1861, r1891, r2085, r2125, r2126, r2157, r2189, r2284, r2285, r2314, r2390, r2391, r2394) and their two junctions.
* **Rerouted:** the north avenue (r2285) is kept but now starts behind the site at (44.1, −205).

**New streets** (`source: design`, ids `h_*`):

| id | name | class / width | path (Godot) | role |
|---|---|---|---|---|
| `h_front` | Hospital Avenue (front) | avenue 19 m, 2+2, parking on the south side | (82,−104) → (72,−99) → (−14,−99) → (−30,−94) | Main street in front (south). The **drop-off loop entry (x 10), exit (x 34) and ER road (x 58)** connect here as `site_access` stubs, so visitor parking and drop-off stay connected. The ER junction is signalised with ambulance priority. |
| `h_sw`, `h_j715` | Hospital Avenue SW, Plaza link | avenue 19 m | to (−44,−32) and to junction j715 (−6,−73) | Replace the diagonal avenues that crossed the site; they connect the front avenue to the plaza/spawn and the south-west. |
| `h_east` | Hospital East Street | street 12.5 m, 1+1 | (72,−99) → (74,−108) → (74,−197) | Runs along the east (ER) side. Needs the **48 m PLATEAU office tower east of the hospital deleted** (`53394611:tbfd0891`, plus `tbfd0914` at the north-east corner). Sidewalk on the east side, 2 m green strip along the hospital wall. |
| `h_east_link` | East Street link | street | (74,−130) → (84,−125) | Connects to the blocks east of the hospital. |
| `h_back` | Hospital Back Street | street 12.5 m | (44.1,−205) → (56,−198.5) → (74,−197) | Behind (north of) the site, outside its wall; links the east street to the north avenue. |
| `h_east_north` | East Street (north) | street | (74,−197) → (70,−221) | Joins junction j744 and the network to the north. |
| `h_staff` | **Staff garage access (private)** | private_access 6 m, gated, staff only, 15 km/h | (74,−183) → **gate (66,−183)** | Private access point at the **north-east corner** (local x 38, y 33). |

New junctions:
* jh_front_west (signals)
* jh_site10 / jh_site34 (give way)
* jh_site58 (signals, ambulance pre-emption)
* jh_front_east (stop on the east street)
* jh_east_er
* jh_staff (private gate)
* jh_back
* jh_back_west

**Staff garage ramp moved to the back (hospital model change for the main assistant):**
* **Remove:** fill in the old **west ramp trench** (local x −37.5…−30.5, y −39…−10) and turn it into visitor parking or lawn.
* **New ramp:** 6 m wide, inside the site between the north wing (y ≤ 26) and the site wall (y = 39).
  * Starts at the east gate (local 38, 33).
  * Flat for ~8 m behind the barrier, with a **bend at the north-east corner**.
  * Then ~16 % down over ~28 m to the garage level −4.6 m at local x ≈ 8, y 31.
  * Path: local [[38,33],[33,33],[30,32],[24,31],[8,31]] = Godot [[66,−183],[61,−183],[58,−182],[52,−181],[36,−181]].
* **Code:** the existing barrier / roll-door code (`barrier_update`, `Roll` door) moves to the new gate.
* **Result:** staff traffic now exits on the ER side, out of sight of the public front.

---

## 4. The map (minimap + full map)

Look taken from the owner's references, with no copied UI:
* very dark charcoal land, navy water with a soft edge
* **no building shapes**
* grey centre-line roads scaled by class
* **expressways as gold double lines with visible ramps, drawn above the streets**
* small flat icons exactly on each building
* text only for district names (Latin)
* **legend in Arabic**

### 4.1 Colours

| element | hex |
|---|---|
| land | `#1C1D20` |
| outside the map | `#111214` |
| water | `#10233A` |
| water soft edge (Gaussian ~3 px under the water) | `#18304A` |
| parks / gardens | `#1E2721` |
| pedestrian | `#33363A` |
| local | `#41444A` |
| park road | `#4E5E50` |
| street | `#5A5E64` |
| avenue + edge roundabout rings | `#7A7E85` |
| boulevard + central roundabout rings | `#A19E96` (light warm grey; gold is reserved for highways) |
| **expressway** | **`#D9AE4F`**, drawn as a double line (gold stroke + a land-coloured centre gap) |
| ramp | `#C9A24E`, single line |
| tunnel | `#8C7440`, dashed 6 on / 5 off |
| elevated casing | `#0B0C0E` (dark stroke under every elevated deck/ramp so it reads as passing over) |
| district names | `#A3A8B0` at 60 % alpha |
| player arrow | `#FFD11A`, black outline |

### 4.2 Stroke widths

Pixels on screen; k = pixels per metre. The minimap (k = 0.55) uses the city column.

| class | overview (k < 0.5) | city (0.5–1.5) | street (k ≥ 1.5) |
|---|---|---|---|
| pedestrian | hidden | 1.0 | 1.5 |
| local | 0.8 | 1.2 | 2.5 |
| park road | 0.9 | 1.4 | 2.6 |
| street | 1.0 | 1.8 | 3.5 |
| avenue | 1.6 | 2.6 | 5.0 |
| boulevard | 2.2 | 3.4 | 6.0 |
| **expressway** (outer / gap) | 3.8 / 1.4 | 5.6 / 2.2 | 9.0 / 3.6 |
| ramp | 1.3 | 2.0 | 3.2 |
| elevated casing (extra width) | +1.6 | +2.4 | +3.0 |

### 4.3 Draw order

1. outside fill
2. land
3. parks + gardens
4. water edge, then water
5. **tunnels** (dashed, under everything)
6. surface roads: pedestrian → local → park road → street → avenue → boulevard
7. roundabout rings
8. **ground-level expressways and ramps**
9. **elevated expressways and ramps, sorted by deck height ascending.** Each is drawn as casing → gold → gap, so a higher deck visibly crosses over a lower one.
10. outside mask (clips at the map border)
11. district labels
12. icons (tier 3 → 1)
13. parked car
14. player arrow
15. scale bar, close button, "© OpenStreetMap contributors"

### 4.4 Icons

* **Look:** flat rounded square (radius 0.45·s), 1 px white border, soft shadow, white glyph.
* **Atlas:** `map_icons_atlas.png`, 64 px cells, glyph at s = 26.
* **Size:** s = 11 px on the full map, 8 px on the minimap. Tier 3 is drawn at 0.75·s.
* **Final set:** 34 types, see `icons_all.png`.
* **Tiers:** 1 = always; 2 = city zoom and minimap; 3 (homes, offices, barbers, real estate) = full map at street zoom **and on the minimap**. Now that the city has 2,029 buildings, the minimap can show them with declutter.
* **Optional toggle:** "إظهار المباني" in the map settings hides tier 3 for a cleaner minimap.
* **Declutter:**
  1. Sort by tier, then by footprint area.
  2. Use a screen grid of 2.2·s (2.0·s on the minimap).
  3. Reserve the cells under the district labels.
  4. Place icons in order, one per cell.
  5. Draw them tier 3 first, tier 1 last.
* **Accessibility:** every type has a distinct glyph, so colour is never the only cue.

### 4.5 Text

* Only the district names: Latin uppercase, letter-spaced, Plex Sans Bold.
  * 20 px overview, 26 px city/street, 15 px minimap.
* No building labels, no road names.
* Tapping an icon may open a small Arabic card (name + "set waypoint"). That is not a map label.

### 4.6 Arabic legend: accordion side panel

Mock-ups:
* `map_mock_full_legend.png`: panel with every category collapsed.
* `map_legend_open.png`: "الوظائف" expanded, "ميكانيك" tapped. The map centres on it with a highlight ring and an info card.
* `map_legend_ar.png`: full printable list of road styles and types.

The panel is our own design: a dark rounded card (`#101114` at 92 %, radius 16, 1 px white at 14 % border), our icons, IBM Plex Sans Arabic. It is right-aligned and RTL, 362 × 630 px at 1280 × 720, docked on the right; the map stays pannable on the left.

**Layout, top to bottom:**
1. **Title:** دليل الخريطة.
2. **Search box (optional):** بحث عن مكان. It filters item rows by Arabic name or type and opens the matching category.
3. **Category rows** (46 px, radius 10). From right to left:
   * the category icon
   * the Arabic name
   * the count of places
   * a **show/hide switch** in the category colour (off = grey and the name dimmed). It hides that category's icons on the full map and minimap. In the mock-up, المكاتب is off.
   * a **chevron**: points left (‹) when closed and down (⌄) when open.
   * Tapping the row (or the chevron) **expands or collapses it (accordion)**. Opening one category closes the others.
4. **Item rows** (36 px) under an open category. From right to left:
   * the icon
   * the Arabic type name
   * **"× N · أقرب 1.2 كم"** (count + distance to the nearest from the player); single places show only the distance
   * a small ‹ "go" arrow
5. **Scrolling:** when the list overflows it scrolls vertically, with a fade at the bottom and a thin scrollbar on the left edge.

**Tapping an item:**
* The map pans and zooms (k ≈ 0.9) to the nearest instance.
* Three gold rings pulse around it, and its icon is enlarged ×1.4.
* A small card shows the Arabic name, "وظيفة / على بعد …" and a **"طريق GPS"** button. The button is a placeholder for later route guidance on roads.json.
* A second tap cycles to the next nearest instance of the same type.

**Categories (owner's list) and the types in each:**

| category | types |
|---|---|
| **الوظائف** | مستشفى، مقر الشرطة، مركز الحماية المدنية، مكتب البريد، ميكانيك، سيارات الأجرة، مستودع الشاحنات، مستودع، مصنع، الميناء، سوق السمك |
| **المتاجر** | متجر، متجر ملابس، حلاق |
| **السيارات** | محطة وقود، موقف سيارات، حظيرة متعددة الطوابق، معرض سيارات |
| **المال** | البنك، صراف آلي، وكالة عقارية |
| **الخدمات العامة** | دار المدينة، المحطة المركزية، محطة الحافلات، مدرسة، مسجد |
| **الترفيه** | قاعة رياضة، سينما، الملعب |
| **السكن** | فيلا، قصر، عمارة صغيرة |
| **المكاتب** | مكاتب، برج مكاتب |

**Road key:** the road styles (طريق سريع، منحدر، نفق، شارع رئيسي، جادة، شارع، زقاق، طريق الحديقة، دوار، ماء، حديقة) live in an info sheet behind an "ⓘ" button in the panel header, so the panel itself stays a list of places.

**Data and state:**
* Counts and nearest distances are computed from `pois.json` at open time (and every 2 s while open).
* The switch states are saved in `user://settings.cfg`.

**Accessibility:**
* Rows are at least 36 px tall (finger-sized).
* The switch shows its state by position as well as colour.
* All text is ≥ 13 px.
* Only the category names, item names and numbers are text; the map itself keeps no labels except district names.

### 4.7 Implementation in `main.gd`

* **Remove** `map.png` and `hosp_foot_draw()`.
* **Road layer:**
  * Bake roads.json once into textures with a `SubViewport` (update ONCE): overview 2048 × 1664 + 4 street tiles of 2048².
  * Live vectors only above k = 2.5, using 100 m buckets.
  * The elevated / tunnel order above must be preserved in the bake.
* **POI data:** `pois.json` (id, type, x, z, tier) built from buildings.json, in 100 m buckets.
* **Icons:** drawn from the atlas with `draw_texture_rect_region`.
* **Legend:** a `Control` side panel with a `ScrollContainer`. Category rows are `Button`s with a chevron + `CheckButton` switch; item rows are `Button`s that call `focus_poi(type)`. RTL text in IBM Plex Sans Arabic (already in the project). The accordion keeps at most one category open.

---

## 5. Design rationale (the four roles)

* **Level design:**
  * real network, with an expressway ring + spurs for fast cross-town flow
  * signature set pieces: a stacked junction over the river, a cloverleaf, a riverside viaduct, park drives
  * a roundabout as the focal point of each central district
  * open gardens and villa compounds give breathing space and sightlines
* **Art direction:**
  * the map is calm and low-saturation; only the gold highways and the icons pop (route → places → names)
  * districts read through their building mix: towers in Manhattan, walled villas in Chelsea and Brooklyn, low-rise rows in Montmartre, yards and cranes in Docklands
* **Game design:**
  * single jobs sites create destinations and roleplay: post office deliveries, mechanic, taxi, trucks, 5 Docklands job sites
  * shops are few but spread out, so everyday loops stay local
  * unique services create meeting points
* **UX:**
  * no text clutter
  * glyph + colour icons
  * progressive disclosure by zoom tier
  * Arabic legend
  * minimum icon size 16 px on the minimap

---

## 6. Phased build plan (images before every APK)

Rhythm for every step: data image → Blender renders → in-game build → screenshots → APK.

Packs follow `/home/claude/agents/perf/REPORT.md` §4: ZIP packs, resumable download, **base APK target 50–80 MB**, one pack per district plus interior packs. Effort is in working days for one agent on this 2-core machine.

| # | Step | Effort |
|---|---|---|
| **1** | **New map UI**: road layer from roads.json (incl. expressway styling), district labels, icon atlas, declutter, **Arabic legend panel**, remove map.png. The world is unchanged. | 3–4 d |
| **2** | **Size hygiene + pack system** (perf report) | 2–3 d |
| **3** | **Road builder prototype on Midtown**: carriageways, kerbs, sidewalks, markings, signal junctions, the Midtown central roundabout; delete station platforms + tile-11 deletions; Station Gardens + Central Plaza | 6–8 d |
| 4 | **Expressway builder**: decks on piers from `[x, z, h]`, barriers, ramps, the Soho stacked junction; the R1 open cut in Mayfair | 8–12 d |
| 5 | Building generator: low-rise, villa + garden wall, mansion, office facades, shop ground floors; box colliders, LOD | 6–8 d |
| 6 | Midtown + Manhattan complete (City Hall, Police HQ, bank, post office exteriors) | 4–5 d |
| 7 | First interior templates: Police HQ, City Hall, bank, post office, shop, clothes, fuel kiosk (~2–3 d each) | ~15 d |
| 8 | Soho + Mayfair (pack) | 4 d |
| 9 | Montmartre + Chelsea + Marina incl. the West Ring viaduct (packs) | 6 d |
| 10 | Brooklyn (pack) | 4 d |
| 11 | Docklands: Riverside Expressway, cloverleaf, port, job sites, mechanic/dealer interiors (pack) | 7 d |
| 12 | Hyde Park: drives, water plane, stadium | 3–4 d |
| 13 | Home templates (villa, mansion, flat), traffic-signal logic, polish | ongoing |

**Total: about 75–90 working days.** Steps 1–3 give a visible "wow" (new map plus one finished district) in about 2.5–3 weeks.

## 7. Risks

* **Performance:**
  * About 2,000 buildings + ~30 km of elevated structure. Mitigation: merged static meshes per 250 m cell, LOD/visibility ranges, **box colliders only**, piers as instanced meshes (MultiMesh), one shared façade atlas, district packs not loaded when far.
  * Elevated decks double the road triangles locally; budget them per tile.
* **Expressway geometry** is the hardest part: stacked decks, merges and the cloverleaf. Build in Blender offline, start with the Soho JCT, and hand-fix as needed.
* **Drivability:**
  * Tunnels are skipped at first, which leaves gaps. Bridge them at grade, or mark them closed, until tunnels exist.
  * Check ramp grades (≤ 7 %) when building.
* **Data limits:**
  * New-lot footprints are approximate convex hulls; the generator must clip and inset them.
  * OSM/PLATEAU alignment is ~1–2 m.
  * Part of the cloverleaf sits close to the canal edge, so its loops may need short piers or a 20–30 m shift.
* **APK size:** the base keeps only Midtown/Manhattan + the road layer + shared textures. Any step that grows the base by more than 8 MB is rejected.
* **Legal:**
  * OSM ODbL (attribution + share-alike of roads.json)
  * PLATEAU CC BY 4.0
  * no real brands, political or institutional names; expressway names are fictional
* **Empty feel:** fewer buildings plus gardens is the owner's wish. The gardens need trees and street furniture (cards / MultiMesh) so the city doesn't look bare.

## Owner correction (map UI, 2026-12-22)
- Selected-place card shows ONLY the place name and one button "تحديد المسار" (set route). No type, no distance, no other details.
- Item rows in the accordion show a cycler "‹ n/N ›" instead of distance: each press centres the map on the next/previous place of that type.
- The map itself never shows building shapes or building details: roads + district names + icons only.
- Legend shows only places that exist AND are useful in gameplay. Offices (decor only) are removed from the legend and from the map icons entirely.
- Legend categories (owner): الفصائل (factions: police HQ, hospital, fire station, ... one entry each, collapsible), الوظائف الرئيسية (main jobs: mechanic, trucks/truck depot, taxi, post delivery, ...), وظائف أخرى (side jobs: farming, mining, logging, ... each with its own selling depot/warehouse where the player sells what he gathered). Side-job areas (farms, mine, forest) do not exist in the dense city: to be planned on the city edge or a new outer zone.
