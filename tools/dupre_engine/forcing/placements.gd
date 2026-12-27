extends "res://tools/dupre_supplement.gd"
## Rebuild each recorded turn with its own ordered, owner-checked responses.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null: return {}
	var moves := []
	for turn in item.turns:
		var a := _find(s,turn.move)
		if a == null: return {}
		var played := Desc.descriptor(a)
		played.color = a.color
		played.piece_type = String(s.piece_by_id(a.piece_id).type_id)
		var options := ClassicChessCore.legal_actions(s,s.current_turn).size()
		var events := []
		s = _transition(s,turn.move,turn.choices,events)
		if s == null: return {}
		var picks: Array = events[0].choices
		for i in picks.size():
			if not _require(picks[i].owner == turn.choices[i].owner,"wrong responder"): return {}
			picks[i].erase("owner")
		moves.append({"move":turn.move,"action":played,"selections":picks,"options":options,"next":_position(s)})
	return {"id":label,"line":moves}
