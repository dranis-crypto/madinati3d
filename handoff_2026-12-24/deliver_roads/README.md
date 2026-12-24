# roadgen: procedural road generator for Madinati3D

Turns the planned road network (`/home/claude/agents/design/roads.json`) into 3D road
geometry for the game: asphalt, kerbs, sidewalks, lane markings, junctions, roundabouts
and elevated expressway decks. It works for one district or any bounding box. It also
writes a JSON file of prop positions for the game to place.

## Run

```bash
cd /home/claude/roadgen
nice -n 10 python3 roadgen.py --district midtown              # ~20 s
nice -n 10 python3 roadgen.py --bbox -200 -600 200 -300 --name test
nice -n 10 python3 render_previews.py midtown                 # previews/midtown_*.png
nice -n 10 python3 render_previews.py midtown roundabout      # one view only
nice -n 10 python3 verify_heights.py midtown                  # asphalt vs the REAL terrain triangles
```

Options: `--name`, `--out DIR`, `--drive-side right|left` (default right: the owner decided
traffic drives on the right), `--no-collision`, `--no-width-fit` (keep the roads.json widths),
`--legacy-heights` (old 2D height field, for comparison only).
Midtown takes about 35 s once the caches in `work/` exist (first run: + about 15 s of ray casts).
District ids come from `agents/design/tools/districts.py` (midtown, soho, mayfair, ...).

Requirements: python3 with Blender's `bpy` module (5.x), `shapely>=2.1` (installed with
`pip install shapely`), numpy, scipy and Pillow. The Godot engine is never run.

## Inputs

| input | use |
|---|---|
| `agents/design/roads.json` | roads (cls, width, lanes, oneway, sidewalk, parking, pts, from/to, internal), junctions (control, crossings, roundabout_radius) |
| `agents/design/tools/districts.py` | district polygons (read only, executed in a private namespace) |
| `godot/game/world/tokyo/g??.glb` | terrain. Heights are ray-cast on a 2 m grid (`work/terrain_*.npz`); under the paved area also the max of 4 x 4 ray casts per 2 m cell (`work/terrain_cellmax_*.npz`) |
| `godot/game/world/tokyo/b??.glb` | kept PLATEAU buildings (read only), rasterised at 0.5 m for the width fitting (`work/bldg_*.npz`, rebuilt when a tile changes) |
| textures | `hosp/asphalt.jpg`, `tex/pavement_albedo.png`, `tex/kerb_albedo.png`, `hosp/grass.jpg`, `tex/plateau/Concrete034_Color.jpg` (all ambientCG / project, CC0). The line paint textures are made by the script (own work, CC0). |

## Outputs (`out/`)

| file | content |
|---|---|
| `<name>_roads.glb` | one mesh per material, under the root node `roads_<name>`. The textures are embedded as JPEG (<= 1024 px). |
| `<name>_roads_col.glb` | simplified collision mesh: asphalt + sidewalks on a 10 m grid, plus the deck geometry. It has no materials. |
| `<name>_props.json` | `traffic_lights`, `stop_signs`, `give_way_signs`, `street_lights`, `crossings`, `roundabout_monuments`, `pillars`, plus `stats`, `drive_side`, `reversed_oneways` and `widened_roads` (see below) |
| `work/<name>_plan.png` | 2D debug plan (asphalt, sidewalks, medians, junction zones, markings, props) |
| `work/<name>_footprint.wkb` | FINAL road footprint (asphalt + sidewalks + kerbs + medians + islands, clipped to the region, simplified 0.5 m). Use it to delete the buildings standing on the roads; the previews use it the same way |
| `work/<name>_asphalt_samples.npy` | dense asphalt-top samples, input of `verify_heights.py` |

Midtown result (second pass): **97,510 triangles** (asphalt 23.4k, sidewalk 23.6k, kerb 23.6k,
grass 3.4k, concrete 4.7k, white lines 17.8k, yellow lines 1.0k). The glb is 5.3 MB. The collision
mesh has 23.9k triangles. File names, node names (`roads_midtown`, `RG_midtown_*`) and material
names are unchanged, so the new glb can replace the old one.

## Coordinates

* All the generator maths is in **Godot world metres**: x east, y up, z south.
  `roads.json` pts are `[x, z]` (or `[x, z, h]` for decks, where h is the height above the terrain).
* Blender is Z-up, so Blender (x, y, z) = Godot (x, -z, y). This mapping is a rotation
  (det +1), so triangle winding is kept. The glTF exporter converts back to Y-up.
* **The glb is already in world space: instance it at position (0, 0, 0)** with no rotation or scale.
* Props JSON: `pos = [x, y, z]` in Godot world space; y is the top of the sidewalk or road.
  `heading_deg = atan2(dx, dz)` of the arm direction pointing *away* from the junction
  (yaw about +y). A traffic light faces the traffic coming towards the junction.
  `no_stop_line: true` marks a light/sign on an arm too short for paint (the next junction zone
  starts there).

