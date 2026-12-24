# Docklands roads: report

Status: **generated, checked, NOT integrated** (nothing was written under godot/game).
There is **one design conflict the owner or designer must decide on**: the cloverleaf ramps sit too low over local streets. See section 4.

## 1. Inventory: what exists in Docklands
- District polygon (districts.py): x 900..1690, z -450..1375. The region area is 1.27 km².
- **Terrain:** g12 (x 561..1693, z -472..453) and g02 (x 561..1693, z 453..1378) cover all of Docklands. Nothing is missing.
- **Buildings: partly missing.** b12 covers x 469..1207, z -500..483, and b02 covers x 512..1662, z 443..1387.
  **No building tile covers x > 1207 for z < 443**, which is the north-east third of the district. That is where the
  factory is. There the generator works on terrain only. The buildings.json buildings planned for that area
  (`new:lot`, e.g. Factory b00788, Motors Lisbon, Warehouse Docklands 1) are not modelled yet. I did not invent any.
- **Factory:** b00788 "Factory Docklands 1" at (1424, 234.5). It is the one job factory (level/PLAN_MIDTOWN.md). Its block is
  an empty lot surrounded by finished roads (see `docklands_factory*.png`).
- **Neighbours:** brooklyn (N), montmartre (W) and marina (SW) are not built yet. Soho touches Docklands only at the point (900,-250).
  Midtown does not touch it at all.

## 2. Results
| | value |
|---|---|
| roads in the region (from roads.json) | 50 boulevard, 37 avenue, 162 street, 315 local, 5 pedestrian ground roads; 48 elevated (decks) |
| triangles | **253,818**: asphalt 57.1k, sidewalk 59.9k, kerb 54.0k, grass 3.6k, concrete 38.5k (47 decks, 279 piers), white lines 37.8k, yellow 2.9k |
| collision mesh | 91,960 triangles |
| glb sizes | roads 14.6 MB, col 2.5 MB |
| right-hand traffic | 155 carriageways reversed in the 140 m context, 107 in the region (`reversed_oneways`) |
| widened (never narrowed) | 30 roads (`widened_roads`) |
| props | 136 traffic lights (53 masts on avenues/boulevards), 632 street lights, 213 crossings, 67 stop signs, 213 give-way signs, 3 roundabout monuments, 227 lane arrows, 1052 parking bay ticks, 327 kerb ramps |
| verify_heights.py | **PASS: 0.000 % below the real terrain** (783k samples, closest 2.6 cm above) |
| float | mean 0.48 m, p99 4.3 m, max 6.3 m at (1434, 872). Over 1 m: 12.3 % (Soho 5.3 %, Midtown 0.9 %) |
| seam_check docklands soho | shared boundary 0.1 m (a single point), matched, dy 0, no duplicate props |

The float is higher than in Midtown or Soho because roads cross the port canals. 3.1 km of profile is bridged over pits
(the water is about 2–3 m below the quays). The asphalt is carried level across each canal, and its sides are skirts down to
the canal bed, so a road crossing looks like a solid causeway or embankment, not an open bridge (`docklands_bridge.png`).
The generator's grade statistic reports steep 2 m steps (max 62 % on major roads, 8 % of steps over the cap). When I sampled
the asphalt surface, the street level in the port block x 1270–1340, z 450–740 was flat at 6.5 m. The steep steps seem to come
from where the ramps touch down, but I did not finish tracking down every one. The generator also reports a "2D lift max"
of 16.7 m, which I did not locate either.

## 3. Changes made to the pipeline (copies of the originals are in work/)
- **roadgen.py** (backup: `work/roadgen_before_docklands.py`). Owner rule: no columns in the road.
  - The first run left **22 piers standing on the asphalt**.
  - New CFG values: `pillar_max_shift` 16 (was 12), `pillar_clear` 1.5 (was 1.2; a pier is 1.8 x 2.2 m), and `pillar_drop_on_road` True.
  - Result: **0 piers on the asphalt**. 15 piers are left out (`pillars_dropped` in the props JSON): on x92, x98 and x107 (x 1630–1670, z -220..-140),
    on x99 and x103, on d_riverside (x 1077–1101 and x 1084–1199) and on d_clover_loop_-1_1. The longest spans become about 100 m
    (three piers missing in a row on x92 and on d_riverside). A more realistic follow-up would be straddle bents: two columns
    beside the street with a cross beam.
  - **Soho in the game has 19 piers on the asphalt** (its props `on_carriageway: true`). Re-running Soho with this patch would fix it.
    I did not overwrite the Soho outputs.
