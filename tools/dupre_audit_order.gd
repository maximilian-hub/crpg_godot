extends SceneTree
## Offline experiment for the three conventional, alternating-turn trace boards.
## Preserve preparation, native reply order, leaf work and final selection.
## On timeout the search can have NO evidence on other candidates. Never deploy.

class PolicyFirst extends DupreAiBrain:
	var records: Array[Dictionary] = []
	var started := false

	func _new_candidate_record(entry: Dictionary) -> Dictionary:
		var record := super._new_candidate_record(entry)
		records.append(record)
		return record

	func _advance_candidate_reply(_record: Dictionary, _forcing_only: bool, _alpha: float) -> bool:
		if started: return false
		started = true
		# Work on a separate array so policy ties still use the live final order.
		var order := records.duplicate()
		for i in order.size(): order[i]["audit_rank"] = i
		order.sort_custom(func(a: Dictionary, b: Dictionary):
			return a.audit_rank < b.audit_rank if a.policy == b.policy else a.policy > b.policy)
		var best := -INF
		for root in order:
			while root.screen_status == ScreenStatus.READY:
				if _budget_exhausted() or not _search_is_current(): return false
				var forcing: bool = root.forcing_replies_evaluated < root.forcing_replies_total
				if not await super._advance_candidate_reply(root, forcing, -INF): break
				if root.screen_status == ScreenStatus.READY and not root.retained_turn and root.screen_bound < best - TACTICAL_SAFETY_MARGIN:
					root.phase = &"pruned"
					root.screen_status = ScreenStatus.PRUNED
					last_profile.pruned_root_candidates += 1
					last_profile.alpha_beta_cutoffs += 1
			if root.screen_status == ScreenStatus.EXACT:
				best = maxf(best, root.score)
		return false


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3 or args[1] not in ["policy", "breadth"] or args[2] not in ["7000", "-1"]:
		quit(2)
		return
	var fixture = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var decoded := ChessPositionCodec.from_dictionary(fixture.position)
	var model := ChessBoardModel.new()
	root.add_child(model)
	if decoded.position == null or not model.load_position(decoded.position):
		quit(2)
		return
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	root.add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, model.current_turn)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	if args[1] == "policy": cpu.brain = PolicyFirst.new(cpu)
	var ctx: Dictionary = fixture.review_context
	cpu.set_random_seed(int(ctx.seed))
	if ctx.has("rng_state"): cpu.rng.state = int(String(ctx.rng_state))
	for data in ctx.get("settled_history", []):
		var position := ChessPositionCodec.from_dictionary(data)
		if position.position == null:
			quit(2)
			return
		cpu.brain.on_position_settled(position.position)
	for action in ctx.get("own_actions", []):
		cpu.brain.previous_own_actions[action.piece_id] = {
			"from": Vector2i(action.from[0], action.from[1]), "to": Vector2i(action.target[0], action.target[1])}
	cpu.brain.max_book_moves = 0
	cpu.brain.think_budget_msec = int(args[2])
	if args[2] == "-1": cpu.brain.max_reply_leaves = -1
	var thought = await cpu.think()
	if thought == null:
		quit(2)
		return
	var profile: Dictionary = thought.search_profile
	print("ORDER ", JSON.stringify({"selected": thought.to_dictionary().selected, "roots": thought.candidates,
		"think_us": profile.thinking_usec, "wait_us": profile.cooperative_wait_usec,
		"first_complete_us": profile.time_to_first_completed_usec, "exact": profile.exact_root_candidates,
		"pruned": profile.pruned_root_candidates, "invalid": profile.invalid_root_candidates,
		"incomplete": profile.incomplete_root_candidates, "attempts": profile.evaluated_reply_count,
		"extensions": profile.quiescence_node_count, "resolutions": profile.core_resolution_count}))
	cpu.queue_free()
	model.queue_free()
	quit(0)
