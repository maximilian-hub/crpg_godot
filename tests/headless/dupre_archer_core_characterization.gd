extends Node

const ArcherPolicy := preload("res://scripts/ai/archer_ai_policy.gd")
const CoreBackend := preload("res://scripts/ai/dupre_classic_core_backend.gd")

var failures: Array[String] = []
var checks := 0


func _ready() -> void:
	_test_support_and_shared_values()
	await _test_draw_policy_and_projection()
	await _test_pending_draw_threat()
	await _test_arrow_recovery_policy()
	await _test_poisoned_recovery_and_denial()
	await _test_volley_assessment()
	await _test_model_core_parity()
	if failures.is_empty():
		print("DUPRE ARCHER CORE CHARACTERIZATION: PASS (%d checks)" % checks)
		get_tree().quit(0)
		return
	printerr("DUPRE ARCHER CORE CHARACTERIZATION: FAIL")
	for failure in failures: printerr(" - ", failure)
	get_tree().quit(1)


func _test_support_and_shared_values() -> void:
	_expect(ChessKingAiRegistry.dupre_support_level(&"archer_king") == ChessKingAiLayer.SupportLevel.ENHANCED, "Archer registry support is enhanced")
	_expect(ArcherPolicy.loaded_arrow_value(1) > 0.0 and ArcherPolicy.loaded_arrow_value(2) > ArcherPolicy.loaded_arrow_value(1), "loaded arrows have positive diminishing resource value")
	_expect(ArcherPolicy.recovery_policy_bonus(0) > ArcherPolicy.recovery_policy_bonus(1), "recovering the first available arrow matters more than refilling the second")


func _test_draw_policy_and_projection() -> void:
	var model := _empty_model()
	var archer := ArcherKing.new("white", Vector2i(4, 4)); archer.arrows = 1
	var king := ClassicKing.new("black", Vector2i(0, 0))
	var queen := Queen.new("black", Vector2i(2, 4))
	var pawn := Pawn.new("black", Vector2i(4, 7))
	for piece in [archer, king, queen, pawn]: model.add_piece(piece, piece.coordinate)
	var cpu := _dupre(model)
	var policy := DupreMovePolicy.new(cpu)
	var queen_draw: ChessPrimaryAction
	var pawn_draw: ChessPrimaryAction
	for action in model.get_legal_primary_actions("white"):
		if action.piece == archer and action.target == queen.coordinate: queen_draw = action
		if action.piece == archer and action.target == pawn.coordinate: pawn_draw = action
	_expect(queen_draw != null and pawn_draw != null, "authoritative legal actions expose both Draw targets")
	if queen_draw != null and pawn_draw != null:
		_expect(policy.score(queen_draw) > policy.score(pawn_draw), "Draw policy prefers a queen over a minor last-arrow target")
		var projected := policy.projected_map(queen_draw)
		_expect(projected.occupancy.get(archer.coordinate) == archer and projected.occupancy.get(queen.coordinate) == queen, "root projection preserves both pieces while beginning Draw")
		_expect(not (cpu.brain as DupreAiBrain)._is_dupre_immediate_win(queen_draw), "beginning Draw is not reported as an immediate win")
	_cleanup(cpu, model)
	await get_tree().process_frame


func _test_pending_draw_threat() -> void:
	var model := _empty_model()
	var archer := ArcherKing.new("black", Vector2i(3, 3))
	var target := Queen.new("white", Vector2i(5, 3))
	archer.draw_target = target.coordinate; archer.draw_target_piece_id = target.piece_id
	for piece in [ClassicKing.new("white", Vector2i(7, 7)), archer, target]: model.add_piece(piece, piece.coordinate)
	# add_piece assigns the target id, so bind the authored Draw after registration.
	archer.draw_target_piece_id = target.piece_id
	var layer = ChessKingAiRegistry.layer_for(&"archer_king")
	var occupancy := DupreTacticalMap.from_model(model).occupancy
	var effects: Array[DupreAbilityEffect] = layer.collect_ability_threats(model, archer, occupancy, 1)
	_expect(effects.size() == 1 and effects[0].target_piece_id == target.piece_id and effects[0].ready_in_turn_entries == 1, "pending Draw exposes its tracked next-entry threat")
	var suppressed := occupancy.duplicate(); var suppressor := Pawn.new("white", Vector2i(2, 2)); suppressor.piece_id = "suppressor"; suppressed[suppressor.coordinate] = suppressor
	_expect(layer.collect_ability_threats(model, archer, suppressed, 1).is_empty(), "adjacent suppression removes the pending Draw threat")
	var escaped := occupancy.duplicate(); escaped.erase(target.coordinate); escaped[Vector2i(7, 3)] = target
	_expect(layer.collect_ability_threats(model, archer, escaped, 1).is_empty(), "a tracked target escaping range removes the pending Draw threat")
	var captured_archer := occupancy.duplicate(); captured_archer.erase(archer.coordinate)
	_expect(layer.collect_ability_threats(model, archer, captured_archer, 1).is_empty(), "capturing the Archer removes its pending Draw threat")
	model.free()
	await get_tree().process_frame


