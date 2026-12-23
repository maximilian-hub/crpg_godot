extends "res://tools/dupre_native/worker/cpu.gd"
## Offline candidate only. A released pawn can promote outside its owner's
## turn, including when that owner has no executing primary action.
var release_generation := 0


func _invalidate() -> void:
	release_generation += 1
	super._invalidate()


func _release_prompt(pawn: ModelPiece) -> bool:
	if not is_enabled or brain_kind != BrainKind.DUPRE or not is_instance_valid(pawn) or \
			pawn.color != controlled_color or not model.is_piece_active(pawn):
		return false
	var state := model.copy_pending_choice_state()
	if state == null or state.pending_choice.kind != &"promotion" or state.pending_choice.piece_id != pawn.piece_id:
		return false
	# Ordinary promotion replaces the resolution context with action_owner
	# only. Both kinds of release preserve the Slime's ability context.
	var context := state.resolution_context
	if not context.has("wraith_bonus_used") or context.get("action_owner") != state.current_turn:
		return false
	var slime := model.get_king(state.current_turn)
	return slime is SlimeKing and context.get("primary_piece_id", slime.piece_id) == slime.piece_id


func _on_promotion_selection_requested(pawn: ModelPiece, options: Array[StringName]) -> void:
	if not _release_prompt(pawn):
		super._on_promotion_selection_requested(pawn,options)
		return
	if &"queen" in options:
		_answer_release.call_deferred(model,model.pending_promotion,pawn,release_generation,model.position_revision)


func _answer_release(board: ChessBoardModel, prompt: Dictionary, pawn: ModelPiece,
		generation: int, revision: int) -> void:
	if generation != release_generation or not is_inside_tree() or is_queued_for_deletion() or \
			not is_instance_valid(board) or model != board or not board.is_inside_tree() or board.is_queued_for_deletion() or \
			board.position_revision != revision or board.battle_over or not is_same(prompt,board.pending_promotion):
		return
	if _release_prompt(pawn) and prompt.get("pawn") == pawn and &"queen" in prompt.get("options",[]):
		board.submit_promotion_selection(&"queen")
