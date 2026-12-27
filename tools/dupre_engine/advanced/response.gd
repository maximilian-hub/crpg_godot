extends RefCounted
## Both the isolated controller and the independent replay observer use the
## same choice functions. A pending choice belongs to its caller, even if
## another side currently controls the primary move.
const Standard := preload("res://scripts/ai/dupre_classic_core_backend.gd")
const Raise := preload("res://tools/dupre_engine/raise/response.gd")
const Split := preload("res://tools/dupre_engine/flight/response.gd")


static func forecast(state: ChessCoreState, choice: ChessCoreChoice):
	match choice.kind:
		&"raise_dead": return Raise.forecast(state, choice)
		&"split": return Split.forecast(state, choice)
	return Standard.policy_option(state, choice)


static func reaction(model: ChessBoardModel, caller: ModelPiece, action: String, targets: Array):
	if targets.is_empty() or caller == null: return null
	if action == "split":
		if not caller is SlimeKing: return null
	elif action == "raise_dead":
		if not caller is NecromancerKing: return null
	else: return null
	var state := model.copy_pending_choice_state()
	if state == null or state.pending_choice == null: return null
	var choice := state.pending_choice
	if choice.kind != StringName(action) or choice.piece_id != caller.piece_id: return null
	if choice.options != targets or not Raise.supported(state): return null
	var answer = forecast(state, choice)
	return answer if answer in targets else null
