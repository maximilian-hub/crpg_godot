extends SceneTree

const PositionCodec := preload("res://scripts/state/chess_position_codec.gd")


func _initialize() -> void:
	call_deferred(&"_run")


func _run() -> void:
	var options := _options(OS.get_cmdline_user_args())
	var fixture_path := String(options.get("fixture", ""))
	if fixture_path.is_empty():
		printerr("Usage: --script res://tools/benchmark_dupre_fixture.gd -- --fixture=/path/to/fixture.json")
		quit(2)
		return
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(fixture_path))
	if not parsed is Dictionary or parsed.get("schema", "") != "crpg_dupre_fixed_work_fixture":
		printerr("Invalid fixed-work fixture: ", fixture_path)
		quit(2)
		return
	var decoded := PositionCodec.from_dictionary(parsed.get("position", {}))
	if decoded.position == null:
		printerr("Invalid fixture position: ", "; ".join(decoded.errors))
		quit(2)
		return
	var model := ChessBoardModel.new()
	get_root().add_child(model)
	if not model.load_position(decoded.position):
		printerr("Could not load fixture position")
		quit(2)
		return
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	get_root().add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, model.current_turn)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var mode := String(options.get("mode", "fixed"))
	if mode not in ["fixed", "recorded", "diagnostic", "extended", "schedule"]:
		printerr("Unknown fixture mode: ", mode)
		quit(2)
		return
	if mode == "diagnostic":
		cpu.brain = preload("res://tools/dupre_replay_probe.gd").new(cpu)
		cpu.brain.core_detailed_profiling_enabled = true
		cpu.brain.policy_detailed_profiling_enabled = true
	if mode == "schedule":
		var cap := String(options.get("reply-budget", ""))
		if not cap.is_valid_int() or cap.to_int() < 1 or options.get("schedule") not in ["breadth", "finish"]:
			printerr("Schedule experiment requires --reply-budget=N (>0) and --schedule=breadth|finish")
			quit(2)
			return
		cpu.brain = preload("res://tools/dupre_schedule_probe.gd").new(cpu)
		cpu.brain.reply_budget = cap.to_int()
		if options.has("resolution-budget"):
			var resolution_cap := String(options["resolution-budget"])
			if not resolution_cap.is_valid_int() or resolution_cap.to_int() < 1:
				printerr("Resolution budget must be a positive integer")
				quit(2)
				return
			cpu.brain.resolution_budget = resolution_cap.to_int()
		cpu.brain.finish_defense = options.schedule == "finish"
		cpu.brain.trace_replies = options.get("trace", "0") == "1"
	if options.get("profile") == "1":
		cpu.brain.core_detailed_profiling_enabled = true
	var context: Dictionary = parsed.get("review_context", {})
	if mode != "fixed" and context.is_empty():
		printerr("Recorded settings required")
		quit(2)
		return
	cpu.set_random_seed(int(context.get("seed", 0)))
	if context.has("rng_state"): cpu.rng.state = int(String(context.rng_state))
	cpu.king_safety_turns_remaining = int(context.get("king_safety_turns", 0))
	for data in context.get("settled_history", []):
		var position := PositionCodec.from_dictionary(data)
		if position.position == null:
			printerr("Invalid history")
			quit(2)
			return
		cpu.brain.on_position_settled(position.position)
	for action in context.get("own_actions", []):
		cpu.brain.previous_own_actions[action.piece_id] = {"from": Vector2i(action.from[0], action.from[1]),
			"to": Vector2i(action.target[0], action.target[1])}
	var fixed: Dictionary = parsed.get("fixed_work", {})
	cpu.brain.max_book_moves = 0
	cpu.brain.candidate_limit = int(fixed.get("candidate_limit", 10))
	cpu.brain.max_reply_leaves = int(fixed.get("max_reply_leaves", 100))
	cpu.brain.think_budget_msec = int(fixed.get("think_budget_msec", 60000))
	if mode != "fixed":
		var settings: Dictionary = context.settings
		cpu.brain.think_budget_msec = -1 if settings.unlimited_time else roundi(float(settings.think_seconds) * 1000)
		cpu.brain.max_reply_leaves = -1 if settings.unlimited_replies else LeMayAiBrain.DEFAULT_MAX_REPLY_LEAVES
		cpu.brain.candidate_limit = DupreAiBrain.DEFAULT_CANDIDATE_LIMIT
		if mode == "extended":
			cpu.brain.think_budget_msec = -1
		if mode == "schedule":
			cpu.brain.think_budget_msec = -1
			cpu.brain.max_reply_leaves = -1
	if mode == "recorded" and options.has("budget-ms"):
		var budget := String(options["budget-ms"])
		if not budget.is_valid_int() or budget.to_int() <= 0:
			printerr("Expected a positive budget in milliseconds")
			quit(2)
			return
		cpu.brain.think_budget_msec = budget.to_int()
	var legal := []
	for action in model.get_legal_primary_actions(model.current_turn):
		legal.append(ChessActionCodec.describe(action))
	var started := Time.get_ticks_usec()
	var thought = await cpu.think()
	var elapsed := Time.get_ticks_usec() - started
	if thought == null:
		printerr("Dupre produced no decision")
		quit(1)
		return
	var result := {
		"schema": "crpg_dupre_fixed_work_result", "version": 1,
		"source": parsed.get("source", {}), "elapsed_usec": elapsed,
		"selected": thought.to_dictionary().selected,
		"performance": thought.to_dictionary().performance,
		"mode":mode, "seed":context.get("seed", 0), "restored_rng":context.has("rng_state"),
		"history":context.get("history_label","position only"), "book_enabled":false,
		"limits":[cpu.brain.think_budget_msec,cpu.brain.max_reply_leaves,cpu.brain.candidate_limit],
		"legal":legal, "candidates":thought.candidates,
	}
	if mode == "diagnostic":
		result.merge({"ranked":cpu.brain.ranks,"shortlist":cpu.brain.shortlist,"examined":cpu.brain.examined,
			"profile":thought.search_profile, "audit":cpu.brain.audit(decoded.position)})
	if mode == "schedule":
		result.merge({"schedule":options.schedule, "reply_budget":cpu.brain.reply_budget,
			"resolution_budget":cpu.brain.resolution_budget,
			"promotion":cpu.brain.promotion, "trace":cpu.brain.trace,
			"quiescence_nodes":thought.search_profile.quiescence_node_count})
	for field in ["thinking_usec", "cooperative_wait_usec", "core_resolution_usec", "core_static_usec",
			"analysis_action_usec", "quiescence_classification_usec", "quiescence_node_count",
			"pass_probe_count", "pass_probe_actions_built", "pass_probe_usec"]:
		result.get_or_add("cost", {})[field] = thought.search_profile.get(field, 0)
	result.cost["completed_replies"] = int(thought.search_profile.get("screened_reply_count", 0)) + int(thought.search_profile.get("exhaustive_quiet_reply_count", 0))
	print("REVIEW " + JSON.stringify(result) if context.size() else JSON.stringify(result, "  "))
	cpu.queue_free()
	model.queue_free()
	quit(0)


func _options(arguments: PackedStringArray) -> Dictionary:
	var result := {}
	for argument in arguments:
		if not argument.begins_with("--"): continue
		var body := argument.substr(2)
		var separator := body.find("=")
		if separator >= 0: result[body.substr(0, separator)] = body.substr(separator + 1)
	return result
