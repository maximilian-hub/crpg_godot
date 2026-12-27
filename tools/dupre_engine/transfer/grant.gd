extends "res://tools/dupre_engine/lines.gd"
## Separate the ability target from the choice made after that primary.

func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s),"invalid cargo"): return {}
	var before := immutable(s)
	var turns := []
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		var row := {"move":plain(Desc.descriptor(a)), "options":[]}
		var step := resolve(s,a)
		if step == null: return {}
		if step.status == PENDING:
			var c := step.state.pending_choice
			if not _require(c.kind==&"movement_type_grant" and
					step.state.piece_by_id(c.piece_id).color==s.current_turn,"unanticipated response"): return {}
			row.policy = plain(Backend.policy_option(step.state,c))
			for option in c.options:
				var after := resolve(step.state,null,option)
				if after==null or not _require(after.status==OK_STEP,"further responses"): return {}
				row.options.append({"answer":plain(option), "position":_position(after.state)})
		else:
			row.options.append({"answer":"", "position":_position(step.state)})
		turns.append(row)
	_require(before==immutable(s),"mutated source")
	return {"id":item.id,"actions":turns}
