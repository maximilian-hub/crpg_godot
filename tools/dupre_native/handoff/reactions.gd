extends "res://tools/dupre_native/slime/handover.gd"
## Exercise the real reaction signal, including cancellation between Split picks.
const Guarded := preload("res://tools/dupre_native/handoff/cpu.gd")
const Mode := ChessCpuPlayer.ExecutionMode
const Brain := ChessCpuPlayer.BrainKind


func probe(item: Dictionary) -> Dictionary:
	label = item.id
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	model.forced_pass_delay_seconds = 0
	root.add_child(model)
	if not check(model.load_position(ChessPositionCodec.from_dictionary(item.position).position),"import"): return {}
	var cpu: ChessCpuPlayer = Candidate.new() if item.old else Guarded.new()
	cpu.model = model
	root.add_child(cpu)
	cpu.set_brain(Brain.DUPRE)
	# The old controller can submit using LeMay's random policy after a swap.
	cpu.set_random_seed(90210)
	cpu.configure_mode(Mode.AUTO,item.owner)
	var prompts := []
	var choices := []
	model.authoritative_selection_committed.connect(func(kind,option):
		check(kind==StringName(item.kind),"wrong committed kind")
		choices.append([option.x,option.y]))
	var on_prompt := func(piece,kind,_options):
		check(piece.color==item.owner and kind==item.kind,"owner or prompt")
		prompts.append(kind)
		if prompts.size()!=item["when"]: return
		match item.fault:
			"cancel": cpu.cancel_pending_schedule()
			"manual": cpu.configure_mode(Mode.MANUAL,item.owner)
			"disable": cpu.configure(false,item.owner)
			"brain": cpu.set_brain(Brain.LEMAY)
			"seed": cpu.set_random_seed(43)
			"exit": root.remove_child(cpu)
			"side": cpu.configure_mode(Mode.MANUAL,model.get_other_color(item.owner))
	model.reaction_selection_requested.connect(on_prompt)
	# Do not allow a new primary action to obscure the measured answers.
	model.settled_action_completed.connect(func(): cpu.configure(false,item.owner))
	var from := Vector2i(item.start[0],item.start[1])
	var to := Vector2i(item.target[0],item.target[1])
	check(await model.submit_move(model.board[from.x][from.y],to),"trigger")
	for i in 4: await process_frame
	var answered := choices.size()
	var pending := model.has_pending_reaction()
	if item.fault=="normal":
		check(not pending and answered==item.picks,"incomplete normal answers")
	elif not item.old:
		check(pending and answered==item["when"]-1,"stale answer")
	# A replacement takes over without the old controller consuming a later pick.
	cpu.configure(false,item.owner)
	for i in int(item.picks):
		if not model.has_pending_reaction(): break
		var options: Array = model.get_pending_reaction().targets
		if not check(await model.submit_reaction_selection(options.back()),"replacement"): break
	await process_frame
	check(prompts.size()==item.picks and choices.size()==item.picks and model.is_settled(),"completion")
	cpu.free()
	model.free()
	return {"id":item.id,"answered":answered,"pending":pending,"choices":choices}
