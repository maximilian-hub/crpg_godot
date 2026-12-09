extends Node

var failures: Array[String] = []
var checks := 0


func _ready() -> void:
	_test_engulf_lifecycle()
	_test_engulf_targeting()
	_test_blocked_release_waits_for_space()
	_test_split_reaction()
	await _test_dupre_split_pair("white")
	await _test_dupre_split_pair("black")
	_test_dupre_split_tradeoffs()
	_test_lethal_damage_does_not_split()
	_test_import_validation()
	_test_dupre_generic_support()
	_test_visual_identity()
	await _test_live_engulf_conformance()
	if failures.is_empty():
		print("SLIME CORE CHARACTERIZATION: PASS (", checks, " checks)")
		get_tree().quit(0)
		return
	printerr("SLIME CORE CHARACTERIZATION: FAIL")
	for failure in failures:
		printerr(" - ", failure)
	get_tree().quit(1)


func _test_engulf_lifecycle() -> void:
	var slime := SlimeKing.new("white", Vector2i(4, 4)); slime.set_cooldown(0); slime.initial_cooldown_turn_pending = false
	var cargo := Rook.new("black", Vector2i(4, 5))
	var other_piece := Knight.new("white", Vector2i(7, 0))
	var model := _model([slime, cargo, other_piece, ClassicKing.new("black", Vector2i(0, 0))])
	var imported = ClassicChessCore.import_position(model.capture_position())
	_expect(imported.ok, "valid Slime position imports")
	var state: ChessCoreState = imported.state
	var action := _find_action(state, slime.piece_id, ChessCoreAction.Kind.ACTIVE_ABILITY, cargo.coordinate)
	_expect(action != null, "Engulf targets an adjacent enemy non-king")
	var result := ClassicChessCore.resolve_action(state, action)
	_expect(result.status == ChessCoreStepResult.Status.COMPLETED and result.state.current_turn == "black", "Engulf completes without a duration prompt")
	var core_slime := result.state.piece_by_id(slime.piece_id)
	_expect(core_slime.coordinate == cargo.coordinate and result.state.piece_by_id(cargo.piece_id) == null and SlimeCoreRules.is_engulfing(core_slime) and SlimeCoreRules.turns_remaining(core_slime) == 2, "Engulf moves the King and begins its fixed two-turn window")
	var encoded := ChessPositionCodec.to_json(ClassicChessCore.export_position(result.state), false)
	var decoded := ChessPositionCodec.from_json(encoded)
	_expect(decoded.position != null and ClassicChessCore.import_position(decoded.position).ok, "settled Engulf state round-trips through the position codec")
	var black_move := _find_action(result.state, result.state.occupant(Vector2i(0, 0)).piece_id, ChessCoreAction.Kind.MOVE, Vector2i(0, 1))
	result = ClassicChessCore.resolve_action(result.state, black_move)
	var first_owner_turn := result.state
	var first_actions := ClassicChessCore.legal_actions(first_owner_turn, "white")
	var optional_spit := _find_action(first_owner_turn, slime.piece_id, ChessCoreAction.Kind.ACTIVE_ABILITY, Vector2i(3, 4))
	_expect(result.status == ChessCoreStepResult.Status.COMPLETED and result.state.pending_choice == null and SlimeCoreRules.turns_remaining(result.state.piece_by_id(slime.piece_id)) == 1, "the first owner turn offers release without forcing it")
	_expect(optional_spit != null and first_actions.any(func(candidate): return candidate.piece_id == other_piece.piece_id) and first_actions.all(func(candidate): return candidate.piece_id != slime.piece_id or candidate.kind == ChessCoreAction.Kind.ACTIVE_ABILITY), "the first owner turn offers Spit Out or another piece's move while the Slime remains immobilized")
	var optional_result := ClassicChessCore.resolve_action(first_owner_turn, optional_spit)
	var optional_release := optional_result.state.occupant(Vector2i(3, 4))
	_expect(optional_result.status == ChessCoreStepResult.Status.COMPLETED and optional_result.state.current_turn == "black" and optional_release != null and optional_release.piece_id == cargo.piece_id, "optional Spit Out uses the active-ability flow and consumes the turn")

	var other_move := _find_action(first_owner_turn, other_piece.piece_id, ChessCoreAction.Kind.MOVE, Vector2i(6, 2))
	result = ClassicChessCore.resolve_action(first_owner_turn, other_move)
	var second_black_move := _find_action(result.state, result.state.occupant(Vector2i(0, 1)).piece_id, ChessCoreAction.Kind.MOVE, Vector2i(0, 0))
	result = ClassicChessCore.resolve_action(result.state, second_black_move)
	_expect(result.status == ChessCoreStepResult.Status.PENDING_CHOICE and result.choice.kind == &"engulf_release", "the second owner turn forces Spit Out when an adjacent square is available")
	result = ClassicChessCore.resolve_choice(result.state, Vector2i(3, 4))
	var released := result.state.occupant(Vector2i(3, 4))
	_expect(result.status == ChessCoreStepResult.Status.COMPLETED and result.state.current_turn == "black", "forced release consumes the Slime side's turn")
	_expect(released != null and released.piece_id == cargo.piece_id and released.type_id == &"rook" and not SlimeCoreRules.is_engulfing(result.state.piece_by_id(slime.piece_id)), "forced release restores the original piece identity and clears Engulf")
	model.free()


