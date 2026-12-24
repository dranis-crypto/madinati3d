# Madinati3D: Art Bible (v1, 2026-12-22)

Owner: Art Director. This file is the visual source of truth. If anything here conflicts with an older plan (including `design/CITY_PLAN.md` §2.6 facade renders), this file wins for **visual** questions. The owner can overrule it.

---

## ملخص للمالك (Arabic summary)

**الهوية البصرية:** مدينة حديثة واقعية، تبدو كأنها صورة فوتوغرافية التُقطت في يوم مشمس دافئ. لا ألوان كرتونية ولا أسطح ملساء فارغة. كل سطح له مادة حقيقية (خرسانة، حجر، زجاج، أسفلت) مع آثار استعمال خفيفة. الفخامة تأتي من الدقة والاتساق، لا من كثرة الألوان.

**الألوان:**
- **المدينة:** قاعدة رمادية دافئة محايدة (أسفلت رمادي متوسط، أرصفة بيج فاتح، حجر وجص بألوان رملية). الألوان القوية مسموحة فقط للإشارات المرورية واللافتات والأضواء.
- **الأحياء:** لكل حي عائلة مواد واحدة: مونمارتر وبروكلين طوب وجص، ومايفير وسوهو حجر جيري، ومانهاتن وميدتاون زجاج وألمنيوم، وتشيلسي ومارينا حجر أبيض، ودوكلاندز خرسانة ومعدن.
- **الواجهة (UI):** خلفيات فحمية داكنة شبه شفافة، ونص أبيض مائل للدفء، ولون مميز واحد فقط للمسار (أقترح السماوي بدل البنفسجي الحالي لأن البنفسجي يشبه لعبة GTA).
- **الخريطة:** أرض فحمية، وماء كحلي، وطرق رمادية حسب الفئة، وطرق سريعة ذهبية، وسهم اللاعب أصفر.

**المواد والخامات:**
- المصادر المسموحة فقط: **CC0** (Poly Haven وambientCG) و**CC BY** مع ذكر المؤلف في قائمة الشكر. ممنوع منعاً باتاً CC BY-SA وNC و"Editorial" وأي ملف بلا ترخيص واضح.
- الدقة: 1K للمباني والأرضيات، و512 لأدوات الشارع، و256 للأشياء الصغيرة. كل الخامات مضغوطة (ETC2) مع mipmaps.
- مواد PBR بسيطة تناسب الهاتف: لون + خريطة normal + ORM (ظل/خشونة/معدن) في صورة واحدة.

**الإضاءة والوقت:** شمس واحدة حقيقية مع ظلال، وسماء HDRI أو سماء فيزيائية، وضباب خفيف للعمق. الداخل (المستشفى) يُخبز له ضوء ثابت (Lightmap)، وهذا أكبر تحسين واقعي ممكن على الهاتف. دورة يوم: فجر، وظهر، وعصر ذهبي، وليل بنوافذ مضاءة.

**معيار الجودة:** أي شيء يبدو كرتونياً أو بلون مسطح بلا مادة أو أسود بالكامل أو مغبّشاً أو مكرراً بشكل واضح **مرفوض**. أمثلة الجيد والسيئ من لقطات اللعبة الحالية موجودة في القسم 7.

**الأداء:** الجودة يجب أن تعمل على الهاتف: حد للمضلعات لكل عنصر، وMultiMesh للأعمدة والأشجار، ولا أضواء حقيقية لكل عمود إنارة، وضغط كل الخامات. أي تحسين بصري يكسر الأداء لا يُقبل.

**أهم 5 مشاكل اليوم (التفاصيل في REVIEW.md):**
1. الأشجار تظهر سوداء بالكامل.
2. خطة "بعد" لواجهات المباني (ألوان باستيل مسطحة) تبدو كرتونية ومرفوضة. أما عمل وكيل المباني الجديد فهو الاتجاه الصحيح.
3. كل الخامات غير مضغوطة (نحو 440 ميغابايت في الذاكرة)، وبعضها بلا mipmaps، ولهذا يظهر الأسفلت مغبّشاً ومتلألئاً.
4. أرضية حول الكاميرا مغبّشة، وأسطح بيضاء ناصعة بلا خامة، وثقب في جزيرة المشاة.
5. لون مسار GPS البنفسجي يشبه GTA ويجب تغييره.

