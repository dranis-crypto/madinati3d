# INTEGRATION – wiring hospital v2 into `main.gd`

All data come from `build/out/` (regenerate with `cd build && nice -n 10 python3 main.py`).

Coordinates: hospital local (x east, y north, z up). Godot = HOSP_POS (28, 8.45, −150) + (x, z, −y). `interact.json` gives every point in both systems (`local`, `godot`).

Line numbers refer to `main.gd` as read on 2026-12-24; search for the function names if they have moved.

## 0. Copy the files (the only writes into the game folder)

| from `hospital2/build/out/` | to `res://` | import settings |
|---|---|---|
| `hospital2.glb` (12.3 MB, WebP textures via `EXT_texture_webp`) | `world/tokyo/hospital2.glb` | Meshes: *Ensure tangents* on. Lightmap UV2: *Generate* (needed for the bake in §9). Textures: VRAM compressed (ETC2/ASTC) |
| `hospital2_col.glb` | `world/tokyo/hospital2_col.glb` | Default. Nodes `Col_*-colonly` become `StaticBody3D` + concave shapes automatically. Set *Root type* Node3D |
| `interact.json` | `world/tokyo/hospital2_interact.json` | – |

Keep the old `hospital.glb` / `hospital_props.glb` until v2 is verified, then delete them. Do not load both at the same time.

Credits: add every row of `build/CREDITS.md` to the game credits. CC BY models need title, author, licence and URL.

## 1. Load the model (replace `hospital()` ~line 566 and `hospital_props()` ~line 693)

```gdscript
const HOSP2 := "res://world/tokyo/hospital2.glb"
const HOSP2_COL := "res://world/tokyo/hospital2_col.glb"
const HOSP2_JSON := "res://world/tokyo/hospital2_interact.json"
var hosp_levels := {}            # "Level_GF" -> Node3D
var hosp_data: Dictionary = {}

func hospital() -> void:
	if not ResourceLoader.exists(HOSP2): return
	var n := load_model(HOSP2); add_child(n); n.position = HOSP_POS
	var c := load_model(HOSP2_COL); add_child(c); c.position = HOSP_POS
	for body in c.find_children("*", "StaticBody3D", true, false): (body as StaticBody3D).collision_layer = 1
	for m in c.find_children("*", "MeshInstance3D", true, false): (m as MeshInstance3D).visible = false   # collision only
	hosp_data = JSON.parse_string(FileAccess.get_file_as_string(HOSP2_JSON))
	for lv in ["Exterior", "Level_GA", "Level_GF", "Level_F1", "Level_RF", "Level_Shared"]:
		hosp_levels[lv] = n.find_child(lv, true, false)
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if not m.get_parent().name == "Exterior" else m.cast_shadow
		m.visibility_range_end = 1600.0 if m.get_parent().name == "Exterior" else 90.0
		if m.name.contains("Card_") or m.name.begins_with("Ext_Trees"): m.visibility_range_end = 300.0
	hosp2_doors(n); hosp2_gate(n); hosp2_seats(); hosp2_points()
```

- Do **not** call `h_mat()` on v2. The glTF materials are final, including alpha-clip tree cards and the mashrabiya.
- Tree cards and plates are two-sided geometry (no double-sided materials).
- Update `HOSP_FOOT` (line 472) to the v2 footprint, used by the minimap and level culling:

```gdscript
const HOSP_FOOT := [Rect2(-36, -6, 56, 33)]   # local x, y (north)
```

## 2. One interior level at a time (performance)

```gdscript
func hosp_levels_update() -> void:              # call every 0.25 s from _process
	if hosp_levels.is_empty() or player == null: return
	var lp: Vector3 = player.global_position - HOSP_POS          # x, z(up), -y
	var inside := lp.x > -38 and lp.x < 30 and -lp.z > -18 and -lp.z < 28
	var z := lp.y
	var lv := "Level_GA" if z < -1.5 else ("Level_GF" if z < 3.6 else ("Level_F1" if z < 7.8 else "Level_RF"))
	for k in ["Level_GA", "Level_GF", "Level_F1", "Level_RF"]:
		hosp_levels[k].visible = inside and (k == lv or (k == "Level_GF" and lv == "Level_F1"))   # atrium: GF seen from 1F
	hosp_levels["Level_Shared"].visible = inside
```

The ground-floor entrances must stay readable from outside: keep `Level_GF` visible within 25 m of the main or ED doors (`inside` can be widened by 25 m around (−6, −6) and (17.75, −6)).

