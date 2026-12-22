# Madinati3D – City Plan v1 (whole-map redesign)

Author: level/map design agent (working as level designer, art director, game designer and UX designer together) · 2026-12-22 · Status: **plan + data only. No game file was changed.** The main assistant applies it step by step after the owner approves.

This plan replaces the earlier `PLAN.md` (that one put every public place south of the hospital; the owner rejected that clustering).

## Deliverables (all in `/home/claude/agents/design/`)

| file | content |
|---|---|
| `CITY_PLAN.md` | this document |
| `roads.json` | **3,743 road segments + 1,457 junctions**, Godot world coords. Each road has class, width, lanes, sidewalk, parking, median, one-way flag, speed and the measured real gap; each junction has its control type. Derived from OpenStreetMap (attribution inside the file). |
| `buildings.json` | **3,938 functional buildings** (id, district, type, name, name_ar, footprint, icon_pos, area, floors, height, frontage, tier, interior) plus `areas` (parks/plaza) and the type table |
| `buildings_deleted.json` | **5,580 PLATEAU buildings to delete**, each with its source id (`<mesh tile>:<OBJ material>`) and the reason |
| `district_map.png` | district map: colour per district, kept vs new buildings, roads, roundabouts, parks |
| `buildings_keep_delete.png` | keep (grey) / new (green) / delete (red, orange, magenta) |
| `map_mock_full.png` | full map, whole city on a 1280×720 phone screen, in the new style |
| `map_mock_full_zoom.png` | full map zoomed to street level (1.6 px/m, every building icon visible) |
| `map_mock_mini.png`, `map_mock_mini_soho.png` | minimap (230 px = 420 m, drawn at 2×) at spawn and in Soho |
| `icons_all.png`, `map_icons_atlas.png` + `.json` | the 50-icon set; the atlas (64 px cells) is ready to load in Godot |
| `ref_osm_overlay.png` | OSM roads over the PLATEAU buildings (alignment check) |
| `tools/` | every script used (OSM download parse, PLATEAU building parse, roads, city pipeline, icons, mock-ups). Re-run order: `osm_parse.py → osm_water.py → bldg_parse.py → roads_build.py → city.py → atlas.py → map_mock.py → district_map.py` |
| `osm/` | raw OSM tiles (12 × OSM API `map` calls) and intermediate files |

---

## 0. Assumptions (instead of questions)

1. **Playable area = the whole ground rectangle** that already exists in the game: Godot x −1700…1690, z −1395…1375 (3.4 × 2.8 km, nine `g*.glb` tiles). PLATEAU only has buildings in the middle; the empty parts (palace grounds, the north-east, east of the river) become new districts.
2. **Georeference.** PLATEAU EPSG:6677 with origin (−5841.84, −35602.87) (`/home/claude/plateau/origin.json`). Godot (0,0) = **35.67908 N, 139.76880 E**, the Yaesu side of Tokyo Station. The rectangle spans 35.6656–35.6921 N, 139.7487–139.7878 E (mesh 533946xx).
3. **Real road network, real city shape, fictional identity.** We keep the real street pattern because it fits the PLATEAU gaps exactly. All names are fictional foreign-city/district names. No Japanese, Algerian, political or brand names.
4. **Owner's latest rules apply:** district names in Latin script only on the map, buildings have **no text on the map** (icons only), icons spread over the whole map by district character, and unique services sit where they make sense.
5. **Water** comes from OSM (moats, Nihonbashi/Kamejima rivers, Sumida). In-game it can start as a flat dark plane over the DEM; the map shows it from day one.
6. **Phone budget is the hard constraint.** Everything below is phased so that the base APK shrinks (perf report: 191 MB → ~50–80 MB) and districts arrive as downloadable packs.

---

## 1. Districts (Latin names only)

Image: **`district_map.png`**. Polygons are in `tools/districts.py` (Godot x,z).

