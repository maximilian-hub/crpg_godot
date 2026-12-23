extends "res://tools/dupre_native/settlement_oracle.gd"
## Sample the actual child including insertion order and ephemeral history.
## No reimport between the Necromancer's move and Arakne's reply.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null: return {}
	var actions := ClassicChessCore.legal_actions(s,s.current_turn)
	var samples := [probe(s,0,actions)]
	if item.replies:
		for a in actions:
			var step := ClassicChessCore.resolve_action(s,a,false)
			if not _require(step.status==OK_STEP and not step.state.battle_over and
					step.state.current_turn!=s.current_turn,"expected settled reply"): return {}
			var child := step.state
			samples.append(probe(child,1,ClassicChessCore.legal_actions(child,child.current_turn)))
	return {"id":item.id,"samples":samples}
