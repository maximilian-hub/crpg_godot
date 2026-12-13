extends Node

const QuiescencePolicy := preload("res://scripts/ai/dupre_quiescence_policy.gd")
const TacticalMap := preload("res://scripts/ai/dupre_tactical_map.gd")

var failures: Array[String] = []
var checks := 0


func _ready() -> void:
	_test_ordinary_moves()
	_test_arakne_damage()
	_test_minotaur_charge_and_self_stun()
	_test_rhetorician_forced_movement()
	_test_necromancer_summons()
	_test_core_summon_assessment()
	_test_summon_reply_facts()
	_test_positional_and_scheduled_abilities()
	if failures.is_empty():
		print("DUPRE QUIESCENCE CHARACTERIZATION: PASS (", checks, " checks)")
		get_tree().quit(0)
		return
	for failure in failures: printerr(" - ", failure)
	get_tree().quit(1)


func _test_ordinary_moves() -> void:
	var model := _empty_model()
	var rook := Rook.new("white", Vector2i(4, 4))
	var pawn := Pawn.new("black", Vector2i(4, 3))
	_add(model, [ClassicKing.new("white", Vector2i(7, 7)), ClassicKing.new("black", Vector2i(0, 7)), rook, pawn])
	var tactical := TacticalMap.from_model(model)
	var capture := QuiescencePolicy.classify(model, ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, rook, pawn.coordinate), tactical)
	var quiet := QuiescencePolicy.classify(model, ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, rook, Vector2i(5, 4)), tactical)
	_expect(int(capture.category) == QuiescencePolicy.Category.TACTICAL and capture.reason == &"ordinary_capture", "lethal ordinary captures extend quiescence")
	_expect(int(quiet.category) == QuiescencePolicy.Category.QUIET, "quiet ordinary moves do not extend quiescence")
	model.free()


func _test_arakne_damage() -> void:
	var model := _empty_model()
	var arakne := ArakneKing.new("white", Vector2i(4, 4))
	var enemy := ClassicKing.new("black", Vector2i(5, 5))
	_add(model, [arakne, enemy])
	arakne.set_cooldown(0)
	var result := _classify_ability(model, arakne, enemy.coordinate)
	_expect(int(result.category) == QuiescencePolicy.Category.CRITICAL and result.reason == &"king_damage", "Arakne King damage is a critical extension")
	model.free()


func _test_minotaur_charge_and_self_stun() -> void:
	var model := _empty_model()
	var minotaur := MinotaurKing.new("white", Vector2i(4, 4))
	var queen := Queen.new("black", Vector2i(4, 0))
	_add(model, [minotaur, ClassicKing.new("black", Vector2i(0, 7)), queen])
	var charge := _classify_ability(model, minotaur, queen.coordinate)
	var wall_stun := _classify_ability(model, minotaur, Vector2i(4, 1))
	_expect(int(charge.category) == QuiescencePolicy.Category.TACTICAL and charge.reason == &"lethal_material_damage", "lethal Minotaur material damage extends quiescence")
	_expect(int(wall_stun.category) == QuiescencePolicy.Category.QUIET, "Minotaur self-stun does not extend quiescence")
	model.free()


func _test_rhetorician_forced_movement() -> void:
	var model := _empty_model()
	var rhetorician := RhetoricianKing.new("white", Vector2i(4, 4))
	var compelled := Pawn.new("black", Vector2i(4, 2))
	_add(model, [rhetorician, ClassicKing.new("black", Vector2i(0, 7)), compelled])
	var quiet := _classify_ability(model, rhetorician, compelled.coordinate)
	var victim := Rook.new("black", Vector2i(4, 3))
	model.add_piece(victim, victim.coordinate)
	var capture := _classify_ability(model, rhetorician, compelled.coordinate)
	_expect(int(quiet.category) == QuiescencePolicy.Category.QUIET, "harmless Rhetorician displacement does not extend quiescence")
	_expect(int(capture.category) == QuiescencePolicy.Category.TACTICAL and capture.reason == &"forced_material_capture", "Rhetorician forced material capture extends quiescence")
	model.free()


func _test_necromancer_summons() -> void:
	var quiet_model := _empty_model()
	var quiet_necro := NecromancerKing.new("white", Vector2i(7, 4))
	_add(quiet_model, [quiet_necro, ClassicKing.new("black", Vector2i(0, 7))])
	var quiet := _classify_ability(quiet_model, quiet_necro, Vector2i(6, 4))
	_expect(int(quiet.category) == QuiescencePolicy.Category.QUIET, "ordinary Bone Pawn summon does not extend quiescence")
	quiet_model.free()

	var danger_model := _empty_model()
	var danger_necro := NecromancerKing.new("white", Vector2i(7, 4))
	_add(danger_model, [danger_necro, ClassicKing.new("black", Vector2i(0, 7)), Rook.new("black", Vector2i(0, 4))])
	var block := _classify_ability(danger_model, danger_necro, Vector2i(6, 4))
	_expect(int(block.category) == QuiescencePolicy.Category.CRITICAL and block.reason == &"emergency_king_block", "Bone Pawn that removes a current King attacker is a critical extension")
	danger_model.free()


