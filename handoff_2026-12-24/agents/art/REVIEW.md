# Madinati3D: Art review (2026-12-22)

Reviewer: Art Director. All inputs were read-only. Severity: **P0** = breaks the "realistic, never cartoon" bar, fix before anything else is shown to the owner. **P1** = clearly visible quality loss. **P2** = polish.
Image locations are given as image/quadrant because no annotation tooling was available in this session. References to "§" are sections of `ART_BIBLE.md`.

**Overall verdict:** the **direction** is right: the new buildings pipeline, the roadgen kerbs and junctions, the props2 proportions and the map palette are good. But **in-game today the city does not meet the owner's bar**, mostly because of 5 fixable technical causes (P0 list). None of them needs new art. They need correct materials and imports.

---

## P0: fix first

| # | where | issue | exact fix | owner of fix |
|---|---|---|---|---|
| G1 | `/tmp/r4.jpg` all quadrants, `/tmp/fx2.jpg` both, `/tmp/fx.jpg` TL | **Trees render as black silhouettes.** `/tmp/fx3.jpg` shows some trees fixed (left) and others still black (right), so the fix exists but was not applied to every species/material. | Apply the fixed foliage material to **every** tree and hedge mesh: albedo texture present and in the §2.1 foliage range; alpha-scissor 0.5 (not blend); cull disabled; leaf-card normals pointing outward from the crown centre (spherical normals), not flat or inverted; check that no vertex-colour channel multiplies albedo to 0. Acceptance: no foliage pixel darker than `#1E2414` in noon sun. | technical-artist |
| G2 | perf `REPORT.md` §1, all ground in `/tmp/r4.jpg`, `/tmp/fx.jpg` foreground | **All 475 textures are imported lossless/uncompressed (about 440 MB VRAM), and `Asphalt012_Color.jpg` has no mipmaps.** This causes the shimmering/blurred asphalt and the grey smear at the camera foot, and starves the GPU. | Re-import per §3.3: VRAM Compressed ETC2, mipmaps on, anisotropic 4× for asphalt/paving/grass. Keep lossless only for UI, map, sign faces and the props palette. Delete the 107 orphan textures. | technical-artist + perf |
| G3 | `design/facade_upgrade_before_after.png` AFTER column | **The planned facade look is cartoon:** flat salmon/cream walls, window openings as solid flat-blue squares with no frame, reflection or depth, a candy-striped antenna, and the tower crown drawn as a floating plane. **Rejected as a target.** | Use the **buildings agent pipeline** (`buildings/cache/test_renders/*`) as the reference, not this sheet. Mark CITY_PLAN §2.6 images as superseded. Specifically: tiling PBR wall material (never a flat colour), glazing atlas with frames and interiors, antennas excluded from the window grid, crown attached to the roof. | design → buildings |
| G4 | `/tmp/r2.jpg` TL & TR, `/tmp/r4.jpg` TR | **Roofs and roof plant are pure white with no texture.** They read as blank boxes from every elevated or driving camera. | Roof material: gravel or membrane PBR, albedo `#7A7872`–`#9A968E`, roughness 0.9. Plant and AC units: galvanised or grey metal with an ORM map. Already present in `buildings/tex/MID_Roof_*`, so make sure in-game roofs use it. | buildings |
| G5 | `/tmp/r4.jpg` bottom-right | **A dark crater/hole in the pedestrian refuge island** (z-fight or missing cap with terrain showing through). | Cap the island mesh. Roadgen must flatten or clip terrain under every island and median (terrain top ≤ road − 0.05 m inside road polygons). | roadgen |

## P1: city and roads