- **render_previews.py** (backup: `work/render_previews_before_docklands.py`):
  - docklands views
  - `TILES` per district (Docklands uses the 02/12 tiles)
  - env `BTILES=/home/claude/roadint/out` loads the CUT building tiles
  - env `NOCULL=1` turns off the preview-only culling, so the previews show exactly what the game will get.
- props_game.py writes into the game, so I ran a local copy (`work/props_game_local.py`) that writes `out/docklands_props_game.json`.

## 4. What does NOT match, or needs a decision
1. **The cloverleaf ramps are too low over local streets.** This comes from the roads.json `d_clover_*` design around (1190, 20).
   The ramps cross existing ground streets at only 1–3 m above the terrain. The deck slab is 1.4 m thick, so its underside is at or
   below the street surface, and the slab blocks the street or cuts into it. The roads are generated exactly as in the map.
   I did not change the map. Crossings:

   | ramp | at (x, z) | h (m) | street underneath |
   |---|---|---|---|
   | d_clover_loop_1_1 | (1075, 35) | 1.0 | r2734 local |
   | d_clover_loop_-1_-1 | (1309, 4) | 1.1 | r2515 / r2532 street |
   | d_clover_outer_1_1 | (1047, -25) | 1.8 | r2695 local |
   | d_clover_loop_1_-1 | (1206, 118) | 2.0 | r2699 local |
   | d_clover_loop_-1_-1 | (1310, 25) | 2.2 | r2750 local |
   | d_clover_outer_-1_1 | (1146, -101) | 2.4 | r2742 local |
   | d_clover_loop_-1_1 | (1168, -78) | 2.4 | r2742 local |
   | d_clover_outer_-1_-1 | (1343, 50) | 2.4 | r2750 local |
   | d_clover_outer_1_-1 | (1224, 140) | 3.1 | r2699 local |
   | d_clover_loop_1_1 | (1083, -7) | 3.2 | r2694 local |

   Fix upstream: either remove or cut these local streets inside the interchange, or raise the ramps to at least 5.5 m where they cross.
2. **Building tiles are missing** for x > 1207, z < 443 (see section 1).
3. **Soho side issue found while cutting:** the game's `b22.glb` is still the uncut original from Dec 18. The **Soho** footprint
   removes 594 buildings from it, so Soho buildings may still stand on Soho roads in the game now.
   The Docklands footprint removes nothing from b22.
   A cut tile (midtown + soho + docklands footprints) is ready at `/home/claude/roadgen/work/b22chk/b22.glb`. It is optional; you decide.
4. Neighbour seams with brooklyn, montmartre and marina cannot be checked yet because those districts are not built. The seam rule
   (global geometry, clipped by region) is the same as Midtown/Soho.
5. The "missing" pieces that the centreline-in-footprint check found are all region-edge points, dead-end tips, or the inside
   of sharp kinks that the 4 m kerb fillet rounds off (e.g. r2742). None of them is a real gap.

## 5. Visual check (previews/docklands_*.png)
Views: aerial, aerial_north, factory, factory_street, roundabout, bridge, expressway, street_nw, street_mid, street_south and street_west.
They were rendered with the cut b02/b12 tiles and no culling.
- **Driving side:** the street views are taken from the driver's seat. The double yellow line is on the driver's left, with
  parking bays and edge lines on the right. The lane arrows are on the incoming lanes and the stop lines are on the right half.
  The roundabout ring runs anticlockwise with the give-way lines at the entries. This is correct for right-hand traffic.
- Every road keeps its class width: boulevards are wide with medians, and nothing was narrowed.
- No floating building remnants or columns in the road were visible.
- In `street_mid` there is a dark slab on the horizon. It is the side wall of the terrain tile edge at x 561, because the preview
  loads only the 02/12 tiles. It is a preview artifact, not road or building geometry.
- Blender segfaulted once after 8 views. The last 3 views were rendered in a second run.