| District | Real area it sits on | Character / identity | Bldgs (kept + new) | Signature places |
|---|---|---|---|---|
| **Manhattan** | Marunouchi / Otemachi (west of the station) | Downtown: glass towers, government, banks. Wide boulevards, strict grid | 137 (94 + 43) | **City Hall**, **Police Headquarters**, **Central Station** (the red-brick station building, kept), 6 banks, hotels, parking garages |
| **Midtown** | Yaesu / station east side | Civic centre and **spawn**: Central Plaza, hospital, linear park on the old tracks | 242 (178 + 64) | **City Hospital** (done), Central Plaza, Station Gardens, fire station, police station, bus terminal, supermarket |
| **Soho** | Nihonbashi | Old commercial quarter: shops, restaurants, a mall, along the river | 311 (227 + 84) | Mall, 7 clothes shops, jewellers, electronics, cafés/restaurants |
| **Mayfair** | Ginza / Kyobashi | Luxury shopping avenue, hotels, cinema | 705 (493 + 212) | Jewellers, boutiques, mall, cinema, hotels, banks |
| **Montmartre** | Hatchobori / Kayabacho | Mixed residential: small shops, bakeries, cafés, schools | 419 (299 + 120) | Mosque, 2 schools, bakeries, cafés, neighbourhood supermarket |
| **Brooklyn** | North-east (empty in PLATEAU; real street grid) | New residential district: apartment blocks with shops below | 772 (62 + 710) | 2 mosques, schools, 2 supermarkets, 3 fuel stations, fire station, clinic |
| **Chelsea** | Shimbashi / Hibiya side (south-west) | Hotels, offices and apartments, calm leisure (no nightlife) | 703 (399 + 304) | Hotels, cinema, restaurants |
| **Marina** | Tsukiji / Shintomi riverside | Waterfront apartments and leisure | 245 (158 + 87) | Fish market, riverside restaurants |
| **Docklands** | East bank of the river + Tsukishima | Industrial, port, logistics, **car trade** | 396 (126 + 270) | Port, 3 car dealers, 4 mechanics, truck depots, car washes, 3 fuel stations |
| **Hyde Park** | Palace grounds + moats (no PLATEAU buildings) | Big green park with water, sports | 8 pavilions | **Stadium**, park cafés, park police post |

**Player flow (level-design view):**
* **Spawn → Central Plaza (Midtown).** Two landmarks are in sight right away: the hospital to the north and Central Station's façade to the west across the new Station Gardens. The gold boulevards leading out of the plaza tell the player "this way to the rest of the city".
* **Landmark per district** so players can orient without text: Manhattan towers + City Hall, the Station dome, the Soho mall by the river, the Mayfair cinema/shopping avenue, the Brooklyn stadium-style apartment blocks and mosques, Docklands cranes and port, the Hyde Park stadium and lakes.
* **Distances:** Midtown → any district edge is 400–1,200 m (1–3 min by car on boulevards). Everyday services (fuel, parking, ATM, café, convenience) are in every district, so no player has to cross the map for basics. Rare services (car dealer, port, stadium, City Hall) are reasons to travel.
* **Roleplay loops by district:** police patrols downtown and in Mayfair (jewellers and banks are robbery targets); EMS runs from Midtown; mechanics and tow trucks work out of Docklands; delivery drivers move between the Soho/Mayfair shops and the Brooklyn homes.

---

## 2. Buildings: what is kept, deleted and built

Image: **`buildings_keep_delete.png`**. Rules are in `tools/city.py`. Each PLATEAU building is one material block in the LOD2 OBJ files: **7,635 buildings**.

| Decision | Rule | Count |
|---|---|---|
| **Keep** | footprint ≥ 200 m², height ≥ 3.5 m, compact shape, not on a road. They get our facades (the game already replaces PLATEAU textures, so no Japanese signage remains) | **2,036** |
| Delete – small (replaced by infill) | footprint < 200 m² and < 45 m tall (Tokyo "pencil" buildings 4–8 m wide; impossible to give each a function and a door) | 4,045 |
| Delete – tiny | < 40 m² or < 3.5 m tall (kiosks, sheds, canopies) | 1,362 |
| Delete – blocks road | > 8 % of the footprint on the carriageway | 129 |
| Delete – rail / viaduct | elongation > 6 and < 30 m tall: Tokyo Station platforms and the elevated tracks. The station building itself (`53394611:tkjp200019`) is **kept** | 31 |
| Delete – odd shape | roof/hull < 0.45 and < 40 m tall | 13 |
| **New – infill** | the land freed by small buildings, minus the widened road corridor (target width + sidewalks), cut into ~800–1,600 m² lots (k-means) | ~1,200 |
| **New – lots on empty land** | Brooklyn, Docklands, Chelsea-west and Marina blocks between the real OSM streets, ~900 m² (housing) to ~2,600 m² (warehouses) | ~700 |
| New – designed | hospital (done), stadium, 7 Hyde Park pavilions | 9 |

