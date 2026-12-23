extends "res://tools/dupre_native/slime_desktop/check.gd"
## Real buttons, prompts, history and saved decisions on the staged Wraith scene.
var armed := ""
var cancelled_job
var seen := []


func _tick() -> void:
	super._tick()
	# The observer is connected before the ticket's poll. Relinquish control
	# between native completion and delivery without blocking a single frame.
	if armed.is_empty(): return
	var cpu: Preview.TestCpu = box.workers[armed]
	if not cpu.is_thinking or not cpu.ticket or cpu.ticket.token.is_empty(): return
	if cpu.Ticket.command("state "+cpu.ticket.token)!="ready": return
	var side := armed
	armed = ""
	cancelled_job = cpu.ticket
	var token: String = cancelled_job.token
	press(box.ai_side_buttons[side])
	check(cpu.Ticket.command("take "+token)=="stale","queued result still available")


func exercise() -> void:
	if not check(box.availability.is_empty(),box.availability): return
	box._set_ai_seed(90210)
	for test in JSON.parse_string(FileAccess.get_file_as_string(folder+"/options.json")).order:
		print("CONTROL ",test)
		match test:
			"search": await interrupt("wraith43",true)
			"restart": await interrupt("fork14",false)
			"queued","held": await cancel_reply(test)
			"split","raise": await reactions(test)
			"blink","fade": await reset_effect(test)
			_:
				var args: PackedStringArray = test.split(".")
				match args[0]:
					"human": await game(args[1])
					"promote": await promote(args[1])
					"pass_raise": await endgame(test)
					_: check(false,"unknown test "+test)
		if not failures.is_empty(): return
		phase = ""
		print("OK ",test)
	await wait_for(func(): return get_nodes_in_group(&"reaction_skull_anchor").is_empty() and box.find_children("*","ChessKingDeathEffect",true,false).is_empty(),"effect cleanup",20)


func capture(key: String, count: int) -> void:
	if not check(box.history.cursor==count and box.model.is_settled(),key+" unfinished"): return
	box.active_record.set_frame_report(1,{},"First decision")
	if count>1: box.active_record.set_frame_report(count,{},"Continuation")
	var data := ChessGameRecordCodec.to_dictionary(box._record_from_history())
	var copy := ChessGameRecordCodec.from_dictionary(JSON.parse_string(JSON.stringify(data)))
	if not check(copy.record!=null,key+" save "+str(copy.errors)): return
	check(copy.record.flagged_frames()==([1,count] if count>1 else [1]),key+" lost flags")
	var rows := []
	for i in range(1,count+1):
		var meta: Dictionary = box.history.metadata[i]
		var saved: Dictionary = copy.record.frames[i]
		var info: Dictionary = meta.ai.get("native_preview",{})
		check(saved.selections==JSON.parse_string(JSON.stringify(meta.selections)) and
				saved.ai.get("native_preview",{})==JSON.parse_string(JSON.stringify(info)),key+" saved attribution")
		check(meta.ai.is_empty() or (info.player=="worker" and info.release==box.identification.release and
				meta.ai.brain_id=="dupre_experimental"),key+" wrong primary")
		rows.append({"id":key+"/"+str(i),"action":meta.action,"info":info,"choices":meta.selections,
			"source":ChessPositionCodec.to_dictionary(box.history.entries[i-1]),
			"settled":ChessPositionCodec.to_dictionary(box.history.entries[i])})
	results.append({"id":key,"moves":rows})


func settled(index: int) -> bool:
	return box.history.cursor==index and box.model.is_settled()


func cancel_reply(test: String) -> void:
	var key := "wraith43" if test=="queued" else "fork14"
	var side: String = inputs[key].current_turn
	await setup(key,Mode.MANUAL,[side])
	var cpu: Preview.TestCpu = box.workers[side]
	cancelled_job = null
	if test=="queued": armed = side
	press(box.think_button)
	if test=="queued":
		if not await wait_for(func(): return cancelled_job!=null,"ready before pickup"): return
		check(cancelled_job.thought==null,"delivered after relinquish")
	else:
		if not await wait_for(func(): return cpu.last_thought!=null,"Manual Think"): return
		for i in 6: await process_frame
		if not check(settled(0) and not box.execute_button.disabled,"moved before Execute"): return
		cancelled_job = cpu.ticket
		press(box.ai_mode_buttons[Mode.DISABLED])
	for i in 8: await process_frame
	if not check(cancelled_job.cancelled and not await cpu.execute_thought() and settled(0) and
			box.pending_ai.is_empty() and cpu.last_thought==null and not cpu.is_thinking and
			box.game_controller.is_player_controlled(side),test+" stale reply"): return
	if test=="queued": press(box.ai_side_buttons[side])
	else: press(box.ai_mode_buttons[Mode.MANUAL])
	press(box.think_button)
	if not await wait_for(func(): return cpu.last_thought!=null,"fresh Think"): return
	if not check(cpu.ticket!=cancelled_job and settled(0),test+" reused ticket"): return
	press(box.execute_button)
	if await wait_for(func(): return settled(1),test+" Execute"): capture(test,1)


