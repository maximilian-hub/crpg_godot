extends Node

var checks := 0
var failures: Array[String] = []


func _ready() -> void:
	_formation()
	await _castling()
	await _melee()
	await _animated_contact("white", [1])
	await _animated_contact("black", [1, 1])
	await _animated_contact("white", [2, 1])
	await _animated_contact("black", [2])
	await _waves()
	await _flank()
	await _area_and_immunity()
	await _double_promotion()
	await _sandbox_controls()
	await _dupre_match()
	if failures.is_empty(): print("LEVIATHAN CHARACTERIZATION: PASS (", checks, " checks)")
	for failure in failures: push_error(failure)
	get_tree().quit(0 if failures.is_empty() else 1)


func _formation() -> void:
	var position := ChessPositionPresets.normal_start(&"leviathan_king", &"leviathan_king")
	_expect(position.pieces.size() == 26, "two 13-piece armies")
	var imported := ClassicChessCore.import_position(position)
	var state: ChessCoreState = imported.state
	_expect(state.occupancy.size() == 32, "32 occupied opening squares")
	for piece in state.copy().pieces:
		if piece.type_id == &"leviathan_king":
			_expect(piece.current_hp == 9 and piece.current_cooldown == 3, "king starts at 9 HP and three cooldown")
			for cell in ChessPieceCatalog.footprint(piece.type_id, piece.coordinate):
				_expect(state.occupant(cell).piece_id == piece.piece_id, "four opening cells resolve to one ID")
	var white := state.occupant(Vector2i(7, 4))
	var opening_moves := ClassicChessCore.legal_actions(state, "white").filter(func(action): return action.piece_id == white.piece_id)
	_expect(opening_moves.size() == 1 and opening_moves[0].target == Vector2i(5, 3), "opening permits only the forward step and the ability is cooling down")
	var mixed := ChessPositionPresets.normal_start(&"classic_king", &"leviathan_king")
	var mixed_state: ChessCoreState = ClassicChessCore.import_position(mixed).state
	_expect(mixed.pieces.size() == 29 and mixed_state.occupant(Vector2i(7, 3)).type_id == &"queen", "one side choosing Leviathan preserves the other army")
	var bad := position.copy()
	bad.pieces.back().coordinate = Vector2i(7, 4)
	_expect(not ClassicChessCore.import_position(bad).ok and not ChessPositionValidator.validate(bad).is_structurally_valid(), "overlap on a non-anchor cell rejected")
	var moved := ChessPositionEditor.move_piece(position, Vector2i(7, 4), Vector2i(6, 4))
	_expect(moved.position != null, "editor drags from a non-anchor cell")
	_expect(ChessPositionEditor.move_piece(position, Vector2i(7, 4), Vector2i(8, 4)).position == null, "editor rejects off-board body")
	var overlap: ChessPosition = ChessPositionEditor.move_piece(position, Vector2i(7, 4), Vector2i(2, 4)).position
	var overlap_state: ChessCoreState = ClassicChessCore.import_position(overlap).state
	_expect(overlap.pieces.size() == 25 and overlap_state.occupant(Vector2i(0, 3)) == null and overlap_state.occupant(Vector2i(1, 3)).color == "white", "partial overlap removes an entire opposing Leviathan")


