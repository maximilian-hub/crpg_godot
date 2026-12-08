extends Node

## Run this scene with -- <classic|necro|book|idle> <policy slice usec>
## <decisions> <timed|fixed|complete>. Each TRACE line contains wall-clock microseconds.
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
	if fixture not in ["classic", "necro", "book", "idle"] or budget not in ["timed", "fixed", "complete"] or runs < 1 or threshold <= 0:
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
	sandbox._start_live_from_position(position, "Frame trace")
	sandbox.ai_sides[position.current_turn] = true
	sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.MANUAL)
	sandbox._set_mode(BoardSandbox.Mode.PLAY)
	var cpu: ChessCpuPlayer = sandbox.game.white_cpu_player if position.current_turn == "white" else sandbox.game.black_cpu_player
	for run in range(runs):
		cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
		cpu.set_random_seed(90210)
		var brain := cpu.brain as DupreAiBrain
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
		if fixture == "idle":
			_mark(&"idle")
			await get_tree().create_timer(5.0).timeout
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
		print("TRACE ", JSON.stringify({
			"fixture": fixture, "slice": threshold, "run": run, "budget": budget,
			"renderer": RenderingServer.get_current_rendering_method(),
			"display": DisplayServer.get_name(), "refresh": DisplayServer.screen_get_refresh_rate(),
			"gpu": RenderingServer.get_video_adapter_name(), "window": str(get_window().size),
			"frames": Array(frames), "events": events,
			"action": [thought.action_kind, thought.piece_coordinate, thought.target, thought.path] if thought else [],
			"replies": profile.get("evaluated_reply_count", 0), "fallback": profile.get("fallback_used", false),
			"exact": profile.get("exact_root_candidates", 0), "invalid": profile.get("invalid_root_candidates", 0),
			"book_hit": profile.get("opening_book_hit", false)
		}))
	get_tree().quit()
