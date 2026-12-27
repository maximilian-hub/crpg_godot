extends "res://tools/dupre_native/wraith/play/oracle.gd"
## Start from the real settled board. Check all enemy options after the
## committed action, including every possible answer to nested prompts.

func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s), "invalid cargo"): return {}
	var before := immutable(s)
	evaluator.perspective = item.actor
	work = 0
	var result := {"id":item.id, "winner":s.battle_result, "next":s.current_turn,
		"terminal":s.battle_over, "attacks":[], "work":0}
	if s.battle_over or s.current_turn == item.actor:
		return result
	for action in ClassicChessCore.legal_actions(s, s.current_turn):
		var step := resolve(s, action)
		if step == null: return {}
		var counts := {"move":plain(route(action)), "answers":0, "losses":0, "captures":0}
		outcomes(step.state, "", counts)
		counts.erase("captures")
		if not _require(counts.answers > 0, "unresolved reply"): return {}
		result.attacks.append(counts)
	if not _require(not result.attacks.is_empty() and immutable(s) == before, "unresolved board"): return {}
	result.work = work
	return result
