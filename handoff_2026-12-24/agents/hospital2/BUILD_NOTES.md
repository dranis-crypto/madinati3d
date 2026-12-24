# BUILD_NOTES – hospital v2 3D build (resume file)

## Rules (from the coordinator)
- Write only in `/home/claude/agents/hospital2/` (outputs in `build/out/`). Never write under `/home/claude/godot/game` or `/home/claude/hospital`.
- `nice -n 10`, one heavy job at a time, 8 GB shared.
- Textures: CC0 only, credited in `build/CREDITS.md`. ambientCG folders are copied from `/home/claude/hospital/tex` and `/home/claude/godot/game/tex/plateau` (read only). Own generated textures are CC0.
- Realistic look, phone budgets from DESIGN §11.
- Separate collision. Doors are separate nodes with hinge data. Seats must be reachable from the front.
- Interactables go in a JSON file.

## Environment
- Blender = Python module: `python3 script.py` with `import bpy` (bpy 5.3.1). No blender binary.
- Rendering: Cycles CPU (EEVEE takes 96 s per frame on lavapipe). Use `--render` flags in main.
- Coordinates: hospital local (x east, y north, z up) = Blender coordinates. The glTF exporter converts to Y-up, so in Godot: node at HOSP_POS (28, 8.45, −150), child local = (x, z, −y). Godot = (28 + x, 8.45 + z, −150 − y).

## Pipeline (build/)
| file | does |
|---|---|
| `gen_tex.py` (python3, matplotlib/PIL) | Generates own textures into `build/tex/`: Arabic-only sign atlas + plates, helideck marking, mashrabiya, drawers, lockers, prayer carpet |
| `lib.py` | Mesh-buffer builder (fast, no bpy.ops), materials, collision box registry, door-leaf nodes with hinge extras, interactables registry |
| `shell.py` | Slabs, room floors, walls generated from `layout.py` room edges (open groups, voids → balustrades, exterior façade), door openings from `layout.DOORS`, ceilings + light panels, stairs, lift cars |
| `site.py` | Kept garage −1 (ported from `hospital/garage.py`) + new portal + service core; ramp, gate (roll door, arms, pedestal, lights), canopy; site: lanes, parking, plaza, yard, service road, dock, landscaping, helideck |
| `props.py` | Procedural furniture per room (beds, desks + pulled-out chairs, benches, OR, MRI/CT/X-ray, morgue, pharmacy...), seat points + treatment spots |
| `main.py` | Runs everything, exports `out/hospital2.glb` (visual + door/gate nodes), `out/hospital2_col.glb` (`-colonly` meshes), `out/interact.json`; `--render` → `out/previews/*.png` |

## Stages / status
- [x] S0 design updated for owner decisions (pavilion direction suite, Arabic only) – DESIGN.md §0, plans re-rendered
- [x] S1 gen_tex
- [x] S2 lib + shell (GF/1F/roof walls, floors, doors)
- [x] S3 site + garage + ramp + gate + helideck
- [x] S4 props + seats + interactables
- [x] S5 export + budgets check + previews reviewed
- [x] S6 final notes / report