Deletions per tile (total / delete / keep): b00 1179/878/293 · b01 2201/1600/601 · b02 1508/1225/282 · b10 12/0/4 · b11 927/632/293 · b12 1025/748/277 · b20 27/6/21 · b21 546/346/200 · b22 210/145/65. No tile is deleted whole; tiles b10 and b20 are almost empty anyway (palace and river side).

**Result: 3,938 functional buildings.** Each has one type:

* **Housing and workplaces (tier 3):** mixed (shops below, flats above) 1,241 · apartment 1,125 · office 804 · warehouse 223 · office tower 143 · factory 58 · apartment tower 10.
* **Services, shops and places (tiers 1–2):** 257 places, spread by district (the full list is in `buildings.json`):
  * cafés 40, parking lots 35, restaurants 26, ATMs 19, banks 18, convenience 17, clothes 17, fast food 16, pharmacies 13, hotels 13, parking garages 13
  * **fuel 11** (Brooklyn 3, Docklands 3, and one each in Chelsea, Manhattan, Mayfair, Midtown and Soho; all on boulevards/avenues, all on new open lots)
  * gyms 8, barbers 8, **police 7 + HQ**, bakeries 7, supermarkets 6, schools 5, shoes 5, jewellers 5, electronics 5, clinics 4, real estate 4, **mechanics 4**, car washes 3, mosques 3, **fire stations 3**, **car dealers 3**
  * post offices 2, cinemas 2, truck depots 2, taxi ranks 2, malls 2, plus City Hall, Police HQ, Central Station, bus terminal, port, fish market, stadium and the hospital.
* **Placement method:** per-district quotas (e.g. Docklands gets car dealers, mechanics and truck depots; Mayfair gets jewellers, boutiques and hotels). Each quota picks the best-fitting building by frontage road class, size and **minimum spacing between places of the same type** (e.g. 400 m between fuel stations in Brooklyn), so places are spread out, not clustered.
* **Names:** public places get a type + foreign city name (e.g. "Cafe Vienna", `مقهى فيينا`); homes and offices get a numbered name ("Apartment Brooklyn 12", `عمارة سكنية بروكلين 12`). Names appear only in the UI when you enter or tap, never as map labels.

**Interiors (from `interior` field):**

| value | meaning | count |
|---|---|---|
| `done` | hospital | 1 |
| `yes` | **first interior to build**: the instance of each enterable type nearest spawn. Police HQ, City Hall, fuel station, bank, supermarket, clothes shop, café, car dealer, mechanic | 9 |
| `template` | the same type elsewhere: **re-uses that type's interior template** (door → template interior), no new art | 92 |
| `later` | other enterable types (restaurant, pharmacy, gym, hotel lobby, police stations, fire stations…), one template each, later | 158 |
| `shared_apartment` | homes: one shared apartment interior (player housing) entered by teleport, later | 2,364 |
| `no` | offices, warehouses, parking, factories: closed doors (façade only) | 1,314 |

This "one interior per type, many doors" approach (like big roleplay servers do) keeps the APK small: about 20 interior templates for 3,900 buildings.

**Known data limits (to refine when building):** new-lot footprints are convex hulls (the builder should clip them to the block and to kept buildings, and hollow big ones into courtyard blocks); some blocks keep small gaps where pencil buildings were removed (these become yards or parking); kept-building heights come from PLATEAU.

---

## 3. Roads: real network, realistic hierarchy

**Source: real OpenStreetMap data.** The Overpass API servers were down (`overpass-api.de` connection closed, two mirrors returned "osm3s database missing"), so I downloaded the area as 12 tiles from the main OSM API (`api.openstreetmap.org/api/0.6/map`, 69 MB). **Attribution required: "© OpenStreetMap contributors", ODbL 1.0.** Add it to `CREDITS.txt` and to the map screen (small text). `roads.json` is a derived database: if it ships inside the game it must stay available under ODbL. The rendered map and 3D roads are a "produced work" and need attribution only.