## Right-hand traffic (important for traffic AI / navigation)

The owner decided that traffic drives on the RIGHT. The OSM dual carriageways come from Tokyo
(left-hand), so in each pair the carriageway on the right of the travel direction was going the
wrong way. **roads.json is not changed**: the generator reverses every one-way carriageway whose
partner is on its right (the partner must be on the left). The list of those road ids is in
`midtown_props.json -> reversed_oneways` (103 in Midtown, 187 in the 140 m context).
**Any game system that reads `oneway` and the `pts` order from roads.json (traffic AI,
navigation, minimap arrows) must reverse these roads too**, or roads.json should be fixed
upstream with the same rule. Unpaired one-way side streets (1 lane) are not touched; the
check found no new head-to-head one-way conflicts.
Everything else follows the right-hand rule: stop and give-way lines on the right half of
two-way arms, signals and signs on the driver's right kerb, roundabout entries on the right
(anticlockwise ring), lane arrows on the incoming lanes.

## Loading it in the game (for the gameplay / engine programmer)

```gdscript
var n := load_model("res://world/tokyo/roads/midtown_roads.glb"); add_child(n)   # position (0,0,0)
for mi in n.find_children("*", "MeshInstance3D", true, false):
    mi.visibility_range_end = 1600.0
# collision: midtown_roads_col.glb -> mesh.create_trimesh_shape() as for the g tiles
```

Materials (the glb carries a base-colour texture; override them by name if you want PBR maps):

| material | texture tile | suggestion in Godot |
|---|---|---|
| RG_Asphalt | 4 m (UV = world m / 4) | roughness 0.88, could use `tex/asphalt_normal.png` |
| RG_Sidewalk | 2 m | `tex/pavement_*` normal + rough |
| RG_Kerb | 1 m | `tex/kerb_*` |
| RG_Grass | 3 m | roughness 0.95 |
| RG_Concrete | 4 m | double sided (decks, barriers, pillars) |
| RG_LineWhite / RG_LineYellow | 1 m | opaque, roughness 0.6. They sit 2.5 cm above the asphalt. If the far distance flickers on phones, set `render_priority = 1` or raise `CFG['line_lift']` |

UVs are planar in world metres, so they line up across tiles and districts.

## How it works (`roadgen.py`)

1. **Selection.** Roads within 140 m of the region are kept for context. Tunnels and tracks are skipped.
   Expressway or ramp pieces with h > 0.6 become decks.
2. **Dual carriageways.** The OSM data has two parallel one-way ways 7–18 m apart. For each
   sample point the script finds the anti-parallel partner. It then sets the outer half-width
   to the per-carriageway width (boulevard 11.5, avenue 9.5, street 6.25) and the inner
   half-width to either that width (if a median of at least 1.2 m fits) or to the midline
   (the two carriageways meet at a double yellow line).
   Unpaired one-ways get lanes x 3.4 m + parking.
3. **Roundabouts.** The internal links are dropped, the arms are cut at the ring, and the
   script adds an annular ring (radius 26 m, 9.5 m wide), an island (kerb + grass), splitter
   islands between each entry/exit pair (or a teardrop on two-way arms), give-way lines,
   a dashed ring lane line and zebras beyond the splitters.
4. **Surfaces.** Asphalt is the union of all carriageway polygons. A closing operation with
   radius 4 m gives kerb returns at the corners, and a small opening removes spikes, so
   junctions are one merged surface with no overlapping quads. Medians and islands are cut
   out. Sidewalks are a band around the asphalt; kerbs are a 0.22 m strip on that band's
   inner edge. Everything is clipped to the region and the hospital box.
5. **Junction zones.** For each arm, the script finds where the arm's cross-section stops
   touching the other arms. The zone is the asphalt inside these cut lines. Lane lines stop
   at the zone. Zebras, stop lines, give-way lines and props are placed relative to each
   cut line:
   * **signals:** zebra + stop line + traffic light
   * **stop_minor:** stop line on the lower-class arms
   * **give_way:** dashed line on the lower-class arms
6. **Markings.** Each marking is a separate thin mesh:
   * two-way avenue/boulevard: double solid yellow centre line
   * street/local: dashed white centre line
   * dashed lane dividers
   * parking edge lines, or edge lines where there is no parking
   * double-yellow halves or median edge lines on dual carriageways
