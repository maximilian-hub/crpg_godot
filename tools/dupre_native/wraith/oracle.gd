extends "res://tools/dupre_native/slime/oracle.gd"
## Use the same exhaustive branches, rejection checks and silent/loud comparison
## as Slime. A Wraith's turn in the list is part of the state.

func _decode(data: Dictionary) -> ChessCoreState:
	var s := super._decode(data)
	if s != null:
		for entity in s.autonomous_entities:
			if entity.type_id == &"wraith" and entity.custom_state.has("next_move_turn"):
				entity.custom_state.next_move_turn = int(entity.custom_state.next_move_turn)
	return s


func inspect_state(s: ChessCoreState) -> Dictionary:
	var view := super.inspect_state(s)
	var order := s.autonomous_entities.map(func(e): return e.entity_id)
	view.entity_order = order
	if s.pending_choice == null:
		var restored := _decode(view.position)
		if restored != null:
			_require(order == restored.autonomous_entities.map(func(e): return e.entity_id), "summon order changed on reload")
			var legal := ClassicChessCore.legal_actions(restored, restored.current_turn).map(route)
			_require(plain(legal) == view.legal, "legal reply changed on reload")
	return view
