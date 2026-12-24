# HUD v2 integration (UX v2) - exact steps

Built and checked in `/home/claude/agents/ui/work_game` (a copy of the game; build/ excluded).
The patches are against the live `/home/claude/godot/game` files as of 2026-12-23 22:53. That main.gd already contains the upstream fly mode, and the patch covers it: fly buttons use v2 hits, and `hud_v2.fly_controls()` draws them in the v2 style. Dry-run verified: hud_v2.patch and ui_kit_v2.patch apply with no fuzz, and the result is byte-identical to the tested work copy.

## Files
| deliverable | where it goes |
|---|---|
| `v2_files/ui/hud_v2.gd` (new) | `game/ui/hud_v2.gd` |
| `v2_files/ui/ui_kit.gd` (palette and fonts set to v2) | replaces `game/ui/ui_kit.gd` (or apply `ui_kit_v2.patch`) |
| `v2_files/fonts/IBMPlexSansArabic-{Regular,Medium,SemiBold}.ttf` (new, OFL) | `game/fonts/` (Bold is already there) |
| `hud_v2.patch` | patches `game/main.gd` and `game/jobs/jobs_hud.gd` |
| `CREDITS_v2_addition.txt` | replace the `Font:` line in `game/CREDITS.txt` |

## Steps
```sh
cd /home/claude/godot/game
A=/home/claude/agents/ui
cp $A/v2_files/ui/hud_v2.gd ui/
patch -p1 --dry-run < $A/ui_kit_v2.patch && patch -p1 < $A/ui_kit_v2.patch     # or: cp $A/v2_files/ui/ui_kit.gd ui/
cp $A/v2_files/fonts/*.ttf fonts/
patch -p1 --dry-run < $A/hud_v2.patch && patch -p1 < $A/hud_v2.patch
# if main.gd changed meanwhile and the patch fails: python3 $A/tools/apply_v2.py /home/claude/godot/game
#   (anchor-based, same edits; it stops with an assertion if an anchor is gone)
G=../Godot_v4.8-stable_linux.x86_64
nice -n 10 $G --headless --import
nice -n 10 timeout 300 $G --headless -- --trace 2>&1 | grep -c "SCRIPT ERROR"     # must print 0
```
Add the OFL licence text next to the fonts (`fonts/OFL.txt`; the text ships with IBM Plex, https://github.com/IBM/plex/blob/master/LICENSE.txt). The OFL asks for it when the fonts are distributed inside the APK.

## What the main.gd patch does (each hunk is marked `HUD v2`)
1. `preload("res://ui/hud_v2.gd")`, `var hud2`, and a helper `hit(name, pos, old_radius)`: v2 hit areas when hud2 is set, otherwise the old round-button test.
2. `Hud._draw()`: the first line delegates to `hud2.draw(self)`. The old drawing code stays below it, unchanged.
3. `btn_pos()` and `joy_base()` return the v2 geometry.
4. `make_ui()` creates hud2 unless `--hudv1` is passed, sets `jobs_bridge.hud.v2 = true`, and hides the FPS label (`--fps` shows it again).
5. `_input()`: round minimap hit, a phone-button tap, and v2 hits for the car buttons, jump, camera and character. The single action chip runs `hud2.do_action()`.
6. `jobs_hud.gd`: `var v2`. When it is true, jobs_hud skips its money, job chip and gold context button. hud_v2 draws those, and a tap on the chip calls `jobs_bridge.context_do()`. The call card, treatment, reception menu and markers are unchanged.

Behaviour kept: every function the old buttons called is called the same way. Order: car, then lift, then job context, then sit, then door. That is the old input priority. The context chip appears only when the old button would have appeared: `near_car()`, `near_door()`, `can_sit_toggle()` (which includes `seat_reachable`, the front-only rule), `near_lift()` and `context_code()`. The fist button stays hidden. The full map keeps the same rects and input (close top-left, zoom, pan, legend, card, routing) and is only recoloured. Exit stays a tap (the old speed check in `toggle_car`).

## Test hooks
`--hudv1` (old HUD), `--fps`, `--fly`, plus the existing ones (--nohud, --fullmap, --drive, --walk, --licence).
Shots: `tools/shot.sh out.png --at=60 [hooks]` (work copy, Mobile renderer, xvfb; about 2-3 minutes each).

## Verification done (work copy)
- `--headless --import`, then `--headless -- --trace` with no hook, `--drive`, `--walk`, `--fly`, `--fullmap`, `--licence`, `--nohud` and `--hudv1`: **SCRIPT ERROR = 0** and no ERROR lines in all of them.
- Rendered frames (Mobile renderer, 1280x720) in `/home/claude/agents/ui/shots_v2/`: 01_on_foot, 02_driving, 03_near_car, 03b_near_door, 04_full_map, 05_licence, 06_fly_mode.
  03b was taken with a temporary `--doorat=` hook. It is NOT in the patch.