**Processing (`tools/roads_build.py`, `city.py`):**
* **Kept:** trunk/primary → **boulevard**, secondary → **avenue**, tertiary → **street**, residential/unclassified/living → **local**, pedestrian → **pedestrian**.
* **Dropped:** the elevated Shuto expressway (motorway), tunnels, layer < 0 or ≥ 2, service roads, footways, steps, alleys with a real gap < 4.5 m, and short dead ends. In total about 14 km of local streets were removed (119 → 105 km).
* **Width:** each segment's **real building gap** was measured every 6 m (20th percentile). Width = min(class target, gap − 2×1.5 m sidewalk). Where the neighbours are deleted small buildings, the new infill respects the full target corridor, so those streets get wider. Where large kept buildings constrain the road it stays narrow and is flagged `narrow` (one-way or shared surface).
* **Result:** boulevards 43 km (gold on the map), avenues 30 km, streets 42 km, locals 105 km, pedestrian 8 km.

| class | carriageway | lanes | sidewalk | parking lane | median | speed |
|---|---|---|---|---|---|---|
| boulevard | 30 m (15 m per carriageway where OSM has dual carriageways) | 3+3 | 5 m | no | 4 m planted | 60 |
| avenue | 19 m | 2+2 | 4 m | both sides | – | 50 |
| street | 12.5 m | 1+1 | 3 m | both sides | – | 40 |
| local | 7.5 m (or narrow one-way) | 1+1 | 2 m | no | – | 30 |
| pedestrian | 8 m paved | – | – | – | – | – |

**Junctions (1,457):** nodes with ≥ 3 arms, clustered within 20 m (dual carriageways give 2–4 nodes per crossing). Control types:
* **519 signalised:** every junction with an avenue/boulevard, plus streets where OSM has signals. Zebra crossings on all arms.
* **277 stop on the minor road** (street junctions).
* **649 give-way** (local junctions).
* **12 roundabouts**, chosen where a ≥ 4-arm avenue/street junction has ≥ 30 m clear of buildings: Hyde Park ×5, Brooklyn ×4, Docklands ×3, radius 24 m. Boulevard–boulevard crossings stay signalised for traffic capacity.

Bridges keep OSM's `bridge` flag. Roads mostly follow the existing ground. When the 3D roads are built (§6), sample the DEM and flatten the kerb lines so the surface stays smooth.

---

## 4. The new map (minimap + full map)

Mock-ups: `map_mock_full.png` (overview), `map_mock_full_zoom.png` (street level), `map_mock_mini.png`, `map_mock_mini_soho.png`. They are drawn only from `roads.json`, `buildings.json` and OSM water, exactly what the game will have.

**Style taken from the owner's references:** very dark charcoal land, darker navy water with a soft edge, **no building shapes**, roads as clean grey centre-line strokes whose width and brightness follow the class, main routes in muted gold, small flat icons sitting on each place, almost no text. Nothing is copied from the other game's UI: the panels, search box and icon art are all our own.

### 4.1 Exact drawing spec

**Colours**

| element | hex |
|---|---|
| land (inside the playable rectangle) | `#1C1D20` |
| outside the playable area | `#111214` |
| water | `#10233A` |
| water soft edge (Gaussian blur ~3 px drawn under the water, 2× alpha) | `#18304A` |
| parks / Station Gardens / pocket parks | `#1E2721` |
| pedestrian | `#33363A` |
| local | `#41444A` |
| street | `#5A5E64` |
| avenue + roundabout rings | `#7A7E85` |
| **boulevard (main routes)** | **`#B8974A` muted gold** |
| district names | `#A3A8B0` at 60 % alpha |
| player arrow | `#FFD11A`, 1 px black outline (unchanged) |

**Stroke widths (px on screen) by zoom band**, where k = pixels per metre:

| class | overview (k < 0.5) | city (0.5 ≤ k < 1.5, also the minimap at k = 0.55) | street (k ≥ 1.5) |
|---|---|---|---|
| pedestrian | hidden | 1.0 | 1.5 |
| local | 0.8 | 1.2 | 2.5 |
| street | 1.0 | 1.8 | 3.5 |
| avenue | 1.6 | 2.6 | 5.0 |
| boulevard | 2.2 | 3.4 | 6.0 (dual carriageways show as two gold lines) |

Round joints and caps, anti-aliased.

**Icons**

* **Look:** our flat rounded square (corner radius 0.45·s), 1 px white border, soft shadow, white glyph.
* **Size:** half-size **s = 11 px** on the full map, **8 px** on the minimap. Tier-3 icons are drawn at 0.75·s.
* **Atlas:** `map_icons_atlas.png`, 64 px cells, glyph drawn at s = 26. Scale it with `draw_texture_rect_region`.
* **Glyph and colour both carry the meaning,** so the map stays readable without colour vision.
* **Tiers by zoom band:**

  | where | tiers shown |
  |---|---|
  | full map, overview | 1 + 2 |
  | full map, city | 1 + 2 |
  | full map, street | 1 + 2 + 3 (every building has its icon) |
  | minimap | 1 + 2 |

