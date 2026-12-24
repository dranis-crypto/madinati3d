# Madinati3D: city streaming, memory/VRAM budget, startup plan

Date: 2026-12-22. Engine: Godot 4.8 stable (`v4.8.stable.official.6b1d9928d`), Mobile renderer.
I wrote only inside `/home/claude/agents/engine/`; nothing in `/home/claude/godot/game` was touched.
Godot always ran `--headless` under `nice -n 10`. The prototype project caps the worker pool at 2 threads.

Engine-reference caveat: `docs/engine-reference/godot/VERSION.md` is pinned to **4.7** and the project runs **4.8**. Every API used here (`ResourceLoader.load_threaded_*`, `WorkerThreadPool`, `-colonly` import suffix, `ConcavePolygonShape3D`) was **exercised on the 4.8 binary**, not taken from memory. Items marked *(unverified)* were not testable headless.

Headless caveat: the dummy renderer keeps mesh arrays in RAM, so `OS.get_static_memory_usage()` approximates mesh buffer size. It does not include VRAM for textures or render targets; those numbers are computed from image sizes. Timings come from a shared 2-core desktop VM with a load average of 2–4. Phone CPUs are assumed to be 3–5× slower *(unverified)*. Medians and p99 are reliable here; single max values are inflated by contention.

---

## 0. Summary

| | Now (main.gd) | With world_streamer + baked collision |
|---|---|---|
| City collision at start | 1.10 M tris, **4.5 s (GodotPhysics) of main-thread trimesh build, 7.3 s on a busier run**, **+440–470 MB** | 57 cells / 125 k tris to prime the spawn search, then **16–22 cells / ~30 k tris** while playing |
| City load before the first frame with the player | 8.6 s desktop (≈ 25–45 s phone, est.) | **prime 0.55–0.9 s desktop** (73 cells, threaded) |
| City mesh memory | all 1.2 M tris resident (≈ 70–105 MB) | 900 m radius: 60 cells / 690 k tris (≈ 40 MB). 600 m: 32 cells / 370 k tris (≈ 21 MB) |
| Main-thread cost of streaming | – | median 0.23 ms/frame, p99 1.2 ms (5 km drive at 144 km/h) |
| Collision missing under the car while driving | – | **0 of 7,540 frames** |
| Leak test (3 load→unload cycles of the whole city) | – | flat: +14.66 MB after cycles 0, 1 and 2 (one-off, no growth) |
| Texture VRAM (Tokyo + hospital loaded) | ≈ 470 MB (lossless = uncompressed RGBA8) | ≈ 75 MB ETC2 (§3) |

**Surprise finding: the game runs GodotPhysics3D, not Jolt.** `project.godot` has no `physics/3d/physics_engine`, and in this project `DEFAULT` resolves to GodotPhysics3D (`ClassDB` inheriters: `GodotPhysicsServer3D` only). The "Jolt is default since 4.6" note only applies to *new* projects. Measured on the full city collision: Jolt builds it in 1.0 s versus 4.5 s and uses ≈ 330 MB versus 470 MB. With the streamer, however, GodotPhysics is better for hitches (§1.6). Keep GodotPhysics for now and decide after testing the vehicle on device.

---

## 1. World streaming

### 1.1 Findings on the current data (tools/glbstat.py)

| Source | Tris | Verts | Notes |
|---|---:|---:|---|
| 9 building tiles `b??.glb` | 952,736 | 1.52 M | one mesh, 9 materials (F001…F025A, Roof); **no NORMAL attribute**; UV + UV2 |
| 9 ground tiles `g??.glb` | 152,910 | 0.46 M | one surface `Ground`; normals, UV, UV2 |
| `roads/midtown_roads.glb` | 95,100 | 0.13 M | 7 meshes/materials RG_*, textures embedded (Godot extracted them as `midtown_roads_rg_*.jpg`) |
| `roads/midtown_roads_col.glb` | 16,133 | – | collision only |
| City extent | X −1764…1694, Z −1439…1398 (3.46 × 2.84 km) | | all vertices already in world space, no node transforms |

Each building tile spans about 1.2 × 1.0 km, so frustum, shadow and distance culling cannot reject anything inside it. Each tile that touches the 60 m shadow volume renders all its 100–315 k tris into both shadow splits.

