extends Node

## Render this scene with -- <pairs> [without-insights] to replay the same two
## moves with and without automatic Dupre. All timestamps use wall-clock usec.
const SANDBOX := preload("res://scenes/sandbox/board_sandbox.tscn")
var sandbox: BoardSandbox
var adapter: ChessPresentationAdapter
var recording := false
var events: Array = []
var samples: Array = []
var process_frames := PackedInt64Array()
var moves: Array = []
var tracked := {}

func _ready() -> void:
	call_deferred("_run")

func _mark(label: StringName) -> void:
	if recording: events.append([Time.get_ticks_usec(), label])

func _frame() -> void:
	if recording: process_frames.append(Time.get_ticks_usec())

func _drawn() -> void:
	if not recording: return
	var now := Time.get_ticks_usec()
	var magic := adapter.get_king_magic_controller("white")
	if not magic or not magic.king_aura or magic.king_aura.bindings.is_empty():
		samples.append([now])
		return
	var emitter: ChessSquareEmitter2D = magic.king_aura.bindings[0].emitter
	# Track a particle by reference through its lifetime; a spawn gets a new
	# phase. Sample the floating position before the pixel-art draw rounds it.
	if tracked.is_empty() or tracked.age >= tracked.lifetime or emitter.particles.is_empty():
		tracked = {} if emitter.particles.is_empty() else emitter.particles.back()
	var point: Vector2 = tracked.get("position", Vector2.ZERO)
	var cd := magic.cooldown_presentation
	samples.append([now, emitter.get_instance_id(), emitter.elapsed, emitter.particles.size(),
		tracked.get("phase", -1), tracked.get("age", -1), point.x, point.y,
		emitter.enabled and emitter.continuous_emission_enabled and emitter.is_processing(),
		emitter.power, cd.aura_suppressed, cd.authoritative_count, cd.recharge_pending])

func _committed(piece: ModelPiece, origin: Vector2i, target: Vector2i, presentation: ChessPieceArrivalContext) -> void:
	moves.append([origin, target])
	_mark("move_" + piece.color)
	presentation.aftermath_gate.completed.connect(_mark.bind("animation_done_" + piece.color), CONNECT_ONE_SHOT)

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var pairs := int(args[0]) if not args.is_empty() else 5
	if DisplayServer.get_name() == "headless" or pairs < 1:
		printerr("The handoff trace requires a rendered window and at least one pair.")
		get_tree().quit(1)
		return
	var disabled := "without-insights" in args
	var position := ChessPositionPresets.normal_start()
	for piece in position.pieces:
		if piece.type_id == &"arakne_king":
			piece.current_cooldown = 0
			piece.initial_cooldown_turn_pending = false
			piece.cooldown_reset_pending = false
	get_tree().process_frame.connect(_frame)
	RenderingServer.frame_post_draw.connect(_drawn)
	for run in range(pairs):
		var reply: Array = []
		for mode in ["auto", "human"]:
			sandbox = SANDBOX.instantiate()
			add_child(sandbox)
			adapter = sandbox.get_node("ChessGame/ChessPresentationAdapter")
			sandbox._start_live_from_position(position, "Handoff")
			sandbox.seed_value = 90210
			sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.AUTO if mode == "auto" else ChessCpuPlayer.ExecutionMode.DISABLED)
			sandbox._set_mode(BoardSandbox.Mode.PLAY)
			adapter.presentation_policy.speed = ChessPresentationPolicy.Speed.NORMAL
			var tracker: ChessMatchInsights = sandbox.get_node("ChessGame/LunacyLayer/LunacyUI/MatchInsightsPanel/Tracker")
			if disabled: tracker.configure(null)
			tracker.phase_trace = _mark
			sandbox.handoff_trace = _mark
			var model := sandbox.model
			model.piece_move_committed.connect(_committed)
			model.action_started.connect(func(color): _mark("start_" + color))
			model.turn_changed.connect(func(color): _mark("turn_" + color))
			model.action_finished.connect(_mark.bind("action_finished"))
			model.settled_action_completed.connect(_mark.bind("settled"))
			var cpu := sandbox.game.black_cpu_player
			cpu.decision_trace = _mark
			for warmup in range(90): await get_tree().process_frame
			events.clear()
			process_frames.clear()
			samples.clear()
			moves.clear()
			tracked = {}
			recording = true
			_mark("idle")
			for idle in range(60): await get_tree().process_frame
			_mark("submit_white")
			if not await model.submit_move(model.board[6][4], Vector2i(4, 4)):
				get_tree().quit(1)
				return
			if mode == "auto":
				var deadline := Time.get_ticks_msec() + 20000
				while sandbox.history.entries.size() < 3 and Time.get_ticks_msec() < deadline:
					await get_tree().process_frame
				if moves.size() != 2 or sandbox.history.entries.size() != 3:
					printerr("Expected two settled ordinary moves: ", moves)
					get_tree().quit(1)
					return
				reply = moves[1].duplicate()
			else:
				for idle in range(15): await get_tree().process_frame
				var origin: Vector2i = reply[0]
				if not await model.submit_move(model.board[origin.x][origin.y], reply[1]):
					get_tree().quit(1)
					return
			for tail in range(12): await get_tree().process_frame
			var drain_deadline := Time.get_ticks_msec() + 20000
			while tracker.snapshot().pending_turns > 0:
				if Time.get_ticks_msec() >= drain_deadline:
					printerr("Timed out waiting for the tactical counters to catch up.")
					get_tree().quit(1)
					return
				await get_tree().process_frame
			recording = false
			print("HANDOFF ", JSON.stringify({"run": run, "mode": mode, "moves": moves,
				"without_insights": disabled, "samples": samples, "events": events,
				"process_frames": Array(process_frames)}))
			sandbox.queue_free()
			await get_tree().process_frame
	get_tree().quit()
