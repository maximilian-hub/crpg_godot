extends Node

const ArcherPolicy := preload("res://scripts/ai/archer_ai_policy.gd")
const CoreBackend := preload("res://scripts/ai/dupre_classic_core_backend.gd")

var failures: Array[String] = []
var checks := 0


func _ready() -> void:
	_test_support_and_shared_values()
	await _test_draw_policy_and_projection()
	await _test_draw_against_one_hp_king()
	await _test_pending_draw_threat()
	await _test_retained_turn_play()
	await _test_retained_turn_interruption()
	await _test_suppression_changes_next_actor()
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


func _test_draw_against_one_hp_king() -> void:
	var model := _empty_model()
	var archer := ArcherKing.new("white", Vector2i(4, 4))
	var target := ClassicKing.new("black", Vector2i(2, 4))
	var rook := Rook.new("white", Vector2i(2, 0))
	for piece in [archer, target, rook]: model.add_piece(piece, piece.coordinate)
	var cpu := _dupre(model)
	var brain := cpu.brain as DupreAiBrain
	var policy := DupreMovePolicy.new(cpu)
	var draw: ChessPrimaryAction
	var capture: ChessPrimaryAction
	for action in model.get_legal_primary_actions("white"):
		if action.target != target.coordinate or action.kind != ChessPrimaryAction.Kind.MOVE: continue
		if action.piece == archer: draw = action
		if action.piece == rook: capture = action
	_expect(draw != null and capture != null, "a delayed royal shot and a real rook kill are both legal")
	if draw != null and capture != null:
		_expect(policy.score(draw) < 10000.0 and not brain._is_dupre_immediate_win(draw)
			and not brain._is_direct_king_attack(draw), "a Draw at a one-HP king receives no immediate damage or victory credit")
		_expect(brain._reply_class(model, draw) == 1 and not brain._is_immediate_quiescence_action(model, draw)
			and DupreQuiescencePolicy.classify(model, draw, policy.tactical_map).reason == &"delayed_draw",
			"model search treats Draw as a threat and leaves it out of immediate extensions")
		_expect(policy.score(capture) == 10000.0 and brain._is_dupre_immediate_win(capture)
			and brain._is_direct_king_attack(capture), "a real lethal hit still earns the immediate-win bonus")
		brain.max_book_moves = 0
		brain.think_budget_msec = 0
		var thought = await cpu.think()
		_expect(thought != null and thought.piece_coordinate == rook.coordinate and thought.target == target.coordinate
			and thought.search_profile.unverified_selection, "the policy-only cutoff picks the immediate rook kill")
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


func _shot_position(side: String) -> ChessBoardModel:
	var model := _empty_model()
	model.current_turn = side
	var white := side == "white"
	var archer := ArcherKing.new("black" if white else "white", Vector2i(4 if white else 3, 4))
	archer.current_hp = 1
	var pawn := Pawn.new(side, Vector2i(2 if white else 5, 4))
	var king := ClassicKing.new(side, Vector2i(7 if white else 0, 0))
	var rook := Rook.new(side, Vector2i(6 if white else 1, 1))
	for piece in [king, rook, pawn]:
		piece.has_moved = true
		model.add_piece(piece, piece.coordinate)
	# add_piece synchronizes the authoritative core. Bind the registered
	# target before adding the Archer so search and execution see the shot.
	archer.has_moved = true
	archer.draw_target = pawn.coordinate
	archer.draw_target_piece_id = pawn.piece_id
	model.add_piece(archer, archer.coordinate)
	return model


