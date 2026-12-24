# Madinati3D: Midtown road props (traffic light, street light, signs, roundabout monument)

Prepared 2026-12-22 in `/home/claude/agents/props2/`. Nothing under `/home/claude/godot/` was touched.

## What I could and could not download

| source | result |
|---|---|
| Poly Haven API (`api.polyhaven.com`, with a User-Agent) | Reachable. All 522 models checked. **There is no traffic light, no road sign and no modern street light.** The only street lamps are Victorian cast-iron ones (`street_lamp_01`, `street_lamp_02`), which are not the modern LED look you asked for. **Downloaded: `bronze_whale_statue` (CC0), used for the monument.** |
| ambientCG API | Reachable. It has no street-furniture 3D models, only materials. **Downloaded: `Travertine009` (CC0), used on the monument stone.** I also downloaded `Metal029` and `Concrete034` (CC0) but did not use them. |
| Sketchfab | The search API works. **Every download returns `401 Authentication credentials were not provided`, so nothing was downloaded.** The candidates for the lead to download are listed below. |
| Wikimedia Commons (public-domain Vienna Convention sign SVGs) | I got the metadata for B2a once (Public domain, United Nations). After that, **every request returned HTTP 429 (rate limited)**, including direct file downloads. I drew the sign faces myself instead. |
| Kenney | Not used, as instructed. |

As a result, **the traffic lights, street light and the three signs are my own procedural models (Blender bpy), released CC0**. I built them to real European dimensions. The monument is the Poly Haven CC0 bronze whale on a plinth and fountain basin that I modelled myself. The scripts are included and rebuild everything (see the end of this report).

## Deliverables

GLB files are in `glb/`. Previews are in `previews/` (Cycles renders; the lamps are lit in the previews only). Triangle counts are the real exported triangles.

| prop | file | tris (budget) | size (W x D x H) | materials (= surfaces) | source / author / licence |
|---|---|---|---|---|---|
| Traffic light, post-mounted | `glb/traffic_light.glb` | **614** (3k) | 0.6 x 0.7 x 3.63 m | `PR_Palette`, `TL_Lens` | Own work (Madinati3D technical art), CC0 |
| Traffic light, mast arm | `glb/traffic_light_mast.glb` | **1,628** (3k) | 6.3 x 0.8 x 6.94 m | `PR_Palette`, `TL_Lens` | Own work, CC0 |
| Street light, modern LED | `glb/street_light.glb` | **408** (1.5k) | 0.3 x 2.4 x 7.87 m | `PR_Palette`, `SL_LED` | Own work, CC0 |
| Stop sign (Vienna B2a, 750 mm) | `glb/sign_stop.glb` | **150** (500) | 0.75 x 0.1 x 2.91 m | `SG_Sign` | Own work, CC0 (face drawn by me in `tex/sign_atlas.svg`) |
| Give-way sign (Vienna B1, 900 mm) | `glb/sign_give_way.glb` | **114** (500) | 0.85 x 0.1 x 2.91 m | `SG_Sign` | Own work, CC0 |
| Pedestrian-crossing sign (Vienna E12a, 600 mm, **double-sided**) | `glb/sign_crossing.glb` | **134** (500) | 0.6 x 0.1 x 2.76 m | `SG_Sign` | Own work, CC0 |
| Roundabout monument (bronze whale on a travertine plinth, in a 13.2 m fountain basin) | `glb/roundabout_monument.glb` | **4,272** (8k) | 13.2 x 13.2 x 5.1 m | `bronze_whale_statue`, `MN_Stone`, `MN_Water` | Whale: **"Bronze Whale Statue" by Tina, Poly Haven, CC0**, https://polyhaven.com/a/bronze_whale_statue (about 3.8k tris, not decimated). Stone: **ambientCG "Travertine 009", CC0**, https://ambientcg.com/view?id=Travertine009. Plinth, basin and water: own work, CC0 |

CC0 needs no credit. A courtesy credit line for Poly Haven and ambientCG in the game credits is still a good idea.

### Construction details

