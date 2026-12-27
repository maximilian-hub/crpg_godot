extends "res://tools/dupre_supplement.gd"
## Build quiet positions without consulting either opponent or using saved games.


func _grade(item: Dictionary) -> Dictionary:
	var start := _decode(item.position)
	if start==null: return {}
	var line := []
	var state := _line(start,item.moves,line)
	if state==null: return {}
	_require(line.size()==16 and state.pieces.size()==32 and state.current_turn=="white" and
			not state.battle_over and state.pending_choice==null and state.autonomous_entities.is_empty(),
			"invalid quiet position")
	_require(start.random_states==state.random_states,"unexpected random event")
	var attacked := []
	for piece in state.pieces:
		var enemy := "black" if piece.color=="white" else "white"
		if not ClassicChessCore.attackers(state,piece.coordinate,enemy).is_empty():
			attacked.append(_square(piece.coordinate))
	return {"id":item.id,"position":_position(state),"moves":line,"attacked":attacked}
