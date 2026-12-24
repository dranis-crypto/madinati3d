# Madinati3D – City Plan v4 (variety restored, real rural zone)

Author: level/map design agent (working as level designer, art director, game designer and UX designer together) · 2026-12-22 · Status: **plan + data only. No game file was changed.** The main assistant applies it step by step after the owner approves.

**v4 owner corrections applied:**
* **Variety:** about 40 % of the PLATEAU buildings are now kept (3,046 of 7,635), about 75 % of the final city. Only road blockers, tiny/sliver buildings and clashes are deleted.
* **Every kept building gets a facade/quality upgrade pass** (§2.6, with before/after renders).
* **Real terrain for the rural zone:** hills, mountains with a pass and 17 hairpins, valleys, a lake, a desert with sand tracks, dirt roads, forest and a mine.
* **Farmland:** arable plots + harvest fields.

Still in force:
* offices removed (8 decor skyline towers kept)
* gameplay-only legend (Arabic accordion) in the owner's category order
* job offices (work licence) at every job site
* homes via the real estate office, plus ممتلكاتي
* highways and roundabouts; hospital site intact with its east/back streets and staff ramp

## Deliverables (`/home/claude/agents/design/`)

| file | content |
|---|---|
| `CITY_PLAN.md` | this document |
| `buildings.json` | **4,069 buildings** (3,046 kept PLATEAU + 1,022 new + hospital), `jobs` (19 job offices), `legend`, `types`, `areas` (354 gardens, parks, plaza, trade yard), `outer_zone` |
| `buildings_deleted.json` | **4,570 PLATEAU buildings to delete** (id + reason) |
| `zones.json` | **rural zone:** forest, mine pit, desert, mountains, lake, fishing water, **32 arable plots + 15 harvest fields**, 5 viewpoints, DEM metadata |
| `countryside_dem.png` | 16-bit heightmap of the new terrain (5 m cells, value = cm, 3–307 m) for the Godot terrain import |
| `countryside_zone_map.png` | rural zone map: hillshade, 25 m contours, zones, roads by class, viewpoints |
| `facade_upgrade_before_after.png` + `renders/` | before/after of 3 real PLATEAU buildings (low-rise, mid-rise, tower) |
| `roads.json` | 3,786 segments: city (OSM), expressways, hospital streets, park drives, **rural classes `rural_paved`, `mountain_road`, `dirt`, `desert_track`** with graded height profiles |
| `district_map.png` | 15 districts incl. the rural zone |
| `map_mock_full.png` | full map with the rural zone (subtle relief) |
| `map_mock_full_legend.png`, `map_legend_open.png` | accordion legend, collapsed and open |
| `map_mock_full_zoom.png`, `map_mock_mini*.png` | street-level zoom and minimaps |
| `map_highways.png`, `hospital_area.png` | highway network; hospital surroundings |
| `map_legend_ar.png`, `icons_all.png`, `map_icons_atlas.*` | Arabic legend, icons, atlas |
| `tools/` | scripts. Order: `osm_parse → osm_water → bldg_parse → roads_build → city → highways → program → hospital_fix → gameplay → rebalance → countryside → atlas → legend_panel → highway_map → district_map → zone_map → hospital_area → facade_demo` |

## 0. Assumptions

1. **Current playable ground:** the 9 existing tiles, Godot x −1700…1690, z −1395…1375.
   **The rural / side-job zone is new terrain east of it** (x 1690…3960, 2.27 × 2.77 km), six new ground tiles. Nothing of it exists in the current map files (§3).
2. **Georeference:** Godot (0,0) = 35.67908 N, 139.76880 E (PLATEAU EPSG:6677 origin −5841.84, −35602.87).
3. **Names:**
   * District names are foreign city/region names, **Latin only on the map**.
   * No text on buildings.
   * UI names are Arabic.
   * No Japanese, political or brand names.
4. **Factions** (hospital, police, fire, City Hall) recruit at their HQ. Their HQ also acts as the "job office" entry in the data.
5. **Phone budget:** the base APK shrinks and districts/zones are packs (perf report).

