extends Node

const FrontlinePolicy = preload("res://scripts/ai/dupre_frontline_policy.gd")
const SlimePolicy = preload("res://scripts/ai/slime_ai_policy.gd")

var failures: Array[String] = []
var checks := 0


func _ready() -> void:
	_test_shared_activity_curve()
	_test_frontliners_decline_book_castling()
	_test_slime_engulf_priorities()
	_test_slime_engulf_escape_projection()
	_test_controlled_slime_exposure()
	_test_minotaur_activity_policy()
	_test_pure_slime_choice_safety()
	await _test_slime_timeout_fallback_advances()
	if failures.is_empty():
		print("DUPRE FRONTLINE CHARACTERIZATION: PASS (", checks, " checks)")
		get_tree().quit(0)
		return
	printerr("DUPRE FRONTLINE CHARACTERIZATION: FAIL")
	for failure in failures: printerr(" - ", failure)
	get_tree().quit(1)


func _test_shared_activity_curve() -> void:
	var home := FrontlinePolicy.coordinate_score("white", Vector2i(7, 4), 7, 7, 3)
	var active := FrontlinePolicy.coordinate_score("white", Vector2i(4, 4), 7, 7, 3)
	var wounded := FrontlinePolicy.coordinate_score("white", Vector2i(4, 4), 2, 7, 3)
	_expect(active > home, "healthy front-line Kings value purposeful central advancement")
	_expect(wounded < active * 0.5, "front-line activity falls sharply as the King's HP reserve disappears")


func _test_frontliners_decline_book_castling() -> void:
	var slime := SlimeKing.new("white", Vector2i(7, 4))
	var minotaur := MinotaurKing.new("white", Vector2i(7, 4))
	var slime_layer := SlimeKingAiLayer.new()
	var minotaur_layer := MinotaurKingAiLayer.new()
	_expect(not slime_layer.accepts_opening_book_action(null, ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, slime, Vector2i(7, 6))), "Slime declines castling only on the opening-book fast path")
	_expect(not minotaur_layer.accepts_opening_book_action(null, ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, minotaur, Vector2i(7, 2))), "Minotaur declines castling only on the opening-book fast path")
	_expect(slime_layer.accepts_opening_book_action(null, ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, slime, Vector2i(6, 4))), "ordinary front-line development remains compatible with book play")


func _test_slime_engulf_priorities() -> void:
	var enemy_queen := SlimePolicy.engulf_value(&"queen", "black", "white", false, 4, 0)
	var enemy_pawn := SlimePolicy.engulf_value(&"pawn", "black", "white", false, 4, 0)
	var safe_ally := SlimePolicy.engulf_value(&"rook", "white", "white", false, 4, 0)
	var threatened_ally := SlimePolicy.engulf_value(&"rook", "white", "white", true, 4, 0)
	_expect(enemy_queen > enemy_pawn, "Engulf values temporary removal of a Queen above a disposable Pawn")
	_expect(safe_ally < 0.0 and threatened_ally > safe_ally, "Engulf avoids safe allies but recognizes a major-piece rescue")


func _test_slime_engulf_escape_projection() -> void:
	var slime := SlimeKing.new("white", Vector2i(4, 4)); slime.set_cooldown(0); slime.initial_cooldown_turn_pending = false
	var escape_pawn := Pawn.new("white", Vector2i(3, 4))
	var unsafe_pawn := Pawn.new("white", Vector2i(4, 5))
	var checking_knight := Knight.new("black", Vector2i(6, 5))
	var destination_knight := Knight.new("black", Vector2i(6, 4))
	var model := _model([slime, escape_pawn, unsafe_pawn, checking_knight, destination_knight, ClassicKing.new("black", Vector2i(0, 0))])
	var cpu := ChessCpuPlayer.new(); cpu.model = model; add_child(cpu); cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "white")
	var policy := DupreMovePolicy.new(cpu)
	var safe_engulf := ChessPrimaryAction.new(ChessPrimaryAction.Kind.ACTIVE_ABILITY, slime, escape_pawn.coordinate)
	var unsafe_engulf := ChessPrimaryAction.new(ChessPrimaryAction.Kind.ACTIVE_ABILITY, slime, unsafe_pawn.coordinate)
	var projected := policy.projected_map(safe_engulf)
	_expect(projected.occupancy.get(escape_pawn.coordinate) == slime and not projected.occupancy.has(Vector2i(4, 4)), "Engulf projection relocates the Slime and removes its target without mutating live coordinates")
	_expect(slime.coordinate == Vector2i(4, 4) and model.board[3][4] == escape_pawn, "Engulf projection leaves the live game state untouched")
	_expect(policy.direct_king_threat_count_after(safe_engulf) == 0 and policy.comprehensive_king_threat_count_after(safe_engulf) == 0, "safe Engulf escape evaluates danger at the Slime's projected destination")
	_expect(policy.direct_king_threat_count_after(unsafe_engulf) > 0 and policy.maximum_direct_king_damage_after(unsafe_engulf) > 0, "Engulf into an attacked destination remains unsafe")
	cpu.free()
	model.free()

	var releasing_slime := SlimeKing.new("white", Vector2i(4, 4))
	var stored_pawn := ChessCorePiece.new(); stored_pawn.type_id = &"pawn"; stored_pawn.piece_id = "stored-pawn"; stored_pawn.color = "white"; stored_pawn.coordinate = Vector2i(4, 5)
	releasing_slime.engulfed_piece = SlimeCoreRules.snapshot_piece(stored_pawn)
	var ray_rook := Rook.new("black", Vector2i(4, 7))
	model = _model([releasing_slime, ray_rook, ClassicKing.new("black", Vector2i(0, 0))])
	cpu = ChessCpuPlayer.new(); cpu.model = model; add_child(cpu); cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "white")
	policy = DupreMovePolicy.new(cpu)
	var spit_out := ChessPrimaryAction.new(ChessPrimaryAction.Kind.ACTIVE_ABILITY, releasing_slime, Vector2i(4, 5))
	projected = policy.projected_map(spit_out)
	_expect(projected.occupancy.get(Vector2i(4, 4)) == releasing_slime and projected.occupancy.get(Vector2i(4, 5)) is ChessCorePiece, "Spit Out projection keeps the Slime in place and adds a lightweight pure-data occupancy blocker")
	_expect(policy.direct_king_threat_count_after(spit_out) == 0, "Spit Out projection recognizes a released piece blocking an immediate attack ray")
	cpu.free()
	model.free()


