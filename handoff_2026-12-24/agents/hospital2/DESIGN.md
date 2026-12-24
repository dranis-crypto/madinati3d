# Madinati3D – Hospital v2 (research + design, nothing built yet)

Folder: `/home/claude/agents/hospital2/`. Plans: `plans/*.png`. Layout data: `layout.py` (one source for the plans and the room tables). Renderer: `plans.py`. Room tables: `table.py`. Nothing in `/home/claude/hospital` or `/home/claude/godot` was changed.

---

## ملخص للمالك (بالعربية)

**ما الذي نحتفظ به؟** الطابق السفلي (الكراج −1) كما هو: الأعمدة، الممرات، مخزن الأدوية، مخزن السلع، مكان سيارتي الإسعاف، ونقطة الوحدة الطبية المتنقلة، والمصعدان. نضيف إليه شيئين صغيرين فقط:
1. **فتحة جديدة بعرض 6 م في الجدار الشرقي**، في نهاية الممر الموجود أصلاً. منها يدخل المنحدر الجديد.
2. **مصعد خدمات وسلم** في فتحة النفق القديم. هكذا يصبح للكراج مخرج نجاة ثانٍ.

**المنحدر الجديد:** منحدر مستقيم مغطى بسقف على الجانب الشرقي. ينزل من مستوى الشارع الشرقي (−0.8 م) إلى الكراج (−4.6 م). ميله 13% فقط، وفي بدايته ونهايته جزء أخف ميلاً حتى لا تحتك سيارة الإسعاف بالأرض. المنحدر الحالي ميله 16.4%.

**البوابة وزر «فتح»:**
- الحاجز والباب الملفوف موجودان معاً في أعلى المنحدر، **على بعد 22 م داخل الموقع**. السيارة التي تنتظر لا تقف على الطريق أبداً. المعيار هو 15 م على الأقل.
- يظهر زر **«فتح»** فقط للطاقم المسموح له: الطاقم راجلاً، ومن رتبة مسعف فما فوق بسيارته الخاصة، وأي مسعف في المناوبة يقود الإسعاف. من لا يحق له الدخول يرى الزر مقفلاً مع السبب.
- الضغط يفتح الباب في 3 ثوانٍ ويرفع الحاجز.
- **الخروج مفتوح دائماً تلقائياً**، فلا يُحبس أحد في الكراج.
- إذا كان أي شخص أو سيارة تحت الباب أو الحاجز، **لا يُغلَق أبداً** ويعود إلى الفتح.

**مشكلة الحاجز الحالي:** الحاجز اليوم على حافة الموقع، فالسيارة التي تنتظر تقف على الرصيف والطريق. في التصميم الجديد **لا يوجد أي حاجز على مداخل الجمهور أو الإسعاف أو الخدمات**. الحاجز الوحيد هو حاجز الكراج، وهو بعيد عن الشارع.

**مداخل الموقع:** كلها تستعمل الوصلات الموجودة في الطرق الحالية، فلا حاجة لتعديل الطرق.
- الجمهور من الشارع الأمامي: دخول عند x −18، ثم منطقة إنزال مغطاة ومواقف للزوار (نحو 20 مكاناً، منها مكانان لذوي الإعاقة)، وخروج عند x 6.
- الإسعاف: من الشارع الأمامي عند x 30 (إشارة ضوئية بأولوية للإسعاف)، ثم ساحة إسعاف دائرية أمام باب الاستعجالات، ثم ممر باتجاه واحد نحو الشمال يوصل إلى الكراج أو إلى الشارع الشرقي.
- الطاقم والخدمات والشرطة ونقل الجثث: من الشارع الشرقي إلى ساحة خلفية وطريق خدمات بلا حاجز.

**الطابق الأرضي:**
- **الاستقبال مكتب مغلق للطاقم:** بابه الوحيد من بهو الطاقم الداخلي (للطاقم فقط). يخدم الزوار من خلال **شباك بأربع نوافذ** فيه حاجز حقيقي، والزوار يقفون في جهة البهو (الرخصة، والتسجيل، وطلبات الدم والدواء، والخروج).
- بهو رئيسي بارتفاع طابقين، وفيه ومقهى، ومصلى للرجال ومصلى للنساء، ودورات مياه ووضوء، ومكتب الأمن.
- الصيدلية بثلاثة شبابيك صرف.
- **قاعة ندوات صحفية** لها باب خارجي خاص بالصحفيين.
- المخبر وبنك الدم.
- الأشعة: أشعة سينية، وسكانير بجانب غرفة الإنعاش، ورنين مغناطيسي بمناطق الأمان الأربع.
- **حديقة استشفاء مكشوفة في الوسط** (فناء على طريقة الدار الجزائرية).
- غرف ملابس الطاقم، وفيها نقطة بداية المناوبة.
- **مشرحة كاملة:** انتظار العائلات، وغرفة التعرّف على الجثث للشرطة، وثلاجات، وغرفة تشريح، ومكتب الشرطة العلمية.
- **الاستعجالات كاملة:** مدخل للراجلين ومدخل للإسعاف منفصلان، وغرفة إزالة التلوث، وغرفتا فرز، وعزل، وغرفة الشرطة، والجبس، وأربعة أسرّة علاج، وغرفة إنعاش بسريرين.

**الطابق الأول:**
- جناح العمليات: غرفتا عمليات، وممر معقّم، وتجهيز معقّم، وتعقيم مركزي، وإفاقة بأربعة أسرّة، وانتظار للعائلات.
- الإنعاش: 5 غرف، وغرفة عزل، ومحطة مركزية، وكلها تطل على الحديقة أو الخارج.
- الأمومة: غرفتا ولادة، وإيكوغرافيا، وحديثو الولادة مع **نافذة يرى منها الزوار المواليد**، وغرفة ما بعد الولادة.
- العيادات الخارجية (3)، والجناح (4 غرف، وهي أسرّة الاستيقاظ بعد الإصابة)، والعلاج الطبيعي، وتصفية الدم (5 مقاعد).

**السطح:**
- **مهبط مروحيات** 21×21 م فوق الاستعجالات، ومعه **مصعد أسرّة مخصص**: الاستعجالات ↔ العمليات ↔ المهبط.
- جناح إداري صغير (اقتراح): مكتب مدير المستشفى مع شرفة، ورئيس الأطباء، وقاعة اجتماعات، والتوظيف، ومكاتب الأطباء، وغرف المناوبة، واستراحة الطاقم.

**ما الذي يجعله مختلفاً عن الألعاب الأخرى؟**
- كل غرفة لها مهمة لعب: الفرز بالألوان، والأشعة ثم التشخيص، وفحص المعادن قبل الرنين، والعينات بالأنبوب الهوائي، وصرف الأدوية، والتعقيم قبل العملية، والولادة، ونافذة المواليد، والتعرّف على الجثث وتقرير التشريح للشرطة، والندوات الصحفية، والمهبط.
- المسارات منفصلة كما في المستشفيات الحقيقية: الزوار، والإسعاف، والطاقم، والبضائع، والجثث، والشرطة.

**قرارات المالك (تمت الموافقة):**
1. **اللافتات بالعربية فقط.**
2. **جناح الإدارة العامة على السطح:** مكتب مدير المستشفى (مع شرفة)، ومكاتب **النواب الثلاثة**، وقاعة اجتماعات الإدارة، والسكرتارية والانتظار. الدخول من باب واحد عبر السكرتارية، **للرتب المرخّصة فقط** (صلاحية جديدة `direction`). خارج الجناح: التوظيف وغرف المناوبة واستراحة الطاقم.
3. ارتفاع الطابق 4.2 م.
4. نحتفظ بالكراج −1 فقط من المستشفى القديم. لا حاجز على مداخل الجمهور والإسعاف. بوابة الطاقم بزر «فتح» كما في §7-8.

**تمت الموافقة:** صلاحية دخول الإدارة العامة `direction` تبدأ من رتبة **رئيس الأطباء** فما فوق، ويُضاف إليها النواب المعيَّنون.

---

## 0. Owner decisions (approved, 2026-12-23)
- **Signs in Arabic only** (no French or English on in-game signs; pictograms stay).
- **Roof direction suite (level 2, z 8.4):**
  - One controlled entrance through the secretary & waiting room A0 (intercom + badge).
  - Director's office A1 with a balcony; three deputy offices A2–A4; direction meeting room A5; corridor SCR.
  - Outside the suite: HR A6, on-call A8, lounge A7.
  - New perm **`direction`**: rank `chief` and above + appointed deputies (**owner confirmed**).
- Floor height 4.2 m. Only garage −1 kept. No barrier on public or ambulance access. Staff gate with "فتح" as in §7–8.
- **Reception (owner note):** H3 is an **enclosed staff room** (x −9…−2, y 3…7.6, next to a 3 m public passage hall → mall at x −12…−9), not an open desk.
  - Its only door opens from the staff lobby C2b (SL lift + locked door from the mall), perm `staff`.
  - The public is served through a **4-window counter**: a 1.05 m counter + glass to 2.4 m along y 3.0, with full-height collision. Interaction points are on the hall side (licence, registration, blood/medicine requests, discharge); staff chairs are on the inside, pulled back with free space in front.
  - The SL shaft moved to y 9.6…12.6 behind it.