## 1. Districts

| District | Character | Bldgs |
|---|---|---|
| **Manhattan** | Downtown: City Hall, Police HQ, the bank, post office, Central Station, 8 skyline towers + varied PLATEAU blocks | 127 |
| **Midtown** | Civic centre and spawn: Central Plaza, hospital, fire station, taxi company, bus terminal, car park | 275 |
| **Soho** | Shops (4), clothes (3), mixed old blocks, the stacked junction over the river | 324 |
| **Mayfair** | Shopping avenue: shops (4), clothes (3), cinema; the densest varied blocks | 894 |
| **Montmartre** | Low-rise homes (many real small PLATEAU buildings), schools, mosque, barbers | 480 |
| **Brooklyn** | Villas, mansions, low-rise, fuel, mosques, schools | 593 |
| **Chelsea** | Villas and mansions by Hyde Park, West Ring viaduct | 739 |
| **Marina** | Waterfront villas, fish market | 308 |
| **Docklands** | Port, truck depot, mechanic, car dealers, warehouses/factories, **Trade Yard** (sawmill, ore depot, produce depot), **fishing pier**, Riverside Expressway + cloverleaf | 316 |
| **Hyde Park** | Park, lakes, stadium, scenic drives | 5 |
| **Black Forest** *(new terrain)* | Forested hills (to ~110 m), logging camp, forest roads, ridge viewpoint | 2 |
| **Dolomites** *(new terrain)* | Mountain ridge (peaks ~300 m), **Gotthard Pass** with 17-hairpin road, alpine lake, viewpoints | 3 |
| **Cornwall** *(new terrain)* | Hills and the main valley (Country Highway), open-pit mine + mine office | 1 |
| **Tuscany** *(new terrain)* | Farmland: arable plots + harvest fields, farm office | 1 |
| **Nevada** *(new terrain)* | Desert plateau with dunes and a canyon, sand tracks, canyon viewpoint | 1 |

## 2. Buildings and jobs

### 2.1 Counts table (final)

| Category | Type | Arabic (UI) | Count |
|---|---|---|---|
| **الفصائل** | hospital | مستشفى | 1 |
| | police HQ | مقر الشرطة | 1 |
| | fire station | مركز الحماية المدنية | 1 |
| | City Hall | دار المدينة | 1 |
| **الوظائف الرئيسية** | mechanic | ميكانيك | 1 |
| | truck depot | مستودع الشاحنات | 1 |
| | taxi company | سيارات الأجرة | 1 |
| | post office | مكتب البريد | 1 |
| | port | الميناء | 1 |
| | fish market | سوق السمك | 1 |
| | warehouses | مستودع | 3 |
| | factories | مصنع | 2 |
| **وظائف أخرى** | farm office | زراعة | 1 |
| | logging camp | قطع الأشجار | 1 |
| | mine office | منجم | 1 |
| | fishing pier | صيد السمك | 1 |
| | depots: produce / sawmill / ore | مستودع المحاصيل، منشرة الخشب، مستودع المعادن | 3 |
| **المتاجر** | shops | متجر | 18 |
| | clothes | متجر ملابس | 7 |
| | barbers | حلاق | 8 |
| **السيارات** | fuel | محطة وقود | 11 |
| | parking lots | موقف سيارات | 34 |
| | car park | حظيرة متعددة الطوابق | 1 |
| | car dealers | معرض سيارات | 2 |
| **المال** | bank | البنك | 1 |
| | ATMs | صراف آلي | 15 |
| | real estate offices | مكتب العقارات | 4 |
| **الخدمات** | central station | المحطة المركزية | 1 |
| | bus terminal | محطة الحافلات | 1 |
| | schools | مدرسة | 5 |
| | mosques | مسجد | 3 |
| **الترفيه** | gym | قاعة رياضة | 1 |
| | cinema | سينما | 1 |
| | stadium | الملعب | 1 |
| | **viewpoints** | نقطة مشاهدة | 5 |
| *no icon* | **decor buildings** (kept PLATEAU, facade-upgraded) | مبنى | **2,757** |
| *no icon* | low-rise homes (229 of them are real low PLATEAU buildings) | عمارة صغيرة | 805 |
| *no icon* | villas | فيلا | 298 |
| *no icon* | mansions | قصر | 60 |
| *no icon* | skyline towers (decor) | برج | 8 |
| | **Total** | | **4,069**: 141 with a map icon, **1,163 homes**, 2,765 decor |

