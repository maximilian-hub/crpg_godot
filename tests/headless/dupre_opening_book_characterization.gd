extends Node

const OpeningBook = preload("res://scripts/ai/dupre_opening_book.gd")

var failures: Array[String] = []
var checks := 0


func _ready() -> void:
	await _test_generated_data_and_authoritative_routes()
	await _test_seeded_variety_and_uniform_family_selection()
	await _test_recognized_branch_and_limit()
	await _test_unknown_reply_general_continuation()
	await _test_unrelated_action_preserves_context()
	await _test_illegal_recommendation_falls_back()
	await _test_philidor_bishop_exchange()
	await _test_nimzo_recovery_ignores_attacked_minor()
	await _test_recognized_nimzo_bishop_exchange()
	await _test_immediate_win_and_urgent_defense_override()
	await _test_old_safety_window_does_not_interrupt_book()
	await _test_game4_nonlethal_king_attack_overrides_book()
	await _test_nonlethal_king_ability_overrides_book()
	await _test_imminent_arakne_ability_overrides_book()
	await _test_special_ability_overrides_book()
	await _test_black_book_play()
	await _test_special_kings_play_black_book()
	await _test_reset_and_special_kings()
	await _test_normal_dupre_after_book_exit()
	if failures.is_empty():
		print("DUPRE OPENING BOOK CHARACTERIZATION: PASS (", checks, " checks)")
		get_tree().quit(0)
		return
	for failure in failures: printerr(" - ", failure)
	get_tree().quit(1)


func _test_generated_data_and_authoritative_routes() -> void:
	var active := OpeningBook.families()
	var canonical = JSON.parse_string(FileAccess.get_file_as_string("res://assets/data/openings/lichess_openings_canonical.json"))
	var diagnostics = JSON.parse_string(FileAccess.get_file_as_string("res://assets/data/openings/lichess_openings_diagnostics.json"))
	_expect(active.size() == 48, "reviewed runtime repertoire contains 48 uniformly selectable families")
	_expect(canonical is Dictionary and canonical.families.size() > active.size(), "complete compatible repertoire remains available separately from active configuration")
	_expect(diagnostics.summary.authoritative_rejected == 0 and diagnostics.summary.authoritative_accepted > 3000, "generated diagnostics record successful dual validation at useful scale")
	_expect(diagnostics.expected_first_move_distribution.white.size() >= 6, "diagnostics expose expected first-move probabilities under family-uniform sampling")
	_expect(diagnostics.active_depth_coverage.white.counts.some > 0 and diagnostics.active_depth_coverage.black.counts.some > 0, "diagnostics report practical seven-own-move coverage for both colors")
	var imported_castling := false
	for family in canonical.families:
		for line in family.lines:
			if "e1g1" in line.uci or "e1c1" in line.uci or "e8g8" in line.uci or "e8c8" in line.uci:
				imported_castling = true
				break
		if imported_castling: break
	_expect(imported_castling, "authoritatively validated canonical theory includes native castling moves")

	for color in ["white", "black"]:
		var route: Array[Dictionary] = []
		for family in active:
			route = _route_with_own_moves(StringName(family.id), color, 7)
			if not route.is_empty(): break
		var legal := not route.is_empty()
		if legal:
			var model := _classic_model()
			for descriptor in route:
				if not await _submit_descriptor(model, descriptor):
					legal = false
					break
			model.queue_free()
			await get_tree().process_frame
		_expect(legal, "an imported route supplying seven " + color + " book moves replays through the authoritative model")


