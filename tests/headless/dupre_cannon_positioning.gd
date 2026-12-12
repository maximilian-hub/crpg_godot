extends Node

var failures: Array[String] = []
var checks := 0


func _ready() -> void:
	await _test_setup_shortlist()
	if failures.is_empty():
		print("DUPRE CANNON POSITIONING: PASS (%d checks)" % checks)
		get_tree().quit(0)
	else:
		for failure in failures: printerr("FAIL: ", failure)
		get_tree().quit(1)


func _test_setup_shortlist() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/fixtures/dupre_replay/cannon_range_setup.json"))
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	add_child(model)
	if not model.load_position(ChessPositionCodec.from_dictionary(data).position):
		_expect(false, "load the frame before the g5 shot"); return
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "black")
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var brain: DupreAiBrain = cpu.brain
	var before := ChessPositionCodec.to_json(model.capture_position())
	var cannon: CannonKing = model.get_king("black")
	for variant in ["ordinary", "only_unsafe", "one_slot", "recent_hit"]:
		if variant == "recent_hit":
			model.piece_damaged.emit(cannon, 1, cannon.current_hp, cannon.max_hp)
		brain.candidate_limit = 1 if variant == "one_slot" else DupreAiBrain.DEFAULT_CANDIDATE_LIMIT
		var legal := model.get_legal_primary_actions("black")
		if variant == "only_unsafe":
			legal = legal.filter(func(a): return a.piece != cannon or a.kind != ChessPrimaryAction.Kind.MOVE or a.target == Vector2i(1,3))
		var policy := DupreMovePolicy.new(cpu)
		brain._begin_profile(legal.size())
		brain._begin_book_profile()
		var ranked := await brain._rank_actions(legal, policy)
		var selected := await brain._select_candidates(ranked, policy)
		var setups := selected.filter(func(e): return e.candidate_reason == &"cannon_setup")
		match variant:
			"ordinary":
				_expect(setups.size() == 1 and selected.size() == 6, "one setup replaces a redundant shot without increasing width")
				if not setups.is_empty():
					var step: ChessPrimaryAction = setups[0].action
					_expect(step in legal and step.target in [Vector2i(1,4), Vector2i(1,5)], "admit the legal Ke7 or Kf7 path, not attacked Kd7")
					_expect(brain._candidate_reason_priority(setups[0].candidate_reason) == 0 and setups[0].policy == policy.score(step), "setup confers neither fallback priority nor a score bonus")
				_expect(selected.any(func(e): return e.action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY and e.action.target == Vector2i(3,6)), "retain the best-ranked g5 shot")
				_expect(selected.any(func(e): return e.action.piece.type == "knight"), "retain the non-shot alternative")
			"only_unsafe":
				_expect(setups.is_empty() and CannonKingAiLayer.redundant_shot_slot(selected) >= 0, "keep the redundant shot if only the attacked setup is offered")
			"recent_hit":
				_expect(setups.size() == 1 and brain.last_profile.king_safety_candidates_retained == 0, "a past hit does not suppress an otherwise safe Cannon setup")
			"one_slot":
				_expect(setups.is_empty() and selected.size() == 1 and selected[0].action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY, "never replace the only shot")
	_expect(before == ChessPositionCodec.to_json(model.capture_position()), "shortlisting leaves the live position untouched")
	var attacked := data.duplicate(true)
	for p in attacked.pieces:
		if p.color == "white" and p.type == "bishop" and int(p.coordinate[0]) == 3:
			p.coordinate = [2,6] # Bg6 attacks e8 via f7.
			attacked.last_move.to = p.coordinate
	_expect(model.load_position(ChessPositionCodec.from_dictionary(attacked).position), "load a direct bishop attack on Cannon")
	var attacked_legal := model.get_legal_primary_actions("black")
	var attacked_policy := DupreMovePolicy.new(cpu)
	_expect(not attacked_policy.tactical_map.king_attackers("black").is_empty(), "the bishop has a clear diagonal to Cannon")
	brain._begin_profile(attacked_legal.size())
	brain._begin_book_profile()
	var defenses := await brain._select_candidates(await brain._rank_actions(attacked_legal, attacked_policy), attacked_policy)
	_expect(brain.last_profile.king_safety_candidates_retained > 0 and not defenses.any(func(e): return e.candidate_reason == &"cannon_setup"), "a real attack still suppresses speculative Cannon setup")
	# Give the existing g5 shot the bishop AND a queen to attack. Don't trade
	# it away just because the king could walk off the back rank.
	var productive := data.duplicate(true)
	for p in productive.pieces:
		if p.type == "queen" and p.color == "white": p.coordinate = [4,6]
	_expect(model.load_position(ChessPositionCodec.from_dictionary(productive).position), "load a productive immediate-shot control")
	brain.candidate_limit = DupreAiBrain.DEFAULT_CANDIDATE_LIMIT
	var legal := model.get_legal_primary_actions("black")
	var policy := DupreMovePolicy.new(cpu)
	brain._begin_profile(legal.size())
	brain._begin_book_profile()
	var ranked := await brain._rank_actions(legal, policy)
	var selected := await brain._select_candidates(ranked, policy)
	_expect(selected.any(func(e): return e.action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY and e.action.target == Vector2i(3,6) and e.candidate_reason != &"policy") and not selected.any(func(e): return e.candidate_reason == &"cannon_setup"), "keep a productive shot and its tactical priority")
	for variant in ["white", "already_in_range", "friendly_fire", "no_major"]:
		var copy := data.duplicate(true)
		for p in copy.pieces:
			if variant == "white":
				p.coordinate[0] = 7 - int(p.coordinate[0])
				p.color = "white" if p.color == "black" else "black"
			elif variant == "already_in_range" and p.type == "cannon_king": p.coordinate = [1,4]
			elif variant == "friendly_fire" and Vector2i(p.coordinate[0], p.coordinate[1]) == Vector2i(6,4): p.color = "black"
			elif variant == "no_major" and p.color == "white" and p.type == "queen": p.type = "bishop"
		if variant == "white": copy.current_turn = "white"
		_expect(model.load_position(ChessPositionCodec.from_dictionary(copy).position), "load %s setup control" % variant)
		var anchors := CannonKingAiLayer.new_pressure_anchors(model, model.get_king(copy.current_turn))
		if variant == "white":
			# Anchor is the north-west corner, so mirroring pieces does not
			# mirror the launch geometry. White would need two steps here.
			_expect(not anchors.is_empty() and not CannonKingAiLayer.reaches_pressure(Vector2i(6,4), anchors) and CannonKingAiLayer.reaches_pressure(Vector2i(5,4), anchors), "respect authoritative anchor range from the opposite edge")
		else:
			_expect(anchors.is_empty(), "no speculative slot for %s" % variant)
	# All origins, including White's mirrored ranks. Preserve the legal set
	# and iteration order when sharing the range bounds with the setup policy.
	var same := true
	var piece := ChessCorePiece.new()
	for row in range(8):
		for col in range(8):
			piece.coordinate = Vector2i(row,col)
			var expected: Array[Vector2i] = []
			for r in range(7):
				for c in range(7):
					if maxi(absi(r-row), absi(c-col)) <= CannonCoreRules.RANGE: expected.append(Vector2i(r,c))
			same = same and expected == CannonCoreRules.active_targets(null, piece)
	_expect(same, "mortar legality and ordering match for all 64 origins")
	cpu.queue_free(); model.queue_free(); await get_tree().process_frame


func _expect(condition: bool, message: String) -> void:
	checks += 1
	if not condition: failures.append(message)
