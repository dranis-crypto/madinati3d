# Midtown buildings v3: integration

Built on 2026-12-23 against the **current** game tiles `world/tokyo/b01/b11/b21.glb`. The source md5s are recorded in `out/tiles/tiles_report.json`. If the game tiles change again, re-run `tools/run_all.sh` first, because the face addresses would be stale.

## Files

| file | goes to | what |
|---|---|---|
| `out/tiles_v4/b01.glb`, `b11.glb`, `b21.glb` (supersede `out/tiles/`) | `res://world/tokyo/` (replace the existing files) | The current tiles minus the faces of the 171 replaced buildings, of r02526 (floating roof, removed) and of every floating piece (see `out/tiles_v4/float_report.json`). Only the index buffers changed: vertex data, materials and node/mesh layout are identical. b02/b12 are unchanged and not included. |
| `out/midtown_buildings.glb` | `res://world/tokyo/midtown_buildings.glb` | The 171 rebuilt buildings: 14 cell nodes, 3 materials (`MID_Wall`, `MID_Glazing`, `MID_Roof`), textures embedded, Godot world coordinates, no node transforms. 358,028 triangles. (2026-12-24: r02526 dropped, it was the floating frame.) |
| `out/midtown_buildings_col.glb` | `res://world/tokyo/midtown_buildings_col.glb` | 997 box proxies, 1 to 16 per building. Each box is a node with translation and Y rotation only (no scale); the box size is the mesh AABB. For collision only, never rendered. |
| `out/replaced_buildings.json` | (reference, not shipped) | Status of every Midtown kept building. |

The hospital site (x −10…66, z −190…−110) is untouched. No triangle, box or removed tile face lies on it, or within 10 m of it for the glb. See `cache/check_report.json`.

## Steps

1. Back up `world/tokyo/b01.glb`, `b11.glb`, `b21.glb`. Copy the five files above into `world/tokyo/`.
2. Open the editor once (or run `godot --headless --import`). Then set the import options of **midtown_buildings.glb** (Import dock, or edit its `.import` file and reimport):
   - `meshes/generate_lods=false`: same policy as hospital.glb until the facades have been checked on the phone. Auto-LOD can collapse the thin reveals and fins.
   - `meshes/ensure_tangents=true`: required, because the normal maps need tangents and the glb has none.
   - `gltf/embedded_image_handling=1` (extract textures): keep the default. The atlases become `midtown_buildings_*.jpg/png` and get VRAM compression (ETC2/ASTC are on in project.godot).
   - Leave the tiles' `.import` files as they are: they are the same files with new contents.
   - **midtown_buildings_col.glb** needs no special settings. Its node names have no `-col`/`-colonly` suffixes, so the importer creates no collision on its own.
3. Add the code below to `main.gd` and call `midtown_buildings()` in `tokyo()` right after the tile loop (before `city_roads()`).
4. Check on the phone build: Midtown street level near (24, −284) (towers), building b01516 at (91, −463), and the hospital surroundings.

## main.gd

```gdscript
# ------------------------------------------------------------------ Midtown: upgraded PLATEAU buildings (own facades, CC0 textures) + box collision
const MID_BLDG := "res://world/tokyo/midtown_buildings.glb"
const MID_COL := "res://world/tokyo/midtown_buildings_col.glb"
var mid_mats := {}      # one material per name, shared by all 14 cells

func midtown_buildings() -> void:
	if ResourceLoader.exists(MID_BLDG):
		var n := load_model(MID_BLDG); n.name = "MidtownBuildings"; add_child(n)      # world space, no transforms
		for mi in n.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			m.layers = CITY_LAYER                 # like the tiles: not lit by the hospital lamps
			m.visibility_range_end = 1600.0
			for i in m.mesh.get_surface_count():
				var src := m.mesh.surface_get_material(i) as BaseMaterial3D
				if src == null: continue
				var nm := src.resource_name
				if not mid_mats.has(nm):
					var mt := src.duplicate() as BaseMaterial3D
					mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
					if nm == "MID_Glazing":
						mt.emission_enabled = false   # night window mask is in the glb; switch on later (emission_energy_multiplier) for night
					mid_mats[nm] = mt
				m.set_surface_override_material(i, mid_mats[nm])
	if ResourceLoader.exists(MID_COL):          # boxes instead of trimesh: the facades have thin fins/balconies
		var c := load_model(MID_COL)
		var body := StaticBody3D.new(); body.name = "MidtownBuildingsCol"; add_child(body)   # not "Ground*": tokyo_spawn treats it as a roof
		for mi in c.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			var bb := m.mesh.get_aabb()
			var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = bb.size; cs.shape = bs
			cs.transform = _rel_xform(c, m) * Transform3D(Basis.IDENTITY, bb.get_center())
			body.add_child(cs)
		c.free()
```

In `tokyo()`:

```gdscript
	for t in TOKYO_TILES:
		...                       # unchanged
	midtown_buildings()           # new
	city_roads()
```

The tile loop stays as it is: it still builds trimesh collision from the new b01/b11/b21, which no longer contain the replaced buildings. The boxes take their place.

**Engine note (unverified):** the project reference docs are pinned to Godot 4.7 and the game runs 4.8. These glTF import behaviours are not covered by the reference files and should be checked on first import:
- material import (metallicRoughness → roughness/metal channels, occlusion → AO)
- emission when `emissiveFactor` is 0
- tangent generation
- extracted-texture compression

`find_children`, `BoxShape3D`, `get_aabb`, `set_surface_override_material` and `visibility_range_end` are already used the same way in main.gd.

## Rollback

Restore the three backed-up tiles, delete the two new glb files and remove the `midtown_buildings()` call.

## Budgets

| budget | value | note |
|---|---|---|
| Triangles | 358,028 of the 400,000 district target | 2 buildings stay above their own cap: r02035 at 1,510/1,500 and r02503 at 4,100/3,500 |
| Draw calls | 3 per cell, 14 cells (42 surfaces in the district) | Unchanged per cell. A street view typically sees 6 to 12 cells, so 18 to 36 draw calls plus shadow passes. |
| Textures | Same 2048² wall and glazing atlases and 1024² roof texture as phase 1 | No new textures: the shopfront variety came from repacking the glazing atlas. The VRAM estimate of about 24–36 MB with ETC2/ASTC and mips is unchanged. |
| Collision | 997 boxes | Replace about 39k trimesh faces in the tile collision. |
