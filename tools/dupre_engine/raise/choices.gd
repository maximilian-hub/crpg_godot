extends "res://tools/dupre_engine/lines.gd"
## Compare pure choice owners with the actual brain answering live prompts.
const Survey := preload("res://tools/dupre_engine/raise/placement.gd")


func _branch(s: ChessCoreState, count: int) -> Dictionary:
	var ch := s.pending_choice
	if ch==null: return {"position":_position(s)}
	if not _require(count<2 and ch.kind==&"raise_dead","unexpected response"): return {}
	var locked := immutable(s)
	var p := Survey.choices(s,ch)
	var ordinary = Backend.policy_option(s,ch)
	if not _require(ordinary in ch.options and p.best in ch.options,"invalid proposal"): return {}
	var edges := []
	for option in ch.options:
		var step := resolve(s,null,option)
		if step==null: return {}
		edges.append(_branch(step.state,count+1))
	_require(locked==immutable(s),"changed pending board")
	return plain({"state":inspect_state(s),"ordinary":ordinary,"rescue":p,"children":edges})


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null or not _require(normalize_cargo(s),"cargo"): return {}
	work = 0
	var a := _find(s,item.move)
	if a==null: return {}
	var step := resolve(s,a)
	if step==null or not _require(step.status==PENDING,"missing response"): return {}
	var tree := _branch(step.state,0)
	return {"id":item.id,"tree":tree,"work":work}


func _submit(item: Dictionary, model: ChessBoardModel, players: Dictionary) -> Dictionary:
	var selection: ChessPrimaryAction
	for action in model.get_legal_primary_actions(model.current_turn):
		var proposed := ChessActionCodec.describe(action)
		if Audit.matches(proposed,item.move) and proposed.color==item.move.color and proposed.piece_type==item.move.piece_type:
			if not _require(selection==null,"more than one primary"): return {}
			selection = action
	if not _require(selection!=null and selection.kind==ChessPrimaryAction.Kind.MOVE and
			selection.path.size()==1,"expected a direct move"): return {}
	if not _require(await model.submit_move(selection.piece,selection.target),"capture rejected"): return {}
	var steps := []
	while model.has_pending_reaction():
		var pending := model.get_pending_reaction()
		var caller: ModelPiece = pending.calling_piece
		var options: Array = pending.targets
		var cpu: ChessCpuPlayer = players[caller.color]
		var s := model.copy_pending_choice_state()
		if not _require(s!=null and s.pending_choice.kind==&"raise_dead" and
				s.pending_choice.piece_id==caller.piece_id and options==s.pending_choice.options and steps.size()<2,
				"unexpected model reaction"): return {}
		var original := immutable(s)
		var rng := cpu.rng.state
		var target := cpu._choose_reaction_target(caller,options)
		if not _require(target in options and cpu.rng.state==rng and
				immutable(model.copy_pending_choice_state())==original,"illegal, random or mutating response"): return {}
		var choice = _option(item.force[steps.size()]) if steps.size()<item.force.size() else target
		steps.append(plain({"caller":caller.piece_id,"owner":caller.color,"options":options,
				"live":target,"used":choice}))
		if not _require(choice in options and await model.submit_reaction_selection(choice),"rejection"): return {}
	if not _require(model.is_settled() and steps.size()>=item.force.size(),"incomplete response"): return {}
	return {"id":item.id,"steps":steps,"position":ChessPositionCodec.to_dictionary(model.capture_position())}


func _play(item: Dictionary) -> Dictionary:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	model.forced_pass_delay_seconds = 0
	root.add_child(model)
	var s := _decode(item.position)
	if s==null or not _require(model.load_position(ClassicChessCore.export_position(s)),"load model"):
		model.free()
		return {}
	var players := {}
	for color in ["white","black"]:
		var player := ChessCpuPlayer.new()
		player.model = model
		root.add_child(player)
		player.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL,color)
		player.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
		player.set_random_seed(23017)
		players[color] = player
	var result := await _submit(item,model,players)
	for cpu in players.values(): cpu.free()
	model.dispose_owned_state()
	_require(model.owned_piece_registration_count==model.owned_piece_disposal_count,"leaked pieces")
	model.free()
	return result
