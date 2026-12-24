# Madinati3D – Hospital v0.35 visual QA report

Renderer: Vulkan Mobile via `/tmp/cams.sh` (1280x720, tiles 640x350). All coordinates are hospital-local (x east, y north, z up, m).
Coordinates of objects are **estimated from the renders** (±1 m) unless they come from the brief.
Collages are in `/home/claude/agents/qa/` (`cNN_*.jpg`). Tiles are numbered row by row: t1 top-left, t2 top-right, t3 bottom-left, t4 bottom-right. Full-res frames: `cNN_full_<tile-1>.png`.

| Collage | t1 | t2 | t3 | t4 |
|---|---|---|---|---|
| c01_lobby_cafe | lobby from SE (6,-3,1.7) | lobby from W (-18,1,1.7) | pharmacy (-14,2,1.7) | cafe (-26,0,1.7) |
| c02_east | east corridor (8.6,3.6) | treatment 1 (8.8,5.2) | changing room (13.2,2.0) | lobby east wall / hatch (3.5,0.6) |
| c03_east_north | treatment 2 (12.6,5.2) | residents room (16.6,5.2) | north corridor (-36,15.8) | supplies store (-25,18.5) |
| c04_northrooms | consultation 1 (-18.4,18) | lab (-1.2,18) | sterilisation (5.2,18) | OR 1 (11.5,18) |
| c05_or2_floor1 | OR 2 (18.3,18) | director (-12,6.6,5.56) | doctor 2 (0.5,9.4,5.56) | 1st-floor corridor (-11,5.8,5.56) |
| c06_floor1b | staff room (-11.2,2.6,5.56) | upper lobby (-9.5,6,5.56) | conference (9,4,5.56) | gym (-25,4.6,5.56) |
| c07_garage | ambulance bays (-12,-12,-2.9) | toward ramp (-27,-6,-2.9) | medicine store (-21,2.6,-2.9) | garage lifts (4,-3,-2.9) |
| c08_outside | island → canopy (-6,-34,1.7) | aerial (-60,-75,40) | ER pavilion (19,-32,1.7) | visitor parking (-24,-28,1.7) |
| c09_extras | ramp top looking N (-34,-30,0.8) | trench from SE (-22,-42,3) | conference reverse (19.3,-3.3,5.56) | pickup store (9,2.2,1.7) |
| c10_extras2 | ramp/parking aerial (-20,-38,14) | cafe looking S (-31,11,1.7) | reception front (-6,-2,1.7) | garage outside goods store (11,-1,-2.9) |

---

## CRITICAL

1. **Garage / ramp trench – garage is open to the sky; parking bays and a column sit under the open trench**
   - Where: garage west side, approx. x -32..-30, y -30..-5 (ramp trench x -37.5..-30.5).
   - Seen: from the top of the ramp (c09 t1, full frame `c09_full_0.png`), the area right of the ramp's yellow kerb shows **garage floor with parking-stall lines and a yellow/black striped column (≈ x -31, y -22) under open sky**. The column ends at parapet height and holds up nothing. From inside the garage at eye height (c07 t2, `c07_full_1.png`) the player looks SW and sees **city buildings and sky at eye level**. The ground slab edge overhead shows as a **zero-thickness strip with grass texture on its edge and underside**, and there is no retaining wall.
   - Fix: build a full-height concrete retaining wall along the east edge of the trench (x ≈ -30.5) from y -36 to the point where the ramp reaches garage level. Leave only the entry opening at the bottom. Add the opposite trench wall (x -37.5) from the ramp surface up to z 0. Give the ground slab a 0.3–0.4 m concrete edge and a concrete soffit instead of grass. Remove the stall markings and the column that fall inside the open trench, or extend the garage roof over them.

## MAJOR

2. **Changing room – the south wall is clear, full-height glazing to the street**
   - Where: changing room x 12.6..19.8, south wall y ≈ -3.8 (c02 t3).
   - Seen: behind the locker rows the wall is transparent glass. Trees, the outside and sunlight patches on the floor are fully visible. No real hospital changing room would be this exposed.
   - Fix: make the wall solid, or use frosted/opaque glass with a high clerestory strip only (sill ≥ 2.0 m).

3. **Treatment rooms 1 & 2 – IV stand base is detached and floating**
   - Where: treatment 1 ≈ (9.6, 8.5, 0); treatment 2 ≈ (13.4, 8.5, 0) (c02 t2, c03 t1; crop of `c02_full_1.png`).
   - Seen: the IV pole stands alone. Its 4–5 caster feet lie loose on the floor as separate small blue rectangles, not joined to the pole.
   - Fix: re-parent or move the base mesh so that the star base is centred at the pole's foot, or replace it with a single-mesh IV stand.