- **Traffic light.** EU-style 3-aspect head with 200 mm lenses (red, amber, green from top to bottom), a chamfered black housing and visors that are visible from both sides. It has a black backboard with a thin white border. The post is a 3.6 m powder-coated pole with a galvanised foot. The backboard's lower edge is at 2.28 m. There is a yellow pedestrian push-button box at 1.1 m.
- **Mast arm variant.** A 6.9 m pole with a 6 m tapered arm and two overhead heads 3.3 m and 5.4 m from the pole, both above 5.0 m clearance. It also has a near-side head on the pole, anchor bolts and the push button.
- **Street light.** A 7.6 m tapered pole, a smooth 80° bent outreach arm 2.25 m long with 5° tilt, and a slim tapered LED luminaire. The LED panel underneath is a separate material. There is an access door at the bottom, on the side facing the road.
- **Signs.** A 76 mm galvanised post with a 2 cm plate and two clamp bands. The lower edge of the plate is at 2.10 m (EU urban practice). The face, the aluminium back and the post all use **one 1024 px atlas material**, so all three signs share one material.
- **Monument.** The statue is 3.6 m tall on a 1.5 m stepped octagonal plinth. The water surface is at 0.42 m and the basin rim is 0.55 m high. The basin radius of 6.6 m fits inside the 16.5 m grass island with plenty of room.

### Textures (all at or under 1024 px)

| texture | size | used by |
|---|---|---|
| `tex/palette_albedo.png` + `tex/palette_orm.png` | 256² | All metal and plastic parts of the traffic lights and the street light. Colour swatches with nearest filtering; ORM is G = roughness, B = metal. Embedded in each GLB. |
| `tex/lens_albedo.png` | 128x384 | Unlit lens state (dark tinted polycarbonate with Fresnel rings) |
| `tex/lens_emit_{red,amber,green,red_amber}.png` | 128x384 | Emission masks for the signal states. **Not embedded; the lead copies them into the project.** |
| `tex/sign_atlas.png` (source `sign_atlas.svg`) | 1024² | 2x2 cells: STOP, give way, E12a crossing, brushed aluminium back |
| Monument | whale diff/nor/ARM 1k JPG, travertine colour/rough/normal 1k JPG | Embedded. This is why that GLB is 4.1 MB. |

## How to orient each prop from `heading_deg`

**Convention for every GLB:** at rotation 0 the front faces **Godot +Z**, which is Blender -Y; the glTF exporter converts it. The origin is the base centre at ground level, and units are metres.

roadgen defines `heading_deg = atan2(dx, dz)`. Rotating +Z by θ about +Y gives `(sin θ, 0, cos θ)`, which is that same heading. So **`rotation_degrees.y = heading_deg` points the prop's front along the heading.** I checked this against `roadgen.py`: the traffic lights and signs are placed 0.8 m outside the carriageway on the driver's right, and their heading points away from the junction, towards the oncoming traffic.

| prop | position | rotation_degrees.y | notes |
|---|---|---|---|
| `traffic_lights` | `pos` | `heading_deg` | The face then looks at the approaching driver. The mast arm extends along local -X, which is the **driver's left**, out over the lanes. That is correct for right-hand traffic and for the kerb-side position roadgen uses. Use the mast variant on avenues and boulevards (3+ lanes) and the post variant elsewhere. |
| `stop_signs`, `give_way_signs` | `pos` | `heading_deg` | Same convention as the traffic lights |
| `street_lights` | `pos` | `arm_heading_deg` | `arm_heading_deg` points from the lamp towards the road. The model's arm extends along local +Z. |
| `crossings` → `sign_crossing` | not given directly, see below | `heading_deg` (or +180; the sign is double-sided) | `pos` is the zebra centre at road level and `heading_deg` is the road direction. Place one sign on each kerb: `side = Vector3(cos θ, 0, -sin θ)`, `p = pos ± side * (width/2 + 0.8)`, `p.y += 0.15` (the sidewalk is 15 cm above the road; see "Heights" in the roadgen README). **Caveat:** `width` is L+R, and L and R are not always symmetric about the centreline. Ray-cast down to the sidewalk if a sign ends up in the kerb. On signalled junctions you may want to skip these signs, because the lights already control the crossing. |
| `roundabout_monuments` | `pos` | any (0 is fine) | The basin radius is 6.6 m and `island_radius` is 16.5 m |