func _castling() -> void:
	var game := preload("res://scenes/chess_game.tscn").instantiate() as ChessGame
	game.play_opening_presentation = false
	game.control_mode = ChessGame.ControlMode.PLAYER_VS_PLAYER
	add_child(game)
	await get_tree().process_frame
	var model := game.model
	var controller := game.controller
	var board := game.get_node("CanvasLayer/ChessBoard") as ChessBoardView
	var adapter := game.get_node("ChessPresentationAdapter") as ChessPresentationAdapter
	for side in ["white", "black"]:
		var back := 7 if side == "white" else 0
		var anchor_row := mini(back, 6)
		game.set_viewing_color(side)
		for kingside in [false, true]:
			var opening := ChessPositionPresets.normal_start(&"leviathan_king", &"leviathan_king")
			opening.current_turn = side
			var state: ChessCoreState = ClassicChessCore.import_position(opening).state
			var king := state.occupant(Vector2i(anchor_row, 3))
			var target := Vector2i(anchor_row, 5 if kingside else 1)
			var rook := state.occupant(Vector2i(back, 7 if kingside else 0))
			var rook_to := Vector2i(back, 4 if kingside else 3)
			var blockers: Array[ChessCorePiece] = []
			for cell in ChessPieceCatalog.footprint(king.type_id, target):
				blockers.append(state.occupant(cell))
				state.remove_piece(blockers.back())
			for blocker in blockers:
				state.add_piece(blocker)
				_expect(_find_action(state, king.piece_id, ChessCoreAction.Kind.MOVE, target) == null, "each occupied square on either rank blocks the castle")
				state.remove_piece(blocker)
			for participant in [king, rook]:
				participant.has_moved = true
				_expect(_find_action(state, king.piece_id, ChessCoreAction.Kind.MOVE, target) == null, "each castling partner must retain its movement right")
				participant.has_moved = false
			var action := _find_action(state, king.piece_id, ChessCoreAction.Kind.MOVE, target)
			_expect(action != null, "clearing the two ranks allows castling from the Leviathan opening")
			if action == null: continue
			var silent := DupreClassicCoreBackend.resolve(state, DupreClassicCoreBackend.describe(action))
			_expect(model.load_position(ClassicChessCore.export_position(state)), "cleared opening loads into live play")
			var live_king := model.get_king(side)
			var live_rook := model.find_piece_by_id(rook.piece_id)
			var body := adapter.get_piece_view(live_king) as PieceView
			var near_file := 5 if kingside else 2
			var far_file := 6 if kingside else 1
			controller.select_piece(live_king)
			for row in range(anchor_row, anchor_row + 2):
				_expect(controller.step_by_cell.get(Vector2i(row, near_file)) == Vector2i(anchor_row, 4 if kingside else 2), "near file still selects an ordinary step")
				_expect(controller.step_by_cell.get(Vector2i(row, far_file)) == target, "either square on the far file selects castling")
			var click := Vector2i(back, far_file)
			if kingside:
				adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
				await controller._on_square_clicked(click)
			else:
				adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
				await controller._on_touch_square_clicked(click)
				_expect(controller.preview_step == target and live_king.coordinate == king.coordinate, "first tap previews the castle")
				await controller._on_touch_square_clicked(click)
			_expect(live_king.coordinate == target and live_king.has_moved and live_rook.coordinate == rook_to and live_rook.has_moved, "king and rook finish the castle on the expected squares")
			for cell in ChessPieceCatalog.footprint(king.type_id, target):
				_expect(model.board[cell.x][cell.y] == live_king, "all four destination squares contain the same king")
			_expect(body.position.is_equal_approx(board.get_piece_rest_position(body, target)), "castling leaves the rendered king centered over its new footprint")
			_expect(silent.status == ChessCoreStepResult.Status.COMPLETED and ChessPositionCodec.to_json(model.capture_position(), false) == ChessPositionCodec.to_json(ClassicChessCore.export_position(silent.state), false), "AI simulation and live castling agree")
			_expect(model.get_live_authority_diagnostics().projection_mismatches == 0, "the live board projects the compound move exactly")
	game.queue_free()
	await get_tree().process_frame