## 6. Files to copy into the game
| from | to (as for Midtown/Soho) |
|---|---|
| /home/claude/roadgen/out/docklands_roads.glb | world/tokyo/roads/docklands_roads.glb (instance at 0,0,0) |
| /home/claude/roadgen/out/docklands_roads_col.glb | world/tokyo/roads/docklands_roads_col.glb |
| /home/claude/roadgen/out/docklands_props.json | world/tokyo/roads/docklands_props.json |
| /home/claude/roadgen/out/docklands_props_game.json | world/tokyo/roads/docklands_props_game.json |
| /home/claude/roadint/out/b02.glb | world/tokyo/b02.glb (cut with the midtown+soho+docklands footprints: 872 buildings removed) |
| /home/claude/roadint/out/b12.glb | world/tokyo/b12.glb (cumulative: 1078 buildings removed; it replaces the midtown+soho cut) |
| (optional, Soho fix) /home/claude/roadgen/work/b22chk/b22.glb | world/tokyo/b22.glb |

`work/docklands_footprint.wkb` is the footprint (input for cut_glb). `roadint/out/report_glb.json` was rewritten with the
counts for all tiles.

## 7. Round 2 (owner: option A): results

### 7.1 Raising the cloverleaf ramps: NOT DONE, because it cannot be built as specified
I checked every crossing between a `d_clover_*` ramp and a ground street. There are 23 crossings.
The ramp's ground end is fixed where the map has it. To get 5.5 m clearance under a 1.4 m deck, the deck top must be about
7.0 m above the street.

| ramp | street | distance from the crossing to the ramp's ground end | grade needed | extra ramp length needed at 6 % |
|---|---|---|---|---|
| d_clover_outer_1_1 | r2757 local | 12 m | 59 % | +105 m |
| d_clover_loop_1_1 | r2734 local | 19 m | 37 % | +98 m |
| d_clover_loop_-1_-1 | r2515 street | 22 m | 32 % | +95 m |
| d_clover_loop_1_-1 | r2699 local | 39 m | 18 % | +78 m |
| d_clover_outer_1_1 | r2695 local | 40 m | 17 % | +76 m |
| d_clover_loop_-1_-1 | r2750 local | 44 m | 16 % | +73 m |
| d_clover_loop_-1_1 | r2742 local | 48 m | 15 % | +69 m |
| d_clover_outer_-1_-1 | r2750 local | 54 m | 13 % | +63 m |
| d_clover_outer_-1_1 | r2742 local | 59 m | 12 % | +57 m |
| d_clover_loop_1_1 | r2694 local | 65 m | 11 % | +52 m |
| d_clover_outer_1_-1 | r2699 local | 73 m | 9.5 % | +43 m |
| d_clover_loop_-1_1 | r2742 local (2nd crossing) | 81 m | 8.7 % | +36 m |
| d_clover_outer_1_1 | r2759 local | 89 m | 7.9 % | +28 m |
| d_clover_loop_1_-1 | r2535 street | 99 m | 7.1 % | +17 m |
| d_clover_loop_1_1 | r2735 local | 106 m | 6.6 % | +11 m |
| d_clover_outer_1_-1 | r1364 local | 109 m | 6.4 % | +7 m |

The 7 other crossings already meet the target at 6 % or less.

**All 8 ramps have at least one crossing that needs 6.4–59 % grade.** Today every ramp is a straight 9 m → 0 m slope over
179–207 m (about 5 %). A ramp at 6 % cannot reach 7 m within 12–65 m of its ground end. So "raise the ramps, keep the streets,
keep the ramp ground ends, max ~6 %" is geometrically impossible. I did not change any ramp, because a partial raise would still
leave streets blocked. The heights in roads.json are unchanged.

The previews show the conflict:
- `docklands_clover_aerial.png`
- `docklands_clover_r2734.png`: the concrete ramp wall stands across the street.
- `docklands_clover_r2515.png`: a barrier wall across the street.
- `docklands_clover_r2742.png`: the deck hangs at head height over the street.
- `docklands_clover_r2699.png`

**The owner needs to choose another option.** Each one changes the map:
- (B) Make the ramps longer: move the ground ends 50–105 m further, as in the table.
- (C) Close or cut the local streets inside the interchange, at the 10 worst crossings.
- (D) Street underpasses: lower the streets by about 4–6 m. At the 8 % street cap that needs 50–75 m of approach on each side,
  which runs into nearby junctions.