func _test_seeded_variety_and_uniform_family_selection() -> void:
	var counts := {}
	var first_moves := {}
	var book_hits := 0
	var fallbacks := 0
	for seed_value in range(960):
		var model := _classic_model()
		var cpu := _cpu(model, "white", seed_value)
		var thought = await cpu.think()
		var family: StringName = thought.search_profile.get("opening_family", &"") if thought != null else &""
		counts[family] = int(counts.get(family, 0)) + 1
		if thought != null: first_moves["%s>%s" % [thought.piece_coordinate, thought.target]] = true
		if thought != null and thought.search_profile.opening_book_hit: book_hits += 1
		if thought != null and thought.search_profile.opening_book_fallback: fallbacks += 1
		_cleanup(cpu, model)
	_expect(counts.size() == OpeningBook.families().size(), "seeded selection reaches every active opening family")
	_expect(first_moves.size() >= 6, "family-uniform selection produces broad traditional first-move variety")
	_expect(book_hits == 960 and fallbacks == 0, "uncomplicated Classic starts hit imported theory without tactical fallback across fixed seeds")
	var within_tolerance := true
	for count in counts.values():
		if count < 4 or count > 40: within_tolerance = false
	_expect(within_tolerance, "family selection remains uniform regardless of each family's variation count")


func _test_recognized_branch_and_limit() -> void:
	var model := _classic_model()
	var cpu := _cpu(model, "white", 3)
	var brain: DupreAiBrain = cpu.brain
	brain.max_book_moves = 2
	brain.opening_session.begin(&"italian_game", model.global_turn_number)
	var first = await cpu.think()
	_expect(_is_move(first, Vector2i(6, 4), Vector2i(4, 4)) and first.search_profile.opening_book_hit, "selected family supplies its authoritative first move")
	_expect(brain.opening_session.book_moves_played == 0, "thinking alone does not consume the book-move limit")
	await cpu.execute_thought()
	_expect(brain.opening_session.book_moves_played == 1, "a successfully executed book action increments Dupre's own book count")
	var replies := OpeningBook.child_descriptors(&"italian_game", brain.opening_session.node_id, "black")
	var reply: Dictionary = replies[0]
	await _submit_descriptor(model, reply)
	var continuation = await cpu.think()
	_expect(continuation != null and continuation.search_profile.opening_book_hit and not brain.opening_session.deviated, "recognized opponent response follows a compatible branch")
	await cpu.execute_thought()
	_expect(brain.opening_session.book_moves_played == 2 and not brain.opening_session.active and brain.opening_session.exit_reason == &"move_limit", "book ceiling counts only Dupre's accepted book actions")
	_cleanup(cpu, model)


func _test_unknown_reply_general_continuation() -> void:
	var model := _classic_model()
	var cpu := _cpu(model, "white", 4)
	var brain: DupreAiBrain = cpu.brain
	brain.opening_session.begin(&"italian_game", model.global_turn_number)
	await cpu.think(); await cpu.execute_thought()
	await _submit(model, Vector2i(1, 2), Vector2i(3, 2))
	var thought = await cpu.think()
	_expect(brain.opening_session.deviated and thought != null and thought.search_profile.opening_book_hit, "an unfamiliar ordinary reply permits a legal family-level continuation")
	_cleanup(cpu, model)


func _test_unrelated_action_preserves_context() -> void:
	var model := _classic_model()
	var position := model.capture_position()
	for state in position.pieces:
		if state.color != "black": continue
		if state.type_id == &"classic_king":
			state.type_id = &"necromancer_king"
			state.current_cooldown = 0
			state.cooldown_reset_pending = false
			state.initial_cooldown_turn_pending = false
		elif state.coordinate == Vector2i(1, 0):
			state.coordinate = Vector2i(2, 0)
			state.has_moved = true
	model.load_position(position)
	var cpu := _cpu(model, "white", 5)
	var brain: DupreAiBrain = cpu.brain
	brain.opening_session.begin(&"italian_game", model.global_turn_number)
	await cpu.think(); await cpu.execute_thought()
	var node_before_summon: int = brain.opening_session.node_id
	var summoned := await model.submit_active_ability(model.get_king("black"), Vector2i(1, 0))
	var thought = await cpu.think()
	_expect(summoned and brain.opening_session.active and brain.opening_session.node_id == node_before_summon
		and thought != null and thought.search_profile.opening_book_hit, "an unrelated RPG action preserves compatible context without advancing the orthodox trie")
	_cleanup(cpu, model)


