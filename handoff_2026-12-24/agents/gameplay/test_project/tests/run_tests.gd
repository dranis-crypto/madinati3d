# run_tests.gd - headless unit tests for the Madinati3D jobs modules. Prints PASS/FAIL per check and a RESULT line.
# Run: ./run_tests.sh   (or: godot --headless --path test_project -s res://tests/run_tests.gd)
extends SceneTree

func _initialize() -> void:
	var r := Node.new()
	r.set_script(load("res://tests/test_runner.gd"))
	root.add_child(r)