Observation, to check on device: after import the building surfaces have **no normal and no tangent stream** (`surface_get_format`: `normal=false`), and they are stored uncompressed. Godot does not generate normals for these glTFs. Facade lighting therefore does not use real surface normals. This is unchanged by chunking (the cells have the same format), but it may contribute to the dark-facade look under many omni lights. A `--flat-normals` option in the tool is a small follow-up if the lead wants it.

### 1.2 Baseline measurements (proto/bench_baseline.gd, same code path as `tokyo()` + `city_roads()`)

| Phase | GodotPhysics (game today) | Jolt (override) |
|---|---:|---:|
| load + instantiate + `tk_mat` for 18 tiles | 0.4–1.0 s | 0.37 s |
| `create_trimesh_shape()` for 18 tiles + roads | **4.5 s** (7.3 s on a busier run) | 1.0 s |
| static memory, meshes only | +105 MB | – |
| static memory, meshes + collision | **+471 MB** | +330 MB |
| collision triangles | 1,105,646 | same |

`b01` alone takes 2.5 s and +120 MB for its trimesh. On a phone, `create_trimesh_shape()` also has to read the mesh back from GPU memory, because the RenderingDevice keeps no CPU copy *(unverified on device, but that is how `surface_get_arrays` works with RD)*. The real phone cost is therefore probably worse than CPU scaling alone suggests.

### 1.3 Chunking tool: `tools/rechunk.py`

Python 3 with numpy, scipy and pygltflib (all present). Blender and bpy are not installed here, so I did not use them. The source directory is only read.

```bash
python3 -I /home/claude/agents/engine/tools/rechunk.py \
  --src /home/claude/godot/game/world/tokyo \
  --out /home/claude/godot/game/world/tokyo/cells \
  --cell 250 --col-cell 125 --districts midtown --verify      # 7 s, then Godot import ≈ 15 s
```

- **World coordinates are unchanged.** Vertices are copied bit for bit, with no node transforms. Cell index = `floor(x/cell), floor(z/cell)` in Godot X/Z.
- **Material names are unchanged.** Each output primitive keeps its source material verbatim, so `tk_mat(resource_name)` and the RG_* road code still match. Road textures are written as external URIs (`../roads/midtown_roads_rg_*.jpg`), so all cells share the one existing texture resource instead of embedding 7 JPEGs in every cell. Verified: the imported road material shows `albedo_texture = midtown_roads_rg_asphalt.jpg`.
- **Buildings are assigned per connected group.** Groups use position-welded vertices (8,336 groups) and go to the cell of the group's AABB centre, so a building is never cut in two. Groups wider than `--max-group` (375 m) are split per triangle; 5 such groups exist, probably long connected structures. Ground and roads are split per triangle centroid; they carry explicit normals, so splitting cannot change their shading.
- **Visual cells** `v_ix_iz.glb` contain the nodes `Buildings`, `Ground` and `Roads_<district>`.
- **Collision cells** `c_ix_iz.glb` hold `Ground/{g-colonly, r_midtown-colonly}` and `Buildings/{b-colonly}`, positions only. Godot's importer turns each `-colonly` node into a StaticBody3D with a ConcavePolygonShape3D **at import time**, so `create_trimesh_shape()` never runs on the phone. The parent name `Ground` keeps `tokyo_spawn()`'s `name.begins_with("Ground")` test working; verified, 7 of 8 test rays hit a `Ground` parent and the 8th hit a building.
- **Import settings.** The tool writes `.import` files matching the source tiles: `generate_lods=false` (avoids the Mobile slab-decimation bug), `create_shadow_meshes=false`, `use_name_suffixes=true`.
- `cells.json` is the manifest: AABB per cell, triangle counts and byte sizes.
- **`--verify`** re-reads every cell and compares, per material name, the multiset of triangles (exact float bits, winding kept) with the sources. Result: **PASSED** for all 17 materials, 1,200,746 visual tris, and 1,121,779 collision tris (buildings + ground + road collision).
- Options: `--strip-uv2` (UV2 is unused; visual glbs shrink from 73.0 to 57.2 MB) and `--no-building-col` (ground and road collision only).