Measured budgets: Exterior 49k tris, GF 111k, 1F 114k, roof 23k, garage 1.3k, shared 3k. The worst case drawn at once is about 165k (exterior + GF + 1F from the atrium).

## 3. Doors (`interact.json → doors`, 141 doors, ids `D<floor><nnn>` stable)

Each record:
```json
{"id": "DG006", "floor": "G", "kind": "sw", "perm": "", "rooms": ["M1", "S3"], "width": 1.0, "height": 2.2,
 "center_godot": [...], "leaves": [{"node": "Door_DG006", "hinge_godot": [...], "open_deg": 95}]}
```

- **Leaf nodes** are pivoted at the hinge.
  - Swing doors: open = `rotation.y = closed + deg_to_rad(open_deg)`. Blender +z rotation equals Godot +y with the same sign.
  - Sliding doors (`auto`, `lift`): open = `position = closed + Vector3(slide_godot)`.
- **Kinds:**
  - `auto` (main entrance, ED, roof): automatic within 3.5 m on foot. ED ambulance door E3: vehicles within 9 m at < 2 m/s.
  - `sw` (public swing) / `r` (access-controlled swing) / `dbl` (double, bed routes): open with the existing door action (`door_toggle()`) or automatically for allowed players within 1.8 m.
  - `ext`: exterior swing or glass doors.
  - `lift`: opened only by the lift logic (§5).
- **Permissions:** `perm` is a zone name. Add the new zones to `jobs_config.json → access.zone_perm` (§6). Then check with `JobSystem.has_perm()`; the old numeric `door_zone` map is not used by v2:

```gdscript
var hosp_doors2: Array = []     # [leaf: Node3D, closed: Transform3D, rec: Dictionary, leafrec: Dictionary, t: float]
func hosp2_doors(root: Node3D) -> void:
	for d in hosp_data["doors"]:
		for lf in d["leaves"]:
			var node := root.find_child(lf["node"], true, false) as Node3D
			if node == null: continue
			hosp_doors2.append([node, node.transform, d, lf, 0.0])
			if d["perm"] != "":                      # locked blocker (enabled while the player may not pass)
				var sb := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bx := BoxShape3D.new()
				var w: float = abs(lf["box_local"][1] - lf["box_local"][0]) if lf.has("box_local") else float(d["width"])
				bx.size = Vector3(w, float(d["height"]), 0.08); cs.shape = bx; sb.add_child(cs); node.add_child(sb)
				cs.position = Vector3((lf["box_local"][0] + lf["box_local"][1]) * 0.5, float(d["height"]) * 0.5, 0.0)   # local x along the leaf (h doors); rotate 90° for v doors
				lf["_blocker"] = cs

func zone_allowed(zone: String) -> bool:
	if zone == "" or jobs_bridge == null: return zone == ""
	var perm := String(jobs_bridge.jobs.site_access("hospital").get("zone_perm", {}).get(zone, "door_staff"))
	return perm == "" or jobs_bridge.jobs.has_perm(jobs_bridge.PID, perm, "ems")

func hosp2_doors_update(dt: float) -> void:
	var p: Vector3 = car.global_position if in_car and car else player.global_position
	for e in hosp_doors2:
		var d: Dictionary = e[2]; var lf: Dictionary = e[3]
		if d["kind"] == "lift": continue
		var c := Vector3(d["center_godot"][0], d["center_godot"][1], d["center_godot"][2])
		var ok := zone_allowed(String(d["perm"]))
		var r := 3.5 if d["kind"] == "auto" else 1.8
		if d["kind"] == "auto" and d["rooms"].has("E3") and in_car: r = 9.0
		var want := 1.0 if ok and p.distance_to(c) < r and abs(p.y - c.y) < 2.0 else 0.0
		e[4] = move_toward(e[4], want, dt / 0.6)
		var k: float = e[4] * e[4] * (3.0 - 2.0 * e[4])
		var t: Transform3D = e[1]
		if lf.has("open_deg"): (e[0] as Node3D).transform = t.rotated_local(Vector3.UP, deg_to_rad(float(lf["open_deg"])) * k)
		else: (e[0] as Node3D).transform = t.translated(Vector3(lf["slide_godot"][0], 0, lf["slide_godot"][2]) * k)
		if lf.has("_blocker"): (lf["_blocker"] as CollisionShape3D).disabled = ok
```

(`jobs_bridge.jobs.site_access()` exposes `_site_access`; add a public wrapper in `job_system.gd` if needed.) Locked doors show the existing locked chip/toast «الباب مقفل - خاص بالطاقم».