- (E) A mix: raise the 7 crossings that need under about 8 % by lengthening the ramps a little, and use C for the rest.

I can build whichever one is chosen.

### 7.2 The 62 % grade steps and the 16.7 m lift: traced, partly fixed, mostly NOT fixed
- **The 16.7 m lift is at (1202, -36), inside the cloverleaf. It is caused by the terrain.** g12 has a ridge about 10 m wide and
  17–19 m high there (terrain 23.5 m against 4–6.5 m around it). It runs diagonally from about (1190,-48) to (1212,-24) and looks
  like a structure that was baked into the terrain mesh. The lift peak is on unpaved nodes; the highest asphalt float in the
  district is 6.3 m, at the canal bridge (1434, 872). The terrain should be flattened there: that is a terrain job, not a road
  job. You can see the ridge as a dark mound in the middle of `docklands_clover_aerial.png`.
- **The steep steps are real steps in the asphalt mesh, up to 0.6–0.9 m per 2 m.** They are in the port blocks
  (x 1270–1390, z 460–730) and at x 1045–1060, z 1170–1200. There are two causes:
  1. The owner rule makes each junction one flat level at the highest real terrain in its zone. Fourteen junction zones in
     Docklands straddle 1–4.7 m terrain steps at the quays and raised plates (j568 +4.7 m, j340 +4.0, j634 +3.5, j555 +3.5,
     j556/j569 +2.7, j588 +2.2, j924 +1.8, …), so they become raised plates.
  2. A blending bug: a raised junction level also pulled up roads that do not touch that junction, up to about 75 m away.
     The fix is new CFG `blend_touching_only=True`, now ON for Docklands. Before → after: major roads 8.17 → 7.01 % of steps over
     the cap; streets 2.53 → 1.69 %; max street step 88 → 61 %; over 1 m float 12.3 → 11.5 %.
- What remains are the edges of the raised plates, where the 2 m height grid mixes a flat zone with neighbouring profiles.
  I tried two more things and neither solved it:
  - a stronger end-continuity blend (CFG `blend_own_ends`, left OFF): it made the steps worse;
  - tilted junction planes (`junction_max_slope=0.04`, an existing option): max 49 % and float over 1 m down to 7.3 %, but this
    breaks the owner's "one flat level per junction" rule. I did not apply it.
- The clean fix is in the terrain: lower the raised plates and quay steps under the footprint, or relax the flat-junction rule.
  **This needs a decision.** verify_heights still passes (0.000 % below terrain).

### 7.3 Soho re-run with the pier rule (into out/ only)
- Script settings for Soho were identical to before, except the pier rule. `blend_touching_only` was set to False for the Soho run
  only, through a temporary copy of the script, so Soho heights are unchanged (mean float 0.307, p99 3.495, as before).
- **Piers on the Soho asphalt: 19 → 0.** 172 piers remain and 16 were left out (`pillars_dropped`).
  Triangles went from 164,758 to 164,438.
- The footprint is byte-identical to before, so the existing b01/b11/b21 cuts are still valid.
- verify_heights soho: 0.000 % below terrain.
- seam_check soho midtown:
  - asphalt 80/80 matched, dy 0
  - kerb 32/32, dy 1 mm
  - sidewalk 63 matched, with one unpaired vertex on each side, a 1-vertex T-junction
  - no duplicate props
- seam_check docklands soho: OK (a single point).
- The old Soho outputs are backed up in `work/soho_prev/`.
- **b22 cut for Soho:** `work/b22chk/b22.glb` removes 594 buildings. It was made from the game's b22 with the
  midtown+soho+docklands footprints, and it is still valid because the Soho footprint is unchanged.

### 7.4 Code changes in round 2 (roadgen.py)
- CFG `blend_touching_only` (True), described in 7.2.
- CFG `blend_own_ends` (False, experimental).
- Debug output, only written when env `RG_DEBUG_PROF=1`: `work/hdebug_last.npz` and `work/prof_last.pkl`.
- New stats keys: `height_2d_lift_max_at` and `steep_steps_debug`, the 60 worst steps with their road and position.
- render_previews.py: new views `clover_aerial` and `clover_r2734`, `clover_r2515`, `clover_r2742`, `clover_r2699`
  (street level under each crossing).