func _test_engulf_targeting() -> void:
	var slime := SlimeKing.new("white", Vector2i(4, 4)); slime.set_cooldown(0); slime.initial_cooldown_turn_pending = false
	var ally := Bishop.new("white", Vector2i(4, 3))
	var enemy := Rook.new("black", Vector2i(4, 5))
	var enemy_king := ClassicKing.new("black", Vector2i(3, 4))
	var model := _model([slime, ally, enemy, enemy_king])
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var targets := SlimeCoreRules.active_targets(state, state.piece_by_id(slime.piece_id))
	_expect(ally.coordinate in targets and enemy.coordinate in targets and enemy_king.coordinate not in targets, "Engulf accepts adjacent friendly or enemy non-kings and rejects kings")
	model.free()


func _test_blocked_release_waits_for_space() -> void:
	var slime := SlimeKing.new("white", Vector2i(4, 4)); slime.set_cooldown(0); slime.initial_cooldown_turn_pending = false
	var cargo := Bishop.new("black", Vector2i(4, 5))
	var blocking_rook := Rook.new("black", Vector2i(4, 2))
	var movable_pawn := Pawn.new("white", Vector2i(3, 4))
	var other_piece := Knight.new("white", Vector2i(7, 0))
	var pieces: Array = [
		slime, cargo, blocking_rook, movable_pawn, other_piece,
		ClassicKing.new("black", Vector2i(0, 0)),
		Pawn.new("white", Vector2i(3, 5)), Pawn.new("white", Vector2i(3, 6)),
		Pawn.new("white", Vector2i(4, 6)), Pawn.new("white", Vector2i(5, 4)),
		Pawn.new("white", Vector2i(5, 5)), Pawn.new("white", Vector2i(5, 6)),
	]
	var model := _model(pieces)
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var result := ClassicChessCore.resolve_action(state, _find_action(state, slime.piece_id, ChessCoreAction.Kind.ACTIVE_ABILITY, cargo.coordinate))
	var close_gap := _find_action(result.state, blocking_rook.piece_id, ChessCoreAction.Kind.MOVE, Vector2i(4, 4))
	result = ClassicChessCore.resolve_action(result.state, close_gap)
	var other_move := _find_action(result.state, other_piece.piece_id, ChessCoreAction.Kind.MOVE, Vector2i(6, 2))
	result = ClassicChessCore.resolve_action(result.state, other_move)
	var black_move := _find_action(result.state, result.state.occupant(Vector2i(0, 0)).piece_id, ChessCoreAction.Kind.MOVE, Vector2i(0, 1))
	result = ClassicChessCore.resolve_action(result.state, black_move)
	_expect(result.status == ChessCoreStepResult.Status.COMPLETED and result.state.current_turn == "white" and result.state.pending_choice == null, "a due release waits when every adjacent square is occupied")
	_expect(SlimeCoreRules.is_engulfing(result.state.piece_by_id(slime.piece_id)), "blocked release keeps the cargo safely engulfed")
	var white_actions := ClassicChessCore.legal_actions(result.state, "white")
	_expect(white_actions.all(func(action): return action.piece_id != slime.piece_id) and white_actions.any(func(action): return action.piece_id == movable_pawn.piece_id), "other allied pieces may act while release is blocked")
	model.free()