func _test_illegal_recommendation_falls_back() -> void:
	var model := _classic_model()
	var cpu := _cpu(model, "white", 6)
	var brain: DupreAiBrain = cpu.brain
	brain.max_reply_leaves = 0
	brain.opening_session.begin(&"italian_game", model.global_turn_number)
	var pawn: ModelPiece = model.board[6][4]
	model.unregister_piece(pawn); model.board[6][4] = null; pawn.free()
	var thought = await cpu.think()
	_expect(thought != null and not thought.search_profile.opening_book_hit and thought.search_profile.opening_book_fallback and brain.opening_session.exit_reason == &"no_legal_continuation", "illegal book recommendations are rejected and cleanly fall back")
	_cleanup(cpu, model)


func _test_philidor_bishop_exchange() -> void:
	# dupre_QI_frame15: board before zero-based action 14, the fifth Black
	# book move. Rebuild the recorded family and recovery stage (not a new seed draw).
	var position: ChessPosition = ChessPositionCodec.from_json(FileAccess.get_file_as_string(
		"res://tests/fixtures/dupre_replay/quarterly_philidor_before_be7.json")).position
	var e7 := Vector2i(1, 4)
	var model := _classic_model()
	if not model.load_position(position):
		_expect(false, "Philidor recording loads")
		model.queue_free()
		return
	var cpu := _cpu(model, "black", 1)
	var brain: DupreAiBrain = cpu.brain
	brain.max_reply_leaves = 48 # Stable search work; the book safety check has no clock.
	brain.think_budget_msec = -1
	brain.opening_session.begin(&"philidor_defense", 1)
	brain.opening_session.deviated = true
	brain.opening_session.book_moves_played = 4
	cpu.rng.state = 8569211534571357290
	var thought = await cpu.think()
	_expect(thought != null and thought.search_profile.opening_book_fallback and not thought.search_profile.opening_book_hit
		and brain.opening_session.exit_reason == &"unsafe_recovery_exchange" and brain.opening_session.book_moves_played == 4,
		"Philidor: don't fast-play or count a bishop-for-pawn recovery move")
	# Replay the actual exchange with live legal submissions on the saved
	# board, not by relying on the heuristic's account of the recapture.
	var bishop_id: String = model.board[0][5].piece_id
	var pawn_id: String = model.board[2][5].piece_id
	_expect(await _submit(model, Vector2i(0, 5), e7), "recorded Be7 is legal")
	_expect(await _submit(model, Vector2i(2, 5), e7) and model.find_piece_by_id(bishop_id) == null,
		"f6xe7 removes the bishop")
	_expect(await _submit(model, Vector2i(0, 3), e7) and model.find_piece_by_id(pawn_id) == null,
		"Qxe7 only wins back the pawn")
	_cleanup(cpu, model)

	# Move only the cheaper attacker away. The d5 knight can still take on
	# e7, but losing a knight for a bishop is not the same as winning a bishop.
	for piece in position.pieces:
		if piece.piece_id == pawn_id: piece.coordinate = Vector2i(3, 6) # g5, still on Be7's diagonal
	var control := _classic_model()
	control.load_position(position)
	var control_cpu := _cpu(control, "black", 1)
	var control_brain: DupreAiBrain = control_cpu.brain
	control_brain.opening_session.begin(&"philidor_defense", 1)
	control_brain.opening_session.deviated = true
	control_brain.opening_session.book_moves_played = 4
	var safe = await control_cpu.think()
	_expect(_is_move(safe, Vector2i(0,5), e7) and safe.search_profile.opening_book_hit
		and safe.search_profile.core_resolution_count == 0, "a defended equal-value exchange remains eligible for fast book recovery")
	_cleanup(control_cpu, control)