func _test_core_summon_assessment() -> void:
	var model := _empty_model()
	var necro := NecromancerKing.new("white", Vector2i(7, 0))
	var arakne := ArakneKing.new("black", Vector2i(3, 5))
	_add(model, [necro, arakne, Pawn.new("white", Vector2i(4, 7)), Queen.new("black", Vector2i(3, 3))])
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var king := state.piece_by_id(necro.piece_id)
	var spider := state.piece_by_id(arakne.piece_id)
	spider.current_cooldown = 0
	spider.cooldown_reset_pending = false
	var snapshot := ChessPositionCodec.to_json(ClassicChessCore.export_position(state), false)
	# At (4,4) the active pawn forks queen and king, but is undefended
	# and vulnerable to ready Spike Burst. Neither penalty erases the fork.
	_check_core_summon(state, king, Vector2i(4, 4), true, -0.24)
	_check_core_summon(state, king, Vector2i(4, 3), false, -4.64)
	# The same target square can hold a different piece. Attacking only a
	# bishop earns placement points but does not force search.
	var queen := state.occupant(Vector2i(3, 3))
	queen.type_id = &"bishop"
	_check_core_summon(state, king, Vector2i(4, 2), false, -2.88)
	queen.type_id = &"queen"
	_check_core_summon(state, king, king.coordinate, false, -100000.0)
	_check_core_summon(state, king, Vector2i(0, 7), false, -100000.0)
	var reaction := ChessCoreChoice.new()
	reaction.piece_id = king.piece_id
	reaction.options = [Vector2i(4, 4), Vector2i(4, 3)]
	_expect(DupreClassicCoreBackend._best_raise_dead_target(state, reaction) == Vector2i(4, 3),
		"sick reaction pawn gets no credit for immediately forking the queen and king")
	_expect(snapshot == ChessPositionCodec.to_json(ClassicChessCore.export_position(state), false),
		"analyzing multiple projections does not modify the authoritative position")
	spider.current_cooldown = 1
	_check_core_summon(state, king, Vector2i(4, 4), true, 5.76)
	model.free()

	model = _empty_model()
	necro = NecromancerKing.new("black", Vector2i(0, 4))
	_add(model, [necro, ClassicKing.new("white", Vector2i(7, 7)), Rook.new("white", Vector2i(7, 4))])
	state = ClassicChessCore.import_position(model.capture_position()).state
	king = state.piece_by_id(necro.piece_id)
	_check_core_summon(state, king, Vector2i(1, 4), true, 26.20)
	# Symmetric positional scores with no immediate enemy attack: first option wins.
	reaction.piece_id = king.piece_id
	reaction.options = [Vector2i(1, 5), Vector2i(1, 2)]
	_expect(DupreClassicCoreBackend._best_raise_dead_target(state, reaction) == Vector2i(1, 5),
		"Raise Dead preserves option order for equal scores")
	reaction.options.reverse()
	_expect(DupreClassicCoreBackend._best_raise_dead_target(state, reaction) == Vector2i(1, 2),
		"Raise Dead tie-break is not coordinate sorting")
	model.free()


func _check_core_summon(state: ChessCoreState, king: ChessCorePiece, target: Vector2i, forcing: bool, score: float) -> void:
	var action := ChessCoreAction.new()
	action.kind = ChessCoreAction.Kind.ACTIVE_ABILITY
	action.piece_id = king.piece_id
	action.color = king.color
	action.from = king.coordinate
	action.target = target
	var classification := DupreClassicCoreBackend.classify_quiescence(state, action)
	_expect(classification.category == int(forcing) and classification.reason == (&"consequential_summon" if forcing else &"quiet_summon"),
		"core extension category and reason at %s" % target)
	_expect(is_equal_approx(float(classification.priority), score + (15000.0 if forcing else 0.0)),
		"unchanged core summon priority at %s: %s" % [target, classification.priority])
	_expect(DupreClassicCoreBackend._reply_class(state, action) == int(forcing),
		"forcing-only ordering agrees with the scored extension at %s" % target)


