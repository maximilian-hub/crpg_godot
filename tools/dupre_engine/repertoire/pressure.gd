extends "res://tools/dupre_engine/lines.gd"
## Count direct attacks separately. A move can have other tactical reasons.


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if not _require(s!=null and normalize_cargo(s),"missing start"): return {}
	var p := s.piece_by_id(item.piece_id)
	if not _require(p!=null and p.color==s.current_turn,"missing actor"): return {}
	var other := "white" if s.current_turn=="black" else "black"
	var attacks := []
	for attacker in ClassicChessCore.attackers(s,p.coordinate,other):
		attacks.append({"piece":attacker.piece_id,"type":attacker.type_id})
	return {"id":item.id,"attacks":attacks}