**Mix (v4):**
* **3,046 kept PLATEAU buildings:** 75 % of the city, 40 % of the original 7,635.
  * 1,052 solid small buildings (≥ 7.5 m wide, ≥ 90 m², ≥ 6 m tall)
  * 716 plots that v3 had rebuilt
  * 628 from the programme reduction
  * 590 former offices
  * plus the services and towers
* **1,022 new buildings:** villas, mansions, new low-rise, services, job sites.
* **Homes total 1,163 (about 1,300 asked).** Half of the free garden lots were kept as gardens, so the city keeps some breathing space (354 gardens). The rest of the homes can come from the decor stock later if the owner wants more.

### 2.2 Job offices (work licence: رخصة العمل)

Every job has an office **at its own site, shown with the job's own icon**. The player walks in, gets the **work licence** and starts working there. Stored in `buildings.json`:
* `buildings[*].job_office` = {job_id, job_ar, kind, office_pos, licence, flow}
* `jobs[]` = one entry per office, with its depots and resource areas

| Kind | Job | Arabic | Office (Godot x, z) | Sells at / works in |
|---|---|---|---|---|
| faction | EMS | الإسعاف والأطباء | hospital (22, −138) | – |
| faction | police | الشرطة | Police HQ (−160, −656) | – |
| faction | firefighters | الحماية المدنية | fire station (118, 187) | – |
| faction | government | موظفو دار المدينة | City Hall (−611, −8) | – |
| main | mechanic | ميكانيكي | (1026, −9) | workshop |
| main | trucker | سائق شاحنة | truck depot (1173, −308) | deliveries between the depots, port and shops |
| main | taxi driver | سائق سيارة أجرة | (−74, 521) | – |
| main | courier | موزع الطرود | post office (−507, −550) | parcel rounds |
| main | docker | عامل الميناء | port (1443, 1204) | – |
| main | fishmonger | بائع السمك | fish market (900, 767) | – |
| main | warehouse worker | عامل مستودع | 3 warehouses: (1645, −302), (1577, 862), (1385, 905) | – |
| main | factory worker | عامل مصنع | 2 factories: (1424, 235), (1509, 1044) | – |
| side | farmer | مزارع | Tuscany farm office (2140, 560) | 32 arable plots + 15 harvest fields → **produce depot** (1530, 100) |
| side | logger | حطاب | Black Forest camp (2080, −620) | forest → **sawmill** (1560, −50) |
| side | miner | عامل منجم | Cornwall mine office (2820, −60) | open pit → **ore depot** (1625, 40) |
| side | fisher | صياد | Docklands fishing pier (1255, 1146) | river-mouth water → **fish market** (900, 767) |

### 2.3 Homes and the real estate office (no home icons)

* **Finding a home:** villas, mansions and low-rise buildings have **no map icon** and are **not in the legend**. A player who wants a home goes to a **real estate office (مكتب العقارات)**: 4 offices, in Brooklyn ×2, Montmartre and Mayfair, under **المال**. There they browse the listings (`buildings.json` homes: type, district, area, floors, plot/garden) and pick a villa, mansion or flat. The office can preview the property on the map; the GPS button routes to it.
* **After buying:** the property appears **only on the buyer's map** with the **owned-property icon** (gold `#E0A21B`, house + key). The **ممتلكاتي** entry appears in the legend, listing the player's properties with their distance and a "go" arrow. It is hidden while the player owns nothing.

### 2.4 Interiors

