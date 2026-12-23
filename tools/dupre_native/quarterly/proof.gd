extends "res://tools/dupre_native/depth/proof.gd"
## Independent two-action win test for the retained grant. Separate success
## with any legal answer from success with the player's actual selection.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	var before := immutable(s)
	own = s.current_turn
	win_required = true
	work = 0
	prompts = 0
	var rows := []
	for a in ClassicChessCore.legal_actions(s,own):
		var child := transition(s,a)
		if child==null: return {}
		var row := {"move":_move(a),"wins":[]}
		if child.pending_choice==null:
			if proves(child,1): row.wins.append("move")
		else:
			if not _require(child.pending_choice.kind==&"movement_type_grant" and
					child.pending_choice.piece_id==a.piece_id,"unexpected grant"): return {}
			for opt in child.pending_choice.options:
				if proves(transition(child,null,opt),1): row.wins.append(String(opt))
		rows.append(row)
	_require(immutable(s)==before,"mutated proof board")
	return {"id":item.id,"rows":rows,"work":work}
