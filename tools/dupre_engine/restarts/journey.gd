extends "res://tools/dupre_native/wraith/pursuit/oracle.gd"
## Replay the submitted actions with events enabled. A Wraith can take
## several steps in one turn or disappear immediately after hitting a target.

func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null or not _require(normalize_cargo(s),"invalid cargo"): return {}
	var result := []
	for play in item.moves:
		var a := _find(s,play)
		if a==null or not _require(a.color==s.current_turn and a.color==play.color,"wrong actor"): return {}
		var step := ClassicChessCore.resolve_action(s,a,true)
		var events := step.events.duplicate()
		for answer in play.choices:
			if not _require(step.status==PENDING,"late prompt"): return {}
			var ch := step.state.pending_choice
			var owner := step.state.piece_by_id(ch.piece_id)
			if not _require(owner!=null and owner.color==answer.owner and String(ch.kind)==answer.kind,"wrong owner"): return {}
			var selected = _option(answer.option)
			if not _require(selected in ch.options,"invalid response"): return {}
			step = ClassicChessCore.resolve_choice(step.state,selected,true)
			events.append_array(step.events)
		if not _require(step.status==OK_STEP and step.state.pending_choice==null,"unresolved prompt"): return {}
		s = step.state
		if not _require(s.battle_result==play.winner and s.current_turn==play.next,"wrong outcome"): return {}
		var records := []
		for event: ChessCoreEvent in events:
			records.append(plain(event.to_dictionary()))
		result.append({"events":records,"settled":_position(s)})
	return {"id":item.id,"turns":result}