| # | where | issue | exact fix |
|---|---|---|---|
| R1 | `roadgen/previews/midtown_crossing.png`, `_aerial`, `_roundabout` | Asphalt is near-black and slightly blue (about `#2A2C30`). That looks like fresh tar everywhere, and it crushes against the shadows. | Aged asphalt `#4E4D4A`–`#5E5C58` (§2.1), lighter wheel paths, a macro-noise overlay, plus patch/crack decals at about 1 per 30 m. Reserve dark fresh asphalt for the expressway only. |
| R2 | `_roundabout.png`, `_aerial.png`, `/tmp/r2.jpg` BR | Medians and the roundabout island are a **flat olive colour** (cartoon tell). | Grass material: 3 tints blended by noise, a dry edge band near the kerbs, and a normal map. Islands get a 0.15 m kerb (already modelled) and a planted rim. |
| R3 | `_expressway.png` | Ramp deck clips into the terrain, and the terrain shows faceted DEM spikes and cliffs right beside the road. | Grade terrain to the road: embankment or cutting at ≤ 1:2 slopes, with retaining walls where it is steeper. Smooth the DEM to at least 5 m before meshing. Piers should be rectangular with a chamfer, not tapered spikes. Add a parapet/barrier to the deck. |
| R4 | `_hospital.png`, `/tmp/r4.jpg` TR | **Mixed road standards:** a yellow centreline (US/JP practice) beside Vienna/EU signs from props2. | **Recommended:** EU all-white markings (dashed lane, solid centre on 4+ lanes). Yellow is only for kerb no-parking lines and works. **Owner decision:** EU white (Recommended), US yellow-centre, or keep mixed (not advised). |
| R5 | `/tmp/r4.jpg` BR & TR, `/tmp/r2.jpg` TL | Legacy PLATEAU photo facades: shopfront photos stretched vertically over whole storeys, brick at the wrong scale. | They are replaced by the buildings pipeline. Until then, **do not show these districts in owner captures.** |
| R6 | `/tmp/fx.jpg` TL, `/tmp/fx2.jpg` bottom | **Victorian cast-iron lamps** on a modern hospital campus, while props2 supplies a modern LED light. | Replace them with `street_light.glb` (or a shorter 4.5 m path variant of it). One luminaire family per district (§6). |
| R7 | `/tmp/fx.jpg` TL foreground, `/tmp/r4.jpg` TL & BL | Ground under the camera is a blurry low-res grey, and the lawn is one uniform tint. | G2 fixes most of the blur. Also add a dedicated near-ground terrain material at 1K with ≥ 256 px/m, and grass with tint variation. |
| R8 | `roadgen/previews/midtown_kerb.png`, `_crossing.png` | **Good.** Paving joints, kerb profile and crossing proportions are right. Minor: crossing stripes are uniform pure white. | Markings at 85 % opacity with worn edges and roughness 0.6. Add a darker gutter band of 10 cm at the kerb. |

## P1: buildings (buildings agent, work in progress)

| # | where | issue | exact fix |
|---|---|---|---|
| B1 | `test_renders/r03024_a_after.png` | A large street-visible wall with **no windows at all**, and glass balconies that **float** off the side with no slab. | Blind walls only where an adjacent building touches (party wall). Otherwise apply the window grid. Balconies need a 0.2 m slab and an attachment to the façade. |
| B2 | `tex/MID_Wall_albedo.jpg` bottom quarter | That atlas band is an almost **textureless flat beige**. It will look like plain paint. | Replace it with a plaster that has real micro-variation (Poly Haven `white_plaster_02` or `beige_wall_001`, which you already downloaded). Add the vertical grime gradient (§3.4). |
| B3 | all test renders | Only about 4 wall materials for Midtown risks clones. | Apply the ±4 % value / ±3° hue per-building jitter (§2.3), and seed glazing variants per building. |
| B4 | `tex/MID_Glazing_albedo.jpg` | Good concept (interior cards, blinds). The interior cards are flat noise. | Add a slight per-pane value offset and roughness variation (0.05–0.15) so the reflections break up. Keep about 30 % of the panes "lit" in the night emission mask. |
| B5 | `r02523_b_after.png` | The tower reads well, but the podium entrance is tiny and dark. | Ground floor 4.5–6 m high with a double-height lobby band at a lighter glass value. |
| B6 | test renders over an HDRI with no ground | Can't judge grounding. | Re-render 2–3 buildings **in a street context** (on the roadgen tile) at noon and golden hour before the batch run. |