func _test_split_reaction() -> void:
	var slime := SlimeKing.new("white", Vector2i(4, 4)); slime.initial_cooldown_turn_pending = false
	var attacker := Rook.new("black", Vector2i(4, 6))
	var model := _model([slime, attacker, ClassicKing.new("black", Vector2i(0, 0))], "black")
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var attack := _find_action(state, attacker.piece_id, ChessCoreAction.Kind.MOVE, slime.coordinate)
	var result := ClassicChessCore.resolve_action(state, attack)
	_expect(result.status == ChessCoreStepResult.Status.PENDING_CHOICE and result.choice.kind == &"split" and result.choice.remaining_selections == 2, "surviving damage queues two Split selections")
	var first: Vector2i = result.choice.options[0]
	result = ClassicChessCore.resolve_choice(result.state, first)
	_expect(result.status == ChessCoreStepResult.Status.PENDING_CHOICE and result.choice.kind == &"split", "first Split summon requests the second square")
	var second: Vector2i = result.choice.options[0]
	result = ClassicChessCore.resolve_choice(result.state, second)
	var pawns := result.state.pieces.filter(func(piece): return piece.type_id == &"slime_pawn")
	_expect(result.status == ChessCoreStepResult.Status.COMPLETED and pawns.size() == 2, "second Split selection resumes and completes the interrupted action")
	_expect(pawns.all(func(piece): return not piece.stunned and piece.stun_timer == 0), "Split pawns have no summoning sickness")
	model.free()


func _test_lethal_damage_does_not_split() -> void:
	var slime := SlimeKing.new("white", Vector2i(4, 4)); slime.current_hp = 1; slime.initial_cooldown_turn_pending = false
	var attacker := Rook.new("black", Vector2i(4, 6))
	var model := _model([slime, attacker, ClassicKing.new("black", Vector2i(0, 0))], "black")
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var result := ClassicChessCore.resolve_action(state, _find_action(state, attacker.piece_id, ChessCoreAction.Kind.MOVE, slime.coordinate))
	_expect(result.status == ChessCoreStepResult.Status.COMPLETED and result.state.battle_over and result.state.pending_choice == null, "lethal damage ends battle without Split")
	model.free()


func _test_dupre_split_pair(side: String) -> void:
	var flip := func(row, column): return Vector2i(row if side == "white" else 7-row, column)
	var enemy := "black" if side == "white" else "white"
	var slime := SlimeKing.new(side, flip.call(4,4))
	var rook := Rook.new(enemy, flip.call(4,7))
	var queen := Queen.new(enemy, flip.call(2,2))
	var model := _model([slime, rook, queen, ClassicKing.new(enemy, flip.call(0,0))], enemy)
	_expect(model.set_live_authority(ChessBoardModel.LiveAuthority.CLASSIC_CORE), "load Split pair fixture")
	var root: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var hit := _find_action(root, rook.piece_id, ChessCoreAction.Kind.MOVE, slime.coordinate)
	var r := ClassicChessCore.resolve_action(root, hit)
	var settled := DupreClassicCoreBackend.resolve(root, DupreClassicCoreBackend.describe(hit))
	_expect(settled.status == ChessCoreStepResult.Status.COMPLETED and settled.resolved_reaction_colors == [side,side], "Dupre simulation settles and accounts for both Split selections")
	_expect(await model.submit_move(rook, slime.coordinate), "live rook hit triggers Split")
	var brain := DupreAiBrain.new(null)
	var placements: Array[Vector2i] = []
	for _i in range(2):
		var live := model.get_pending_reaction()
		if live.is_empty() or r.status != ChessCoreStepResult.Status.PENDING_CHOICE:
			_expect(false, "pending Split for both selectors"); break
		var expected = DupreClassicCoreBackend._best_slime_choice(r.state, r.choice)
		var actual = brain.choose_reaction_target(model, slime, "split", live.event_data, live.targets)
		_expect(actual is Vector2i and actual in live.targets and actual == expected, "%s: live and simulated Split agree" % side)
		if not actual is Vector2i: break
		placements.append(actual)
		_expect(await model.submit_reaction_selection(actual), "live placement accepted")
		r = ClassicChessCore.resolve_choice(r.state, actual)
	var shield: Vector2i = flip.call(4,5)
	var counter: Vector2i = flip.call(3,3)
	_expect(shield in placements and counter in placements, "%s blocks the rook and prepares to take the checking queen" % side)
	var pawn: ChessCorePiece = settled.state.occupant(counter)
	if pawn != null:
		var take := _find_action(settled.state, pawn.piece_id, ChessCoreAction.Kind.MOVE, queen.coordinate)
		_expect(take != null and settled.state.current_turn == side and settled.state.piece_by_id(queen.piece_id) != null, "queen capture is immediately playable, not automatic")
		if take != null:
			var after := ClassicChessCore.resolve_action(settled.state, take)
			_expect(after.state.piece_by_id(queen.piece_id) == null and ClassicChessCore.attackers(after.state, slime.coordinate, enemy).is_empty(), "queen really falls and neither of the two attackers can hit Slime")
	_expect(root.occupant(shield) == null and root.occupant(counter) == null, "speculative Split never edits the parent position")
	model.free()


