# Madinati3D: handoff (state after v0.35, 2026-12-22)

## Owner and rules (keep exactly)
- Algerian owner, phone only, writes in Darija: answer in Algerian Arabic, short sections for a phone screen.
- "المهم فاهمني لا تعدل على شي الا لما نتفق": change nothing without agreement.
- "كن دقيقا فكلشي يلزم الاخطاء ما تكونش": be precise, no mistakes. "نحن لا نمزح هنا".
- No cartoon or low-quality look. Do not copy competitors' UI.
- Process: small steps; images before every APK; commit and push to GitHub before sending each APK.
- Legal: only CC0 / CC BY assets (credits in game/CREDITS.txt and in the in-game credits label in main.gd). No ripped game maps or assets.
- Never type or ask for passwords. Signing keys are NOT in this repo (kept outside GitHub).

## Project
- Godot 4.8 (Linux editor), Android APK, Mobile renderer (Vulkan). Built and signed in the cloud workspace.
- game/ = Godot project (main.gd holds almost everything). tools/hospital/ = Blender (bpy module) scripts that generate the hospital.
- Versions are in game/export_presets.cfg (now code 35 / "0.35").
- Pipeline:
  1. `godot --headless --import`
  2. `godot --headless --export-release Android build/raw.apk`
  3. zipalign
  4. sign with the owner's keystore
  5. `apksigtool verify`
- IMPORTANT: always check renders with the Vulkan driver (lavapipe: `apt-get install mesa-vulkan-drivers`). Use `--rendering-driver vulkan`, not opengl3, because the phone uses Vulkan. Mesh auto-LOD is disabled for hospital.glb and hospital_props.glb (`generate_lods=false` in their .import files): with LOD on, the phone removed the ramp, the ceilings and the lift shapes.
- Test hooks in main.gd:
  - `--shot=PATH --at=N --pos=x,y,z --yaw=RAD --pitch=RAD`
  - `--cam=x,y,z,tx,ty,tz` (free camera, Godot coordinates)
  - `--trace`, `--fullmap`, `--liftmenu`
- Hospital coordinates: local Blender coords (x east, y north, z up). Godot position = HOSP_POS (28, 8.45, -150) + (x, z, -y).

## Hospital (v0.35)
- Built by tools/hospital/hosp_build.py, which runs lobby, rooms, garage, floor1, gf2, props, props2 and exterior.
- It exports game/world/tokyo/hospital.glb (no images; Godot assigns materials by name in h_mat()) and hospital_props.glb (props with embedded JPEG textures).
- Material naming:
  - `X_<file>[__a][__e]` loads world/tokyo/hosp/x/<file>.png or .jpg (`__a` = alpha cut-out, `__e` = glowing).
  - `C_*` uses the model's own colour.
  - `mat()` is idempotent per name. A duplicate name would export as `.001` and lose its look in Godot.
- Props libraries (built outside the repo from downloaded Sketchfab/Poly Haven files):
  - props_lib.py builds props_lib.blend.
  - props_lib2.py builds props_lib2.blend (furniture, gym, lockers, office).
  - Every model faces -Y at rz 0.
- Ground floor: lobby + reception + pharmacy; cafe in the west wing (glass link); medicine pickup hatch + changing room; 2 treatment rooms; residents room; north wing with consult rooms, lab, sterilisation, 2 operating rooms and the medical supplies store.
- First floor: director, deputy, 2 doctors' offices, staff room, upper lobby with information desk, conference hall, gym.
- Garage -1: ambulance bays, medicine store, goods store, two-way aisles, roll door (staff), lifts -1 / 0 / 1.
- Outside: one-way drop-off loop under the canopy, visitor parking with disabled bay, plaza, island flower beds, garden, ER road. Map pin: red rounded square with a white H.
- `is_staff()` is a stub that returns true. Replace it with the jobs and ranks system.

## Waiting for the owner
1. Create a PUBLIC GitHub repo "madinati3d-content" for in-game downloads (content packs). The APK is 191 MB.
2. Answer: also replace the city-wide asphalt texture (red streaks)?
3. Five planning agents were started (QA, asset scout, map planner, jobs/login designer, performance + in-game download). Their reports go to agents/ in this repo if they finished.

## Next steps (proposed)
1. Fix what QA found.
2. Build the in-game download system (content .pck packs + manifest) to shrink the APK.
3. Next public building, with its map icon.
4. Jobs and accounts system (backend choice in the jobs report).
