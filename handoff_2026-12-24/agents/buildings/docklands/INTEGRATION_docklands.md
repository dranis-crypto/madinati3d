# Docklands NE buildings: integration

Built 2026-12-24 against the final Docklands roads (roadgen REPORT_docklands.md §12: footprint and roads of 2026-12-23 23:41) and the corrected terrain `roadgen/out/terrain/g02.glb` and `g12.glb`. This area (x > 1207, z < 443) has no PLATEAU building tile, so these buildings are new and no tile needs cutting.

## Files

| file | goes to | what |
|---|---|---|
| `out/docklands_buildings.glb` | `res://world/tokyo/docklands_buildings.glb` | 88 buildings in 12 cells (`DOK_cell_x*_z*`), 110,756 triangles, Godot world coordinates, no node transforms. 4 materials: `MID_Wall`, `MID_Glazing` and `MID_Roof` are **name-only** (they take the Midtown materials at runtime, so the atlases are not loaded twice); `DOK_Industrial` has its 2048×1024 textures embedded. |
| `out/docklands_buildings_col.glb` | `res://world/tokyo/docklands_buildings_col.glb` | 209 collision boxes (translation + Y rotation, no scale; size = mesh AABB). Most buildings are one solid box. The factory is walls, floor, roof and props, so its lobby and hall can be walked in. |
| `out/factory_interaction_points.json` | `res://world/tokyo/docklands_factory_points.json` | Factory b00788: entrance, licence desk (job_offices desk rule), worker spawn, hall door, foreman, 13 workstations, racking pick points, forklift spawn, 3 docks, yard gate. Godot metres; yaw in degrees about +Y, 0 = facing −Z. |
| `out/docklands_buildings.json` | (reference) | Per building: kind, footprint, plan lots, triangles, checks. |

**Prerequisites:**
- The Docklands roads, the corrected g02/g12 and the cut b02/b12 from REPORT_docklands.md §12 must be in the game. The buildings sit on the corrected terrain.
- `midtown_buildings()` (Midtown v3) must run first, because it fills `mid_mats`.

## Import settings (docklands_buildings.glb)

- `meshes/generate_lods=false`
- `meshes/ensure_tangents=true`
- `gltf/embedded_image_handling=1` (extract)

These are the same as for midtown_buildings.glb.

## main.gd

```gdscript
# ------------------------------------------------------------------ Docklands NE: new port/industrial buildings (procedural, CC0) + box collision
const DOK_BLDG := "res://world/tokyo/docklands_buildings.glb"
const DOK_COL := "res://world/tokyo/docklands_buildings_col.glb"
var factory_points := {}

func docklands_buildings() -> void:
	if ResourceLoader.exists(DOK_BLDG):
		var n := load_model(DOK_BLDG); n.name = "DocklandsBuildings"; add_child(n)
		for mi in n.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			m.layers = CITY_LAYER; m.visibility_range_end = 1600.0
			for i in m.mesh.get_surface_count():
				var src := m.mesh.surface_get_material(i) as BaseMaterial3D
				if src == null: continue
				var nm := src.resource_name
				if not mid_mats.has(nm):                 # DOK_Industrial (and MID_* if Midtown was not loaded: then they stay untextured)
					var mt := src.duplicate() as BaseMaterial3D
					mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
					mid_mats[nm] = mt
				m.set_surface_override_material(i, mid_mats[nm])
	if ResourceLoader.exists(DOK_COL):
		var c := load_model(DOK_COL)
		var body := StaticBody3D.new(); body.name = "DocklandsBuildingsCol"; add_child(body)
		for mi in c.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			var bb := m.mesh.get_aabb()
			var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = bb.size; cs.shape = bs
			cs.transform = _rel_xform(c, m) * Transform3D(Basis.IDENTITY, bb.get_center())
			body.add_child(cs)
		c.free()
	var fp := "res://world/tokyo/docklands_factory_points.json"
	if FileAccess.file_exists(fp): factory_points = JSON.parse_string(FileAccess.get_file_as_string(fp))
```

In `tokyo()`, call `docklands_buildings()` right after `midtown_buildings()`.

## What is there

| kind | count | triangles | notes |
|---|---|---|---|
| factory (b00788) | 1 | 3,856 | See below. |
| warehouse / port shed / workshop / yard shed | 34 | 12,442 | Profiled cladding over a concrete plinth, polycarbonate bands, dock doors with shelters and bumpers, roller and steel doors with canopies, office windows, duo-pitch seam roofs with roof lights. |
| sawmill, ore bays (Trade Yard) | 2 | 2,232 | Open saw shed with log and timber stacks; concrete bunker bays with aggregate heaps. |
| office | 15 | 27,918 | Midtown v3 facades (ribbon, grid, punched) in the Docklands concrete family. |
| residential | 32 | 62,102 | Midtown v3 residential with balconies, on the plan's lowrise lots at the north, south and east edges. |
| fuel (2), showroom (1), car park (1) | 4 | 2,206 | Fuel stations have a plain canopy, pumps and a kiosk; no brands. |

**Factory layout:**
- Office wing on the boulevard with a glazed double-height lobby, glass double doors and a canopy (the main entrance).
- Licence desk in the lobby.
- 44 × 30 m sawtooth hall with 3 CNC machines, 2 hydraulic presses, a conveyor with 2 stations, 4 workbenches, pallet racking, a foreman booth and a forklift bay.
- 3 docks to a fenced yard, with a truck gate and guard booth on the south street.

## Checks (`out/docklands_buildings.json` → `checks`: ALL PASSED)

- 0 triangles and 0 collision boxes inside the road footprint (5 cm tolerance; all `*_footprint.wkb`, including the ramps).
- 0 triangles or boxes under or through any elevated deck (road triangles more than 2.5 m above the terrain, plus 1 m).
- No overlap with the existing tile buildings at the b12/b02 edges.
- Every building reaches the corrected terrain along its whole outline (1 m sampling); no floating bases.

## Open points (designer decisions)

1. **Lots moved to real blocks:** the plan lots predate the road layout. Many overlapped roads, and 6 lay mostly under the expressway decks. Buildings were placed on the real blocks instead; each block's use comes from the plan lots that overlap it.
2. **Housing lots used for offices:** 5 lowrise lots in the core (r03837, r03825, r03866, r03865, r04035, in blocks D047/D078/D079/D084) became offices next to the factory and the canal.
3. **Not built:** the 5 villa lots (180 m², inside industrial blocks) and parking b00828 (196 m²) were not built as such.
4. **Steep lots:** two port sheds at the south edge (DK082 and DK083, terrain range up to 5.7 m) and warehouse DK087 get a tall concrete plinth on the low side.
5. **Art sign-off:** the DOK_Industrial colours (silver grey, anthracite, off-white, steel blue cladding) are a proposal that needs art-director sign-off.
6. **Texture memory:** the extra VRAM for DOK_Industrial is about 8–9 MB with ETC2/ASTC and mips (3 maps at 2048×1024).
7. **Unverified on 4.8:** Godot 4.8 glTF import behaviour (material channels, tangents) is unverified, as for Midtown.