func _test_dupre_split_tradeoffs() -> void:
	var slime := SlimeKing.new("white", Vector2i(4,4))
	var rook := Rook.new("black", Vector2i(4,7))
	var knight := Knight.new("black", Vector2i(2,4))
	var model := _model([slime, rook, knight, Queen.new("black", Vector2i(3,6)), ClassicKing.new("black", Vector2i(0,0))], "black")
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var choice := ChessCoreChoice.new()
	choice.kind = &"split"; choice.piece_id = slime.piece_id
	choice.options = [Vector2i(4,5), Vector2i(3,3)]
	var pick := func(): return DupreClassicCoreBackend._best_slime_choice(state, choice)
	# f4 blocks the rook but taking the queen from there reopens its line.
	var bishop := ChessCorePiece.new()
	bishop.type_id = &"bishop"; bishop.color = "black"; bishop.coordinate = Vector2i(2,2); bishop.piece_id = "split-bishop"
	state.add_piece(bishop)
	var valuable := state.occupant(Vector2i(3,6))
	# The knight would be taken from d5, reopening the bishop's line too;
	# use a durable knight to test that merely damaging it leaves the block.
	var durable := state.piece_by_id(knight.piece_id)
	durable.max_hp = 2; durable.current_hp = 2
	_expect(pick.call() == Vector2i(3,3), "do not count a queen capture and the shield it abandons as simultaneous")
	state.remove_piece(bishop); state.remove_piece(state.piece_by_id(rook.piece_id))
	_expect(pick.call() == Vector2i(4,5), "with no rook to shield against, prefer capturing a queen to chipping another piece")
	state.remove_piece(valuable)
	durable.max_hp = 1; durable.current_hp = 1
	var queen2 := ChessCorePiece.new()
	queen2.type_id = &"queen"; queen2.color = "black"; queen2.coordinate = Vector2i(3,6); queen2.piece_id = "queen2"
	state.add_piece(queen2)
	_expect(pick.call() == Vector2i(4,5), "an immediately capturable queen outranks an immediately capturable knight")
	model.free()

	slime = SlimeKing.new("white", Vector2i(4,4))
	rook = Rook.new("black", Vector2i(4,7))
	var enemy_king := ClassicKing.new("black", Vector2i(2,6))
	enemy_king.current_hp = 1
	model = _model([slime, rook, enemy_king], "white")
	state = ClassicChessCore.import_position(model.capture_position()).state
	# A one-HP king on g6 is a winning hit from f5 unless Black acts first.
	choice.piece_id = slime.piece_id; choice.options = [Vector2i(4,5), Vector2i(3,5)]
	_expect(DupreClassicCoreBackend._best_slime_choice(state, choice) == Vector2i(4,5), "when Black gets the next move, block the rook over a speculative winning hit")
	state.current_turn = "black"
	_expect(DupreClassicCoreBackend._best_slime_choice(state, choice) == Vector2i(3,5), "when White acts next, the immediate winning hit beats blocking")
	state.current_turn = "white"; state.resolution_context["turn_switched"] = true
	_expect(DupreClassicCoreBackend._best_slime_choice(state, choice) == Vector2i(3,5), "a turn-entry Split uses the already-switched side")
	state.socratic_turns_by_color["white"] = 1
	_expect(DupreClassicCoreBackend._best_slime_choice(state, choice) == Vector2i(4,5), "do not bank a chosen capture on a forced Socratic turn")
	model.free()

	slime = SlimeKing.new("white", Vector2i(1,4))
	model = _model([slime, ClassicKing.new("black", Vector2i(7,0))], "black")
	state = ClassicChessCore.import_position(model.capture_position()).state
	choice.piece_id = slime.piece_id; choice.options = [Vector2i(0,4), Vector2i(2,4)]
	_expect(DupreClassicCoreBackend._best_slime_choice(state, choice) == Vector2i(2,4), "avoid a terminal-rank summon that immediately vanishes")
	choice.options = [Vector2i(0,4)]
	_expect(DupreClassicCoreBackend._best_slime_choice(state, choice) == Vector2i(0,4), "mandatory doomed-only choice still resolves")
	model.free()


func _test_import_validation() -> void:
	var model := _model([SlimeKing.new("white", Vector2i(4, 4)), ClassicKing.new("black", Vector2i(0, 0))])
	var position := model.capture_position()
	position.pieces[0].custom_state["mystery"] = 1
	_expect(not ClassicChessCore.import_position(position).ok, "unknown Slime custom state is rejected")
	model.free()


