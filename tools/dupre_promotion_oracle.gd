extends "res://tools/dupre_supplement.gd"
## Independent two-action census for the six small Classic boards.
## No evaluation, move ordering, automatic choice policy or search shortcuts.

func outcomes(s: ChessCoreState) -> Array:
	var rows := []
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		var step := ClassicChessCore.resolve_action(s,a,false)
		var options := [null]
		if step.status == PENDING:
			if not _require(step.choice.kind==&"promotion" and step.choice.piece_id==a.piece_id,
					"unexpected prompt in Classic oracle"): return []
			options.assign(step.choice.options)
		for option in options:
			var end := step if option==null else ClassicChessCore.resolve_choice(step.state,option,false)
			if not _require(end.status==OK_STEP and end.state.random_states==s.random_states,
					"unsettled or random oracle branch"): return []
			var action := Desc.descriptor(a)
			action["choices"] = [] if option==null else [{"kind":"promotion","option":option,"owner":a.color}]
			rows.append({"action":action,"state":end.state})
	return rows


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	var actor := s.current_turn
	var roots := []
	var count := 0
	for outcome in outcomes(s):
		var after: ChessCoreState = outcome.state
		var retained := after.current_turn==actor
		if not _require(not after.battle_over,"unexpected immediate terminal"): return {}
		var replies := outcomes(after)
		_require(not replies.is_empty(),"missing second action")
		var wins := []
		var losses := []
		for reply in replies:
			var end: ChessCoreState = reply.state
			if not end.battle_over or end.battle_result=="draw": continue
			if end.battle_result==actor: wins.append(reply.action)
			else: losses.append(reply.action)
		count += replies.size()
		roots.append({"action":outcome.action,"actor":after.current_turn,"replies":replies.size(),
			"wins":wins,"losses":losses,
			"winning":not wins.is_empty() if retained else wins.size()==replies.size(),
			"safe":losses.size()<replies.size() if retained else losses.is_empty()})
	return {"id":item.id,"side":actor,"roots":roots,"followups":count}