**قرارات تنتظرك (توصيتي بين قوسين):** لون الأعمدة (أنثراسايت، موافق)، والإطار الأبيض لإشارة المرور (يبقى، لكن أعرض)، وتمثال الحوت (لحي مارينا فقط، ولكل دوار تمثال مختلف)، ومعيار خطوط الطريق (أوروبي أبيض بالكامل)، ولون مسار GPS (سماوي).

---

## 1. Visual identity

**One sentence:** *A contemporary, sun-warmed metropolis seen through a good camera: grounded materials, believable light, restrained colour.*

### 1.1 Pillars (visual)
1. **Photographic plausibility.** Every surface must answer "what is it made of?" There are no flat-colour surfaces in the world. UI is the only flat-colour layer.
2. **Restraint.** About 85 % of the frame is neutral (warm greys, sand, stone, glass). Saturated colour is reserved for information: signals, signage, shopfronts, vehicles, UI.
3. **Consistency over spectacle.** One street-light family per district, one road-marking standard, and one material family per district. A city that looks consistent reads as more expensive than one full of one-off hero pieces.
4. **Mobile-honest.** We fake depth with normal maps, baked light and good values, not with features the Mobile renderer lacks.

### 1.2 What "realistic" means here (and what it does not)
- **Yes:** correct real-world scale, PBR albedo in physical ranges, wear concentrated where it happens (kerb edges, tyre tracks, drip stains under sills), and variation between instances.
- **No:** hyper-detailed grime everywhere, film grain, chromatic aberration, heavy bloom, desaturated "gritty" grading. We want *clean-real*, not *dirty-real*.
- **Cartoon tells to reject on sight:** pure saturated pastels on walls; window holes as flat solid-colour rectangles; outlines; untextured white or grey boxes; perfectly uniform grass; black or near-black foliage; candy-striped antennas.

### 1.3 Originality rule (owner requirement)
We do not copy competitors' UI. Specifically we avoid **GTA V's purple GPS route**, **Google Maps' blue route with blue dot**, and the **GTA radar circle**. The map and HUD use the Madinati palette in §2.4. Common conventions (a red cross on a hospital, P for parking) are fine. Trade dress (a signature colour, shape or layout) is not.

---

## 2. Colour

All values are **sRGB hex for authoring**. Godot converts albedo to linear.

### 2.1 Physical albedo ranges (the most important table here)
| material | albedo sRGB (approx.) | notes |
|---|---|---|
| darkest allowed (charcoal, tyre rubber) | `#2A2A2A` | never below about 30/255 |
| fresh asphalt | `#333333`–`#3A3A3A` | use only on new expressway sections |
| **aged city asphalt (default)** | `#4E4D4A`–`#5E5C58` | warm mid-grey, with lighter wheel paths |
| concrete (kerb, pier, barrier) | `#8E8C86`–`#A7A49C` | |
| sidewalk paving | `#A9A397`–`#BDB6A8` | warm, with ±6 % tile-to-tile value noise |
| limestone / sand plaster | `#B8AC95`–`#CFC4AE` | |
| white plaster / white stone | `#D2CEC4`–`#E0DCD2` | never `#FFFFFF`. Max about 235/255 |
| grass (lawn, sunlit) | `#5B6B33`–`#6E7A3E` | with blade/clump variation and dry patches |
| foliage (tree leaves) | `#3D4A26`–`#5A6B34` | must **never** render below `#1E2414` in sun |
| roof membrane / gravel | `#7A7872`–`#9A968E` | roofs are **not** pure white |
| powder-coat anthracite | `#383E42` (RAL 7016) | street furniture |
| galvanised steel | `#9EA3A6`, metallic 1 | sign posts, pole feet |

