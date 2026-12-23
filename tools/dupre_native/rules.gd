extends "res://tools/dupre_challenger.gd"
## Untimed authoritative fixtures. Keep the rules state and the complete
## ordered legal list at each branch. Never pass reference answers to think().
const Census := preload("res://tools/dupre_repeat_census.gd")


func plain(value):
	if value is Vector2i: return [value.x,value.y]
	if value is StringName: return String(value)
	if value is Array: return value.map(plain)
	if value is Dictionary:
		var data := {}
		for k in value: data[String(k)] = plain(value[k])
		return data
	_require(typeof(value) in [TYPE_NIL,TYPE_STRING,TYPE_INT,TYPE_BOOL,TYPE_FLOAT],"unsupported field")
	return value


func route(a: ChessCoreAction) -> Dictionary:
	var result := Desc.descriptor(a)
	result.color = a.color
	return result


func immutable(s: ChessCoreState) -> PackedByteArray:
	return var_to_bytes([Census.state_bytes(s),s.fool_captures,s.victory_reason])


func inspect_state(s: ChessCoreState) -> Dictionary:
	var before := immutable(s)
	_require(s.occupancy.size()==s.pieces.size() and s.pieces_by_id.size()==s.pieces.size(),"index size")
	for p in s.pieces:
		_require(s.piece_by_id(p.piece_id)==p and s.occupant(p.coordinate)==p,"stale piece index")
	_require(s.entities_by_id.size()==s.autonomous_entities.size(),"entity index size")
	for e in s.autonomous_entities:
		_require(s.entities_by_id.get(e.entity_id)==e,"stale entity index")
	var choice = null
	var c := s.pending_choice
	if c!=null:
		choice = {"kind":c.kind,"piece_id":c.piece_id,"owner":s.piece_by_id(c.piece_id).color,
			"options":c.options,"target_piece_id":c.target_piece_id,"action_type":c.action_type,
			"sequence":c.sequence,"event_coordinate":c.event_coordinate,
			"remaining":c.remaining_selections,"previous_split_square":c.previous_split_square}
	# The settled position codec omits transient data. Export a private view
	# and preserve the missing fields separately, including pending options.
	var view := s.copy()
	view.pending_choice = null
	var queue := []
	for r in s.reaction_queue:
		queue.append([r.calling_piece_id,r.action_type,r.priority,r.sequence,r.event_coordinate])
	var legal := ClassicChessCore.legal_actions(s,s.current_turn).map(route)
	_require(before==immutable(s),"inspection mutated the state")
	return plain({"position":_position(view),"piece_order":s.pieces.map(func(p): return p.piece_id),
		"last_move":s.last_move,"choice":choice,"queue":queue,"sequence":s.next_reaction_sequence,
		"context":s.resolution_context,"passes":s.consecutive_forced_passes,
		"socratic":s.socratic_resolution_color,"socratic_turns":s.socratic_turns_by_color,
		"fool":s.fool_captures,"victory":s.victory_reason,"legal":legal})


func advance(s: ChessCoreState,a: ChessCoreAction,option,steps: Array) -> ChessCoreState:
	var before := immutable(s)
	var loud := ClassicChessCore.resolve_action(s,a,true) if a else ClassicChessCore.resolve_choice(s,option,true)
	if not _require(immutable(s)==before and loud.status in [OK_STEP,PENDING],"invalid or mutating command"): return null
	var quiet := ClassicChessCore.resolve_action(s,a,false) if a else ClassicChessCore.resolve_choice(s,option,false)
	_require(immutable(s)==before and quiet.events.is_empty(),"silent resolution mutated parent or emitted events")
	_require(quiet.status==loud.status and quiet.resolved_reaction_colors==loud.resolved_reaction_colors
		and immutable(quiet.state)==immutable(loud.state),"silent resolution diverged")
	_require(loud.state.random_states==s.random_states,"unexpected chance")
	var next := inspect_state(loud.state)
	var events := loud.events.map(func(e): return plain(e.to_dictionary()))
	var command := {"action":route(a)} if a else {"option":plain(option)}
	var data := {"command":command,"events":events,"state":next,
		"resolved_colors":loud.resolved_reaction_colors,"status":"pending" if loud.status==PENDING else "completed"}
	if loud.status==PENDING:
		var invalid = &"not_a_piece" if loud.state.pending_choice.kind==&"promotion" else Vector2i(-1,-1)
		data["rejected"] = rejection(loud.state,null,invalid)
	steps.append(data)
	return loud.state


