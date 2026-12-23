extends "res://tools/dupre_supplement.gd"
## Drive the real CPU through Think and Execute. The parent replays the
## committed selections in the pure core and compares the settled position.
const Guard := preload("res://tools/dupre_native/handoff/cpu.gd")
const Slime := preload("res://tools/dupre_native/slime/oracle.gd")
const Policy := preload("res://scripts/ai/dupre_classic_core_backend.gd")


func _run() -> void:
	var config := OS.get_environment("DUPRE_WORKER_EXTENSION")
	if not config.is_empty() and GDExtensionManager.load_extension(config) != GDExtensionManager.LOAD_STATUS_OK:
		quit(1)
		return
	await super._run()


func _new_cpu() -> ChessCpuPlayer:
	return Guard.new()


func _decode(data: Dictionary) -> ChessCoreState:
	var state := super._decode(data)
	if state == null or not _require(Slime.normalize_cargo(state), "invalid cargo"): return null
	for e in state.autonomous_entities:
		if e.type_id == &"wraith": e.custom_state.next_move_turn = int(e.custom_state.next_move_turn)
		if e.type_id == &"arc_mortar": e.custom_state.landing_turn = int(e.custom_state.landing_turn)
	return state


# The live prompts are observed separately. Check the answers against
# the policy the standalone search assumes for the same sequence.
func _transition(s: ChessCoreState, move, selections: Array, line: Array) -> ChessCoreState:
	var action := _find(s, move)
	if action == null: return null
	var step := ClassicChessCore.resolve_action(s, action, false)
	for answer in selections:
		if not _require(step.status == PENDING, "extra prompt"): return null
		if step.choice.kind != &"promotion" or step.choice.piece_id != action.piece_id:
			var expected = Policy.policy_option(step.state, step.choice)
			_require(expected != null and _wire(expected) == answer.option, "policy mismatch")
		step = ClassicChessCore.resolve_choice(step.state, _option(answer.option), false)
	return super._transition(s, move, selections, line)


func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var board := cpu.model
	var actions := []
	var prompts := []
	var primary := func(a): actions.append(a)
	var promotion := func(p, _options): prompts.append(p.color)
	var reaction := func(p, _kind, _options): prompts.append(p.color)
	board.primary_action_committed.connect(primary)
	board.promotion_selection_requested.connect(promotion)
	board.reaction_selection_requested.connect(reaction)
	var row := await super._turn(item, cpu, other, start)
	board.primary_action_committed.disconnect(primary)
	board.promotion_selection_requested.disconnect(promotion)
	board.reaction_selection_requested.disconnect(reaction)
	if row.is_empty(): return {}
	var job = cpu.ticket
	var profile: Dictionary = job.thought.search_profile.native_preview
	var command: Dictionary = job.selected.duplicate()
	command.erase("promotion")
	_require(actions == [command] and not await cpu.execute_thought(), "expected one matching primary")
	_require(prompts == row.played.choices.map(func(c): return c.owner), "wrong prompt owners")
	_require(profile.player == job.actual and profile.fallback == job.reason, "misreported decision")
	_require(job.thought.brain_id == (&"dupre" if job.actual == "worker" else &"emergency"), "wrong brain")
	_require(job.token.is_empty() and Guard.Ticket.command("idle") in ["idle", "missing"], "unfinished job")
	var settled := board.capture_position()
	var result := {"id":item.id, "played":row.played, "public":job.position, "forecast":job.forecast,
		"actual":job.actual, "calls":job.calls, "reason":job.reason, "selected":job.selected,
		"settled":ChessPositionCodec.to_dictionary(settled)}
	if item.get("follow", false):
		if not _require(not board.battle_over and board.current_turn == cpu.controlled_color, "lost turn"): return {}
		var next := ClassicChessCore.import_position(settled)
		if not _require(next.ok, "retained import"): return {}
		result.follow = await _turn({"id":item.id+".follow"}, cpu, other, next.state)
	return result