4. **Treatment rooms 1 & 2 – look empty, cheap and not clinical; the two rooms are identical copies**
   - Where: x 8.2..12.1 and 12.1..16, y 4.6..13.8 (c02 t2, c03 t1).
   - Seen: each room has only an antique rusty iron bed placed in the middle of the room, a free-hanging curtain, a black upholstered dining chair against the far wall and an empty white frame on the wall. The layout is identical in both rooms. Walls are blown out by the lamp hotspot.
   - Fix: use a modern adjustable treatment couch against the wall with a ceiling curtain rail around it, a doctor desk + PC + office chair, a sink with dispenser, a glove/sharps wall unit and a medical cabinet. Mirror or vary the second room, and replace the blank frame with a real poster or remove it.

5. **Lobby – potted plant blocks a double door next to the pharmacy**
   - Where: door at approx. x -12.5, y 6.1 (east of the pharmacy, west of the brick feature wall). Plant ≈ (-12.3, 5.6) (c01 t2 and t3, crop of `c01_full_1/2.png`).
   - Seen: a large terracotta pot with a plant stands right in front of the door leaves, in the middle of the door's swing and walking path.
   - Fix: move the plant ≥ 1 m sideways (for example to x -14.5 against the wall, or beside the brick wall at x ≈ -10.5).

6. **North corridor (and 1st-floor corridor) – stretcher clips into the wall handrail; sheet hangs in the air**
   - Where: ground-floor north corridor ≈ (-34, 14.7, 0) against the south wall (c03 t3, crop). The same stretcher model is in the 1st-floor corridor ≈ (-15, 4, 3.86) (c05 t4).
   - Seen: the stretcher frame overlaps the wooden bumper rail. The white sheet drapes past the frame edge and through the handrail. It also narrows the 3 m corridor.
   - Fix: pull it 0.15 m away from the wall (y ≥ 14.75), or better, park it in a bay or room. Clip the sheet mesh to the mattress. Drop the 1st-floor copy (offices floor).

7. **Medical supplies store – stray bare metal frame in the middle of the room; derelict trolleys; empty racks**
   - Where: store x -37.7..-24, y 17.6..25.7. Frame ≈ (-29, 20.5) (c03 t4, crop of `c03_full_3.png`).
   - Seen: a blue vertical post with a long horizontal rail at ~0.9 m and a short leg stands alone, attached to nothing. It looks like a broken shelf or an unfinished mesh. The two army-green, scratched, rusty trolleys look like a military or garage workshop. Wire racks along the north wall are completely empty.
   - Fix: delete the stray frame (or finish it into a full shelving unit). Swap the trolleys for stainless/white medical carts. Fill the racks with boxed supplies, labelled bins and linen.

8. **Stores look empty (no stock anywhere)**
   - Medicine store, garage, x -29.7..-20.3, y 2..7.85 (c07 t3): one row of empty wood/black shelves. There is a garage-style yellow wall stripe and a striped column inside the store.
   - Pickup store x 8.2..12.6 (c09 t4): two empty shelving units, a dark glass cabinet and a low dark plank lying at ~0.3–0.4 m height near the floor. The plank looks like a counter at the wrong height. The south wall is clear glass to the street.
   - Sterilisation x 4..8, y 17.6..25.7 (c04 t3): three bare floating wall shelves, a low dark bench and a dark block. No autoclave, trays or instrument packs.
   - Fix: add stock (medicine boxes, cartons, pallets), raise the pickup-store counter to 0.9–1.0 m under the hatch, use frosted glass for the store window, and add an autoclave, washer-disinfector and instrument trays in sterilisation.

9. **Garage – completely empty, including the ambulance bays**
   - Where: whole garage z -4.6. Ambulance bays x -8..-0.5, y 2.7..7.7 (c07 t1, t4).
   - Seen: no vehicles at all. The bays and stalls are bare painted lines between striped columns, and the space reads as unfinished.
   - Fix: park 1–2 ambulances in the bays and 6–10 static cars in the stalls. Add cable trays or ducts on the ceiling, exit and speed signs, and wheel stops.

10. **ER pavilion – tree passes through the canopy; hedge runs under the canopy into the ambulance drop zone; lamp post in front of the sign**
    - Where: ER pavilion x 22..36, y -18..-4. SW corner of the canopy ≈ (23, -16) (c08 t3, `c08_full_2.png`).
    - Seen: a tree trunk stands right at the canopy column and its crown passes through the canopy roof. The garden hedge continues under the canopy onto the red ambulance area. A black lamp post stands directly in front of the EMERGENCY sign, very close to the canopy edge.
    - Fix: move the tree ≥ 3 m out from the canopy edge, stop the hedge at the canopy line (leave the drop zone clear), and move the lamp post to the road edge, out of the sign's sightline.

