extends "res://tools/dupre_native/slime/oracle.gd"
## Keep the first turn's original state, piece order and history when the
## impact is delayed. Branch every answer to the specified final command.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s), "invalid cargo"): return {}
	for entity in s.autonomous_entities:
		entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	var steps := []
	var initial := inspect_state(s)
	for i in item.moves.size():
		var move: Dictionary = item.moves[i]
		var a := _find(s, move)
		if a == null: return {}
		if i == item.moves.size()-1:
			steps.append(expand(s, a))
		else:
			s = advance(s, a, null, steps)
			if s == null or not _require(s.pending_choice == null, "interrupted prefix"): return {}
	return {"id":item.id, "state":initial, "steps":steps}
