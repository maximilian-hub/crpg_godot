extends RefCounted
class_name ChessCoreChoice

var kind: StringName = &""
var piece_id := ""
var target_piece_id := ""
var action_type: StringName = &""
var sequence := 0
var event_coordinate := Vector2i(-1, -1)
var options: Array = []
var remaining_selections := 1


func copy() -> ChessCoreChoice:
	var result := ChessCoreChoice.new()
	result.kind = kind
	result.piece_id = piece_id
	result.target_piece_id = target_piece_id
	result.action_type = action_type
	result.sequence = sequence
	result.event_coordinate = event_coordinate
	result.options.assign(options)
	result.remaining_selections = remaining_selections
	return result