func _melee() -> void:
	for hp in [Vector2i(1, 1), Vector2i(1, 2), Vector2i(2, 2)]:
		var king := LeviathanKing.new("white", Vector2i(4, 3))
		var rook := Rook.new("black", Vector2i(3, 4))
		rook.max_hp = hp.y
		rook.current_hp = hp.x
		var pawn := Pawn.new("black", Vector2i(3, 3))
		var black := ClassicKing.new("black", Vector2i(0, 7))
		var model := _model([king, pawn, rook, black])
		var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
		var action := _find_action(state, king.piece_id, ChessCoreAction.Kind.MOVE, pawn.coordinate)
		var silent := DupreClassicCoreBackend.resolve(state, DupreClassicCoreBackend.describe(action))
		var old := king.coordinate
		_expect(await model.submit_move(king, pawn.coordinate), "live two-target step succeeds")
		_expect(king.coordinate == (Vector2i(3, 3) if hp.y == 1 else old), "multi-HP targets trigger attack-and-return, including on a finishing blow")
		_expect((model.find_piece_by_id(rook.piece_id) == null) == (hp.x == 1), "leading-edge rook takes one damage")
		_expect(model.find_piece_by_id(pawn.piece_id) == null, "other defender dies even on return")
		_expect(ChessPositionCodec.to_json(model.capture_position(), false) == ChessPositionCodec.to_json(ClassicChessCore.export_position(silent.state), false), "silent and live double hit agree")
		_expect(model.get_live_authority_diagnostics().projection_mismatches == 0, "live projection agrees")
		model.queue_free()


func _animated_contact(side: String, defender_hp: Array[int]) -> void:
	var game := preload("res://scenes/chess_game.tscn").instantiate() as ChessGame
	game.play_opening_presentation = false
	game.control_mode = ChessGame.ControlMode.PLAYER_VS_PLAYER
	add_child(game)
	await get_tree().process_frame
	var model := game.model
	var board := game.get_node("CanvasLayer/ChessBoard") as ChessBoardView
	var adapter := game.get_node("ChessPresentationAdapter") as ChessPresentationAdapter
	var position := ChessPositionPresets.empty()
	var enemy := "black" if side == "white" else "white"
	var origin := Vector2i(4, 2)
	var anchor := origin + Vector2i(0, 1)
	position.current_turn = side
	ChessPositionPresets._add(position, &"leviathan_king", side, origin)
	ChessPositionPresets._add(position, &"classic_king", enemy, Vector2i(0, 7))
	for i in defender_hp.size():
		ChessPositionPresets._add(position, &"rook", enemy, Vector2i(4 + i, 4))
		position.pieces.back().max_hp = defender_hp[i]
		position.pieces.back().current_hp = defender_hp[i]
	_expect(model.load_position(position), "animated contact fixture loads")
	var king := model.get_king(side)
	var body := adapter.get_piece_view(king) as PieceView
	var start := body.position
	var magic: ChessKingMagicController = adapter.king_magic_controllers[king]
	magic.profile = magic.profile.duplicate(true)
	var move: Resource = magic.profile.movement_profile
	move.knockoff_upward_speed = 0.0
	move.knockoff_gravity = 1.0
	move.knockoff_horizontal_speed = 3000.0
	move.knockoff_angular_speed = 0.0
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)

	var seen := {"commands": 0, "clacks": 0, "sounds": 0, "flights": 0, "hits": 0}
	var impact_frames: Array[int] = []
	magic.hand_command_reached.connect(func(): seen.commands += 1)
	magic.capture_impact.connect(func(defender: PieceView):
		impact_frames.append(Engine.get_process_frames())
		var launch := defender.position
		defender.tree_exiting.connect(func():
			seen.flights += 1
			_expect(absf(defender.position.y - launch.y) < 2.0 and is_zero_approx(defender.rotation), "flight uses the configured gravity and spin")
			_expect(not board.get_viewport_rect().has_point(defender.position), "captured view clears the viewport")
		, CONNECT_ONE_SHOT))
	board.child_entered_tree.connect(func(node: Node):
		if node is ChessCaptureClackEffect: seen.clacks += 1
		if node.name == "MagicalCaptureSound": seen.sounds += 1)
	model.piece_damaged.connect(func(_victim, _amount, _hp, _max_hp):
		seen.hits += 1
		_expect(not body.position.is_equal_approx(start), "damage is presented at contact"))
	_expect(await model.submit_move(king, anchor), "real action plays the contact animation")
	await get_tree().process_frame
	var kills := defender_hp.count(1)
	var advances := kills == defender_hp.size()
	_expect(seen.commands == 1, "one magical hand command per attack")
	_expect(seen.clacks == kills and seen.sounds == mini(kills, 1), "one marker per captured defender and one clack per impact")
	_expect(seen.flights == kills and seen.hits == defender_hp.size(), "each defender receives its own outcome")
	_expect(impact_frames.size() == kills, "one magical impact per captured defender")
	if impact_frames.size() == 2:
		_expect(impact_frames[0] == impact_frames[1], "both knockoffs start on the same frame")
	_expect(body.position.is_equal_approx(board.get_piece_rest_position(body, anchor) if advances else start), "king lands or rebounds at its authored footprint position")
	_expect(model.get_live_authority_diagnostics().projection_mismatches == 0, "animated contact preserves core and live parity")
	game.queue_free()
	await get_tree().process_frame