func _test_nimzo_recovery_ignores_attacked_minor() -> void:
	# "disastrous dupre opening", UI frames 9 and 13. Pin the pre-Nc6 board
	# and replay the intervening moves, even if current Dupre wouldn't play them.
	var position: ChessPosition = ChessPositionCodec.from_json(FileAccess.get_file_as_string(
		"res://tests/fixtures/dupre_replay/nimzo_recovery_before_nc6.json")).position
	var model := _classic_model()
	_expect(model.load_position(position), "Archer vs Minotaur recording loads")
	for book_count in [3, 5]:
		var cpu := _cpu(model, "black", 1)
		var brain: DupreAiBrain = cpu.brain
		brain.opening_session.begin(&"nimzo_indian_defense", 1)
		brain.opening_session.deviated = true
		brain.opening_session.book_moves_played = book_count
		cpu.rng.state = 6286530885543597988 if book_count == 3 else -7262265836839718442
		brain.max_reply_leaves = 1
		brain.think_budget_msec = -1
		var thought = await cpu.think()
		var victim := "bishop on b4" if book_count == 3 else "knight on c6"
		_expect(thought != null and not thought.search_profile.opening_book_hit and thought.search_profile.opening_book_fallback
			and thought.search_profile.core_resolution_count > 0, "pawn attacks " + victim + ": use normal tactical search")
		_expect(not brain.opening_session.active and brain.opening_session.exit_reason == &"recovery_pawn_attacks_minor"
			and brain.opening_session.book_moves_played == book_count, "exit recovery without spending a book move: " + victim)
		cpu.free()
		if book_count == 3:
			for pair in [[Vector2i(0,1),Vector2i(2,2)], [Vector2i(5,2),Vector2i(4,1)],
					[Vector2i(1,3),Vector2i(3,3)], [Vector2i(4,1),Vector2i(3,1)]]:
				_expect(await _submit(model,pair[0],pair[1]), "recorded continuation to the knight threat replays")
	model.queue_free()

	# Paired control: White just played c2-c4, not c2-c3. No pawn hits b4.
	for p in position.pieces:
		if p.coordinate == Vector2i(5,2): p.coordinate = Vector2i(4,2)
	position.last_move.to = Vector2i(4,2)
	var quiet := _classic_model()
	quiet.load_position(position)
	var cpu := _cpu(quiet,"black",1)
	cpu.brain.opening_session.begin(&"nimzo_indian_defense", 1)
	cpu.brain.opening_session.deviated = true
	cpu.brain.opening_session.book_moves_played = 3
	cpu.rng.state = 6286530885543597988
	var fast = await cpu.think()
	_expect(fast != null and fast.search_profile.opening_book_hit and fast.search_profile.core_resolution_count == 0,
		"without the pawn attack, off-script Nimzo development stays on the simulation-free path")
	_cleanup(cpu,quiet)


func _test_recognized_nimzo_bishop_exchange() -> void:
	# The Saemisch remains a *matched* line. After a3 threatens Bb4, ...Bxc3
	# trades bishop for knight. The recovery-only guard must not veto it.
	var model := _classic_model()
	var node := 0
	for uci in ["d2d4","g8f6","c2c4","e7e6","b1c3","f8b4","a2a3"]:
		var children := OpeningBook.child_descriptors(&"nimzo_indian_defense", node, model.current_turn)
		var next := children.filter(func(d): return d.uci == uci)
		if next.size() != 1 or not await _submit_descriptor(model,next[0]):
			_expect(false,"recognized Nimzo test prefix replays")
			model.queue_free()
			return
		# Leave White's last action for Dupre to recognize on entry.
		if uci != "a2a3": node = next[0].node
	var cpu := _cpu(model,"black",1)
	cpu.brain.opening_session.begin(&"nimzo_indian_defense", 1, node)
	cpu.brain.opening_session.book_moves_played = 3
	var thought = await cpu.think()
	_expect(_is_move(thought,Vector2i(4,1),Vector2i(5,2)) and thought.search_profile.opening_book_hit
		and thought.search_profile.core_resolution_count == 0, "recognized Nimzo Bxc3 stays in book despite a3 attacking the bishop")
	_cleanup(cpu,model)


