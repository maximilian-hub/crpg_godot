extends "res://tools/dupre_native/wraith/limits/oracle.gd"
## In addition to the general survival proof, isolate the capture. Give the
## attacker a fixed king shuffle. Try every legal defense after taking the bait.
var deaths := {}
var paths := 0


func _shuffle(s: ChessCoreState, ply: int, horizon: int) -> void:
	var actions := ClassicChessCore.legal_actions(s,s.current_turn)
	if s.current_turn != own:
		var name := ("e8d8" if ply % 4 == 2 else "d8e8") if own=="white" else ("e1d1" if ply % 4 == 2 else "d1e1")
		actions = actions.filter(func(a): return _move(a)==name)
		if not _require(actions.size()==1,"missing shuffle"): return
	if not _require(not actions.is_empty(),"no reply"): return
	for a in actions:
		var step := ClassicChessCore.resolve_action(s,a,true)
		paths += 1
		if not _require(step.status==OK_STEP and step.state.random_states==s.random_states,"unexpected transition"): return
		if step.state.battle_over:
			var events := step.events.map(func(e): return e.kind)
			_require(step.state.battle_result==("black" if own=="white" else "white")
					and &"piece_damaged" in events, "missing lethal hit")
			if ply==horizon: _require(&"autonomous_entity_moved" in events,"missing scheduled movement")
			deaths[str(ply)] = deaths.get(str(ply),0)+1
		elif _require(ply<horizon and step.state.current_turn!=s.current_turn,"survived shuffle"):
			_shuffle(step.state,ply+1,horizon)


func _grade(item: Dictionary) -> Dictionary:
	if not item.has("capture"): return super._grade(item)
	var s := _decode(item.position)
	if s==null: return {}
	for e in s.autonomous_entities: e.custom_state.next_move_turn = int(e.custom_state.next_move_turn)
	var before := immutable(s)
	own = s.current_turn
	work = 0
	prompts = 0
	var a := _find(s,item.capture)
	if a == null: return {}
	var child := transition(s,a)
	if child==null: return {}
	var horizon := int(item.horizon)
	var row := {"id":label,"survives":proves(child,horizon-1),"work":work}
	if item.get("shuffle",false):
		deaths = {}
		paths = 0
		_shuffle(child,2,horizon)
		row["deaths"] = deaths
		row["steps"] = paths
	_require(prompts==0 and immutable(s)==before,"changed root or unexpected choices")
	return row