```gdscript
var p := tl_scene.instantiate(); add_child(p)
p.position = Vector3(rec.pos[0], rec.pos[1], rec.pos[2])
p.rotation_degrees.y = rec.heading_deg          # street lights: rec.arm_heading_deg
```

## Runtime notes for the engine programmer

- **Signal states.** The lens surface is the material named `TL_Lens`; find it by name rather than by surface index. Create **five shared** `StandardMaterial3D` objects: off, red, amber, green and red+amber. Each one uses `albedo_texture = lens_albedo.png`, `emission_enabled = true`, `emission_texture = lens_emit_<state>.png` and an `emission_energy_multiplier` of about 3–6. Swap them with `set_surface_override_material()`. Sharing five materials across all 84 lights keeps them batchable, and no custom shader is needed. (A per-instance `instance uniform` shader would also work. I did not verify its Mobile-renderer support for 4.8 because the engine-reference folder doesn't cover it, so I did not rely on it.)
- **Street light at night.** Raise the emission of `SL_LED` (the base emission colour is warm white, strength 0 in the GLB). Do **not** give each of the 317 lamps an OmniLight/SpotLight on Mobile. Use emission plus a few real lights near the player, or a decal or light-cookie approach.
- **Performance.** You did not give a draw-call or triangle budget, and I could not find one in the project files, so I am reporting the raw cost rather than judging it against a budget:
  - **Street lights:** 317 × 408 = 129k tris and 2 surfaces each. That is more triangles than the whole Midtown road mesh (95k).
  - **Traffic lights:** 84 × 614–1,628 tris and 2 surfaces each.
  - **Recommendations:** use one `MultiMeshInstance3D` per prop type per tile. That brings the draw calls from about 900 down to about 2 per prop type per tile. Set `visibility_range_end` to about 250 m for the street lights, about 150 m for the signs and about 400 m for the traffic lights. Keep Godot's automatic mesh LOD on import.
  - **Trade-off:** a MultiMesh is culled as a single unit. Chunk it per tile, otherwise frustum culling stops working.
- **Textures.** Use VRAM-compressed import (ETC2/ASTC) for the sign atlas and the monument textures. The palette texture must stay **uncompressed and lossless, with nearest or no mipmap filtering**, or the colour swatches will bleed into each other.

## Sketchfab candidates (CC BY 4.0; they need a login, so the lead must download them)

I checked each one with `api.sketchfab.com/v3/models/<uid>`. All are CC Attribution and `isDownloadable: true`. Credit each as: model name, author, Sketchfab URL, "CC BY 4.0". I have **not seen these models up close**; I only read their metadata.

| prop | name | uid | author | tris | URL | note |
|---|---|---|---|---|---|---|
| traffic light | Traffic Lights [Street Assets Vol. 02] | ab3efdd259a54d4aba5f878eacbe3f20 | whisper.alt | 3,946 | https://sketchfab.com/3d-models/traffic-lights-street-assets-vol-02-ab3efdd259a54d4aba5f878eacbe3f20 | Close to budget; the style still needs checking |
| traffic light | FREE GAME-READY SMART TRAFFIC SIGNAL | 3834cd0712914db0ad7528c4b68e3e6d | arifxten3d | 38,352 | https://sketchfab.com/3d-models/free-game-ready-smart-traffic-signal-3834cd0712914db0ad7528c4b68e3e6d | Needs about 12x decimation |
| street light | Modern LED Solar Street Light FREE Low Poly | 1a7b3b671f1149268af9aab207e3fbee | LadyLionStudios | 3,940 | https://sketchfab.com/3d-models/modern-led-solar-street-light-free-low-poly-1a7b3b671f1149268af9aab207e3fbee | Has a solar panel (not a typical city lamp) |
| street light | LED Street Light & Sidewalk FREE Low Poly | 078618e8c6b74664b59b2c9b78f6023e | LadyLionStudios | 2,612 | https://sketchfab.com/3d-models/led-street-light-sidewalk-free-low-poly-078618e8c6b74664b59b2c9b78f6023e | The count includes a sidewalk piece |
| street light | LED street light | 626dd7c8f4964b52abd0304d57853e76 | daffyxxcoolxx | 24,452 | https://sketchfab.com/3d-models/led-street-light-626dd7c8f4964b52abd0304d57853e76 | Needs decimation |
| crossing sign | Pedestrians crossing european sign | f53c09224b014020be9121398796bbf9 | MartinDee | 328 | https://sketchfab.com/3d-models/pedestrians-crossing-european-sign-f53c09224b014020be9121398796bbf9 | Within budget |
| crossing sign | Pedestrian Crossing Sign | c8c7210c40624b71bd5f4644fdaa60f3 | Liquell | 1,194 | https://sketchfab.com/3d-models/pedestrian-crossing-sign-c8c7210c40624b71bd5f4644fdaa60f3 | |
| stop / give way | Soviet Road Signs (Single Model From Asset Pack) | bc83452e427647c098a93647244a66c0 | alex20010804 | 460 | https://sketchfab.com/3d-models/soviet-road-signs-single-model-from-asset-pack-bc83452e427647c098a93647244a66c0 | Vienna Convention faces; check the Cyrillic text |
| monument | Figure 8 Sculpture | 5d5dff084d854039aa38d5f272ba469a | robgon-art | 5,006 | https://sketchfab.com/3d-models/figure-8-sculpture-5d5dff084d854039aa38d5f272ba469a | Abstract modern piece, within budget |
| monument | Stone sculpture I. | fb6e253b75db40c3b38e3977ee60bc5c | 3dhdscan | 48,608 | https://sketchfab.com/3d-models/stone-sculpture-i-fb6e253b75db40c3b38e3977ee60bc5c | Photoscan, needs about 6x decimation |
| monument / fountain | Medieval Fountain Empty (Free) | 952a9c257db641229902c36abb97e8bc | wolfgar74 | 4,540 | https://sketchfab.com/3d-models/medieval-fountain-empty-free-952a9c257db641229902c36abb97e8bc | Old-town style |
| monument / fountain | Artemis Fountain | b9985a307aac41bbad4339fa46122d7a | rigsters | 50,016 | https://sketchfab.com/3d-models/artemis-fountain-b9985a307aac41bbad4339fa46122d7a | Classical, needs about 7x decimation |

Poly Haven alternatives (CC0, directly downloadable):
- `street_lamp_01` / `street_lamp_02` by Josh Dean (Victorian, 30k and 20k tris). Only suitable for a heritage district; it would take heavy decimation to reach 1.5k.
- `gothic_statue` by Benny Weimer (27.7k tris). It has a sword and chains, which I judged a poor fit for a roundabout.

## Honest limitations

- **The own-work props are clean but simple.** They have no grime, stickers or wear, and no normal maps on the poles. Up close they read as tidy, new street furniture, not as photoscans. They look right at driving distance; from about 2 m away a scan would beat them.
- **Sign faces are my drawings** of the Vienna Convention layouts. The E12a walker is my approximation, not the exact UN pictogram, and the STOP lettering uses Liberation Sans Narrow Bold rather than an official typeface. If you want the exact public-domain artwork, retry Wikimedia later (for example File:Vienna_Convention_road_sign_B2a.svg / B1 / E12a), rasterise it into the same atlas cells, and nothing else needs to change.
- **Aesthetic decisions for the art director:**
  - the pole colour, an anthracite RAL 7016-like grey (this is only a palette swatch, so it is easy to retint);
  - the white border on the traffic-light backboard;
  - the bronze whale as the city's roundabout monument.
- **Water** is a static dark, glossy material (`MN_Water`). It needs the project's water shader. Fountain jets would be a later VFX task, with their own particle budget and distance-based emission LOD.
- **LODs.** No hand-made LODs were authored; I rely on Godot's automatic import LOD. The whale was not decimated, because its 3.8k tris fit the 8k budget together with the base.

## Rebuilding

```bash
cd /tmp
python3 -I /home/claude/agents/props2/scripts/make_sign_atlas.py            # tex/sign_atlas.{svg,png}
python3 -I /home/claude/agents/props2/scripts/build_props.py                # all props -> glb/, previews/, stats.json
python3 -I /home/claude/agents/props2/scripts/build_props.py street_light   # a single prop
```

- `scripts/closeup.py <glb> <png> <z> <distance>` renders a quick close-up.
- Downloads are in `dl/` (`whale/`, `acg/`, plus `meta/` with the API search results and the Sketchfab verification JSON).