func _test_immediate_win_and_urgent_defense_override() -> void:
	var win_model := _classic_model()
	var win_cpu := _cpu(win_model, "white", 7)
	var win_brain: DupreAiBrain = win_cpu.brain
	win_brain.opening_session.begin(&"italian_game", win_model.global_turn_number)
	var enemy_king: ModelPiece = win_model.get_king("black")
	enemy_king.current_hp = 1
	win_model.unregister_piece(enemy_king); win_model.board[0][4] = null; enemy_king.coordinate = Vector2i(5, 0); win_model.add_piece(enemy_king, enemy_king.coordinate)
	var rook: ModelPiece = win_model.board[7][0]
	win_model.unregister_piece(rook); win_model.board[7][0] = null; rook.coordinate = Vector2i(5, 7); win_model.add_piece(rook, rook.coordinate)
	var winning = await win_cpu.think()
	_expect(winning != null and winning.target == enemy_king.coordinate and winning.search_profile.opening_book_override and not winning.search_profile.opening_book_hit, "an immediate victory overrides imported theory")
	_cleanup(win_cpu, win_model)

	var danger_model := _classic_model()
	var danger_cpu := _cpu(danger_model, "white", 8)
	var danger_brain: DupreAiBrain = danger_cpu.brain
	danger_brain.max_reply_leaves = 0
	danger_brain.opening_session.begin(&"italian_game", danger_model.global_turn_number)
	var black_rook: ModelPiece = danger_model.board[0][0]
	danger_model.unregister_piece(black_rook); danger_model.board[0][0] = null; black_rook.coordinate = Vector2i(3, 3); danger_model.add_piece(black_rook, black_rook.coordinate)
	var white_queen: ModelPiece = danger_model.board[7][3]
	danger_model.unregister_piece(white_queen); danger_model.board[7][3] = null; white_queen.coordinate = Vector2i(4, 3); danger_model.add_piece(white_queen, white_queen.coordinate)
	var defensive = await danger_cpu.think()
	_expect(defensive != null and defensive.search_profile.opening_book_override and not defensive.search_profile.opening_book_hit, "an immediately threatened major piece prevents blind book play")
	_cleanup(danger_cpu, danger_model)


func _test_old_safety_window_does_not_interrupt_book() -> void:
	var model := _classic_model()
	var cpu := _cpu(model, "white", 7)
	var king := model.get_king("white")
	cpu.set_brain(ChessCpuPlayer.BrainKind.RYCK)
	model.piece_damaged.emit(king, 1, 1, 2)
	_expect(cpu.king_safety_turns_remaining == 3, "Ryck retains his post-hit window")
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	_expect(cpu.king_safety_turns_remaining == 0, "switching from Ryck to Dupre clears the previous brain's window")
	var brain: DupreAiBrain = cpu.brain
	brain.opening_session.begin(&"italian_game", model.global_turn_number)
	await cpu.think()
	model.piece_damaged.emit(king, 1, 1, 2)
	_expect(cpu.last_thought == null and cpu.king_safety_turns_remaining == 0, "damage invalidates Dupre's thought without starting a timer")
	cpu.king_safety_turns_remaining = 3 # Restoring historical replay metadata.
	var thought = await cpu.think()
	_expect(thought != null and thought.search_profile.opening_book_hit and cpu.last_pre_decision_context.king_safety_turns == 0, "a legacy safety counter does not override a legal, safe book continuation")
	_cleanup(cpu, model)


