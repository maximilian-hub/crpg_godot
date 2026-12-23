extends "res://tools/dupre_danger_probe.gd"
## Untimed only. Recheck every claimed finish in the small-board searches,
## including losing alternatives which do not appear in the chosen forecast.

class AuditLadder extends DangerLadder:
	var confirmed := 0

	func witness(s: ChessCoreState,ply: int) -> Dictionary:
		var answer := super.witness(s,ply)
		if answer.is_empty(): return {}
		# Regenerate independently of the geometry and damage filters.
		var actions := ClassicChessCore.legal_actions(s,s.current_turn)
		var matches := 0
		for a in actions:
			if Desc.descriptor(a)!=answer.line[0]: continue
			matches += 1
			var step := ClassicChessCore.resolve_action(s,a,false)
			if step.status==OK_STEP and step.state.random_states==s.random_states and \
					step.state.battle_over and step.state.battle_result==s.current_turn and \
					answer.value==(999996 if perspective==s.current_turn else -999996):
				confirmed += 1
		if matches!=1: stop = "ambiguous_witness"
		return answer

	func run(s: ChessCoreState) -> Dictionary:
		var result := super.run(s)
		result["confirmed"] = confirmed
		return result


func _new_search() -> PromotionLadder:
	var e := AuditLadder.new()
	e.depth_limit = depth
	e.charge_all_choices = true
	e.verify_immediate = true
	e.inspect_danger = true
	return e


func refute(start: ChessCoreState,root_move: Dictionary,setup: String) -> Dictionary:
	var line := []
	var child := _transition(start,root_move,root_move.choices,line)
	if child==null: return {}
	var after := _transition(child,setup,[],line)
	if after==null: return {}
	var result := {"line":line,"answers":[]}
	if after.battle_over:
		_require(after.battle_result==child.current_turn,"refutation did not win")
		return result
	if not _require(after.current_turn==start.current_turn,"defender did not receive the turn"): return {}
	var defenses := ClassicChessCore.legal_actions(after,after.current_turn)
	_require(not defenses.is_empty(),"no legal defenses")
	for defense in defenses:
		var step := ClassicChessCore.resolve_action(after,defense,false)
		if not _require(step.status==OK_STEP and not step.state.battle_over and
				step.state.current_turn==child.current_turn,"unexpected defense outcome"): return {}
		var kill := ""
		for response in ClassicChessCore.legal_actions(step.state,step.state.current_turn):
			var end := ClassicChessCore.resolve_action(step.state,response,false)
			if not _require(end.status==OK_STEP and end.state.random_states==start.random_states,
					"conditional continuation"): return {}
			if end.state.battle_over and end.state.battle_result==child.current_turn:
				kill = _move(response)
				break
		_require(not kill.is_empty(),"a defense held")
		result.answers.append([_move(defense),kill])
	return result


func _play(item: Dictionary) -> Dictionary:
	var state := _decode(item.position)
	var failures := {}
	for bad in item.losses:
		failures[bad.key] = refute(state,bad.played,bad.setup)
	var request := item.duplicate()
	request.erase("losses")
	var row := await super._play(request)
	return {"id":item.id,"replay":row,"refutations":failures}
