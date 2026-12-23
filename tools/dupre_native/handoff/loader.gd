extends SceneTree
## Run in a fresh process with a disposable copy of the preview and cache.
const Scene := preload("res://tools/dupre_preview/preview.tscn")
const Preview := preload("res://tools/dupre_preview/preview.gd")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var box: Preview = Scene.instantiate()
	root.add_child(box)
	for i in 8: await process_frame
	var loaded := ClassDB.class_exists(&"DupreWorkerProbe")
	var record := {"message":box.availability,"selected":box.selected.black,"loaded":loaded,
		"disabled":box.ai_brain_options.black.is_item_disabled(3),
		"regular":box.game.black_cpu_player==box.regular.black,
		"worker":box.game.black_cpu_player==box.workers.black}
	var file := FileAccess.open(args[0],FileAccess.WRITE)
	file.store_string(JSON.stringify(record))
	file.close()
	box.queue_free()
	for i in 4: await process_frame
	quit(0)
