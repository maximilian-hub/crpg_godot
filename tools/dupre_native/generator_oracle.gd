extends "res://tools/dupre_native/rules.gd"
## Synthetic, public positions only. No answers are sent to the C++ generator.


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null: return {}
	if item.has("history_id"):
		# Simulate a stale en-passant claim in an in-memory rules state.
		s.last_move.piece_id = String(item.history_id)
	var before := immutable(s)
	var state := inspect_state(s)
	var actions: Array = state.legal
	state.erase("legal")
	_require(before==immutable(s),"oracle mutated input")
	return {"id":item.id,"state":state,"actions":actions}
