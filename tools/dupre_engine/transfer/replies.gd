extends "res://tools/dupre_engine/lines.gd"
## Untimed. Keep full route identity and the state after actual choices.
## Stage a different spoiler without passing the forecast to a controller.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null or not _require(normalize_cargo(s),"invalid cargo"): return {}
	var before := immutable(s)
	var actions := ClassicChessCore.legal_actions(s,s.current_turn)
	var rows := []
	for i in actions.size():
		var a := actions[i]
		var m: Dictionary = plain(Desc.descriptor(a))
		if item.has("index"):
			if Audit.matches(item.index,m):
				rows.append({"index":i,"move":m})
			continue
		if item.has("except") and Audit.matches(item.except,m): continue
		var options := []
		var step := resolve(s,a)
		if step==null: return {}
		while step.status==PENDING:
			var c := step.state.pending_choice
			var owner := step.state.piece_by_id(c.piece_id).color
			var option = Backend.policy_option(step.state,c)
			if not _require(option!=null,"unanswered choice"): return {}
			options.append({"owner":owner,"kind":c.kind,"option":plain(option)})
			step = resolve(step.state,null,option)
			if step==null: return {}
		if step.state.battle_over or step.state.current_turn==s.current_turn: continue
		rows.append({"index":i,"move":m,"choices":options,"position":_position(step.state)})
	_require(immutable(s)==before,"mutated source")
	return {"id":item.id,"rows":rows}
