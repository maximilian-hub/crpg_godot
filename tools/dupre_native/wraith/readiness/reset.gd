extends SceneTree
## Human vs human in the regular sandbox. Reset during an autonomous king kill.
const Scene := preload("res://scenes/sandbox/board_sandbox.tscn")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var game: BoardSandbox = Scene.instantiate()
	root.add_child(game)
	for i in 6: await process_frame
	var data = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	game.ai_mode_buttons[ChessCpuPlayer.ExecutionMode.DISABLED].pressed.emit()
	for during_fade in [false,true]:
		if not await reset_during_death(game,data,during_fade):
			printerr("INVALID death cleanup ",during_fade)
			quit(1)
			return
	game.queue_free()
	for i in 5: await process_frame
	quit(0)


func reset_during_death(game: BoardSandbox, data: Dictionary, during_fade: bool) -> bool:
	game._start_live_from_position(ChessPositionCodec.from_dictionary(data).position,"Wraith")
	game.next_armies = {"white":&"classic_king","black":&"classic_king"}
	game.mode_button.pressed.emit()
	await game.game_controller._on_square_clicked(Vector2i(7,4))
	await game.game_controller._on_square_clicked(Vector2i(6,4))
	var end := Time.get_ticks_msec()+3000
	while game.history.cursor==0 and Time.get_ticks_msec()<end: await process_frame
	var effects := game.find_children("*","ChessKingDeathEffect",true,false)
	print("BEFORE RESET ",game.history.cursor," ",game.model.battle_result," ",effects.size())
	if game.mode_button.disabled or game.model.battle_result!="white" or effects.size()!=1: return false
	var effect := effects[0] as ChessKingDeathEffect
	if not effect.running or not effect.rift_circles.is_empty(): return false
	var signals := []
	effect.death_beat_reached.connect(func(): signals.append("beat"))
	effect.result_ready_for_display.connect(func(): signals.append("result"))
	effect.completed.connect(func(): signals.append("finished"))
	if during_fade:
		await effect.death_beat_reached
		await process_frame
	game.mode_button.pressed.emit()
	if game.reset_button.disabled: return false
	game.reset_button.pressed.emit()
	await create_timer(3.2 if during_fade else 1.2).timeout
	var left := game.find_children("*","ChessKingDeathEffect",true,false)
	print("AFTER RESET ",game.history.cursor," ",game.model.battle_over," ",left.size()," ",signals)
	var expected := ["beat","result","finished"] if during_fade else ["result","finished"]
	return left.is_empty() and not game.model.battle_over and game.history.cursor==0 and signals==expected
