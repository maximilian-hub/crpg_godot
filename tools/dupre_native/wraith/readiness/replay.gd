extends "res://tools/dupre_native/wraith/play/oracle.gd"
## Replay what was committed independently, including the actual answers
## by either side. The game has already finished collecting its decisions.
func _grade(item: Dictionary) -> Dictionary:
	var state := _decode(item.position)
	if state == null or not _require(normalize_cargo(state),"invalid cargo"): return {}
	var line := []
	var result := _transition(state,item.action,item.choices,line)
	if result==null: return {}
	var actual: Dictionary = line.front()
	for i in actual.choices.size():
		if not _require(actual.choices[i].owner==item.choices[i].owner,"wrong answer owner"): return {}
	return {"id":item.id,"played":actual,"settled":_position(result)}