func _waves() -> void:
	for side in ["white", "black"]:
		var home := 7 if side == "white" else 0
		var forward := -1 if side == "white" else 1
		var enemy := "black" if side == "white" else "white"
		var king := LeviathanKing.new(side, Vector2i(4, 4))
		king.set_cooldown(0)
		var opponent := LeviathanKing.new(enemy, Vector2i(3, 1))
		var rook := Rook.new(side, Vector2i(home, 0))
		var pawn := Pawn.new(side, Vector2i(home + forward, 0))
		var edge := Bishop.new(enemy, Vector2i(7 - home, 0))
		var promoting := Pawn.new(side, Vector2i(7 - home - forward, 1))
		var model := _model([king, opponent, rook, pawn, edge, promoting], side)
		var anchor := Vector2i(home, 0)
		_expect(model.get_active_ability_targets(king).size() == 7, "seven adjacent pairs")
		_expect(await model.submit_active_ability(king, anchor), "casts in live match")
		var position := model.capture_position()
		var due := int(position.autonomous_entities[0].custom_state.landing_turn)
		_expect(due == 3, "wave cast on move one is due on move three")
		_expect(king.cooldown_reset_pending, "casting schedules recharge on the next owner turn")
		_expect(await model.submit_move(opponent, opponent.coordinate + Vector2i.RIGHT), "enter caster's next turn")
		_expect(king.current_cooldown == 3 and model.get_active_ability_targets(king).is_empty(),
			"the live authoritative recharge starts at three and prevents an immediate recast")
		var malformed := position.copy()
		malformed.autonomous_entities[0].coordinate.y = 7
		_expect(not ClassicChessCore.import_position(malformed).ok, "wave pair cannot start on the h-file")
		malformed = position.copy()
		malformed.autonomous_entities[0].custom_state.landing_turn = 1.5
		_expect(not ClassicChessCore.import_position(malformed).ok, "reject fractional wave timing")
		malformed = position.copy()
		malformed.autonomous_entities[0].source_piece_id = rook.piece_id
		_expect(not ClassicChessCore.import_position(malformed).ok, "wave must belong to its caster")
		var erased: ChessPosition = ChessPositionEditor.remove_piece(position, king.coordinate + Vector2i.ONE).position
		_expect(erased != null and erased.autonomous_entities.is_empty(), "erasing the caster from a corner clears its pending wave")
		_expect(model.load_position(ChessPositionCodec.from_json(ChessPositionCodec.to_json(position, false)).position), "armed wave survives save and restore")
		# Enter the caster's turn immediately before impact, with both edge
		# pawns ready to promote and one opposing back-rank collision.
		position.current_turn = enemy
		position.global_turn_number = due - (1 if side == "white" else 0)
		var extra := Pawn.new(side, Vector2i(7 - home - forward, 0))
		position.pieces.append(extra.capture_piece_state())
		extra.free()
		_expect(model.load_position(position), "turn-entry fixture loads")
		var choices: Array = []
		model.promotion_selection_requested.connect(func(p, _options):
			choices.append(p.color)
			model.call_deferred("submit_promotion_selection", &"knight"))
		opponent = model.get_king(enemy)
		var target := opponent.coordinate + Vector2i.RIGHT
		_expect(await model.submit_move(opponent, target), "impact and promotion settle in live play")
		_expect(model.board[home][0] == null and model.board[home + forward * 2][0] is Pawn, "front-to-back collision kills rook and pushes pawn just once")
		_expect(model.board[7 - home][0] == null, "back-rank blocker damaged on its own sweep rank")
		_expect(model.board[7 - home][1] is Knight and choices == [side], "surviving pawn owner chooses after the wave")
		_expect(model.autonomous_entities.is_empty() and model.get_live_authority_diagnostics().projection_mismatches == 0, "hazard consumed exactly once with live parity")
		model.queue_free()