func _test_summon_reply_facts() -> void:
	# Try all squares, not just those generated in the recorded opening. Empty
	# far rank / occupied squares, king/major pressure, granted moves, checks
	# and both pawn directions must keep their original Boolean result.
	for scenario in ["white_safe", "black_double_check", "archer_check", "stunned"]:
		var model := _empty_model()
		var white: bool = scenario == "white_safe"
		var king := NecromancerKing.new("white" if white else "black", Vector2i(7,3) if white else Vector2i(0,4))
		king.set_cooldown(0)
		if white:
			_add(model,[king, ClassicKing.new("black",Vector2i(3,3)), Queen.new("black",Vector2i(4,1)), Bishop.new("black",Vector2i(4,5))])
		elif scenario == "archer_check":
			_add(model,[king, ArcherKing.new("white",Vector2i(2,4))])
		else:
			_add(model,[king, ClassicKing.new("white",Vector2i(7,7)), Knight.new("white",Vector2i(5,4)), Rook.new("white",Vector2i(0,0))])
		var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
		var actor := state.piece_by_id(king.piece_id)
		state.current_turn = actor.color
		if scenario in ["black_double_check","stunned"]:
			state.occupant(Vector2i(5,4)).granted_movement_types.append(&"rook")
			if scenario == "stunned": state.occupant(Vector2i(5,4)).stunned = true
		var snapshot := ChessPositionCodec.to_json(ClassicChessCore.export_position(state), false)
		var facts := DupreClassicCoreBackend.SummonReplyFacts.new(state)
		var action := ChessCoreAction.new()
		action.kind = ChessCoreAction.Kind.ACTIVE_ABILITY
		action.piece_id = actor.piece_id
		action.color = actor.color
		action.from = actor.coordinate
		var forcing := {}
		var mismatch := false
		for x in range(8):
			for y in range(8):
				action.target = Vector2i(x,y)
				var result := DupreClassicCoreBackend._reply_class(state, action, facts)
				forcing[action.target] = result
				if result != DupreClassicCoreBackend._reply_class(state, action): mismatch = true
		_expect(not mismatch and facts.side == actor.color, "cached/reference reply classes on all 64 squares: " + scenario)
		if scenario == "black_double_check":
			_expect(facts.before_attackers == 2 and forcing[Vector2i(2,4)] == 1 and forcing[Vector2i(2,2)] == 0,
				"blocking one of two checkers reduces the count but an irrelevant square does not")
		if scenario == "stunned":
			_expect(facts.before_attackers == 1 and forcing[Vector2i(2,4)] == 0, "a stunned granted slider is not an attacker")
			var sibling := state.copy()
			sibling.occupant(Vector2i(5,4)).stunned = false
			action.target = Vector2i(2,4)
			_expect(DupreClassicCoreBackend._reply_class(sibling, action) == 1
				and DupreClassicCoreBackend._reply_class(sibling, action, facts) == 1
				and DupreClassicCoreBackend._reply_class(state, action, facts) == 0,
				"a different child cannot inherit its sibling's original attackers")
		if scenario == "archer_check":
			_expect(facts.before_attackers == 1 and forcing[Vector2i(3,0)] == 1,
				"Archer direct attack and projected raw geometry retain the reference's distinct meanings")
		if white:
			_expect(facts.before_attackers == 0 and forcing[Vector2i(5,2)] == 1 and forcing[Vector2i(5,6)] == 0,
				"without check, a white pawn attacking a queen counts but a minor piece alone does not")
		if scenario == "black_double_check":
			state.performance_metrics = ChessCorePerformanceMetrics.new()
			state.performance_metrics.detailed_analysis_enabled = true
			var counted := DupreClassicCoreBackend.SummonReplyFacts.new(state)
			for target in [Vector2i(2,4), Vector2i(2,2)]:
				action.target = target
				DupreClassicCoreBackend._reply_class(state, action, counted)
			_expect(state.performance_metrics.tactical_attacker_scan_count == 1,
				"two different legal summon targets perform just one original-attacker scan")
		_expect(facts.king == actor and snapshot == ChessPositionCodec.to_json(ClassicChessCore.export_position(state), false),
			"reply facts and projections leave the source board and RNG unchanged")
		model.free()


func _test_positional_and_scheduled_abilities() -> void:
	var quarterly_model := _empty_model()
	var quarterly := QuarterlyInitiativeKing.new("white", Vector2i(7, 4))
	var rook := Rook.new("white", Vector2i(6, 4))
	_add(quarterly_model, [quarterly, ClassicKing.new("black", Vector2i(0, 7)), rook])
	var grant := _classify_ability(quarterly_model, quarterly, rook.coordinate)
	_expect(int(grant.category) == QuiescencePolicy.Category.QUIET and grant.reason == &"positional_ability", "Quarterly movement grant stays outside quiescence")
	quarterly_model.free()

	var cannon_model := _empty_model()
	var cannon := CannonKing.new("white", Vector2i(7, 4))
	_add(cannon_model, [cannon, ClassicKing.new("black", Vector2i(0, 4))])
	var mortar := _classify_ability(cannon_model, cannon, Vector2i(0, 4))
	_expect(int(mortar.category) == QuiescencePolicy.Category.QUIET and mortar.reason == &"positional_ability", "scheduled Cannon mortar stays outside quiescence")
	cannon_model.free()


func _classify_ability(model: ChessBoardModel, king: KingPiece, target: Vector2i) -> Dictionary:
	var action := ChessPrimaryAction.new(ChessPrimaryAction.Kind.ACTIVE_ABILITY, king, target)
	return QuiescencePolicy.classify(model, action, TacticalMap.from_model(model))


func _empty_model() -> ChessBoardModel:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	add_child(model)
	for _row in range(8): model.board.append([null, null, null, null, null, null, null, null])
	model.is_initialized = true
	model.current_turn = "white"
	return model


func _add(model: ChessBoardModel, pieces: Array) -> void:
	for piece in pieces: model.add_piece(piece, piece.coordinate)


func _expect(condition: bool, message: String) -> void:
	checks += 1
	if not condition: failures.append(message)