## P1: hospital interiors (`/tmp/fx.jpg`)

| # | issue | exact fix |
|---|---|---|
| H1 | Flat, ambient-only lighting in reception, garage and ER: no contact shadows, so objects float. | Bake **LightmapGI** per interior (Mobile supports it). Add one ReflectionProbe per room. This is the biggest realism win available. |
| H2 | Reception: wood wall and wood floor use the same tone and scale, so they merge. | Floor: light terrazzo or porcelain (`#C9C4BA`, roughness 0.35). Keep the wood feature wall. |
| H3 | The "RECEPTION" header is English only, while the other signs are bilingual. | Make all signage bilingual: Arabic first (larger), English below, in the hospital red `#C8102E` or white on red. |
| H4 | Garage (BL): good. | Polish only: tyre marks and oil stains on the floor, a slightly glossy epoxy (roughness 0.4). |

## Street props (`props2/`)

| # | prop | issue | exact fix |
|---|---|---|---|
| P1 | traffic lights (both) | The visors read as **curved black "horns"**, and the lit red shows only as a crescent at the top of the lens. At distance the signal state will be unreadable. | Visor depth to about 0.6× lens diameter, with a matte interior (roughness 0.9, albedo `#1A1A1A`). Emission mask must fill the **whole lens disc** with a slight centre hotspot. emission_energy 4–6 so it crosses the glow threshold. |
| P2 | all | Clean, but no wear and no normal maps (the report says so). | Fine at driving distance. Add one shared 256 px grime/edge-wear overlay in the palette ORM (AO at pole feet, scuffs on the push button). No per-prop textures. |
| P3 | monument | See answer 3 below. Also: the water is a flat blue disc. | Use the project water shader (fresnel and a subtle normal). The basin rim stone is fine. |
| P4 | street light | **Approved.** | The night LED emission must be warm white `#FFE6C4`, not pure white. |
| P5 | stop sign | Latin "STOP" only, in an Arabic-UI city. | **Owner decision:** "قف / STOP" bilingual (fits the bilingual signage of the hospital; the setting is Algerian/Maghrebi per the character report, so the owner should confirm local practice), or Latin only. Recommended: bilingual. The atlas cell change is trivial. |
| P6 | signs | Plates look perfect-flat. | 2–3 mm edge bevel and a slight retroreflective sheen (roughness 0.3 on the face). Back face in brushed aluminium (already done). |

### Answers to the props' open questions

1. **Anthracite pole colour (RAL 7016-like): APPROVED.** Use `#383E42`, roughness 0.55, metallic 0. Galvanised foot `#9EA3A6`, metallic 1, roughness 0.45. Why: anthracite is the contemporary European and Gulf default. It recedes against both the light paving and the darker asphalt, so the signal heads (the information) win the figure-ground contrast. It also unifies traffic lights and street lights into one furniture family. Sign posts stay galvanised, which is correct real-world practice.
2. **White border on the traffic-light backboard: KEEP, but widen to 50 mm** (it is about 15 mm now). Why: a contrasting border is real practice and boosts conspicuity against dark façades and at night. But a 15 mm line is under 1 px at 30 m on a phone, so it will flicker and alias. That is worse than no border. Colour `#E8E8E4`, roughness 0.35. If 50 mm looks heavy at close range, the fallback is **no border**, never a thin one.
3. **Bronze whale as the roundabout monument: NOT as the city-wide monument. Approve it for Marina only, revised.** Why:
   - **Scale:** a 3.6 m statue in a 13.2 m basin, seen from a 26 m ring, reads as a figurine. Scale the statue ×1.4 (about 5 m) on a 2.2 m plinth.
   - **Material:** the current near-black gloss reads like plastic. Use a bronze with a verdigris patina in the crevices (tint the ARM/diff, roughness 0.45–0.6).
   - **Meaning:** a whale fits only the waterfront district. Putting one on all 5 central roundabouts also destroys their value as **landmarks**, because the player navigates by them.
   - **Proposal:** one distinct monument per roundabout, matched to its district: Marina = whale; Manhattan/Midtown = abstract steel sculpture (Sketchfab "Figure 8 Sculpture", CC BY, 5k tris, in budget); Mayfair = classical fountain; Montmartre = clock column; Docklands = industrial anchor or crane-hook piece. CC0/CC BY only.
   - **Owner options:**
     - **Unique per district (Recommended):** best wayfinding and realism, but 4 more assets to source.
     - **Whale everywhere:** zero extra work, but clone repetition and weak landmarks.
     - **Plain fountains everywhere:** neutral and cheap, but forgettable.

