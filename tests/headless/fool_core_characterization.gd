extends Node

var failures: Array[String] = []
var checks := 0

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
		push_error(label)

func fixture(score := 0) -> ChessPosition:
	var pos := ChessPosition.new()
	pos.fool_captures = {"white": score}
	ChessPositionPresets._add(pos, &"checker", "white", Vector2i(5, 2))
	ChessPositionPresets._add(pos, &"classic_king", "black", Vector2i(0, 7))
	return pos

func state(pos: ChessPosition) -> ChessCoreState:
	return ClassicChessCore.import_position(pos).state

func moves(board: ChessCoreState) -> Array[ChessCoreAction]:
	return ClassicChessCore.legal_actions(board, board.current_turn)

func _ready() -> void:
	for sides in [["fool_king", "classic_king"], ["classic_king", "fool_king"], ["fool_king", "fool_king"]]:
		var opening := ChessPositionPresets.normal_start(sides[0], sides[1])
		check(ChessPositionValidator.validate(opening).playability_errors.is_empty(), "Fool formation validates")
		for side in opening.fool_captures:
			check(FoolCoreRules.remaining(opening.pieces, side) == 12, "twelve checkers")
			for checker in opening.pieces:
				if checker.color == side:
					check((checker.coordinate.x + checker.coordinate.y) % 2 == 1, "dark square")
	var pos := fixture(1)
	for middle in [Vector2i(4, 1), Vector2i(4, 3), Vector2i(2, 1), Vector2i(2, 3)]:
		ChessPositionPresets._add(pos, &"bone_pawn", "black", middle)
	ChessPositionPresets._add(pos, &"checker", "white", Vector2i(7, 0))
	var board := state(pos)
	var routes := moves(board)
	check(routes.size() == 2 and routes[0].target == routes[1].target and routes[0].path != routes[1].path, "compulsory branching jumps retain both routes")
	var short := routes[0].copy()
	short.path.pop_back()
	short.target = short.path.back()
	check(ClassicChessCore.resolve_action(board, short).status == ChessCoreStepResult.Status.REJECTED, "partial chain rejected")
	var end := ClassicChessCore.resolve_action(board, routes[0])
	check(end.state.battle_result == "white" and end.state.fool_captures.white == 3, "summons count through winning hop")
	var one_to_go := pos.copy()
	one_to_go.fool_captures.white = 2
	var last_jump := state(one_to_go)
	check(moves(last_jump).all(func(route): return route.path.size() == 1), "the third capture ends the route even with another hop available")
	var resumed := state(fixture(4))
	check(resumed.battle_over and resumed.battle_result == "white" and resumed.fool_captures.white == 3, "an unfinished old save above the new goal resolves on load")
	var historical := fixture(6)
	historical.battle_over = true
	historical.battle_result = "white"
	historical.victory_reason = "six_captures"
	check(state(historical).victory_reason == "six_captures" and state(historical).fool_captures.white == 6, "a finished historical result retains its recorded tally")
	var duel := fixture(2)
	duel.pieces[0].custom_state = {"crowned": true}
	duel.pieces[1].coordinate = Vector2i(4, 3)
	duel.pieces[1].max_hp = 2
	duel.pieces[1].current_hp = 2
	var saved := ChessPositionCodec.from_json(ChessPositionCodec.to_json(duel))
	var hit := state(saved.position)
	var hop := moves(hit)[0]
	check(hop.path.size() == 1, "cannot bounce over surviving king")
	var after := ClassicChessCore.resolve_action(hit, hop).state
	check(not after.battle_over and after.fool_captures.white == 2 and after.occupant(hop.target).type_id == &"checker" and after.occupant(Vector2i(4, 3)).current_hp == 1, "nonlethal jump lands and scores zero")
	duel.pieces[1].current_hp = 1
	hit = state(duel)
	check(ClassicChessCore.resolve_action(hit, moves(hit)[0]).state.victory_reason == "king_defeated", "lethal king jump")
	var promote := fixture()
	promote.pieces[0].coordinate = Vector2i(2, 1)
	ChessPositionPresets._add(promote, &"pawn", "black", Vector2i(1, 2))
	ChessPositionPresets._add(promote, &"pawn", "black", Vector2i(1, 4))
	hit = state(promote)
	hop = moves(hit)[0]
	after = ClassicChessCore.resolve_action(hit, hop).state
	check(hop.path.size() == 1 and after.occupant(Vector2i(0, 3)).custom_state.crowned, "promotion ends chain")
	check(ClassicChessCore.analysis_actions(after, "white")[0].target == Vector2i(2, 5), "crown jumps backward on next turn")
	var mirror := fixture(2)
	mirror.fool_captures.black = 0
	mirror.pieces.remove_at(1)
	ChessPositionPresets._add(mirror, &"checker", "black", Vector2i(4, 3))
	ChessPositionPresets._add(mirror, &"checker", "black", Vector2i(0, 1))
	hit = state(mirror)
	after = ClassicChessCore.resolve_action(hit, moves(hit)[0]).state
	check(after.fool_captures.white == 3 and not after.battle_over, "three captures do not end mirror")
	mirror.pieces[2].coordinate = Vector2i(7, 0)
	hit = state(mirror)
	check(ClassicChessCore.resolve_action(hit, moves(hit)[0]).state.victory_reason == "immobilized", "blocked mirror side loses")
	await _special_kings()
	await _reply_budget()
	await _sandbox(pos, routes[0], end.state)
	print("FOOL CHARACTERIZATION: ", "PASS" if failures.is_empty() else failures, " (", checks, " checks)")
	get_tree().quit(0 if failures.is_empty() else 1)


