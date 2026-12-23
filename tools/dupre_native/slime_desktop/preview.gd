extends "res://tools/dupre_preview/preview.gd"
## Desktop candidate. Keep the normal sandbox and the installed preview independent.
var choice_side := ""
var choice_label := ""


func _ready() -> void:
	super._ready()
	model.reaction_selection_requested.connect(_on_prompt)
	model.promotion_selection_requested.connect(func(pawn, _options): _track(pawn.color, "Promotion"))
	model.movement_type_selection_requested.connect(func(king, _piece, _options): _track(king.color, "Grant movement"))


func _track(side: String, label_text: String) -> void:
	choice_side = side
	choice_label = label_text
	_refresh_control_states()


func _on_prompt(caller: ModelPiece, kind: String, _targets: Array) -> void:
	_track(caller.color, kind.capitalize())
	# Step executes only the mover. Another CPU may own the reaction, or
	# the mover may already have returned while waiting for another owner.
	var cpu: TestCpu = workers[caller.color]
	if ai_mode == ChessCpuPlayer.ExecutionMode.MANUAL and cpu.is_enabled and cpu.executing == null:
		_respond.call_deferred(cpu, model, model.pending_reaction, model.position_revision, cpu.release_generation)


func _respond(cpu: TestCpu, board: ChessBoardModel, prompt: Dictionary, revision: int, generation: int) -> void:
	if not is_inside_tree() or is_queued_for_deletion() or replay_mode or mode != Mode.PLAY: return
	if not is_instance_valid(cpu) or cpu.release_generation != generation or cpu.executing != null or \
			cpu.execution_mode != ChessCpuPlayer.ExecutionMode.MANUAL or not cpu._owns_prompt(board) or \
			board.position_revision != revision or not is_same(prompt, board.pending_reaction): return
	# One answer only. A second placement gets its own prompt and guards.
	await cpu._take_reaction()


func _on_authoritative_selection_committed(kind: StringName, option: Variant) -> void:
	super._on_authoritative_selection_committed(kind, option)
	if replay_mode or replay_analysis_running or choice_side.is_empty(): return
	# The model clears the prompt before this signal. Remember the side at
	# request time but identify its controller only when it actually commits.
	var answer := pending_selections.back() as Dictionary
	answer.owner = choice_side
	if game_controller.is_player_controlled(choice_side):
		answer.controller = "human"
	elif workers[choice_side].is_enabled:
		answer.controller = "dupre_experimental"
	else:
		answer.controller = regular[choice_side].get_brain_name()
	choice_side = ""
	choice_label = ""


func _refresh_control_states() -> void:
	super._refresh_control_states()
	if not is_inside_tree() or is_queued_for_deletion() or not is_instance_valid(summary): return
	if not replay_mode and not choice_side.is_empty() and game_controller.is_player_controlled(choice_side) and \
			(model.has_pending_reaction() or not model.pending_promotion.is_empty() or not model.pending_movement_type_grant.is_empty()):
		summary.text = "%s · %s" % [choice_side.capitalize(), choice_label]