## Map and UI

| # | where | issue | exact fix |
|---|---|---|---|
| M1 | `/tmp/map_e.jpg` | **Purple GPS route.** Purple/magenta routing is GTA V's signature, so it conflicts with the owner's "no copying" rule. | Route `#2EC4D6` cyan, 5 px with a 2 px `#0B3A42` casing, and a destination ring in the same cyan. **Owner options:** cyan (Recommended: distinct from GTA purple and Google blue, high contrast on charcoal); Madinati gold `#E9B949` (on-brand, but clashes with the gold expressways); white (neutral, but low emphasis). |
| M2 | `/tmp/r2.jpg` vs `/tmp/fx.jpg` minimaps | Inconsistent: one build has no buildings on the minimap, another has grey footprints. | Choose one and apply it to both maps. **Recommended:** no footprints (the plan), which keeps roads and icons dominant. |
| M3 | `design/icons_all.png`, `map_mock_full.png` | About 20 distinct icon hues, and parking (blue P) dominates the full map. Colour stops meaning anything (Gestalt similarity is lost). | Colour icons by **legend category** (≤ 8 hues: services red, money green, jobs gold, shops pink, transport blue, leisure purple, rural olive, property orange). Hide parking below city zoom (declutter tier 3). The glyph style is fine and original. |
| M4 | `/tmp/map_e.jpg` | The legend panel and route card are good: clean, Arabic-first, no copied layout. Minor: "MIDTOWN" is the only label, and the blue square marker is unexplained. | Explain or remove the blue square. Otherwise approved. |
| M5 | HUD (all captures) | White translucent circle buttons are generic but acceptable. The FPS counter is in captures. | Hide debug FPS in owner-facing captures. The HUD style is a UX deliverable. `ux/mockups/` did not exist at review time, so a UX review is still to come. |

## Not reviewed / pending
- `ux/mockups/`: folder absent at review time.
- Buildings: only 12 test renders so far. Re-review after B6 street-context renders.
- All in-game captures run at 1–5 FPS (editor or software rendering). Final sign-off must be on a target phone (§8).

## Fix order (one line)
G1 trees → G2 texture import → G5 island hole → G4 roofs → R1/R2 asphalt and grass → P1 signal lenses → M1 route colour → H1 interior lightmaps → buildings B1–B6 → everything else.

---
---

# Review round 2 (2026-12-23)

Inputs (read-only): `/tmp/r7.jpg`, `/tmp/r9.jpg` (Midtown roads pass 2 in game with props); `buildings/renders/pair_0*.png` and `buildings/REPORT.md`; `ui/screenshots/*.png`; `character/renders/*` (lineups, video strips) and `character/REPORT.md`. I judged the videos from the provided strip stills (`renders/video/s_*.jpg`) and did not decode the mp4s.

## ملخص للمالك (round 2)

