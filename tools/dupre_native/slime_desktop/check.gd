extends "res://tools/dupre_preview/check.gd"


var label := ""
var began_us := 0
var outer_us := 0


func press(button: BaseButton) -> void:
	if check(button.is_visible_in_tree() and not button.disabled,"locked control "+button.name):
		button.pressed.emit()


func setup(key: String, mode: int, sides: Array) -> void:
	await load_board(key)
	for side in Preview.SIDES:
		if box.ai_sides[side] != sides.has(side): press(box.ai_side_buttons[side])
		if not box.selected[side]: select_brain(side,Preview.EXPERIMENT)
	press(box.ai_mode_buttons[mode])
	press(box.mode_button)
	check(box.ai_mode==mode and box.mode==BoardSandbox.Mode.PLAY,key+" could not start")
	print("TEST ",key," ",box.status.text)


func clock_start(active: bool) -> void:
	if active:
		began_us = Time.get_ticks_usec()
		outer_us = 0


func thought_ready(thought) -> void:
	if thought != null:
		outer_us = Time.get_ticks_usec() - began_us
		check(outer_us > 0 and outer_us <= 7000000, label+" outer clock "+str(outer_us))


func record(key: String, player := "worker") -> void:
	var frame: Dictionary = box.history.metadata[1]
	if player == "human":
		check(frame.ai.is_empty(),key+" attributed human move")
		results.append({"action":frame.action,"selections":frame.selections})
	else:
		verify(1,inputs[key].current_turn,player)
		if player != "regular":
			check(outer_us > 0,key+" missing clock")
			results.back().outer_us = outer_us
	results.back().id = label
	box.active_record.set_frame_report(1,{},"Prompt check")
	var data := ChessGameRecordCodec.to_dictionary(box._record_from_history())
	var copy := ChessGameRecordCodec.from_dictionary(JSON.parse_string(JSON.stringify(data)))
	if not check(copy.record != null,key+" record "+str(copy.errors)): return
	var saved: Dictionary = copy.record.frames[1]
	check(copy.record.flagged_frames()==[1] and saved.selections==JSON.parse_string(JSON.stringify(frame.selections)),
		key+" choices lost after save")
	if player != "human":
		check(saved.ai.native_preview.build==box.identification.build,key+" build lost after save")


func baseline() -> void:
	await setup("hostile.black",Mode.MANUAL,Preview.SIDES)
	if not failures.is_empty(): return
	await box.step_ai()
	for i in 25: await process_frame
	var model := box.model
	check(model.has_pending_reaction() and model.pending_reaction.action_type=="split" and
		model.pending_reaction.calling_piece.color=="black" and box.history.cursor==0 and
		not box.game_controller.non_move_selection_mode and box.pending_selections.is_empty(),"expected stuck Split")
	check(box.step_button.disabled and box.ai_mode_buttons[Mode.DISABLED].disabled,"expected locked controls")
	results.append({"stalled":"hostile.black","locked":true,"action":box.pending_action})
	await snapshot("stalled")


func step(key: String, player := "worker") -> void:
	label = "step."+key
	await setup(key,Mode.MANUAL,Preview.SIDES)
	if not failures.is_empty(): return
	if player=="regular":
		check(box.game.black_cpu_player==box.regular.black and box.summary.text.contains("regular"),"Wraith route")
		box.game.black_cpu_player.brain.think_budget_msec = 300
		await snapshot("unsupported")
	begin(label)
	press(box.step_button)
	if not await wait_for(func(): return box.history.cursor==1 and box.model.is_settled(),label+" settle",13): return
	phase = ""
	record(key,player)
	if player=="emergency":
		check(box.fallback and box.summary.text.contains("Emergency move"),"unlabeled fallback")
		await snapshot("emergency")


func exercise() -> void:
	if not check(box.availability.is_empty(),box.availability): return
	if "baseline" in OS.get_cmdline_user_args():
		await baseline()
		return
	for cpu in box.workers.values():
		cpu.thinking_changed.connect(clock_start)
		cpu.thought_changed.connect(thought_ready)
	await interrupt("slime27",true)
	if not failures.is_empty(): return
	await interrupt("mortar119",false)
	if not failures.is_empty(): return
	for key in ["slime27","grant27","mortar119"]:
		await timed(key)
		if not failures.is_empty(): return
	for test in ["one","raise","turn","second","promotion","reply"]:
		await takeover(test)
		if not failures.is_empty(): return
	for key in ["hostile.black","hostile.white","dual.white","dual.black","impact.white","impact.black"]:
		await step(key)
		if not failures.is_empty(): return
	await step("mixed_first.white","emergency")
	if not failures.is_empty(): return
	await step("wraith42","regular")
	begin("idle")
	for i in 65: await process_frame
	phase = ""


