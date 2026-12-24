# Madinati3D: APK size and performance audit, plus in-game content download design

Date: 2026-12-22. Scope: `build/Madinati3D-test-v0.35.apk` (190.9 MB file, 181 MB of zip data), project `/home/claude/godot/game`, `main.gd` (1,367 lines).
I changed nothing outside `/home/claude/agents/perf/`. I did not rebuild the APK or run an export. I ran Godot headless three times for small checks only: importing 7 sample textures in a scratch project (`perf/imptest`), parsing the draft script, and running the loader end to end against a local server (`perf/loadtest`).

Tools I wrote (all in `perf/tools/`): `apkmap.py` maps APK entries back to source files. `estimate.py` estimates sizes and VRAM per group. `glbinfo.py` reads GLB statistics. `rscc.py` decompresses Godot `.scn` files. `range_server.py` is the test server.
Drafts (in `perf/draft/`): `content_loader.gd`, `make_manifest.py`, `set_import.py`, `export_presets.proposed.cfg`.
Data: `perf/orphan_textures.txt` lists 107 unused extracted textures.

---

## 0. Summary

| | Now | After plan (recommended) |
|---|---|---|
| Base APK | **191 MB** | **≈ 80 MB** with the full city in the base. About 70 MB after the tile UV2 strip and a custom template. About 50 MB if most building tiles also move to a pack. |
| Hospital pack (download) | – | ≈ 47 MB .pck / **≈ 38 MB zip** (props textures at 512 for big props and 256 for small ones). About 24 MB zip if all props are capped at 256. |
| Characters pack (4 extra avatars) | – | ≈ 20 MB / **≈ 14 MB zip** |
| Texture VRAM at runtime (Tokyo + hospital) | **≈ 440 MB** (everything is stored uncompressed RGBA in VRAM) | **≈ 70–75 MB** (ETC2) |
| Rendered triangles near the hospital | props alone **2.05 M** (+ up to 1.1 M of city, + shadow passes) | goal < 600 k |

The three main causes:
1. **All 475 textures are imported as "Lossless"** (`compress/mode=0`, `vram_texture=false`). On disk they are WebP-lossless. The 213 small JPEGs embedded in `hospital_props.glb` (8.7 MB) grew to **44 MB**, and they go to the GPU uncompressed (≈ 280 MB VRAM for the props alone).
2. **107 stale extracted textures** (`world/tokyo/hospital_props_Image_*_NNN.*` and others) are left over from older reimports. Nothing references them, but `all_resources` still exports them: **15 MB**.
3. **Everything ships in the APK**: the hospital interior and props (64 MB) and 5 avatars when only one is used at a time (20.5 MB extra).

---

## 1. Size audit

### 1.1 APK composition (v0.35, compressed bytes inside the zip)

| Part | MB in APK | Notes |
|---|---:|---|
| `assets/.godot/imported/*.ctex` (404 textures) | **98.9** | All are DataFormat 2 (WebP lossless), RGB8/RGBA8. Stored uncompressed in the zip (the Android exporter stores assets as-is). zlib would only gain 1%. |
| `assets/.godot/imported/*.scn` (26 meshes) | **57.2** | Already RSCC/zstd-compressed by Godot. |
| `lib/arm64-v8a/libgodot_android.so` | 22.4 (62.2 raw) | Stock release template, arm64 only (good). |
| classes.dex + res + kotlin + misc | 2.4 | |
| fonts, gdc, splash/icon png | 0.7 | |
| **Total** | **181** (190.9 MB file) | `raw.apk` and `al.apk` are the same build before signing and alignment |

### 1.2 APK bytes by content group (from `tools/apkmap.py` / `estimate.py`)

| Group | Files | MB now | MB as ETC2 | ETC2, max 256 px | VRAM now | VRAM ETC2 |
|---|---:|---:|---:|---:|---:|---:|
| hospital_props textures, used | 212 | 44.3 | 41.3 | 10.4 | 279 | 41 |
| City building tiles `b00..b22.glb` | 9 | 34.9 | 34.9 | – | – | – |
| Extra avatars rb_04/06/16/17 (glb + tex) | 22 | 20.5 | 19.9 | 2.4 | 96 | 19 |
| **hospital_props orphan textures** | **107** | **15.0** | – | – | – | – |
| hospital_props.glb mesh (.scn) | 1 | 9.3 | 9.3 | – | – | – |
| `tex/plateau/*_Color.jpg` (city facades) | 10 | 6.9 | 4.8 | – | 38 | 4.8 |
| `world/tokyo/hosp/*` (hospital material textures) | 40 | 6.6 | 11.9* | – | 63 | 12 |
| City ground tiles `g00..g22.glb` | 9 | 5.9 | 5.9 | – | – | – |
| Default avatar rb_12 | 5 | 4.4 | 4.3 | – | 21 | 4 |
| hospital.glb mesh | 1 | 4.0 | 4.0 | – | – | – |
| car_logan (glb + 10 PNG) | 11 | 3.1 | 5.4* | – | 15 | 3.7 |
| map.png (2363×1962) + splash + font + icon | 4 | 1.3 | keep | – | 21 | – |
| **Sum of imported assets** | | **156.2** | | | **≈ 674 MB** (all) / **≈ 440 MB** loaded together | **≈ 105 / 70** |

