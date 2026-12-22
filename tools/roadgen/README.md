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
```

Options: `--name`, `--out DIR`, `--drive-side right|left` (which half of a two-way road
gets the stop line; the default is right), `--no-collision`.
District ids come from `agents/design/tools/districts.py` (midtown, soho, mayfair, ...).

Requirements: python3 with Blender's `bpy` module (5.x), `shapely>=2.1` (installed with
`pip install shapely`), numpy, scipy and Pillow. The Godot engine is never run.

## Inputs

| input | use |
|---|---|
| `agents/design/roads.json` | roads (cls, width, lanes, oneway, sidewalk, parking, pts, from/to, internal), junctions (control, crossings, roundabout_radius) |
| `agents/design/tools/districts.py` | district polygons (read only, executed in a private namespace) |
| `godot/game/world/tokyo/g??.glb` | terrain. Heights are ray-cast on a 2 m grid and cached in `work/terrain_*.npz` |
| textures | `hosp/asphalt.jpg`, `tex/pavement_albedo.png`, `tex/kerb_albedo.png`, `hosp/grass.jpg`, `tex/plateau/Concrete034_Color.jpg` (all ambientCG / project, CC0). The line paint textures are made by the script (own work, CC0). |

## Outputs (`out/`)

| file | content |
|---|---|
| `<name>_roads.glb` | one mesh per material, under the root node `roads_<name>`. The textures are embedded as JPEG (<= 1024 px). |
| `<name>_roads_col.glb` | simplified collision mesh: asphalt + sidewalks on a 10 m grid, plus the deck geometry. It has no materials. |
| `<name>_props.json` | `traffic_lights`, `stop_signs`, `give_way_signs`, `street_lights`, `crossings`, `roundabout_monuments`, `pillars`, plus stats |
| `work/<name>_plan.png` | 2D debug plan (asphalt, sidewalks, medians, junction zones, markings, props) |
| `work/<name>_footprint.wkb` | road footprint, used by the previews to hide PLATEAU buildings standing on roads |

Midtown result: 95,317 triangles (asphalt 20.1k, sidewalk 38.4k, kerb 13.2k, grass 3.3k,
concrete 4.7k, white lines 14.7k, yellow lines 1.0k). The glb is 5.5 MB, most of which is
the textures. The collision mesh has 16k triangles.

## Coordinates

* All the generator maths is in **Godot world metres**: x east, y up, z south.
  `roads.json` pts are `[x, z]` (or `[x, z, h]` for decks, where h is the height above the terrain).
* Blender is Z-up, so Blender (x, y, z) = Godot (x, -z, y). This mapping is a rotation
  (det +1), so triangle winding is kept. The glTF exporter converts back to Y-up.
* **The glb is already in world space: instance it at position (0, 0, 0)** with no rotation or scale.
* Props JSON: `pos = [x, y, z]` in Godot world space; y is the top of the sidewalk or road.
  `heading_deg = atan2(dx, dz)` of the arm direction pointing *away* from the junction
  (yaw about +y). A traffic light faces the traffic coming towards the junction.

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
7. **Heights.** The road surface follows a smoothed terrain (median 18 m + gaussian), lifted
   where the real ground would poke through. Asphalt is 6 cm above it, kerbs and sidewalks
   15 cm higher. The outer edge of each sidewalk gets a skirt down below the terrain, so
   there is no visible gap. Surfaces are cut into a 6–8 m grid so they follow the ground.
8. **Decks.** Deck height = the ground under the deck, heavily smoothed (it ignores the river
   and pits), + h from the data. Each deck has an asphalt top with edge lines and a dashed
   divider, a 1.4 m slab, 1.05 m barriers, and pillars with pier caps every 25 m. A pillar is
   shifted by up to ±12 m to keep it off the carriageways; `on_carriageway` in the JSON flags
   any that could not be moved. Ramps use the same code with the h profile from the data;
   the grade is reported in the stats.
9. **Seams between tiles.** A junction (and its roundabout) belongs to the tile that contains
   its centre. The tile's region is the base polygon, plus the discs of its own roundabouts,
   minus the discs of foreign roundabouts. Generating every district therefore gives tiles
   that meet without overlapping, because the geometry is computed globally and then clipped.

`CFG` at the top of the script holds every tunable value: lifts, kerb height, fillet radius,
grid sizes, texture tiles, light spacing and pillar spacing.

## Known limitations / next steps

* **Driving side:** the OSM pairs come from Tokyo (left-hand traffic), but stop lines on
  two-way roads follow `--drive-side` (default right). The game's traffic rules should
  choose one, and the paired one-way directions may need flipping in `roads.json`.
* PLATEAU buildings that the city plan deletes still stand on some new sidewalks and roads
  in the current game files. The previews hide them; the game needs the `buildings_deleted.json` pass.
* Sidewalks have no kerb ramps at the crossings yet, and there are no turn arrows, bus
  stops or parking bay ticks.
* Zebras on short connector arms inside junction clusters can lie diagonally. On the
  roundabout, the zebras of the two carriageways of one arm can sit a few metres apart.
* The two Midtown decks (x47, x56, 17 m) are built in full. Ramps and at-grade or open-cut
  expressways (R1 in Mayfair) have not been tested on real data yet. Deck ends at a tile
  edge are open (the neighbour tile continues them).
* Terrain: `asphalt_verts_below_terrain_pct` is 0.47 % (small TIN spikes). The real terrain
  has pits and a jagged river bank near the north decks; that comes from the ground tiles,
  not from roadgen.
* `asphalt_max_float_m` in the stats counts the deck asphalt too, so it is not a real error.
* **Road profile (next pass):** heights come from a smoothed 2D terrain field (median
  18 m + gaussian 6 m). But the "lift where the ground pokes through" step (`Terrain.Hr`)
  brings back some local bumps, and there is no smoothing along the road itself. Better:
  sample the terrain along each centreline, smooth that 1D profile (with a grade limit),
  give each junction a single flat height that its arms blend into, and only then fill the
  2D field. The flat terrain under the roads should then be lowered or cut in the game,
  instead of lifting the road.
* Next: run it for all districts, add kerb ramps and arrows, make a lower-detail version for
  distant tiles, and place the props from the JSON (traffic lights, lamps from Poly Haven).
