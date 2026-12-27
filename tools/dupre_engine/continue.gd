extends "res://tools/dupre_native/wraith/pursuit/oracle.gd"
## Advance only the specified moves through the authoritative core and return
## the new public position. A new call to the player has no access to this line.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s), "invalid cargo"): return {}
	var transcript := []
	for move in item.moves:
		var picks: Array = move.get("choices", []) if move is Dictionary else []
		s = _transition(s, move, picks, transcript)
		if s == null: return {}
	return {"id":label, "position":_position(s), "transcript":transcript}