| value | meaning | count |
|---|---|---|
| `done` | hospital | 1 |
| `yes` | build first: Police HQ, City Hall, bank, post office, shop, clothes, fuel kiosk, mechanic, car dealer | 9 |
| `template` | same type elsewhere | 34 |
| `later` | other places + job offices | 39 |
| `shared_home` | 3 home templates (villa, mansion, flat) via the real estate purchase | 1,163 |
| `no` | façade only (incl. 2,757 decor buildings with upgraded facades) | 2,823 |

### 2.5 Deleted PLATEAU buildings (v4: much fewer)

**4,570 of 7,635** are deleted, only for these reasons:

| reason | count |
|---|---|
| slivers / pencil buildings (< 7.5 m wide or < 90 m²) or ones where a new building now stands | 2,993 |
| tiny (< 40 m² or < 3.5 m tall) | 1,362 |
| block a road | 129 |
| under the West Ring viaduct | 33 |
| rail platforms / viaduct | 31 |
| odd shapes | 13 |
| central roundabouts | 7 |
| hospital east street | 2 |

All earlier "programme", "office" and "replaced" deletions are reverted; those buildings are back.

### 2.6 Facade and quality upgrade pass for every kept building (new build step)

**Before / after:** `facade_upgrade_before_after.png`, rendered on 3 real PLATEAU meshes: a 14.7 m Montmartre low-rise, a 39.6 m Mayfair mid-rise, a 183 m Manhattan tower. **Today** the game wraps PLATEAU meshes in repeated photo facades with smeared, wrongly scaled windows. **After**, each building has a clear window grid, a ground-floor shop band and roof details, while keeping its real shape.

**Method:** fully automatic Blender batch per tile, driven by height, footprint and district.

1. **Classify each building:**
   * low-rise ≤ 15 m
   * mid-rise 15–45 m
   * high-rise 45–100 m
   * tower > 100 m

   The district style picks the material family:

   | district | materials |
   |---|---|
   | Montmartre / Brooklyn | brick + plaster |
   | Mayfair / Soho | stone / limestone + plaster |
   | Manhattan / Midtown towers | glass curtain wall + aluminium mullions |
   | Chelsea / Marina | light plaster / white stone |
   | Docklands | concrete / metal cladding |

   A seeded random pick within the family gives variety.
2. **Re-UV the walls in metres** (world-aligned per face: u along the wall, v = height). Roofs get planar UV. This replaces PLATEAU's photo UVs.
3. **One shared facade shader per family** (Godot `ShaderMaterial`, mobile-friendly). It uses:
   * a tiling CC0 PBR base (ambientCG Concrete/Bricks/Plaster/Facade, Poly Haven), albedo + normal, 512–1K
   * a **procedural window grid** from the UVs: bay width 1.5–3.3 m and floor height 3.1–3.8 m per class, glass with a cubemap-style reflection tint, frames and **fake depth through a normal/parallax inset**
   * a **ground-floor shop band** (large panes + sign band) on street sides of buildings facing street/avenue/boulevard
   * a lit-window night variation (emission mask driven by a seeded hash)

   No per-building textures, so the APK size stays almost flat.
4. **Roof details** generated from the **main roof face** (largest flat face, not the antenna top):
   * a 0.8–1.2 m parapet extruded from the roof boundary edges
   * AC units, water tanks on low-rise, stair houses / plant rooms on mid-rise, a crown on towers
   * all from a shared kit of ~12 low-poly instanced meshes (MultiMesh)
5. **Entrances:** one door/canopy on the longest street-facing wall (from the `frontage` field); shops get awnings.
6. **LOD and budget:**
   * LOD0 = upgraded mesh, ≤ 2k tris for typical blocks, ≤ 8k for towers
   * LOD1 at 150 m = same mesh, roof kit removed
   * LOD2 at 400 m = simplified mesh (decimate 50 %)
   * visibility end 1,600 m (as today)
   * **Textures for the whole city:** about 8 families × (albedo + normal) at 1K ETC2 ≈ **6 MB** download, ≈ 11 MB VRAM, plus the roof kit (~1 MB)
   * **Per tile:** ≤ 60 k tris drawn at LOD0 in the near cell; materials limited to the 8 families + roof (merged per family per 250 m cell → ~10 draw calls per cell)

