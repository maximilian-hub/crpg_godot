extends "res://tools/dupre_engine/arena/retained.gd"
## An edited position can start without a legal action. Check those frames
## separately. Ordinary forced passes are already part of action settlement.


func _grade(item: Dictionary) -> Dictionary:
	var start := _decode(item.position)
	if start == null or not _require(normalize_cargo(start), "invalid cargo"): return {}
	if not _require(not start.battle_over and
			ClassicChessCore.legal_actions(start, start.current_turn).is_empty(), "unexpected pass"): return {}
	var result := ClassicChessCore.resolve_forced_passes(start, false)
	for answer in item.choices:
		if not _require(result.status == PENDING, "extra answer"): return {}
		var choice := result.choice
		var owner := result.state.piece_by_id(choice.piece_id).color
		var option = _option(answer.option)
		if not _require(owner == answer.owner and choice.kind == StringName(answer.kind) and
				option in choice.options, "incorrect response after a pass"): return {}
		result = ClassicChessCore.resolve_choice(result.state, option, false)
	if not _require(result.status == OK_STEP, "incomplete pass"): return {}
	return {"id":item.id, "position":_position(result.state)}
