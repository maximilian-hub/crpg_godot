extends "res://tools/dupre_native/settlement_oracle.gd"
## Keep the actual actor, ephemeral history and insertion order across a grant.
## Probe each option independently, including repeated native movement types.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null: return {}
	for entity in s.autonomous_entities:
		entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	var moves := ClassicChessCore.legal_actions(s,s.current_turn)
	var samples := [probe(s,0,moves)]
	for a in moves:
		if a.kind != ChessCoreAction.Kind.ACTIVE_ABILITY: continue
		var step := ClassicChessCore.resolve_action(s,a,false)
		if step.status != PENDING or step.choice.kind!=&"movement_type_grant": continue
		var pending := step.state
		samples.append(probe(pending,-1,pending.pending_choice.options))
		if not item.follow: continue
		for option in pending.pending_choice.options:
			var child := ClassicChessCore.resolve_choice(pending,option,false)
			if not _require(child.status==OK_STEP,"unfinished grant"): return {}
			var next := child.state
			samples.append(probe(next,1,ClassicChessCore.legal_actions(next,next.current_turn)))
	return {"id":item.id,"samples":samples}