* **Tier-1 icons near the minimap edge:** hospital, Police HQ, City Hall and a selected waypoint stick to the minimap edge when they are off-screen (this is the existing behaviour).

**Text:** only district names. Latin uppercase, letter-spaced (one space between letters, tracking ≈ 0.25 em), Plex Sans Bold.
* Size: 20 px on the overview, 26 px at city and street zoom, 15 px on the minimap (only when the district's label point is in view).
* Placed at fixed label points (`label` in `districts.py`).
* **No building labels and no road names** (owner's rule).
* Optional, recommended by UX: tapping an icon on the full map opens a small Arabic card with the name and a "set waypoint" button. That is progressive disclosure, not a map label.

**Declutter (no overlaps at low zoom):**
1. Sort the candidate icons by (tier ascending, footprint area descending).
2. Divide the screen into cells of 2.2·s (2.0·s on the minimap).
3. Reserve the cells under the district labels.
4. Place icons in order; skip any icon whose cell is already taken.
5. Draw the placed icons tier 3 first, then tier 2, then tier 1 (most important on top).

At overview zoom this shows about 190 icons over the whole city (see the mock-up). Zooming in reveals more because the cells get smaller in world terms.

**Draw order:**
1. outside fill
2. land rectangle
3. parks
4. water edge, then water
5. roads: pedestrian → local → street → avenue → boulevard
6. roundabout rings
7. outside mask (clips roads at the map border)
8. district labels
9. icons (tier 3 → 1)
10. parked-car marker
11. player arrow
12. scale bar, close button, small "© OpenStreetMap contributors" in a corner of the full map

### 4.2 Implementation notes for `main.gd`

* **Remove** `map.png` (the baked roof image, 18.5 MB VRAM) and `hosp_foot_draw()`. Building shapes are no longer drawn.
* **Road layer:** at load, draw `roads.json` once into **baked textures** with a `SubViewport` (`render_target_update_mode = ONCE`) using `draw_polyline`:
  * overview texture: 2048 × 1664 (1.66 m/px)
  * street-level tiles: 4 × 2048² (≈ 0.83 m/px)

  Use them for the full map and the minimap. Redraw live vectors only above k = 2.5, with a 100 m spatial grid to cull. That keeps the per-frame cost at one or a few textured quads plus about 50 icons. The texture could also be made offline (a PIL script like `map_mock.py`) and shipped as an ETC2 PNG of ~1–2 MB.
* **POI data:** `buildings.json` → a trimmed `pois.json` (id, type, x, z, tier). Load it into a dictionary of 100 m buckets for the minimap query.
* **Icon atlas:** one texture plus a rect dictionary (`map_icons_atlas.json`). This replaces the per-icon primitive drawing of `poi_icon()`, which would be too slow for 3,900 icons.

---

## 5. How this was decided (the four roles)

* **Level design:** we kept the real street network (believable flow, no dead-end layout bugs). Spawn sits in an open plaza with two landmarks in view. Every district has a landmark and a distinct silhouette:
  * Manhattan: towers
  * Soho/Mayfair: dense low-mid shopping streets
  * Brooklyn: uniform 6–9-floor blocks
  * Docklands: low sheds and cranes
  * Hyde Park: open greenery

  The deleted station tracks become a park, which opens a sightline from Midtown to the Station façade.
* **Art direction:**
  * Each district gets one façade family and one accent colour (the district colours in the map image), used on awnings, signs and street furniture.
  * The map is a calm, low-saturation palette where only the gold routes and the icons pop. That is the visual hierarchy: route → places → names.
* **Game design:**
  * Common needs (fuel, parking, ATM, food) are local everywhere, which supports autonomy.
  * Rare and unique services pull players across the map, which creates encounters and relatedness.
  * Robbery targets (banks, jewellers, fuel) are spread out so police roleplay has variety.
* **UX:**
  * No text clutter.
  * Icons tell meaning by glyph + colour.
  * Progressive disclosure: tiers by zoom, and tap for details.
  * Minimum icon size of 16 px on the minimap.
  * The minimap only shows what you can reach soon (tiers 1–2).

---

## 6. Phased build plan (small steps, images before every APK)

Rhythm for every step: **1) top-view image from the data → 2) Blender render(s) → 3) in-game build → 4) screenshots → 5) APK**. One district or system per APK.