### 2.2 City palette (world)
- **Base neutrals:** asphalt `#55534F`, concrete `#9A978F`, paving `#B3AC9F`, plaster `#C9BEA8`.
- **Accents (only on information carriers):** signal red `#D2322D`, signal amber `#F2A516`, signal green `#1FBF6A`, sign blue `#1F5FAF`, sign red `#C1272D`, road white `#E6E4DD`, kerb/hazard yellow `#E2B21E` (garage pillars, push buttons only).
- **Vegetation:** a lawn base with 3 tints (`#5E6E35`, `#6A7740`, `#7C7A48` dry) blended by noise.

### 2.3 District material families (must agree with CITY_PLAN §2.6)
| district | primary | secondary | glazing | accent | feel |
|---|---|---|---|---|---|
| Montmartre / Brooklyn | red-brown brick `#8A5A44` | cream plaster `#CFC3A8` | punched windows, dark frames | shop awnings (muted) | lived-in, warm |
| Mayfair / Soho | limestone `#C8BBA0` | sand plaster | tall sash bays, bronze frames `#5A4A38` | brass signage | prestige |
| Manhattan / Midtown | blue-grey glass `#3E5566` | aluminium `#A8ADB0` | curtain wall, 1.5 m modules | white crown lighting | corporate |
| Chelsea / Marina | white stone `#DAD5CA` | light timber `#9C7B58` | large sliders, white frames | teal-blue water | coastal luxury |
| Docklands | board-formed concrete `#8F8C85` | dark metal cladding `#3F4347` | ribbon windows | rust `#8A4B2C` (sparingly) | industrial |
| Hospital campus | white panel `#D8D6D0` | dark glass | ribbon glazing | medical red `#C8102E` (signage only) | clinical, trustworthy |

Inside a family, a seeded hue/value jitter of **±4 % value and ±3° hue** per building is required, so blocks don't clone.

### 2.4 UI palette (HUD, menus, phone)
| token | hex | use |
|---|---|---|
| `ui.surface` | `#16181C` at 88 % | panels, legend |
| `ui.surface.raised` | `#22252B` at 92 % | rows, buttons |
| `ui.line` | `#FFFFFF` at 10 % | dividers |
| `ui.text` | `#F2F1EE` | primary text (contrast ≥ 7:1 on surface) |
| `ui.text.dim` | `#A3A8B0` | secondary text |
| `ui.accent` | `#E9B949` (Madinati gold) | selected tab, category headers |
| `ui.route` | **`#2EC4D6`** cyan, with `#0B3A42` 2 px casing | GPS route (replaces the current purple) |
| `ui.danger` | `#D92A2E` | close, alerts, hospital |
| `ui.success` | `#2FA86B` | confirmations |
| `ui.player` | `#FFD11A` with black outline | player arrow (existing) |

Rules: corner radius 10 px on panels and 8 px on buttons. One accent per screen. Text ≥ 14 sp body and ≥ 12 sp labels. Arabic uses the same weight scale as Latin. Touch targets ≥ 48 dp.

### 2.5 Map palette
Adopt CITY_PLAN §5.1 as written (land `#1C1D20`, water `#10233A`, roads by class, expressway gold `#D9AE4F`, player `#FFD11A`), plus:
- route `#2EC4D6` (see §2.4); destination ring `#2EC4D6` at 35 % fill
- **Minimap and full map must use the same layer set.** Today one build shows building footprints and another shows none. Pick "no buildings" (the plan) or "subtle footprints `#24262A`", then apply it everywhere.
- Icons: keep the rounded-square glyph style, but **reduce to the legend categories' hues** (§REVIEW M3), with no more than 8 hues total.

---

## 3. Materials and textures

### 3.1 Licensing (hard rule)
- Allowed: **CC0** (Poly Haven, ambientCG, own work) and **CC BY 4.0** (credit required).
- Forbidden: CC BY-SA, any NC or ND, "Sketchfab Standard/Editorial", ripped game assets, Google/Street View imagery, AI images of trademarked places, and textures with readable real brand logos.
- Every imported asset gets a line in a project `CREDITS/LICENSES` ledger: name, author, URL, licence, date, which files use it.