## 8. Files to copy into the game (final, round 2)
| from | to |
|---|---|
| /home/claude/roadgen/out/docklands_roads.glb | world/tokyo/roads/docklands_roads.glb (at 0,0,0) |
| /home/claude/roadgen/out/docklands_roads_col.glb | world/tokyo/roads/docklands_roads_col.glb |
| /home/claude/roadgen/out/docklands_props.json | world/tokyo/roads/docklands_props.json |
| /home/claude/roadgen/out/docklands_props_game.json | world/tokyo/roads/docklands_props_game.json |
| /home/claude/roadint/out/b02.glb | world/tokyo/b02.glb |
| /home/claude/roadint/out/b12.glb | world/tokyo/b12.glb |
| /home/claude/roadgen/out/soho_roads.glb | world/tokyo/roads/soho_roads.glb (pier fix) |
| /home/claude/roadgen/out/soho_roads_col.glb | world/tokyo/roads/soho_roads_col.glb |
| /home/claude/roadgen/out/soho_props.json | world/tokyo/roads/soho_props.json |
| /home/claude/roadgen/out/soho_props_game.json | world/tokyo/roads/soho_props_game.json |
| /home/claude/roadgen/work/b22chk/b22.glb | world/tokyo/b22.glb (Soho building cut) |

The Docklands roads contain the cloverleaf conflict (7.1) and the raised junction plates (7.2). You may want to hold Docklands
until the owner decides. The Soho files and b22 can go in independently.

## 9. Round 3 (owner: option C, the mix): FINAL

### 9.1 Cloverleaf: ramps lengthened and re-profiled, minimum closures
- `work/plan_clover.py` writes **`out/docklands_plan_changes.json`**, the plan-change file for the map baker. Its key
  `summary_for_map_baker` explains how to apply it. roadgen.py `load_roads()` applies the same file, so the 3D and the map stay
  identical.
- **Vertical profile of each ramp:**
  - It starts at the expressway deck height where it leaves `d_riverside` (within 15 m). Otherwise it starts at the generator's
    deck rule.
  - It descends at **at most 6.0 %**, with **24 m parabolic vertical curves** at the top and bottom.
  - It ends at the street surface.
  - The built decks were measured: the max grade is 0.060 on all 8 ramps.
- **Extensions:** a ramp is lengthened at its ground end, with a tangent start and a radius of at least 45 m, only if that saves a
  street. The extended end must land on a street. Extensions longer than 60 m are used only to save a non-local street.

| ramp | extension | new length | ground end now on |
|---|---|---|---|
| d_clover_loop_1_1 | +60 m | 239 m | r2741 |
| d_clover_loop_1_-1 | 0 | 179 m | j559 (r2537/r1364/r2849/r2538) |
| d_clover_loop_-1_1 | +55 m | 234 m | r2751_a (turning head end) |
| d_clover_loop_-1_-1 | +120 m | 299 m | r2798 |
| d_clover_outer_1_1 | 0 | 181 m | r2929 |
| d_clover_outer_1_-1 | +15 m | 222 m | r2428 |
| d_clover_outer_-1_1 | +10 m | 217 m | r2438 |
| d_clover_outer_-1_-1 | 0 | 181 m | r2799 |

Six of the original ramp ends stopped in the middle of a block with no street. Now every ramp lands on a street.

- **Closures: 10 streets, 8 local and 2 `street` class.** Each closure cuts the street around the crossing. Turning heads
  (8 m radius, with kerb and sidewalk) are placed 2 m clear of the deck edge. A leftover piece shorter than 22 m is removed,
  so there are no orphan stubs. No junction is left with a single road.

  | closed | class | length | removed | kept as |
  |---|---|---|---|---|
  | r2694 | local | 58 | 58 (whole) | – |
  | r2734 | local | 47 | 17 | r2734_a |
  | r2699 | local | 72 | 72 (whole) | – |
  | r2742 | local | 196 | 108 | r2742_a |
  | r2751 | local | 139 | 27 | r2751_a, r2751_b |
  | r2695 | local | 48 | 20 | r2695_a |
  | r2759 | local | 39 | 16 | r2759_a |
  | r2750 | local | 190 | 27 | r2750_a, r2750_b |
  | **r2535** | **street** | 65 | 32 | r2535_a |
  | **r2515** | **street** | 50 | 50 (whole) | – |

  **Two exceptions to "close only local streets":**
  - r2535 sits 99 m from the fixed ground end of loop_1_-1. That ramp ends at junction j559, and extending it would run over
    that junction at low height. It would need about 7.5–8 %, or 33 cm less clearance.
  - r2515 lies on a raised junction plate (street surface 8.2 m). Two ramps cross it 22 m and 52 m from their ground ends.
    It would need roughly 8–12 %.
  - Keeping either one would break the 6 % rule or the 5.5 m clearance. They are flagged `exception_not_local` in the file.