func _test_arrow_recovery_policy() -> void:
	var model := _empty_model()
	var archer := ArcherKing.new("white", Vector2i(7, 7)); archer.arrows = 0
	var pawn := Pawn.new("white", Vector2i(6, 0))
	for piece in [archer, ClassicKing.new("black", Vector2i(0, 7)), pawn]: model.add_piece(piece, piece.coordinate)
	var effect := ChessTileEffectState.new(); effect.effect_id = "arrow_test"; effect.type_id = &"archer_arrow"; effect.coordinate = Vector2i(5, 0); effect.owner_color = "white"; effect.source_piece_id = archer.piece_id; model.tile_effects.append(effect)
	var recovery: ChessPrimaryAction
	for action in model.get_legal_primary_actions("white"):
		if action.piece == pawn and action.target == effect.coordinate: recovery = action; break
	var layer = ChessKingAiRegistry.layer_for(&"archer_king")
	_expect(recovery != null and layer.action_policy_bonus(model, recovery, "white", DupreTacticalMap.from_model(model)) >= ArcherPolicy.recovery_policy_bonus(0), "safe landing on an owned arrow receives a recovery bonus")
	model.free()
	await get_tree().process_frame


func _test_poisoned_recovery_and_denial() -> void:
	var model := _empty_model()
	var archer := ArcherKing.new("white", Vector2i(7, 7)); archer.arrows = 0
	var queen := Queen.new("white", Vector2i(6, 1))
	var enemy_rook := Rook.new("black", Vector2i(0, 1))
	for piece in [archer, ClassicKing.new("black", Vector2i(0, 7)), queen, enemy_rook]: model.add_piece(piece, piece.coordinate)
	var effect := ChessTileEffectState.new(); effect.effect_id = "poison_arrow"; effect.type_id = &"archer_arrow"; effect.coordinate = Vector2i(5, 1); effect.owner_color = "white"; effect.source_piece_id = archer.piece_id; model.tile_effects.append(effect)
	var poisoned: ChessPrimaryAction
	var safe: ChessPrimaryAction
	for action in model.get_legal_primary_actions("white"):
		if action.piece == queen and action.target == effect.coordinate: poisoned = action
		if action.piece == queen and action.target == Vector2i(6, 2): safe = action
	var cpu := _dupre(model); var policy := DupreMovePolicy.new(cpu)
	_expect(poisoned != null and safe != null and policy.score(poisoned) < policy.score(safe), "arrow recovery bonus does not justify hanging a queen")
	_cleanup(cpu, model)
	await get_tree().process_frame

	model = _empty_model()
	var white_king := ClassicKing.new("white", Vector2i(7, 7))
	var pawn := Pawn.new("white", Vector2i(6, 0))
	var enemy_archer := ArcherKing.new("black", Vector2i(0, 7)); enemy_archer.arrows = 0
	for piece in [white_king, pawn, enemy_archer]: model.add_piece(piece, piece.coordinate)
	effect = ChessTileEffectState.new(); effect.effect_id = "enemy_arrow"; effect.type_id = &"archer_arrow"; effect.coordinate = Vector2i(5, 0); effect.owner_color = "black"; effect.source_piece_id = enemy_archer.piece_id; model.tile_effects.append(effect)
	var denial: ChessPrimaryAction
	for action in model.get_legal_primary_actions("white"):
		if action.piece == pawn and action.target == effect.coordinate: denial = action; break
	var layer = ChessKingAiRegistry.layer_for(&"archer_king")
	var denial_bonus: float = layer.action_policy_bonus(model, denial, "white", DupreTacticalMap.from_model(model)) if denial != null else 0.0
	_expect(denial != null and denial_bonus > 0.0 and denial_bonus < 1.0, "occupying an empty enemy quiver arrow receives only a modest denial bonus")
	model.free()
	await get_tree().process_frame


