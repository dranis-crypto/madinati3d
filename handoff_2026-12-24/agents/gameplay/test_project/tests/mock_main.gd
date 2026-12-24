# mock_main.gd - stands in for main.gd in bridge tests: only the fields/methods jobs_bridge.gd and jobs_hud.gd use.
extends Node3D

const HOSP_POS := Vector3(28.0, 8.45, -150.0)
const CHARS := [["res://none_a.glb", "res://lib_m.res"], ["res://none_b.glb", "res://lib_f.res"]]   # main.gd: [avatar glb, anim library]
var char_i := 0
var player: CharacterBody3D
class MockRig extends Node3D:            # stands in for CharacterRig: only is_busy() is used by the bridge
	var busy := false
	func is_busy() -> bool: return busy
var model: MockRig
var car: VehicleBody3D
var car_door: Node3D
var in_car := false
var car_state := ""
var map_full := false
var lift_menu := false
var set_model_calls: Array = []
var ui_host = null                 # set by the UI-kit test (agents/ui Host)
var licence_opened := 0
func open_licence_office() -> void:
	licence_opened += 1

func _ready() -> void:
	player = CharacterBody3D.new(); add_child(player)
	model = MockRig.new(); player.add_child(model)
	car = make_car(Vector3(0, 2.6, 0), 0.0)

func make_car(pos: Vector3, ry: float) -> VehicleBody3D:
	var vb := VehicleBody3D.new(); vb.position = pos; vb.rotation.y = ry
	var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(1.66, 0.95, 4.2); cs.shape = bx; vb.add_child(cs)
	var body := MeshInstance3D.new(); body.mesh = BoxMesh.new()
	var m := StandardMaterial3D.new(); m.resource_name = "Gimap1Mtl"; body.set_surface_override_material(0, m); vb.add_child(body)
	car_door = Node3D.new(); vb.add_child(car_door)
	add_child(vb)
	return vb

var jobs_bridge = null                  # set by tests that check the set_model() -> apply_uniform(entry) hook
func set_model(entry: Array) -> void:   # same signature as main.gd (CharacterRig)
	set_model_calls.append(entry)
	if jobs_bridge: jobs_bridge.apply_uniform(entry)

func load_model(_path: String) -> Node3D:
	return Node3D.new()

func near_car() -> bool:
	return car != null and not in_car and player.global_position.distance_to(car.global_position) < 4.5

func near_lift() -> int:
	return 0

func btn_pos(_n: String) -> Vector2:
	return Vector2(990, 390)
