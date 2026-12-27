extends "res://tools/dupre_engine/planning/advance.gd"
## A promotion or a Quarterly choice belongs to the same primary.
## Verify the selected command against the pure legal set and real prompt.
var old_policy := false


func _field(c, piece_id: String, actor: String, owner: String) -> String:
	if owner != actor or c.piece_id != piece_id: return ""
	if c.kind == &"promotion": return "promotion"
	if c.kind == &"movement_type_grant" and not old_policy: return "grant"
	return ""


func replay(s: ChessCoreState, moves: Array) -> Dictionary:
	var turns := []
	for move in moves:
		var actor := s.current_turn
		var command: Dictionary = move.duplicate()
		command.color = actor
		var a := _find(s, command)
		if a == null: return {}
		var step := resolve(s, a)
		if step == null: return {}
		var passes := 0
		var answers := []
		var selected := ""
		while true:
			for event in step.events:
				if event.kind == &"turn_passed": passes += 1
			s = step.state
			if step.status != PENDING: break
			var c := s.pending_choice
			var owner := s.piece_by_id(c.piece_id).color
			var field := _field(c, a.piece_id, actor, owner) if answers.is_empty() else ""
			var option
			if field != "":
				if not _require(move.has(field), "missing "+field): return {}
				selected = field
				option = StringName(move[field])
			else:
				option = Backend.policy_option(s,c)
			if not _require(option in c.options,"unknown choice"): return {}
			answers.append({"kind":c.kind,"owner":owner,"option":plain(option),"searched":field!=""})
			step = resolve(s,null,option)
			if step == null: return {}
		for key in ["promotion","grant"]:
			if not _require(move.has(key)==(selected==key),"unearned "+key): return {}
		turns.append({"actor":actor,"passes":passes,"answers":answers})
	return {"turns":turns,"result":s.battle_result,"score":int(evaluator.score(s,turns.size()))}


# For short tests enumerate without pruning, hints, cache or terminal witness.
# Retain every option, even those that yield identical positions.
func _values(s: ChessCoreState, left: int, ply: int, roots: Array) -> int:
	if left == 0 or s.battle_over: return int(evaluator.score(s,ply))
	var values := []
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		var step := resolve(s,a)
		if step == null: return 0
		var field := ""
		var options := [null]
		if step.status == PENDING:
			var c := step.state.pending_choice
			field = _field(c,a.piece_id,s.current_turn,step.state.piece_by_id(c.piece_id).color)
			if field != "": options.assign(c.options)
		var scores := []
		for pick in options:
			var next := step
			if field != "": next = resolve(next.state,null,pick)
			while next != null and next.status == PENDING:
				next = resolve(next.state,null,Backend.policy_option(next.state,next.state.pending_choice))
			if next == null: return 0
			var value := _values(next.state,left-1,ply+1,roots)
			scores.append(value)
			values.append(value)
		if ply == 0:
			roots.append({"action":plain(Desc.descriptor(a)),"field":field,"options":plain(options),"scores":scores})
	if not _require(not values.is_empty(),"unresolved node"): return 0
	return int(values.max() if s.current_turn==evaluator.perspective else values.min())


func _grade(item: Dictionary) -> Dictionary:
	old_policy = item.get("old",false)
	if not item.has("full"): return super._grade(item)
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s),"invalid cargo"): return {}
	var before := immutable(s)
	evaluator = Estimate.new()
	evaluator.perspective = s.current_turn
	evaluator.terminal_distance = true
	evaluator.cost = 50
	work = 0
	observations.clear()
	var roots := []
	var value := _values(s,int(item.full),0,roots)
	_require(immutable(s)==before,"mutated position")
	return {"id":item.id,"value":value,"roots":roots,"work":work}