\* Flat-colour signs and PNG car textures are smaller as lossless WebP than as ETC2. Keep the signs and the map lossless (`set_import.py` does this). The car is still worth converting to ETC2 for VRAM.

### 1.3 Project source by type (excluding `.godot/` and `build/`)

| Type | Files | MB |
|---|---:|---:|
| Meshes (.glb) | 30 | 135.9 |
| Textures (png/jpg) | 469 | 89.5 |
| Fonts | 1 | 0.24 |
| Scripts | 1 (`main.gd`) | 0.08 |
| Audio | 0 | 0 |

Other folders: `.godot/imported` is 202 MB. `build/` holds 2.9 GB of 27 old APKs. These are not exported because of `exclude_filter build/*`, but Godot still imports the six screenshots in `build/` (they have `.import` files). Adding `build/.gdignore` stops that.

### 1.4 Top 40 biggest assets, by MB they occupy inside the APK

| # | MB | Source | Type |
|---:|---:|---|---|
| 1 | 11.55 | world/tokyo/b01.glb (320 k tris, 500 k verts) | mesh |
| 2 | 9.28 | world/tokyo/hospital_props.glb (374 k tris, 372 nodes) | mesh |
| 3 | 5.78 | world/tokyo/b00.glb | mesh |
| 4 | 5.24 | world/tokyo/b02.glb | mesh |
| 5 | 4.75 | world/tokyo/b11.glb | mesh |
| 6 | 3.99 | world/tokyo/hospital.glb (163 k tris, 225 surfaces) | mesh |
| 7 | 3.66 | world/tokyo/b12.glb | mesh |
| 8 | 2.73 | world/tokyo/b21.glb | mesh |
| 9 | 1.81 | world/tokyo/g20.glb | mesh |
| 10 | 1.69 | models/car_logan.glb | mesh |
| 11 | 1.62 | models/rb_06_m011_opacity_color.png | texture |
| 12 | 1.35 | models/rb_12_m007_body_normal.png | texture |
| 13 | 1.34 | models/rb_04_m006_body_normal.png | texture |
| 14 | 1.33 | models/rb_04_m006_opacity_color.png | texture |
| 15 | 1.26 | models/rb_17_m022_head_normal.png | texture |
| 16 | 1.25 | models/rb_17_m022_body_normal.png | texture |
| 17 | 1.18 | models/rb_12_m007_body_color.jpg | texture |
| 18 | 1.16 | world/tokyo/g10.glb | mesh |
| 19 | 1.13 | models/rb_06_m011_body_normal.png | texture |
| 20 | 1.11 | tex/plateau/Asphalt012_Color.jpg (no mipmaps) | texture |
| 21 | 1.10 | models/rb_06_m011_head_normal.png | texture |
| 22 | 1.06 | models/rb_17_m022_body_color.jpg | texture |
| 23 | 0.98 | models/rb_16_m019_body_normal.png | texture |
| 24 | 0.98 | models/rb_16_m019_body_color.jpg | texture |
| 25 | 0.97 | models/rb_16_m019_head_normal.png | texture |
| 26 | 0.96 | models/rb_04_m006_head_normal.png | texture |
| 27 | 0.95 | models/rb_06_m011_body_color.jpg | texture |
| 28 | 0.95 | world/tokyo/hosp/x/photos.jpg | texture |
| 29 | 0.90 | tex/plateau/Facade017_Color.jpg | texture |
| 30 | 0.88 | models/rb_04_m006_body_color.jpg | texture |
| 31 | 0.88 | models/rb_06_m011_head_color.jpg | texture |
| 32 | 0.87 | models/rb_04_m006_head_color.jpg | texture |
| 33 | 0.87 | tex/plateau/Facade022A_Color.jpg | texture |
| 34 | 0.87 | models/rb_16_m019_head_color.jpg | texture |
| 35 | 0.85 | models/rb_12_m007_head_normal.png | texture |
| 36 | 0.85 | models/rb_17_m022_head_color.jpg | texture |
| 37 | 0.83 | world/tokyo/map.png (2363×1962, the only texture over 2k) | texture |
| 38 | 0.80 | world/tokyo/hosp/asphalt.jpg | texture |
| 39 | 0.79 | models/rb_12_m007_head_color.jpg | texture |
| 40 | 0.77 | world/tokyo/b22.glb | mesh |