| العنصر | القرار | السبب باختصار |
|---|---|---|
| **واجهات المباني الجديدة (ميدتاون)** | **موافقة على الدمج ✅** مع شروط | أكبر تحسن حتى الآن: نوافذ حقيقية بعمق، وواجهات محلات، وأسطح بخامة. الشروط: زجاج بثلاثة ألوان بدل لون أزرق واحد، وألوان جدران أكثر تنوعاً، و6 أشكال لداخل المحلات بدل 3، واختبار داخل Godot على الهاتف قبل العرض النهائي. |
| **الشخصية (حركة ومظهر)** | **موافقة ✅** | حركات حقيقية، ودخول السيارة والجلوس مقنعان. تعديلات صغيرة: لمعان الجبهة، والملابس البيضاء ناصعة أكثر من اللازم. |
| **الطرق - المرحلة 2 داخل اللعبة** | **موافقة مشروطة ⚠️** | الأسفلت أصبح واقعياً. لكن الأشجار ما زالت سوداء، والعشب لون مسطح، والأرصفة بيضاء أكثر من اللازم، والدوار فارغ، والخطوط الصفراء لم يُحسم أمرها. |
| **أعمدة الإنارة داخل اللعبة** | **موافقة ✅** | شكل حديث ونِسب صحيحة. |
| **إشارات المرور واللوحات داخل اللعبة** | **لا يمكن الحكم بعد** | صغيرة جداً في اللقطات. نحتاج لقطة قريبة للتأكد من إصلاح العدسات. |
| **تمثال الدوار** | **مرفوض حالياً ❌** | غير موجود في اللعبة، وقرارك ما زال معلقاً. |
| **واجهة المستخدم (مكتب العقارات/التوظيف)** | **مرفوضة كما هي ❌** | صور العقارات رسوم كرتونية (بيت بسقف أحمر وشمس)، وهذا يخالف شرطك مباشرة. الأزرار بنفسجية (نفس مشكلة لون GTA) وتتعارض مع باقي الألوان. التصميم العام والخط العربي ممتازان، والإصلاح سريع. |

**أهم إصلاح هذه الجولة:** استبدال صور العقارات الكرتونية بلقطات حقيقية للمبنى نفسه من داخل اللعبة.

---

## Status of round-1 P0 items

| # | status in r7/r9 | note |
|---|---|---|
| G1 black trees | **still open** (`r7` BR, `r9` BR) | this still blocks every owner-facing capture |
| G2 texture import | not verifiable from captures | the near asphalt now looks sharp (`r7` TL), so it is probably partly done. Confirm with the perf agent |
| G3 cartoon facade plan | **resolved**: the buildings pipeline replaces it | |
| G4 white roofs | resolved **in the upgraded buildings only**. Legacy buildings in game are still white (`r9` TR, BL) | goes away when the Midtown GLB is integrated. Other districts need it in their pass |
| G5 island hole | not visible in this round's angles | needs a re-capture at the `r4` BR spot |
| R1 asphalt | **resolved**: warm mid-grey, textured | ✓ |
| R4 marking standard | still yellow (`r7` TR) | owner decision still pending |

## 1. Roads pass 2 in game: **CONDITIONAL GO**

| prio | where | issue | exact fix |
|---|---|---|---|
| P0 | `r7` BR / `r9` BR | Black trees (G1). | See G1. Do not send the owner captures until this is fixed. |
| P1 | `r7` TR, BR; `r9` TL left | **Sidewalks and kerbs are near-white** (about `#E6E4DE`). They glare in sun and look untextured from 20 m and more. | Paving albedo `#A9A397`–`#BDB6A8` and kerb `#9A978F` (§2.1). Keep the tile normal map, and add ±6 % per-tile value noise. |
| P1 | `r7` TR, `r9` TL & TR | Medians and the roundabout island are still **flat single-tint grass** (R2). | Same as R2: 3 tints blended by noise, a dry edge band, and a normal map. |
| P1 | `r7` TR | **The roundabout island is empty.** No monument has been placed yet, and a 26 m ring with bare grass reads unfinished. | Until the owner picks monuments: place a low planted bed (shrub MultiMesh ring at 1.2 m height plus a stone edge). Do **not** ship the whale everywhere as a placeholder. |
| P1 | `r9` TR, centre | A **freestanding beige slab or column** in the median next to the round tower, of unknown purpose. | Identify it (sign? stray LOD2 piece?). Remove it if it is a stray, or give it a material if intended. |
| P1 | `r7` TR | Yellow lane lines near the roundabout (R4). | Owner decision. My recommendation is unchanged: EU all-white. |
| P2 | `r7` TL left | A lighter smeared ground patch at the road edge (terrain showing past the road mesh). | Roadgen: extend the sidewalk/verge to the building line, or grade and texture the terrain there. |