## MINOR

11. **Overexposure / hotspots**. Treatment 1/2 (c02 t2, c03 t1), sterilisation (c04 t3), lab east wall (c04 t2): walls near the point lights are blown to near-white. Ceiling lamp panels in the lobby and cafe bloom strongly (c01 t1, t4). The marble floor in the lobby shows bright glare spots (c06 t2, c10 t3). Fix: lower light energy and range for the small rooms (or use 2 weaker lights), reduce emission on the lamp planes, and raise floor roughness slightly.

12. **Floor dithering / stipple noise**. A visible speckle pattern on floors near walls: treatment rooms (c02 t2), supplies store (c03 t4), conference carpet (c06 t3), garage (c07). It looks like shadow/AO dithering on the mobile renderer. Fix: check the shadow filter quality and SSAO settings for Mobile, or bake AO into the floor textures.

13. **Conference hall – cheap furniture; harsh sun pattern**. x 8.2..19.8, first floor (c06 t3, c09 t3). Tables are long narrow plank-like boards with grey slab legs. Chairs are black tufted dining chairs. A strong checkerboard/striped sun pattern covers the carpet along the glazing. The layout itself is correct: rows face the screen on the north wall. Fix: use wider (0.6–0.7 m) conference tables with modesty panels and stackable conference chairs, and soften the sun pattern by adding blinds or reducing shadow contrast at the louvres.

14. **Gym – sparse for its size**. West wing x -37.7..-24.3, 1st floor (c06 t4): one power rack, a dumbbell rack, two benches and a locker row in a ~13x17 m room. Fix: add treadmills or bikes along the glazing, mats, and a mirror wall with a handrail.

15. **Residents room – shelf unit right at the doorway; sparse**. x 16..19.8 (c03 t2). An empty black/wood open shelf sits immediately inside the door at ≈ (17, 5.5). The rest is a small desk, a stool-like table and one sofa. No beds or lockers. Fix: move the shelf to a wall away from the door, and add bunk/rest beds, lockers and a kitchenette.

16. **Wet-floor sign on the lawn**. Visible through the glazed east end of the ground-floor corridor (x ≈ 20, y ≈ 3.6), standing on grass outside (c02 t1). Fix: remove it or move it inside onto a hard floor.

17. **Rusty, dented trash can in the ER garden** ≈ (21, -25) (c08 t3). It looks derelict. Fix: use a clean modern street bin.

18. **Surrounding terrain texture** (c08 t2 aerial). The ground around the site is a blurry grey texture with red smears and no road detail. Fix: a higher-resolution tiling asphalt/pavement material, or a detail texture.

19. **OR 1 / OR 2 identical; graphic monitor image**. x 8..15 and 15..21.7 (c04 t4, c05 t1). The two rooms are exact copies. The endoscopy tower monitor shows a bloody wound close-up. The lightbox on the west wall is very bright. Fix: vary equipment placement, and show a neutral vital-signs or endoscope UI image instead of gore.

20. **Lab and sterilisation – floating shelves almost empty** (c04 t2, t3). One white object on a long wall shelf. Fix: add reagent bottles, analysers, a centrifuge and a fridge.

21. **Doctor 2 office – dining chairs as visitor chairs** (c05 t3) ≈ (3, 11.5, 3.86): two black tufted dining chairs side by side in front of the desk. Fix: office or visitor chairs.

22. **Reception – logo duplicated** (c10 t3) at ≈ (-6, 4): the red "City Hospital" logo appears on the brick wall and again on the desk front directly below. Fix: keep one, and put a plain panel or wayfinding on the other.

23. **Pharmacy window – no glass, no staff-side detail** (c01 t3), x -19.7..-13.6, y ≈ 6.1. It is an open hole with a wooden sill and two rows of boxes behind. Fix: add a glass screen with a speaking slot, a counter-top till/PC and a queue number display.

## Checked and found OK
Director office (c05 t2), staff room (c06 t1), cafe (c01 t4, c10 t2), consultation 1 (c04 t1), garage lifts (c07 t4), lobby east wall + pickup hatch + double door (c02 t4), drop-off canopy / island path (c08 t1), visitor parking (c08 t4, c10 t1), first-floor upper lobby (c06 t2). All signs seen were readable and not mirrored (RECEPTION, PHARMACY, LIFTS, EMERGENCY, room plates).

## Not covered
Goods store interior (c10 t4 shows only its door from the garage), deputy office, doctor 1 office, consultations 2–3 and the 1st-floor information desk close-up were not rendered.