7. **Heights** (`RoadGen.heights`). Per road, the terrain is sampled across the carriageway at
   every centreline sample (11 points). A cross-fall plane (least squares, smoothed, max
   +-2.5 %) is taken out; the median of the rest is smoothed along the road (gaussian 12 m),
   grade-limited by raising only (8 % streets/locals, 6 % avenues/boulevards), then lifted with
   a smooth envelope where the highest terrain in the cross-section would come through.
   Each junction gets ONE flat level = highest real terrain in its zone + clearance; every road
   within reach of the zone (arms and roads passing it) blends into that level over 10 m, or
   longer if needed to stay within the grade cap. Junctions without a zone use the mean of
   their arm ends. The profiles then fill the 2 m height grid (weights by distance outside each
   carriageway; junction zones forced flat). A final smooth 2D lift raises any paved grid node
   still below `max(real terrain in the 4 cells around it) + 3 cm` (junction zones are lifted as
   one piece, so they stay flat). This makes the asphalt clear the real terrain triangles
   everywhere (checked by `verify_heights.py`). Asphalt is `road_lift` (6 cm) above that field,
   kerbs and sidewalks 15 cm higher; the outer edge of each sidewalk gets a skirt down below the
   terrain. Surfaces are cut into a grid (asphalt 6 m, sidewalks 10 m) so they follow the field.
   Decks keep the old smoothed 2D field.
8. **Decks.** Deck height = the ground under the deck, heavily smoothed (it ignores the river
   and pits), + h from the data. Each deck has an asphalt top with edge lines and a dashed
   divider, a 1.4 m slab, 1.05 m barriers, and pillars with pier caps every 25 m. A pillar is
   shifted by up to ±12 m to keep it off the carriageways; `on_carriageway` in the JSON flags
   any that could not be moved. Ramps use the same code with the h profile from the data;
   the grade is reported in the stats.
9. **Width fitting** (`RoadGen.width_fit`, after the pairing). Along each road, perpendicular
   rays (0.25 m steps, up to 45 m) find the first kept building on each side. A ray that crosses
   another road first gives no information on that side (side streets, junctions). The cross
   section (asphalt half-width and sidewalk scaled by the same factor k, so the class
   proportions stay) is widened to end 0.25 m before the buildings (corridor - 0.5 m). Two-way
   and unpaired roads widen symmetrically (limited by the nearer side); a paired carriageway
   widens on its outer side only. k is never below 1 (no road gets narrower), never above the
   measured limit at any sample, not above the road's 20th-percentile limit (so isolated gaps
   do not make bulges), for unpaired roads not above roads.json `gap_p20` - 0.5 m, and the
   asphalt is capped at the boulevard class width (30 m; 15 m per paired carriageway).
   Hand-designed roads (`source: design`, the hospital streets) and bridges are not changed.
   The list is in `midtown_props.json -> widened_roads` (mean / max added asphalt and total width).
10. **Zebras, ramps, arrows, bays.**
   * All carriageways that leave a junction in the same direction (dual roads, clusters) share
     ONE straight crossing line: common direction, common distance from the junction. The same
     on the roundabout (the two carriageways of an arm).
   * A link between two signal junctions too short for two crossings gets one zebra in the
     middle, perpendicular to the link chord (owned by one junction); links under 4.6 m get none.
     Other zebras use the chord direction over +-4 m, not the local tangent.
   * Medians and splitter islands are cut through at every zebra (pedestrian refuge at road level).
   * Kerb ramps: at both ends of every zebra the kerb and sidewalk top are lowered to the
     asphalt level over the zebra width (4 m), with a 1.0 m side flare and a 1.8 m ramp into
     the sidewalk (0.15 / 1.8 = 8.3 %). The ramp zones are tessellated at 1.25 m (sidewalk)
     and 0.75 m (kerb).
   * Lane arrows on every incoming lane of signal-junction arms, tip 3 m before the stop line,
     5 m long. Movements come from the other arms (no exit into an incoming one-way, no
     U-turn); the leftmost lane turns left, the kerb lane goes straight/right, a single lane gets
     a combined arrow.
   * Parking bays where `parking` is true and the generator draws a parking lane: ticks across
     the parking lane every 6 m, none within 6 m of a junction zone or across a zebra.
   * Traffic lights / signs: if the pole position falls on asphalt, it is moved outwards to the
     first spot off the asphalt (max 12 m); otherwise it is dropped (`props_dropped_on_asphalt`).
11. **Seams between tiles.** A junction (and its roundabout) belongs to the tile that contains
   its centre. The tile's region is the base polygon, plus the discs of its own roundabouts,
   minus the discs of foreign roundabouts. Generating every district therefore gives tiles
   that meet without overlapping, because the geometry is computed globally and then clipped.

   The flips, widths and heights are computed from the 140 m context, so a road that crosses a
   seam gets the same result in both tiles; this has not been tested on two real neighbouring
   tiles yet.

