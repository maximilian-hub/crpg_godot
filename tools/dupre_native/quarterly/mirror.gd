extends "res://tools/dupre_native/quarterly/player.gd"
## Headless rehearsal for the sandbox. One persistent board and one manual
## CPU per side. A fresh attack, promotion or grant is executed by the game.
func _play(item: Dictionary) -> Dictionary:
	depth = 5
	witness = true
	enabled = true
	var king := StringName(item.id)
	if not _require(king in [&"classic_king",&"quarterly_initiative_king"],"unexpected roster"): return {}
	var initial := ChessPositionPresets.normal_start(king,king)
	for i in initial.pieces.size(): initial.pieces[i].piece_id = "piece_%d" % (i+1)
	initial.next_state_id = initial.pieces.size()+1
	for stream in [&"lunacy",&"archer_volley",&"wraith_curse_mark"]:
		initial.random_states[stream] = ClassicChessCore.seeded_random_state(90210)
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	model.forced_pass_delay_seconds = 0
	root.add_child(model)
	if not _require(model.load_position(initial),"initial import"): return {}
	var players := {}
	for side in ["white","black"]:
		var cpu := _cpu(model,side)
		if side!=model.current_turn:
			var rival := GrantPlayer.new(cpu)
			rival.engine_factory = _new_search
			cpu.brain = rival
			cpu.decision_trace = rival.trace
		cpu.set_random_seed(90210)
		var brain := cpu.brain as DupreAiBrain
		brain.max_book_moves = 0
		brain.think_budget_msec = 7000
		brain.max_reply_leaves = -1
		players[side] = cpu
	var decisions := []
	while decisions.size()<int(item.plies) and not model.battle_over:
		var side := model.current_turn
		var cpu: ChessCpuPlayer = players[side]
		active = cpu.brain
		var s := _decode(ChessPositionCodec.to_dictionary(model.capture_position()))
		var next := {"id":str(king,".",decisions.size())}
		var row := await _turn(next,cpu,players[model.get_other_color(side)],s)
		if row.is_empty(): break
		decisions.append(row)
		if row.has("follow"): decisions.append(row.follow)
	var result := {"id":item.id,"decisions":decisions,"end":ChessPositionCodec.to_dictionary(model.capture_position())}
	for cpu in players.values(): cpu.free()
	active = null
	model.free()
	return result