func rejection(s: ChessCoreState,a: ChessCoreAction,option=null) -> Dictionary:
	var before := immutable(s)
	var result := ClassicChessCore.resolve_action(s,a) if a else ClassicChessCore.resolve_choice(s,option)
	_require(result.status==ChessCoreStepResult.Status.REJECTED and result.events.is_empty() and
		immutable(s)==before and immutable(result.state)==before,"expected clean rejection")
	return {"command":{"action":route(a)} if a else {"option":plain(option)},
		"status":"rejected","events":[],"unchanged":true}


func expand(s: ChessCoreState,a: ChessCoreAction,option=null) -> Dictionary:
	var steps := []
	var child := advance(s,a,option,steps)
	if child==null: return {}
	var result: Dictionary = steps.front()
	if child.pending_choice!=null:
		result["answers"] = []
		for answer in child.pending_choice.options:
			result.answers.append(expand(child,null,answer))
	return result


func line(start: ChessCoreState,moves: Array) -> Array:
	var s := start
	var steps := []
	for m in moves:
		var a := _find(s,m)
		if a==null: return []
		s = advance(s,a,null,steps)
		if s==null: return []
		var picks: Array = m.get("choices",[]) if m is Dictionary else []
		for pick in picks:
			if not _require(s.pending_choice!=null and s.pending_choice.kind==pick.kind and
					s.piece_by_id(s.pending_choice.piece_id).color==pick.owner,"wrong prompt"): return []
			var previous: Dictionary = steps.back()
			previous["answers"] = []
			for answer in s.pending_choice.options:
				previous.answers.append(expand(s,null,answer))
			s = advance(s,null,_option(pick.option),steps)
			if s==null: return []
		if not _require(s.pending_choice==null,"missing answer"): return []
	return steps


func _grade(item: Dictionary) -> Dictionary:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	root.add_child(model)
	if not _require(model.load_position(ClassicChessCore.export_position(_decode(item.position))),"model import"): return {}
	var cpu := _cpu(model,model.current_turn)
	var public_root := active._search_position()
	var changed := model.capture_position()
	var original_streams := changed.random_states.duplicate()
	for stream in changed.random_states:
		changed.random_states[stream] = ClassicChessCore.seeded_random_state(103)
	_require(changed.random_states!=original_streams and changed.random_states!=public_root.random_states
		and model.load_position(changed) and model.capture_random_states()==changed.random_states,"private seed control")
	_require(ChessPositionCodec.to_dictionary(public_root)==ChessPositionCodec.to_dictionary(active._search_position()),
		"hidden random input leaked")
	cpu.free()
	active = null
	model.free()
	var s: ChessCoreState = ClassicChessCore.import_position(public_root).state
	var original := immutable(s)
	var initial := inspect_state(s)
	var roots := []
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		roots.append(expand(s,a))
	var stale: ChessCoreAction = ClassicChessCore.legal_actions(s,s.current_turn)[0].copy()
	var bad_path := stale.copy()
	stale.piece_id = "absent"
	bad_path.path.push_front(Vector2i(-1,-1))
	var rejected := [rejection(s,stale),rejection(s,bad_path)]
	var lines := {}
	for key in item.lines:
		lines[key] = line(s,item.lines[key])
	_require(original==immutable(s),"root changed")
	return {"id":item.id,"initial":initial,"roots":roots,"rejected":rejected,"lines":lines}