func _test_controlled_slime_exposure() -> void:
	var slime := SlimeKing.new("white", Vector2i(4, 4))
	var action := ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, slime, Vector2i(3, 4))
	var model := _model([slime, Rook.new("black", Vector2i(3, 7)), ClassicKing.new("black", Vector2i(0, 0))])
	var projected := DupreTacticalMap.from_model(model)
	var layer := SlimeKingAiLayer.new()
	_expect(layer.tolerates_projected_king_pressure(model, action, 0, 1, projected), "healthy Slime retains a single-attacker advance for authoritative verification")
	var cpu := ChessCpuPlayer.new(); cpu.model = model; add_child(cpu); cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "white")
	var healthy_score := DupreMovePolicy.new(cpu).score(action)
	slime.current_hp = 4
	_expect(not layer.tolerates_projected_king_pressure(model, action, 0, 1, projected), "wounded Slime does not receive controlled-exposure permission")
	var wounded_score := DupreMovePolicy.new(cpu).score(action)
	_expect(healthy_score > -1000.0 and wounded_score < -9000.0, "controlled exposure is retained for search only while Slime has a comfortable HP reserve")
	cpu.free()
	model.free()


func _test_minotaur_activity_policy() -> void:
	var minotaur := MinotaurKing.new("white", Vector2i(7, 4))
	var model := _model([minotaur, Rook.new("white", Vector2i(7, 7)), ClassicKing.new("black", Vector2i(0, 0))])
	var layer := MinotaurKingAiLayer.new()
	var advance := layer.action_policy_bonus(model, ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, minotaur, Vector2i(6, 4)), "white")
	var castle := layer.action_policy_bonus(model, ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, minotaur, Vector2i(7, 6)), "white")
	_expect(advance > castle, "Minotaur positional policy prefers useful advancement over an uncomplicated castle")
	model.free()


func _test_pure_slime_choice_safety() -> void:
	var slime := SlimeKing.new("white", Vector2i(4, 4))
	var cargo := Rook.new("white", Vector2i(4, 5))
	var enemy_rook := Rook.new("black", Vector2i(3, 7))
	var model := _model([slime, cargo, enemy_rook, ClassicKing.new("black", Vector2i(0, 0))])
	var state: ChessCoreState = ClassicChessCore.import_position(model.capture_position()).state
	var core_slime := state.piece_by_id(slime.piece_id)
	core_slime.custom_state["engulfed_piece"] = SlimeCoreRules.snapshot_piece(state.piece_by_id(cargo.piece_id))
	core_slime.custom_state["engulf_turns_remaining"] = 0
	state.remove_piece(state.piece_by_id(cargo.piece_id))
	var choice := ChessCoreChoice.new()
	choice.kind = &"engulf_release"
	choice.piece_id = slime.piece_id
	choice.options.assign([Vector2i(3, 4), Vector2i(5, 4)])
	var selected = DupreClassicCoreBackend._best_slime_choice(state, choice)
	_expect(selected == Vector2i(5, 4), "pure simulation releases cargo away from an unsupported enemy Rook ray")
	model.free()


func _test_slime_timeout_fallback_advances() -> void:
	var slime := SlimeKing.new("white", Vector2i(6, 4))
	var model := _model([slime, ClassicKing.new("black", Vector2i(0, 0))])
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "white")
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var brain := cpu.brain as DupreAiBrain
	brain.max_book_moves = 0
	brain.max_reply_leaves = 0
	var thought = await cpu.think()
	_expect(thought != null and thought.piece_coordinate == slime.coordinate and thought.target.x < slime.coordinate.x, "unverified Slime fallback chooses purposeful forward activity in a safe quiet position")
	cpu.free()
	model.free()


func _model(pieces: Array) -> ChessBoardModel:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	add_child(model)
	for _row in range(8): model.board.append([null, null, null, null, null, null, null, null])
	model.is_initialized = true
	model.current_turn = "white"
	for piece in pieces: model.add_piece(piece, piece.coordinate)
	return model


func _expect(condition: bool, message: String) -> void:
	checks += 1
	if not condition: failures.append(message)