The hospital_props textures do not appear one by one because each is only 0.2–0.5 MB. There are 319 of them, though, and they total **59 MB** (44 MB used + 15 MB orphans).

### 1.5 Texture import settings (475 texture `.import` files)

- `compress/mode=0` (Lossless) on **all 475**. Nothing is VRAM-compressed, even though `import_etc2_astc=true` is set. `detect_3d/compress_to=1` never applied because every material is built in code at runtime, so the editor never "detects" 3D use.
- `process/size_limit=0` everywhere. The only texture over 2k is `map.png` (2363×1962, non-power-of-two, no mipmaps, ≈ 18.5 MB VRAM as RGBA). Most textures are 512 px (346) or 1024 px (44).
- **124 textures have `mipmaps/generate=false`**. These include all of `tex/plateau/*` (the city facades, roofs and ground) and all 40 textures in `world/tokyo/hosp/*`. The materials request `TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC`, but without mipmaps distant facades shimmer and the GPU fetches full-resolution texels across the whole city. This is a performance and visual bug.
- Measured on 7 sample textures with the Godot 4.8 importer (scratch project `perf/imptest`):

| Mode | Disk | Zipped (zstd) | VRAM | Notes |
|---|---:|---:|---|---|
| Lossless (current) | 7.49 MB | 7.46 | RGBA8, ×4–8 vs ETC2 | slow WebP decode at load |
| Lossy WebP q0.8 | 1.73 MB | 1.73 | RGBA8 (same as now) | small download, but VRAM stays huge |
| **VRAM Compressed (ETC2)** | 5.17 MB | **3.53** | **4–8 bpp** | Android ships only the `.etc2.ctex` variant (ASTC is only used with high_quality=true) |
| Basis Universal (UASTC) | 5.35 MB | 5.35 | transcoded to ETC2/ASTC | RDO 2.0 only saved 10–15%; transcode cost at load |

  **Decision:** use ETC2 for all 3D textures. VRAM drops about 6×, there is no decode stall at load, and the file shrinks a further ~30% inside a zip pack. Disk size stays roughly flat (−31% vs lossless on the sample, but about the same for 512 px RGBA and normal maps). The real disk savings come from moving content into packs, deleting orphans and capping sizes.
- Normal maps are not flagged (`compress/normal_map=0` means auto). With ETC2, set `normal_map=1` for `*_normal*` and `*nor_gl*` so they get RG/EAC encoding. `set_import.py` does this.

### 1.6 export_presets.cfg

- One preset "Android": arm64-v8a only (good), `export_filter="all_resources"`, `gradle_build=false`, `package/signed=false` (signed afterwards by `sign_apk.py`).
- The `exclude_filter` already drops the dead Algiers-street content (`haussmann_*`, `library.glb`, `maqam.glb`, `tex/*.png`, the plateau normal maps, `PavingStones070_*`). The APK confirms none of these are inside. In `main.gd` they are only reachable when `WORLD != "tokyo"`, and `WORLD` is a const set to `"tokyo"`.
- **There is no `permissions/internet=true`.** The in-game downloader needs it, otherwise every HTTPRequest fails on device.
- There is no texture-format option for Android. ETC2 is implied once textures are VRAM-compressed.

### 1.7 Waste found

| Waste | MB in APK | Evidence |
|---|---:|---|
| 107 orphan extracted textures from old reimports of hospital_props.glb | **15.0** | I decompressed the current `.scn` (RSCC/zstd) and checked it for each file name and uid; 107 of 319 are never referenced. List: `perf/orphan_textures.txt`. The `.scn` in the APK is byte-identical to the one in `.godot/imported/`. |
| Duplicate textures | ≈ 1 | 62 groups of identical source images, almost all inside the orphan set. In the current glb, 213 embedded images contain 209 unique ones. |
| `world/tokyo/hosp/grass2.jpg` | < 0.3 | Not referenced in `main.gd`. |
| UV2 (`TEXCOORD_1`) in every city tile | ≈ 4–6 | The tiles only use UV1 (`tk_mat`). UV2 is only needed for lightmaps. |
| Uncompressed PNG/JPEG sources inflated to lossless WebP | — | See §1.5. hospital_props JPEGs are 62 KB each as source and ≈ 0.5 MB each in the APK. |
| 4 avatars that are never loaded unless the player cycles characters | 20.5 | `CHARS` array; `set_model()` loads one at a time. |
| Screenshots in `build/` imported into `.godot` | 0 (not exported) | Only editor clutter; add `build/.gdignore`. |