**Prototype limitations seen in the renders** (to fix in production):
* The parapet must follow the roof edges, not the footprint hull (visible on the tower podium).
* Antennas need excluding from the window shader.

**Effort:** 6–8 days (shader + batch script + 1 district review), then ~1 day per district.

## 3. Rural / side-job zone (new terrain with real variety)

Map: **`countryside_zone_map.png`**; data: `zones.json`, `countryside_dem.png`, `roads.json` (`c_*` roads).

**What exists today vs what must be added:**

| Need | Where | Exists in the current map files? |
|---|---|---|
| Fishing spot | river mouth south of Docklands (existing water) + pier/office (1255, 1146) | **yes** |
| Fish market (sell fish) | Marina (900, 767) | **yes** |
| Selling depots: produce, sawmill, ore | Docklands Trade Yard (x 1470…1680, z −90…140), freed land by the expressway | **yes** |
| Hills, mountains, pass, valley, lake, desert, forest, mine pit, farmland | new terrain x 1690…3960, z −1395…1375 (**six new ground tiles** g03 g13 g23 g04 g14 g24) | **no: new terrain** |

**Terrain** (`countryside_dem.png`: 455 × 555 px, 5 m cells, 16-bit cm, heights 3–307 m). The west edge equals the Docklands ground (7.9 m), so the join is seamless.

| District | Terrain |
|---|---|
| **Black Forest** (NW) | rolling forested hills 40–110 m, forest ridge viewpoint (110 m) |
| **Dolomites** (NE) | rocky W–E ridge with peaks ~300 m; the **Gotthard Pass** saddle (~140 m); a **high valley with an alpine lake** (water level 85.5 m) behind it |
| **Cornwall** (centre) | the **main valley** (Country Highway corridor) and hills to ~75 m with the **open-pit mine** (~48 m deep, terraced) |
| **Tuscany** (SW) | gently rolling farmland 6–15 m |
| **Nevada** (SE) | **desert plateau** 40–55 m with dunes and a **canyon**, canyon-rim viewpoint |

**Roads (new classes), all with graded height profiles in `pts[i][2]`** (terrain smoothed along the road; the builder cuts/fills the terrain to it):

| class | example | length | notes |
|---|---|---|---|
| `expressway` | **E6 Country Highway**: city → valley → desert edge, trumpet exits at the valley (x 2200) and the desert (x 3500) | 2.4 km (+0.4 km ramps) | cuttings and embankments, ≤ 5 % |
| `rural_paved` | Old Country Road (Trade Yard → valley), Tuscany Road, **winding Forest Road**, Mine Road, Desert Road | 6.1 km | 7 m, no kerbs, gravel shoulders; Forest Road up to ~17 % on short ramps |
| `mountain_road` | **Gotthard Pass Road**: 12 hairpins up the south face, the pass, 5 hairpins down to the alpine lake | 4.4 km | 6.5 m, barriers, hairpin radius ~12 m, designed grade ≤ 7 % (p95) |
| `dirt` | forest logging tracks, farm tracks between the plots, mine haul road, lake loop | 9.0 km | 4–4.5 m gravel/earth |
| `desert_track` | 3 sand tracks/loops across the dunes and along the canyon | 2.6 km | off-road |

**Viewpoints (5):** Gotthard Pass, hairpin 7, alpine lake, canyon rim, forest ridge. They are in `buildings.json` as type `viewpoint` (legend: الترفيه).

**Farming job (`zones.json`, `job: farmer`):**
* **32 arable plots:** أراضي صالحة للزراعة, 130 × 90 m. State "free": plough → sow → water → wait → it turns into a harvest field.
* **15 harvest fields:** حقول جاهزة للقطف. Each has a ripe crop (قمح، طماطم، بطاطا، زيتون، دلاع، بصل) to pick and load.
* **Farm office** (licence) at Tuscany (2140, 560). The **produce depot** (sell) is in the Docklands Trade Yard (1530, 100), reached by the Old Country Road / Country Highway.