func _reply_budget() -> void:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	add_child(model)
	check(model.load_position(fixture()), "load a nonterminal Fool reply position")
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "white")
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var brain := cpu.brain as DupreAiBrain
	brain.think_budget_msec = -1
	for cap in [0, 1, -1]:
		brain.max_reply_leaves = cap
		var thought = await cpu.think()
		var p: Dictionary = thought.search_profile
		check(p.evaluated_reply_count == p.work_units_started and
			(p.work_units_started > 1 if cap < 0 else p.work_units_started == cap),
			"Fool enforces the reply limit before simulation at %d" % cap)
	cpu.free()
	model.free()


func _special_kings() -> void:
	var pos := fixture()
	pos.current_turn = "black"
	pos.active_ability_cooldowns_disabled = true
	pos.pieces.remove_at(1)
	pos.pieces[0].custom_state = {"crowned": true}
	ChessPositionPresets._add(pos, &"slime_king", "black", Vector2i(4, 3))
	var board := state(pos)
	var abilities := moves(board).filter(func(a): return a.kind == ChessCoreAction.Kind.ACTIVE_ABILITY)
	check(not abilities.is_empty(), "Slime can engulf a crowned checker")
	var swallowed := ClassicChessCore.resolve_action(board, abilities[0]).state
	check(not swallowed.battle_over and FoolCoreRules.remaining(swallowed.pieces, "white") == 1, "swallowed last checker survives")
	var reloaded := ClassicChessCore.import_position(ClassicChessCore.export_position(swallowed))
	check(reloaded.ok, "swallowed crown round-trips")

	pos.pieces.remove_at(1)
	ChessPositionPresets._add(pos, &"arakne_king", "black", Vector2i(4, 3))
	board = state(pos)
	abilities = moves(board).filter(func(a): return a.kind == ChessCoreAction.Kind.ACTIVE_ABILITY)
	var burst := ClassicChessCore.resolve_action(board, abilities[0]).state
	check(burst.battle_result == "black" and burst.victory_reason == "checkers_eliminated", "an ability can destroy the final checker")