Output for 250 m / 125 m cells:

| | Count | Tris | glb MB | Imported .scn MB |
|---|---:|---:|---:|---:|
| Visual cells | 168 (290 MeshInstances) | 1,200,746 (median 3.8 k, max 36.6 k per cell) | 73.0 | **42** (source tiles + roads today: 44) |
| Collision cells | 655 | 1,121,779 (median 870, max 12.3 k per cell) | 32.1 | **19** (new APK content) |

So the APK gets about **+19 MB** for baked collision and about −2 MB for visuals. Using `--strip-uv2` and dropping the source tiles from the export more than offsets this (§4).

### 1.4 Module: `modules/world_streamer.gd` (`class_name WorldStreamer`, extends Node3D)

- **Two cell sets.**
  - Visual cells load within `visual_radius` (900 m) of the *visual* anchors and unload beyond 900 + 150 m.
  - Collision cells load within `collision_radius` (150 m) of *every* anchor and unload beyond 150 + 75 m. A parked car keeps the ground under it.
  - Distances are measured to each cell's XZ AABB, so big buildings that stick out of their cell are still caught.
- **Pipeline:** `load_threaded_request` (at most 2 in flight, collision first, then nearest) → `load_threaded_get` → `PackedScene.instantiate()` on a `WorkerThreadPool` task → on the main thread: material hook, `layers = CITY_LAYER`, `cast_shadow = OFF` for `Ground*` and `Roads*`, then `add_child`, within `frame_budget_usec` (2.5 ms; always at least 1 cell per frame).
- **Want/unwant scan:** round-robin over `scan_slice` (96) cells per frame, with the distance math inlined. A full pass over 823 cells takes about 9 frames.
- **API:** `prime(pos, col_radius, vis_radius)` (awaitable), `end_prime()`, `add_anchor(node, visual, collision)`, `remove_anchor()`, `is_collision_ready(pos)`, `stats()`, `unload_all()`; signals `cell_shown`, `cell_hidden` and `primed`. Every public method has a usage example in its doc comment.
- **Threading:** the node is main-thread only, as documented in the class doc. The worker task touches only its own cell slot. The material hook always runs on the main thread, so `tk_mat`'s Dictionary cache is never raced.
- **Leak mechanisms closed:**
  - Every threaded request is always collected with `load_threaded_get()`, even for cells that are no longer wanted; otherwise the loader keeps the finished resource referenced (an orphaned handle).
  - Every worker task is collected with `wait_for_task_completion()`.
  - `_exit_tree()` drains both queues.
  - The streamer keeps no PackedScene reference after instantiation, so the resource cache evicts a cell as soon as its node is freed.

### 1.5 Streaming measurements (proto/bench_stream.gd, `Engine.max_fps = 60`, tk_mat hook)