func _flank() -> void:
	var king := LeviathanKing.new("black", Vector2i(2, 3))
	var rook := Rook.new("white", Vector2i(3, 7))
	var model := _model([king, rook, ClassicKing.new("white", Vector2i(7, 7))])
	var map := DupreTacticalMap.from_model(model)
	_expect(map.king_attackers("black") == [rook], "Dupre detects a rook threatening only a flank")
	_expect(await model.submit_move(rook, Vector2i(3, 4)), "flank is a legal attack target")
	_expect(king.current_hp == 8 and rook.coordinate == Vector2i(3, 7), "one shared HP lost on flank hit")
	model.queue_free()


func _area_and_immunity() -> void:
	var king := LeviathanKing.new("white", Vector2i(4, 3))
	var cannon := CannonKing.new("black", Vector2i(0, 0))
	var model := _model([king, cannon])
	var position := model.capture_position()
	var mortar := ChessAutonomousEntityState.new()
	mortar.type_id = &"arc_mortar"
	mortar.entity_id = "mortar_fixture"
	mortar.coordinate = king.coordinate
	mortar.owner_color = "black"
	mortar.custom_state = {"landing_turn": 1}
	position.autonomous_entities.append(mortar)
	_expect(model.load_position(position), "full footprint mortar fixture loads")
	king = model.get_king("white")
	# The leftward step leaves two occupied cells in the original target area.
	_expect(await model.submit_move(king, king.coordinate + Vector2i.LEFT), "step through own previous cells")
	_expect(king.current_hp == 8, "one blast across two cells deals one damage")
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var rhetorician := ChessCorePiece.new()
	rhetorician.type_id = &"rhetorician_king"
	rhetorician.color = "black"
	rhetorician.coordinate = king.coordinate + Vector2i(2, 0)
	_expect(RhetoricianCoreRules.active_targets(state, rhetorician).is_empty(), "Ancient One prevents Compel targeting")
	model.queue_free()


func _double_promotion() -> void:
	var king := LeviathanKing.new("white", Vector2i(4, 3))
	var enemy := ClassicKing.new("black", Vector2i(0, 6))
	var model := _model([king, enemy, Pawn.new("white", Vector2i(1, 0)), Pawn.new("white", Vector2i(1, 1))], "black")
	var position := model.capture_position()
	var wave := ChessAutonomousEntityState.new()
	wave.entity_id = "wave_fixture"
	wave.type_id = &"tidal_wave"
	wave.source_piece_id = king.piece_id
	wave.owner_color = "white"
	wave.coordinate = Vector2i(7, 0)
	wave.custom_state = {"landing_turn": 2}
	position.autonomous_entities.append(wave)
	_expect(model.load_position(position), "pending wave promotion fixture loads")
	var files := []
	model.promotion_selection_requested.connect(func(pawn, _options):
		files.append(pawn.coordinate.y)
		model.call_deferred("submit_promotion_selection", &"rook" if files.size() == 1 else &"bishop"))
	_expect(await model.submit_move(model.get_king("black"), Vector2i(1, 6)), "two choices complete in one turn entry")
	_expect(files == [0, 1] and model.board[0][0] is Rook and model.board[0][1] is Bishop, "two promotions in sweep order")
	_expect(model.current_turn == "white" and model.get_live_authority_diagnostics().projection_mismatches == 0, "promotion resumes on the due turn once")
	model.queue_free()