**Other side jobs:**

| job | office (licence) | resource | sell at |
|---|---|---|---|
| logging | Black Forest camp (2080, −620) | forest within 60 m of the dirt tracks | **sawmill** (1560, −50) |
| mining | Cornwall mine office (2820, −60) | ore nodes on the pit benches | **ore depot** (1625, 40) |
| fishing | pier (1255, 1146) | river-mouth water | **fish market** (900, 767) |

**Pack:** "countryside" ≈ 15–25 MB:
* terrain mesh/heightmap with 3–4 splat textures (grass, forest floor, rock, sand)
* MultiMesh trees (~6–10k instances with LOD cards)
* field crop cards
* rocks
* the roads (baked from roads.json)

## 4. Roads and highways

Source: OpenStreetMap, © OpenStreetMap contributors (ODbL 1.0). Downloaded from the main OSM API because Overpass was down. Attribution goes in `CREDITS.txt` and on the full map. `roads.json` stays available under ODbL if it is shipped.

Since v2: OSM roads are clipped to the current ground (131 edge pieces dropped). Added: countryside highway, trumpet exit, 4 rural roads, 12 dirt tracks.

### 4.1 Surface hierarchy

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

### 4.2 Expressways (new): real Shuto network, made into a loop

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

### 4.3 Junctions and roundabouts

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


### 4.4 Around the hospital (fixed site, new east and back streets)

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

## 5. The map

The look is taken from the owner's references, with no copied UI:
* dark charcoal land, navy water
* no building shapes
* grey centre-line roads by class
* **gold double-line expressways with ramps, drawn above the streets**
* small flat icons exactly on each gameplay place
* only district names as text (Latin)
* **Arabic accordion legend**

### 5.1 Colours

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
| rural paved | `#5A5E64` |
| mountain road | `#8A8578` |
| dirt | `#4A4436`, faint thin line |
| desert track | `#6A5A40`, faint thin line |
| rural terrain (new zone) | subtle hillshade, values 22–58 grey; forest `#182E1E`, desert `#342E22`, arable plot `#2C261C`, harvest field `#3A361E`, lake = water colour |
| street | `#5A5E64` |
| avenue + edge roundabout rings | `#7A7E85` |
| boulevard + central roundabout rings | `#A19E96` (light warm grey; gold is reserved for highways) |
| **expressway** | **`#D9AE4F`**, drawn as a double line (gold stroke + a land-coloured centre gap) |
| ramp | `#C9A24E`, single line |
| tunnel | `#8C7440`, dashed 6 on / 5 off |
| elevated casing | `#0B0C0E` (dark stroke under every elevated deck/ramp so it reads as passing over) |
| district names | `#A3A8B0` at 60 % alpha |
| player arrow | `#FFD11A`, black outline |

### 5.2 Stroke widths

Pixels on screen; k = pixels per metre. The minimap (k = 0.55) uses the city column.

| class | overview (k < 0.5) | city (0.5–1.5) | street (k ≥ 1.5) |
|---|---|---|---|
| pedestrian | hidden | 1.0 | 1.5 |
| local | 0.8 | 1.2 | 2.5 |
| park road | 0.9 | 1.4 | 2.6 |
| rural paved | 1.0 | 1.8 | 3.2 |
| mountain road | 1.2 | 2.0 | 3.4 |
| dirt / desert track | 0.7 | 1.0 | 1.8 |
| street | 1.0 | 1.8 | 3.5 |
| avenue | 1.6 | 2.6 | 5.0 |
| boulevard | 2.2 | 3.4 | 6.0 |
| **expressway** (outer / gap) | 3.8 / 1.4 | 5.6 / 2.2 | 9.0 / 3.6 |
| ramp | 1.3 | 2.0 | 3.2 |
| elevated casing (extra width) | +1.6 | +2.4 | +3.0 |

### 5.3 Draw order

