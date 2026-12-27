extends "res://tools/dupre_native/wraith/play/oracle.gd"
## Re-evaluate the search line with Godot's independent movement and damage.
const Horizon := preload("res://tools/dupre_native/wraith/horizon/lines.gd")

class Estimate extends Horizon.Estimate:
	func exposed(s: ChessCoreState, entity, king: ChessCorePiece) -> bool:
		# The ordinary-step estimate cannot bound a future Charge.
		if king.type_id == &"minotaur_king" and (s.current_turn != entity.owner_color
				or s.global_turn_number < entity.custom_state.next_move_turn):
			return false
		return super.exposed(s, entity, king)


func _grade(item: Dictionary) -> Dictionary:
	var estimate := Estimate.new()
	estimate.cost = int(item.cost)
	evaluator = estimate
	return super._grade(item)
