extends SceneTree
## Target an actual pawn using Summon Wraith, then promote it in the live model.
## Compare continued play against exporting and reloading the same turn.

func _initialize() -> void:
	_run.call_deferred()


func _probe(owner: String, option: StringName) -> Dictionary:
	var actor := "black" if owner == "white" else "white"
	var rank := 0 if actor == "white" else 7
	var home := 7-rank
	var from := Vector2i(1 if rank == 0 else 6, 1)
	var to := Vector2i(rank, 1)
	var start := ChessPositionPresets.empty()
	start.current_turn = owner
	ChessPositionPresets._add(start, &"wraith_king", owner, Vector2i(rank,2))
	ChessPositionPresets._add(start, &"classic_king", actor, Vector2i(home,7))
	ChessPositionPresets._add(start, &"pawn", actor, from)
	for i in start.pieces.size():
		start.pieces[i].piece_id = "piece_%d" % (i+1)
		start.pieces[i].initial_cooldown_turn_pending = false
		start.pieces[i].current_cooldown = 0
	start.next_state_id = 4
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	root.add_child(model)
	var data := {"owner":owner, "promotion":option}
	data.loaded = model.load_position(start)
	data.summoned = await model.submit_active_ability(model.get_king(owner),from)
	var original := model.capture_position().autonomous_entities[0]
	data.target = original.target_piece_id
	var seen := []
	model.piece_promotion_committed.connect(func(_old,_new,_gate):
		seen.append(model.autonomous_entities[0].target_piece_id), CONNECT_ONE_SHOT)
	model.promotion_selection_requested.connect(func(_pawn,_options):
		model.submit_promotion_selection.call_deferred(option), CONNECT_ONE_SHOT)
	data.moved = await model.submit_move(model.board[from.x][from.y],to)
	await process_frame
	var pos := model.capture_position()
	data.settled = model.is_settled()
	data.turn = pos.current_turn
	data.promoted_id = model.board[rank][1].piece_id
	data.chasing = pos.autonomous_entities.map(func(e): return e.target_piece_id)
	data.presented = seen
	var chase := pos.autonomous_entities[0]
	data.preserved = chase.entity_id == original.entity_id and chase.coordinate == original.coordinate and \
		chase.source_piece_id == original.source_piece_id and chase.custom_state == original.custom_state
	data.errors = ChessPositionValidator.validate(pos).structural_errors
	var state := ClassicChessCore.import_position(pos)
	data.imported = state.ok
	data.error = state.get("error","")
	data.replies = model.get_legal_primary_actions(model.current_turn).size()
	if state.ok:
		var serialized := ChessPositionCodec.to_dictionary(pos)
		data.reloaded = model.load_position(ChessPositionCodec.from_dictionary(serialized).position)
		data.after_reload = model.get_legal_primary_actions(model.current_turn).size()
		data.eligible_again = to in model.get_active_ability_targets(model.get_king(owner))
		# Wait by shuffling the two kings. The projectile stays one step
		# from its promoted target until the original timer comes due.
		data.wait_moves = 0
		for i in 10:
			if model.autonomous_entities.is_empty(): break
			var king := model.get_king(model.current_turn)
			var file := 2 if model.current_turn == owner else 7
			var back := rank if model.current_turn == owner else home
			var next := Vector2i(back,file if king.coordinate.y != file else (3 if file == 2 else 6))
			if not await model.submit_move(king, next): break
			data.wait_moves += 1
		data.hit = model.autonomous_entities.is_empty() and model.board[rank][1] == null and \
			model.tile_effects.size() == 1 and model.tile_effects[0].coordinate == to
		data.mismatches = model.get_live_authority_diagnostics().projection_mismatches
	await process_frame
	model.free()
	return data


func _run() -> void:
	var rows := []
	for side in ["white","black"]:
		for option in [&"queen",&"rook",&"bishop",&"knight"]:
			rows.append(await _probe(side,option))
	var file := FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	file.store_string(JSON.stringify(rows))
	file.close()
	quit()