- **Atrium void** reduced to x −14…2, y −3…3 so that the enclosed reception (y 3…7.6) has a real ceiling.
- **3D build** (done, see §13, `BUILD_NOTES.md`, `build/`).

## 1. Plans delivered

| file | content |
|---|---|
| `plans/01_site_plan.png` | Site plan on the real road meshes (`midtown_roads.glb`): entrances, lanes, parking, plaza, ambulance yard, ramp, gate, service road, flows, levels, dimensions |
| `plans/02_ground_floor.png` | GF plan, every room with ID, EN/AR name, size and area; door schedule (colour = door type); garage columns ghosted (green) |
| `plans/03b_flows_gf.png` | GF flow diagram: public, walk-in ED, ambulance stretcher, staff, goods, deceased, police |
| `plans/03_first_floor.png` | 1F plan |
| `plans/04_roof_helideck.png` | Roof, level-2 pavilion, helideck (FATO/TLOF/net, approach paths, columns) |
| `plans/05_garage_access.png` | Kept garage −1 + new portal, ramp plan, long section A-A with heights, enlarged gate detail with trigger/safety/exit zones |

All dimensions are metres in **hospital local coordinates** (x east, y north, z up). Godot = (28 + x, 8.45 + z, −150 − y). Grid ticks are 2 m on the floor plans and 4 m on the site plan.

I checked every plan image myself and re-rendered them after fixes. These were fixed: Arabic letters (matplotlib 3.11 shapes Arabic itself, so pre-shaping broke the letters), overlapping rooms, unreachable rooms (dialysis, morgue lobby, ICU rooms 1/4), and an ED handover with no stretcher door. `layout.overlaps()` now reports no overlaps except intended ones (desks inside the hall, BL1 inside the helideck lobby).

---

## 2. Site analysis (what the design must respect)

| constraint | value | source |
|---|---|---|
| Site | local x −38…38, y −39…39 (Godot x −10…66, z −189…−111) | `roadgen.py hospital_box`, `CITY_PLAN.md §4.4` |
| Roads | **South:** Hospital Avenue 2+2. Asphalt starts at y −41.5, sidewalk y −39…−41.5, existing driveway aprons at **x −20…−16, 4…8, 28…32**. **East:** East St 1+1. Carriageway x ≈ 40.5…48, sidewalk x 38…40.5, **apron at y 29…35** (`h_staff`). **North:** roundabout approach only for x > 5. **West:** no road. | raster of `midtown_roads.glb` (`work/glbprobe.py`, `work/roads_local.png`) |
| Road heights vs site z 0 | South −0.45…−0.72. East −0.2 (south end) … −0.86 (north end). North −0.8…−0.9 | terrain grid `terrain_-490_-1090_410_840.npz` (`work/heights.py`) |
| Junction control | x 30 apron = ER road, **one-way in, signals with ambulance pre-emption** (`jh_site58`). x −18 in, x 6 out (give way). East apron = private gate | `design/roads.json` |
| Kept garage −1 | x −38…20, y −36…8, floor −4.6, slab underside −0.6 (clear height 4.0). Columns x {−25.5, −18, −10.5, −3, 4.5, 12} × y {−19.7, −3.7, 2.7}. Two-way aisles 6 m at y −11.7 and −27.7. Lift fronts x 2.6/5.4 at y 7.52. Stores, ambulance bays, MMU (−9, 4.2). North wall opening x −9…−2 (old tunnel) | `hospital/garage.py`, `props.py`, `ems_config.json` |
| Current problem | Barrier pivot at (36.2, 28.75), 1.8 m from the property line. A car waiting for it stands on the sidewalk or street. The ramp is 16.4 % with no transitions and a 21 m tunnel | `hosp_build.py`, `garage.py` |

**Consequences used in the design:**
- The **garage roof long spans** are y −36…−19.7 and −19.7…−3.7, about 16 m each. These areas carry only plaza, lanes and planters; raised planters are needed because there is no deep soil. The building sits on y ≥ −6, where it can stand on the garage column rows −3.7, 2.7 and the 8 m wall. Building grid x lines = garage lines (−25.5 … 12) + façade 20 (garage east wall).
- **The NE court is at road level (−0.8).** So the ramp only has to drop 3.8 m, not 4.6 m, and the north service platform at GF level is naturally a 0.8 m loading dock.
- **The garage aisle y −11.7 already runs to the east wall.** A 6 m portal there connects a straight ramp to the kept garage with no tunnel.
- All access uses the **existing road aprons**, so no road regeneration is needed.

---

## 3. Research: what real hospitals do (and what I took from it)