func _sandbox_controls() -> void:
	var sandbox = preload("res://scenes/sandbox/board_sandbox.tscn").instantiate()
	add_child(sandbox)
	var model: ChessBoardModel = sandbox.model
	sandbox._on_preset_selected(0)
	var opening := ChessPositionCodec.to_json(model.capture_position(), false)
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT
	for side in ["white", "black"]:
		sandbox.piece_palette.piece_drag_requested.emit(&"leviathan_king", side)
		sandbox.interaction._on_square_entered(Vector2i(6 if side == "white" else 0, 3))
		sandbox.interaction._input(release)
		if side == "white":
			_expect(model.capture_position().pieces.size() == 29 and sandbox.history.cursor == 1, "one palette drop replaces four opening pieces in one edit")
			sandbox.undo()
			_expect(ChessPositionCodec.to_json(model.capture_position(), false) == opening, "undo restores every replaced piece and its state")
			sandbox.redo()
	var both := ChessPositionCodec.to_json(model.capture_position(), false)
	sandbox.editor.select_cursor_tool()
	sandbox.interaction._on_square_pressed(Vector2i(7, 4))
	sandbox.interaction._on_square_entered(Vector2i(7, 5))
	sandbox.interaction._input(release)
	_expect(model.board[6][4] is LeviathanKing and model.board[7][5] == model.board[6][4] and model.capture_position().pieces.size() == 24, "dragging a corner preserves the grip and replaces the bishop and pawn on the leading edge")
	sandbox.undo()
	_expect(ChessPositionCodec.to_json(model.capture_position(), false) == both, "undo restores the previous footprint and its neighbors")
	sandbox.piece_palette.piece_drag_requested.emit(&"leviathan_king", "white")
	sandbox.interaction._on_square_entered(Vector2i(7, 7))
	_expect(sandbox.interaction.requested_cursor_shape == Input.CURSOR_FORBIDDEN, "a partial footprint cannot be dropped")
	sandbox.interaction._input(release)
	_expect(ChessPositionCodec.to_json(model.capture_position(), false) == both and sandbox.history.cursor == 2, "a partial drop preserves all pieces and history")
	var king := model.get_king("white")
	var controller: ChessBoardController = sandbox.game.controller
	var board: ChessBoardView = sandbox.get_node("ChessGame/CanvasLayer/ChessBoard")
	var body := board.get_piece_node(king.coordinate) as PieceView
	_expect(board.get_node("Pieces").get_child_count() == 26, "one rendered view per piece")
	for color in ["white", "black"]:
		board.set_viewing_color(color)
		var center := (board.grid_to_screen(6, 3) + board.grid_to_screen(7, 4)) * 0.5
		var rest: Vector2 = center + body.art_profile.board_offset * board.get_world_scale()
		_expect(body.position.distance_to(rest) < 1.5, "body uses its authored offset from center in " + color + " orientation")
	_expect(body.sprite.texture.resource_path.ends_with("white_leviathan.png"), "White uses authored Leviathan art")
	_expect(board.get_piece_node(Vector2i(1, 4)).sprite.texture.resource_path.ends_with("black_leviathan.png"), "Black uses authored Leviathan art")
	controller.configure_player_controlled_colors(["white", "black"])
	for cell in ChessPieceCatalog.footprint(king.type, king.coordinate):
		controller.deselect_piece()
		controller._on_square_clicked(cell)
		_expect(controller.selected_piece == king, "all body cells select the same king")
	var next := king.coordinate + Vector2i(-1, 0)
	await controller._on_touch_square_clicked(next)
	_expect(king.coordinate != next and controller.preview_step == next, "first tap previews direction")
	await controller._on_touch_square_clicked(next + Vector2i(0, 1))
	_expect(king.coordinate == next, "second tap on same leading edge confirms")
	await _record_wave(sandbox, board)
	sandbox.queue_free()
	await get_tree().process_frame