---

## 2. Top savings, ranked by MB saved (with risk)

| # | Action | Base APK saving | Risk | Effort |
|---:|---|---:|---|---|
| 1 | Move the **hospital** (hospital.glb + hosp/* + hospital_props.glb + its textures) into the `hospital` pack | **−64 MB** (incl. the 15 MB of orphans if they are not deleted first) | Low. `hospital()` and `hospital_props()` already return early when the file is missing. | Loader + 3 small `main.gd` hooks |
| 2 | Move the 4 extra avatars into the `characters` pack | **−20.5 MB** | Low. Guard `CHARS` with `ResourceLoader.exists`. | Small |
| 3 | Delete the 107 orphan textures (move them to `/home/claude/godot/unused/`) | **−15 MB** (also keeps them out of the pack) | Very low (verified unreferenced) | Minutes |
| 4 | Props textures: cap at 256 px for small props and 512 for large ones (they disappear at 70 m anyway) | 0 base / **−15 to −30 MB of pack** | Low (props are only seen close up) | `set_import.py` rule |
| 5 | Strip UV2 from the city tiles (Blender or gltf script), or set tile import `light_baking=0` if UV2 is then dropped (verify) | **−4 to −6 MB** | Low | Small |
| 6 | Custom Android export template (`production=yes optimize=size lto=full` + build profile without unused classes: OpenXR, navigation, CSG, GridMap, WebRTC, etc.) | **−6 to −9 MB** (lib 22 → ≈ 14 MB in the zip) | Medium (features must be tested; takes hours to compile on 2 cores) | Large |
| 7 | Simplify the PLATEAU building tiles (e.g. `gltfpack -si 0.5 -noq` or Blender Decimate on b00/b01/b02/b11) | **−10 to −15 MB**, and halves city GPU cost | Medium (visual check) | Medium |
| 8 | Option "minimal base": keep only the ground tiles and the centre building tile in the base, put the other 8 building tiles in a `city` pack | additional **−30 MB** → base ≈ 50 MB | Medium. First launch shows an empty city until download, which is poor UX. | Small |
| 9 | ETC2 for all 3D textures | ≈ 0 on disk (±), **−370 MB VRAM**, −30% on zipped downloads | Low/Medium (normal-map look; check banding on the sky and signs) | `set_import.py` + reimport |

---

## 3. Performance findings (main.gd + project.godot), ranked by impact

**P1: texture memory and bandwidth (critical on mid-range).** About 440 MB of uncompressed RGBA textures are resident in the Tokyo world: hospital props alone take 279 MB, `map.png` 18.5 MB. On 4–6 GB phones this risks OOM kills, thermal throttling and long load hitches, because every WebP is decoded on the CPU at load. In addition, the city facades and hospital textures have **no mipmaps**, which means maximum bandwidth plus shimmering.
→ ETC2 + mipmaps on (`set_import.py`). Expect ≈ 70–75 MB VRAM, faster loading and better image stability.

**P2: hospital props draw calls and triangles.** `hospital_props.glb` has 372 MeshInstance3D nodes, 666 surfaces and **2.05 M triangles counting all instances**. Examples: street lamps at 12 k tris × 23, `Cube.1387` 3.3 k × 42, `Plane.244` 10.5 k × 13. All of it is visible up to 70 m (`visibility_range_end = 70`), and every prop casts sun shadows by default into **2 shadow splits**. Near the hospital that means roughly 666 opaque draws plus up to about 1,300 shadow draws.
→ (a) Size-based visibility: `end = clamp(aabb_size * 12, 12, 70)`. Small items vanish at 12–25 m.
→ (b) `cast_shadow = OFF` for props with an AABB under about 1.5 m, and for everything inside the building, where the shell already shadows it.
→ (c) Instance repeated meshes. 60 unique meshes are used 6× on average; use one `MultiMeshInstance3D` per (mesh, material) for the non-animated ones, and keep the 28 `SD_` doors and `Roll_1` as nodes.
→ (d) Decimate the worst assets offline (the street lamps and arm-rest chairs are 10–19 k tris each).
→ (e) Hide the whole interior (In_*, props, lights) unless the player is inside the hospital AABB or within about 25 m of an entrance.

**P3: city tiles are one giant mesh each.** b00..b22 are 100–320 k tris per tile (966 k buildings + 152 k ground in total), with 9 surfaces each and `visibility_range_end = 1600`, so they are effectively always drawn. Because each tile is a single mesh, frustum culling, shadow culling and occlusion culling cannot cut anything inside a tile. Every tile that touches the 60 m shadow volume is re-rendered whole into each shadow split. The ground tiles also cast shadows for no benefit.
→ `cast_shadow = OFF` on `g*` tiles (one line in `tokyo()`).
→ Split the tiles into chunks of about 100 m, or one per building block, offline in Blender. Then add visibility ranges (500–800 m) and fog to hide the cut.
→ Simplify (§2 #7).

**P4: runtime trimesh collision of 1.1 M triangles.** `tokyo()` calls `mesh.create_trimesh_shape()` on every tile. That is 18 concave shapes holding about 1.1 M tris, plus 20 trimesh bodies for hospital.glb. The BVH is built at startup on a phone CPU, which means several seconds of load and tens of MB of RAM.
→ Bake collision offline: use simplified collision meshes with the `-col`/`-colonly` node suffix or "Physics" in Advanced Import. Use trimesh for the ground and boxes or convex shapes per building.
→ Set `physics/3d/physics_engine="Jolt Physics"` explicitly. It is faster for many static shapes; test VehicleBody3D with it.

**P5: 57 OmniLights in the hospital** (from the `L_*` markers: range 6–10 m, energy 0.8–1.4). Shadows are off and distance fade starts at 35 m, both good. However, the Mobile renderer applies at most 8 omni lights per mesh instance. Large interior meshes such as `In_Lobby` (20 surfaces) and the corridors span more than 8 lights, so some lights are dropped and pop in or out, while each applied light adds per-pixel cost.
→ Option A (best): bake a `LightmapGI` for the interior. The Mobile renderer supports it, the bake ships inside the hospital pack, and the realtime lights can be removed except for 4–6 near the entrance.
→ Option B: cut the In_* meshes per room so each instance touches 8 lights or fewer, and enable lights only while the player is inside, as in P2(e).

**P6: duplicated per-frame work.** `hosp_door_update`, `barrier_update`, `props_update` and the lift-menu check run in **both `_physics_process` and `_process`**. The doors, barrier and roll door therefore animate about 2× faster than written, and the work is doubled; keep them in `_process` only. `OS.get_cmdline_user_args()` is called every physics tick (`"--drive" in …`), which allocates an array each time; cache it in `_ready`. `ui.queue_redraw()` redraws the whole custom HUD every frame (minimap, `Geometry2D.intersect_polygons` for the hospital footprint, strings); redraw the minimap at about 15 Hz in its own Control. `fps_label` re-shapes text every frame; update it twice a second. These are minor individually but are free CPU wins.

**P7: physics body count.** About 315 `StaticBody3D` box bodies for props: 372 nodes, minus 28 skipped, 28 swing doors and the roll door. Each prop gets its own body.
→ One StaticBody3D per room (or one for all props) with many CollisionShape3D children. Skip collision for small props under about 0.4 m (cups, lamps on desks).

**P8: render settings (project.godot).** MSAA 2× (`msaa_3d=1`), `scaling_3d/scale=0.8` (bilinear), directional shadow 2048 at 16 bit with 2 splits at 60 m, soft-shadow quality 1, glow, fog and AgX tonemapping. These are reasonable for mid-range on the Mobile renderer, where MSAA is cheap on tiled GPUs.
→ Add a low/medium/high quality setting. Low means scale 0.7, glow off, 1 split (orthogonal) at 40 m, shadow size 1024, and no anisotropic filtering.
→ Add a simple dynamic-resolution loop: if the frame time stays above 18 ms for 2 s, lower `scaling_3d_scale` by 0.05, down to 0.6.
→ `mesh_lod/lod_change/threshold_pixels=2.0` is twice the default and makes LOD more aggressive. If LOD is re-enabled, go back to 1.0.

**P9: LOD (auto LOD is now off for hospital*.glb).** The Mobile/Vulkan issue was thin slabs being decimated away. Safe alternatives:
1. Rely on visibility ranges as manual HLOD (P2a and P2e). This has no mesh changes and no risk.
2. Re-enable `generate_lods` only for the high-poly props: in Advanced Import → Meshes, set it per mesh for lamps, chairs and plants, and never for the hospital shell, floors or walls. Keep `threshold_pixels=1.0`.
3. For the shell, author one simple far mesh (boxes plus a facade texture) and swap it at about 90 m with `visibility_range_begin/end`, as the old Haussmann code did (`near`/`far` at 45 m).
4. Never auto-LOD meshes whose surfaces are thinner than about 10 cm. Merge thin slabs into thicker boxes in Blender.

**P10: occlusion culling is not used** (no `OccluderInstance3D`, and `rendering/occlusion_culling/use_occlusion_culling` is not set). It would help street-level views and the hospital interior a lot, but only once the tiles are chunked (P3). Enable it, then add `BoxOccluder3D`s from code for the hospital walls and floors, plus baked occluders for the chunked city. The CPU raster cost is fine on arm64.

**Draw-call estimate (worst case, standing at the hospital entrance):**

| Source | Draws |
|---|---:|
| City (about 6 tiles in view × 9 surfaces, + ground) | ≈ 60 |
| hospital.glb (Hospital 21 + Ext 16 + In_* ≈ 180 within 90 m + doors) | ≈ 225 |
| Props (within 70 m) | ≈ 666 |
| Car, character, sky, HUD | ≈ 40 |
| Shadow passes (2 splits; everything casts) | ≈ 1,000+ |
| **Total** | **≈ 2,000 per frame** |

The target for 60 fps on Adreno 6xx or Mali-G57-class GPUs is about 300–600. P2 + P3 + P5 bring this to roughly 400–500.

---

## 4. In-game content download design

### 4.1 Hosting: public GitHub repository `dranis-crypto/madinati3d-content`, with Releases

- GitHub's limits for release assets: [each file in a release must be under 2 GiB, up to 1000 assets per release, and there is no limit on total size or bandwidth](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).
- Files committed to the repo itself are limited: [a warning above 50 MiB, a block above 100 MiB, browser uploads at most 25 MiB, and repositories should ideally stay under 1 GB](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github). GitHub also [recommends releases for distributing large binaries](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github). **Use Releases, not raw files.**
- I checked behaviour with a public release asset: `…/releases/download/<tag>/<file>` returns a 302 to `release-assets.githubusercontent.com`, which **honours `Range:` (HTTP 206)**. `…/releases/latest/download/<file>` redirects to the newest non-prerelease tag. The game therefore uses a fixed manifest URL: `https://github.com/dranis-crypto/madinati3d-content/releases/latest/download/manifest.json`.
- The repo is public, so anyone can download the packs. They contain nothing that isn't in the APK today; never put keys in them.
- Each content release is a tag such as `content-3`. The release assets are `hospital-3.zip`, `characters-1.zip` and `manifest.json`. Old releases stay up, so older app versions keep working.

### 4.2 Pack format

- Packs are exported with `godot --export-pack <preset> out.zip`. The `.zip` extension produces the ZIP format, which `ProjectSettings.load_resource_pack()` mounts directly. I verified this end to end in the test below. Compared with `.pck`, ETC2 data shrinks about 25–30% in the zip, so downloads are smaller, and no extra decompression code is needed.
- Use the same Godot version (4.8) and `platform="Android"` presets so the packs contain the same ETC2 `.ctex` files and `.import` remaps. The manifest's `engine` field enforces this.
- For updates, the simplest approach is to re-publish the full pack (`hospital-4.zip`). For bigger packs later, `godot --export-patch <preset> patch.zip --patches base.zip` exports only the changed files, which can be listed in the manifest after the base pack with `"requires": ["hospital"]`. Mount order equals manifest order, and `replace_files=true` lets patches override.

### 4.3 manifest.json

```json
{"format": 1, "engine": "4.8", "min_app_code": 36,
 "packs": [
  {"name": "hospital", "version": 3, "title_ar": "المستشفى", "file": "hospital-3.zip",
   "size": 39812345, "sha256": "…", "requires": [],
   "url": "https://github.com/dranis-crypto/madinati3d-content/releases/download/content-3/hospital-3.zip"},
  {"name": "characters", "version": 1, "title_ar": "الشخصيات", "file": "characters-1.zip", "size": 14500000, "sha256": "…", "requires": [], "url": "…"}
 ]}
```
It is generated by `perf/draft/make_manifest.py <dist_dir> <tag>`, which computes size and sha256 and rejects files of 2 GiB or more.

### 4.4 Client: `perf/draft/content_loader.gd` (autoload `Content`)

- **Boot:** `await Content.mount_installed()` runs before `tokyo()`. It reads `user://content/installed.json`, size-checks each pack and calls `load_resource_pack()`. A damaged or missing pack is dropped so it gets re-downloaded.
- **Check:** `check_updates()` fetches the manifest. It rejects a manifest with the wrong `format` or `engine`. If `min_app_code > APP_CODE` it shows "update the app" in Arabic. Otherwise it emits `updates_available(packs, bytes)`.
- **Download:** `download(["hospital"])` first resolves `requires` and checks free space (`DirAccess.get_space_left()` must be at least 1.2× the size). It then downloads in **4 MB `Range` chunks** appended to `<file>.part`, so the download **resumes** after a crash, app kill or network loss. Failures are **retried** with backoff at 2/4/8/16/30 s, up to 6 times. If a server ignores Range, the loader falls back safely. After the last chunk it runs a streaming **SHA-256** check (`HashingContext`, yielding to the UI), does an atomic rename, mounts the pack and deletes the previous version's file. `HTTPRequest.use_threads = true`.
- **Update of an already-mounted pack:** resources may already be cached, so the loader mounts the new pack and asks the player to restart ("أعد تشغيل اللعبة لتطبيقه").
- **Arabic UI:** the `ContentUI` CanvasLayer uses the IBM Plex Sans Arabic font with RTL labels and a progress bar filling right to left. Its strings:
  - offer: "محتوى جديد: المستشفى" and "حجم التنزيل: 38.0 م.ب، يُنصح باستخدام شبكة Wi-Fi"
  - buttons: "تنزيل" / "لاحقاً"
  - progress: "جارٍ التنزيل… 45٪ (17.1 / 38.0 م.ب)"
  - failure: "فشل التنزيل. سيُستأنف من حيث توقف عند إعادة المحاولة" with the button "إعادة المحاولة"
  - other errors: no space, corrupt file, server unreachable
  - done: "اكتمل التنزيل ✓"
- **Tested:** the script parses on Godot 4.8. I ran it end to end headless against a local Range server that injects one 503 error. Result: manifest fetched, 3 chunks downloaded, the one failure retried, SHA-256 verified, the zip mounted, and `res://hello_pack.txt` (Arabic text) read back from the pack. A second run mounted the pack from `user://` at boot and found 0 updates. **Not tested yet:** an Android device, and the real GitHub redirect combined with Range from inside Godot (curl confirms GitHub supports it).

### 4.5 Base APK vs packs

| Content | Where | Why |
|---|---|---|
| Engine, `main.gd`, UI, font, splash, map.png/json | **Base** | Needed to start, and to work offline |
| City tiles `b*`/`g*` + `tex/plateau` (city core) | **Base** (option: 8 building tiles → `city` pack) | A playable city on first launch |
| Default player avatar rb_12, car_logan | **Base** | Core gameplay |
| hospital.glb, `world/tokyo/hosp/*`, hospital_props.glb + its textures | **`hospital` pack** | 64 MB today; only needed when visiting. Later: split the exterior shell (about 2–3 MB) back into the base so the building is visible before download. |
| rb_04 / rb_06 / rb_16 / rb_17 | **`characters` pack** | Optional cosmetics |
| Future buildings (school, police, mosque…) | One pack each | Keeps the base flat and updates small |

**Changes needed in `main.gd` (not applied):**
1. In `_ready()`, add `await Content.mount_installed()` before `tokyo()`. Afterwards run `Content.check_updates()` without awaiting it.
2. In `tokyo()`, call `hospital()` only if `Content.has_pack("hospital")`. Otherwise show the POI and, when the player comes within about 60 m of `HOSP_POS`, call `ContentUI.ask(["hospital"])`. On `pack_ready("hospital")`, call `hospital()`; it only creates nodes, so it is safe at runtime.
3. Filter `CHARS` with `ResourceLoader.exists()`. The character-switch button offers the `characters` pack when it is missing.
4. Add `[autoload] Content="*res://content_loader.gd"` to project.godot and `permissions/internet=true` to the preset.

### 4.6 Build recipe (exact commands; run by the build owner, since I did not run them)

```bash
GODOT=/home/claude/godot/Godot_v4.8-stable_linux.x86_64
cd /home/claude/godot/game

# 0) hygiene: orphans out of the project, stop importing build/ screenshots
mkdir -p /home/claude/godot/unused/props_orphans
while read f; do mv "$f" "$f.import" /home/claude/godot/unused/props_orphans/; done < /home/claude/agents/perf/orphan_textures.txt
touch build/.gdignore
mv world/tokyo/hosp/grass2.jpg* /home/claude/godot/unused/

# 1) texture import settings: ETC2 + mipmaps + size caps (dry run first), then reimport (~15-30 min on 2 cores)
python3 /home/claude/agents/perf/draft/set_import.py . --dry-run | tail -1   # expect "414 files would change"
python3 /home/claude/agents/perf/draft/set_import.py .
nice -n 10 $GODOT --headless --path . --import

# 2) presets + loader
cp /home/claude/agents/perf/draft/export_presets.proposed.cfg export_presets.cfg
cp /home/claude/agents/perf/draft/content_loader.gd content_loader.gd
printf '\n[autoload]\n\nContent="*res://content_loader.gd"\n' >> project.godot
#    + the 3 main.gd hooks of §4.5

# 3) base APK (same pipeline as today: export unsigned -> align -> sign)
nice -n 10 $GODOT --headless --path . --export-release "Android" build/raw.apk
python3 ../zipalign.py build/raw.apk build/al.apk
python3 ../sign_apk.py build/al.apk build/Madinati3D-test-v0.36.apk ../keys
unzip -l build/Madinati3D-test-v0.36.apk | grep -cE 'hospital|/hosp/|rb_0[46]|rb_1[67]'   # expect 0

# 4) content packs (ZIP format) + manifest
mkdir -p build/packs
nice -n 10 $GODOT --headless --path . --export-pack "pack_hospital"   build/packs/hospital-1.zip
nice -n 10 $GODOT --headless --path . --export-pack "pack_characters" build/packs/characters-1.zip
unzip -v build/packs/hospital-1.zip | grep -c Defl          # check entries are deflated
unzip -l build/packs/hospital-1.zip | grep -E '\.gd|main' # expect nothing (no scripts in packs)
python3 /home/claude/agents/perf/draft/make_manifest.py build/packs content-1 --min-app-code 36

# 5) publish (owner, outward-facing): public repo + release with packs + manifest
gh repo create dranis-crypto/madinati3d-content --public --description "Madinati3D content packs"
gh release create content-1 build/packs/hospital-1.zip build/packs/characters-1.zip build/packs/manifest.json \
   -R dranis-crypto/madinati3d-content --title "Content 1" --notes "hospital 1, characters 1"

# 6) later update of one pack: bump the number, re-export, new manifest, new release (latest/ moves automatically)
nice -n 10 $GODOT --headless --path . --export-pack "pack_hospital" build/packs/hospital-2.zip
#   optional delta instead:  $GODOT --headless --path . --export-patch "pack_hospital" build/packs/hospital_patch-2.zip --patches build/packs/hospital-1.zip
```

### 4.7 Estimated result

| Build | Contents | Size |
|---|---|---:|
| v0.35 today | everything | 191 MB |
| **Base v0.36 (recommended)** | engine+dex 24.8 + city tiles 40.8 + facades (ETC2 + mips) ≈ 5.5 + rb_12 4.3 + car ≈ 5 + map/splash/font 1.3 | **≈ 82 MB (call it 80)** |
| + strip tile UV2, custom template | | ≈ 68–72 MB |
| Minimal base (8 building tiles in `city` pack) | | ≈ 50 MB |
| `hospital` pack | scn 13.3 + props tex (512/256 mix) ≈ 26 + hosp tex ≈ 8 | ≈ 47 MB pck / **≈ 38 MB zip** |
| `characters` pack | 4 avatars, 1024 px ETC2 | ≈ 20 MB / **≈ 14 MB zip** |

---

## 5. Step plan

1. **Hygiene (30 min, no risk):** move the orphans and `grass2.jpg` to `unused/`, add `build/.gdignore`, and add `permissions/internet=true`. Result: about −15 MB, so 191 → about 176 MB.
2. **Textures (1–2 h incl. reimport):** run `set_import.py`, which sets ETC2, mipmaps, `normal_map=1` and caps of 512 for props and 1024 for characters. Then test on a device: VRAM in the Godot monitor and debugger, how normal maps look, and the signs.
3. **Content packs (½–1 day):** add the `content_loader.gd` autoload, the 3 `main.gd` hooks and the export presets. Export the base APK and the packs, check them with `unzip -l`, publish a pre-release to the GitHub repo and test the download over 4G and Wi-Fi, including a kill mid-download (resume) and airplane mode (retry). Result: base ≈ 80 MB.
4. **Quick perf wins (½ day):** remove the duplicated updates from `_physics_process` (P6); `cast_shadow` off for ground tiles, interior meshes and small props; size-based prop visibility; gate the interior and lights on the player being inside; one StaticBody for the props; cache the cmdline args; throttle the minimap redraw.
5. **Medium perf work (2–4 days):** precomputed simplified collision (P4), MultiMesh for repeated props (P2c), LightmapGI for the interior (P5), quality presets plus dynamic resolution (P8), per-mesh LOD for the heavy props only (P9).
6. **Structural (1–2 weeks, optional):** chunk and simplify the city tiles with occlusion culling (P3, P10); split the hospital shell into the base; build a custom export template (−6 to −9 MB).

### Risks and open points
- The exact behaviour of `include_filter` and `export_files` for the "resources" pack presets should be checked once with `unzip -l` after the first `--export-pack` (step 4 of the recipe). If extracted textures are missing, add `world/tokyo/hospital_props_*` to `include_filter`.
- After switching to ETC2, the orphan detection must be redone if hospital_props.glb is reimported with a new naming scheme. Use the same `.scn` check as `tools/estimate.py`.
- Godot caches resources from a mounted pack. That is why pack updates take effect after a restart and the UI says so.
- `gh repo create` and `gh release create` publish publicly. The owner has to run them; I did not create the repo or a release.