Packs follow the perf agent's design (`/home/claude/agents/perf/REPORT.md` §4):
* ZIP packs mounted with `load_resource_pack()`, hosted on the public GitHub releases repo, resumable download with SHA-256 check.
* **Base APK target: 50–80 MB.**
* One pack per district (~8–15 MB each after geometry simplification and ETC2) plus interior-template packs.

Estimates are honest working days for one agent on this 2-core machine, including image reviews.

| # | Step | What | Images before the APK | Effort |
|---|---|---|---|---|
| **1** | **New map UI** | Data-only change: bake roads.json into the road layer, district labels, icon atlas + declutter, pois.json, remove map.png + footprint drawing. The world is unchanged. | the mock-ups here, then in-game screenshots | 2–3 d |
| **2** | **Size hygiene + pack system** | Perf report steps: orphan textures out, ETC2, hospital → pack, loader | APK size table | 2–3 d |
| **3** | **Road builder prototype (Midtown)** | Blender script reading roads.json: carriageway, kerbs, sidewalks, markings, signal-junction polygons, crossings, one roundabout. Delete the station platforms + small buildings in tile 11 only, ground cut, Station Gardens + Central Plaza | top view + 3 eye-level renders | 6–8 d (junction geometry is the hard part) |
| 4 | Building generator | footprint → extruded building with type-based façade/roof/ground-floor shops; LOD + box colliders; Midtown infill | renders of 10 types | 6–8 d |
| 5 | Midtown + Manhattan complete | roads + generated infill + kept shells, all icons live; City Hall, Police HQ, Central Station exteriors | district renders | 4–5 d |
| 6 | First interior templates | police HQ, City Hall, bank, supermarket, clothes, café, fuel kiosk (+ hospital done) | each interior render | 2–3 d each (~15 d) |
| 7 | Soho + Mayfair (pack) | apply deletions/infill, roads | renders | 4 d |
| 8 | Montmartre + Chelsea + Marina (packs) | same | renders | 5 d |
| 9 | Brooklyn (pack) | all-new blocks + roads on empty land | renders | 4 d |
| 10 | Docklands (pack) | warehouses, port, car trade + car-dealer/mechanic interiors | renders | 6 d |
| 11 | Hyde Park | park landscaping, water plane, stadium shell | renders | 3–4 d |
| 12 | Polish | traffic signals logic, more templates, shared apartment | – | ongoing |

**Total to a complete city: about 65–80 working days.** The first three steps give a visible "wow" (new map plus one finished district) in about 2–3 weeks.

## 7. Risks

* **Performance:**
  * 3,900 buildings + 240 km of road on phones. Mitigation: merge static meshes per 250 m cell and district, LOD and `visibility_range` (generated buildings 600 m, details 120 m), **box colliders, never trimesh** (perf P4: today's trimesh city is 1.1 M tris of collision), one shared façade atlas, district packs not loaded far away.
  * Generated road meshes: build them offline in Blender into per-tile glb, not at runtime.
* **APK size:** the base keeps only Midtown/Manhattan + roads + shared textures; everything else is packs. Every APK records its size, and a step that grows the base by more than 8 MB is rejected.
* **Junction geometry:** dual carriageways, complex Tokyo intersections and 5–6-arm junctions make automatic junction meshes hard. Mitigation: simple flat junction polygons (convex hull of the arm ends + kerb fillets), hand-fix the worst 20, test on Midtown first.
* **Data alignment:** OSM and PLATEAU align within ~1–2 m (checked in `ref_osm_overlay.png`). Some kept buildings intrude on target widths, so those roads stay flagged `narrow`.
* **Generated footprints are approximate** (convex hulls of k-means lots). The building generator must clip and inset them; expect manual fixes in dense blocks.
* **Legal:**
  * OSM ODbL attribution and share-alike for roads.json.
  * PLATEAU CC BY 4.0 attribution stays.
  * No real brands, no real political or institution names. City Hall, Police HQ etc. are generic; districts use foreign city/district names (which are place names, not brands).
* **Scope:** the full city is a multi-month effort. The phase order puts a playable, impressive core first, so the project is never stuck half-finished.