- **Clearance measured on the built mesh** (`work/check_clover.py`: slab bottom minus street asphalt): every kept crossing is
  ≥ 5.5 m. Minimum **5.63 m** (outer_1_-1 over r1364); then 5.88, 5.96, 6.03, 6.93, 7.65 and 7.96 m.
- **Buildings under the ramp decks:** `work/docklands_ramps_footprint.wkb` (ramp bands ±4.5 m) is cut too. b12 now has 1245
  buildings removed (was 1078). No deck passes through a building (`docklands_x10_r2694.png`, `clover_top`).

### 9.2 Terrain: corrected tiles in out/terrain/ (game files untouched)
- **`out/terrain/g12.glb`:**
  - The ridge at (1172..1210, -66..-28) is flattened: 452 vertices, lowered up to 19.5 m, now at the surrounding quay/canal-edge
    level.
  - Quay smoothing under j566, j588, j634, j635, j757, j924, j925, j982 and j983.
  - 965 vertices changed in total.
- **`out/terrain/g02.glb`:** quay smoothing under j556, j568, j569, j588 and j634. 1533 vertices changed, lowered up to 5.1 m.
- Only vertex heights changed (normals of edited vertices point up). Topology, UVs and materials are the same.
  Source: `work/fix_terrain.py`; quay list: `work/quay_smooth.json`.
- **Quay smoothing method:** lower only. Inside each quay junction's paved corridor (footprint ∩ a disc around the junction,
  + 8 m) the terrain is capped at a cone: the junction's lower-side level (30th percentile in the zone), rising at 6 %
  outwards. j555 was left out because its low side is canal water.
- **The roads now need these terrain tiles.** verify_heights passes against them. With the old g02/g12 some asphalt would be
  below the ground. Copy them together with the roads.
- **The 3 % junction tilt was not used.** The smoothing gave the main gain, and a 3 % tilt would not fix the case that remains
  (below), so `work/quay_tilt.json` was not created. The code supports it (CFG `junction_tilt`).

### 9.3 Height results (Docklands)
| | round 1 | round 3 |
|---|---|---|
| 2 m steps over the grade cap, avenue/boulevard | 8.17 % | **6.18 %** |
| 2 m steps over the grade cap, streets | 2.53 % | **1.24 %** |
| max step, streets | 88 % | **24.5 %** |
| asphalt float over 1 m | 12.3 % | **7.4 %** |
| 2D lift max | 16.7 m (ridge) | **4.45 m** |
| below the real terrain (verify_heights) | 0.000 % | **0.000 %** (826k samples) |

- **Still open:** the worst major-road steps (max 61 %) are all at junction **j627 (1060, 1192)**, the four avenues
  r1513/r1473/r1470/r1512 at the canal on the Marina edge. j627's zone lies over the canal water (terrain 4.1 m), so it
  becomes a flat plate at water level while its arms run at 6–8 m. I added a rule that carries such a pit junction at its arms'
  level (CFG `pit_junctions`), but it does not trigger: at level time the arms' own end profiles are also at water level.
  This needs either a bridge flag on those roads in roads.json or a terrain fill under j627. Decision needed. Everything else in
  the port is now within about 25 %.
- Other generator changes in round 3:
  - absolute ramp profiles (`y_abs`, interpolated by projection on the plan line)
  - turning heads
  - terrain override (`out/terrain` first; cache names carry a terrain tag)
  - `junction_tilt`, `pit_junctions`
  - debug dumps only with `RG_DEBUG_PROF=1`
  - Backup of the round-2 script: `work/roadgen_before_round3.py`.
  - The round-2 Soho outputs in out/ were built before these changes and are still valid. To reproduce Soho with this script,
    use `blend_touching_only=False` and `pit_junctions=False`.