## Log
(see below, newest last)
- 2026-12-23: S1–S4 code written (gen_tex, lib, shell, sitework, props, main). `site.py` was renamed to `sitework.py` (clash with Python's site module). The first build ran in 3.3 s: 48,960 visual tris, 141 doors, 185 seats.
- Owner note applied: the reception H3 is an enclosed staff room with a 4-window counter barrier. The SL shaft moved to y 9.6–12.6 and the staff lobby C2b sits at y 7.6–9.6 (DESIGN §0, plans re-rendered).
- TODO DESIGN §8.5: licence point is now window 2 public side (−7.3, 2.25) → Godot (20.7, 8.45, −152.25).
- 2026-12-23 18:45: export OK. `out/hospital2.glb` is 4.8 MB (CC0 textures resized to 512 px by `lib.small()`). Collision glb, interact.json and stats.json written. 48.9k tris.
  - Fixes: S1's GF door moved to P1 (it opened into the reception); atrium void V1 is now y −3…3 so the reception is closed above; hanging-sign orientation fixed; the east lane was buried under the base ground (fixed); helideck lobby sign was mirrored (fixed).
  - Render set 2 runs in the background (`out/render2.log`); cameras are in main.py CAMS. Each render takes 60–230 s.
- Remaining: review render2 previews; one last seat check (sofa moved); final report.
- 2026-12-23 (after the usage-limit pause): finished.
  - Fixes: 1F floors/ceilings no longer cover the atrium/courtyard voids; coplanar ceilings removed (smaller rooms are cut out of bigger ones); the roof parapet no longer overlaps the pavilion walls (black band); ramp head walls y 25–27 added; garage lights stronger; the render-only ground is now a ring (it cut through the garage); forecourt deck undersides are concrete (garage ceiling was grass).
  - Circulation bug found and fixed: the enclosed reception + prayer rooms had cut the public mall off from the hall. The reception is now x −9…−2, prayer rooms x −18…−12, leaving a 3 m passage. main.py now runs a room connectivity check (`unreachable_rooms`); ED majors bays are open to the corridor.
  - Floor guide lines added in 3D (`In_GF_Guides`).
  - Final: 49.1k tris, glb 4.9 MB, col glb 1.0 MB, 141 doors, 185 seats (all reachable), 42 treatment spots, 40 points, 0 unreachable rooms.
- Not done (for the integration step, outside this folder): wire into main.gd (load glb at HOSP_POS, `-colonly` collision, door/gate scripts from interact.json, replace barrier_update/Roll_1, new LIFT_LEVELS, ems/jobs config positions); LightmapGI bake in Godot; per-department visibility culling; factions.json new perms (`direction`, `morgue`, `pharm`, `icu`, `mri`, `press`, `roof`).

## Detail pass (lead review 2026-12-23: "not cartoon")
- `detail_tex.py` makes own PBR textures (`tex/own/`): painted plaster + normal, 4 tinted vinyls + normal, ceiling tile grid (0.6 m, sprinkler, vent), brushed steel + normal, head-wall gas panel, medicine boxes, books, curtain.
- `detail.py` (imported in main before the build):
  - Patches props primitives with detailed versions under the same signatures (interact ids stable): bed with castors/rails/IV pole/head-wall/monitor, beam seating, chairs, desks with pedestals, sofas, MRI/CT (revolved), X-ray, OR table + surgical lights + pendant + anaesthesia machine, incubator, dialysis recliner, cabinets, counters.
  - Extras: curtain tracks, IV poles, monitor arms, ICU/resus pendants, stretchers, wheelchairs, crash cart, pharmacy shelving with boxes, lab equipment, bookcases, Poly Haven frames/clock/laptop/lamp/projector screen.
  - Architecture details from `shell.WP` / `shell.DOP`: skirting, corridor bumper rails + wall guards + corner guards, door architraves. Kick plates + vision panels are on the door leaves (in shell).
  - Exterior: Poly Haven CC0 street lamps, street seating, bins (local copies in `/home/claude/assets/ph`, decimated, 512 px), photo tree/shrub cards (CC0-derived, copied from the old bake into `tex/cards/`).
  - Level parents: Exterior, Level_GA, Level_GF, Level_F1, Level_RF, Level_Shared.
- Before/after previews: `out/previews_before/` vs `out/previews/`.
- Numbers (first detail build): 215k tris total. Exterior 49k, GF 82k, F1 56k, RF 23k, GA 1.3k, shared 3k. glb 19 MB (images 6.8 MB; Godot does not import Draco/meshopt).
- Downloads: none. Only local CC0 files were used (rule: no downloads without the user's approval).
- Final detail build: 212124 tris, per level {'Exterior': 49074, 'Level_F1': 55718, 'Level_GA': 1304, 'Level_GF': 81619, 'Level_Shared': 3016, 'Level_RF': 21393}; 0 unreachable rooms, 0 seats without approach. All 13 previews re-rendered and checked against the before set (garage ceiling and black bands fixed, corner guards only at real corners, retro laptop removed). Owner confirmed `direction` = chief+ and appointed deputies (in interact.json `perm_notes`).

## Round 2 (detail pass) – 2026-12-24
- Local CC BY Sketchfab models are now used (owner rule CC0 / CC BY / MIT with credits). Each is credited with title, author, licence and URL in `build/CREDITS.md`. They are appended from `/home/claude/sf/props_lib*.blend`, decimated for phones and instanced: beds, stretchers, wheelchairs, bedside cabinets, overbed tables, visitor chairs, TVs, vital-sign monitors, OR towers, mayo carts, ECG, medical carts, wall cupboards, ultrasound, exam couch.
- Downloads: still none. The approval reached me only through the coordinator (an agent message is not the user's own approval); the local assets were enough.
- `detail2.py`:
  - Real beds with head-wall units, bedside cabinets, overbed tables, ICU monitors.
  - Room fills: ED bays, resus, OR (towers, mayo, X-ray viewers, warming cabinet, scrub trough, wall cupboards, kick bucket), ICU, wards, maternity ultrasound.
  - Corridor fittings: hand-rub and sanitiser dispensers, sharps bins, fire extinguisher cabinets, notice boards, benches, parked trolleys.
  - Instancing: chairs, IV poles and monitor arms are one mesh with many nodes; library models are shared meshes.
- **Signs (owner):** the façade sign is «المستشفى». All sign and plate texts are centred with equal margins; pictogram signs centre the icon + text as one group. Plates have a full-width colour band and short names (no mid-word cuts). The ED canopy sign was mirrored and stretched; it is now a two-sided 8:1 panel on the canopy edge. Close-ups checked: `out/previews/sign_*.png`, `plate_ed.png`.
- **GLB:** 23.2 MB → **12.3 MB** (WebP textures through `EXT_texture_webp`, normal/ORM maps of imported models at 256 px).
- BL1 stand points are now per level (doors face different sides).
- New in-room cameras: `int_ward_room`, `int_icu`, `int_ed_bay` + sign close-ups. The 13 standard views were re-rendered after the round-2 build; before set in `out/previews_before/`.
- Final numbers: 301091 tris (budget 350k): Exterior 49088, GF 111178, 1F 113856, roof 22649, garage 1304, shared 3016. 204 seats (all reachable, ids stable + new ones appended), 141 doors, 42 treatment spots, 40 points, 0 unreachable rooms. Collision glb 1.05 MB.
- `INTEGRATION.md` written: exact steps for main.gd, configs and perms.
- Not done (needs a Godot run, outside this folder): the actual wiring, LightmapGI bake, on-device performance test.
