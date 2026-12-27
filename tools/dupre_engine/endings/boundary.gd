extends "res://tools/dupre_engine/grants/lines.gd"
## Exhaust the real game, including every promotion. Export the exact
## position at the boundary for the independent, uncompressed table.
var choices_seen := 0


func _assessment(s: ChessCoreState, ply: int) -> Dictionary:
	var row := {"estimate":int(evaluator.score(s,ply)), "actor":s.current_turn, "result":s.battle_result}
	if not s.battle_over and s.pieces.size()<=3: row.position = _position(s)
	return row


func _routes(s: ChessCoreState, ply: int) -> Array:
	var rows := []
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		var step := resolve(s,a)
		if step==null: return []
		var options := [null]
		if step.status==PENDING:
			var c := step.state.pending_choice
			if not _require(c.kind==&"promotion" and c.options.size()==4 and c.piece_id==a.piece_id,
					"Unexpected prompt in Classic position"): return []
			options.assign(c.options)
			choices_seen += 1
		for option in options:
			var completed := step if option==null else resolve(step.state,null,option)
			if not _require(completed!=null and completed.status==OK_STEP,"Incomplete action"): return []
			var child := completed.state
			var row := _assessment(child,ply+1)
			if ply==0:
				row.action = plain(Desc.descriptor(a))
				if option!=null: row.action.promotion = String(option)
				if not child.battle_over: row.replies = _routes(child,ply+1)
			rows.append(row)
	_require(not rows.is_empty(),"Missing legal actions")
	return rows


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null or not _require(s.pieces.size()==4,"Expected four pieces"): return {}
	var before := immutable(s)
	evaluator = Estimate.new()
	evaluator.perspective = s.current_turn
	evaluator.terminal_distance = true
	evaluator.cost = 50
	work = 0
	choices_seen = 0
	observations.clear()
	var rows := _routes(s,0)
	_require(before==immutable(s),"Root mutated")
	return {"id":item.id,"roots":rows,"prompts":choices_seen,"work":work}
