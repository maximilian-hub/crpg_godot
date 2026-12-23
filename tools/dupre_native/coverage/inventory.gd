extends "res://tools/dupre_native/rules.gd"
## Only the Godot side sees the source position. Rebuild Dupré's public
## snapshot before describing actions or observing any rule transitions.
func _grade(item: Dictionary) -> Dictionary:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	root.add_child(model)
	var s := _decode(item.position)
	for e in s.autonomous_entities:
		for k in ["landing_turn","next_move_turn"]:
			if e.custom_state.has(k): e.custom_state[k] = int(e.custom_state[k])
	if not _require(model.load_position(ClassicChessCore.export_position(s)),"model import"): return {}
	var cpu := _cpu(model,model.current_turn)
	var snapshot := active._search_position()
	var position := ChessPositionCodec.to_dictionary(snapshot)
	var private_input := model.capture_position()
	for key in private_input.random_states:
		private_input.random_states[key] = ClassicChessCore.seeded_random_state(103)
	_require(model.load_position(private_input) and
		position==ChessPositionCodec.to_dictionary(active._search_position()),"hidden seed dependency")
	var state: ChessCoreState = ClassicChessCore.import_position(snapshot).state
	var actions := ClassicChessCore.legal_actions(state,state.current_turn)
	var live := model.get_legal_primary_actions(state.current_turn)
	_require(actions.size()==live.size(),"legal count mismatch")
	var routes := []
	var prompts := {}
	var streams := {}
	var events := {}
	var before := immutable(state)
	for a in actions:
		var desc := route(a)
		var matches := 0
		for candidate in live:
			if Audit.matches(desc,ChessActionCodec.describe(candidate)): matches += 1
		_require(matches==1,"missing or ambiguous legal path")
		routes.append(plain(desc))
		var step := ClassicChessCore.resolve_action(state,a,true)
		_require(step.status in [OK_STEP,PENDING],"rejected route")
		for event in step.events:
			var kind := String(event.to_dictionary().kind)
			events[kind] = events.get(kind,0)+1
		for stream in state.random_states:
			if state.random_states[stream]!=step.state.random_states[stream]:
				streams[stream] = streams.get(stream,0)+1
		if step.status==PENDING:
			var c := step.state.pending_choice
			var key := String(step.state.piece_by_id(c.piece_id).color)+"/"+String(c.kind)
			prompts[key] = prompts.get(key,0)+1
	_require(immutable(state)==before,"input changed")
	cpu.free()
	active = null
	model.free()
	return {"id":item.id,"position":position,"actions":routes,"prompts":prompts,"streams":streams,"events":events}
