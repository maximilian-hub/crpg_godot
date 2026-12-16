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
	var mode := String(options.get("mode", "fixed"))
	if mode == "alarm-controls":
		var verdict := await preload("res://tools/dupre_alarm_audit.gd").controls(decoded.position)
		print("REVIEW " + JSON.stringify(verdict))
		quit(1 if verdict.has("error") else 0)
		return
	if mode == "alarm-audit":
		var trial = JSON.parse_string(FileAccess.get_file_as_string(options.get("trial","")))
		if not trial is Dictionary or not trial.has("king_net") or not trial.has("chosen_native"):
			quit(2)
			return
		var verdict := preload("res://tools/dupre_alarm_audit.gd").run(decoded.position,trial)
		print("REVIEW " + JSON.stringify(verdict))
		quit(1 if verdict.has("error") else 0)
		return
	if mode == "quiet-check-audit":
		var requests = JSON.parse_string(FileAccess.get_file_as_string(options.get("requests", "")))
		if not requests is Dictionary or not requests.get("nominations") is Array or not requests.get("losses") is Array:
			quit(2)
			return
		var audited := preload("res://tools/dupre_quiet_check_audit.gd").run(decoded.position, requests)
		audited["source"] = parsed.source
		print("REVIEW " + JSON.stringify(audited))
		quit(1 if audited.has("error") else 0)
		return
	if mode == "net-control":
		var alternative = JSON.parse_string(options.get("alternate", "{}"))
		var events = JSON.parse_string(FileAccess.get_file_as_string(options["certificates"])) if options.has("certificates") else []
		if not parsed.has("study") or not alternative is Dictionary or not events is Array:
			quit(2)
			return
		var report := await preload("res://tools/dupre_king_net_check.gd").run(decoded.position, parsed.study, alternative, events)
		report["source"] = parsed.source
		print("REVIEW " + JSON.stringify(report))
		quit(1 if report.has("error") else 0)
		return
	if mode == "previous-defense":
		var challenge = JSON.parse_string(options.get("challenge", "{}"))
		if not parsed.has("study") or not challenge is Dictionary:
			printerr("Expected a previous-defense fixture and a native challenge descriptor")
			quit(2)
			return
		var studied := preload("res://tools/dupre_previous_defense_audit.gd").audit(decoded.position, parsed.study, challenge, options.get("all-answers") == "on")
		studied["source"] = parsed.source
		print("REVIEW " + JSON.stringify(studied))
		quit(1 if studied.has("error") else 0)
		return
	if mode == "last-defense":
		var audited := preload("res://tools/dupre_last_defense_audit.gd").audit(decoded.position)
		audited["source"] = parsed.source
		print("REVIEW " + JSON.stringify(audited))
		quit(1 if audited.has("error") else 0)
		return
	var model: ChessBoardModel
	var cpu: ChessCpuPlayer
	var sandbox: BoardSandbox
	if options.has("sandbox-layout"):
		if mode != "fixed" or options.size() != 3 or options["sandbox-layout"] not in ["desktop","mobile"]:
			printerr("Layout parity takes only --fixture, --mode=fixed and --sandbox-layout")
			quit(2)
			return
		sandbox = load("res://scenes/sandbox/board_sandbox.tscn").instantiate()
		sandbox.force_mobile_layout_for_testing = options["sandbox-layout"]=="mobile"
		root.add_child(sandbox)
		sandbox.ai_brains[decoded.position.current_turn] = ChessCpuPlayer.BrainKind.DUPRE
		sandbox.ai_sides[decoded.position.current_turn] = true
		sandbox._start_live_from_position(decoded.position, "Layout parity")
		sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.MANUAL)
		sandbox._set_mode(BoardSandbox.Mode.PLAY)
		model = sandbox.model
		cpu = sandbox.game.white_cpu_player if model.current_turn=="white" else sandbox.game.black_cpu_player
		if sandbox.mobile_layout != sandbox.force_mobile_layout_for_testing or not cpu.brain is DupreAiBrain:
			quit(2)
			return
	else:
		model = ChessBoardModel.new()
		root.add_child(model)
		if not model.load_position(decoded.position):
			printerr("Could not load fixture position")
			quit(2)
			return
		cpu = preload("res://tools/dupre_threat_scan_probe.gd").new() if mode == "threat-scan" else ChessCpuPlayer.new()
		cpu.model = model
		root.add_child(cpu)
		cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, model.current_turn)
		cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var summon_setting := String(options.get("summon-facts", "on"))
	if summon_setting not in ["off", "on"]:
		printerr("Expected --summon-facts=off|on")
		quit(2)
		return
	if mode == "threat-scan":
		var scan_result: Dictionary = cpu.call("compare_scans")
		scan_result["source"] = parsed.source
		print("REVIEW " + JSON.stringify(scan_result))
		quit(0)
		return
	if mode not in ["fixed", "recorded", "diagnostic", "isolated-root", "extended", "schedule", "audit", "tail", "reply-cost", "first-reply"]:
		printerr("Unknown fixture mode: ", mode)
		quit(2)
		return
	if mode == "reply-cost":
		# Reuse the production ordered list to check a per-descriptor timed pass.
		# Only for attribution: timers and dictionary updates perturb microtimings.
		var imported := ClassicChessCore.import_position(decoded.position)
		if not imported.ok:
			quit(2)
			return
		var state: ChessCoreState = imported.state
		var counts := {}
		var children := 0
		for root_action in ClassicChessCore.legal_actions(state, state.current_turn):
			var child := DupreClassicCoreBackend.resolve(state, DupreClassicCoreBackend.describe(root_action))
			if child.status != ChessCoreStepResult.Status.COMPLETED:
				printerr("Unsettled profiling root")
				quit(1)
				return
			if child.state.battle_over: continue
			children += 1
			var replies := DupreClassicCoreBackend.reply_actions(child.state)
			var built: Array[Dictionary] = []
			var facts := DupreClassicCoreBackend.SummonReplyFacts.new(child.state) if summon_setting == "on" else null
			for index in range(replies.size()):
				var action := replies[index]
				var summon: bool = action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and child.state.piece_by_id(action.piece_id).type_id == &"necromancer_king"
				var bucket: Dictionary = counts.get_or_add("bone_summon" if summon else "other", {"count":0, "usec":0})
				var start := Time.get_ticks_usec()
				DupreClassicCoreBackend.append_reply_batch(child.state, replies, index, index+1, built, facts)
				bucket.usec += Time.get_ticks_usec()-start
				bucket.count += 1
			DupreClassicCoreBackend.sort_replies(built)
			# Always check the opposite arm, including every descriptor and its path.
			if built != DupreClassicCoreBackend.ordered_replies(child.state, Callable(), summon_setting == "off"):
				printerr("Reply identity or ordering mismatch")
				quit(1)
				return
		print("REVIEW " + JSON.stringify({"source":parsed.source, "children":children, "classification":counts, "summon_facts":summon_setting}))
		quit(0)
		return
	if mode == "audit":
		# All legal roots and one-ply replies, outside both timed and work trials.
		var probe := preload("res://tools/dupre_replay_probe.gd").new(cpu)
		var choices: Array = []
		if options.has("audit-choices"):
			var selected = JSON.parse_string(FileAccess.get_file_as_string(options["audit-choices"]))
			if not selected is Array or selected.is_empty():
				printerr("Expected a nonempty JSON array of selected actions")
				quit(2)
				return
			choices = selected
		var facts: bool = options.get("reply-facts") == "on"
		print("REVIEW " + JSON.stringify({"source": parsed.source, "audit": probe.audit(decoded.position, choices, facts or options.get("quality-witnesses") == "on", facts)}))
		cpu.queue_free()
		model.queue_free()
		quit(0)
		return
	if mode == "diagnostic":
		cpu.brain = preload("res://tools/dupre_replay_probe.gd").new(cpu)
		cpu.brain.core_detailed_profiling_enabled = true
		cpu.brain.policy_detailed_profiling_enabled = true
	if options.has("king-net"):
		if mode != "recorded" or options["king-net"] not in ["on", "off"]:
			quit(2)
			return
		cpu.brain = preload("res://tools/dupre_king_net_probe.gd").new(cpu)
		cpu.brain.enabled = options["king-net"] == "on"
		cpu.brain.watch = parsed.get("study", {})
		if options.has("advance-recorded"):
			if cpu.brain.watch.is_empty() or options["advance-recorded"] != "on":
				quit(2)
				return
			cpu.brain.advance_watched = true
		if options.has("resolution-cap"):
			var cap := String(options["resolution-cap"])
			if not cap.is_valid_int() or cap.to_int() < 1:
				quit(2)
				return
			cpu.brain.resolution_cap = cap.to_int()
	if options.has("quiet-order"):
		if mode != "recorded" or options.has("king-net") or options["quiet-order"] not in ["off","order","check","reserve","recover"]:
			quit(2)
			return
		if options["quiet-order"] == "recover":
			if options.get("blind") != "on" or options.has("admit-root"):
				quit(2)
				return
			cpu.brain = preload("res://tools/dupre_alarm_recovery.gd").new(cpu)
		else:
			cpu.brain = preload("res://tools/dupre_quiet_check_order.gd").new(cpu)
		cpu.brain.order_on = options["quiet-order"] != "off"
		cpu.brain.selective_check = options["quiet-order"] in ["check","reserve","recover"]
		cpu.brain.reserve = options["quiet-order"] in ["reserve","recover"]
		# Optional telemetry only. The selector cannot see the recorded move.
		cpu.brain.watch = {} if options.has("blind") else parsed.get("study", {})
		if options.has("resolution-cap"):
			var cap := String(options["resolution-cap"])
			if not cap.is_valid_int() or cap.to_int() < 1:
				quit(2)
				return
			cpu.brain.resolution_cap = cap.to_int()
	if options.has("admit-root"):
		var requested = JSON.parse_string(options["admit-root"])
		if mode != "recorded" or not requested is Dictionary or not ["piece_id", "from", "target", "kind", "path"].all(func(k): return requested.has(k)):
			quit(2)
			return
		if options.has("quiet-order"):
			if options["quiet-order"] != "reserve" or not options.has("blind"):
				printerr("Combined admission experiment requires --quiet-order=reserve --blind=on")
				quit(2)
				return
		else:
			cpu.brain = preload("res://tools/dupre_admission_probe.gd").new(cpu)
		cpu.brain.requested = requested
	if options.get("deadline-evidence") == "on":
		if mode != "recorded" or options.has("major-pressure"):
			printerr("Deadline evidence requires ordinary recorded mode")
			quit(2)
			return
		cpu.brain = preload("res://tools/dupre_deadline_probe.gd").new(cpu)
		cpu.brain.decisive_detail = options.get("decisive-detail") == "on"
	if options.has("major-pressure"):
		if mode != "recorded" or options["major-pressure"] not in ["on","off","handoff"]:
			printerr("Use recorded mode and --major-pressure=on|off|handoff")
			quit(2)
			return
		cpu.brain = preload("res://tools/dupre_pressure_probe.gd").new(cpu)
		cpu.brain.enabled = options["major-pressure"] != "off"
		cpu.brain.handoff = options["major-pressure"] == "handoff"
		if options.has("resolution-cap"):
			var cap := String(options["resolution-cap"])
			if not cap.is_valid_int() or cap.to_int() < 1:
				quit(2)
				return
			cpu.brain.resolution_cap = cap.to_int()
	if mode == "isolated-root":
		var choice = JSON.parse_string(String(options.get("choice", "")))
		if not choice is Dictionary or not ["from", "target", "kind", "path"].all(func(k): return choice.has(k)):
			printerr("Expected --choice=<legal action JSON>")
			quit(2)
			return
		cpu.brain = preload("res://tools/dupre_replay_probe.gd").new(cpu)
		cpu.brain.isolated_choice = choice
	if mode == "tail":
		cpu.brain = preload("res://tools/dupre_verification_tail_probe.gd").new(cpu)
		cpu.brain.completion_schedule = DupreAiBrain.CompletionSchedule.ESTABLISH_INCUMBENT
		cpu.brain.reply_budget = 2147483647
		cpu.brain.trace_replies = true
		cpu.brain.core_detailed_profiling_enabled = true
		cpu.decision_trace = cpu.brain.observe_phase
	if mode == "first-reply":
		cpu.brain = preload("res://tools/dupre_first_reply_probe.gd").new(cpu)
		cpu.brain.trace_replies = true
		cpu.brain.reply_budget = 2147483647
		if options.has("reply-budget"):
			var cap := String(options["reply-budget"])
			if not cap.is_valid_int() or cap.to_int() <= 0:
				printerr("Expected positive fixed reply cap")
				quit(2)
				return
			cpu.brain.reply_budget = cap.to_int()
		cpu.brain.policy_detailed_profiling_enabled = options.get("profile") == "1"
		cpu.decision_trace = cpu.brain.observe_phase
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
		cpu.brain.trace_bound_evidence = options.get("bound-evidence", "0") == "1"
		cpu.brain.save_reference_roots = options.get("reference-roots", "0") == "1"
		if options.get("root-pruning") == "off":
			cpu.brain.alpha_beta_enabled = false
	if options.get("profile") == "1":
		cpu.brain.core_detailed_profiling_enabled = true
	if options.get("leaf-profile") == "1":
		cpu.brain.leaf_profile = DupreClassicCoreBackend.LeafProfile.new()
	var query_arm := String(options.get("attack-query","off"))
	# Historical offline experiments defaulted to a plain scan and ordinary
	# breadth order. Keep their references stable independently of live defaults.
	if sandbox == null:
		cpu.brain.attack_query_probe = null
		cpu.brain.pair_collateral_screen = false
	if query_arm not in ["off","scan","flat","mask"] or (options.get("query-counts") == "on" and query_arm == "off"):
		printerr("Expected --attack-query=off|scan|flat|mask")
		quit(2)
		return
	if query_arm != "off":
		cpu.brain.attack_query_probe = DupreClassicCoreBackend.AttackProbe.new(["scan","flat","mask"].find(query_arm), options.get("query-counts") == "on")
	if options.has("leaf-actions"):
		if options["leaf-actions"] not in ["compact","full"]:
			printerr("Expected --leaf-actions=compact|full")
			quit(2)
			return
		cpu.brain.compact_leaf_actions = options["leaf-actions"] == "compact"
	if options.has("quiescence-bounds"):
		if options["quiescence-bounds"] not in ["on", "off"]:
			printerr("Expected --quiescence-bounds=on|off")
			quit(2)
			return
		cpu.brain.quiescence_bounds_enabled = options["quiescence-bounds"] == "on"
	cpu.brain.reuse_summon_reply_facts = summon_setting == "on"
	if options.has("pair-screen"):
		if options["pair-screen"] not in ["off","on"]:
			quit(2)
			return
		cpu.brain.pair_collateral_screen = options["pair-screen"] == "on"
	if options.has("collateral-rescue"):
		if options["collateral-rescue"] not in ["on","off"]:
			quit(2)
			return
		cpu.brain.collateral_rescue_enabled = options["collateral-rescue"] == "on"
	if options.has("backend"):
		if options.backend not in ["auto","model"]:
			printerr("Expected --backend=auto|model")
			quit(2)
			return
		cpu.brain.simulation_backend = DupreAiBrain.SimulationBackend.MODEL if options.backend == "model" else DupreAiBrain.SimulationBackend.AUTO
	if options.has("threat-view"):
		if options["threat-view"] not in ["off","on"]:
			printerr("Expected --threat-view=off|on")
			quit(2)
			return
		cpu.brain.reuse_king_threat_view = options["threat-view"] == "on"
	if options.has("reply-batch"):
		var size_text := String(options["reply-batch"])
		if not size_text.is_valid_int() or size_text.to_int() < 0:
			printerr("Expected --reply-batch=N (0 for synchronous ordering)")
			quit(2)
			return
		cpu.brain.reply_classification_batch_size = size_text.to_int()
	if options.has("completion"):
		if options.completion not in ["breadth", "incumbent", "half"]:
			printerr("Unknown completion schedule")
			quit(2)
			return
		cpu.brain.completion_schedule = {"incumbent":DupreAiBrain.CompletionSchedule.ESTABLISH_INCUMBENT,
			"half":DupreAiBrain.CompletionSchedule.HALF_REMAINING, "breadth":DupreAiBrain.CompletionSchedule.BREADTH_FIRST}[options.completion]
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
		if mode in ["extended", "tail"]:
			cpu.brain.think_budget_msec = -1
		if mode == "schedule" or (mode == "first-reply" and options.has("reply-budget")):
			cpu.brain.think_budget_msec = -1
			cpu.brain.max_reply_leaves = -1
	if mode == "tail" and options.get("leaf-cap") == "off":
		# Diagnostic traversal only, never a setting of the timed comparison.
		cpu.brain.max_reply_leaves = -1
	if mode in ["recorded","first-reply"] and options.has("budget-ms"):
		var budget := String(options["budget-ms"])
		if not budget.is_valid_int() or budget.to_int() <= 0:
			printerr("Expected a positive budget in milliseconds")
			quit(2)
			return
		cpu.brain.think_budget_msec = budget.to_int()
	var legal := []
	for action in model.get_legal_primary_actions(model.current_turn):
		legal.append(ChessActionCodec.describe(action))
	if mode == "isolated-root" and (cpu.brain.think_budget_msec != -1 or cpu.brain.max_reply_leaves != -1
			or not legal.any(func(a): return cpu.brain.same_descriptor(a, cpu.brain.isolated_choice))):
		printerr("Isolated comparison requires a legal native path and both limits off")
		quit(2)
		return
	var started := Time.get_ticks_usec()
	var first_reply := [-1]
	if options.has("attack-query") and mode == "recorded":
		cpu.decision_trace = func(phase):
			if phase == &"reply_resolution" and first_reply[0] == -1: first_reply[0] = Time.get_ticks_usec() - started
	var thought = await cpu.think()
	var elapsed := Time.get_ticks_usec() - started
	if mode == "first-reply":
		cpu.brain.observe_phase(&"end_thought")
		cpu.decision_trace = Callable()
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
		"pair_screen":cpu.brain.pair_collateral_screen,
		"attack_masks":cpu.brain.attack_query_probe != null and cpu.brain.attack_query_probe.mode == DupreClassicCoreBackend.AttackProbe.Mode.MASK,
		"reply_batch":cpu.brain.reply_classification_batch_size,
		"completion_schedule":cpu.brain.completion_schedule,
		"root_pruning":cpu.brain.alpha_beta_enabled,
		"summon_facts":summon_setting,
		"threat_view":cpu.brain.reuse_king_threat_view,
		"compact_leaf_actions":cpu.brain.compact_leaf_actions,
		"history":context.get("history_label","position only"), "book_enabled":false,
		"limits":[cpu.brain.think_budget_msec,cpu.brain.max_reply_leaves,cpu.brain.candidate_limit],
		"legal":legal, "candidates":thought.candidates,
	}
	if mode == "diagnostic":
		result.merge({"ranked":cpu.brain.ranks,"shortlist":cpu.brain.shortlist,"examined":cpu.brain.examined,
			"profile":thought.search_profile, "audit":cpu.brain.audit(decoded.position)})
	if options.has("attack-query"):
		result["attack_query"] = query_arm
		result["first_reply_usec"] = first_reply[0]
		if options.get("query-counts") == "on":
			result["query_counts"] = cpu.brain.attack_query_probe.snapshot()
	if options.has("admit-root"):
		if not cpu.brain.admitted:
			printerr("No extra ranked root was admitted")
			quit(2)
			return
		result["admitted_root"] = cpu.brain.requested
	if options.has("major-pressure"):
		result["pressure"] = cpu.brain.report
	if options.has("king-net") or options.has("quiet-order"):
		result["king_net"] = cpu.brain.report()
	if options.get("deadline-evidence") == "on":
		result.merge(cpu.brain.export_trace())
	if mode == "isolated-root":
		if not cpu.brain.same_descriptor(result.selected, cpu.brain.isolated_choice) or result.limits.slice(0,2) != [-1,-1]:
			printerr("Could not isolate requested uncapped root")
			quit(1)
			return
		result.merge({"ranked":cpu.brain.ranks, "ordinary_shortlist":cpu.brain.shortlist, "examined":cpu.brain.examined})
	if mode == "tail":
		result.merge({"trace": cpu.brain.trace, "screen_end": cpu.brain.screen_end,
			"first_exact": cpu.brain.first_exact})
		cpu.decision_trace = Callable()
	if mode == "first-reply":
		result.merge({"trace":cpu.brain.trace, "events":cpu.brain.events, "windows":cpu.brain.reply_windows,
			"forcing_end":cpu.brain.forcing_end,
			"policy_components":thought.search_profile.policy_component_metrics,
			"candidate_components":thought.search_profile.candidate_component_metrics})
	if mode == "schedule":
		if cpu.brain.save_reference_roots: result["reference_roots"] = cpu.brain.reference_roots
		result.merge({"schedule":options.schedule, "reply_budget":cpu.brain.reply_budget,
			"resolution_budget":cpu.brain.resolution_budget,
			"promotion":cpu.brain.promotion, "trace":cpu.brain.trace,
			"quiescence_nodes":thought.search_profile.quiescence_node_count})
	for field in ["thinking_usec", "cooperative_wait_usec", "core_resolution_usec", "core_static_usec",
			"time_to_first_completed_usec", "incumbent_completion_attempted", "incumbent_completion_succeeded",
			"screening_usec", "exhaustive_verification_usec", "breadth_screen_rounds", "breadth_completion_rounds",
			"analysis_action_usec", "quiescence_classification_usec", "quiescence_node_count",
			"pass_probe_count", "pass_probe_actions_built", "pass_probe_usec"]:
		result.get_or_add("cost", {})[field] = thought.search_profile.get(field, 0)
	result.cost["completed_replies"] = int(thought.search_profile.get("screened_reply_count", 0)) + int(thought.search_profile.get("exhaustive_quiet_reply_count", 0))
	if cpu.brain.leaf_profile != null:
		var p: DupreClassicCoreBackend.LeafProfile = cpu.brain.leaf_profile
		result["leaf_profile"] = {"calls":p.calls, "terminal":p.terminal, "actions":p.action_count, "objects":p.objects, "usec":p.usec}
	print("REVIEW " + JSON.stringify(result) if context.size() else JSON.stringify(result, "  "))
	if sandbox != null:
		sandbox.queue_free()
	else:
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