func _test_game4_nonlethal_king_attack_overrides_book() -> void:
	var model := _classic_model()
	var position := model.capture_position()
	position.current_turn = "black"
	for state in position.pieces:
		if state.color == "white" and state.type_id == &"classic_king":
			state.type_id = &"arakne_king"
			state.coordinate = Vector2i(3, 1)
			state.max_hp = 2
			state.current_hp = 2
			state.current_cooldown = 1
			state.cooldown_reset_pending = false
		elif state.color == "black" and state.type_id == &"classic_king":
			state.type_id = &"necromancer_king"
			state.max_hp = 2
			state.current_hp = 2
		elif state.color == "black" and state.type_id == &"knight" and state.coordinate == Vector2i(0, 1):
			state.type_id = &"bone_pawn"
			state.coordinate = Vector2i(2, 2)
	model.load_position(position)
	var arakne := model.get_king("white") as ArakneKing
	arakne.initial_cooldown_turn_pending = false
	var cpu := _cpu(model, "black", 104)
	var brain: DupreAiBrain = cpu.brain
	brain.max_reply_leaves = 0
	brain.opening_session.begin(&"english_opening", model.global_turn_number)
	brain.opening_session.book_moves_played = 6
	var thought = await cpu.think()
	_expect(_is_move(thought, Vector2i(2, 2), Vector2i(3, 1)), "game4 Bone Pawn damage overrides the seventh English Opening move")
	_expect(thought != null and thought.search_profile.opening_book_override and not thought.search_profile.opening_book_hit and thought.search_profile.selected_candidate_reason == &"king_attack", "game4 override records immediate King damage as the selected tactical reason")
	await cpu.execute_thought()
	var bone: ModelPiece = model.board[2][2]
	_expect(arakne.current_hp == 1 and bone != null and bone.type == "bone_pawn", "nonlethal Bone Pawn combat removes one King HP while the attacker remains on its square")
	_expect(brain.opening_session.book_moves_played == 6, "a direct King-damage override does not consume Dupre's seventh book move")
	_cleanup(cpu, model)


func _test_nonlethal_king_ability_overrides_book() -> void:
	var model := _classic_model()
	var position := model.capture_position()
	for state in position.pieces:
		if state.color == "white" and state.type_id == &"classic_king":
			state.type_id = &"minotaur_king"
			state.coordinate = Vector2i(4, 0)
			state.current_cooldown = 0
			state.cooldown_reset_pending = false
		elif state.color == "black" and state.type_id == &"classic_king":
			state.coordinate = Vector2i(4, 4)
			state.max_hp = 4
			state.current_hp = 4
	model.load_position(position)
	var minotaur := model.get_king("white") as MinotaurKing
	minotaur.initial_cooldown_turn_pending = false
	var cpu := _cpu(model, "white", 105)
	var brain: DupreAiBrain = cpu.brain
	brain.max_reply_leaves = 0
	brain.opening_session.begin(&"italian_game", model.global_turn_number)
	var thought = await cpu.think()
	_expect(thought != null and thought.action_kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY and thought.target == Vector2i(4, 4), "a nonlethal damaging King ability interrupts traditional opening play")
	_expect(thought != null and thought.search_profile.opening_book_override and thought.search_profile.selected_candidate_reason == &"king_attack", "nonlethal active-ability damage uses the shared King-attack priority")
	_cleanup(cpu, model)