1. outside fill
2. land
3. parks, gardens, plazas, forest, farm fields, mine pit
4. water edge, then water (real OSM water only inside the current map; the new terrain gets only designed water)
5. **tunnels** (dashed, under everything)
6. surface roads: desert track → dirt → pedestrian → local → park road → street → avenue → rural paved → mountain road → boulevard
7. roundabout rings
8. **ground-level expressways and ramps**
9. **elevated expressways and ramps, sorted by deck height ascending.** Each is drawn as casing → gold → gap, so a higher deck visibly crosses over a lower one.
10. outside mask (clips at the map border)
11. district labels
12. icons (tier 3 → 1)
13. parked car
14. player arrow
15. scale bar, close button, "© OpenStreetMap contributors"

### 5.4 Icons

* **Look:** flat rounded square (radius 0.45·s), 1 px white border, soft shadow, white glyph.
* **Atlas:** `map_icons_atlas.png` (37 icons, 64 px cells), glyph at s = 26.
* **Size:** s = 11 px on the full map, 8 px on the minimap.
* **Only gameplay places get an icon (tier ≥ 1). No icon (tier 0) for:**
  * homes (villa, mansion, low-rise): players find them through the real estate office
  * the 8 decorative skyline towers
  * offices, which no longer exist
* **Job offices use the same icon as their job.**
* **Tiers:**
  * Tier 1 (factions, all jobs and job offices, depots, shops, clothes, fuel, bank, car dealers, City Hall, station): always shown.
  * Tier 2 (parking, ATMs, real estate, schools, mosques, gym, cinema, bus terminal): city zoom and minimap.
  * Tier 3 (barbers): street zoom.
* **Owned property** (`owned_property`, gold `#E0A21B`, house + key glyph): only on the owner's own map, always on top of other icons, never decluttered away.
* **Declutter:**
  1. Sort by tier, then by area.
  2. Use a screen grid of 2.2·s (2.0·s on the minimap).
  3. Reserve the cells under the district labels.
  4. Place one icon per cell.
  5. Draw tier 3 first, tier 1 last.
* **Accessibility:** every type has a distinct glyph, so colour is never the only cue.

### 5.5 Text

* Only district names: Latin uppercase, letter-spaced. 20 px overview, 26 px city/street, 15 px minimap.
* No building labels, no road names.

### 5.6 Legend panel (Arabic accordion)

Mock-ups: `map_mock_full_legend.png` (all collapsed) and `map_legend_open.png` (one open, item tapped).

**Panel:** right-docked RTL dark card (`#101114` at 92 %, radius 16), 362 × 630 px at 1280 × 720.

**Layout, top to bottom:**
1. **Title:** دليل الخريطة.
2. **Search (optional):** بحث عن مكان.
3. **Category rows**, from right to left:
   * icon
   * Arabic name
   * count
   * **show/hide switch**
   * **chevron**: ‹ when closed, ⌄ when open
   * Tapping the row opens it and closes the other categories (accordion).
4. **Item rows**, from right to left:
   * icon
   * Arabic name
   * "× N · أقرب 1.2 كم" (or just the distance for single places)
   * ‹ "go" arrow
   * **Tapping an item:** the map centres on the nearest instance, pulses a gold highlight ring and opens a card with a **GPS** button (route guidance later). A second tap cycles to the next instance.

**Categories, in the owner's order** (`buildings.json → legend`):

| category | items |
|---|---|
| **الفصائل** | each faction its own entry: مستشفى، مقر الشرطة، مركز الحماية المدنية، دار المدينة |
| **الوظائف الرئيسية** | ميكانيك، مستودع الشاحنات، سيارات الأجرة، مكتب البريد، الميناء، سوق السمك، مستودع، مصنع |
| **وظائف أخرى** | زراعة، مستودع المحاصيل (بيع)، قطع الأشجار، منشرة الخشب (بيع)، منجم، مستودع المعادن (بيع)، صيد السمك |
| **المتاجر** | متجر، متجر ملابس، حلاق |
| **السيارات** | محطة وقود، موقف سيارات، حظيرة متعددة الطوابق، معرض سيارات |
| **المال** | البنك، صراف آلي، مكتب العقارات |
| **الخدمات** | المحطة المركزية، محطة الحافلات، مدرسة، مسجد |
| **الترفيه** | قاعة رياضة، سينما، الملعب |
| **ممتلكاتي** | *only when the player owns a property*: his homes, with the gold owned-property icon |