| topic | finding | used for |
|---|---|---|
| ED entrances | The ACEM guidelines ask for dedicated, exclusive ambulance access with an airlock, at least 2 spaces per 4 × 6 m vehicle, direct access to triage and resus, and a decontamination room reachable from the ambulance bay without crossing the ED, private from public view ([ACEM ED design](https://acem.org.au/Documents/Guidelines/Emergency-Department-Design)) | Separate walk-in (E1) and ambulance (E3) doors; decon E2 with its own outside door; ambulance yard with 2 standby bays |
| Triage | Triage first: single point of entry next to both entrances, with sight of the waiting room (ACEM, above) | E6/E7 between E1/E4 and E3/E8 |
| Resus / isolation | Trauma room ≥ 30 m²; CT close by; at least 1 isolation room with anteroom next to triage; a behavioural/police room ≥ 16 m² (ACEM, above). Streaming hot/warm/cold and imaging next to the ED ([HBN 15-01](https://www.england.nhs.uk/wp-content/uploads/2021/05/15_01final3_v3.pdf)) | E16 resus 50 m² next to CT (IM6) and BL1; E9 isolation; E10 police room 14 m² (game scale) |
| Imaging | General X-ray ≈ 30 m², CT ≈ 45 m², MRI ≈ 42 m²; imaging on GF next to Emergency; MRI in 4 zones ([DHA imaging](https://services.dha.gov.ae/tahpi-app/HealthFacilityGuidelines/Guidelines/FileContent/Preview/DHAHFG/DHA_part_b_medical_imaging_general)). Zones I–IV, zone IV = magnet room, no ferrous objects ([MRIquestions – ACR zones](https://mriquestions.com/acr-safety-zones.html)) | IM5 31 m², IM6 37 m², IM3 52 m²; zones II (IM1) → III (IM2) → IV (IM3); "metal check" gameplay |
| Lab / blood bank | Lab close to ED, ICU, OR and birthing unless a tube system exists; specimen reception at the entry with the pneumatic tube station; alarmed blood fridges ([DHA laboratory](https://services.dha.gov.ae/tahpi-app/HealthFacilityGuidelines/Guidelines/FileContent/Preview/DHAHFG/DHA_part_b_laboratory_unit)) | LB1–LB4 with tube station (gameplay: send the capsule) |
| Pharmacy | Outpatient pharmacy on the GF near outpatients, security glazing at the counter, controlled drugs in a safe inside a locked room, not opening onto public areas ([DHA pharmacy](https://services.dha.gov.ae/tahpi-app/HealthFacilityGuidelines/Guidelines/FileContent/Preview/DHAHFG/DHA_part_b_pharmacy_unit)) | PH1 windows to the hall; PH2 store + safe over the garage medicine store (dumbwaiter) |
| Theatres | Restricted / semi / unrestricted zones; separate sterile and waste routes cut turnaround; cluster of ORs around a central instrument room; generic OR ≈ 7 × 7.5 m ([Building Design Typology – OR](https://bdt.degruyter.com/?p=20217)). OR ≥ 400 sq ft (37 m²) ([FGI summary](https://datadrivenaec.com/insights/fgi-patient-room-requirements)) | T5/T7 42 m² around sterile core T6; CSSD T9; changing + scrub as the only staff entry; disposal T8 |
| ICU | 200 sq ft (18.6 m²) per bed, 13 ft headwall, clear sides (FGI, above) | ICU rooms 23 m² |
| Dialysis | 9 m² per bay, central station with direct sight, ≥ 1 negative-pressure isolation room, RO water plant next to the unit ([DHA renal dialysis](https://services.dha.gov.ae/tahpi-app/HealthFacilityGuidelines/Guidelines/FileContent/Preview/DHAHFG/DHA_part_b_renal_dialysis)) | DL 5 stations / 90 m² |
| Mortuary | Ground level, away from public, exterior entrance for hearse, ambulance and police; separate family entrance + viewing room with blinds; fridges ≥ 3 m² per body, 1 bariatric; forensic bodies need extra security ([DHA mortuary](https://services.dha.gov.ae/tahpi-app/HealthFacilityGuidelines/Guidelines/FileContent/Preview/DHAHFG/DHA_part_b_mortuary_unit)) | MG1–MG6 + hearse door on N1; family door on the west façade |
| Flows / lifts | Separate public, inpatient (bed), staff, clean supply, dirty/waste and deceased routes ([Studio Matrx](https://www.studiomatrx.org/students/healthcare-and-hospital-design/circulation-and-segregated-flows)). Public lifts separate from bed/service lifts; bed lift ≥ 2500 kg, car 1.8 × 2.7 m, door 1.4 m ([DHA vertical transport](https://services.dha.gov.ae/tahpi-app/HealthFacilityGuidelines/Guidelines/FileContent/Preview/DHAHFG/Part%20E_11%20-%20Engineering%20-%20Vertical%20Transportation%20System)); same figures in [Tower Lifts](https://www.tower-lifts.co.uk/healthcare-lifts/) | L1/L2 public, BL1 bed/trauma, SL service; N1 back-of-house corridor |
| Helipad | Hospital heliport: TLOF 0.83 D but ≥ 40 ft (12.2 m), FATO 1.5 D; two separate access points for an elevated TLOF; wind cone outside the safety area ([FAA AC 150/5390-2D](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_150_5390_2D_Heliports.pdf)). ED resus with direct access from the helipad (ACEM) | Deck 21 × 21 m (FATO 18 for D ≈ 12 m, TLOF 12.2), BL1 to ED/OR, 2 access points (BL1 lobby + stair) |
| Wayfinding | Progressive disclosure; signs at every decision point; few colours, each named in text ("yellow lifts"); one naming and address system (e.g. "4B27") ([Queensland Health wayfinding](https://www.health.qld.gov.au/__data/assets/pdf_file/0024/1501593/Wayfinding-design-principles.pdf)); see also [HTM 65](https://www.nss.nhs.scot/media/1976/htm-65-aug-2016.pdf) | §8 colour zones + addresses + floor guide lines |
| Accessibility | Ramps ≤ 1:12, rise ≤ 30 in per run, handrails both sides over 6 in rise ([US Access Board ch. 4](https://www.access-board.gov/ada/guides/chapter-4-ramps-and-curb-ramps/)) | Step-free entrances; dock and west-path ramps 1:12 |
| Garage ramp | Underground parking ramps max 1-in-7 ([Essex parking guidance](https://www.essexdesignguide.co.uk/design-details/2024-essex-parking-guidance/underground-parking/)); transition ramps recommended ([LTA Singapore](https://www.lta.gov.sg/content/dam/ltagov/who_we_are/statistics_and_publications/quick_guide_for_development_proposals/quick_guide_17.pdf)); design reference [IStructE car park guidance](https://www.istructe.org/resources/guidance/car-park-design/) | 13.1 % (1:7.6) with 6.6 % transitions |
| Gate setback | Gate controller ≥ 50 ft (15.2 m) from the street kerb face (two-car queue); denied vehicles must be able to turn without blocking ([Phoenix gate guideline](https://www.phoenix.gov/pddsite/Documents/TRT/dsd_trt_pdf_00409.pdf)) | Pedestal 22 m path from the kerb; turning in the NE court / service road |
| Door / barrier safety | Photocells across the door line and under barrier arms; force limits; automatic operation needs presence detection ([DHF TS 013 code of practice](https://www.nottinghamshire.gov.uk/media/5082952/dhf-ts013-12021-code-of-practice-for-automated-gates-traffic-barriers-industrial-garage-doors-part1.pdf)); EN 12453 ([BSI](https://knowledge.bsigroup.com/products/industrial-commercial-and-garage-doors-and-gates-safety-in-use-of-power-operated-doors-requirements-and-test-methods-2)) | Presence zone → never closes on a body |
| Healing garden | Patients with a view of trees had shorter post-operative stays ([Ulrich 1984, Science](https://pubmed.ncbi.nlm.nih.gov/6143402/)) | Central courtyard CY; ICU, dialysis and physio face it |
| Mobile lighting | Godot Mobile renderer: max 8 omni + 8 spot lights per mesh; use baked lightmaps (static) when more are needed ([Godot docs](https://docs.godotengine.org/uk/4.4/_sources/tutorials/3d/lights_and_shadows.rst.txt)) | §9 budgets |

---

## 4. Concept

**"Al-Dar hospital" (المستشفى–الدار).** A compact two-storey podium (56 × 33 m, GF + 1F, floor-to-floor 4.2 m) around an **open-air healing courtyard**, like an Algerian house. It has a **double-height glass atrium** at the front and a **helideck** on the east block above the emergency department. Façade suggestion: white render + a perforated **mashrabiya-pattern screen** (one tiling texture with alpha) on the south and west glass. This gives local identity at low cost.

Zoning ("hot east, calm west"):
- **East (hot):** ED (GF) → theatres + recovery (1F) → helideck (roof), stacked and linked by the **bed/trauma lift BL1**. Imaging (CT next to resus) and ICU sit between the hot block and the rest.
- **Centre:** atrium hall, lifts, stairs S1/S2, service lift, courtyard.
- **West (calm):** pharmacy, press room, lab, mortuary (GF NW, discreet); maternity, clinics, wards, physio, dialysis (1F); admin pavilion (roof).
- **North edge:** back-of-house corridor N1 + service platform; never seen by the public.

---

## 5. Site plan (`01_site_plan.png`)

| access | where | who | control |
|---|---|---|---|
| **Public vehicles** | In at apron x −18 (lane x −20…−16), drop-off lane y −14…−9 under an 18 × 9.5 m porte-cochère, out at apron x 6 (lane x 4…8) | everyone, taxis | none (give way at the avenue) |
| **Pedestrians** | Main path x −8…−4 from the avenue; raised zebra over the drop-off lane; main doors at (−6, −6) | everyone | automatic doors |
| **Walk-in ED** | Path x 8…12 straight from the avenue to E1 (10, −6); screen wall at x 12 hides the ambulance yard | everyone | automatic doors |
| **Ambulance** | Apron x 30 (one-way in, signals with pre-emption) → yard x 12…31, y −26…−8 (anticlockwise loop: stop at the ED doors with the building on the right) → lane x 31…37, **one-way north** → NE court → garage gate or East St | ambulances, police with patients | none (signs "إسعاف فقط" + camera) |
| **Staff / garage** | East St apron y 29…35 → NE court (−0.8) → gate at the ramp head | staff | **the only barrier** (§7) |
| **Service / police / hearse** | NE court → service road y 29.5…36 (6.5 m, −0.8) → loading platform along the north façade (z 0 = 0.8 m dock), staff door (−14, 27), hearse/police door (−28.5, 27), turning head x −38…−24 | delivery NPCs, police, funeral cars | none (no barrier) |
| **Press / families** | West path x −38…−36 from the visitor parking → press door (−36, −1), mortuary family door (−36, 18.75) | journalists, families | press door open during events |

- **Parking:** about 20 visitor bays 2.3 × 5 m on 6 m aisles (x −36…−20, y −36…−9) plus 2 accessible bays next to the entrance. Staff and hospital vehicles park in the kept garage. There are 2 ambulance standby bays in the yard.
- **Landscaping:** plaza with a central fountain (−6, −27) and trees in raised planters, which the garage roof needs. Lawns, a hedge along the west, a 1.5 m planted strip east of the ambulance lane, and the courtyard garden. In the north strip, screened enclosures for waste, the oxygen tank, the generator and bikes.
- **Levels:** site and building at z 0, with the existing edge ramps kept. North service road and NE court at −0.8, flush with East St, so no edge ramp is needed there. Pedestrian ramp 1:12 at the west end of the service platform.
- **Removed:** old NE barrier (x 36.2), old staff drive, old west trench remains and the old roll door inside the garage (x −37.5…−30.5, y −9.5).

---

## 6. Floor plans

### Ground floor (`02_ground_floor.png`, `03b_flows_gf.png`)
- **Front:** H1 wind lobby (2 pairs of sliding doors on the old axis x −6) → **H2 atrium** 26 × 13.6 m, double height (7.6 m). North side of H2: **enclosed reception H3** behind a 4-window counter (staff enter from the staff lobby C2b only). Inside H2: WC + ablution H4, security H5, cafe H6, prayer rooms H7/H8, and the pharmacy windows on the west wall (x −18, y −1…3).
- **Spine:** M1 hospital street (y 7.6…10.4) to the lab, stair S3 and the west exit. GAL glazed gallery facing the courtyard CY (14 × 8 m, open air).
- **Cores (stacked on every level):**
  - C1 public lifts L1/L2, the same shafts as the kept garage lifts.
  - C2 service lift SL + S1 stair, in the **old garage tunnel mouth** (x −9…−2). This gives the garage its 2nd escape.
  - S2 clinical stair, S3 west stair.
  - **BL1 bed/trauma lift** (8…11.6, 21…24.6): ED ↔ theatres/ICU ↔ helideck.
- **ED (x 8…20):** walk-in E1 → reception/waiting E4 → triage E6/E7 ← handover E8 ← ambulance airlock E3, with decon E2 to its west.
  - Corridor E13 (3 m) around the nurse station E14, which sees the 4 majors bays E15.
  - West column: isolation E9, police room E10, imaging link E18, plaster E11, CT link E12, BL1.
  - **Resus E16 (2 bays, 50 m²)** at the north, next to BL1 and 6 m from CT.
- **Imaging:** IM1 reception (zone II) → IM2 control (zone III) → IM3 MRI (zone IV). Corridor IM4 serves X-ray IM5 and CT IM6, with a stretcher link to the ED.
- **Back of house:** N1 corridor (y 24.6…27) joins the staff door → changing rooms SC1/SC2 (duty points), mortuary MG1–MG6, imaging and ED. This is the deceased route; it never crosses a public space.

### First floor (`03_first_floor.png`)
- **Theatres (above the ED):**
  - T1 reception/holding and T2 changing + scrub. T2 is the only staff entry into the restricted zone.
  - T3 recovery, 4 bays.
  - T4 clean corridor serving OR1 T5 and OR2 T7 around the sterile core T6.
  - T8 disposal and T9 CSSD.
  - T0 family waiting faces the public gallery.
- **ICU (above imaging):** G5 clinical lobby → IC0 airlock → IC1 station. ICU rooms 1–4 (23 m², windows north) and room 5 isolation (faces the courtyard).
- **Public gallery G1** around the atrium void → clinics OP1–3, maternity (LDR ×2, ultrasound, midwives, post-natal, **NICU with nursery window** onto corridor G2), wards W1–W6 (respawn beds), physio PT and dialysis DL (5 stations along the courtyard glass).

### Roof (`04_roof_helideck.png`)
- **Helideck** at z 9.6, x 8…29, y −2…19:
  - FATO 18 × 18 and TLOF 12.2 × 12.2 with the hospital marking (red H on a white cross), safety net 1.5 m, perimeter lights and wind cone.
  - Approach/departure north (over the service court) and south (over the ambulance yard). There is no tall building on either axis.
  - Deck columns stand on the building grid and on the ramp's east wall (x 28.8).
  - Access: HL lobby at deck level with BL1, plus a stair down to the roof and S1. That gives 2 access points.
- **Level-2 pavilion** (approved, x −36…−14):
  - **Direction suite** (perm `direction`): secretary/waiting A0 (only entrance), director A1 + balcony, deputies A2/A3/A4, meeting room A5, corridor SCR.
  - Staff part: HR A6, on-call A8, lounge A7, lobby AC.
  - Reached by L1/L2 (level 2) through the covered roof walk RT. S3 exits onto the roof.
- Atrium skylight, plant screen (AHU boxes), solar panels.

### Room list

Generated from `layout.py`. Areas are net; areas of halls exclude the desks/rooms drawn inside them. Access: rank ids from `factions.json`.

<!--ROOMS-->

### Ground floor (z 0.0)

Net usable area (rooms + circulation, no voids/courtyard/deck): **1736 m²**. Footprint 56 x 33 = 1,848 m².

| ID | الاسم | Name | m² | Zone | Purpose | Gameplay use | Key props | Access |
|---|---|---|---:|---|---|---|---|---|
| C1 | مصاعد الزوار | Public lifts L1/L2 | 19 | Lifts & stairs (yellow) | Visitors and staff; same shafts as the kept garage lifts (x 2.6 / 5.4) | Lift menu: -1 staff, 0, 1, 2 (pavilion) | Lift fronts x2, floor display | public |
| C2 | مصعد الخدمات | Service lift SL | 9 | Lifts & stairs (yellow) | Goods, linen, food, waste (clean/dirty by time); lands in the old tunnel mouth at -1 | Restock run: garage stores -> pharmacy / wards | Lift front, cage trolley | staff (any rank) |
| C2b | بهو الطاقم | Staff lobby (SL + reception door) | 6 | Staff / admin | Staff-only lobby: SL lift, door to the reception, locked door to the mall | Staff route to the reception |  | staff (any rank) |
| S1 | سلم S1 | Stair S1 (-1..R) | 20 | Lifts & stairs (yellow) | Escape stair; 2nd exit of the garage (old tunnel opening); glass wall to the hall | Door at -1 staff only from outside, always opens from inside | Glass balustrade | public |
| S2 | سلم S2 | Stair S2 | 12 | Lifts & stairs (yellow) | Clinical escape stair (GF-1F) |  |  | staff (any rank) |
| S3 | سلم S3 | Stair S3 | 12 | Lifts & stairs (yellow) | West escape stair (GF-1F-L2) |  |  | public |
| BL1 | مصعد الأسرّة والطوارئ | Bed / trauma lift BL1 | 13 | Lifts & stairs (yellow) | Bed lift 1.8 x 2.7 m car: ED <-> theatres/ICU <-> helideck | Carries player + stretcher; priority "code" call | Bed-lift front, stretcher | staff (any rank) |
| H1 | المدخل الرئيسي | Main entrance (wind lobby) | 24 | Public | Two pairs of automatic sliding doors (axis x -6, as before) | Spawn/arrival point for visitors | Sliding doors, mats, logo decals | public |
| H2 | البهو الرئيسي | Main hall / atrium (double height) | 200 | Public | Arrival, reception, waiting, wayfinding; open to 1F gallery | Social hub; NPC queue; floor guide lines start here | Benches, totems, plants, TV, water | public |
| H3 | الاستقبال (مكتب مغلق للطاقم) | Reception (enclosed staff room) | 32 | Staff / admin | Staff sit inside and serve the hall through a 4-window counter with glass screen (y 3.0); only door is from the staff SL lobby | Licence (job join), registration, requests (blood, medicine), discharge - interaction on the public side of each window | Counter 1.05 m + glass to 2.4 m, 4 staff chairs, PCs, ticket display | staff (any rank) |
| H4 | دورات المياه والوضوء | Public WC + ablution | 25 | Public | M / F / accessible WC, wudu |  | WC cubicles, basins | public |
| H5 | الأمن والمراقبة | Security & CCTV | 9 | Staff / admin | Guard post at the door | Camera wall (static images), lost & found | Desk, monitors | staff (any rank) |
| H6 | مقهى | Cafe kiosk | 36 | Public | Drinks and snacks | Buy food/drink (economy) | Counter, 4 tables | public |
| H7 | مصلى الرجال | Prayer room (men) | 17 | Public | Quiet room, qibla marked | Ambient NPCs, RP | Carpet, shelf | public |
| H8 | مصلى النساء | Prayer room (women) | 11 | Public | Quiet room |  | Carpet | public |
| M1 | الممر الرئيسي | Hospital street (mall) | 76 | Public | Public spine hall -> lab, stair S3, west exit | Coloured floor guide lines | Benches, signs | public |
| P1 | ممر الأشعة | Passage to imaging | 31 | Public | Hall -> imaging reception |  |  | public |
| GAL | رواق الحديقة | Garden gallery | 31 | Public | Glazed waiting gallery facing the courtyard | Sit, RP calm spot | Benches | public |
| CY | حديقة الاستشفاء | Healing courtyard (open air) | 112 | Garden | Open-air patio, fountain, 2 trees, daylight for both floors | Sit, walk patients, photo spot | Fountain, 2 trees (cards), 4 benches | public |
| PH1 | الصيدلية - الصرف | Pharmacy - dispensing | 82 | Pharmacy & clinics (green) | Three outpatient windows to the hall (x -18, y -1..3) | Dispensing mini-game: read prescription, pick 3 items, hand over | Window counters, drawer walls, PC | nurse+ (window public) |
| PH2 | مخزن الأدوية | Pharmacy store + drug safe | 46 | Pharmacy & clinics (green) | Above the garage medicine store; dumbwaiter + controlled-drug safe | Restock from the garage (dumbwaiter) | Racks, safe, dumbwaiter hatch | nurse+ (window public) |
| PH3 | مكتب الصيدلي | Pharmacist office | 36 | Pharmacy & clinics (green) | Counselling, paperwork | Pharmacist RP desk | Desk, 2 chairs | nurse+ (window public) |
| PR | قاعة الندوات الصحفية | Press briefing room | 82 | Press | Own outside door (west) for journalists; podium + logo wall | News faction briefings, director statements, rank ceremonies | Podium, logo wall, 20 chairs, camera spots | staff; public during events |
| LB1 | أخذ العينات | Blood collection | 13 | Imaging & lab (blue) | Public phlebotomy (door on the mall) | Blood draw step | Chair, trolley | public |
| LB2 | استقبال العينات | Specimen reception + tube | 14 | Imaging & lab (blue) | Hatch + pneumatic tube station | Send sample by tube (capsule animation) | Hatch, tube station | nurse+ |
| LB3 | المخبر | Laboratory | 34 | Imaging & lab (blue) | Analysers, benches | Run test -> result after 30 s | Analysers, fume hood, fridges | nurse+ |
| LB4 | بنك الدم | Blood bank | 12 | Imaging & lab (blue) | Alarmed blood fridges | Fetch O-neg units for resus / theatre | Blood fridges, freezer | nurse+ |
| MG1 | انتظار العائلات | Family waiting (mortuary) | 18 | Mortuary | Separate family door on the west side | Family RP | Sofa, tissues | public |
| MG2 | غرفة التعرّف | Viewing & identification | 18 | Mortuary | Window with blind to the body store | Police ID: view body, fingerprint -> identity card | Window, curtain, chair | nurse+ / police on duty |
| MG3 | مكتب الشرطة العلمية | Police / forensic office | 15 | Mortuary | Evidence bags, forms; door to N1 | Receive autopsy report item | Desk, evidence shelf | nurse+ / police on duty |
| MG4 | ثلاجات الجثث | Body store (6 fridges) | 21 | Mortuary | Cold store, 1 bariatric drawer | Store body (failed call / RP death) | 6 fridge doors, trolley | nurse+ / police on duty |
| MG5 | غرفة التشريح | Autopsy room | 28 | Mortuary | Post-mortem table, sink | Autopsy (specialist+) -> cause-of-death report for police | Steel table, lamp, sink | nurse+ / police on duty |
| MG6 | بهو المشرحة | Mortuary lobby | 12 | Mortuary | Link N1 -> store / autopsy |  |  | nurse+ / police on duty |
| SC1 | غرفة ملابس الرجال - المناوبة | Staff changing (men) - duty point | 28 | Staff / admin | Lockers, showers; duty on/off | Start/end shift, rank uniform | Lockers, benches, mirror | staff (any rank) |
| SC2 | غرفة ملابس النساء - المناوبة | Staff changing (women) - duty point | 28 | Staff / admin | Lockers, showers; duty on/off | Start/end shift | Lockers, benches | staff (any rank) |
| N1 | ممر الطاقم | Staff corridor N1 (back of house) | 94 | Staff / admin | Staff entrance (x -14) + hearse/police door (x -28.5) -> changing, mortuary, imaging, ED; deceased route | Push stretcher to mortuary |  | staff (any rank) |
| IM1 | استقبال الأشعة | Imaging reception (MRI zone II) | 18 | Imaging & lab (blue) | Check-in, waiting, MRI safety screening | Queue, metal questionnaire | Desk, 6 seats | public |
| IM2 | تحكم الرنين (منطقة 3) | MRI control (zone III) | 20 | Imaging & lab (blue) | Control desk, changing, lockers for metal | Metal check step before zone IV | Desk, 2 screens, lockers, detector | trainee+ after metal check |
| IM3 | الرنين المغناطيسي (منطقة 4) | MRI scanner (zone IV) | 52 | Imaging & lab (blue) | Shielded room; no ferrous objects | Scan 20 s; carrying a weapon/metal = "magnet pull" event | MRI bore, table, pump | trainee+ after metal check |
| IM4 | ممر الأشعة | Imaging corridor | 33 | Imaging & lab (blue) | Links rooms; staff door to the ED |  |  | trainee+ |
| IM5 | غرفة الأشعة السينية | X-ray room | 31 | Imaging & lab (blue) | Lead-lined; control screen | Take X-ray -> fracture yes/no -> splint | X-ray tube, table, bucky, lead screen | trainee+ |
| IM6 | السكانير | CT scanner | 37 | Imaging & lab (blue) | Next to resus (head/trauma cases) | CT scan step for head trauma | CT gantry, table, control window | trainee+ |
| E1 | مدخل الاستعجالات (راجلين) | ED walk-in entrance | 10 | Emergency (red) | Walk-in patients from the front path |  | Sliding door, sign | public |
| E2 | إزالة التلوث | Decontamination | 14 | Emergency (red) | Outside door to the ambulance yard, inner door to handover | Hazmat event: shower step before entering | Shower heads, drain, PPE rack | trainee+ |
| E3 | مدخل سيارات الإسعاف | Ambulance entrance (airlock) | 18 | Emergency (red) | Wide automatic doors 3.6 m | Deliver patient ("تسليم المريض") | Sliding doors, gun safe | trainee+ |
| E4 | استقبال وانتظار الاستعجالات | ED reception & waiting | 26 | Emergency (red) | Walk-in registration, seats seen from triage | Take a number, wait | Desk, 8 seats | public |
| E5 | غرفة الأقارب | Relatives room | 12 | Emergency (red) | Bad-news / family room | RP | Sofa | public |
| E6 | الفرز 1 | Triage 1 | 10 | Emergency (red) | Between both entrances | Triage colour (5 levels) -> wristband | Chair, monitor | trainee+ |
| E7 | الفرز 2 | Triage 2 | 10 | Emergency (red) |  | Triage colour | Chair, monitor | trainee+ |
| E8 | نقطة الاستلام | Ambulance handover | 44 | Emergency (red) | Stretcher park, handover to ED team | Hand over / swap stretcher | Stretchers x2 | trainee+ |
| E9 | العزل | Isolation (negative pressure) + ante | 14 | Emergency (red) | Infectious patients, anteroom, next to triage | PPE step (gown, mask) before entering | Bed, PPE station | trainee+ |
| E10 | غرفة الشرطة | Police / behavioural room | 14 | Emergency (red) | 14 m2 safe room | Police interview of injured suspect; cuff to bed | Fixed bed, camera | trainee+ |
| E18 | ممر الأشعة | ED - imaging link | 8 | Emergency (red) | Stretcher link to the imaging corridor |  |  | trainee+ |
| E11 | الجبس | Plaster / minors | 10 | Emergency (red) |  | Plaster / suture steps | Couch, plaster trolley | trainee+ |
| E12 | قاعدة الطاقم | CT link + staff base | 7 | Emergency (red) | Direct door to CT | Pick supplies | Cabinets | trainee+ |
| E13 | ممر الاستعجالات | ED corridor | 48 | Emergency (red) | 3 m stretcher corridor around the station |  |  | trainee+ |
| E14 | محطة التمريض | Nurse station | 20 | Emergency (red) | Sees every bay | Case board (calls, beds) | Counter, screens | trainee+ |
| E15 | أسرّة العلاج 1-4 | Majors bays 1-4 | 60 | Emergency (red) | 4 curtained bays 4 x 3.75 m | Treatment steps on a bed (player patients) | 4 beds, monitors, curtains | trainee+ |
| E16 | الإنعاش | Resuscitation (2 bays) | 50 | Emergency (red) | 50 m2, 2 bays, next to CT and BL1 | CPR / defib / intubate steps | 2 resus beds, defib, ceiling pendants | trainee+ |
| E17 | ممر خلفي | ED north corridor | 9 | Emergency (red) | N1 -> resus / BL1 |  |  | trainee+ |

### First floor (z 4.2)

Net usable area (rooms + circulation, no voids/courtyard/deck): **1640 m²**. Footprint 56 x 33 = 1,848 m².

| ID | الاسم | Name | m² | Zone | Purpose | Gameplay use | Key props | Access |
|---|---|---|---:|---|---|---|---|---|
| C2b | بهو الطاقم | Staff lobby | 6 | Staff / admin |  |  |  | staff (any rank) |
| V1 | فراغ البهو | Atrium void | 96 | Void / open to below | Double-height hall below; glass balustrade |  |  | public |
| V2 | الحديقة (مكشوفة) | Courtyard (open to sky) | 112 | Void / open to below |  |  |  | public |
| G1 | رواق الطابق الأول | 1F gallery / lobby | 210 | Public | Ring around the atrium; visitors to wards, maternity, clinics | Visiting RP | Sofas, info desk | public |
| G2 | الممر الغربي | 1F corridor west | 50 | Public |  |  |  | public |
| G3 | ممر الحديقة | Courtyard corridor | 31 | Public | Glazed, view down to the garden |  |  | public |
| OP1 | العيادة 1 | Clinic 1 | 18 | Pharmacy & clinics (green) | Consultation | Consultation RP (doctor rank) | Desk, couch, sink | trainee+ |
| OP2 | العيادة 2 | Clinic 2 | 18 | Pharmacy & clinics (green) | Consultation |  | Desk, couch | trainee+ |
| OP3 | العيادة 3 | Clinic 3 | 18 | Pharmacy & clinics (green) | Consultation |  | Desk, couch | trainee+ |
| MT1 | غرفة الولادة 1 | Delivery room LDR 1 | 32 | Maternity (purple) | Labour-delivery-recovery room 32 m2 | Delivery event (NPC), steps | Birthing bed, infant warmer | nurse+ (visitors in hours) |
| MT2 | غرفة الولادة 2 | Delivery room LDR 2 | 32 | Maternity (purple) |  |  | Birthing bed, infant warmer | nurse+ (visitors in hours) |
| MT4 | إيكوغرافيا | Obstetric ultrasound | 17 | Maternity (purple) |  | Scan step (baby image on screen) | Ultrasound cart, couch | nurse+ (visitors in hours) |
| MT7 | ممر الأمومة | Maternity corridor | 33 | Maternity (purple) |  |  |  | nurse+ (visitors in hours) |
| MT3 | محطة القابلات | Midwife station | 17 | Maternity (purple) |  |  | Counter | nurse+ (visitors in hours) |
| MT6 | غرفة ما بعد الولادة | Post-natal room (2 beds) | 31 | Maternity (purple) |  | Visiting | 2 beds, cots | nurse+ (visitors in hours) |
| MT5 | حديثي الولادة | Neonatal care (NICU, 3 cots) | 29 | Maternity (purple) | Nursery window to the corridor (y 7.6) | Visitors look at babies (RP); incubator care | 3 incubators, monitors | nurse+ (visitors in hours) |
| W1 | غرفة 1 | Ward room 1 (2 beds) | 25 | ICU & wards (teal) |  | Respawn bed ("you woke up in hospital"), discharge | 2 beds, curtains | nurse+ (visitors in hours) |
| W2 | غرفة 2 | Ward room 2 (2 beds) | 25 | ICU & wards (teal) |  | Respawn bed | 2 beds | nurse+ (visitors in hours) |
| W3 | غرفة 3 | Ward room 3 (single) | 25 | ICU & wards (teal) |  | VIP / police-guarded room | 1 bed, sofa | nurse+ (visitors in hours) |
| W4 | ممر الجناح | Ward corridor | 45 | ICU & wards (teal) |  |  |  | nurse+ (visitors in hours) |
| W5 | محطة تمريض الجناح | Ward nurse station | 20 | ICU & wards (teal) |  | Patient list, meds round | Counter | nurse+ (visitors in hours) |
| W6 | غرفة 4 | Ward room 4 (single) | 23 | ICU & wards (teal) |  | Respawn bed | 1 bed | nurse+ (visitors in hours) |
| PT | العلاج الطبيعي | Physiotherapy gym | 28 | Pharmacy & clinics (green) | Views the courtyard | Rehab exercises remove "injured" debuff | Parallel bars, bike, plinth | trainee+ |
| G6 | ممر | Link to dialysis | 12 | ICU & wards (teal) |  |  |  | nurse+ (visitors in hours) |
| DL | تصفية الدم (5 مقاعد) | Dialysis (5 stations) | 90 | ICU & wards (teal) | 9 m2 per station, faces the courtyard; RO water closet | Scheduled NPC sessions (nurse income) | 5 dialysis chairs + machines | nurse+ (visitors in hours) |
| G5 | بهو الإنعاش والعمليات | Clinical lobby (ICU / theatres) | 22 | Public | Visitors wait here; intercom |  | Seats | public |
| IC0 | مدخل الإنعاش | ICU entry / visitor airlock | 24 | ICU & wards (teal) | Intercom, hand gel, gowns | PPE step for visitors |  | nurse+ (visitors via airlock) |
| IC1 | محطة الإنعاش | ICU station + bed corridor | 78 | ICU & wards (teal) | Central station sees all rooms | Alarm events (respond in time) | Counter, central monitor | nurse+ (visitors via airlock) |
| IC3 | غرفة العزل 5 | ICU room 5 (isolation + ante) | 24 | ICU & wards (teal) | Faces the courtyard |  | ICU bed | nurse+ (visitors via airlock) |
| IC4 | دعم الإنعاش | ICU support (clean/dirty) | 14 | ICU & wards (teal) |  |  | Cabinets | nurse+ (visitors via airlock) |
| IC2a | إنعاش 1 | ICU room 1 | 23 | ICU & wards (teal) | 23 m2, window north | Ventilated patient care | ICU bed, vent, pendant | nurse+ (visitors via airlock) |
| IC2b | إنعاش 2 | ICU room 2 | 23 | ICU & wards (teal) | 23 m2 |  | ICU bed | nurse+ (visitors via airlock) |
| IC2c | إنعاش 3 | ICU room 3 | 23 | ICU & wards (teal) | 23 m2 |  | ICU bed | nurse+ (visitors via airlock) |
| IC2d | إنعاش 4 | ICU room 4 | 23 | ICU & wards (teal) | 23 m2 |  | ICU bed | nurse+ (visitors via airlock) |
| T0 | انتظار عائلات المرضى | Theatre family waiting | 54 | Public | Next to theatre reception | RP: wait for news | Sofas, screen | public |
| T1 | استقبال العمليات | Theatre reception & holding | 42 | Operating theatres | Check-in, 2 holding bays | Pre-op checklist step | 2 trolleys, desk | doctor+ |
| T2 | ملابس وتعقيم | Theatre changing + scrub entry | 42 | Operating theatres | Only way in for staff: change -> scrubs | Scrub-in hold 3 s (hands) | Lockers, scrub sinks | doctor+ |
| T3 | الإفاقة | Recovery (PACU, 4 bays) | 84 | Operating theatres | Post-op bays seen from a desk | Wake-up check, transfer to ward/ICU | 4 trolleys, monitors | doctor+ |
| T4 | ممر العمليات | Theatre corridor (clean) | 46 | Operating theatres | Restricted: scrubs only |  |  | doctor+ |
| T5 | غرفة العمليات 1 | Operating room 1 | 42 | Operating theatres | 42 m2, laminar ceiling | Surgery steps: anaesthesia, incision, repair, suture | OR table, lights, anaesthesia machine | doctor+ |
| T6 | التجهيز المعقّم | Sterile set-up (core) | 18 | Operating theatres | Instrument trays for both ORs | Pick the right tray | Shelves, trolleys | doctor+ |
| T7 | غرفة العمليات 2 | Operating room 2 | 42 | Operating theatres | 42 m2 | Surgery / emergency caesarean | OR table, lights | doctor+ |
| T8 | الإخلاء | Dirty disposal | 12 | Operating theatres | Used instruments out to CSSD |  |  | doctor+ |
| T9 | التعقيم المركزي | Sterile services (CSSD) | 47 | Operating theatres | Dirty in (north) -> wash -> autoclave -> clean out | Autoclave cycle mini-task | Washer, 2 autoclaves | doctor+ |
| T10 |  | Theatre corridor north | 9 | Operating theatres | BL1 landing |  |  | doctor+ |
| G4 | الرواق الشرقي | Gallery east | 28 | Public |  |  |  | public |

### Roof / level 2 pavilion (z 8.4) / helideck (z 9.6)

Net usable area (rooms + circulation, no voids/courtyard/deck): **595 m²**. Footprint 56 x 33 = 1,848 m².

| ID | الاسم | Name | m² | Zone | Purpose | Gameplay use | Key props | Access |
|---|---|---|---:|---|---|---|---|---|
| HD | مهبط المروحيات | Helideck (z 9.6) | 441 | Helideck | Deck 21 x 21: FATO 18 x 18, TLOF 12.2 x 12.2, safety net 1.5 m | Air ambulance (later), photo spot | H marking, lights, wind cone, net | paramedic+ / pilot |
| HL | بهو المهبط | Helideck lobby (z 9.6) | 51 | Staff / admin | Lobby at deck level 9.6, BL1 + stair down to roof | Stretcher transfer | Doors, stretcher | paramedic+ / pilot |
| TER | شرفة المدير | Director's balcony | 18 | Direction suite | Cantilever balcony, city view | Photo / RP | Railing, planters | direction (chief+, appointed deputies) |
| A1 | مكتب مدير المستشفى | Hospital director's office | 63 | Direction suite | Top rank office (leader) | Hire / promote / appoint, faction management | Desk, flag stand, sofa set, bookcase | direction (chief+, appointed deputies) |
| A2 | مكتب النائب الأول | Deputy director 1 | 42 | Direction suite | Appointed deputy | Deputy duties (appointments, schedules) | Desk, 2 chairs, shelf | direction (chief+, appointed deputies) |
| SCR | ممر الإدارة العامة | Direction corridor | 18 | Direction suite |  |  |  | direction (chief+, appointed deputies) |
| A0 | السكرتارية والانتظار | Secretary & waiting | 30 | Direction suite | Only entrance to the suite (intercom, badge) | Appointments with the director | Secretary desk, 4 waiting chairs | direction (chief+, appointed deputies) |
| A3 | مكتب النائب الثاني | Deputy director 2 | 37 | Direction suite | Appointed deputy |  | Desk, 2 chairs | direction (chief+, appointed deputies) |
| A4 | مكتب النائب الثالث | Deputy director 3 | 30 | Direction suite | Appointed deputy |  | Desk, 2 chairs | direction (chief+, appointed deputies) |
| A5 | قاعة اجتماعات الإدارة | Direction meeting room | 26 | Direction suite | 8-seat table | Direction meetings, appointments | Table x8, screen | direction (chief+, appointed deputies) |
| AC | بهو الجناح | Pavilion lobby | 15 | Staff / admin | From the roof walk |  |  | staff (any rank) |
| A6 | التوظيف | HR & recruitment | 32 | Staff / admin | Interviews, promotions | Job interview RP | Desk, 2 chairs | doctor+ |
| A8 | غرف المناوبة | On-call rooms | 28 | Staff / admin |  | Rest (stamina) | 2 beds | staff (any rank) |
| A7 | استراحة الطاقم | Staff & air-crew lounge | 40 | Staff / admin | Kitchenette, TV | Social | Sofas, kitchenette | staff (any rank) |
| RT | ممشى السطح | Roof walk (pergola) | 101 | Public | Covered walk L1/L2 -> pavilion |  |  | staff (any rank) |
| SK | سقف زجاجي | Atrium skylight | 96 | Void / open to below |  |  |  | public |
| PL | التجهيزات التقنية | Plant (AHU, chillers) | 126 | Staff / admin | Mechanical plant, screened |  | AHU boxes | public |
| PV | ألواح شمسية | Solar panels | 179 | Staff / admin |  |  | PV rows (texture) | public |
<!--/ROOMS-->

---

## 7. Garage entrance (`05_garage_access.png`)

**Geometry (local coordinates):**

| element | value |
|---|---|
| Portal in the kept east wall | x 20, y −14.7…−8.7 (6.0 m, the end of the existing two-way aisle y −11.7), clear height 4.0 m. Optional fire shutter, normally open |
| Bottom landing | x 20.3…28.8, y −17.5…−8.0, z −4.6, under a deck (the ambulance yard is above it, deck underside −0.6) |
| Ramp | x 20.3…28.8 (clear 8.5): in-lane 21.0…24.5 (down), out-lane 24.5…28.0 (up), raised escape walk 28.0…28.8 with handrail. Walls 0.3 m. The west wall is the garage wall (y < 8), then the ED's east wall |
| Profile | Flat −0.80 for y ≥ 24 → transition 6.55 % (y 24…21, z −1.00 at 21) → **main 13.1 % = 1:7.6** (y 21…−5, z −4.40 at −5) → transition 6.55 % (y −5…−8) → landing −4.60. Clear height ≥ 3.8 m everywhere (ambulance + light bar ≈ 3.0 m) |
| Cover | Canopy at z +3.6 over y −8…25 (polycarbonate / green roof); helideck above part of it |
| Gate (ramp head) | **Roll door** across x 20.3…28.8 at **y 25.0** (8.5 × 4.2 m). **Entry barrier arm** 3.1 m over the in-lane at y 26.5 and exit arm over the out-lane at y 26.0. Island x 24.2…24.8, y 25.3…30 with the pedestal (card reader, intercom, "فتح") at (24.5, 29.2). Traffic light (red/green) on the west post |
| Reservoir | Kerb face of East St (x 40.5) → pedestal: 16 m straight + 6 m bend = **22 m** (≥ 15.2 m). Two vehicles (ambulance + car) queue on the private court, never on the sidewalk or street |
| Denied vehicles | Continue west on the service road to the turning head, or turn in the court |
| Ambulance from the ED yard to the garage | Lane x 31…37 north → court → left onto the service road → left into the in-lane (U-turn radius ≈ 5.6 m; ambulances can also use the turning head) |

**Godot coordinates for code:**

| item | local (x, y, z) | Godot |
|---|---|---|
| Pedestal / "فتح" anchor | (24.5, 29.2, −0.8) | (52.5, 7.65, −179.2) |
| Button zone (entry) | x 21.0…24.2, y 26.7…33.0 | X 49.0…52.2, Z −176.7…−183.0 |
| Safety (presence) zone | x 20.3…28.8, y 23.5…27.2, z −0.8…+3.6 | X 48.3…56.8, Z −173.5…−177.2 |
| Exit detection zone | x 24.8…28.0, y 15…23 (on the ramp) | X 52.8…56.0, Z −165…−173 |
| Roll door line | y 25.0, x 20.3…28.8, base z −0.8 | Z −175.0, X 48.3…56.8, Y 7.65 |
| Portal | x 20, y −14.7…−8.7, z −4.6 | X 48, Z −135.3…−141.3, Y 3.85 |

---

## 8. Interaction mechanics

### 8.1 Garage gate – "فتح" button (state machine)
States: `CLOSED → OPENING → OPEN → CLOSING → CLOSED`. On safety triggers, `CLOSING → OPENING`.

| rule | spec |
|---|---|
| **When the button shows** | The player is inside the button zone (on foot, or in a vehicle whose centre is inside the zone, heading south within ±60°, speed < 3 m/s), or within 2.5 m of the pedestal on foot. The gate is CLOSED or CLOSING. It is the UX action chip «فتح / مرآب الطاقم» above the jump button, with a world marker on the pedestal |
| **Who may use it** | `garage_ok()`: on foot → `staff` (licence, any rank); in a private vehicle → `garage` perm (paramedic+); in an ambulance → `ambulance` duty perm (any rank on duty, owner decision). Later: police on duty → no (the garage is hospital only) |
| **Not allowed** | The chip shows *locked* (graphite tile + lock icon) with the reason line («للطاقم فقط» / «رتبة مسعف فما فوق بسيارة خاصة»). Pressing gives a toast; the intercom plays a short "access denied" beep |
| **Press** | t 0: amber beacon + beep. Roll door rises 0→100 % in **3.0 s** (smoothstep). Entry barrier rises 0→85° in **1.2 s**, starting at t 0.8, so both are fully open at t ≈ 3.0. The door collider turns off at 70 % open, the barrier collider at 30°. Light turns green at fully open |
| **Hold open** | Stays open while anything (character or vehicle body) is in the safety zone, plus **4.0 s** after it clears. Minimum open time 6 s |
| **Close** | Barrier lowers in 1.2 s, then the door lowers in 3.0 s. The colliders turn on only when < 10 % from closed |
| **Never trap / never crush** | (1) During CLOSING, any body in the safety zone → instantly back to OPENING (like photocells / safety edge, EN 12453 / DHF). (2) Colliders are never turned on while a body overlaps the swept volume. (3) **Exit is free:** any vehicle or person in the exit zone, or pressing the inside push-button (28.4, 23.6), opens the door + exit arm automatically, whatever the rank. (4) If someone stays in the zone for 60 s → toast «الرجاء إخلاء مدخل المرآب», door stays open. (5) On load, the gate starts OPEN if a body is inside the zone |
| **Multiplayer later** | Server owns the state; the client sends an `open` intent; the timings are replicated |
| **Replaces** | `barrier_update()` (proximity auto-open) and the `Roll_1` proximity logic in `props_update()` |

### 8.2 Barrier behaviour – fix of "the pole blocks the road"
- There is **no barrier on any public, emergency or service access**. The only barrier is at the garage gate, 22 m inside the site. Its arm sweeps only the in-lane (3.1 m), and its pivot post stands on the island, not on the drive edge.
- The arm and door have real colliders (AnimatableBody3D) when closed, so they truly stop cars. Today's barrier mesh has no collision.
- Painted "keep clear" hatch under the arm, a stop line 1 m before it, and the traffic light.

### 8.3 Doors (door schedule = coloured marks on the plans)
| type | where | behaviour |
|---|---|---|
| Automatic sliding (green) | Main H1 (2 pairs), E1, E3, ambulance inner, courtyard, OR doors, roof walk | Open when a character is within 3.5 m (vehicles: E3 within 9 m at < 2 m/s), 0.9 s, smoothstep, like today's `hosp_door_update`. E3 opens for staff, or anyone carrying a patient, from outside; anyone from inside |
| Swing public (black) | WC, prayer rooms, S1/S3, lab blood collection | 95° in 0.55 s (current `props_update`) |
| Swing access-controlled (red) | Every staff room | Uses `door_zone` → `zone_perm`. New zones: `morgue`, `pharm`, `icu`, `mri`, `press`, `roof`. Locked = solid collider + locked chip with the reason |
| Double swing (blue) | Bed routes: ED, imaging, ICU, theatres, wards, mortuary | Both leaves open together for a stretcher; 1.6–2.4 m clear |
| MRI zone IV | IM2→IM3 | Opens only after the "metal check" step. A weapon or metal item in the inventory triggers the "magnet pull" event (item lost + fine) |
| OR doors | T4→T5/T7 | Open only if the player did "scrub-in" in T2 within the last 3 min; otherwise a contamination warning + −XP |

### 8.4 Lifts (teleport lifts as today; menu `lift_btn_rect`)
| lift | levels (z) | stand point (local) | access |
|---|---|---|---|
| L1/L2 public (x 2.6 / 5.4) | −1 (−4.6), 0 (0), 1 (4.2), 2 (8.4) | y 7.0 on every level (doors face south at y 7.6, the same line as the kept garage fronts) | 0/1 public; −1 `lift_-1`; 2 staff |
| BL1 bed/trauma (9.8, 22.8) | 0 ED, 1 theatres, R helideck 9.6 | door: GF east, 1F north, R south | staff; carries the player + stretcher/patient; "code" call skips the queue |
| SL service (−7.5, 9.1) | −1, 0, 1 | lobby C2b | staff; goods cart for restock tasks |

Code impact: `LIFT_LEVELS` becomes `{-1: [-4.6, 7.0], 0: [0.0, 7.0], 1: [4.2, 7.0], 2: [8.4, 7.0]}`. Add a lift table for BL1/SL. Stairs S1–S3 are walkable geometry; the S1 door at −1 lets anyone out (never trap).

### 8.5 Positions to update in configs (Godot)
| item | new local | new Godot | old |
|---|---|---|---|
| Licence (reception window 2, public side) | (−6.4, 2.25, 0) | (21.6, 8.45, −152.25) | (22, 8.45, −149.7) |
| Duty point men / women | (−19.5, 22.6) / (−12.5, 22.6) | (8.5, 8.45, −172.6) / (15.5, 8.45, −172.6) | (44, 8.45, −148.4) |
| ER delivery point (`er_points`) | (17.75, −11, 0), r 10 | (45.75, 8.45, −139) | (57, 9.45, −132.15) |
| Main door centre | (−6, −6) | (22, 9.45, −144) | (−6, −10) |
| ED ambulance doors | (17.75, −6) | (45.75, 8.45, −144) | (29, −17.85) |
| MMU / ambulance spawn | unchanged (garage kept) | (19, 3.85, −154.2) / (23.8, 4.55, −154.2) | same |
| Helideck centre | (18.5, 8.5, 9.6) | (46.5, 18.05, −158.5) | – |

---

## 9. Gameplay per room (summary – full list in the room table)
- **EMS chain:** call → ambulance from the garage (button gate) → scene → **ED doors, deliver** → *new optional in-hospital chain*: triage colour (E6) → bay (E15) / resus (E16) → X-ray/CT (IM5/IM6, the image appears on a light box, choose the diagnosis) → lab sample via tube (LB2, result 30 s) → BL1 → theatre (scrub T2, tray T6, surgery steps T5) → recovery T3 → ICU/ward. Each step uses the existing hold-to-confirm treatment UI (`step_hold_s`), so no new UI system is needed.
- **Pharmacy (PH1):** prescription mini-game (pick 3 items from drawers, hand over at the window). Restock run for trainees: garage medicine store → dumbwaiter / SL.
- **Police links:** police room E10 (interview an injured suspect), mortuary ID MG2 (fingerprint → identity), autopsy MG5 (specialist+) gives a "cause of death" item for investigations, forensic office MG3.
- **Press room PR:** news-faction briefings, director statements, rank ceremonies; camera spots marked on the floor.
- **Helideck:** air ambulance later; until then, a landmark and a screenshot spot. BL1 already serves it.
- **Social / RP:** atrium, courtyard benches, prayer rooms, cafe (economy), nursery window, theatre family waiting, ward respawn beds ("you woke up in hospital" + discharge at H3), dialysis sessions (scheduled NPC income for nurses), physio (removes an "injured" debuff).
- **Hazmat event:** decontamination shower step at E2 before entering the ED.

---

## 10. Wayfinding, signage, accessibility
- **Named colour zones** (always written in text too): red = emergency, blue = imaging & lab, green = pharmacy & clinics, purple = maternity, teal = ICU & wards, yellow = lifts & stairs. Staff areas are grey and carry no public colour.
- **Room addresses:** level + zone letter + number, e.g. `0R-16` (GF red, resus), `1P-05` (1F purple, NICU). The address appears on door plates, the map and the phone app.
- **Progressive signs:** a site totem at the avenue → entrance directory → hanging signs at each decision point (hall, M1, P1, lift lobbies) → door plates. There are **coloured floor guide lines** from the reception desk to the pharmacy (green), lab (blue), imaging (light blue) and lifts (yellow), drawn on the GF plan. These also help a lost player on a phone.
- **Language: Arabic only** (owner decision). Pictograms on every sign. Emissive sign texture atlas (no lights), made with IBM Plex Sans Arabic (OFL).
- **Accessibility:**
  - Step-free entrances; ramps ≤ 1:12 with handrails; lifts to all public levels.
  - Accessible WC in H4 and accessible parking next to the entrance.
  - Tactile strips at kerbs and stair heads; high-contrast signs.
  - Corridors ≥ 2.4 m on bed routes (also good for the third-person camera).

---

## 11. Mobile budgets (Godot 4.8 Mobile)

Target from the perf report: < 600 k rendered triangles near the hospital (today the props alone are 2.05 M).

| part | triangles | draw calls | textures |
|---|---|---|---|
| Shell + site (exterior, LOD0) | ≤ 60 k (LOD1 15 k at 120 m, impostor beyond 300 m) | ≤ 25 | 1 × 2048² façade/trim atlas (ETC2) + mashrabiya alpha tile 512² |
| GF interior shell (walls/floors/ceilings) | ≤ 90 k | ≤ 40, split per department (8 chunks) | floors atlas 2048², walls/trim atlas 2048² |
| 1F interior shell | ≤ 70 k | ≤ 35 | same atlases |
| Roof + helideck + pavilion | ≤ 20 k | ≤ 10 | same + helideck decal 1024² |
| Ramp + gate | ≤ 6 k | ≤ 6 | shared |
| Props (instanced, MultiMesh for repeats: beds, chairs, lockers, fridges) | ≤ 150 k visible (each prop ≤ 3 k tris, beds ≤ 2 k) | ≤ 120 | props atlas 2 × 2048² (512 max per small prop) |
| Signs | ≤ 2 k | 2 | 1 sign atlas 2048² (all plates + totems, Arabic baked into the texture) |
| **Total visible worst case** | **≈ 400 k** | **≈ 230** | **≈ 35–40 MB VRAM (ETC2)** |

**Lighting:**
- **LightmapGI baked** for GF and 1F (the Mobile renderer supports it; 1 lightmap per floor chunk at 2048², texel 8 cm).
- Emissive ceiling panels are geometry, not lights.
- **Real-time lights ≤ 6 active at once:** sun + 2 reflection probes per active department (box projection) + max 4 OmniLights for dynamic effects (resus lamp, OR lamp, ambulance beacon, gate beacon), no shadows, distance fade 25 m. Each mesh chunk touches fewer than 8 lights, so there are no light pops.
- Night: windows use an emissive "lit window" texture, not interior lights.

**Culling / streaming:**
- Interior groups (`In_*`) are visible only when the player is inside the footprint AABB or within 25 m of a door (perf P2(e)).
- Per-floor visibility: 1F chunks are hidden while on GF unless the player is in the atrium.
- The garage chunk is hidden unless the player is on the ramp or in the garage.

**Collision:** box / convex shapes from a simple collision layer (walls as boxes), not trimesh (perf P4). Doors, barrier and roll door use AnimatableBody3D boxes.

**Camera:** rooms ≥ 3.5 m wide where the player works, corridors 2.4–3 m, ceilings 3.2–3.4 m (4.2 m floor height). The third-person camera fits without clipping.

---

## 12. Build order (proposal) and open points
1. **Ramp + gate + portal + court** first: fixes the owner's complaint. Code: gate state machine in a `garage_gate.gd`, replacing `barrier_update` and the `Roll_1` logic.
2. GF shell + ED + hall + cores (update `LIFT_LEVELS`, door centres, `er_points`, duty/licence points).
3. 1F shell + theatres + ICU + wards.
4. Roof + helideck; level 2 pavilion (optional).
5. Interiors by department with baked lightmaps; gameplay steps one by one.

**Open / risks:**
- (a) Owner decisions in the Arabic summary.
- (b) The ambulance U-turn court → ramp is tight (R ≈ 5.6 m). Test with the game's ambulance physics; fallback is the turning head.
- (c) Ramp transitions: check the game ambulance's front/rear overhang angles on the 13.1 % → 6.6 % → 0 % breaks.
- (d) The helideck size assumes a helicopter with overall length ≤ 12 m. If the future model is bigger, scale the deck (1.5 × D).
- (e) `factions.json` needs the new perms (`morgue`, `pharm`, `icu`, `mri`, `press`, `roof`) assigned to ranks.
- (f) The pharmacy dumbwaiter needs a small hatch prop inside the kept garage medicine store. This and the portal / service-core openings are the only touches to level −1.


---

## 13. 3D build (delivered)

| output | content |
|---|---|
| `build/out/hospital2.glb` (12.3 MB, WebP textures) | Visual model. Place at HOSP_POS (28, 8.45, −150); children are hospital-local (Godot = (x, z, −y)). Static groups `Ext_*` (exterior), `In_<GA/GF/F1/RF>_*` (interiors per level), `Props_*`, `Ext_Trees`. Separate animated nodes: `Door_<id>[_L/_R]` (pivot at the hinge; glTF extras `door_id, kind, perm, open_deg` or `slide_local`), `Gate_RollDoor`, `Gate_ArmIn`, `Gate_ArmOut`, `Gate_LightRed/Green`, `Gate_Beacon` |
| `build/out/hospital2_col.glb` | Collision only: `Col_<chunk>-colonly` meshes (GA garage, GF, F1, RF, RA ramp, ST site). Godot makes static concave bodies from them. Doors and gate are not in it (they use the JSON boxes) |
| `build/out/interact.json` | 141 doors (hinge / slide data, perms, rooms), the gate (button zone, safety zone, exit zone, timings, nodes, collider boxes), 4 lifts (levels, stand points, perms), 42 treatment spots (with approach points), 185 seats (each with a free approach point), 40 service points (reception windows, pharmacy windows, duty points, MRI metal check, scrub-in, tube, morgue ID, director desk...). Local and Godot coordinates |
| `build/out/stats.json` | Triangle counts per object, collision tris, images |
| `build/out/previews/*.png` | Cycles previews (exterior + interiors) |

Validation done by the build itself:
- every room is reachable from the outside through doors / open links / stairs / lifts (`stats.json → unreachable_rooms = []`);
- all 185 seats have a free approach point (`seats_without_approach = []`).

Previews checked: exterior aerial, main front, ED + garage gate, hall, reception (staff side + public side), ED corridor, operating room, director's office, ramp, garage −1 with the new portal, helideck, ward corridor.

**Detail pass (realism).** Budgets reached: **212 k triangles for the whole site** (lead budget 350 k).
- Per level: Exterior 49 k, GF 81 k, 1F 55 k, roof 21 k, garage 1 k, shared stairs/lifts 3 k.
- Worst case drawn at once (exterior + one level + shared) ≈ 133 k.
- About 14 k collision triangles. glb 19 MB (textures 512 px; geometry is flat-shaded).
- Level parents `Exterior / Level_GA / Level_GF / Level_F1 / Level_RF / Level_Shared`: show only the level the player is on.
- What the pass added:
  - Own PBR textures: plaster, vinyl, ceiling tile grid with sprinklers and vents, brushed steel, head-wall gas panels.
  - Detailed medical equipment: beds with rails, castors, IV pole, head-wall unit and monitor; OR lights, pendant and anaesthesia machine; MRI and CT with real bore shapes; curtains on tracks; stretchers, wheelchairs, crash cart, pharmacy shelving with boxes, lab equipment.
  - Architecture details: skirting, corridor bumper rails, wall and corner guards, door architraves, kick plates and vision panels.
  - Poly Haven CC0 models: plants, sofas, street lamps, street seating, bins, frames, clock.
  - Photo-based tree cards derived from Poly Haven CC0 trees.
- Before/after previews: `build/out/previews_before/` and `build/out/previews/`.


### 13b. Detail pass round 2 (2026-12-24)
- Real hospital furniture (CC BY Sketchfab, credited) and fully equipped rooms (OR, ICU, wards, ED bays), plus corridor fittings.
- Owner sign rules applied: the façade sign is «المستشفى»; every sign and plate is centred with equal margins.
- Totals: 301 k tris (≤ 350 k), glb 12.3 MB.
- Wiring steps: `INTEGRATION.md`.
