extends SceneTree
## Desktop scene with the real view and controller, running headlessly.
## Exercise record export in memory. No save files or external imports.
const Host := preload("res://tools/dupre_native/desktop/host.gd")
const Scene := preload("res://scenes/sandbox/board_sandbox.tscn")
var failures := []
var sandbox: Host


func _initialize() -> void:
	call_deferred("_run")


func check(ok: bool, message: String) -> bool:
	if not ok: failures.append(message)
	return ok


func current() -> Dictionary:
	return ChessPositionCodec.to_dictionary(sandbox.model.capture_position())


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var request: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	if GDExtensionManager.load_extension(OS.get_environment("DUPRE_WORKER_EXTENSION"))!=GDExtensionManager.LOAD_STATUS_OK:
		quit(1)
		return
	var scene := Scene.instantiate()
	scene.set_script(Host)
	sandbox = scene
	sandbox.prepare(request.build,request.rules)
	seed(44)
	root.add_child(sandbox)
	await process_frame
	sandbox._on_seed_changed(90210)
	sandbox.ai_sides = {"white":true,"black":true}
	sandbox.ai_mode = ChessCpuPlayer.ExecutionMode.MANUAL
	var opening := ChessPositionPresets.normal_start(&"classic_king",&"classic_king")
	sandbox._start_live_from_position(opening,"Classic development")
	var before := current()
	sandbox._set_mode(BoardSandbox.Mode.PLAY)
	await sandbox.think_ai()
	var white := sandbox.game.white_cpu_player
	check(white.last_thought!=null and current()==before,"manual thinking")
	await sandbox.execute_ai()
	await process_frame
	var first := current()
	check(sandbox.history.cursor==1 and first.current_turn=="black","white move")
	await sandbox.step_ai()
	await process_frame
	var second := current()
	check(sandbox.history.cursor==2 and second.current_turn=="white","black move")
	sandbox._set_mode(BoardSandbox.Mode.EDIT)
	sandbox.undo()
	check(current()==first,"undo black")
	sandbox.undo()
	check(current()==before,"undo white")
	sandbox.redo()
	sandbox.redo()
	check(current()==second,"redo")
	var result := {}
	if failures.is_empty():
		var compact = sandbox._record_from_history()
		for i in [1,2]:
			var ai: Dictionary = compact.frames[i].ai
			var info: Dictionary = ai.get("native_preview",{})
			check(not ai.has("search_profile") and info.get("player")=="worker" and info.get("depth")==5,"compact attribution")
		sandbox.active_record.set_frame_report(1,{},"First development decision")
		sandbox.active_record.set_frame_report(2,{},"Second development decision")
		var encoded := ChessGameRecordCodec.to_dictionary(sandbox._record_from_history())
		var decoded := ChessGameRecordCodec.from_dictionary(JSON.parse_string(JSON.stringify(encoded)))
		if check(decoded.record!=null,"record round trip"):
			check(decoded.record.flagged_frames()==[1,2],"frame flags")
			result["opening"] = []
			for i in [1,2]:
				var frame: Dictionary = decoded.record.frames[i]
				var info: Dictionary = frame.ai.get("native_preview",{})
				check(info.get("build")==request.build and info.get("rules")==request.rules,"record identity")
				result.opening.append({"move":frame.action,"preview":info})
		# Discard a manual plan, restart and let a human command trigger an
		# automatic Black response. The canceled plan must not label White.
		sandbox._start_live_from_position(opening,"Restart")
		sandbox._set_mode(BoardSandbox.Mode.PLAY)
		await sandbox.think_ai()
		check(white.last_thought!=null,"abandoned plan")
		sandbox._set_mode(BoardSandbox.Mode.EDIT)
		sandbox.reset()
		sandbox.ai_sides.white = false
		sandbox.ai_mode = ChessCpuPlayer.ExecutionMode.AUTO
		sandbox._start_live_from_position(opening,"Human White")
		sandbox._set_mode(BoardSandbox.Mode.PLAY)
		check(not await white.execute_thought(),"executed old plan")
		check(await sandbox.model.submit_move(sandbox.model.board[6][4],Vector2i(4,4)),"human command")
		var until := Time.get_ticks_usec()+12000000
		while sandbox.history.cursor<2 and Time.get_ticks_usec()<until: await process_frame
		if check(sandbox.history.cursor==2,"automatic response"):
			var history := sandbox.history.metadata
			check(history[1].ai.is_empty(),"attributed canceled plan to human")
			result["automatic"] = {"move":history[2].action,"preview":history[2].ai.get("native_preview",{})}
		sandbox._set_mode(BoardSandbox.Mode.EDIT)
		sandbox.ai_sides.white = true
		sandbox.ai_mode = ChessCpuPlayer.ExecutionMode.MANUAL
		for test in request.cases:
			var pos := ChessPositionCodec.from_dictionary(test.position).position as ChessPosition
			sandbox._start_live_from_position(pos,test.id)
			sandbox._set_mode(BoardSandbox.Mode.PLAY)
			await sandbox.step_ai()
			await process_frame
			if check(sandbox.history.cursor>=1,test.id+" no move"):
				var meta: Dictionary = sandbox.history.metadata[1]
				result[test.id] = {"preview":meta.ai.get("native_preview",{}),"selections":meta.selections,"move":meta.action}
			sandbox._set_mode(BoardSandbox.Mode.EDIT)
	sandbox.queue_free()
	await process_frame
	await process_frame
	for message in failures: printerr("INVALID ",message)
	if not failures.is_empty():
		quit(1)
		return
	var file := FileAccess.open(args[1],FileAccess.WRITE)
	file.store_string(JSON.stringify(result))
	file.close()
	quit(0)