func _test_imminent_arakne_ability_overrides_book() -> void:
	var model := _classic_model()
	var position := model.capture_position()
	position.current_turn = "black"
	for state in position.pieces:
		if state.color == "white" and state.type_id == &"classic_king":
			state.type_id = &"arakne_king"
			state.coordinate = Vector2i(3, 4)
			state.current_cooldown = 1
			state.cooldown_reset_pending = false
		elif state.color == "black" and state.type_id == &"knight" and state.coordinate == Vector2i(0, 6):
			state.coordinate = Vector2i(2, 5)
	model.load_position(position)
	var arakne := model.get_king("white") as ArakneKing
	arakne.initial_cooldown_turn_pending = false
	var cpu := _cpu(model, "black", 81)
	var brain: DupreAiBrain = cpu.brain
	brain.max_reply_leaves = 0
	brain.opening_session.begin(&"english_opening", model.global_turn_number)
	var thought = await cpu.think()
	_expect(thought != null and thought.search_profile.opening_book_override and not thought.search_profile.opening_book_hit, "next-turn lethal Spike Burst against a minor piece overrides traditional book play")
	_expect(thought != null and int(thought.search_profile.ability_obligation_count) >= 1 and int(thought.search_profile.ability_threat_next_turn_count) >= 1, "opening fallback reports the imminent ability-driven material obligation")
	_cleanup(cpu, model)


func _test_black_book_play() -> void:
	var model := _classic_model()
	await _submit(model, Vector2i(6, 4), Vector2i(4, 4))
	var cpu := _cpu(model, "black", 9)
	var thought = await cpu.think()
	_expect(thought != null and thought.search_profile.opening_book_hit and thought.piece_coordinate.x == 1, "Black conditions uniform family selection on White's observed first move")
	_cleanup(cpu, model)


func _test_special_kings_play_black_book() -> void:
	for king_type in [&"minotaur_king", &"rhetorician_king"]:
		var model := _classic_model()
		var position := model.capture_position()
		for state in position.pieces:
			if state.color == "black" and state.type_id == &"classic_king":
				state.type_id = king_type
		model.load_position(position)
		await _submit(model, Vector2i(6, 4), Vector2i(4, 4))
		var cpu := _cpu(model, "black", 19)
		var thought = await cpu.think()
		_expect(thought != null and thought.search_profile.opening_book_hit, String(king_type) + " follows compatible imported theory as Black")
		_cleanup(cpu, model)


func _test_special_ability_overrides_book() -> void:
	var model := _classic_model()
	var position := model.capture_position()
	for state in position.pieces:
		if state.color == "white" and state.type_id == &"classic_king":
			state.type_id = &"minotaur_king"
			state.current_cooldown = 0
			state.cooldown_reset_pending = false
		elif state.color == "white" and state.coordinate == Vector2i(6, 4):
			state.coordinate = Vector2i(4, 7)
		elif state.color == "black" and state.type_id == &"classic_king":
			state.coordinate = Vector2i(3, 4)
			state.max_hp = 4
			state.current_hp = 2
	model.load_position(position)
	var cpu := _cpu(model, "white", 91)
	var brain: DupreAiBrain = cpu.brain
	brain.opening_session.begin(&"italian_game", model.global_turn_number)
	var thought = await cpu.think()
	_expect(thought != null and thought.action_kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY and thought.target == Vector2i(3, 4) and thought.search_profile.opening_book_override, "a lethal Minotaur ability overrides an active traditional opening")
	_expect(brain.opening_session.book_moves_played == 0, "a special-King opening override does not consume Dupre's book-move allowance")
	_cleanup(cpu, model)


func _test_reset_and_special_kings() -> void:
	var model := _classic_model()
	var cpu := _cpu(model, "white", 10)
	await cpu.think()
	var position := model.capture_position()
	model.load_position(position)
	_expect(not cpu.brain.opening_session.active and cpu.brain.opening_session.exit_reason == &"not_started", "position replacement resets the opening session")
	await cpu.think()
	_expect(cpu.brain.opening_session.active and cpu.brain.opening_session.selected_family_id != &"", "a replaced starting position creates a fresh opening session")
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "black")
	_expect(not cpu.brain.opening_session.active, "changing the controlled side resets opening state")
	_cleanup(cpu, model)

	for king_type in [&"arakne_king", &"minotaur_king", &"rhetorician_king"]:
		var special_model := _classic_model()
		var state := special_model.capture_position()
		for piece_state in state.pieces:
			if piece_state.color == "white" and piece_state.type_id == &"classic_king": piece_state.type_id = king_type
		special_model.load_position(state)
		var special_cpu := _cpu(special_model, "white", 11)
		var special_thought = await special_cpu.think()
		_expect(special_thought != null and special_thought.search_profile.opening_book_hit, String(king_type) + " can use authoritative orthodox opening moves")
		_cleanup(special_cpu, special_model)


