extends "res://tools/dupre_native/wraith/pursuit/oracle.gd"
## Exhaust every legal primary from the supplied public board. Compare
## immediately settled victories only. A pending choice belongs to its owner.
func _grade(item: Dictionary) -> Dictionary:
	var state := _decode(item.position)
	if state == null or not _require(normalize_cargo(state), "cargo"): return {}
	var actor := state.current_turn
	var moves := ClassicChessCore.legal_actions(state, actor)
	var wins := []
	var losses := []
	var prompts := []
	for i in moves.size():
		var step := ClassicChessCore.resolve_action(state, moves[i], false)
		if not _require(step.status in [OK_STEP, PENDING], "unresolved action"): return {}
		if step.status == PENDING:
			prompts.append(i)
		elif step.state.battle_over and step.state.battle_result == actor:
			wins.append(i)
		elif step.state.battle_over and step.state.battle_result in ["white","black"]:
			losses.append(i)
	return {"id":item.id, "legal":plain(moves.map(route)), "wins":wins, "losses":losses, "prompts":prompts}