There is **no السكن category and no offices**. The road key sits behind an "ⓘ" button in the panel header.

**State and data:**
* Switch states are saved in `user://settings.cfg`.
* Counts and distances come from `pois.json`.
* Owned properties come from the player's save or server profile.

### 5.7 Implementation notes (`main.gd`)

* Remove `map.png` and `hosp_foot_draw()`.
* **Road layer:** bake roads.json once (SubViewport) into textures, keeping the tunnel → surface → elevated order. Live vectors only above k = 2.5.
* **POI data:** `pois.json` (id, type, x, z, tier; tier ≥ 1 only) in 100 m buckets.
* **Icons:** drawn from the atlas.
* **Legend:** a `ScrollContainer` of category `Button`s with a chevron + `CheckButton`; item `Button`s call `focus_poi(type)`.
* **Owned properties:** a separate per-player overlay layer, drawn last.

## 6. Phased build plan (images before every APK)

Rhythm for every step: data image → Blender renders → in-game build → screenshots → APK. Effort is in working days for one agent on 2 cores.

| # | Step | Effort |
|---|---|---|
| **1** | **New map UI**: road layer, district labels, icon atlas, declutter, accordion legend (Arabic), ممتلكاتي overlay | 4–5 d |
| **2** | **Size hygiene + pack system** (perf report) | 2–3 d |
| **3** | **Midtown prototype**: roads + hospital streets + Central Plaza + Station Gardens, deletions in tile 11, and the **facade upgrade pass on Midtown's kept buildings** | 8–10 d |
| 4 | Facade upgrade pass for all kept buildings, tile by tile (§2.6): shader families, roof kit, LODs | 6–8 d + ~1 d per district |
| 5 | Expressway builder (decks, piers, ramps, Soho junction) | 8–12 d |
| 6 | New-building generator (villa + garden wall, mansion, new low-rise, job-site sheds, depots) + landscaping (gardens, plazas) | 6–8 d |
| 7 | Interior templates: Police HQ, City Hall, bank, post office, shop, clothes, fuel kiosk, mechanic, car dealer | ~18 d |
| 8 | Job system hooks: job offices / work licence, depots buying goods, farm plot states | 5–7 d |
| 9 | District packs (Soho/Mayfair, Montmartre/Chelsea/Marina, Brooklyn, Docklands) | 18–20 d |
| 10 | **Countryside pack:** six terrain tiles from `countryside_dem.png`, splat materials, forest MultiMesh, mine pit, farmland plots, Country Highway + trumpets, rural/mountain/dirt/desert roads, viewpoints | 12–16 d |
| 11 | Hyde Park; home templates + real estate purchase flow | 6–8 d |

**Total about 105–125 working days.** Steps 1–3 (new map, packs, the hospital district with upgraded facades) take about 3–3.5 weeks.

## 7. Risks

* **Kept PLATEAU quality:** 3,046 kept meshes must all pass the facade upgrade. Some odd roofs and antennas need rules or manual fixes; review per district with renders.
* **Performance:** about 4,000 buildings again (vs 1,440 in v3). The facade pass must merge per family per cell, use LODs and box colliders, or the city gets heavier than today.
* **New terrain pack (6 tiles):**
  * the seam at x 1690 must match (the DEM edge is pinned to 7.9 m)
  * mountain road and hairpin geometry need careful cut/fill
  * forest density must be capped for phones
* **Expressway and junction geometry** remain the hardest modelling task.
* **Homes are 1,163, not 1,300:** more can come from decor stock if the owner wants.
* **Legal:**
  * OSM ODbL (attribution + share-alike of roads.json)
  * PLATEAU CC BY 4.0
  * CC0 textures (ambientCG / Poly Haven)
  * fictional names
  * no brands or institutions