func _test_dupre_generic_support() -> void:
	_expect(ChessKingAiRegistry.supports_dupre(&"slime_king") and ChessKingAiRegistry.dupre_support_level(&"slime_king") == ChessKingAiLayer.SupportLevel.ENHANCED, "Slime King advertises enhanced Dupre support")
	var slime := SlimeKing.new("white", Vector2i(4, 4)); slime.set_cooldown(0); slime.initial_cooldown_turn_pending = false
	var enemy := Queen.new("black", Vector2i(4, 5))
	var model := _model([slime, enemy, ClassicKing.new("black", Vector2i(0, 0))])
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var action := _find_action(state, slime.piece_id, ChessCoreAction.Kind.ACTIVE_ABILITY, enemy.coordinate)
	var result := DupreClassicCoreBackend.resolve(state, DupreClassicCoreBackend.describe(action))
	_expect(result.status == ChessCoreStepResult.Status.COMPLETED and SlimeCoreRules.turns_remaining(result.state.piece_by_id(slime.piece_id)) == 2, "Dupre simulates Engulf's fixed two-turn window without a secondary prompt")
	model.free()


func _test_visual_identity() -> void:
	var white_pawn_view := preload("res://scenes/piece.tscn").instantiate() as PieceView
	add_child(white_pawn_view)
	white_pawn_view.set_model(SlimePawn.new("white", Vector2i.ZERO))
	_expect(white_pawn_view.sprite.texture.resource_path.ends_with("black_pawn.png") and white_pawn_view.sprite.material is ShaderMaterial, "White Slime Pawn uses standard pawn art with a green palette shader")
	var black_pawn_view := preload("res://scenes/piece.tscn").instantiate() as PieceView
	add_child(black_pawn_view)
	black_pawn_view.set_model(SlimePawn.new("black", Vector2i.ZERO))
	_expect(black_pawn_view.sprite.material is ShaderMaterial and black_pawn_view.sprite.material != white_pawn_view.sprite.material, "Black Slime Pawn receives its distinct dark-green material")
	var king_view := preload("res://scenes/piece.tscn").instantiate() as PieceView
	add_child(king_view)
	king_view.set_model(SlimeKing.new("black", Vector2i.ZERO))
	_expect(king_view.sprite.texture.resource_path.ends_with("black_slime.png"), "Slime King resolves the imported authored sprite")
	var white_king_view := preload("res://scenes/piece.tscn").instantiate() as PieceView
	add_child(white_king_view)
	white_king_view.set_model(SlimeKing.new("white", Vector2i.ZERO))
	_expect(white_king_view.sprite.texture.resource_path.ends_with("white_slime.png"), "White Slime King resolves its authored sprite")
	white_pawn_view.queue_free(); black_pawn_view.queue_free(); king_view.queue_free(); white_king_view.queue_free()


func _test_live_engulf_conformance() -> void:
	var pure_slime := SlimeKing.new("white", Vector2i(4, 4)); pure_slime.set_cooldown(0); pure_slime.initial_cooldown_turn_pending = false
	var pure_cargo := Bishop.new("white", Vector2i(4, 5))
	var pure_model := _model([pure_slime, pure_cargo, ClassicKing.new("black", Vector2i(0, 0))])
	var state: ChessCoreState = ClassicChessCore.import_position(pure_model.capture_position()).state
	var expected := ClassicChessCore.resolve_action(state, _find_action(state, pure_slime.piece_id, ChessCoreAction.Kind.ACTIVE_ABILITY, pure_cargo.coordinate))

	var live_slime := SlimeKing.new("white", Vector2i(4, 4)); live_slime.set_cooldown(0); live_slime.initial_cooldown_turn_pending = false
	var live_cargo := Bishop.new("white", Vector2i(4, 5))
	var live_model := _model([live_slime, live_cargo, ClassicKing.new("black", Vector2i(0, 0))])
	_expect(live_model.set_live_authority(ChessBoardModel.LiveAuthority.CLASSIC_CORE), "live facade accepts Slime authority")
	_expect(await live_model.submit_active_ability(live_slime, live_cargo.coordinate), "live facade resolves Engulf without a duration prompt")
	expected.state.random_states = live_model.capture_position().random_states.duplicate(true)
	var live_json := ChessPositionCodec.to_json(live_model.capture_position(), false)
	var pure_json := ChessPositionCodec.to_json(ClassicChessCore.export_position(expected.state), false)
	_expect(live_json == pure_json, "live and pure Engulf positions match\n   live=%s\n   pure=%s" % [live_json, pure_json])
	_expect(int(live_model.get_live_authority_diagnostics().projection_mismatches) == 0, "Engulf reports no live projection mismatch")
	pure_model.queue_free(); live_model.queue_free()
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