## 4. Staff garage gate (`interact.json → gate`) – replaces `barrier_update()` (~line 678) and the `Roll_1` code in `props_update()` (~line 810)

Delete `barrier_update`, `hosp_barrier`, `roll_door`, `roll_t`, `roll_body` and their calls (lines ~1369 / ~1446). Add a `GarageGate` state machine fed by the JSON:

- **Nodes:** `Gate_RollDoor` (translate `open_move_local` = +4.0 m up; Godot +y), `Gate_ArmIn` / `Gate_ArmOut` (rotate `open_deg` 85 / −85 about the node's local Godot −Z axis: `rotation.z = -deg_to_rad(open_deg) * k`), `Gate_LightRed` / `Gate_LightGreen` (toggle `visible`), `Gate_Beacon` (blink while moving).
- **Colliders:** add `AnimatableBody3D` boxes from `collider_boxes` (centre `center_local` → Godot via HOSP_POS). Enable them only when the part is < 10 % from closed **and** the swept volume (`safety_zone`) is empty.
- **"فتح" chip:** show when the player is in `button_zone_vehicle` (Godot x/z/y ranges given) driving with heading within ±60° of local (0, −1) (Godot +z), speed < 3 m/s, or on foot within 2.5 m of `pedestal.godot` (52.5, 7.65, −179.2). Allowed = `garage_ok()` (staff on foot / `garage` in a private car / `ambulance` on duty). Otherwise show the locked chip with «للطاقم فقط».
- **Timings** (`timings`): door 3.0 s, arm 1.2 s starting at 0.8 s, hold 4.0 s after `safety_zone` is clear, minimum open 6 s, warning toast «الرجاء إخلاء مدخل المرآب» after 60 s.
- **Never trap / never crush:** any body in `safety_zone` during CLOSING → OPENING. Any body in `exit_zone`, or the inside button `inside_button.godot`, opens for anyone (free exit). On load, start OPEN if a body overlaps the zone.

```gdscript
enum GS {CLOSED, OPENING, OPEN, CLOSING}
var gate_s := GS.CLOSED; var gate_t := 0.0; var gate_clear := 0.0; var gate_open_time := 0.0
func gate_press() -> void:                       # from the chip / exit zone
	if gate_s in [GS.CLOSED, GS.CLOSING]: gate_s = GS.OPENING
func gate_update(dt: float) -> void:
	var busy := gate_zone_has_body("safety_zone")
	if gate_zone_has_body("exit_zone"): gate_press()
	match gate_s:
		GS.OPENING: gate_t = min(1.0, gate_t + dt / 3.0); if gate_t >= 1.0: gate_s = GS.OPEN; gate_open_time = 0.0
		GS.OPEN:
			gate_open_time += dt; gate_clear = 0.0 if busy else gate_clear + dt
			if gate_clear >= 4.0 and gate_open_time >= 6.0: gate_s = GS.CLOSING
		GS.CLOSING:
			if busy: gate_s = GS.OPENING
			else: gate_t = max(0.0, gate_t - dt / 3.0); if gate_t <= 0.0: gate_s = GS.CLOSED
	gate_apply(gate_t)       # door up 4.0*smoothstep, arms from t=0.27.., lights, colliders (only near closed + zone empty)
```

`gate_zone_has_body()` = an `Area3D` per zone built from the JSON boxes, checking `get_overlapping_bodies()` for the player body and vehicles.

## 5. Lifts (`interact.json → lifts`) – replace `LIFT_X` / `LIFT_LEVELS` (~line 638), `near_lift()`, `lift_go()`

| lift | levels (z) | stand points (Godot) | perms |
|---|---|---|---|
| L1 / L2 public (x 2.6 / 5.4) | −1 (−4.6), 0, 1 (4.2), **2 (8.4, roof pavilion)** | (30.6 / 33.4, 8.45 + z, −157.0) | −1 `lift_-1`, 0/1 public, 2 staff |
| BL1 bed / trauma | 0, 1, **R (9.6 helideck lobby)** | GF (40.3, 8.45, −172.8), 1F (37.8, 12.65, −175.4), R (37.8, 18.05, −170.2) | staff; R `roof` |
| SL service | −1, 0, 1 | (20.5, 3.85 / 8.45 / 12.65, −158.6) | staff |

```gdscript
const LIFT_LEVELS := {-1: [-4.6, 7.0], 0: [0.0, 7.0], 1: [4.2, 7.0], 2: [8.4, 7.0]}   # floor 4.2 m (owner decision)
```

- `near_lift()` should find the nearest lift from `hosp_data["lifts"]` (any `stand_godot` within 1.6 m and the same level).
- `lift_go()` teleports to the target level's `stand_godot` after opening and closing the `lift` doors whose record has `"lift": "<id>"`.
- Add menu buttons for 2 / R. In `jobs_config.json → access.lift` add `"2": "door_staff"`; check R in code with `zone_allowed("roof")`.
- BL1 carries a stretcher patient with the player (same teleport for the carried object).

## 6. Job and faction configuration

`jobs/data/jobs_config.json`:
- `jobs.ems.licence.pos` → `[21.6, 8.45, -152.25]`: reception window 2, public side. The reception is an enclosed staff room; the public interacts at the four window points `reception_*` (registration (19.9, 8.45, −152.25), licence, requests, discharge).
- `jobs.ems.duty_point.pos` → `[8.5, 8.45, -173.4]` (men's changing room). Add the second point `[15.5, 8.45, -173.4]` (women's) if the duty point becomes a list.
- `access.zone_perm` add: `"morgue": "door_morgue", "pharm": "door_pharm", "icu": "door_icu", "mri": "door_mri", "press": "door_press", "roof": "door_roof", "direction": "door_direction"`.

`jobs/data/ems_config.json`:
- `er_points[0].pos` → `[45.75, 8.45, -139.0]`, `r` 10. This is the ambulance stop lane in front of the ED ambulance doors.
- `mmu_point` and `ambulance_spawn` are unchanged (the garage is kept).
- Update the `calibrate` note.

`jobs/data/factions.json` (hospital ranks → `perms`, cumulative):

| perm | first rank |
|---|---|
| `door_mri`, `door_press` | trainee |
| `door_roof` | paramedic |
| `door_pharm`, `door_icu`, `door_morgue` | nurse (also police on duty for `door_morgue`: add it to the police faction's duty perms) |
| `door_direction` | **chief** + appointed deputies (owner confirmed). Implement deputies as an `appointed_perms: ["door_direction"]` list on the player career, granted by the director |

## 7. Seats, treatment spots, service points

- `seats` (204): replace `add_seats()` input. Each seat has `godot`, `facing_godot` and `approach_godot` (a free standing point; the character walks there, turns to `facing` and sits). All seats were checked to be reachable.
- `treatment_spots` (42): beds, resus, OR tables (`requires: scrub_in`), incubators, dialysis chairs, triage chairs. Each has `perm` and `approach_godot`. They are the targets for in-hospital treatment steps.
- `points` (40):
  - `reception_window` ×4, `pharmacy_window` ×3, `duty_point` ×2, `er_delivery`, `mmu`, `metal_check` (before the MRI zone IV door), `scrub_in`, `specimen_tube`, `identify_body`, `autopsy`, `director_desk`, `appointment`, `job_interview`, `helipad`…
  - Map each `kind` to a `jobs_bridge.context_code()` action.

## 8. Remove the old code paths
- `hosp_door_update()` (old centres (−6, −10) and ER (29, −17.85)) → replaced by `hosp2_doors_update()`.
- `er_doors`, `hosp_doors`, the old `SD_` swing door handling and `swing_doors` entries from `hospital_props.glb`.
- `barrier_update()`, `roll_door` (§4).
- The old lift constants (§5).

## 9. Lighting (Godot side)
- Add a `LightmapGI` covering the hospital node: bake per level (static), texel 0.08 m, then remove most real-time lights.
- The glb carries no punctual lights. Emissive ceiling panels light the bake.
- Keep at most 4 dynamic OmniLights (resus lamp, OR lamp, gate beacon, ambulance bay) without shadows.
- Add 1–2 `ReflectionProbe` per level (box projection) for the glass and steel.

## 10. Test checklist (in game, `--shot` views)
1. Walk the main entrance → hall → reception windows (counter blocks you; licence chip at window 2).
2. As a non-staff player: every `r`/`dbl` staff door stays solid; public doors open; the reception door (staff lobby) is locked.
3. Garage:
   - Drive to the gate as staff: «فتح» appears, the door rises in 3 s and the arm in 1.2 s.
   - Stop under the door: it never closes.
   - Exit from inside without staff rank: it opens automatically.
4. Lifts L1/L2 to −1/0/1/2, BL1 to the helideck, SL from the garage.
5. ED: deliver at (45.75, 8.45, −139.0); the ambulance door opens for the vehicle.
6. Performance on the target phone: one interior level visible; check draw calls and frame time in the hall, ED and garage.