func stop_auto() -> void:
	check(box.ai_mode==Mode.AUTO and box.ai_mode_buttons[Mode.MANUAL].disabled,"unexpected Auto controls")
	press(box.ai_mode_buttons[Mode.DISABLED])
	check(box.ai_mode==Mode.DISABLED,"Off did not stop Auto")


func choose(side: String, kind: String, square: Vector2i, name_text: String) -> void:
	var promotion := kind=="promotion"
	var ready := func(): return not box.model.pending_promotion.is_empty() if promotion else box.model.has_pending_reaction()
	if not await wait_for(ready,name_text+" prompt"): return
	var before := box.pending_selections.size()
	for i in 5: await process_frame
	await snapshot(name_text)
	var control := box.game_controller
	if not check(ready.call() and box.history.cursor==0 and box.pending_selections.size()==before and
			control.is_player_controlled(side),name_text+" stale answer"): return
	check(box.summary.is_visible_in_tree() and box.summary.text==side.capitalize()+" · "+kind.capitalize(),
		name_text+" missing status "+box.summary.text)
	begin("handoff")
	if promotion:
		var panel := box.game._promotion_panel
		if not check(box.model.pending_promotion.pawn.color==side and is_instance_valid(panel),
				name_text+" missing promotion"): return
		var rook: Button = panel.get_child(0).get_child(1)
		check(rook.text=="Rook","wrong promotion button")
		press(rook)
	else:
		var prompt := box.model.pending_reaction
		var board: ChessBoardView = box.get_node("ChessGame/CanvasLayer/ChessBoard")
		if not check(prompt.action_type==kind and prompt.calling_piece.color==side and
				control.non_move_selection_mode and control.active_piece==prompt.calling_piece and
				control.legal_moves==prompt.targets and square in control.legal_moves and
				board._base_highlight_squares==prompt.targets,name_text+" targets "+str(prompt)): return
		board.square_selected.emit(square)
	if not failures.is_empty(): return
	check(box.pending_selections.size()>before or box.history.cursor==1,name_text+" answer ignored")


func continue_play() -> void:
	var model := box.model
	if box.ai_mode!=Mode.DISABLED: press(box.ai_mode_buttons[Mode.DISABLED])
	if not check(not model.battle_over and not box.game_controller.is_input_locked and
			not box.game_controller.non_move_selection_mode,label+" controller still locked"): return
	for move in model.get_legal_primary_actions(model.current_turn):
		if move.kind!=ChessPrimaryAction.Kind.MOVE or move.path.size()!=1 or \
				model.board[move.target.x][move.target.y]!=null or move.target.x in [0,7]: continue
		var source := move.piece.coordinate
		await box.game_controller._on_square_clicked(source)
		await box.game_controller._on_square_clicked(move.target)
		if not await wait_for(func(): return box.history.cursor==2 and model.is_settled(),label+" continuation"): return
		var frame: Dictionary = box.history.metadata[2]
		check(frame.ai.is_empty() and frame.action.from==[source.x,source.y] and
			frame.action.target==[move.target.x,move.target.y],label+" wrong continuation")
		results.back().continued = frame.action
		return
	check(false,label+" no human move")