func _record_wave(sandbox, board: ChessBoardView) -> void:
	var model: ChessBoardModel = sandbox.model
	var opening := ChessPositionPresets.normal_start(&"leviathan_king", &"leviathan_king")
	for piece in opening.pieces:
		if piece.type_id == &"leviathan_king":
			piece.current_cooldown = 0
			piece.initial_cooldown_turn_pending = false
	sandbox._start_live_from_position(opening, "Wave replay")
	sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.DISABLED)
	sandbox._set_speed(4)
	sandbox._set_mode(sandbox.Mode.PLAY)
	_expect(await model.submit_active_ability(model.get_king("white"), Vector2i(7, 0)), "recorded wave cast")
	var armed := ChessPositionCodec.to_json(model.capture_position(), false)
	var adapter := sandbox.get_node("ChessGame/ChessPresentationAdapter") as ChessPresentationAdapter
	var marker: Node2D = adapter.autonomous_entity_views[model.autonomous_entities[0].entity_id]
	board.set_viewing_color("white")
	var white_polygon := (marker.get_child(0) as Polygon2D).polygon
	board.set_viewing_color("black")
	_expect(white_polygon != (marker.get_child(0) as Polygon2D).polygon, "armed wave warning follows the rotated board")
	_expect(await model.submit_move(model.board[1][6], Vector2i(2, 6)), "first reply to recorded cast")
	_expect(await model.submit_move(model.get_king("white"), Vector2i(5, 3)), "caster gets an intervening turn")
	_expect(model.autonomous_entities.size() == 1, "wave remains armed for the intervening turn")
	_expect(await model.submit_move(model.board[2][6], Vector2i(3, 6)), "second reply triggers recorded impact")
	var landed := ChessPositionCodec.to_json(model.capture_position(), false)
	_expect(model.autonomous_entities.is_empty() and model.board[7][0] == null, "recorded wave knocks blocked rook away")
	sandbox._set_mode(sandbox.Mode.EDIT)
	sandbox.undo()
	_expect(model.autonomous_entities.size() == 1, "undo restores pending wave")
	sandbox.redo()
	_expect(ChessPositionCodec.to_json(model.capture_position(), false) == landed, "redo restores exact impact state")
	var record = sandbox._record_from_history()
	var encoded: String = sandbox.GameRecordCodec.to_json(record, false)
	sandbox.reset()
	_expect(model.board[7][0] is Rook and model.autonomous_entities.is_empty(), "reset restores the opening")
	_expect(sandbox.import_record_text(encoded), "match record reopens")
	await sandbox._replay_next_turn()
	_expect(ChessPositionCodec.to_json(model.capture_position(), false) == armed, "animated replay recreates the armed wave")
	for _turn in range(3):
		await sandbox._replay_next_turn()
	_expect(ChessPositionCodec.to_json(model.capture_position(), false) == landed, "animated replay recreates all wave consequences")


func _dupre_match() -> void:
	for side in ["white", "black"]:
		var enemy := "white" if side == "black" else "black"
		var king := LeviathanKing.new(side, Vector2i(3, 3))
		king.set_cooldown(0)
		var target := ClassicKing.new(enemy, Vector2i(2, 4))
		var far_rank := 7 if side == "black" else 0
		var model := _model([king, target, Queen.new(enemy, Vector2i(far_rank, 6)), Rook.new(enemy, Vector2i(far_rank, 7))], side)
		var cpu := ChessCpuPlayer.new()
		cpu.model = model
		add_child(cpu)
		cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
		cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, side)
		cpu.set_random_seed(91)
		_expect(await cpu.step(), "Dupre executes a Leviathan move for " + side)
		_expect(model.battle_over and model.battle_result == side, "Dupre takes exposed non-anchor winning contact")
		cpu.queue_free()
		model.queue_free()
		await get_tree().process_frame


func _model(pieces: Array, turn := "white") -> ChessBoardModel:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	add_child(model)
	for _row in range(8):
		model.board.append([null, null, null, null, null, null, null, null])
	model.is_initialized = true
	model.current_turn = turn
	for piece in pieces:
		model.add_piece(piece, piece.coordinate)
	return model


func _find_action(state: ChessCoreState, piece_id: String, kind: int, target: Vector2i) -> ChessCoreAction:
	for action in ClassicChessCore.legal_actions(state, state.current_turn):
		if action.piece_id == piece_id and action.kind == kind and action.target == target:
			return action
	return null


func _expect(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures.append(message)
