# Madinati3D – Asset scouting report: public buildings (police, town hall, shops, gas, street, vehicles, hospital)

Scouted 2026-12-22. **Nothing was downloaded.** Only thumbnails were fetched, for visual checks (`thumbs/`, contact sheets in `sheets/`).

**Method**
- Ran about 150 Sketchfab API searches, with `downloadable=true` and sorted by likes.
- Kept only results whose licence is **CC Attribution (CC BY 4.0)** or **CC0**. Every NC, ND, Standard and Editorial result was filtered out automatically.
- Re-checked each top pick against `https://api.sketchfab.com/v3/models/UID` for licence, `isDownloadable` and faceCount (`raw/verify.json`).
- Checked the Poly Haven model catalogue (522 models, all CC0) and ambientCG (CC0 materials).
- Viewed thumbnails for about 210 candidates as labelled contact sheets. Cartoon, voxel, PSX and stylised models were rejected.

**Reading the tables**
- **Triangles** is the Sketchfab `faceCount`. Sketchfab counts faces as triangles. For packs, it is the total of all models in the pack.
- **Budget** means about 20k triangles per prop and about 100k per building exterior. Anything over budget is marked ⚠ and needs decimation or LODs.
- **Licence** is either **CC BY 4.0** (credit the author in the game's credits screen: model name, author, Sketchfab link, "CC BY 4.0") or **CC0**, which needs no credit.
- **Viewer URL** is `https://sketchfab.com/3d-models/<uid>`, which redirects correctly. Poly Haven models are at `https://polyhaven.com/a/<name>`.

---

## 1. Police station

| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Low rise wall to wall office building | dcf171dca9174000a0fa8d44660253d0 | aitortilla01 | CC BY 4.0 | 2,708 | Realistic photo-textured modern civic block, five to six storeys. Extremely cheap. Ideal **police HQ exterior** once a "POLICE / الشرطة" sign and a car park are added | Made as a Cities: Skylines asset: exterior only, baked lighting look, flat when seen up close |
| Low rise wall to wall office building (variant) | 1f341f8261af4fb6a0dc910c2aae37a6 | aitortilla01 | CC BY 4.0 | 1,423 | Same series, a tower-style variant. Could serve as a second precinct or offices | Same as above |
| Paris Police Station | 6314692176a44290b1ba432f9ea4840f | aitortilla01 | CC BY 4.0 | 6,367 | Realistic Haussmann-style stone facade. Classic, grand police HQ | Parisian architecture. Check for French signage or flags in the texture and repaint if present |
| Office - Assets | 16c1a779bb0a4055a26367741d39e059 | EvanPetrov | CC BY 4.0 | 30,368 (pack) | Very popular (2.2k likes) realistic PBR office kit: desk, chair, filing, corkboard, lamp, phone. Good for the **office and front desk area** | Retro 90s equipment (CRT, reel-to-reel). Split it into separate props |
| Metal Office Desk (Poly Haven `metal_office_desk`) | metal_office_desk | Poly Haven | CC0 | 6,898 | Photoreal steel desk, a classic precinct desk | 8k source textures: export at 1–2k |
| Modern Reception Desk (Marble, Wood & Metal) | e249711a3f8747baaaa37d606bc36d82 | CGlads | CC BY 4.0 | 3,015 | L-shaped **front desk**, light enough for a phone | Hotel-lobby look; a plainer retexture would suit a police station |
| Prison cell door | f8148fab4dc44903b9644170edf0e58c | Rivaldragon | CC BY 4.0 | 1,544 | Classic **cell bars** front with door. Very light, popular (433 likes) | Old and slightly worn style |
| Prison/Asylum Sliding Metal Door – 4096px | 9295e01ec9d34430acf2ffff9040931d | mark-peters | CC BY 4.0 | 29,944 ⚠ | High-quality solid cell door with hatch | Over budget and 4k textures: decimate and downscale |
| Metal School Lockers | 7f1460adacd346a4a68c3e5f7a5d0d43 | Zixel_3d | CC BY 4.0 | 4,112 | Clean blue metal **lockers**, light | Plain look |
| Locker | ed00cf5ea92741eab1d9ce1371681618 | loichuet1 | CC BY 4.0 | 10,302 | Very high-quality worn lockers (863 likes) | Grungy, with stickers and clutter (a bat) inside |
| Urban '10 Cop Enforcer | 745830362bb342128ef6509345606ffe | DanielZhabotinsky | CC BY 4.0 | 19,580 | Realistic fictional police SUV with a generic black/white livery. The author's cars are consistently clean and game-ready | US-style livery. Retexture to Madinati colours. The body is based on a real car the author does not name |
| Trinity '03 Cop Interceptor | 6a5c6c8a75764eea905541fd5b05e9bf | DanielZhabotinsky | CC BY 4.0 | 20,760 | Police sedan alternative, same quality | Shape resembles a mid-2000s Cadillac. US livery and flag decal need retexturing |
| Lowpoly Generic SUV Police | 259fc16c23d548ba8d5802c563d8ebdc | mk2design | CC BY 4.0 | 9,042 | Light and good-looking | ❌ **Reject unless remodelled:** clearly a BMW X5 with the kidney grille (trademark) |
| Barrier & Traffic Cone Pack | 23c4dfca76a24bf0b21894847867af2a | sabriayes | CC BY 4.0 | 5,138 (12 models) | Realistic concrete barriers, plastic barriers and cones with 2k PBR. Perfect for **checkpoints** | None significant |
| Traffic Cones | 822f8e30bad4469e808b8c32d9c8aa10 | hgowl22 | CC BY 4.0 | 2,836 | Clean cones, posts and drum | Author says "no texture": vertex or flat colours only |
| Police Crowd Barrier | 27146861408c43dfa6abeacf11f23988 | exiS7-Gs | CC BY 4.0 | 228 | Wooden police sawhorse, nearly free on performance | English "POLICE LINE" text; retexture to Arabic and English |
| Concrete Road Barrier 02 (Poly Haven) | concrete_road_barrier_02 | Poly Haven | CC0 | 42,578 ⚠ | Photoscanned concrete block, very realistic | Heavy: decimate to about 3k |

Rejected:
- "Police Station" by windofglass: interior only and dated.
- "City Police Station" by katarzynaszemla: cartoon.
- "Holding Cell" by local.yany: 142k triangles.
- "Police Offices" by A9908244: a floor plan, not usable.
- "Free Burned Police Cars": wrecks.

## 2. Town hall (البلدية)

| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Palazzo Cita | c66e34d04dde428c8f26ad672716d1d3 | Karpulya | CC BY 4.0 | 727 | A real 17th-century **municipal palace** with arcades and a clock tower, photo-textured. Looks right at street distance and costs almost nothing. The best civic exterior found | Low-poly photo facade, flat up close. Recognisable real building (no legal issue) |
| Prefettura Di Trieste | eb880e0abaac4f8095e0473bcfee99c7 | Karpulya | CC BY 4.0 | 636 | Grand government palace, photo-textured | Same as above. Very ornate European style |
| Palazzo Nuovo | 85dad4783ece4bbd910701d6faf43867 | Karpulya | CC BY 4.0 | 420 | Classical colonnaded civic building | Same |
| Crown Court (Old City Hall) in Lublin | 276d968cea0142a797ad0e9d11dd93b8 | HANGAR28 | CC BY 4.0 | 93,705 | Drone photogrammetry of a real former city hall. **Highest realism** among the buildings | Near the 100k ceiling. Large textures, baked lighting, includes a ground patch |
| Paços do Concelho – séc. XIX | 84f1f4395fcd440ca090933dcc32f803 | vfc3d | CC BY 4.0 | 91,668 | Realistic 19th-century town hall with a stairway | Heavy and dark textures |
| Neoclassical Building – Modular | 05d1a493f875482893e6df756420746d | rumesic | CC BY 4.0 | 62,800 | Modular neoclassical pieces for building a custom town hall | Mostly plain grey material; needs texturing work |
| Waiting Room Chairs | fd6f2c8d76ef4a1a8b932516284d50b0 | connorwassall | CC BY 4.0 | 9,258 | Waiting-area chairs with planter | College project; average materials |
| Waiting Chair (3-seat beam) | 76c028f787e049e4b6c3b8550f015f23 | creative_beast | CC BY 4.0 | 28,600 ⚠ | Exactly the steel beam seating found in government offices, very realistic | Over the 20k prop budget: decimate |
| Plastic Monobloc Chair / Modern Arm Chair (Poly Haven) | plastic_monobloc_chair_01 / modern_arm_chair_01 | Poly Haven | CC0 | 3,356 / 8,916 | Photoreal extra seating | Downscale textures |
| Stanchions | 02967a80a81c4ce897b9ba89fdba4142 | fifi.the.conqueror | CC BY 4.0 | 6,920 | Queue posts for the counters | Rope style (formal) |
| Poste separador queue Barrier | d9146a68827e4b1c854991bb9872046e | eventdesignws | CC BY 4.0 | 2,100 | Retractable-belt queue post, the modern standard | Simple |
| Modern Reception Desk (reuse from police) | e249711a3f8747baaaa37d606bc36d82 | CGlads | CC BY 4.0 | 3,015 | Use as **service counters**, repeated in a row | See above |
| service counter | 09625a75e42d423386ecff684f476e55 | Abideen | CC BY 4.0 | 3,440 | Basic counter block | Very simple, with "SERVICE" printed on it |
| Standard Flagpole | 9d36e5906d93444eacd4e1664504c29d | noobozkurt | **CC0** | 29,996 | Realistic steel **flagpole** with concrete base, pulley and halyard, 2k PBR. The flag is a separate object | Description says "8k triangles"; the API reports about 30k. Check and decimate |
| Animated Flag | 3aa23ffa68cb4cbba1acfe983f8f4b4c | noears6 | CC BY 4.0 | 3,388 | Animated cloth flag with a placeholder texture: put any Madinati or city flag on it | A remix ("credits to the original creator"). Credit both if the original can be identified |

Rejected:
- Town hall in Zobten: German signage, untextured surroundings.
- Rauma Town Hall: fine, but a Nordic brick look.
- "Flag Pole" by Ltaylor2k: a medieval banner.
- Flagposts pack: teardrop beach flags with logos.
- Courthouse models by novusod: dated.

## 3. Shops

### 3a. Supermarket / grocery
| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| General Supermarket – Furniture | 281dfe46d8cf495c8c6a9649ba344f8c | leoskateman | CC BY 4.0 | 19,428 (kit) | Realistic trimsheet PBR kit: shelves, gondola ends, freezers, baskets. Mobile-friendly | Comes as a parts layout; assemble in Godot |
| Modular Shelves | ae4e079225ee4982b61b048ea4c1081a | billionlioe | CC BY 4.0 | 6,156 | Realistic pegboard **gondola shelves**, two colourways | Empty; fill with products |
| Commercial Fridge | 2174e1e4f1f24f1a95aa110ee060f473 | foon. | CC BY 4.0 | 2,949 | Upright glass-door **drinks fridge** | Generic "Drinks" header (fine) |
| Beverage Coolers | 560361f7b1094e05b775dd0f4e186075 | jimbogies | CC BY 4.0 | 1,210 | Wall bank of walk-in cooler doors | "COLD BEVERAGES" header in English |
| Display Case for Groceries | 2b777f898a3d4ee9bf124390f0440b31 | k.che4in | CC BY 4.0 | 4,498 | Open multideck chiller for dairy and produce | Green trim colour |
| Five Section Display Freezer | 481f47dcd6f94250beb3d1cab5acc671 | MisaelJ | CC BY 4.0 | 35,252 ⚠ | Glass-door freezer row | Over budget, plain grey |
| Supermarket Checkout Counter | 6d85fce1370f446e91c7c3568ed07813 | doomgirlface | CC BY 4.0 | 10,500 | Checkout counter shape | Untextured white; needs materials |
| Shopping Cart | b96f896453b240ae804d0399f1faf027 | adrianxy | CC BY 4.0 | 2,220 | Realistic chrome cart, light | – |
| Poly Haven food + containers (food_apple_01, food_lime_01, food_avocado_01, long_life_food, cardboard_box_01, plastic_crate_01) | (names) | Poly Haven | CC0 | 1–17k each | Photoreal **products** for filling shelves without any brands | Use 1k textures and MultiMesh |
| Supermarket Potato Chips / Drinks Shelf | 4e4ccc3074f0474bbfa23611c46a4029 / 4f22309bf38e4941a3ea2237ac886acb | Rendevr | CC BY 4.0 | 41,006 / 105,652 | Photoreal fully stocked shelves | ❌ Real product packaging (trademarks) and heavy. Reject unless retextured |

### 3b. Cafe / restaurant
| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Canarian Cafe – Coffee Machine | 17042d9af8c5461e98876064fd80385d | lanzaboy | CC BY 4.0 | 16,544 | Realistic two-group **espresso machine** | Small manufacturer-style text on the front; blank it |
| Pub counter | e3fe5390541649a0bb4dee299e3b07e7 | chris_models | CC BY 4.0 | 10,886 | Wooden bar or **cafe counter** with stools, realistic (737 likes) | Pub styling; works for a traditional cafe |
| Coffee Cart 01 (Poly Haven) | CoffeeCart_01 | Poly Haven | CC0 | 27,659 ⚠ | Photoreal coffee station | Decimate |
| Bar Chair Round 01 / Outdoor Table Chair Set 01 (Poly Haven) | bar_chair_round_01 / outdoor_table_chair_set_01 | Poly Haven | CC0 | 14,373 / 9,828 | Cafe seating, including terrace | – |
| Canarian Cafe – refrigerated display | 25f3fef4f0aa4e1a9fc64e360eba418a | lanzaboy | CC BY 4.0 | 51,342 ⚠ | Cafe cake fridge | Heavy, and a "Pepsi Cola"-style header ❌. Retexture or skip |
| Small Cafe | 0c4d6d98c48c46e6b71f2914fd049c8e | dylanheyes | CC BY 4.0 | 62,260 | Clean modern cafe interior shell | Mostly empty; baked look |

### 3c. Clothes shop
| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Wardrobe Rack | 6cf5500314b34485b88e72d9a53b4855 | ngdkh | CC BY 4.0 | 4,141 | Two rolling **racks with realistic hanging clothes** | – |
| Metaretail: Gondola Rack Clothing | bbf6f986cf3b4e12938b42e03464ec6f | vmmaniac | CC BY 4.0 | 5,872 | Real retail-design shop fixture (wood and mesh) | Has no clothes |
| Clothes rack with hanger | 443cffc140bc403e975ca806192970b0 | neverfollow81 | CC BY 4.0 | 444 | Wall rail and shelf, very cheap | Simple |
| clothes hangers | 999d17921fdd4ee7bb9c0901e660c88e | sousinho | CC BY 4.0 | 4,896 | Realistic metal hangers | – |
| Mannequin Female | 5e9898a1ac2048d89fbcdfdb55f8c6b0 | sketchpunk | CC BY 4.0 | 30,350 ⚠ | Display mannequin | Over budget; T-pose |

### 3d. Pharmacy
| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Metaretail: Mueble Farmacia pared 1 | ed8ff616ee704df886f275f6ae594d90 | vmmaniac | CC BY 4.0 | 48,844 ⚠ | Modern **pharmacy wall shelving** from a real retail designer | Heavy for one fixture; bright green inserts |
| Metaretail: Mueble Farmacia Linden PRODU | 58b545ded60f40af91918e323ead239c | vmmaniac | CC BY 4.0 | 26,875 | Pharmacy gondola with products | "Linden" may be a client brand; check the texture for logos |
| Metaretail: Mueble Caja Farmacia | d6eabe7174bd458486d5e3cba8a8852d | vmmaniac | CC BY 4.0 | 1,224 | Modern pharmacy **counter** | Glossy concept-render look |
| Medicine shelf / Estante de medicamentos | c7b784ce2f3d40bea92a62abe5c70622 | P4J3.LS | CC BY 4.0 | 9,782 | Glass medicine cabinet with items | Dark, old-fashioned look |
| generic Paracetamol pill pack | d8ac3ce4b11f4350a3f2535f3121e040 | alsoliman905 | CC BY 4.0 | 1,240 | Generic medicine box for the shelves | Not visually checked |
| Medical Box (Poly Haven) | medical_box | Poly Haven | CC0 | 3,718 | First-aid box | – |

### 3e. Bakery
| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Baked goods | d1ae09e3cb8343bc8790b15928452906 | rigsters | CC BY 4.0 | 10,542 (12 items) | **Photogrammetry** breads, rolls and pastries, 500–900 polys each (1.7k likes). Perfect | – |
| Pastry refrigerator | e1f55492a959443b90de442d5631237d | mizorri93 | CC BY 4.0 | 1,619 | Curved-glass **bakery display counter** | Simple materials |
| Bakery Display Case | 50e0f0f7e37b4a80a6b809a8831835c2 | mmcmindes | CC BY 4.0 | 820 | Glass case | Glass only; minimal |
| Game Ready Bakery Asset Pack | 5fffce6e9a2d4c9b999e0f574d0b05f1 | meerschaumdigital | CC BY 4.0 | 20,182 | More pastries and breads, game-ready 2k | Not visually checked (sibling of the reviewed food pack) |
| Croissant / Hamburger Buns (Poly Haven) | croissant / hamburger_buns | Poly Haven | CC0 | 1,990 / 11,588 | Photoreal | – |

Rejected:
- Mini mart and 7 eleven by Pasha: real brand logos such as Sprite.
- SAMW Packaged Products: cartoon labels.
- Bakery Display Case 3D Model by qanitaarif and Vitrina de pan: cartoonish.
- Korean Bakery: stylised.
- Coca Cola Refrigerator: trademark.
- PSX supermarket sets: low fidelity.

## 4. Gas station

| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Gas station | eeb913b90b4344ddbd7852f82a7ef160 | Elbolilloduro | CC BY 4.0 | 51,967 | Complete scene: **canopy, pumps, shop, price pylon**, modern layout, fictional "6" brand (943 likes) | Author labels it "PSX style", so texture resolution is low-ish. Upgrade textures with ambientCG |
| Gas station Props | 8fcd52f1b12e4b4296589b4c6328b777 | Elbolilloduro | CC BY 4.0 | 12,659 | The props for the scene above: pumps, oil racks, ice box, shop goods | Same PSX caveat |
| gas pump | add0f902b9164718bd0540e88bf9927e | youoyouyou | CC BY 4.0 | 13,413 | Realistic **modern multi-grade dispenser**, PBR 1–4k, with a fictional brand ("Quality PROclean Gasoline") | Graffiti and stickers baked in. Clean up the albedo or retexture |
| Gas Station Stand – High-Quality | 53abc45c2c7b44078b8f0f03ec7bcf57 | parhammazloumin | CC BY 4.0 | 5,939 | Light pump with hose | Vintage-styled red pump |
| Gas & Fuel Station 3D model | e99f2da3f005494e8ba263e38547ad8a | Meet_Savani | CC BY 4.0 | 13,065 | Layout reference | ❌ Flat cartoon colours |
| Shop building: reuse aitortilla01 low-rise blocks or a Poly Haven `rollershutter_door` | – | – | – | – | A small shop can be kitbashed | – |

Rejected:
- Shell Self-Service Gas Pump, Shell gas pump and PEMEX/Petron stations: trademarks.
- Vintage pumps with Texaco "Fire-Chief" art: trademark.
- 3 fuel dispensers: stylised.
- A GAS STATION by drcrazzie: 104k and dated.

**No high-fidelity modern canopy exists under a legal licence.** Recommendation: use the Elbolilloduro canopy, or a simple box canopy built in Godot, with ambientCG metal and plaster materials (e.g. `Concrete034`, `Plaster001`). Add the youoyouyou pump.

## 5. Street furniture

| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Various Low-Poly Street Lights | 1173b0c4d9b0400bbeaafbee0e94ca59 | kmb_jr | CC BY 4.0 | 10,987 (set) | Several **modern street lights** (cobra-head, double-arm, globe), realistic materials | Simple materials |
| Double Street Light – Low Poly | 0d465ab50a164d388dace8448ea2c120 | marcosnegrao | CC BY 4.0 | 16,556 | Modern double-arm boulevard pole, typical of Middle-East avenues | Untextured grey (fine for steel) |
| Street Light Pole – Low Poly | df766545c1af4184b7f0291147b21b5d | marcosnegrao | CC BY 4.0 | 9,256 | Single-arm version | Same |
| Pedestrian Traffic Light | 2f720ea69cb2407ba8598c02305ce524 | ASA21 | CC BY 4.0 | 1,491 | Modern pole with red/green pedestrian signal | – |
| Low Poly & Game Ready Traffic Light | 79e7769b03c44ff19fec4e802e4df0aa | raiseriggytherun | CC BY 4.0 | 3,056 | Mast-arm **traffic signal** with street light | US style |
| McCain 8-Inch Leotek Traffic Signals | f337235e23b74adf8dec003e883e84f6 | Signalrenders | CC BY 4.0 | 16,416 | Very realistic signal heads (red/amber/green states) | Named after real manufacturers; no visible logos. Heads only |
| Standard Bus Stop | 32cc4c5f6aa147acabdb173e2d2373fa | pukkafilms | CC BY 4.0 | 11,616 | Modern glass **bus shelter** with ad panel, bollards and bench | Ad poster texture: replace with your own |
| Modern Bus Stop Shelter | 2904d92a65b947e7bed44319bc320e84 | Ottto3ds | CC BY 4.0 | 4,840 | Lighter modern shelter | Simple |
| Public Bin (Free) | f4440ba1c72f42bb887110ada7dcf3ca | ChubbyPanda | CC BY 4.0 | 3,952 | Realistic green **wheelie bin** | – |
| Urban Trash Bins Pack | 18e29dd7bab646cda2f50ea6abdae4e2 | kurmanin | CC BY 4.0 | 11,570 (pack) | Several realistic street and park **litter bins** | – |
| dumpster | 989ea7f01b924859b3484ee27103e8d9 | YJ_ | CC BY 4.0 | 11,193 | Realistic commercial dumpsters (689 likes) | Graffiti on one variant |
| Fire Hydrant | d012d05e8bca49928a2944e043d93fb7 | TraianDumbrava | CC BY 4.0 | 4,227 | Realistic weathered red **hydrant**, light | – |
| Fire Hydrant | cc6968cdaec44f7c8f82b0b4f38a1e1b | iedalton | CC BY 4.0 | 19,648 | Higher-detail alternative | Near budget |
| Fire Hydrant (Poly Haven) | fire_hydrant | Poly Haven | CC0 | 86,316 ⚠ | Photoreal | Far too heavy; LOD or decimate only |
| Worn street signs | e8a1cfe8e0254e4e8b9edaf96c23e259 | nkilstrup | CC BY 4.0 | 17,748 | European/Vienna-convention **road signs** (round prohibition, triangle warning), the system Arab countries use | Worn look. Some textures come from Textures.com, which allows use inside a game but not as standalone texture files |
| Road Signs | c39bf97110494b5db3de84165211f592 | FrodoUndead | CC BY 4.0 | 14,252 | Big, popular pack (1.4k likes) | US MUTCD signs (yellow diamonds), less fitting |
| Modern Bench 1 | caa4515e36444e4c8c100296463e83c1 | luca3d | CC BY 4.0 | 1,988 | Modern wood and steel public **bench** | – |
| Modular Street Seating (Poly Haven) | modular_street_seating | Poly Haven | CC0 | 25,156 ⚠ | Photoreal modular benches | Decimate slightly |
| Street Asset Pack | f3eb47d02e2e4ab290e66752fa354b48 | vmatthew | CC BY 4.0 | 37,840 (pack) | 1.6k likes. Signs, metal barriers, drum, cone, bins, crates, 2k PBR | Signs are US-styled |
| City Props Collection (volume 2) | 2f52ea53c58e455f9b69d11f58763c96 | TampaJoey | CC BY 4.0 | 52,212 (pack) | Bus shelter, lamps, planters, kiosk, bins | The author adds a "NoAI" note (no AI training). That does not affect game use |

Rejected:
- Kawaii Traffic Light: cartoon.
- Japanese traffic assets: Japanese text.
- Soviet bus stops: wrong style.
- PSX packs: low fidelity.
- Abandoned street lights: wooden utility poles.

## 6. Vehicles

| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Shvan '92 Ambulance | 2856dd3c61f940909dced9a5c0379484 | DanielZhabotinsky | CC BY 4.0 | 25,943 | Realistic generic **ambulance van**, fictional model. The author explicitly allows any use | US "911 / First Responder" livery and US flag: retexture with red crescent / Madinati EMS. Slightly over 20k |
| Ambulance Van | 3b1c46b48d1e4fbca113916774126899 | axi0m | CC BY 4.0 | 5,405 | Modern box ambulance, very light | "EMR" text and a US flag; some textures "sampled from various sources" (provenance risk) |
| Kiri '10 | 7fd6e15785fa4aa9bfd6e31eb7c97ba6 | DanielZhabotinsky | CC BY 4.0 | 13,035 | Modern generic economy sedan, updated in 2025. **Best taxi base**: retexture the body to taxi colours and add a roof sign | Needs your taxi livery |
| Fairheaven LT '80 Taxi | 7da68ec2677f4abd8e31e9998b497a67 | DanielZhabotinsky | CC BY 4.0 | 18,831 | Ready-made taxi | 1980s US style |
| City Bus – rigged (РоАЗ-5236) | 36646fcf41da498ca24a02f4b6fb1d95 | grox777 | CC BY 4.0 | 5,564 | Modern low-floor **city bus** with interior seats, rigged doors and wheels, realistic. Amazing for the poly count | Cyrillic destination text: retexture |
| Generic Town Bus | 14fe03d792914d51b6c6250b393c44fd | own.guest | CC BY 4.0 | 55,542 | Realistic 80s/90s transit bus (1.1k likes) | Heavy for a vehicle. Retro |
| Coach bus | 89866d7d4a314f1f81b024280b1cf416 | own.guest | CC BY 4.0 | 11,210 | Intercity coach | Retro |
| European Delivery Van | 0b2f1ad95a79419f9a092420024d329c | evan.hiltz | CC BY 4.0 | 21,317 | Realistic panel **delivery van** | Styled after a 1970s Mercedes TN. Make sure no star logo is on the grille |
| Shvan '92 | 09d718c9cf72401b8534d265a06a803f | DanielZhabotinsky | CC BY 4.0 | 23,045 | Generic panel van; recolour for deliveries | US 90s van style |
| Generic civil service vehicles pack | 8ff2a13f30914932a70c7950cfa58465 | comrade1280 | CC BY 4.0 | 92,709 (pack) | Police, ambulance, bus, taxi, fire and garbage trucks in one pack (1.2k likes) | Older-gen look; US liveries |

Rejected:
- 2001 Crown Victoria Taxi/Police and 2006 Crown Victoria: Ford trademark plus "Yellow Cab".
- Isuzu Erga Mio: real brand plus Japanese text.
- Hummer H3 / Dodge Charger Pursuit: trademarks.
- "GTA V – Brigham (Ambulance)": a **ripped game asset**, illegal.
- Low-poly vehicle packs: stylised.

## 7. Hospital props

| name | uid | author | licence | triangles | why it fits | concerns |
|---|---|---|---|---|---|---|
| Hospital Room | 39d5f1555a26402ab1a54ffbaa8afec1 | UgurYksk | CC BY 4.0 | 25,105 (kit) | 1.2k likes. Bed, monitor, cabinet, IV, walls and door, Substance-painted, realistic | Kit total; split it up |
| Hospital Ward bed | 1d7218c8fc424a20b709f9fe9c51796b | Harshitverma | CC BY 4.0 | 10,000 | Modern ward **bed** with rails and wheels | Fairly simple materials |
| Hospital Bed | 0e974ea6eb9a4c069c56f152ae5162a4 | ansh_artis | CC BY 4.0 | 28,279 ⚠ | Realistic adjustable bed with bedding | Over budget |
| Wheelchair | 54911b7d81a44991804c87c6fc58c4df | maxencerouillet | CC BY 4.0 | 9,518 | Realistic steel **wheelchair** (437 likes) | Slightly worn |
| WheelChair | f0ef4adc17ee4929b40e894c608061ea | loichuet1 | CC BY 4.0 | 8,386 | Clean alternative | – |
| Wheelchair 01 (Poly Haven) | wheelchair_01 | Poly Haven | CC0 | 40,252 ⚠ | Photoreal | Decimate |
| Bed Curtain and Vital Signs Monitor | 295ed50eeaa249e8bbeed7b305d3da71 | EDIIIC | CC BY 4.0 | 8,812 | Ward **curtains** and a rolling vital-signs monitor, made for a medical VR simulation | – |
| Heart Rate Monitor | 2bb09c6144a84f3fa2c860a52f1cf473 | bogdan.g | CC BY 4.0 | 9,697 | **ECG/patient monitor** on a roll stand | Add your own screen texture |
| Monitor with heart rate | 2ef959da5773478383bc46e3bcbc3e8a | sousinho | CC BY 4.0 | 1,180 | Wall/desk monitor with a realistic ECG screen | – |
| CT Scanner | cb17c5eed1cd43a2aa2787a8ec4bb612 | junwei0612 | CC BY 4.0 | 22,120 | Realistic **CT gantry and table**. Best radiology centrepiece | Slightly over 20k |
| MRI MACHINE | 8f1366a4b566463992ebaa32905c52cf | jeun13 | CC BY 4.0 | 35,700 ⚠ | Recognisable closed-bore **MRI** with table, clean | Over budget; small logo-like decal on the side, so check the texture |
| Hospital X-Ray with Table | 31e022d372a842d9b91d6cb7fd43dd10 | melaniedouglas135 | CC BY 4.0 | 5,134 | **X-ray** tube stand and table | Slightly simple and saturated colours. The weakest of the three radiology picks |
| Medical X-ray Image Viewer | 1caaa90f0e6b48d08109e517ddd8aab0 | re1monsen | CC BY 4.0 | 12,512 | Lightbox with real-looking films, great radiology-room dressing | 4k textures: downscale |
| Ultrasound Machine | 0d4593f431f94de9a94815ec2c7715e9 | liuuzaki | CC BY 4.0 | 75,691 ⚠ | Very realistic cart ultrasound | Heavy; resembles a GE unit (check for logos) |
| Ambulance Stretcher 2 | 9fe5c15944914774a4ff1fe1193bc0d2 | s.danishshah57 | CC BY 4.0 | 15,281 | Clean modern **ambulance stretcher** | Few likes (verified visually) |
| Electric gurney for ambulance | ce844c86a27c4003a63fe0d18923b339 | birdf5994 | CC BY 4.0 | 25,196 ⚠ | Realistic yellow powered stretcher | Design closely mimics a Stryker Power-PRO. Check for logos |
| Iv drip stand | b503f5749e5841139f3bdd0bec20a7a6 | saba.nazir | CC BY 4.0 | 12,822 | IV pole with bag | – |
| Medical Cart | 2a0a574f9e374702af8c415fce296f45 | NicolasVB | CC BY 4.0 | 17,780 | Realistic nursing cart | – |

Rejected:
- Sci-Fi MRI / VitaCore-X: sci-fi.
- Old hospital beds, gurneys and PS1 horror props: horror style.
- MRI by wazerh36: actually a C-arm, mismatched.
- Complete CT Scanner for Unity: 95k and untextured.

---

## Top picks (best 1–2 per category)

1. **Police station**
   - *Urban '10 Cop Enforcer* (DanielZhabotinsky, 745830362bb342128ef6509345606ffe, 19.6k, CC BY). Retexture the livery.
   - *Low rise wall to wall office building* (aitortilla01, dcf171dca9174000a0fa8d44660253d0, 2.7k, CC BY) as the HQ exterior.
   - Interior and props: *Office – Assets* (EvanPetrov), *Prison cell door* (Rivaldragon) and *Barrier & Traffic Cone Pack* (sabriayes).
2. **Town hall**
   - *Palazzo Cita* (Karpulya, c66e34d04dde428c8f26ad672716d1d3, 727 tris, CC BY).
   - *Standard Flagpole* (noobozkurt, 9d36e5906d93444eacd4e1664504c29d, CC0) with *Animated Flag* (noears6).
   - Interior: *Waiting Room Chairs* (connorwassall) and queue posts.
3. **Shops**
   - *General Supermarket – Furniture* (leoskateman, 281dfe46d8cf495c8c6a9649ba344f8c, 19.4k, CC BY).
   - *Baked goods* photoscans (rigsters, d1ae09e3cb8343bc8790b15928452906, 10.5k, CC BY).
   - Extras: *Commercial Fridge* (foon.), *Wardrobe Rack* (ngdkh), *Canarian Cafe – Coffee Machine* (lanzaboy) and *Metaretail pharmacy counter* (vmmaniac).
4. **Gas station**
   - *Gas station* scene (Elbolilloduro, eeb913b90b4344ddbd7852f82a7ef160, 52k, CC BY), with its PSX-texture caveat.
   - *gas pump* (youoyouyou, add0f902b9164718bd0540e88bf9927e, 13.4k, CC BY).
5. **Street furniture**
   - *Street Asset Pack* (vmatthew, f3eb47d02e2e4ab290e66752fa354b48, CC BY).
   - *Various Low-Poly Street Lights* (kmb_jr, 1173b0c4d9b0400bbeaafbee0e94ca59, CC BY).
   - Extras: *Standard Bus Stop* (pukkafilms), *Pedestrian Traffic Light* (ASA21), *Worn street signs* (nkilstrup), *Public Bin* (ChubbyPanda) and *Fire Hydrant* (TraianDumbrava).
6. **Vehicles**
   - *City Bus – rigged* (grox777, 36646fcf41da498ca24a02f4b6fb1d95, 5.6k, CC BY).
   - *Shvan '92 Ambulance* (DanielZhabotinsky, 2856dd3c61f940909dced9a5c0379484, 25.9k, CC BY).
   - Taxi base: *Kiri '10* (DanielZhabotinsky).
   - Delivery: *European Delivery Van* (evan.hiltz).
7. **Hospital**
   - *CT Scanner* (junwei0612, cb17c5eed1cd43a2aa2787a8ec4bb612, 22k, CC BY).
   - *Hospital Room* kit (UgurYksk, 39d5f1555a26402ab1a54ffbaa8afec1, 25k, CC BY).
   - Extras: *Wheelchair* (maxencerouillet), *Bed Curtain & Vital Signs Monitor* (EDIIIC), *Ambulance Stretcher 2* and *MRI MACHINE* (jeun13).

### Gaps and weak spots
- **Police station exterior:** no legal, realistic, purpose-built modern police station exists. Repurpose a civic or office block and add signage, a fence and a car park.
- **Modern gas-station canopy:** the only complete legal set is PSX-style. Plan to retexture it or build a box canopy with ambientCG materials.
- **Emergency vehicles:** every legal ambulance and police car carries US-style livery. All need a Madinati retexture (also strip the US flag decals).
- **Radiology:** the CT is good. The MRI is acceptable but over budget. The X-ray machine is the weakest pick and may need art polish.
- **Supermarket stocked shelves:** the photoreal stocked shelves carry real brands, so fill empty shelves yourself with CC0 Poly Haven food and boxes plus your own fictional packaging.
- **Supermarket checkout:** the only checkout counter is untextured.

### CC0 ground and building materials (ambientCG)
`Asphalt031`, `Asphalt033`, `Road012A`, `PavingStones150`–`153`, `Tiles139`–`143`, `Concrete034`, `Concrete047A`–`049`, `Plaster001`, `Plaster007`, `PaintedPlaster017`. Use the 1K or 2K JPG variants.

### Credits template (CC BY 4.0)
`"<Model name>" by <author> (https://sketchfab.com/3d-models/<uid>) is licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Modified: retextured/decimated.`
