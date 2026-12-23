extends SceneTree
## Repeat Auto, interrupt an active search with Off, and reset the same scene.
const Scene := preload("res://tools/dupre_preview/preview.tscn")
const Preview := preload("res://tools/dupre_preview/preview.gd")
const Mode := ChessCpuPlayer.ExecutionMode


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var dir := OS.get_cmdline_user_args()[0]
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir+"/cases.json"))
	var board: ChessPosition = ChessPositionCodec.from_dictionary(data.mortar119).position
	var box: Preview = Scene.instantiate()
	root.add_child(box)
	await process_frame
	box._toggle_ai_side("black")
	box._toggle_ai_side("white")
	box.ai_brain_options.white.item_selected.emit(3)
	var rows := []
	for i in 12:
		box._start_live_from_position(board,"Interrupt")
		box._configure_ai(Mode.AUTO)
		box._set_mode(BoardSandbox.Mode.PLAY)
		var cpu: Preview.TestCpu = box.workers.white
		var end := Time.get_ticks_usec()+3000000
		while Time.get_ticks_usec()<end and (not cpu.is_thinking or cpu.ticket==null or
				cpu.Ticket.command("state "+cpu.ticket.token)!="searching"):
			await process_frame
		if not cpu.is_thinking or cpu.Ticket.command("state "+cpu.ticket.token)!="searching":
			printerr("INVALID no active search")
			quit(1)
			return
		var began := Time.get_ticks_usec()
		box.ai_mode_buttons[Mode.DISABLED].pressed.emit()
		var off := Time.get_ticks_usec()-began
		while cpu.Ticket.command("idle")!="idle" and Time.get_ticks_usec()-began<500000:
			await process_frame
		if cpu.is_thinking or box.history.cursor!=0 or cpu.Ticket.command("idle")!="idle":
			printerr("INVALID stale action or worker still busy")
			quit(1)
			return
		box._set_mode(BoardSandbox.Mode.EDIT)
		box.reset()
		for frame in 15: await process_frame
		rows.append({"off_us":off,"nodes":get_node_count(),"memory":OS.get_static_memory_usage(),
			"orphans":Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)})
	box.queue_free()
	await process_frame
	await process_frame
	var file := FileAccess.open(dir+"/resets.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(rows))
	file.close()
	print("PREVIEW resets ",rows.size())
	quit(0)
