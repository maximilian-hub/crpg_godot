extends SceneTree
## Exercises real layout initialization, brain replacements and per-army limits.
var failures := []

func _initialize() -> void:
	call_deferred("_run")

func shared(brain: DupreAiBrain) -> bool:
	return brain != null and brain.pair_collateral_screen and brain.attack_query_probe != null and brain.attack_query_probe.mode == DupreClassicCoreBackend.AttackProbe.Mode.MASK and not brain.attack_query_probe.measure

func check_armies(sandbox: BoardSandbox, stage: String) -> void:
	var white := sandbox.game.white_cpu_player.brain as DupreAiBrain
	var black := sandbox.game.black_cpu_player.brain as DupreAiBrain
	if not shared(white) or not shared(black):
		failures.append(stage + ": playing configuration")
		return
	if white.attack_query_probe == black.attack_query_probe:
		failures.append(stage + ": shared mutable probe")
	if white.think_budget_msec != 13500 or white.max_reply_leaves != -1 or black.think_budget_msec != -1 or black.max_reply_leaves != LeMayAiBrain.DEFAULT_MAX_REPLY_LEAVES:
		failures.append(stage + ": limits")

func _run() -> void:
	if not shared(DupreAiBrain.new(null)): failures.append("standalone defaults")
	for mobile in [false,true]:
		var sandbox: BoardSandbox = preload("res://scenes/sandbox/board_sandbox.tscn").instantiate()
		sandbox.force_mobile_layout_for_testing = mobile
		root.add_child(sandbox)
		if sandbox.mobile_layout != mobile: failures.append("layout setup")
		sandbox.ai_brains = {"white":ChessCpuPlayer.BrainKind.DUPRE,"black":ChessCpuPlayer.BrainKind.DUPRE}
		sandbox.dupre_settings.white.think_seconds = 13.5
		sandbox.dupre_settings.white.unlimited_replies = true
		sandbox.dupre_settings.black.unlimited_time = true
		sandbox._apply_ai_configuration()
		check_armies(sandbox, "initial")
		sandbox._start_live_from_position(ChessPositionPresets.debug_layout(), "Replacement")
		check_armies(sandbox, "replacement")
		var revision := sandbox.model.position_revision
		sandbox.reset()
		if sandbox.model.position_revision == revision: failures.append("reset did not load")
		check_armies(sandbox, "reset")
		for kind in [ChessCpuPlayer.BrainKind.RYCK,ChessCpuPlayer.BrainKind.LEMAY]:
			sandbox.ai_brains.white = kind
			sandbox._apply_ai_configuration()
			if sandbox.game.white_cpu_player.brain is DupreAiBrain: failures.append("switch out")
			sandbox.ai_brains.white = ChessCpuPlayer.BrainKind.DUPRE
			sandbox._apply_ai_configuration()
			check_armies(sandbox, "switch back")
		sandbox.queue_free()
		await process_frame
	if failures: printerr(failures)
	print("DUPRE SHARED DEFAULTS: ", "PASS" if failures.is_empty() else "FAIL")
	quit(0 if failures.is_empty() else 1)