`CFG` at the top of the script holds every tunable value: lifts, kerb height, fillet radius,
grid sizes, texture tiles, light spacing, pillar spacing, and for this pass `width_fit`,
`profile_heights`, `min_clear`, `real_terrain_max`, `profile_sigma`, `grade_street`,
`grade_major`, `cross_fall`, `junction_blend`, `junction_max_slope`, `float_target`, `ramp_run`,
`ramp_flare`, `ramp_cell`, `arrow_gap` and `bay_len`.

## Midtown numbers (second pass)

Height statistics are for the ground asphalt only (decks excluded), sampled densely in every
asphalt triangle (15 samples each, about 340k-390k samples). "Float" = asphalt top - terrain.

| | before (first pass) | heights only (no width fit) | **final** (heights + width fit) |
|---|---|---|---|
| under the 2 m terrain grid | 0.276 % (min -0.64 m) | 0.000 % | **0.000 %** |
| under the REAL terrain triangles (`verify_heights.py`) | n/a | n/a | **0.000 %** (closest 2.4 cm above) |
| mean float | 0.104 m | 0.174 m | **0.192 m** |
| p99 float | 0.469 m | 0.829 m | **0.979 m** |
| float > 0.35 m | 1.89 % | 12.2 % | **15.3 %** |
| float > 1 m | 0.39 % | 0.78 % | **0.92 %** |
| max float | 5.43 m | 5.49 m | **5.49 m** (road over a 5 m deep channel at x -198, z 198) |
| 2 m steps over the grade cap, avenue/boulevard | 1.75 % | 1.47 % | **1.62 %** (max 18 %) |
| 2 m steps over the grade cap, streets | 0.08 % | 0.03 % | **0.11 %** (max 9.9 %) |

The extra float comes from the owner's constraints: one flat level per junction above the
highest terrain point in the zone, and strictly no asphalt below the real terrain. The Midtown
ground has steps of 0.4-1.9 m inside some junction zones (river channel and plateau edges near
j740, j663, j666, j119, j729) and raised patches of old ground. The worst grade steps are where
roads cross channel pits near j1245 (x 60-100, z -870..-920). `junction_max_slope` (e.g. 0.025)
allows tilted junction planes instead (about 3 points less of the > 0.35 m share), and
`real_terrain_max = False` drops the cell-max lift (about 4 points less, but 0.02 % of the
asphalt then goes below the real terrain triangles by up to 10 cm).

Other counts: 103 carriageways reversed, 93 roads widened (mean +4.7 m total width), 124 lane
arrows, 715 parking bay ticks, 174 kerb ramps, 41 aligned crossing groups, 2 short-link zebras,
7 refuge cuts, 80 traffic lights, 149 crossings.

## Known limitations / next steps

* **roads.json one-way directions** are still left-hand for 103 Midtown carriageways (see
  Right-hand traffic). Fix upstream or apply `reversed_oneways` in every consumer.
* **Floating asphalt:** 15 % of the asphalt is more than 0.35 m above the old ground (see the
  table). Since the edges have skirts, nothing shows through, but the road sits visibly above the
  ground in those places. The clean fix is in the game: lower / cut the old terrain under the
  footprint (`work/midtown_footprint.wkb`) to the road surface minus a few cm.
* **Width fitting** makes some lanes very wide (lane count is kept; the extra width goes into
  the lanes and sidewalks). Widened locals and streets can be 20+ m wide where the old street
  was wide. The lead deletes the buildings that stand in the new footprint.
* 10 inbound signal arms have no light: 9 of them lie entirely inside two touching junction
  zones (j212 r400, j273 r1300/r1301, j525 r2234, j687 r1707/r1821/r2333, j695 r1811, j744
  h_east_north), and h_j715 at j715 is a short link with no room. h_sw at jh_front_west:
  the right kerb is more than 12 m of asphalt away, so the light is dropped (in the first pass
  it stood on the asphalt). The signal logic should treat these merged clusters as one junction.
* Junction clusters with three or more crossing carriageways (j695 west, j666/j667) still have
  crossing lane lines and odd stop-line shapes inside the cluster; their zebras are now aligned.
* Arms outside the region polygon (e.g. the east arm of j524) are painted by the neighbour tile.
* PLATEAU buildings that the city plan deletes still stand on some new sidewalks and roads
  in the current game files. The previews hide them using the footprint.
* The `arrows` preview frames a sidewalk corner after the widening; the arrows are visible in
  the `hospital` preview and the 2D plans.
* The two Midtown decks (x47, x56, 17 m) are built in full. Ramps and at-grade or open-cut
  expressways have not been tested on real data. Deck lanes have no direction marks, so the
  driving side does not matter there yet (ramp/interchange directions are still Tokyo's).
* Next: run it for all districts, make a lower-detail version for distant tiles, bus stops,
  and place the props from the JSON.