### 9.4 Checks
- verify_heights docklands: **0.000 % below** (worst 2.6 cm above).
- seam_check docklands soho: OK (a single point, dy 0, no duplicate props). Brooklyn, Montmartre and Marina are not built yet.
- Piers on the asphalt: **0** (293 piers, 15 left out).
- Triangles: **260,106** (asphalt 60.0k, sidewalk 61.2k, kerb 54.4k, grass 3.6k, concrete 40.0k, white 37.9k, yellow 2.9k).
  Collision: 93,405.
- Props: 136 traffic lights (54 masts), 623 street lights, 211 crossings, 66 stop signs, 212 give-way signs.
- **Previews, all checked by me:**
  - `previews/docklands_clover_aerial.png`, `docklands_clover_top.png`: all loops clear, turning heads visible.
  - `docklands_x01..x10_*.png`: one per former low crossing.
    - Street-level views x01 (r2734), x03 (r2695), x05 (r2750), x06/x07 (r2742) and x08 (r2750) show turning heads with the deck
      high above.
    - Oblique views x02 (r2515), x04/x09 (r2699) and x10 (r2694) are for the fully closed streets.
  - No deck through a building, no column on the asphalt, right-hand markings.
  - The dark jagged strip in x02/x08 is the old canal edge in the terrain, not road geometry.

## 10. FINAL files to copy into the game
| from | to |
|---|---|
| /home/claude/roadgen/out/docklands_roads.glb | world/tokyo/roads/docklands_roads.glb (at 0,0,0) |
| /home/claude/roadgen/out/docklands_roads_col.glb | world/tokyo/roads/docklands_roads_col.glb |
| /home/claude/roadgen/out/docklands_props.json | world/tokyo/roads/docklands_props.json |
| /home/claude/roadgen/out/docklands_props_game.json | world/tokyo/roads/docklands_props_game.json |
| /home/claude/roadgen/out/terrain/g12.glb | world/tokyo/g12.glb (**required**: ridge flattened + quay smoothing) |
| /home/claude/roadgen/out/terrain/g02.glb | world/tokyo/g02.glb (**required**: quay smoothing) |
| /home/claude/roadint/out/b02.glb | world/tokyo/b02.glb |
| /home/claude/roadint/out/b12.glb | world/tokyo/b12.glb (now also cut under the ramp decks) |
| /home/claude/roadgen/out/soho_roads.glb, soho_roads_col.glb, soho_props.json, soho_props_game.json | world/tokyo/roads/ (round 2, pier fix) |
| /home/claude/roadgen/work/b22chk/b22.glb | world/tokyo/b22.glb (Soho building cut) |

- **For the map baker (map2):** `/home/claude/roadgen/out/docklands_plan_changes.json`
  - closed roads, replacement pieces and turning heads
  - moved ramp ends with new `pts`
  - `summary_for_map_baker`
- If the game builds terrain collision from the g tiles, it must use the new g02/g12 as well.

## 11. Round 4 (owner: real bridge at j627, no arrows in dead ends): FINAL

### 11.1 The canal bridge at j627
- **Data:** the key `bridges` in **`out/docklands_plan_changes.json`**, written by `work/plan_bridge.py` (run it after
  `plan_clover.py`, which rewrites the file). It holds:
  - bridge roads r1471 and r1472, and approach roads r1470, r1473, r1512 and r1513;
  - junction levels j627 = 7.20 and j555 = 8.45;
  - the axis (216 m, from 45 m west of j627 to j555) and the deck-top profile every 2 m;
  - the abutments, the 5 piers and the navigation span.

  `summary_for_map_baker.bridges` tells the map where to draw it. roadgen.py reads the same data.
- **Profile (deck top = asphalt top):**
  - 7.20 m (the avenue level of the west quay), flat through j627;
  - +4 % up to a 9.4 m crest over the navigation span, with 30 m vertical curves;
  - down to 8.45 m at j555;
  - max grade **4.0 %**. No dip to the water (water level 4.1 m).