| Test | Result |
|---|---|
| `prime(0, col 420 m, vis 400 m)` (covers `tokyo_spawn()`'s 400 m search) | **0.55–0.87 s**, 16 visual + 57 collision cells, +42.6 MB |
| then up to the full 900 m radius around an anchor | +0.4–0.65 s in the background, 60 visual cells / 690 k tris, +70.7 MB total |
| Leak test: 5 teleports across the city, then unload all, ×3 | peak 127.6 MB; after unload **87.2 / 87.2 / 87.2 MB** vs 72.5 MB baseline. The +14.66 MB appears once in cycle 0 and never grows (898 loads, 898 unloads). Mechanism of the one-off: allocator pools and loader/physics-space bookkeeping, not cells; no cell node or scene survives (`live = 0`). |
| Drive: 5.0 km circle (r = 800 m) at 40 m/s (144 km/h) | **0 frames without collision under the anchor**; max 22 collision cells live, 71 visual cells (855 k tris); 360 loads, 311 unloads |
| Main-thread streamer cost per frame during the drive | **median 0.23 ms, p99 1.2 ms, p99.9 6.4 ms**; 50 of 7,540 frames over 4 ms (host load avg 3.8) |

Iterations, with the numbers that drove each one:

| Version | Collision instantiate (main thread) | Streamer frame p99 | Worst scan |
|---|---:|---:|---:|
| v1: instantiate on main thread, full scan every 0.25 s | 18–36 ms | 4.2 ms | 9.9 ms |
| v2: instantiate on `WorkerThreadPool` | ≤ 3 ms (one 9 ms outlier) | 4.2 ms | 9.9 ms |
| v3: plus incremental scan (96 cells/frame, inlined math) | ≤ 3–9 ms | **1.2 ms** | 4–7 ms (contention) |

### 1.6 GodotPhysics vs Jolt for streamed collision (proto/colcost.gd, densest cells of 9–12 k tris)

| | Threaded load | instantiate | add_child | next physics frame |
|---|---:|---:|---:|---:|
| GodotPhysics | 2–15 ms | **11–19 ms**, moved to a worker by v2 | 0 ms | 0–5 ms |
| Jolt | 2.4–5.5 ms | 0.2–1.3 ms | **10–14 ms (main thread)** | up to 29 ms on the first frame |

With GodotPhysics, the expensive shape setup happens inside `instantiate()`, so it moves off the main thread. With Jolt it happens when the body enters the space, which is always on the main thread. **For streaming, GodotPhysics gives fewer hitches.** If the team moves to Jolt for vehicle reasons, use a smaller `--col-cell` (e.g. 80 m) or `--no-building-col` plus simple building boxes to keep each add under about 3 ms.

### 1.7 Exact integration into main.gd (for the lead)

1. **Assets:**
   - Run the `rechunk.py` command in §1.3, optionally with `--strip-uv2`, then `godot --headless --path . --import`.
   - Copy `modules/world_streamer.gd` to `res://engine/world_streamer.gd` (`class_name WorldStreamer`).
   - Add to the Android preset's `exclude_filter`: `world/tokyo/b??.glb, world/tokyo/g??.glb, world/tokyo/roads/midtown_roads.glb, world/tokyo/roads/midtown_roads_col.glb`. **Keep** `world/tokyo/roads/midtown_roads_rg_*.jpg`, because the cells reference them. Keep the source glbs in the repo; they are the tool's input.
2. **New members and helpers** (next to `tokyo_mats`):
   ```gdscript
   var streamer: WorldStreamer
   var road_mats := {}
   func road_mat(src: Material) -> Material:          # same rules as city_roads() today
   	if src == null: return null
   	if road_mats.has(src.resource_name): return road_mats[src.resource_name]
   	var mt := src.duplicate() as BaseMaterial3D
   	mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
   	var nm := src.resource_name
   	mt.roughness = 0.88 if nm == "RG_Asphalt" else (0.95 if nm == "RG_Grass" else 0.75)
   	mt.metallic = 0.0
   	if nm == "RG_Concrete": mt.cull_mode = BaseMaterial3D.CULL_DISABLED
   	road_mats[nm] = mt
   	return mt
   func city_mat_hook(node_name: String, src: Material) -> Material:
   	if node_name.begins_with("Roads"): return road_mat(src)
   	return tk_mat(src.resource_name if src else "Roof")
   ```
   This also fixes a small waste: `city_roads()` currently duplicates a material per surface instead of once per name.
3. **`tokyo()`:** replace the `for t in TOKYO_TILES` loop and the `city_roads()` call with:
   ```gdscript
   	streamer = WorldStreamer.new(); streamer.name = "WorldStreamer"
   	streamer.manifest_path = "res://world/tokyo/cells/cells.json"
   	streamer.render_layers = CITY_LAYER
   	streamer.material_hook = city_mat_hook
   	add_child(streamer)
   	hospital()
   ```
   `city_roads()`, `ROAD_DISTRICTS` and `TOKYO_TILES` become unused; delete them once the build is stable.
4. **`_ready()`, Tokyo branch:** after `make_ui()` and before the two `physics_frame` awaits, add:
   ```gdscript
   		await streamer.prime(Vector3.ZERO, 420.0, 400.0)   # collision for tokyo_spawn()'s 400 m search
   ```
   After `car = make_car(...)`, add:
   ```gdscript
   		streamer.add_anchor(player, true, true)    # visuals + collision (the player is moved with the car while driving)
   		streamer.add_anchor(car, false, true)      # collision only: a parked car never loses its ground
   		streamer.end_prime()
   ```
5. **Optional safety:** in `_physics_process`, if the car is not driven and `not streamer.is_collision_ready(car.global_position)`, set `car.freeze = true`, and unfreeze when it is ready. With the car anchor this should never trigger. It covers teleports and debug.
6. Nothing else in main.gd references the tiles. I grepped for `Ground`, the tile paths and `create_trimesh`. `HOSP_POS`, the map, routing and the hospital are unaffected.

**Deviations from today's behaviour (please confirm):**
- (a) City geometry beyond ≈ 0.9–1.05 km disappears; today `visibility_range_end` is 1600 m. With `fog_density = 0.0016`, fog is 76% at 900 m and 85% at 1200 m, so the cut is mostly hidden. Setting `visual_radius = 1400` restores the old range at higher memory. A better fix is a far skyline proxy (a decimated whole-city mesh, always loaded), which I can build next.
- (b) Ground and road meshes no longer cast shadows, as the perf report recommended. If the RG_Concrete barriers need shadows, remove `"Roads"` from `shadowless_prefixes`.
- (c) Draw calls: a 900 m radius holds about 60 cells with up to 17 surfaces each, versus 97 huge surfaces today. Most cells are frustum-culled and triangles drop sharply, but the number of draws in view rises. A material atlas for the 9 facade materials (1 draw per cell) would fix this and is worth doing if a device profile shows draw-bound frames.

---

## 2. Memory / VRAM budget for a 3 GB Android phone

On a 3 GB phone, Android and resident services use about 1.2–1.6 GB. The low-memory killer typically removes a foreground game above about **0.9–1.1 GB PSS**. GPU memory counts toward it because phones have unified memory. **Target ≤ 700 MB total, with ≤ 450 MB GPU.** These limits are typical figures *(unverified)*; measure with `adb shell dumpsys meminfo <pkg>` (Graphics + GL + Native).

| Item | Now (estimate) | After plan | Basis |
|---|---:|---:|---|
| Engine, scripts, Vulkan driver, pipeline cache | 120–180 MB | 120–180 MB | 43 MB static at start headless + driver/pipelines (est.) |
| Textures | **≈ 470 MB** | **≈ 75 MB** | §3 table, mipmaps included |
| City meshes | 70–105 MB | 25–45 MB | measured 105 MB for meshes only; streamed 370–690 k tris |
| City collision | **≈ 470 MB** | 10–35 MB | measured (GodotPhysics) |
| Hospital mesh + props (537 k tris) | 35–50 MB | 35–50 MB (pack, loaded only near the hospital) | tris × ~60–90 B |
| Hospital collision (20 runtime trimeshes + 315 box bodies) | 40–70 MB | 5–10 MB (baked/simplified) | 163 k tris × 255–425 B |
| Avatar + car | 20–40 MB | 10–15 MB | |
| Render targets (e.g. 2400×1080 × 0.8, MSAA 2×, glow) + 2048² shadow map | 45–60 MB | 45–60 MB | Mobile renderer formats (est.) |
| **Total** | **≈ 1.3–1.5 GB → OOM-kill risk on 3 GB** | **≈ 330–470 MB** | |

The two items to remove are uncompressed textures and runtime trimesh collision. Together they are about 900 MB.

---

## 3. Texture compression: exact import settings per folder

Measured (my scan of all 395 texture `.import` files outside `.godot/` and `build/`): **394 use `compress/mode=0` (Lossless)**. The only exception is `world/tokyo/map2.png` (mode=2). **118 have `mipmaps/generate=false`**; with the 6 build screenshots that makes the 124 the coordinator quoted. Lossless means each texture is decoded from WebP on the CPU at load and sits in VRAM as uncompressed RGBA8.

VRAM per folder (my calculation from the image sizes; mipmaps +33%; ETC2 = 4 bpp for opaque and 8 bpp with alpha):

| Folder | Files | Now (RGBA8) | ETC2 | ETC2 with cap |
|---|---:|---:|---:|---:|
| `world/tokyo/hospital_props_*` (used) | 228 | 300.6 MB | 38.7 | 38.7 (all are already ≤ 512) |
| `models/` (avatars, car) | 32 | 132.1 | 19.7 | 6.7 at 512 |
| `tex/plateau/` (10 Color used in Tokyo; 12 NormalGL excluded) | 22 | 84.0 | 14.0 | 3.5 at 512 |
| `world/tokyo/hosp/` + `hosp/x/` | 41 | 66.8 | 16.5 | 13.5 at 1024 |
| `world/tokyo/roads/` | 7 | 16.7 | 2.1 | 2.1 |
| `models/street/` | 10 | 12.7 | 1.6 | 1.6 |
| `world/tokyo/map2.png` (3544×2943, RGB, UI) | 1 | 6.9 (already ETC2) | 6.9 | 1.7 at 2048 |
| `tex/*.png` (Haussmann, not exported) | 53 | 208.5 | – | – |

Recommended `[params]` for each `.import` (Reimport afterwards). ETC2 is the Android format: `import_etc2_astc=true` is already set, and ETC2 is mandatory on GLES3/Vulkan devices. ASTC 4×4 is chosen only when `compress/high_quality=true`; it costs 8 bpp even for opaque textures, so use it only where ETC2 artefacts are visible (signs, faces) *(engine behaviour from the earlier perf test; ASTC device coverage unverified)*.

| Folder / pattern | Settings |
|---|---|
| **All 3D textures (baseline)** | `compress/mode=2` · `compress/high_quality=false` · `mipmaps/generate=true` · `mipmaps/limit=-1` · `detect_3d/compress_to=0` (explicit, since materials are built in code) · `process/fix_alpha_border=true` |
| `tex/plateau/*_Color.jpg` | baseline + `process/size_limit=1024`. Turning on mipmaps fixes the shimmering and bandwidth issue on distant facades. |
| `world/tokyo/hospital_props_*` | baseline + `process/size_limit=512` (or 256 for small props: 38.7 → ≈ 10 MB) |
| `world/tokyo/hosp/*.jpg`, `hosp/x/*` | baseline + `process/size_limit=1024` (the two 2048 images drop to 1024) |
| `world/tokyo/hosp/{jacaranda0,jacaranda1,bush0,bush1,leaves}.*` (alpha-scissor cards) | baseline + `mipmaps/preserve_alpha_test_coverage=true` · `mipmaps/alpha_test_threshold=0.5` |
| `world/tokyo/hosp/{sign_main,sign_er,decal_logo,road_er,pict_dis,road_arrow}.png` (text, flat colours) | baseline + `compress/high_quality=true` (ASTC 4×4). If text still smears, use `compress/mode=3` (VRAM Uncompressed); these are few and small. |
| `models/*_normal*`, `*nor_gl*`, `*NormalGL*` | baseline + `compress/normal_map=1` · `process/size_limit=1024` |
| `models/*_color*`, `*_opacity*` | baseline + `process/size_limit=1024` (512 for the 4 avatars that move to the characters pack) |
| `world/tokyo/roads/*.jpg`, `models/street/*` | baseline (already mipmapped) |
| `world/tokyo/map2.png` (2D minimap) | `compress/mode=2` · `mipmaps/generate=true` (needed when zoomed out) · `process/size_limit=2048`. 6.9 → 1.7 MB VRAM. Check line legibility at zoom 1; if the road lines blur, keep full size. |
| `splash.png`, `icon.png`, fonts | unchanged (`mode=0`, no mipmaps: 2D/boot only) |
| `tex/*.png` (Haussmann) | not exported (`exclude_filter`); no change needed |
| `build/` | add `build/.gdignore` |

The perf agent's `perf/draft/set_import.py` already automates most of these settings. Check it against this table, especially the alpha-coverage and sign rows.

---

## 4. Startup time plan

Today, in order: boot splash, `environment_and_sun`, then a synchronous `tokyo()` (18 tile loads, 19 runtime trimeshes, roads), `hospital()` (20 more runtime trimeshes, 372 prop nodes, 315 bodies, 57 lights), the player, then two physics frames and the spawn ray search. The city part alone measured **8.6 s on desktop** (6.4 s of it trimesh building), about **25–45 s on a phone** (est.), plus WebP decoding of ≈ 470 MB of lossless textures and first-use shader compilation.

| Step | Change | Expected effect |
|---|---|---|
| 1 | City through `world_streamer` with baked collision (§1.7) | 8.6 s → **0.55–0.9 s** prime on desktop (≈ 2–4 s phone), done with threaded loads while frames keep rendering |
| 2 | ETC2 textures (§3) | removes the CPU WebP decode; ETC2 uploads as-is. Typically seconds on a phone *(not measured, no device)* |
| 3 | **Shader Baker** at export (4.5+ export option; reference doc says up to 20× faster startup on demos) | removes the first-frame pipeline-compile stalls on the Mobile renderer *(verify the exact preset key in the 4.8 export dialog)* |
| 4 | Hospital: same technique. Bake collision at import (`-colonly` duplicates or Advanced Import physics) instead of 20 runtime `create_trimesh_shape()` calls; load `hospital.glb` / `hospital_props.glb` with `load_threaded_request` started in `_ready()` and add them when ready (or when the player is within ≈ 600 m) | removes the second-largest sync block; the hospital fits the content-pack plan |
| 5 | Known spawn point (last saved position, or a fixed street point next to the car) instead of a 400 m ray search | prime with `col_radius = 150`: about 10 collision cells instead of 57 |
| 6 | Splash → loading screen during `await streamer.prime()` (a progress bar from `stats()`) | perceived time; the main thread stays responsive |
| 7 | Optional: `--strip-uv2` | −16 MB source glb, smaller imports, faster loads |

Target: **under 5 s to a playable city on a mid-range phone**, with the hospital streaming in afterwards.

---

## 5. Risks

1. **No device test.** All numbers are headless desktop numbers. Render-side items (draw calls, frustum culling, shadow cost, ETC2 quality, seams) need a run on an Adreno or Mali phone with the Godot monitors and `dumpsys meminfo`.
2. **Ground seams:** ground and road cells use Godot's compressed vertex format, quantised to each mesh's AABB. A vertex shared by two cells can therefore differ by a few mm. Today's 1.2 km tiles have the same issue at a coarser step. If cracks show, set `meshes/force_disable_compression=true` in the `v_*` imports (more memory). Buildings are stored uncompressed, so they are exact.
3. **Pop-in at the visual radius** (deviation (a)). Mitigations: fog, a larger radius, or a far skyline proxy.
4. **APK +19 MB** for baked collision. Offset it by excluding the source tiles and stripping UV2. `--no-building-col` plus simple boxes would make it ≈ 3 MB, but building collision would become approximate.
5. **Jolt switch.** If the team enables Jolt (faster bulk build, less memory), streamed collision moves 10–14 ms per dense cell onto the main thread (§1.6). Re-tune `--col-cell` first.
6. **Big building groups:** 5 groups wider than 375 m were split per triangle and can show a straight cut at the visual radius edge.
7. **Re-running the tool** after the tiles change regenerates all 823 files and `cells.json`. Commit them as a set, and never hand-edit the cells.
8. The +14.66 MB one-off after the first full unload is bounded (no growth over 3 cycles) but not attributed to a specific subsystem. Rerun `bench_stream.gd` after engine upgrades.
9. A process was OOM-killed on this machine during my run (not one of my Godot runs, which were finished by then). Other agents share the box, so keep `worker_pool/max_threads` low for headless imports here.

---

## 6. Files

- `/home/claude/agents/engine/modules/world_streamer.gd`: the module to integrate.
- `/home/claude/agents/engine/tools/rechunk.py`: chunking tool with `--verify`.
- `/home/claude/agents/engine/tools/glbstat.py`: glb statistics.
- `/home/claude/agents/engine/proto/`: minimal copy (city tiles, roads, plateau Color textures, generated `world/tokyo/cells/`), plus the benches `bench_baseline.gd`, `bench_stream.gd`, `colcost.gd` and `check_cells.gd`. Reproduce with:
  `cd /home/claude/agents/engine/proto && nice -n 10 /home/claude/godot/Godot_v4.8-stable_linux.x86_64 --headless --path . --script res://bench_stream.gd`

Next steps I can take: build the far skyline proxy, apply the same baked-collision and threaded-load treatment to the hospital, or write a GUT/headless regression test from `bench_stream.gd` (leak cycle plus 0-missing-collision drive) for CI.
