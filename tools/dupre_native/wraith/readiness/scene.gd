extends "res://tools/dupre_preview/check.gd"
## Drive both preview menus in Manual mode. Inspect the resulting history,
## the committed primary and the actual controller separately.
var options := {}


func exercise() -> void:
	if not check(box.availability.is_empty(),box.availability): return
	options = JSON.parse_string(FileAccess.get_file_as_string(folder+"/options.json"))
	for name in options.order:
		if name.begins_with("start/"):
			await fresh(name)
		else:
			await load_board(name)
		for side in Preview.SIDES:
			if not box.ai_sides[side]: box.ai_side_buttons[side].pressed.emit()
			if not box.selected[side]: select_brain(side,Preview.EXPERIMENT)
		box.ai_mode_buttons[Mode.MANUAL].pressed.emit()
		box._set_ai_seed(90210)
		box.mode_button.pressed.emit()
		if not check(box.ai_mode==Mode.MANUAL and box.mode==BoardSandbox.Mode.PLAY,name+" setup"): return
		for i in int(options.turns.get(name,1)):
			await observe(name,i)
			if not failures.is_empty(): return
	# A Raise Dead skull can still be fading after the move settles.
	# Wait outside the measured intervals before closing the test scene.
	await wait_for(effects_done,"final effects",25)


func effects_done() -> bool:
	return get_nodes_in_group(&"reaction_skull_anchor").is_empty() and \
			box.find_children("*","ChessKingDeathEffect",true,false).is_empty()


func fresh(key: String) -> void:
	box._set_mode(BoardSandbox.Mode.EDIT)
	var kings := key.split("/")
	var count := 0
	for menu: OptionButton in box.find_children("*","OptionButton",true,false):
		if not menu.is_visible_in_tree() or menu.disabled or not menu.item_count or menu.get_item_text(0)!="Random king":
			continue
		for i in menu.item_count:
			if menu.get_item_metadata(i)==StringName(kings[count+1]+"_king"):
				menu.select(i)
				menu.item_selected.emit(i)
				count += 1
				break
	if not check(count==2 and not box.reset_button.disabled,key+" selectors"): return
	box.reset_button.pressed.emit()
	await process_frame
	for i in 2:
		check(box.model.get_king(Preview.SIDES[i]).get_position_type_id()==StringName(kings[i+1]+"_king"),
				key+" reset")


func observe(key: String, index: int) -> void:
	var name := key+"/"+str(index)
	var board := box.model
	var side := board.current_turn
	var cpu := box.game.white_cpu_player if side=="white" else box.game.black_cpu_player
	var native: bool = cpu==box.workers[side]
	if not check(box.selected[side] and cpu.is_enabled and cpu.brain is DupreAiBrain,name+" routing"): return
	var brain := cpu.brain as DupreAiBrain
	var fault: String = options.faults.get(key,"")
	if native:
		if not check(brain.think_budget_msec==7000 and brain.max_reply_leaves == -1 and
				brain.max_book_moves==0,name+" search limits"): return
		if fault=="expire": brain.think_budget_msec = 0
		if fault=="zero": brain.max_reply_leaves = 0
		if fault=="bounded": brain.max_reply_leaves = 840
	var before := ChessPositionCodec.to_dictionary(board.capture_position())
	var stamps := []
	var primaries := []
	var capture := func(action):
		stamps.append(Time.get_ticks_usec())
		primaries.append(action)
	board.primary_action_committed.connect(capture)
	var start := Time.get_ticks_usec()
	if fault=="late":
		# Let the real worker finish, but expire the ticket before the next poll.
		box.step_ai()
		var ticket = box.workers[side].ticket
		var token: String = ticket.token
		var state := "state "+token
		while Preview.PreviewCpu.Ticket.command(state)!="ready" and Time.get_ticks_usec()-start<2000000:
			OS.delay_usec(100)
		if not check(Preview.PreviewCpu.Ticket.command(state)=="ready",key+" missing reply"): return
		ticket.deadline = Time.get_ticks_usec()
	else:
		await box.step_ai()
	if not await wait_for(func(): return box.history.cursor==index+1 and board.is_settled(),name+" settle",4): return
	board.primary_action_committed.disconnect(capture)
	var frame: Dictionary = box.history.metadata[index+1]
	if not check(primaries==[frame.action] and frame.ai.has("native_preview"),name+" commit or attribution"): return
	var info: Dictionary = frame.ai.native_preview
	var after := ChessPositionCodec.to_dictionary(board.capture_position())
	var row := {"id":key,"index":index,"position":before,"settled":after,"info":info,
		"action":frame.action,"choices":frame.selections,"native":native,"text":box.last_move,
		"brain":frame.ai.brain_id,"ms":brain.think_budget_msec,"work":brain.max_reply_leaves,
		"commit_us":stamps[0]-start,"fallback":box.fallback}
	if native:
		var job = box.workers[side].ticket
		if not check(job!=null and job.actual==info.player and job.reason==info.fallback and
				job.token.is_empty() and job.thought!=null,name+" ticket mismatch"): return
		row.merge({"public":job.position,"forecast":job.forecast,"calls":job.calls,"selected":job.selected})
	# Check the unflagged frame with the same codec used by sandbox saves.
	var data := ChessGameRecordCodec.to_dictionary(box._record_from_history())
	var copy := ChessGameRecordCodec.from_dictionary(JSON.parse_string(JSON.stringify(data)))
	if not check(copy.record!=null,name+" round trip "+str(copy.errors)): return
	var saved: Dictionary = copy.record.frames[index+1]
	if not check(saved.ai.native_preview==JSON.parse_string(JSON.stringify(info)) and
			saved.selections==JSON.parse_string(JSON.stringify(frame.selections)),name+" lost player or choices"): return
	results.append(row)
	print("OBSERVED ",name," ",info.player," ",info.fallback," ",info.depth," ",row.commit_us)
