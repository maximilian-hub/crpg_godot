extends "res://tools/dupre_native/slime/oracle.gd"
## Expand every possible answer to one specified first action in Godot.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null or not _require(normalize_cargo(s),"invalid cargo"): return {}
	for entity in s.autonomous_entities:
		entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	var at := Vector2i(item.start[0],item.start[1])
	var to := Vector2i(item.target[0],item.target[1])
	var before := immutable(s)
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		if a.from==at and a.target==to and a.kind==ChessCoreAction.Kind.MOVE:
			var row := {"id":item.id,"state":inspect_state(s),"step":expand(s,a)}
			_require(before==immutable(s),"mutated parent")
			return row
	_require(false,"missing first action "+item.id)
	return {}
