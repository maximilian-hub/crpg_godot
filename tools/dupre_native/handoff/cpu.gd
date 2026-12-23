extends "res://tools/dupre_native/slime/cpu.gd"
## Offline controller. Every Split placement receives a fresh prompt dictionary,
## even if both placements use the same sequence number and target square.


func _on_reaction_selection_requested(caller: ModelPiece, _kind: String, _targets: Array) -> void:
	if execution_mode != ExecutionMode.AUTO or caller.color != controlled_color: return
	_answer_reaction.call_deferred(model,model.pending_reaction,release_generation,model.position_revision)


func _owns_prompt(board: ChessBoardModel) -> bool:
	return is_inside_tree() and not is_queued_for_deletion() and is_enabled and \
			is_instance_valid(board) and board == model and board.is_inside_tree() and \
			not board.is_queued_for_deletion() and not board.battle_over and board.has_pending_reaction()


func _answer_reaction(board: ChessBoardModel, prompt: Dictionary, generation: int, revision: int) -> void:
	if generation != release_generation or execution_mode != ExecutionMode.AUTO or not _owns_prompt(board) or \
			revision != board.position_revision or not is_same(prompt,board.pending_reaction): return
	# The base method checks the current caller and uses the normal reaction policy.
	await super._take_reaction()


func _resolve_manual_reactions() -> void:
	# The other side can be explicitly asked to respond without a primary.
	# For our own primary, a signal can cancel the ticket before this loop starts.
	var generation := release_generation
	var board := model
	var request := executing
	while generation == release_generation and request == executing and (not request or not request.cancelled) and \
			execution_mode == ExecutionMode.MANUAL and _owns_prompt(board):
		var prompt := model.get_pending_reaction()
		var caller: ModelPiece = prompt.get("calling_piece")
		var targets: Array = prompt.get("targets",[])
		if not is_instance_valid(caller) or caller.color != controlled_color or targets.is_empty(): return
		if not await model.submit_reaction_selection(_choose_reaction_target(caller,targets)): return
