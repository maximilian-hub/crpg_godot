extends Node

## Run with -- <classic|necro|necro42|cannon|quarterly50|book|idle> <policy slice usec>
## <decisions> <timed|fixed|complete> [breadth|incumbent] [bounds-off|bounds-on|cycle] [default|batch-cycle|summon-cycle|view-cycle|leaf-cycle|rescue-cycle|attack-flat-cycle|attack-mask-cycle].
const SANDBOX := preload("res://scenes/sandbox/board_sandbox.tscn")
const MATCH := "res://saved_matches/android_player_minotaur_v_dupre_necro_quickloss.crpggame"

var events: Array = []
var frames := PackedInt64Array()
var recording := false

func _ready() -> void:
	call_deferred("_run")

func _frame() -> void:
	if recording: frames.append(Time.get_ticks_usec())

func _mark(label: StringName) -> void:
	events.append([Time.get_ticks_usec(), label])

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var fixture := args[0] if args.size() else "classic"
	var threshold := int(args[1]) if args.size() > 1 else LeMayAiBrain.DEFAULT_COMPUTE_SLICE_USEC
	var runs := int(args[2]) if args.size() > 2 else 1
	var budget := args[3] if args.size() > 3 else "timed"
	var completion := args[4] if args.size() > 4 else "breadth"
	var bounds := args[5] if args.size() > 5 else "bounds-off"
	var batching := args[6] if args.size() > 6 else "default"
	var leaf_tail := "leaf-tail" in args
	if leaf_tail and (fixture != "wraith42" or batching != "pair-cycle"):
		printerr("leaf-tail expects wraith42 pair-cycle")
		get_tree().quit(1)
		return
	if batching not in ["default", "batch-cycle", "summon-cycle","view-cycle","leaf-cycle","rescue-cycle","pair-cycle","attack-flat-cycle","attack-mask-cycle","defaults-cycle"] or (batching != "default" and (bounds == "cycle" or fixture == "idle" or budget != "timed")):
		printerr("An ordering comparison needs one fixed cutoff setting and a timed position")
		get_tree().quit(1)
		return
	if fixture not in ["classic", "necro","necro42", "cannon","quarterly50","wraith42", "book", "idle"] or budget not in ["timed", "fixed", "complete"] or completion not in ["breadth", "incumbent"] or bounds not in ["bounds-off", "bounds-on", "cycle"] or runs < 1 or threshold <= 0 or (bounds == "cycle" and (budget != "timed" or fixture == "idle")):
		printerr("Invalid frame benchmark arguments: ", args)
		get_tree().quit(1)
		return
	var sandbox: BoardSandbox = SANDBOX.instantiate()
	add_child(sandbox)
	get_tree().process_frame.connect(_frame)
	var position := ChessPositionPresets.normal_start()
	for index in range(position.pieces.size()):
		var piece := position.pieces[index]
		if String(piece.type_id).ends_with("_king"):
			position.pieces[index] = ClassicKing.new(piece.color, piece.coordinate).capture_piece_state()
	if fixture == "necro":
		var data = JSON.parse_string(FileAccess.get_file_as_string(MATCH))
		if data == null:
			printerr("Missing saved match ", MATCH)
			get_tree().quit(1)
			return
		position = ChessPositionCodec.from_dictionary(data.frames[10].position).position
	elif fixture == "wraith42":
		position = ChessPositionCodec.from_json(FileAccess.get_file_as_string("res://tests/fixtures/dupre_replay/wraith_collateral_frame42.json")).position
	elif fixture in ["cannon","quarterly50","necro42"]:
		# Same position as the headless mixed-king fixture; this frame-pacing
		# probe uses its own fixed seed and fresh brain, not a historical replay.
		var packed := FileAccess.get_file_as_bytes("res://tests/fixtures/dupre_completion/%s.json.gz" % fixture)
		var data = JSON.parse_string(packed.decompress_dynamic(4194304, FileAccess.COMPRESSION_GZIP).get_string_from_utf8())
		if not data is Dictionary or not data.has("position"):
			printerr("Invalid frame-trace fixture: ",fixture)
			get_tree().quit(1)
			return
		position = ChessPositionCodec.from_dictionary(data.position).position
	sandbox._start_live_from_position(position, "Frame trace")
	sandbox.ai_sides[position.current_turn] = true
	sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.MANUAL)
	sandbox._set_mode(BoardSandbox.Mode.PLAY)
	var cpu: ChessCpuPlayer = sandbox.game.white_cpu_player if position.current_turn == "white" else sandbox.game.black_cpu_player
	for run in range(runs):
		# Latin square: each arm runs first, second and third in the same scene.
		var arm := str(["idle", "bounds-off", "bounds-on"][(run % 3 + floori(run / 3.0)) % 3]) if bounds == "cycle" else bounds
		var batch_arm := str(["idle", "sync", "batched"][(run % 3 + floori(run / 3.0)) % 3]) if batching == "batch-cycle" else "default"
		var summon_arm := str(["idle","reference","reuse"][(run % 3 + floori(run / 3.0)) % 3]) if batching == "summon-cycle" else "default"
		var view_arm := str(["idle","reference","reuse"][(run % 3 + floori(run / 3.0)) % 3]) if batching == "view-cycle" else "default"
		var leaf_arm := str(["idle","full","compact"][(run % 3 + floori(run / 3.0)) % 3]) if batching == "leaf-cycle" else "default"
		var attack_arm := "default"
		if batching in ["attack-flat-cycle","attack-mask-cycle"]:
			attack_arm = ["idle","off",batching.get_slice("-",1)][(run % 3 + floori(run / 3.0)) % 3]
		cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
		cpu.set_random_seed(90210)
		var brain := cpu.brain as DupreAiBrain
		# Reproduce the former desktop setup after construction. Alternate
		# reference/current/current/reference; both use the same search code.
		var explicit_desktop := batching == "defaults-cycle" and run % 4 in [0,3]
		if explicit_desktop:
			brain.pair_collateral_screen = true
			brain.attack_query_probe = DupreClassicCoreBackend.AttackProbe.new(DupreClassicCoreBackend.AttackProbe.Mode.MASK)
		if batching.begins_with("attack-"): brain.attack_query_probe = null # Actual scan reference.
		if attack_arm in ["flat","mask"]:
			brain.attack_query_probe = DupreClassicCoreBackend.AttackProbe.new(DupreClassicCoreBackend.AttackProbe.Mode.FLAT if attack_arm == "flat" else DupreClassicCoreBackend.AttackProbe.Mode.MASK)
		if batching.begins_with("attack-"): brain.think_budget_msec = 7000
		if batching == "rescue-cycle": brain.collateral_rescue_enabled = run % 4 in [1,2]
		if batching == "pair-cycle":
			brain.pair_collateral_screen = run % 4 in [1,2]
			if "reverse-pair" in args: brain.pair_collateral_screen = not brain.pair_collateral_screen
			brain.think_budget_msec = 7000
		var tail_profile
		if leaf_tail:
			tail_profile = preload("res://tools/dupre_leaf_tail_probe.gd").new()
			brain.leaf_profile = tail_profile
		if batch_arm == "sync": brain.reply_classification_batch_size = 0
		brain.reuse_summon_reply_facts = summon_arm != "reference"
		brain.reuse_king_threat_view = view_arm != "reference"
		if batching == "leaf-cycle": brain.compact_leaf_actions = leaf_arm == "compact"
		brain.quiescence_bounds_enabled = arm == "bounds-on"
		brain.completion_schedule = DupreAiBrain.CompletionSchedule.ESTABLISH_INCUMBENT if completion == "incumbent" else DupreAiBrain.CompletionSchedule.BREADTH_FIRST
		brain.max_book_moves = 7 if fixture == "book" else 0
		brain.policy_slice_usec = threshold
		if budget != "timed":
			brain.think_budget_msec = -1
			brain.max_reply_leaves = 48 if budget == "fixed" else -1
		for warmup in range(12): await get_tree().process_frame
		events.clear()
		frames.clear()
		recording = true
		await get_tree().process_frame
		await get_tree().process_frame
		var thought
		if fixture == "idle" or arm == "idle" or batch_arm == "idle" or summon_arm == "idle" or view_arm == "idle" or leaf_arm == "idle" or attack_arm == "idle":
			_mark(&"idle")
			await get_tree().create_timer(7.0 if attack_arm == "idle" else 5.0).timeout
		else:
			cpu.decision_trace = _mark
			thought = await cpu.think()
			cpu.decision_trace = Callable()
			if thought == null:
				printerr("Fixture produced no thought")
				get_tree().quit(1)
				return
		_mark(&"done")
		await get_tree().process_frame
		await get_tree().process_frame
		recording = false
		var profile := brain.get_last_profile()
		var selected: Dictionary = {}
		if thought:
			for row in thought.candidates:
				if row.selected:
					selected = row
					break
		if tail_profile != null: print("LEAVES ", JSON.stringify({"run":run,"data":tail_profile.report()}))
		print("TRACE ", JSON.stringify({
			"fixture": fixture, "slice": threshold, "run": run, "budget": budget, "completion": completion,
			"bounds": arm, "bounded_replies": profile.get("bounded_reply_count", 0),
			"batch_arm": batch_arm, "batch_size": brain.reply_classification_batch_size,
			"summon_arm": summon_arm,
			"view_arm": view_arm,
			"leaf_arm": leaf_arm,
			"attack_arm": attack_arm, "budget_msec":brain.think_budget_msec,
			"explicit_desktop_reference": explicit_desktop,
			"collateral_rescue": brain.collateral_rescue_enabled,
			"pair_screen": brain.pair_collateral_screen, "attack_masks":brain.attack_query_probe != null and brain.attack_query_probe.mode == DupreClassicCoreBackend.AttackProbe.Mode.MASK,
			"selected_rescue_clock_stop": selected.get("rescue_clock_stop", false),
			"selected_avoided_collateral": selected.has("avoided_collateral"),
			"renderer": RenderingServer.get_current_rendering_method(),
			"display": DisplayServer.get_name(), "refresh": DisplayServer.screen_get_refresh_rate(),
			"gpu": RenderingServer.get_video_adapter_name(), "window": str(get_window().size),
			"frames": Array(frames), "events": events,
			"action": [thought.action_kind, thought.piece_coordinate, thought.target, thought.path] if thought else [],
			"replies": profile.get("evaluated_reply_count", 0), "fallback": profile.get("fallback_used", false),
			"covered": profile.get("covered_reply_count",0),
			"exact": profile.get("exact_root_candidates", 0), "invalid": profile.get("invalid_root_candidates", 0),
			"book_hit": profile.get("opening_book_hit", false)
		}))
	get_tree().quit()
