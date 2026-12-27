extends "res://tools/dupre_engine/gain/replies.gd"
## Settle a normal, prompt-free book move. Verify it against the pure
## game and every possible direct reply. Keep the public successor in
## the Classic survey for an independent search from the other side.


func _grade(item: Dictionary) -> Dictionary:
	var m: Dictionary = item.candidate.duplicate()
	m.erase("piece_type")
	m.choices = []
	m.color = item.position.current_turn
	m.winner = ""
	m.next = "black" if m.color == "white" else "white"
	var t := super._grade({"id":item.id,"position":item.position,"played":m})
	if t.is_empty(): return {}
	if not _require(t.winner=="" and not t.replies.is_empty(),"uncontested opening"): return {}
	var unsafe := []
	for r in t.replies:
		if not r.grade.safe or r.grade.hp < t.start.hp: unsafe.append(r.move)
	var data := {"id":item.id,"actor":t.actor,"worst":t.worst,"initial":t.start,"after":t.after,
			"count":t.replies.size(),"leaves":t.leaves,"prompts":t.prompts,"unsafe":unsafe}
	if item.deep: data.position = t.public
	return data