### 3.2 Resolution and texel density
| asset class | max texture | target texel density | notes |
|---|---|---|---|
| ground: asphalt, paving, grass (tiling) | 1K | ≥ 256 px/m at the camera foot | plus a macro-variation overlay at 1/20 the frequency to kill tiling |
| building facade families (tiling) | 1K | 128 px/m | window grid stays procedural |
| hero props (monument, bus stop, kiosk) | 1K | 256 px/m | |
| street props (poles, signs, bins) | 512 | | palette or atlas shared across props |
| small props (≤ 0.5 m) | 256 | | |
| characters | 1K body + 512 head | | (existing `rb_*` normals at 1.3 MB PNG are oversized; ETC2 them) |
| vehicles | 1K | | |
| UI icons / map | lossless, exact pixel size | | no VRAM compression on UI |

### 3.3 PBR on mobile (Mobile renderer)
- Workflow: metallic/roughness. Maps: **Albedo (sRGB)**, **Normal (OpenGL, Y+)**, **ORM** packed (R = AO, G = roughness, B = metallic). Godot uses OpenGL-style normals, so DX normals (`_NormalDX`) must not be used.
- No height/parallax on world surfaces except the facade window inset, which is part of the facade shader.
- Metallic is 0 or 1 only. Painted metal is 0.
- Roughness floor 0.15 (wet or glass only). Dry stone and concrete ≥ 0.7.
- Max **2 materials per prop** and **1 per building family**.
- Import: VRAM Compressed (ETC2, or ASTC if targeting newer phones only), mipmaps **on**, anisotropic 4× on ground materials. Exceptions: palette textures (lossless + nearest), UI.

### 3.4 Wear and variation
- Asphalt: lighter wheel paths, darker oil stains centred in lanes, crack-seal and patch decals at about 1 per 30 m.
- Kerbs: darker 10 cm band at the gutter.
- Facades: vertical grime gradient (darker 0–1.2 m from ground and under sills) via vertex colour or a world-height mask in the family shader.
- Markings: 85 % opacity with worn edges, never pure white.

---

## 4. Lighting and time of day

### 4.1 Renderer facts we design around (Godot 4.x Mobile)
Available: DirectionalLight3D with PSSM shadows, sky (HDRI panorama or PhysicalSky), depth/height fog, glow, tonemapping, colour adjustments, ReflectionProbe, **LightmapGI (baked)**, emission.
Not available or not usable on our budget: SSAO, SSR, SSIL, SDFGI, VoxelGI, volumetric fog. **Do not author content that depends on them.**

### 4.2 Global setup
- Tonemap: AgX (or Filmic if AgX is unavailable), exposure 1.0, white point default. No ACES contrast push.
- Sun: one DirectionalLight3D, 2 shadow splits, shadow max distance about 120 m, soft shadows on low quality.
- Ambient: from sky, energy 1.0. **Indoors: baked LightmapGI is mandatory** (hospital, garage, shops). It is the single biggest realism gain available to us.
- Fog: depth fog tinted with the sky horizon colour, starting at about 250 m, so distant towers sit in the air instead of pasting on.
- Glow: threshold above 1.0 so it affects only emission (signals, lamps, lit windows). Intensity low.
- Reflections: 1 ReflectionProbe per interior zone. The city uses the sky.

### 4.3 Time-of-day keyframes
| time | sun elev. | sun colour | sun energy | sky / fog | notes |
|---|---|---|---|---|---|
| dawn 06:00 | 5° | `#FFB98A` | 0.6 | cool blue `#9DB4CC` | long shadows, street lights fading |
| morning 09:00 | 35° | `#FFF1DC` | 1.0 | `#B9CCDD` | |
| **noon 12:30 (default)** | 70° | `#FFF8EE` | 1.1 | `#C3D3E0` | |
| golden 17:30 | 12° | `#FFC985` | 0.9 | warm haze `#D8C3A6` | facade hero time |
| dusk 19:00 | 0° | — | 0 | `#3A4A66` | lights on, windows 30 % lit |
| night 22:00 | moon −30° | `#9FB3D6` | 0.08 | `#0E1420` | emission-driven: lamps, windows, signs |

Night lighting must not use one real light per street lamp. Use LED emission, a few real lights near the player, and lit-window emission from the facade hash.

---

