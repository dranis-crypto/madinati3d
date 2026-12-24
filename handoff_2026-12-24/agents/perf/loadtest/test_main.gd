extends SceneTree
func _initialize() -> void:
	var C = load("res://content_loader.gd").new(); C.name = "Content"; root.add_child(C)
	C.manifest_url = "http://127.0.0.1:8765/manifest.json"
	await process_frame
	await C.mount_installed()
	print("mounted at boot: ", C.mounted)
	C.progress.connect(func(n, d, t): print("progress ", n, " ", d, "/", t))
	C.failed.connect(func(n, m): print("FAILED ", n, " ", m))
	var todo = await C.check_updates()
	print("todo: ", todo.size())
	var ok = await C.download(["hospital"])
	print("download ok=", ok, " mounted=", C.mounted)
	print("res text: ", FileAccess.get_file_as_string("res://hello_pack.txt"))
	quit()
