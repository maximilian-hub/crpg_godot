extends "res://tools/dupre_engine/gain/replies.gd"
## Return exact witnesses when all friendly choices still fail.
## Leave all other boards out of the transcript. Retain their count.


func _grade(item: Dictionary) -> Dictionary:
	var t := super._grade(item)
	if t.is_empty(): return {}
	var s := _decode(t.settled)
	if not _require(normalize_cargo(s),"cargo"): return {}
	var witnesses := []
	if not s.battle_over:
		var legal := ClassicChessCore.legal_actions(s,s.current_turn)
		if not _require(legal.size()==t.replies.size(),"replies changed"): return {}
		for i in legal.size():
			var r: Dictionary = t.replies[i]
			if r.grade.safe and (not item.fork or r.grade.fork) and \
					-r.grade.covered <= item.exposure: continue
			var a := legal[i]
			var m := Desc.descriptor(a)
			if not _require(r.move==_move(a),"different order"): return {}
			witnesses.append({"index":i,"move":m,"name":r.move,"grade":r.grade,
					"choice_tree":_witness(resolve(s,a))})
	return {"id":item.id,"count":t.replies.size(),"after":t.public,"examples":witnesses}


func _witness(step: ChessCoreStepResult) -> Dictionary:
	var s := step.state
	if step.status==OK_STEP:
		return {"settled":_public(s),"value":_facts(s)}
	var c := s.pending_choice
	var answers := []
	for choice in c.options:
		answers.append({"pick":plain(choice),"reply":_witness(resolve(s,null,choice))})
	return {"owner":s.piece_by_id(c.piece_id).color,"kind":c.kind,"answers":answers}