## 5. Geometry and scale rules
- Real-world metres. Storey height 3.1–3.8 m. Door 2.1–2.4 m. Kerb 0.15 m. Lane 3.25–3.5 m.
- Every building must have a roof parapet or eave, a ground-floor treatment that differs from the upper floors, and an entrance. No blind façades on a street side.
- Nothing floats and nothing clips: balconies attach to slabs, ramps sit on terrain or on piers, and props stand on the sidewalk.
- Bevel or chamfer visible hard edges ≥ 1 cm (props) so they catch light. Mobile-cheap and anti-CG.

## 6. Road and street furniture standard
- **Road-marking standard: Vienna/EU, all white** (recommended, because the signs are already Vienna). Yellow is reserved for temporary works and the kerb no-parking line. Owner decision is pending (see REVIEW R4).
- Street-furniture colour: anthracite `#383E42` powder coat. Galvanised feet and sign posts.
- One luminaire family per district: modern LED (props2) in all districts except a heritage option for Montmartre and Mayfair. The Victorian cast-iron lamp is not allowed on the hospital campus.

## 7. Quality bar: good vs. bad (from current material)
| ✓ meets the bar | ✗ rejected |
|---|---|
| `roadgen/previews/midtown_kerb.png`: real kerb profile, paving joints, correct scale | `/tmp/fx2.jpg`, `/tmp/r4.jpg`: trees as **black silhouettes** |
| `buildings/cache/test_renders/r02503_a_after.png`: HDRI light, believable ribbon glazing, plinth band | `design/facade_upgrade_before_after.png` AFTER column: salmon/cream flat walls, flat blue window squares, striped antenna (**cartoon**) |
| `buildings/cache/test_renders/r02525_a_after.png`: curtain-wall tower with mullions | `/tmp/r2.jpg` top: pure-white untextured roofs and roof plant |
| `props2/previews/street_light.png`: clean modern proportions | `/tmp/r4.jpg` bottom-right: crater/hole in the pedestrian island, stretched shop-photo facade |
| `/tmp/fx.jpg` ER interior: credible layout and signage | `/tmp/fx.jpg` exterior foreground: blurry low-res grey ground at the camera foot |
| CITY_PLAN map palette (`design/map_mock_full.png`) | `/tmp/map_e.jpg`: purple GPS route (reads as a GTA copy) |

**Review test, applied to every asset:** (1) Does it read as a material at 5 m? (2) Do its values sit inside §2.1? (3) Does it match its district family? (4) Is it within §8 budget? (5) Would it look out of place in a phone photo of a real street? Any "no" fails the asset.

## 8. Performance-aware rules (mobile)
| item | budget |
|---|---|
| building LOD0 | ≤ 2k tris typical, ≤ 8k towers (CITY_PLAN) |
| street light | ≤ 1.5k tris, MultiMesh per tile, vis-range 250 m |
| traffic light | ≤ 3k, vis-range 400 m |
| sign | ≤ 500, vis-range 150 m |
| roundabout monument | ≤ 8k incl. base |
| tree | ≤ 3k LOD0 cards, LOD1 ≤ 800, impostor beyond 120 m |
| draw calls per near cell | ≈ 10 buildings + ≈ 2 per prop type |
| texture VRAM (city + one pack) | target ≤ 150 MB (today ≈ 440 MB uncompressed) |
| real-time lights | sun + ≤ 4 dynamic near the player |
| transparency | alpha-scissor for foliage/fences. No alpha-blend except glass, water, UI |

Visual quality must be judged on a target phone at release settings. Editor or headless screenshots at 1–5 FPS are not a valid sign-off.

## 9. Asset naming
`[category]_[name]_[variant]_[size].[ext]`, with categories `env`, `bld`, `prop`, `veh`, `char`, `veg`, `vfx`, `ui`, `map`, `tex`.
Examples: `prop_trafficlight_mast_3k.glb`, `tex_asphalt_aged_1k_albedo.jpg`, `ui_btn_primary_hover.png`, `map_icon_hospital_24.png`.

## 10. Open owner decisions
1. Monument concept for the 5 roundabouts (REVIEW P3).
2. Road-marking standard (REVIEW R4).
3. GPS route colour (REVIEW M1).
4. Minimap with or without building footprints (REVIEW M2).
5. Bilingual stop sign "قف / STOP" or Latin only (REVIEW P5).
