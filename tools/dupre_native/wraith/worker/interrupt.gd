extends "res://tools/dupre_native/worker/lifecycle.gd"
## Run the existing stale-token, cancellation and ownership tests with
## Wraith enabled. Pause delivery in two tests until the result is ready.
func exercise(cpu: Cpu, item: Dictionary) -> Dictionary:
	var fault: String = item.fault
	if item.bounded: cpu.brain.max_reply_leaves = 840
	if fault in ["ready_cancel", "ready_expire"]:
		return await _ready_result(cpu, fault)
	if fault in ["split_first", "split_second", "raise"]:
		return await _handover(cpu, fault)
	var row := await super.exercise(cpu, item)
	if fault in ["cancel_prompt", "disable_prompt"]:
		var pos := cpu.model.capture_position()
		var entity = pos.autonomous_entities.front()
		var target = ClassicChessCore.import_position(pos).state.piece_by_id(entity.target_piece_id)
		check(target != null and target.type_id == &"rook" and target.piece_id != cpu.ticket.selected.piece_id,
				"Wraith did not follow the replacement controller's promotion")
		row["target"] = String(target.type_id)
	return row


func _ready_result(cpu: Cpu, fault: String) -> Dictionary:
	var result := {}
	observe(cpu, result)
	var job := cpu.ticket
	var token := job.token
	var began := Time.get_ticks_usec()
	# Intentionally stall the main thread in this test only. No process_frame
	# means that the ticket cannot collect the completed reply yet.
	while Ticket.command("state "+token) != "ready" and Time.get_ticks_usec()-began < 1000000:
		OS.delay_usec(100)
	if not check(Ticket.command("state "+token) == "ready" and result.is_empty(), "not ready"): return {}
	if fault == "ready_cancel":
		cpu.configure(false, cpu.controlled_color)
		check(job.cancelled and result.has("thought") and result.thought == null, "published after cancel")
		check(not await cpu.execute_thought() and actions == 0, "executed after cancel")
	else:
		job.deadline = Time.get_ticks_usec()
		await process_frame
		await process_frame
		check(job.actual == "emergency" and job.reason == "deadline" and job.forecast.is_empty()
				and result.thought.brain_id == &"emergency", "used expired reply")
		check(await cpu.execute_thought() and actions == 1, "missing reserve")
	check(Ticket.command("take "+token) == "stale", "ready reply survived")
	return {"player":job.actual, "fallback":job.reason, "move":job.selected}


func _handover(cpu: Cpu, fault: String) -> Dictionary:
	var board := cpu.model
	var count := 1 if fault == "raise" else 2
	var before := int(fault == "split_second")
	var kind := "raise_dead" if count == 1 else "split"
	var change := func(piece, action, _options):
		check(piece.color == cpu.controlled_color and action == kind, "unexpected reaction")
		if choices == before: cpu.cancel_pending_schedule()
	board.reaction_selection_requested.connect(change)
	check(await cpu.step(), "primary failed")
	await process_frame
	board.reaction_selection_requested.disconnect(change)
	if not check(cpu.ticket.cancelled and actions == 1 and choices == before and board.has_pending_reaction(),
			"cancelled controller answered"): return {}
	# Independent answers after the player relinquished the current prompt.
	while board.has_pending_reaction() and choices < count:
		var options: Array = board.get_pending_reaction().targets
		if not check(await board.submit_reaction_selection(options.back()), "replacement rejected"): break
	check(choices == count and board.is_settled(), "lost reaction")
	return {"before":before, "kind":kind}