func game(human: String) -> void:
	var key := "human."+human
	var other := "black" if human=="white" else "white"
	box._set_mode(BoardSandbox.Mode.EDIT)
	box.next_armies = {"white":&"wraith_king","black":&"wraith_king"}
	press(box.reset_button)
	for side in Preview.SIDES:
		if box.ai_sides[side]!=(side==other): press(box.ai_side_buttons[side])
		if not box.selected[side]: select_brain(side,Preview.EXPERIMENT)
		check(box.model.get_king(side).get_position_type_id()==&"wraith_king",key+" army")
	press(box.ai_mode_buttons[Mode.AUTO])
	begin(key)
	press(box.mode_button)
	if human=="black" and not await wait_for(func(): return settled(1),key+" opening"): return
	if not check(box.game_controller.is_player_controlled(human) and box.model.current_turn==human,key+" input"): return
	var row := 6 if human=="white" else 1
	await box.game_controller._on_square_clicked(Vector2i(row,4))
	await box.game_controller._on_square_clicked(Vector2i(4 if row==6 else 3,4))
	var count := 2 if human=="white" else 3
	if not await wait_for(func(): return settled(count),key+" auto reply",16): return
	phase = ""
	check(box.model.current_turn==human and not box.game_controller.is_input_locked,key+" control")
	capture(key,count)
	await snapshot(key)
	stop_auto()


func promote(side: String) -> void:
	var key := "promote."+side
	await setup("chase."+side,Mode.AUTO,[side])
	box.model.promotion_selection_requested.connect(func(_p,_o): stop_auto(),CONNECT_ONE_SHOT)
	await choose(side,"promotion",Vector2i.ZERO,key+"_rook")
	if not failures.is_empty() or not await wait_for(func(): return settled(1),key+" accepted"): return
	phase = ""
	if not check(box.ai_mode==Mode.DISABLED and box.model.current_turn==side,key+" retained turn"): return
	var state = ClassicChessCore.import_position(box.model.capture_position()).state
	var target = state.piece_by_id(state.autonomous_entities.front().target_piece_id)
	if not check(target!=null and target.type_id==&"rook" and target.color==side,key+" lost pursuit"): return
	press(box.ai_mode_buttons[Mode.MANUAL])
	press(box.step_button)
	if not await wait_for(func(): return settled(2),key+" fresh step",16): return
	capture(key,2)


func reactions(test: String) -> void:
	await setup("impact.sorted",Mode.AUTO,Preview.SIDES)
	var skip := 1 if test=="split" else 2
	var pause := func(_caller,_kind,_options):
		if box.ai_mode==Mode.AUTO and box.pending_selections.size()==skip: stop_auto()
	box.model.reaction_selection_requested.connect(pause)
	if not await wait_for(func(): return box.ai_mode==Mode.DISABLED,test+" takeover"): return
	box.model.reaction_selection_requested.disconnect(pause)
	if not check(box.pending_selections.size()==skip,test+" wrong handover point"): return
	if skip==1: await choose("white","split",Vector2i(6,5),test+"_second")
	if failures.is_empty(): await choose("black","raise_dead",Vector2i(6,6),test+"_first_raise")
	if failures.is_empty(): await choose("black","raise_dead",Vector2i(4,5),test+"_last_raise")
	if not failures.is_empty() or not await wait_for(func(): return settled(1),test+" settle"): return
	phase = ""
	capture(test,1)


func remember(action: Dictionary) -> void:
	var job = box.workers[action.color].ticket
	check(job!=null and job.calls==1 and not seen.has(job),"reused retained decision")
	seen.append(job)


func endgame(key: String) -> void:
	var side: String = inputs[key].current_turn
	await setup(key,Mode.AUTO,[side])
	seen.clear()
	box.model.primary_action_committed.connect(remember)
	begin(key)
	if not await wait_for(func(): return settled(5) and box.model.battle_over,key+" auto",45): return
	phase = ""
	box.model.primary_action_committed.disconnect(remember)
	check(box.model.battle_result==side and seen.size()==5,key+" auto outcome")
	capture(key,5)
	seen.clear()
	await snapshot(key)


func reset_effect(test: String) -> void:
	await setup("ambush.white",Mode.MANUAL,["white"])
	press(box.step_button)
	if not await wait_for(func(): return settled(1),test+" win"): return
	var effects := box.find_children("*","ChessKingDeathEffect",true,false)
	if not check(effects.size()==1 and box.model.battle_result=="white",test+" death"): return
	var effect := effects.front() as ChessKingDeathEffect
	if not check(effect.running and effect.rift_circles.is_empty(),test+" blink missed"): return
	if test=="fade":
		await effect.death_beat_reached
		await process_frame
		check(not effect.rift_circles.is_empty() and not effect.result_ready,"fade missed")
	capture(test,1)
	press(box.mode_button)
	press(box.reset_button)
	if not await wait_for(func(): return box.find_children("*","ChessKingDeathEffect",true,false).is_empty(),test+" stale death",6): return
	for i in 8: await process_frame
	if not check(settled(0) and not box.model.battle_over and box.last_move.is_empty() and
			box.pending_ai.is_empty() and box.pending_action.is_empty() and box.choice_side.is_empty() and
			not box.game_controller.is_input_locked and not box._any_cpu_thinking(),test+" stale game"): return
	await snapshot(test)
