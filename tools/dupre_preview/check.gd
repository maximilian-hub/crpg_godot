extends SceneTree
## Development-only scene exercise. Inputs contain public positions only.
const Preview := preload("res://tools/dupre_preview/preview.gd")
const Scene := preload("res://tools/dupre_preview/preview.tscn")
const Mode := ChessCpuPlayer.ExecutionMode
var box: Preview
var failures := []
var folder: String
var inputs: Dictionary
var phase := ""
var previous := 0
var metrics := {}
var results := []
var rendered := false


func _initialize() -> void:
	call_deferred("_run")


func check(ok: bool, reason: String) -> bool:
	if not ok:
		failures.append(reason)
		printerr("INVALID ",reason)
	return ok


func _tick() -> void:
	var now := Time.get_ticks_usec()
	if previous>0 and not phase.is_empty(): metrics[phase].append(now-previous)
	previous = now


func begin(label: String) -> void:
	phase = label
	if not metrics.has(label): metrics[label] = []
	previous = Time.get_ticks_usec()


func snapshot(label: String) -> void:
	phase = ""
	await process_frame
	if rendered:
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		check(img.save_png(folder+"/"+label+".png")==OK,"screenshot")
		var area := Rect2i(img.get_width()-300,0,300,140)
		check(img.get_region(area).save_png(folder+"/"+label+"_status.png")==OK,"status")


func select_brain(side: String, option_id: int) -> void:
	var menu: OptionButton = box.ai_brain_options[side]
	var index := menu.get_item_index(option_id)
	menu.select(index)
	menu.item_selected.emit(index)
	check(menu.get_selected_id()==option_id,side+" brain menu")


func wait_for(test: Callable, label: String, seconds := 10) -> bool:
	var end := Time.get_ticks_usec()+seconds*1000000
	while Time.get_ticks_usec()<end and not test.call(): await process_frame
	return check(test.call(),label)


func load_board(id: String) -> void:
	box._set_mode(BoardSandbox.Mode.EDIT)
	var position: ChessPosition = ChessPositionCodec.from_dictionary(inputs[id]).position
	box._start_live_from_position(position,id)
	await process_frame


func verify(index: int, side: String, player := "worker") -> void:
	if not check(box.history.cursor>=index,"missing decision "+side): return
	var meta: Dictionary = box.history.metadata[index]
	var info: Dictionary = meta.ai.get("native_preview",{})
	check(meta.action.color==side and info.get("player")==player,"wrong controller "+str(meta.action)+" "+str(info))
	if player=="worker":
		check(info.get("depth")==5 and info.get("elapsed_us",9999999)<7000000 and info.get("fallback")=="",
			"unfinished search "+str(info))
	results.append({"action":meta.action,"decision":info,"selections":meta.selections})


func human_game() -> void:
	box._set_mode(BoardSandbox.Mode.PLAY)
	begin("human and automatic")
	await box.game_controller._on_square_clicked(Vector2i(6,4))
	await box.game_controller._on_square_clicked(Vector2i(4,4))
	if not await wait_for(func(): return box.history.cursor==2,"reply to e4",15): return
	check(box.history.metadata[1].ai.is_empty(),"attributed human move")
	verify(2,"black")
	await snapshot("reply")
	box._set_mode(BoardSandbox.Mode.EDIT)
	box.undo()
	check(box.history.cursor==1 and box.model.current_turn=="black","undo")
	box.redo()
	check(box.history.cursor==2 and box.model.current_turn=="white","redo")
	box.reset()
	check(box.history.cursor==0 and box.model.current_turn=="white","restart")


func handover(promotion: bool) -> void:
	var key := "knight_white" if promotion else "grant_white"
	await load_board(key)
	var model := box.model
	var release := func(): box.ai_mode_buttons[Mode.DISABLED].pressed.emit()
	if promotion:
		model.promotion_selection_requested.connect(func(_p,_o): release.call(),CONNECT_ONE_SHOT)
	else:
		model.movement_type_selection_requested.connect(func(_k,_p,_o): release.call(),CONNECT_ONE_SHOT)
	box._configure_ai(Mode.AUTO)
	box._set_mode(BoardSandbox.Mode.PLAY)
	if not await wait_for(func(): return box.ai_mode==Mode.DISABLED,key+" prompt"): return
	await process_frame
	await process_frame
	var panel := box.game._promotion_panel if promotion else box.game._movement_grant_panel
	if not check(is_instance_valid(panel) and box.history.cursor==0 and box.pending_selections.is_empty(),
			key+" missing human handover"): return
	var button: Button = panel.get_child(0).get_child(1 if promotion else 2)
	button.pressed.emit()
	if not await wait_for(func(): return box.history.cursor>0 and model.is_settled(),key+" did not settle"): return
	verify(1,"white")
	check(box.history.metadata[1].selections[0].option==("rook" if promotion else "bishop"),key+" stale answer")
	check(box.history.metadata[1].ai.native_preview.get("choice_owner")=="human","handover attribution")


func win(key: String) -> void:
	await load_board(key)
	var side := box.model.current_turn
	box._configure_ai(Mode.AUTO)
	begin(key)
	box._set_mode(BoardSandbox.Mode.PLAY)
	if not await wait_for(func(): return box.model.battle_over and box.model.is_settled(),key+" retained win",15): return
	check(box.model.battle_result==side,key+" winner")
	verify(1,side)
	var final: Dictionary = box.history.metadata[box.history.cursor]
	check(final.action.color==side and final.ai.native_preview.player=="worker" and
			final.ai.native_preview.depth==1 and final.ai.native_preview.work>0,key+" missing fresh win")
	results.append({"action":final.action,"decision":final.ai.native_preview,"winner":side})
	phase = ""


