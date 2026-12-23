extends "res://tools/dupre_native/wraith/oracle.gd"
## Like next_move_turn, landing_turn is an integer in a live game.
## JSON parses the untyped custom dictionary as floats.
func _decode(data: Dictionary) -> ChessCoreState:
	var state := super._decode(data)
	if state != null:
		for entity in state.autonomous_entities:
			if entity.type_id == &"arc_mortar":
				entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	return state