func takeover(test: String) -> void:
	var key := "hostile.white"
	var sides := Preview.SIDES.duplicate()
	var manual := test=="reply"
	if test=="promotion": key = "hostile.black"
	if test=="raise": key = "dual.white"
	if test=="turn": key = "impact.white"
	if manual: sides = ["white"]
	if test=="one": sides = ["black"]
	label = test+"."+key
	await setup(key,Mode.MANUAL if manual else Mode.AUTO,sides)
	if not failures.is_empty(): return
	var model := box.model
	begin("handoff")
	if test=="promotion":
		model.promotion_selection_requested.connect(func(_pawn,_options): stop_auto(),CONNECT_ONE_SHOT)
	if test in ["raise","turn"]:
		model.reaction_selection_requested.connect(func(_c,_k,_t): stop_auto(),CONNECT_ONE_SHOT)
	if test=="second":
		# Use a real frame between the two placements, outside either callback.
		if not await wait_for(func(): return box.pending_selections.size()>0,label+" first Split"): return
		check(box.pending_selections.size()==1 and not model.has_pending_reaction(),"missed interval between Split placements")
		stop_auto()
	if manual:
		# Human rook, experimental Slime reply, human promotion.
		await box.game_controller._on_square_clicked(Vector2i(6,7))
		await box.game_controller._on_square_clicked(Vector2i(6,4))
	if test=="one":
		model.settled_action_completed.connect(stop_auto,CONNECT_ONE_SHOT)
		await choose("white","split",Vector2i(5,5),"first")
	if test in ["second","one"] and failures.is_empty():
		await choose("white","split",Vector2i(6,5),test+"_second")
		if failures.is_empty(): await choose("white","engulf_release",Vector2i(7,4),test+"_release")
	if not failures.is_empty(): return
	if test in ["second","promotion","reply"]:
		await choose("white" if test=="promotion" else "black","promotion",Vector2i.ZERO,test+"_rook")
	if test=="raise":
		await choose("black","raise_dead",Vector2i(0,2),"raise_first")
		if failures.is_empty(): await choose("white","raise_dead",Vector2i(1,3),"raise_next")
	if test=="turn":
		await choose("white","split",Vector2i(5,4),"turn_first")
		if not await wait_for(func(): return model.has_pending_reaction(),"second turn-entry Split"): return
		var state := model.copy_pending_choice_state()
		check(state!=null and state.current_turn=="black","turn-entry Split")
		if failures.is_empty(): await choose("white","split",Vector2i(5,5),"turn_second")
	if not failures.is_empty(): return
	if not await wait_for(func(): return box.history.cursor==1 and model.is_settled(),label+" settle"): return
	phase = ""
	record(key,"human" if manual else "worker")
	if failures.is_empty(): await continue_play()


func interrupt(key: String, side_change: bool) -> void:
	label = ("side." if side_change else "reset.")+key
	var side: String = inputs[key].current_turn
	await setup(key,Mode.AUTO,[side])
	var cpu: Preview.TestCpu = box.workers[side]
	var busy := func(): return cpu.is_thinking and cpu.ticket!=null and not cpu.ticket.token.is_empty() and \
		cpu.Ticket.command("state "+cpu.ticket.token)=="searching"
	if not await wait_for(busy,label+" active search",3): return
	var request := cpu.ticket
	var start := Time.get_ticks_usec()
	if side_change: press(box.ai_side_buttons[side])
	else: stop_auto()
	var elapsed := Time.get_ticks_usec()-start
	if not await wait_for(func(): return cpu.Ticket.command("idle")=="idle",label+" busy",2): return
	var idle := Time.get_ticks_usec()-start
	check(request.cancelled and box.game_controller.is_player_controlled(side) and not cpu.is_thinking and
		cpu.last_thought==null and box.history.cursor==0 and box.pending_ai.is_empty(),label+" stale thought")
	if side_change:
		stop_auto()
	else:
		press(box.mode_button)
		press(box.reset_button)
		check(box.mode==BoardSandbox.Mode.EDIT and box.model.current_turn=="white" and
			box.model.get_king("white").get_position_type_id()==&"classic_king",label+" reset")
	for i in 15: await process_frame
	check(box.history.cursor==0 and box.pending_action.is_empty() and not box._any_cpu_thinking() and
		box.model.is_settled(),label+" stale action")
	results.append({"id":label,"handler_us":elapsed,"idle_us":idle})


func timed(key: String) -> void:
	label = "timed."+key
	var side: String = inputs[key].current_turn
	await setup(key,Mode.MANUAL,[side])
	var cpu: Preview.TestCpu = box.workers[side]
	begin(key)
	var start := Time.get_ticks_usec()
	press(box.think_button)
	if not await wait_for(func(): return cpu.last_thought!=null,label+" thought"): return
	var elapsed := Time.get_ticks_usec()-start
	phase = ""
	check(box.history.cursor==0 and not cpu.is_thinking and elapsed<=7000000,label+" late or early execution")
	begin(label)
	press(box.execute_button)
	if not await wait_for(func(): return box.history.cursor==1 and box.model.is_settled(),label+" execution"): return
	phase = ""
	record(key)
	results.back().think_us = elapsed
	await snapshot(key)