func exercise() -> void:
	await snapshot("opening")
	check(box.availability.is_empty(),"worker unavailable "+box.availability)
	for side in ["white","black"]:
		check(box.model.get_king(side).get_position_type_id()==&"classic_king","wrong opening")
	check(box.game.black_cpu_player==box.workers.black and box.game.white_cpu_player==box.regular.white,"initial CPUs")
	check(box.ai_brain_options.black.get_selected_id()==Preview.EXPERIMENT,"opening menu")
	if not failures.is_empty(): return
	await human_game()
	if not failures.is_empty(): return
	select_brain("black",ChessCpuPlayer.BrainKind.DUPRE)
	check(box.game.black_cpu_player==box.regular.black and box.game.black_cpu_player.brain is DupreAiBrain,
		"regular Dupré unavailable")
	box._toggle_ai_side("black")
	box._toggle_ai_side("white")
	select_brain("white",Preview.EXPERIMENT)
	box._configure_ai(Mode.MANUAL)
	box._set_mode(BoardSandbox.Mode.PLAY)
	begin("white")
	await box.think_ai()
	check(box.history.cursor==0 and box.game.white_cpu_player.last_thought!=null,"Think")
	await box.execute_ai()
	verify(1,"white")
	if not failures.is_empty(): return
	box._set_mode(BoardSandbox.Mode.EDIT)
	box.reset()
	select_brain("black",Preview.EXPERIMENT)
	box._toggle_ai_side("black")
	box._set_mode(BoardSandbox.Mode.PLAY)
	begin("mirror")
	for i in 4:
		await box.step_ai()
		verify(i+1,"white" if i%2==0 else "black")
		if not failures.is_empty(): return
	box.active_record.set_frame_report(1,{},"Development A")
	box.active_record.set_frame_report(4,{},"Development B")
	var record := ChessGameRecordCodec.to_dictionary(box._record_from_history())
	var copy := ChessGameRecordCodec.from_dictionary(JSON.parse_string(JSON.stringify(record)))
	check(copy.record!=null and copy.record.flagged_frames()==[1,4] and
		copy.record.frames[3].ai.native_preview.build==box.identification.build,"record retention")
	phase = ""
	await load_board("slime27")
	box._set_mode(BoardSandbox.Mode.PLAY)
	check(box.game.black_cpu_player==box.regular.black and box.fallback==false and
		box.summary.text.contains("regular"),"unsupported roster")
	await snapshot("unsupported")
	# Keep the regular fallback inexpensive for this routing check.
	box.game.black_cpu_player.brain.think_budget_msec = 300
	await box.step_ai()
	verify(1,"black","regular")
	await load_board("mortar119")
	box._set_mode(BoardSandbox.Mode.PLAY)
	begin("mortar")
	await box.think_ai()
	var thought: ChessAiThought = box.game.white_cpu_player.last_thought
	check(thought!=null and thought.search_profile.native_preview.depth==5,"mortar incomplete")
	if thought!=null: results.append({"mortar":thought.search_profile.native_preview})
	phase = ""
	box._configure_ai(Mode.DISABLED)
	check(not await box.game.white_cpu_player.execute_thought(),"disabled CPU played")
	await load_board("edge")
	box._configure_ai(Mode.MANUAL)
	box._set_mode(BoardSandbox.Mode.PLAY)
	await box.step_ai()
	verify(1,"white","emergency")
	check(box.summary.text.contains("Emergency move") and box.fallback,"hidden emergency")
	await snapshot("emergency")
	for key in ["knight_black","grant_white"]:
		await win(key)
		if not failures.is_empty(): return
	await handover(true)
	if failures.is_empty(): await handover(false)
	if not failures.is_empty(): return
	await load_board("mortar119")
	box._configure_ai(Mode.AUTO)
	box._set_mode(BoardSandbox.Mode.PLAY)
	if not await wait_for(func(): return box.game.white_cpu_player.is_thinking,"automatic turn"): return
	box.ai_mode_buttons[Mode.DISABLED].pressed.emit()
	await process_frame
	check(box.history.cursor==0 and not box._any_cpu_thinking(),"Off did not cancel")
	begin("idle")
	for i in 20: await process_frame
	phase = ""
	box._configure_ai(Mode.AUTO)
	await wait_for(func(): return box.game.white_cpu_player.is_thinking,"restart before exit")


func _run() -> void:
	folder = OS.get_cmdline_user_args()[0]
	rendered = DisplayServer.get_name()!="headless"
	inputs = JSON.parse_string(FileAccess.get_file_as_string(folder+"/cases.json"))
	box = Scene.instantiate()
	root.add_child(box)
	process_frame.connect(_tick)
	for i in 8: await process_frame
	print("PREVIEW ",box.availability," ",box.status.text," ",box.summary.text)
	var missing := "missing" in OS.get_cmdline_user_args()
	if missing:
		check(not box.availability.is_empty() and not box.selected.black and
				box.ai_brain_options.black.is_item_disabled(3) and box.game.black_cpu_player==box.regular.black,
				"missing library silently enabled")
	else:
		await exercise()
	process_frame.disconnect(_tick)
	box.queue_free()
	for i in 4: await process_frame
	check(Preview.PreviewCpu.Ticket.command("idle")==("missing" if missing else "idle"),"worker busy after exit")
	var report := {"rendered":rendered,"frames":metrics,"results":results,"errors":failures,
		"resolution":[root.size.x,root.size.y]}
	var file := FileAccess.open(folder+"/results.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(report))
	file.close()
	print("PREVIEW DONE ",results.size()," decisions, ",failures.size()," failures")
	quit(0 if failures.is_empty() else 1)
