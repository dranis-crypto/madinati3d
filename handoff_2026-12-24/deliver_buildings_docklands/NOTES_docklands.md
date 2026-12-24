# Docklands buildings: working notes (resume from here)

Task (coordinator, owner approved, 2026-12-23): build the buildings of the empty Docklands north-east (x > 1207, z < 443; no building tile there).
Factory b00788 (1424, 234.5) = THE job factory: main entrance, basic interior hall (open floor, machines, foreman spot), interaction points JSON.
Same style/pipeline as Midtown v3 (shared materials/atlas, box collision). No brands/logos. 0 triangles in the road footprint, nothing under/through
ramp decks, terrain from corrected /home/claude/roadgen/out/terrain/g02.glb g12.glb. Nothing under /home/claude/godot. nice -n 10, one heavy job at a time.

## Inputs
- roads: /home/claude/roadgen/out/docklands_roads.glb, footprints /home/claude/roadgen/work/*_footprint.wkb (incl. docklands_ramps_footprint.wkb)
- cut building tiles: /home/claude/roadint/out/b02.glb b12.glb (b12 covers x <= 1207, b02 z >= 443)
- design: /home/claude/agents/design/buildings.json (69 new lots in the NE: factory, car_dealer, 2 fuel, 2 parking, warehouse, sawmill/ore/produce depots, 5 villa, 54 lowrise)
- CITY_PLAN: Docklands = port, truck depot, mechanic, car dealers, warehouses/factories, Trade Yard (x 1470-1680, z -90..140); material family concrete / metal cladding
- job_offices.json: factory_worker -> b00788; "Docklands plan details the desk and the forklift spawn"

## Findings so far
- Design lots predate the road layout: many overlap the road footprint (up to 850 m2) and 6 sit largely under the expressway decks
  (b00854 warehouse 2372 m2 of 3681). => build on real blocks (area - road - decks - existing tile buildings), use lots only to pick the use.
- Overhead decks = road triangles > 2.5 m above the corrected terrain (cache/site.pkl 'deck', buffered 1 m).

## Work dir: /home/claude/agents/buildings/docklands/
- tools/d0_site.py  -> cache/site.pkl, cache/terrain.npz, cache/site_plan.png
- tools/d1_blocks.py -> cache/blocks.pkl (blocks = NE area - road(+1.5 m) - decks(+3 m) - existing tile buildings(+3 m))
- tools/terrain.py   (exact barycentric height lookup on corrected g02/g12), cache/hmap.npy/png (3 m grid)
- tools/d2_plan.py   -> cache/plan.json + plan.png: 88 buildings, 64.7k m2 footprint. Canal (terrain < 5 m) +3 m excluded.
  Uses: factory block, fuel, trade yard (sawmill, ore bays, yard sheds), parking, port (canal < 40 m), warehouse, residential
  (plan lowrise/villa lots at the N/S/E edges), office (lowrise lots in the core: D047, D078, D079, D084 = deviation, report),
  workshops, infill to >= 35 % coverage.
- tools/dok_layout.py + d3_textures.py -> tex/DOK_Industrial_{albedo,normal,orm} (2048x1024, procedural CC0)
- Factory layout decided: hall 44 x 30 m (sawtooth), office wing 9 m deep on the boulevard side (N) with main entrance + lobby
  (licence desk by job_offices desk rule), yard 13 m on the E side with docks, gate from the S street.

## Pipeline (tools/dk_run_all.sh): d0_site, d1_blocks, d1b_hmap, d2_plan, d3_textures, d4_generate, d4b_factory, d5_assemble, d6_render (previews)
- Result (2026-12-24): 88 buildings, 109,550 tris, 208 collision boxes, 12 cells; out/docklands_buildings.glb (8.4 MB, MID_* name-only),
  out/docklands_buildings_col.glb, out/docklands_buildings.json, out/factory_interaction_points.json; checks ALL PASSED (road 5 cm, decks, existing, floating).
- Roads were updated at 23:41 (j627 bridge, closures): full chain re-run after that; NE road area unchanged (155,706 m2).
- Fixed on the way: inner wall faces coplanar with outer faces (now 0.12 m thick, door leaves double-sided); P3 3D point passed as (x, y) to obox in the factory.

## QUEUED NEXT (coordinator, owner approved): remove the 24 floating pieces (b01359 b01369 r02420 r02427 r02436 r02441 r02442 r02446 r02448 r02464 r02471
  r02475 r02481 r02486 r02491 r02504 r02508 r02514 r02517 r03005 r03358 r03428 r03430 r03454) + the floating frame in Midtown 04_towers_street 'before',
  index-only on top of out/tiles b01/b11/b21 (and /home/claude/roadint/out/b02.glb b12.glb if any piece is there); scan Midtown/Soho/Docklands for any piece
  floating > 1 m with nothing below; before/after renders; exact file list. Midtown v3 files are being integrated by the coordinator now.

## Floating-pieces task (in progress, 2026-12-24)
- tools/s10_float.py (scan | cut -> out/tiles_v4/): bases b01/b11/b21 = out/tiles (v3, = game), b02/b12 = /home/claude/roadint/out (Docklands cut), b22 = game.
  Removal = the 24 listed ids (PLATEAU ownership, 618 faces) + welded pieces in Midtown/Soho/Docklands whose bottom is > 1 m above any support
  (terrain point-in-triangle without ceiling, road decks, midtown_buildings.glb, other pieces below, or other pieces' vertices within 1.5 m = roof on wall tops).
  'canopy' class (area > 1500 m2, thickness < 12 m, gap < 12 m: station platform roofs) is reported, NOT removed. Hospital site never touched.
- Lessons: terrain is decimated (vertices up to 95 m apart) and building bases sit below it -> no height ceiling for the terrain; unwelded roofs need proximity support.
- Last scan: 275 floating (soho 119, docklands 77, midtown 75) + 4 canopies; after removal + 2 follow-up passes only the 4 canopies remain.
- tools/s11_render.py: review (highlight = red removals / yellow canopies) and before/after renders -> renders/float/.
- DONE: cut -> out/tiles_v4/{b01,b11,b21,b02,b12,b22}.glb (+ float_report.json, verify_scan.json: PASS, only the 6 kept canopies float, hospital untouched).
  Station platform-roof complex (5 pieces, bottom 13.82 m, Midtown) + one 116 x 123 m slab in Soho kept as 'canopy' (owner decision).
- The 'floating frame' was r02526 in midtown_buildings.glb (62 x 62 m roof at 157 m on a 4 x 4 m shaft, no walls in PLATEAU). s4 REMOVE_ONLY: dropped from the
  glb/proxies, its tile faces stay removed. midtown glb now 171 buildings, 358,028 tris, 997 boxes; out/tiles (v3) unchanged byte for byte; s9 ALL PASSED.
- Renders: renders/float/pair_f1..f6 (before/after), rv_* (highlight review).

## Status
- [x] inputs read, site data
- [x] blocks + land use
- [x] industrial atlas (DOK_Industrial)
- [x] generator (sheds, factory, offices, residential via Midtown s3 on extruded shells)
- [x] factory interior + interaction JSON
- [x] checks, collision, previews (renders/dk01..dk10), integration notes (docklands/INTEGRATION_docklands.md)
- dense terrain sampling fix (factory floor 8.18, was 7.46: ground showed through); final 110,756 tris, 209 boxes