func _sandbox(pos: ChessPosition, action: ChessCoreAction, expected: ChessCoreState) -> void:
	var sandbox = preload("res://scenes/sandbox/board_sandbox.tscn").instantiate()
	seed(261) # Random White Fool, Black Classic.
	add_child(sandbox)
	await get_tree().process_frame
	var opening_model: ChessBoardModel = sandbox.model
	check(opening_model.fool_captures == {"white": 0} and opening_model.get_king("black") is ClassicKing, "startup randomly selects White Fool")
	seed(239) # Random White Classic, Black Fool.
	sandbox.reset_button.pressed.emit()
	check(opening_model.fool_captures == {"black": 0} and opening_model.get_king("white") is ClassicKing, "reset randomly selects Black Fool")
	var palette: BoardPiecePalette = sandbox.piece_palette
	var fool_index := palette.king_type_ids.find(ChessPieceCatalog.FOOL_ARMY)
	check(fool_index >= 0, "Fool appears in the desktop king palette")
	if fool_index >= 0:
		palette.king_selector.select(fool_index)
		palette.king_selector.item_selected.emit(fool_index)
		var item = palette.king_items.white
		check(item.preview.model is CheckerPiece and item.preview.model.crowned, "Fool palette tile uses a checker crown")
		item.selected.emit(item)
		sandbox.interaction._on_square_pressed(Vector2i(4, 4))
		var mirror := opening_model.capture_position()
		check(mirror.fool_captures == {"white": 0, "black": 0} and mirror.pieces.size() == 24, "palette placement installs twelve checkers and preserves the other army")
		sandbox.undo()
		check(opening_model.fool_captures == {"black": 0} and opening_model.get_king("white") is ClassicKing, "undo restores the entire previous army")
	sandbox.ai_mode = ChessCpuPlayer.ExecutionMode.DISABLED
	sandbox._set_speed(ChessPresentationPolicy.Speed.INSTANT)
	sandbox.next_armies = {"white": &"fool_king", "black": &"classic_king"}
	sandbox.reset()
	var model: ChessBoardModel = sandbox.model
	check(model.fool_captures.has("white") and model.get_king("white") == null, "sandbox starts selected army")
	check(sandbox.editor.load_position(fixture(4)) and model.battle_over and model.battle_result == "white", "sandbox settles an old position that meets the new goal")
	check(sandbox.editor.load_position(pos), "sandbox loads branch fixture")
	sandbox._set_mode(sandbox.Mode.PLAY)
	var objective: Label = sandbox.game.get_node("LunacyLayer/LunacyUI/FoolObjective")
	check(objective.text.contains("1/3"), "objective shows progress toward three captures")
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "white")
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var thought = await cpu.think()
	check(thought != null and thought.path.size() == 2, "Dupre finds winning route")
	cpu.free()
	sandbox._set_speed(ChessPresentationPolicy.Speed.FAST)
	var controller: ChessBoardController = sandbox.game.controller
	await controller._on_square_clicked(action.from)
	for landing in action.path:
		await controller._on_square_clicked(landing)
	check(model.battle_result == expected.battle_result and model.fool_captures == expected.fool_captures, "human clicks finish sandbox match")
	check(int(model.get_live_authority_diagnostics().projection_mismatches) == 0, "no live projection mismatches")
	var replayed: ChessPosition = model.capture_position()
	check(FoolCoreRules.remaining(replayed.pieces, "white") == 2 and replayed.victory_reason == "capture_goal", "captured position records win and checker survivors")
	sandbox._set_speed(ChessPresentationPolicy.Speed.INSTANT)
	var record = sandbox._clean_export_record()
	sandbox._set_mode(sandbox.Mode.EDIT)
	sandbox.undo()
	check(model.fool_captures.white == 1 and not model.battle_over, "undo restores the tally")
	sandbox.redo()
	check(ChessPositionCodec.to_json(replayed) == ChessPositionCodec.to_json(model.capture_position()), "redo reproduces the settled position")
	sandbox._enter_replay(record, [])
	await sandbox._play_replay_turn(record.frames.size() - 1)
	check(sandbox.replay_compatibility_label.text.is_empty() and ChessPositionCodec.to_json(replayed) == ChessPositionCodec.to_json(model.capture_position()), "recorded route replays exactly")
	sandbox.fork_replay_here()
	check(not sandbox.replay_mode and model.fool_captures.white == 3, "replay fork preserves score")
	var defense := fixture(2)
	defense.current_turn = "black"
	ChessPositionPresets._add(defense, &"rook", "black", Vector2i(4, 3))
	check(sandbox.editor.load_position(defense), "load third-capture defense")
	var black := ChessCpuPlayer.new()
	black.model = model
	add_child(black)
	black.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "black")
	black.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var defense_thought = await black.think()
	check(defense_thought != null and defense_thought.piece_coordinate == Vector2i(4, 3), "chess Dupré moves the threatened third victim")
	black.free()
	sandbox.reset()
	sandbox._set_mode(sandbox.Mode.PLAY)
	var random := RandomNumberGenerator.new()
	random.seed = 381
	# Run the normal opening to a result through the same square-click entry
	# point used by both human players. Prefer captures to keep the fixture short.
	for ply in range(140):
		if model.battle_over: break
		var actions := model.get_legal_primary_actions(model.current_turn)
		if actions.is_empty(): break
		var captures := actions.filter(func(a): return model.board[a.target.x][a.target.y] != null)
		var pool := actions if captures.is_empty() else captures
		var chosen: ChessPrimaryAction = pool[random.randi_range(0, pool.size() - 1)]
		await controller._on_square_clicked(chosen.piece.coordinate)
		for square in chosen.path:
			await controller._on_square_clicked(square)
	check(model.battle_over and not model.victory_reason.is_empty(), "complete a sandbox match from the twelve-disc opening")
	check(int(model.get_live_authority_diagnostics().projection_mismatches) == 0, "whole match retains live parity")
	sandbox.free()
