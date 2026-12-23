extends "res://tools/dupre_native/worker/lifecycle.gd"
## Reuse the earlier interruption tests with the candidate CPU. An outgoing
## controller may have committed a promotion before losing a later reaction.
const Before := preload("res://tools/dupre_native/slime/cpu.gd")
const Guarded := preload("res://tools/dupre_native/handoff/cpu.gd")
const Mode := ChessCpuPlayer.ExecutionMode
const Brain := ChessCpuPlayer.BrainKind


func manual_raise(cpu: Cpu, item: Dictionary, log: Array) -> Dictionary:
	var board := cpu.model
	var change := func(caller,kind,_options):
		check(caller.color==cpu.controlled_color and kind=="raise_dead","expected own Raise Dead")
		match item.change:
			"cancel": cpu.cancel_pending_schedule()
			"manual": cpu.configure_mode(Mode.MANUAL,caller.color)
			"disable": cpu.configure(false,caller.color)
			"brain": cpu.set_brain(Brain.LEMAY)
			"seed": cpu.set_random_seed(43)
			"exit": root.remove_child(cpu)
			"side": cpu.configure_mode(Mode.MANUAL,board.get_other_color(caller.color))
	board.reaction_selection_requested.connect(change,CONNECT_ONE_SHOT)
	check(await cpu.step(),"primary failed")
	await process_frame
	var stale := not board.has_pending_reaction()
	check(cpu.ticket.cancelled and cpu.ticket.actual=="worker" and actions==1,"missing interruption")
	if not item.old: check(not stale and log==["promotion"],"manual stale answer")
	if not stale:
		var targets: Array = board.get_pending_reaction().targets
		check(await board.submit_reaction_selection(targets.back()),"replacement failed")
	check(board.is_settled() and log==["promotion","raise_dead"],"manual chain")
	return {"stale":stale}


func mixed(cpu: Cpu, log: Array) -> Dictionary:
	var board := cpu.model
	var thought = await cpu.think()
	if not check(thought!=null,"missing reserve"): return {}
	var job := cpu.ticket
	check(job.actual=="emergency" and job.reason=="unsupported" and job.calls==1 and
			not job.forecast.has("line") and thought.brain_id==&"emergency","partial response escaped")
	check(await cpu.execute_thought(),"reserve failed")
	while board.has_pending_reaction() and choices<6:
		var targets: Array = board.get_pending_reaction().targets
		if not check(await board.submit_reaction_selection(targets.front()),"independent answer"): break
	check(actions==1 and board.is_settled(),"unsettled fallback")
	return {"fallback":job.reason,"player":job.actual,"prompts":log,"move":job.selected}


func _run() -> void:
	var config := OS.get_environment("DUPRE_WORKER_EXTENSION")
	if not config.is_empty() and GDExtensionManager.load_extension(config)!=GDExtensionManager.LOAD_STATUS_OK:
		quit(1)
		return
	var args := OS.get_cmdline_user_args()
	var rows := []
	for item in JSON.parse_string(FileAccess.get_file_as_string(args[1])):
		label = item.id
		actions = 0
		choices = 0
		var board := ChessBoardModel.new()
		board.startup_mode = ChessBoardModel.StartupMode.EMPTY
		board.diagnostic_logging_enabled = false
		board.forced_pass_delay_seconds = 0
		root.add_child(board)
		if not check(board.load_position(ChessPositionCodec.from_dictionary(item.position).position),"import"): break
		var cpu: Cpu = Before.new() if item.get("old",false) else Guarded.new()
		cpu.model = board
		root.add_child(cpu)
		cpu.configure_mode(Mode.MANUAL,board.current_turn)
		cpu.set_brain(Brain.DUPRE)
		cpu.set_random_seed(90210)
		cpu.brain.think_budget_msec = int(item.ms)
		var history := []
		board.primary_action_committed.connect(func(_a): actions += 1)
		board.authoritative_selection_committed.connect(func(kind,_o):
			history.append(String(kind))
			choices += 1)
		var result: Dictionary
		match item.fault:
			"manual_raise": result = await manual_raise(cpu,item,history)
			"mixed": result = await mixed(cpu,history)
			_: result = await exercise(cpu,item)
		result.merge({"id":item.id,"actions":actions,"choices":choices})
		rows.append(result)
		cpu.free()
		board.free()
		if not config.is_empty() and item.fault!="unload":
			check(Ticket.command("idle")=="idle","worker still active")
	for message in errors: printerr("INVALID ",message)
	var file := FileAccess.open(args[2],FileAccess.WRITE)
	file.store_string(JSON.stringify(rows))
	file.close()
	quit(0 if errors.is_empty() else 1)
