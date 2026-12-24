> **Superseded (2026-12-23, v3):** this is the phase-1 report. The current deliverables (rebuilt against the re-cut game tiles) and the integration steps are in `INTEGRATION.md`; per-building status is in `out/replaced_buildings.json`. Phase-1 files are kept in `old/phase1/`.

# Midtown facade upgrade, phase 1: REPORT

Technical-artist pass on the kept PLATEAU buildings of Midtown. Everything is in `/home/claude/agents/buildings/`. Nothing in `/home/claude/godot/` or in other agents' folders was changed, and Godot was never run.

## 1. Deliverables

| file | content |
|---|---|
| `out/midtown_buildings.glb` | **241 upgraded buildings, 389,426 triangles, 3 materials, 16 nodes** (one per 250 m cell, `MID_cell_x{X}_z{Z}`, each with up to 3 surfaces). Same convention as `world/tokyo/b??.glb`: glTF Y-up, Godot world coordinates, no node transforms. Each node's `extras.buildings` lists the building ids it contains. Textures are embedded. 37 MB. |
| `out/replaced_buildings.json` | One row per Midtown kept PLATEAU building: `id` (buildings.json), `plateau_id`, tile(s), centre, bbox, height, `status` (`replaced` / `not_rebuilt`), style, wall finish, LOD level, triangles vs cap, and window/shop/balcony/mast/roof-kit counts. |
| `renders/pair_*.png` (+ single `*_before.png` / `*_after.png`) | 8 spots, before (today's game look) vs after, 960×540 Cycles. |
| `tex/` | The atlases as loose files (MID_Wall, MID_Glazing, MID_Roof: albedo / normal / ORM). |
| `tools/` | The pipeline. `run_all.sh` gives the order: s1 extract → s2 textures → s3 generate → s4 assemble → s6 shots → s5 render. |

### How to use (main assistant)
1. Delete from b01/b11/b21 the faces of every `status: replaced` building. Match by `plateau_id`: `s1_extract.py` shows how tile faces map to ids. Then add `midtown_buildings.glb`.
2. Also delete the 9 `not_rebuilt` fragments (§5.1). They are floating roof pieces with no walls.
3. Collision: do **not** build trimesh collision from the upgraded mesh (thin balconies, fins, reveals). Use the old LOD2 shells or boxes.

## 2. Method

1. **Split (s1).** The tiles weld neighbouring buildings together, so pure welded connectivity merges whole blocks: 3,723 of the 4,206 tile components contained several buildings. Instead:
   - Every tile face gets its PLATEAU building id from the read-only LOD2 OBJ in `/home/claude/plateau/obj/LOD2` (`usemtl` = building). The match uses a KD-tree with 2 cm tolerance, because tile vertices sit about 2 mm off the OBJ.
   - The result is 513,243 faces with an owner, 6 ambiguous and 0 unmatched.
   - Inside each building, faces are split again by welded connectivity. This separates detached masts and parts.
   - Of the 251 kept Midtown entries, 250 were found. `r03440` is no longer in the tiles.
2. **Analyse.**
   - Duplicate source triangles are removed (they caused z-fighting streaks).
   - Walls are grouped into planar facets (normal within 2.5°, plane offset within 0.25 m) and turned into 2D polygons (u along the wall, v = height). Wall coverage is at least 97% of the source wall area for 248 of 250 buildings. The two exceptions (b01353 88%, r03424 94%) have overlapping coplanar source faces.
   - Roofs are grouped into flat regions per level.
3. **Classify.**
   - Height class follows CITY_PLAN §2.6.
   - Style is a seeded pick by type and height:
     - `curtain` (≥ 90 m, and some 45–90 m)
     - `ribbon`, `punched`, `grid` (offices)
     - `resi`: residential, with balconies on the widest street facade. This covers `lowrise` plus about 28% of small decor buildings.
     - `garage`: the parking_garage entry.
   - Wall finish: stone / ceramic tile / concrete / plaster.
   - Facades whose outward point lies inside a neighbour's footprint are treated as party walls: no openings below the neighbour's height.
4. **Facade geometry (real depth).**
   - Each facet is cut per floor (ground 3.5–5.0 m, upper 3.05–4.0 m) into wall pieces around the openings, triangulated with constrained Delaunay.
   - Every opening gets 4 reveal quads and a recessed glass quad. Depths:
     - 0.12–0.18 m punched/ribbon windows
     - 0.32 m grid frames
     - 0.30 m shopfronts
     - 0.6 m open car-park decks
   - Ground floor on street facades: granite piers and shopfront bays (4–6 m) with kick plate and transom. One entrance bay has a glass double door and a projecting canopy. Shop glass follows the local pavement level on sloping streets.
   - Ground floor elsewhere: windows on a granite plinth.
   - Projecting window sills, floor bands (string courses) and a cornice under the parapet on stone/plaster/concrete punched, grid and residential facades.
   - Curtain walls: a full-floor glazing module (vision glass, spandrel, mullions every 1.6 m) plus real aluminium fins every 3.2 m, 0.38 m deep.
   - Residential: a balcony slab per floor (1.3 m), a solid or frosted-glass balustrade with aluminium coping, sliding doors with curtains, and privacy boards between dwellings.
5. **Roofs.**
   - The original roof faces are kept and re-UV'd in metres.
   - **Parapets** (1.05 m; 0.6 m on small roofs; 3 m louvred crown on curtain towers) with mitred inner offset and coping. They are built from **the real outline of every roof region at every level**, including podium roofs and inner courtyards. Edges that meet a taller volume are skipped. *(Demo defect 1 fixed: the demo used the footprint hull.)*
   - **Roof kit:**
     - AC condenser rows on plinths
     - FRP panel water tanks on steel stands (low/residential)
     - stair houses
     - plant screens on towers
   - Items are placed seeded, aligned to the roof's long axis, and kept clear of each other and the edges: 647 items in total.
6. **Masts / antennas.** Detached parts with a footprint under 14 m² and less than 3 m wide, plus thin wall facets on small roof volumes, get dark metal and never windows: 26 masts. Rooftop plant rooms get plain wall and louvre bands, no windows. *(Demo defect 2 fixed.)*
7. **Budget (s3/s4).**
   - Each building is generated at 4 levels:
     - L0: full
     - L1: no sills, bands, cornices or partition boards; fewer AC units
     - L2: punched/grid become recessed ribbon windows
     - L3: ribbon windows without reveals, minimal roof kit
   - s4 first picks the lowest level that fits each building's cap. Then, while the district is over 390k, it downgrades the building with the highest triangles per m² of wall.
   - Buildings are merged per 250 m cell.

## 3. Numbers

**District: 389,426 triangles (target ≤ 400,000)**
- Source PLATEAU triangles: 48,299
- 674k vertices
- 12,695 recessed window/glazing units, 2,252 shopfront bays, 109 balcony rows

| class | bldgs | cap / bldg | mean | max | total | source tris | LOD levels used |
|---|---|---|---|---|---|---|---|
| tower > 100 m | 11 | 9,000 | 4,984 | 7,770 | 54,826 | 6,674 | L0 ×11 |
| high-rise 45–100 m | 41 | 6,000 | 2,397 | 5,513 | 98,308 | 12,560 | L0 ×36, L2 ×4, L3 ×1 |
| mid-rise 15–45 m | 136 | 3,500 | 1,547 | 4,110 | 210,414 | 24,040 | L0 ×91, L1 ×13, L2 ×27, L3 ×5 |
| low-rise ≤ 15 m | 53 | 1,500 | 488 | 2,736 | 25,878 | 5,025 | L0 ×27, L1 ×6, L2 ×7, L3 ×13 |

**Styles and finishes**
- Styles: punched 84, resi 53, grid 46, ribbon 31, curtain 26, garage 1.
- Wall finishes: tile 70, concrete 64, stone 59, plaster 48.

**Draw calls**
- 3 materials. One cell = 3 surfaces = 3 draw calls, plus shadow passes.
- The whole district is 48 surfaces; a typical street view sees 6–12 cells, so 18–36 draw calls.
- No per-building materials.

**Textures**
- 2 atlases of 2048² (wall, glazing/trim) + one 1024² roof texture, each as albedo + normal + ORM.
- Source files 11 MB (in the GLB).
- VRAM estimate after Godot compression:
  - ETC2/ASTC 4×4 with mipmaps: about 24–36 MB.
  - Larger than the plan's 11 MB city estimate. The kit is shared by all districts.
  - Options: import with a 1024 size limit on the low tier (÷4), or drop the wall ORM (constant roughness). Not decided.

**Texel density:** 128 px/m on walls and glazing (strips 16 m wide, tiling horizontally), and about 490 px/m on the 2.1 m roof tile.

## 4. Textures and licences

**Atlas layout** (`tools/atlas_layout.py`): every strip is full width and wraps in U, so a single material can tile long walls (trim-sheet technique).
- **MID_Wall:** 4 strips, each 4 m tall, one per finish.
- **MID_Glazing:** these strips:
  - curtain wall 4 m, ribbon 2 m, shopfront 3 m (3 shop variants + entrance)
  - 8 punched-window cells, 8 residential sliding-door cells
  - granite 1 m, aluminium, dark metal, louvre, frosted glass

| asset | source | licence | used for |
|---|---|---|---|
| `granite_tile_03` (Charlotte Baglioni) | Poly Haven | CC0 | stone panel finish (lightened, cool grey) and dark granite plinth |
| `rectangular_facade_tiles` | Poly Haven | CC0 | ceramic tile finish (warmed dark brown-grey) |
| `concrete_slab_wall` | Poly Haven | CC0 | concrete finish, balcony slabs, parapet inner faces |
| `beige_wall_001` | Poly Haven | CC0 | plaster/render finish |
| `gravel_concrete` | Poly Haven | CC0 | roofs |
| glazing, frames, shop interiors, louvre, aluminium, frosted glass | procedural (`s2_textures.py`, own work) | CC0 | MID_Glazing atlas |
| `kloofendal_48d_partly_cloudy_puresky` HDRI | Poly Haven | CC0 | **preview renders only**, not shipped |
| Facade0xx / Concrete034 / Asphalt012 | ambientCG (already in the game) | CC0 | "before" renders and preview ground only |

Building geometry: PLATEAU (MLIT Japan), CC BY 4.0. The attribution is already required in CREDITS.

## 5. Known problems (honest list)

1. **Data:**
   - 9 kept entries are only floating roof fragments with no walls (road-cut leftovers): `r02419 r02420 r02467 r02511 r03143 r03358 r03378 r03427 r03450`. They are not rebuilt and should be deleted from the tiles.
   - 14 replaced entries have a mesh height under 5 m (probably partial leftovers): `b01352 r02470 r02471 r02487 r02538 r03151 r03364 r03375 r03379 r03383 r03384 r03448 r03452 r03455`. Please check them in the level.
   - `r03440` is missing from the tiles.
   - `b01516` is a 99 m building typed `parking_garage` in buildings.json and now looks like a 99 m open car park. The design data should probably move the car park to a lower building.
2. **Caps:** 4 buildings stay above their individual cap even at L3. They have large footprints with many shop bays:
   - r02434: 2,736 / 1,500
   - r02535: 1,876 / 1,500
   - r02503: 4,110 / 3,500
   - r02035: 1,510 / 1,500

   The district total is unaffected (389k).
3. **Art direction (needs art-director sign-off):**
   - The wall finishes, their tints, and the Midtown style mix are my provisional technical choices inside the plan's families.
   - The district reads warm beige/grey overall.
   - All 26 curtain walls share one blue-grey glass module; a second curtain variant (darker/greener glass, different mullion rhythm) would add tower variety.
   - Shop interiors are three generic variants and repeat along long streets.
4. **Party-wall test** uses the buildings.json convex-hull footprints. Concave neighbours can make a free facade blank, or keep windows on a wall that is actually hidden.
5. **Odd LOD2 shapes** (slanted wedges, very fragmented roofs) keep their real shape. On a few small, fragmented buildings, many small facets are treated as "rooftop" and stay plain.
6. **No night variation yet.** The plan's lit-window emission needs a Godot shader or an emission mask. Not done in phase 1.
7. **LODs:**
   - The GLB ships LOD0 only. Godot's importer can auto-generate mesh LODs.
   - The plan's "roof kit removed at 150 m" would need the kit in a separate node.
   - Engine note: the project reference (`docs/engine-reference/godot/VERSION.md`) is pinned to 4.7, the owner says 4.8. Godot import behaviour (material import, auto-LOD, tangent generation for the normal maps) is **unverified** for this version: check on first import.
8. **Previews** are Blender Cycles (12 spp, denoised, 960×540) with an HDRI sky, not the Godot Mobile renderer. Glass reflections in game depend on the sky/reflection probes. The hospital and the ground tiles have no textures in Blender (white / asphalt), because the game assigns those.

## 6. Hospital

The hospital at Godot (28, 8.45, −150) was not touched. No source building intersects the site (x −10…66, z −189…−111), and the exported GLB has **0 vertices inside the site or within 10 m of it**. Renders 01 and 02 show the hospital and its walls identical before and after.
