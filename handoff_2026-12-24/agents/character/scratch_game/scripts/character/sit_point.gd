class_name SitPoint
extends Marker3D
## A place a character can sit (chair, bench, sofa, hospital waiting seats ...).
## Put the marker ON THE FLOOR, centred under the front edge of the seat, with its +Z axis pointing the way the sitter faces.
## CharacterRig.sit(point) walks the character to the stand spot in front of it, turns, sits with the Rocketbox
## sit_down mocap (root motion), matches the seat height, and plays seated idles until stand() is called.

## Seat surface height above the floor (m). Chair ~0.45, bench ~0.45, sofa ~0.40-0.42, hospital waiting seat ~0.46.
@export var seat_height := 0.45
## How deep the pelvis ends up behind the marker (m): chair 0.20, sofa 0.28 (deeper cushion).
@export var seat_depth := 0.20
## Kind is informational for gameplay (e.g. "chair", "bench", "sofa", "bed"); the rig treats all the same for now.
@export var kind := "chair"
## Occupied by a character (set by CharacterRig).
var occupant: Node = null

func is_free() -> bool:
	return occupant == null or not is_instance_valid(occupant)