func _test_volley_assessment() -> void:
	var model := _empty_model()
	var archer := ArcherKing.new("white", Vector2i(0, 6)); archer.set_cooldown(0); archer.initial_cooldown_turn_pending = false
	for piece in [archer, ClassicKing.new("black", Vector2i(0, 4)), Queen.new("black", Vector2i(0, 0)), Rook.new("black", Vector2i(0, 1)), Bishop.new("black", Vector2i(0, 2))]: model.add_piece(piece, piece.coordinate)
	var volley: ChessPrimaryAction
	for action in model.get_legal_primary_actions("white"):
		if action.piece == archer and action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY: volley = action; break
	var layer = ChessKingAiRegistry.layer_for(&"archer_king")
	var effects: Array[DupreAbilityEffect] = layer.describe_ability_action(model, volley, DupreTacticalMap.from_model(model).occupancy) if volley != null else []
	_expect(volley != null and effects.size() == 1 and effects[0].certainty == DupreAbilityEffect.Certainty.SIMULATION_REQUIRED and bool(effects[0].metadata.get("randomized", false)), "Volley is preserved as a randomized authoritative effect requiring simulation")
	if volley != null:
		var original_score: float = layer.action_policy_bonus(model, volley, "white")
		var ally := Queen.new("white", Vector2i(0, 7))
		model.add_piece(ally, ally.coordinate)
		var expected := original_score - 9.0 * ArcherPolicy.FRIENDLY_VOLLEY_DAMAGE_MULTIPLIER * 6.0 / 7.0
		_expect(is_equal_approx(layer.action_policy_bonus(model, volley, "white"), expected), "Volley accounts for a six-in-seven chance of hitting the allied queen while excluding its caster")
		var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
		for action in ClassicChessCore.legal_actions(state, "white"):
			if action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY:
				_expect(is_equal_approx(CoreBackend.classify_quiescence(state, action).priority, expected), "pure-core search accounts for the same friendly-fire risk")
	model.free()
	await get_tree().process_frame


func _test_model_core_parity() -> void:
	var position := _parity_position()
	var model_result := await _think(position, DupreAiBrain.SimulationBackend.MODEL)
	var core_result := await _think(position, DupreAiBrain.SimulationBackend.CLASSIC_CORE)
	_expect(model_result.thought != null and core_result.thought != null, "both simulation backends produce an Archer decision")
	if model_result.thought != null and core_result.thought != null:
		_expect(_thought_key(model_result.thought) == _thought_key(core_result.thought), "model and pure-core Archer searches select the same action")
		_expect(is_equal_approx(float(model_result.thought.score), float(core_result.thought.score)), "model and pure-core Archer search scores match")
	_expect(model_result.before == model_result.after and core_result.before == core_result.after, "Archer speculation does not mutate the live position")
	_expect(int(core_result.profile.get("model_construction_count", -1)) == 0 and int(core_result.profile.get("invalid_root_candidates", -1)) == 0, "pure Archer search constructs no temporary models and has no invalid roots")


func _parity_position() -> ChessPosition:
	var model := _empty_model()
	var archer := ArcherKing.new("white", Vector2i(4, 4)); archer.arrows = 1; archer.current_cooldown = 2; archer.initial_cooldown_turn_pending = false
	for piece in [archer, ClassicKing.new("black", Vector2i(0, 0)), Queen.new("black", Vector2i(2, 4)), Pawn.new("black", Vector2i(4, 7)), Rook.new("white", Vector2i(7, 0))]: model.add_piece(piece, piece.coordinate)
	var result := model.capture_position(); model.free(); return result


func _think(position: ChessPosition, backend: int) -> Dictionary:
	var model := ChessBoardModel.new(); model.startup_mode = ChessBoardModel.StartupMode.EMPTY; model.diagnostic_logging_enabled = false; add_child(model); model.load_position(position.copy())
	var cpu := _dupre(model); var brain := cpu.brain as DupreAiBrain
	brain.max_book_moves = 0; brain.simulation_backend = backend; brain.think_budget_msec = 5000; brain.max_reply_leaves = 256; brain.candidate_limit = 4; brain.quiescence_enabled = false
	var before := ChessPositionCodec.to_json(model.capture_position(), false)
	var thought = await cpu.think()
	var result := {"thought": thought, "profile": brain.get_last_profile(), "before": before, "after": ChessPositionCodec.to_json(model.capture_position(), false)}
	cpu.queue_free(); model.queue_free(); await get_tree().process_frame
	return result


func _empty_model() -> ChessBoardModel:
	var model := ChessBoardModel.new(); model.startup_mode = ChessBoardModel.StartupMode.EMPTY; model.diagnostic_logging_enabled = false; add_child(model); model.initialize_battle()
	for row in model.board:
		for piece in row:
			if piece != null: model.unregister_piece(piece)
	model.board.clear()
	for _row in range(8): model.board.append([null, null, null, null, null, null, null, null])
	model.last_move = {}; model.current_turn = "white"; model.battle_over = false; model.defeated_king_colors.clear()
	return model


func _dupre(model: ChessBoardModel) -> ChessCpuPlayer:
	var cpu := ChessCpuPlayer.new(); cpu.model = model; add_child(cpu); cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "white"); cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE); cpu.set_random_seed(4407); return cpu


func _cleanup(cpu: ChessCpuPlayer, model: ChessBoardModel) -> void:
	cpu.queue_free(); model.queue_free()


func _thought_key(thought) -> String:
	return "%s|%s|%s|%s" % [thought.action_kind, thought.piece_type_id, thought.piece_coordinate, thought.target]


func _expect(condition: bool, message: String) -> void:
	checks += 1
	if not condition: failures.append(message)
