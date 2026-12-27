extends "res://tools/dupre_supplement.gd"
## Characterize the installed book decisions and export public trial
## boards for an independent check of the legal recommendations.
const Book := preload("res://scripts/ai/dupre_opening_book.gd")
const Policy := preload("res://scripts/ai/dupre_move_policy.gd")


func _families(brain: DupreAiBrain) -> Dictionary:
	var choices := {}
	var last := brain._last_move_descriptor()
	for entry in Book.families():
		var family := StringName(entry.id)
		var node := 0
		if not last.is_empty():
			node = Book.matching_child_node(family,0,last)
			if node < 0: continue
		choices[family] = node
	return choices


func _eligible(brain: DupreAiBrain, families: Dictionary, actions: Array[ChessPrimaryAction]) -> Dictionary:
	var options := {}
	var side: String = brain.player.controlled_color
	for family in families:
		var direct := {}
		var descriptors := Book.child_descriptors(family,families[family],side)
		for descriptor in descriptors:
			var matches := []
			for a in actions:
				if brain._descriptor_matches_action(descriptor,a):
					matches.append(ChessActionCodec.describe(a))
			if _require(matches.size()==1,"expected one legal "+String(descriptor.uci)):
				direct[descriptor.uci] = matches.front()
		options[family] = direct
	return options


func _trial(cpu: ChessCpuPlayer, family: StringName, node: int, seed_value: int) -> Dictionary:
	var brain := cpu.brain as DupreAiBrain
	var model := cpu.model
	var side := cpu.controlled_color
	cpu.set_random_seed(seed_value)
	brain.reset_session()
	var start := Time.get_ticks_usec()
	var actions := model.get_legal_primary_actions(side)
	brain._begin_profile(actions.size())
	brain._begin_book_profile()
	brain._root_revision = model.position_revision
	brain._ensure_tactical_map()
	brain._populate_tactical_profile()
	brain._ensure_opening_session()
	var session: DupreOpeningSession = brain.opening_session
	var picked := session.selected_family_id
	if family != &"" and session.active:
		session.selected_family_id = family
		session.node_id = node
	var selected := session.selected_family_id
	var selection_time := Time.get_ticks_usec()-start
	var decision: ChessAiPlan = null
	if session.active:
		var policy := Policy.new(cpu,brain.previous_own_actions,brain._tactical_map,
			brain.endgame_policy_enabled,brain.endgame_technique_enabled,brain.policy_detailed_profiling_enabled)
		decision = brain._try_opening_book(actions,policy)
	var elapsed := Time.get_ticks_usec()-start
	var f := brain.last_profile
	return {"family":selected,"seeded":picked,"first":session.node_id,"deviated":session.deviated,
			"selection_us":selection_time,"time_us":elapsed,"left":session.exit_reason,
			"override":f.get("opening_book_override",false),"why":f.get("opening_ability_override_reason",""),
			"action":ChessActionCodec.describe(decision.action) if decision != null else null,
			"accepted":decision.candidates if decision != null else []}


func _grade(item: Dictionary) -> Dictionary:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	model.forced_pass_delay_seconds = 0
	root.add_child(model)
	var p := ChessPositionPresets.normal_start(StringName(item.white+"_king"),StringName(item.black+"_king"))
	if not _require(model.load_position(p),"bad armies"):
		model.free()
		return {}
	var state := ClassicChessCore.import_position(model.capture_position())
	if not _require(state.ok,"import"):
		model.free()
		return {}
	var history := []
	var s := _line(state.state,item.opening,history)
	if s == null or not _require(model.load_position(ClassicChessCore.export_position(s)),"bad start"):
		model.free()
		return {}
	var cpu := _cpu(model,model.current_turn)
	var brain := cpu.brain as DupreAiBrain
	var initial := model.capture_position()
	var first := _trial(cpu,&"",0,int(item.seed))
	var families := _families(brain)
	var moves := _eligible(brain,families,model.get_legal_primary_actions(model.current_turn))
	var forced := []
	if item.sweep:
		for family in families:
			forced.append(_trial(cpu,family,families[family],int(item.seed)))
	var position := brain._search_position()
	var compatible := brain._is_compatible_opening_position()
	_require(ChessPositionCodec.to_dictionary(initial)==ChessPositionCodec.to_dictionary(model.capture_position()),
			"probe changed position")
	cpu.free()
	model.free()
	return {"id":item.id,"position":ChessPositionCodec.to_dictionary(position),"moves":moves,
			"ordinary":first,"forced":forced,"compatible":compatible,"history":history}