## 2. Street props in game

| prop | verdict | notes / fix |
|---|---|---|
| Street light (`r9` TL) | **GO** | Correct height, outreach and density. Night emission must be warm `#FFE6C4` (P4). |
| Traffic lights (`r7` TL, BL; `r9` TL) | **NOT ASSESSED** (too small in the captures) | Need a **close capture at 8–15 m, with the red lit**, to confirm the round-1 P1 fix (full-disc lens emission, shorter visors, 50 mm backboard border). |
| Signs | **NOT ASSESSED** | Not readable in the captures. Same close-capture request. Also confirm they stand on the sidewalk and not in the kerb (props2 caveat). |
| Roundabout monument | **NO-GO** | Not placed, and the owner decision is pending (round-1 answer 3). |

## 3. Upgraded Midtown facades (buildings agent): **GO for integration, with conditions**

This is the most important visual step so far. `pair_03` (recessed windows, granite plinth, real shopfront bays), `pair_04` (curtain wall with fins catching the sun) and `pair_07` (clean classical mid-rise with a canopy) **meet the realism bar**. Budget is acceptable: 241 buildings, 389k tris, 3 materials, 18–36 draw calls per view, and 24–36 MB VRAM compressed (within the §8 target of ≤ 150 MB).

### Answers to the open points

1. **Beige/grey palette: APPROVED as the base, but too narrow. Widen it.** The aerial (`pair_08` AFTER) shows the upgraded blocks merging into one beige mass, and the boundary with non-upgraded blocks is obvious. Required distribution per building (seeded hash):

   | finish | share | albedo |
   |---|---|---|
   | warm beige render | 35 % | `#BFB29C` |
   | light stone panel | 25 % | `#CFC6B4` |
   | cool grey panel | 20 % | `#9C9FA2` |
   | dark brown-grey tile / granite | 20 % | `#5E5650` |

   Plus the ±4 % value / ±3° hue jitter (§2.3). **No two touching buildings** may share the same finish and tier. Add the vertical grime gradient from §3.4. Today the walls are too clean at street level (`pair_03`).
2. **One blue glass for all 26 curtain walls: NOT APPROVED. Add 2 variants**, in the same glazing atlas (no extra material or draw call):
   - **A**, the existing blue-grey.
   - **B**, neutral silver low-e: tint `#5E6870`, higher reflectance, 1.5 m mullions.
   - **C**, dark bronze-green: tint `#3C4A44`, spandrel bands every floor, 1.6 m mullions.

   Assign by seeded hash, with adjacent towers always different. In `pair_08` the dark-blue towers currently read as clones from the air.
3. **Repeated shop interiors (3 variants): NOT APPROVED as is.** Get to **6 visible variants** without new atlas space:
   - UV mirror plus a random horizontal offset per bay.
   - A per-bay tint (±8 % value).
   - Add 1 "closed" cell: a roller shutter or blinds down, used on about 20 % of bays.

   Never repeat the same variant in adjacent bays (bay-index hash). About 50 % of shops are lit at night.

### Conditions before owner sign-off

| prio | condition |
|---|---|
| P0 | **Re-capture 3 of the pair shots in Godot with the Mobile renderer** (the previews are Cycles with an HDRI). Glass is the risk: without a reflection probe the curtain walls can go flat dark. If they do, add a ReflectionProbe per 250 m cell or a sky-tinted fresnel term in the glazing material. |
| P0 | Import with ETC2/ASTC and mipmaps. Do **not** keep the GLB-embedded textures lossless (G2). |
| P1 | Collision from boxes or old LOD2 shells, never trimesh of the upgraded mesh (per the buildings report). |
| P1 | `b01516`: a 99 m "open car park" is implausible. Use the office/curtain style. The design data should move the car-park role to a low building (design to decide). |
| P2 | The plain "rooftop" facets on small fragmented buildings: give them the roof material and a parapet, not a bare wall finish. |
| P2 | `pair_06`: residential punched windows read small for the 3.05 m storeys. Widen them to ≥ 1.4 m, or pair them up. |