func _test_normal_dupre_after_book_exit() -> void:
	var model := _classic_model()
	var cpu := _cpu(model, "white", 12)
	var brain: DupreAiBrain = cpu.brain
	brain.max_book_moves = 0
	brain.max_reply_leaves = 1
	var thought = await cpu.think()
	_expect(thought != null and not thought.search_profile.opening_book_hit and thought.search_profile.selected_status == &"breadth_fallback" and thought.search_profile.evaluated_reply_count == 1, "after book exit Dupre retains normal policy-guided tactical behavior")
	_cleanup(cpu, model)


func _route_with_own_moves(family_id: StringName, color: String, minimum: int) -> Array[Dictionary]:
	var stack: Array[Dictionary] = [{"node": 0, "path": [], "count": 0}]
	while not stack.is_empty():
		var entry: Dictionary = stack.pop_back()
		if int(entry.count) >= minimum:
			var result: Array[Dictionary] = []
			result.assign(entry.path)
			return result
		for descriptor in OpeningBook.child_descriptors(family_id, int(entry.node), "white") + OpeningBook.child_descriptors(family_id, int(entry.node), "black"):
			var next_path: Array = entry.path.duplicate()
			next_path.append(descriptor)
			stack.append({"node": int(descriptor.node), "path": next_path, "count": int(entry.count) + int(descriptor.color == color)})
	return []


func _classic_model() -> ChessBoardModel:
	var model := ChessBoardModel.new()
	model.diagnostic_logging_enabled = false
	add_child(model)
	var position := model.capture_position()
	for state in position.pieces:
		if String(state.type_id).contains("king"): state.type_id = &"classic_king"
	position.current_turn = "white"
	position.global_turn_number = 1
	model.load_position(position)
	return model


func _cpu(model: ChessBoardModel, color: String, seed_value: int) -> ChessCpuPlayer:
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, color)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	cpu.set_random_seed(seed_value)
	return cpu


func _submit_descriptor(model: ChessBoardModel, descriptor: Dictionary) -> bool:
	var from: Vector2i = descriptor.from
	var piece: ModelPiece = model.board[from.x][from.y]
	if piece == null: return false
	var expected_path: Array[Vector2i] = []
	expected_path.assign(descriptor.path)
	for action in model.get_legal_primary_actions(model.current_turn):
		if action.piece == piece and action.target == descriptor.to and action.path == expected_path:
			return await model.submit_move(action.piece, action.target)
	return false


func _submit(model: ChessBoardModel, from: Vector2i, to: Vector2i) -> bool:
	var piece: ModelPiece = model.board[from.x][from.y]
	return piece != null and await model.submit_move(piece, to)


func _is_move(thought, from: Vector2i, to: Vector2i) -> bool:
	return thought != null and thought.action_kind == ChessPrimaryAction.Kind.MOVE and thought.piece_coordinate == from and thought.target == to


func _thought_matches_any(thought, descriptors: Array[Dictionary]) -> bool:
	for descriptor in descriptors:
		if _is_move(thought, descriptor.from, descriptor.to) and thought.path == descriptor.path:
			return true
	return false


func _cleanup(cpu: ChessCpuPlayer, model: ChessBoardModel) -> void:
	cpu.queue_free()
	model.queue_free()


func _expect(condition: bool, description: String) -> void:
	checks += 1
	if not condition: failures.append(description)