func _test_retained_turn_play() -> void:
	for side in ["white", "black"]:
		for backend in [DupreAiBrain.SimulationBackend.CLASSIC_CORE, DupreAiBrain.SimulationBackend.MODEL]:
			var model := _shot_position(side)
			var cpu := _dupre(model)
			var brain := cpu.brain as DupreAiBrain
			brain.max_book_moves = 0
			brain.think_budget_msec = -1
			brain.simulation_backend = backend
			brain.quiescence_bounds_enabled = side == "black"
			var before := ChessPositionCodec.to_json(model.capture_position())
			var thought = await cpu.think()
			_expect(thought != null and thought.search_profile.winning_continuation_candidates == 2,
				"both rook setups win after the automatic shot for %s, backend %d" % [side, backend])
			_expect(before == ChessPositionCodec.to_json(model.capture_position()), "search leaves the shot pending")
			if thought != null:
				var target := Vector2i(4 if side == "white" else 3, 4)
				var winning := 0
				for c in thought.candidates:
					if not c.has("winning_continuation"): continue
					winning += 1
					var witness: Dictionary = c.winning_continuation
					_expect(c.status == "winning_continuation" and c.next_actor == side and c.replies_evaluated < c.replies_available
						and c.bounded_replies == 0 and c.known_loss == 0 and witness.winner == side
						and witness.from == c.action.target and witness.target == [target.x, target.y],
						"winning evidence belongs to the mover and preserves partial coverage")
				_expect(winning == 2 and thought.search_profile.selected_status == &"winning_continuation",
					"the selected setup has a concrete win")
				_expect(await cpu.execute_thought() and model.current_turn == side and not model.battle_over,
					"the setup settles the opposing shot and retains the move")
				var follow = await cpu.think()
				_expect(follow != null and follow.piece_coordinate == thought.target and follow.target == target,
					"Dupré independently finds the promised rook capture on the new position")
				_expect(await cpu.execute_thought() and model.battle_over and model.battle_result == side,
					"the played capture wins the battle")
			_cleanup(cpu, model)
			await get_tree().process_frame


func _test_retained_turn_interruption() -> void:
	var model := _shot_position("white")
	var cpu := _dupre(model)
	var brain := cpu.brain as DupreAiBrain
	brain.max_book_moves = 0
	brain.think_budget_msec = -1
	cpu.decision_trace = func(phase: StringName):
		if phase == &"reply_search": brain.max_reply_leaves = 0
	var thought = await cpu.think()
	_expect(thought != null and thought.search_profile.retained_turn_candidates > 0
		and thought.search_profile.work_units_started == 0
		and thought.search_profile.covered_reply_count == 0 and thought.search_profile.unverified_selection
		and thought.search_profile.winning_continuation_candidates == 0,
		"stopping before the first continuation yields an unverified fallback")
	cpu.decision_trace = Callable()
	brain.max_reply_leaves = 1
	thought = await cpu.think()
	_expect(thought != null and thought.search_profile.covered_reply_count == 1
		and thought.search_profile.work_units_started == 1
		and thought.search_profile.exact_root_candidates == 0
		and thought.search_profile.winning_continuation_candidates == 1
		and thought.search_profile.selected_status == &"winning_continuation",
		"a budget stop immediately after the first winning continuation keeps the win")
	var replacement := model.capture_position()
	replacement.current_turn = "black"
	cpu.decision_trace = func(phase: StringName):
		if phase == &"reply_resolution":
			brain.compute_slice_usec = 0
			model.call_deferred("load_position", replacement)
	thought = await cpu.think()
	_expect(thought == null and cpu.last_thought == null and model.current_turn == "black",
		"a reset while settling the last allowed continuation invalidates the plan")
	cpu.decision_trace = Callable()
	_cleanup(cpu, model)
	await get_tree().process_frame


func _test_suppression_changes_next_actor() -> void:
	var model := _shot_position("white")
	var blocker := Pawn.new("white", Vector2i(3, 3))
	blocker.has_moved = true
	model.add_piece(blocker, blocker.coordinate)
	var cpu := _dupre(model)
	var brain := cpu.brain as DupreAiBrain
	brain.max_book_moves = 0
	brain.think_budget_msec = -1
	var actions := model.get_legal_primary_actions("white").filter(func(a: ChessPrimaryAction):
		return (a.piece == blocker and a.target == Vector2i(2, 3)) or (a.piece is Rook and a.target == Vector2i(6, 4)))
	var plan := await brain.choose_plan(actions)
	_expect(plan != null and plan.candidates.size() == 2, "compare two moves on the same suppressed Archer board")
	if plan != null:
		for c in plan.candidates:
			var pawn_move: bool = c.action.piece_id == blocker.piece_id
			_expect(c.next_actor == ("white" if pawn_move else "black"),
				"only moving the suppressing pawn lets the shot consume the opposing turn")
	_cleanup(cpu, model)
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
	var cpu := ChessCpuPlayer.new(); cpu.model = model; add_child(cpu); cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, model.current_turn); cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE); cpu.set_random_seed(4407); return cpu


func _cleanup(cpu: ChessCpuPlayer, model: ChessBoardModel) -> void:
	cpu.queue_free(); model.queue_free()


func _thought_key(thought) -> String:
	return "%s|%s|%s|%s" % [thought.action_kind, thought.piece_type_id, thought.piece_coordinate, thought.target]


func _expect(condition: bool, message: String) -> void:
	checks += 1
	if not condition: failures.append(message)