## 4. UI kit (`ui/screenshots/`): **NO-GO as is. Quick fixes, then GO**

The layout, Arabic typography, RTL order, spacing, empty state, toast and prompt bubble are good and original. The problems are mostly colour and imagery:

| prio | where | issue | exact fix |
|---|---|---|---|
| **P0** | `estate_list.png` cards | **The property thumbnails are cartoon clip-art** (red-roof house, sun disc, flat lawn). This directly violates the owner's "never cartoon" rule, and they also don't show the real property. | Generate a **real thumbnail per listing**: an offscreen render of the actual building (Blender batch from the same building mesh, or an in-engine SubViewport snapshot). Use a 3/4 view from street height at golden hour, 512×288, cached as ETC2 or lossless WebP. Until then, use a neutral photo-style placeholder (blurred street render), never an illustration. |
| P1 | `estate_list`, `licence_confirm` | **Purple primary buttons** (about `#7B4FE0`). That is a third accent next to the teal tabs and gold, and it is the same purple we are removing from the GPS route (M1). | **One primary action colour across the kit:** teal `#2B7A8F` (already used for the active tab), with white text. Selected tab: neutral `ui.surface.raised` with a 3 px gold `#E9B949` underline. Gold is for money/prices only. |
| P1 | `estate_list` 4th card | **"مملوك" (owned) uses a filled gold button**, so it looks like the strongest call to action while doing nothing. | Owned state: outlined (1 px `#FFFFFF` at 25 %) with a check icon and `ui.text.dim` label, not a button fill. |
| P1 | `licence_confirm` | **Translucent modal:** the condition rows show through the confirm dialog text and hurt legibility. | Dialog surface opaque `#1A1D22`, full-screen scrim black at 60 %, and the dialog lifted with a 24 px soft shadow. |
| P2 | `estate_list` | The half-visible left card is a good scroll hint, but the cut button looks broken. | Fade the left 32 px to the panel colour (gradient mask), or snap to whole cards with page dots. |
| P2 | all | The screenshot backdrop is a flat illustrated city. | Fine as a test harness. Make sure it never ships, and capture future screenshots over the real game view. |

## 5. Character package: **GO**

The mocap locomotion, phase sync, turn-in-place, real jump, `SitPoint` and the full car entry/exit (`s_new_car_a.jpg`: handle reach → door open → back to seat → sit → legs in → door closed) are a clear realism gain and meet the bar. The cast is grounded and fits the Algerian/Maghrebi setting. I agree with excluding the Gulf thobe and the burqa.

| prio | issue | exact fix |
|---|---|---|
| P1 | Forehead reads glossy (`lineup_face_old_vs_new.png` right). | Apply the agent's own proposal: head roughness `(0.42, 0.78)` → **`(0.5, 0.8)`**. Approved. |
| P1 | Medical male: white coat and white trousers clip to pure white in sun (`lineup_candidates.png`). | Cap white cloth albedo at about 235/255 (`#EBEAE6`), and give the trousers a light grey `#C9CACC` so the silhouette separates. |
| P1 | Close-up evidence is missing for hands on the wheel and for the blink. | One 2-second close capture of each before sign-off. |
| P2 | The steering wheel is part of the car body, so it doesn't turn. | Vehicle asset task: split the wheel node. Not a character no-go. |
| P2 | The NPC texture budget isn't applied yet (GLBs are 3.3–6.3 MB each). | Player 1K, NPC 512, ETC2. Use AnimationPlayer (not the full tree) for NPCs, per the report. |
| P2 | Faction uniforms. | Plan approved: retexture only, **fictional** insignia, no real state emblems. Colours to be set in the next art-bible revision with the faction list. |

## Round-2 fix order (one line)
G1 trees → UI cartoon thumbnails → buildings Godot re-capture + ETC2 → glass variants / palette / shop variants → sidewalk albedo and grass → UI single primary colour + modal → close captures of traffic lights, signs, wheel grip and blink → monument decision → the rest.