- **Structure (RG_Concrete; it is also in the collision mesh):**
  - 1.3 m deck slab under the whole paved area between the abutments (4874 m²), with fascia faces;
  - 1.1 m parapets on the footway edges;
  - **5 wall piers** in the water with pointed cutwaters and pier caps, perpendicular to the axis, at 10, 40, 70, 125 and
    145 m from j627. Spans are 23–55 m;
  - the **navigation span** (80–115 m, 55 m between piers) is kept free, with about 3.8 m clear under the slab;
  - abutment walls on both quays (s = -20 and 163 m).
- The sidewalk and asphalt skirts are switched off over the bridge, so there is no "dam" wall down to the canal bed.
- **Result:** the major-road grade steps fell from a max of 61 % to **29.6 %**. Steps over the cap: 6.18 → **4.70 %**.
  The remaining worst steps are on r1512 west of x 1022. That stretch is in the Marina tile (context only), on a raised
  terrain object.
- **Previews:**
  - `docklands_bridge_east.png`: street level eastbound from the west quay;
  - `docklands_bridge_west.png`: street level westbound from j555;
  - `docklands_bridge_side.png`: side view from the west quay; piers and fascia are visible;
  - `docklands_bridge_water.png`, `docklands_bridge_under.png`: from the water / under the deck;
  - `docklands_bridge_aerial.png`.

  Checked:
  - the deck is at avenue level;
  - parapets are on the footway edges;
  - the piers stand in the water, clear of the navigation span;
  - right-hand markings.

  Known cosmetic issues:
  - the junction cluster j627 + r1470/r1473 still shows the old crossing lane lines inside the junction (known limitation);
  - the side views are low-contrast, because the water is flat grey terrain in the previews.

### 11.2 Lane arrows only where there is a lane choice
- In `lane_arrows`, no arrow is painted when:
  - the arm road is a dead-end stub shorter than 60 m, or
  - the arrow lies within 12 m of a turning head.
- Arrows: 227 → 213.
- `docklands_x03_r2695.png` (the arrow that was in the turning head) and x01/x06/x08 were re-rendered: no arrows in turning
  heads.

### 11.3 Checks after round 4
- verify_heights docklands: **0.000 % below** the real (corrected) terrain.
- seam_check docklands soho: OK (dy 0, no duplicate props).
- Cloverleaf clearance unchanged: min **5.63 m**.
- **0 piers on the asphalt** (293 expressway piers, 15 left out), plus 5 bridge piers.
- Triangles **261,755** (concrete 41.8k); collision 95,257.
- Code backup before round 4: `work/roadgen_before_round4.py`.
- **Order to regenerate:**
  1. `work/plan_clover.py`
  2. `work/plan_bridge.py`
  3. `work/fix_terrain.py`
  4. `roadgen.py --district docklands`
  5. `work/props_game_local.py docklands`
  6. cut_glb 02 12

## 12. FINAL files to copy into the game (supersedes section 10)
| from | to |
|---|---|
| /home/claude/roadgen/out/docklands_roads.glb | world/tokyo/roads/docklands_roads.glb (at 0,0,0) |
| /home/claude/roadgen/out/docklands_roads_col.glb | world/tokyo/roads/docklands_roads_col.glb |
| /home/claude/roadgen/out/docklands_props.json | world/tokyo/roads/docklands_props.json |
| /home/claude/roadgen/out/docklands_props_game.json | world/tokyo/roads/docklands_props_game.json |
| /home/claude/roadgen/out/terrain/g12.glb | world/tokyo/g12.glb (**required**) |
| /home/claude/roadgen/out/terrain/g02.glb | world/tokyo/g02.glb (**required**) |
| /home/claude/roadint/out/b02.glb | world/tokyo/b02.glb |
| /home/claude/roadint/out/b12.glb | world/tokyo/b12.glb |
| /home/claude/roadgen/out/soho_roads.glb, soho_roads_col.glb, soho_props.json, soho_props_game.json | world/tokyo/roads/ (round 2) |
| /home/claude/roadgen/work/b22chk/b22.glb | world/tokyo/b22.glb |

- **Map baker:** `/home/claude/roadgen/out/docklands_plan_changes.json`. It contains the closures, the replacement pieces,
  the turning heads, the moved ramp ends, the ramp profiles and the j627 bridge (`bridges`, `summary_for_map_baker`).
- b02/b12 did not change in round 4: the footprint is the same, because the bridge changes only heights.
