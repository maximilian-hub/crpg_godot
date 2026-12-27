extends "res://tools/dupre_native/wraith/play/oracle.gd"
## Exhaust all actual answers. The actor controlling each choice can use the
## best outcome for that side. A terminal draw is survival for this check.
var total_replies := 0
var choices := 0


func survives(s: ChessCoreState, moved: bool) -> bool:
	var actor: String = evaluator.perspective
	if s.battle_over: return s.battle_result in [actor, "draw"]
	var outcomes_seen := []
	var owner := s.current_turn
	if s.pending_choice:
		var choice := s.pending_choice
		owner = s.piece_by_id(choice.piece_id).color
		for pick in choice.options:
			var step := resolve(s, null, pick)
			if step == null: return false
			choices += 1
			outcomes_seen.append(survives(step.state, moved))
	elif moved or owner == actor:
		return true
	else:
		for answer in ClassicChessCore.legal_actions(s, owner):
			var step := resolve(s, answer)
			if step == null: return false
			total_replies += 1
			outcomes_seen.append(survives(step.state, true))
	if not _require(not outcomes_seen.is_empty(), "no continuation"): return false
	return true in outcomes_seen if owner == actor else false not in outcomes_seen


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s), "invalid cargo"): return {}
	var before := immutable(s)
	work = 0
	total_replies = 0
	choices = 0
	evaluator.perspective = s.current_turn
	var actions := []
	for action in ClassicChessCore.legal_actions(s, s.current_turn):
		var step := resolve(s, action)
		if step == null: return {}
		actions.append({"action":plain(route(action)), "survives":survives(step.state, false),
				"winner":step.state.battle_result})
	_require(before == immutable(s), "root changed")
	return {"id":label, "actions":actions, "replies":total_replies, "choices":choices, "work":work}
