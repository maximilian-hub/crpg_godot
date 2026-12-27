extends SceneTree
## Only disposable copies use these paths. Both Lab choices should disable,
## with an ordinary controller and an editable board still available.

func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var path := OS.get_cmdline_user_args()[0]
	var inputs: Array = JSON.parse_string(FileAccess.get_file_as_string(path+"/invalid.json"))
	var results := []
	for job in inputs:
		var scene = load(job.scene)
		if not scene:
			quit(1)
			return
		var box = scene.instantiate()
		root.add_child(box)
		for i in 4: await process_frame
		var disabled := true
		for side in ["white","black"]:
			var menu: OptionButton = box.ai_brain_options[side]
			disabled = disabled and not box.selected[side] and menu.is_item_disabled(menu.get_item_index(3)) and menu.is_item_disabled(menu.get_item_index(4))
		var regular: bool = box.game.white_cpu_player==box.regular.white and box.game.black_cpu_player==box.regular.black
		var result := {"id":job.id,"warning":box.availability,"disabled":disabled,"regular":regular,
				"loaded":ClassDB.class_exists(&"DupreWorkerProbe"),"ready":box.model.is_settled()}
		box.queue_free()
		for i in 4: await process_frame
		results.append(result)
	var file := FileAccess.open(path+"/out.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(results))
	file.close()
	quit(0)
