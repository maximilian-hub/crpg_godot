extends RefCounted
## Split-only placement policy, shared by live Dupre and speculative reactions.
## Up to eight squares / 28 unordered pairs. Only occupancy is projected; no
## action resolution, state-tree search, RNG, or edits to the source position.

const BLOCK := 12.0  # Worth more than a queen; a pawn can often do both.


static func choose(state: ChessCoreState, choice: ChessCoreChoice, offered: Array):
	var king := state.piece_by_id(choice.piece_id)
	if king == null: return null
	var occupancy := state.occupancy.duplicate()
	var first := state.occupant(choice.previous_split_square)
	if first != null and first.type_id == &"slime_pawn" and first.color == king.color:
		# Score both stages against the same original attack lines. Otherwise a
		# first pawn that blocks a rook would look free to walk away on stage two.
		occupancy.erase(first.coordinate)
	else:
		first = null
	var threats: Array[ChessCorePiece] = []
	for p in state.pieces:
		if p.color != king.color and ClassicChessCore.directly_attacks_in_occupancy(p, p.coordinate, king.coordinate, occupancy):
			threats.append(p)
	var immediate := _has_next_move(state, king)
	var options: Array[Dictionary] = []
	var forced = null
	for square: Vector2i in choice.options:
		if square not in offered or state.occupant(square) != null: continue
		if forced == null: forced = square
		# Mandatory even when all options vanish, but never waste a pawn if
		# a surviving square is available.
		if square.x == _last_rank(king.color): continue
		options.append(_option(state, king.color, square))
	if options.is_empty(): return forced
	var previous := _option(state, king.color, first.coordinate) if first != null else {}
	var best := -INF
	var best_square = null
	for i in range(options.size()):
		var a := options[i]
		if choice.remaining_selections > 1 and options.size() > 1:
			for j in range(i + 1, options.size()):
				var score := _score(king, threats, occupancy, a, options[j], immediate)
				if score > best:
					best = score
					best_square = a.square
		else:
			var score := _score(king, threats, occupancy, a, previous, immediate)
			if score > best:
				best = score
				best_square = a.square
	return best_square


static func _has_next_move(state: ChessCoreState, king: ChessCorePiece) -> bool:
	var switched := bool(state.resolution_context.get("turn_switched", false))
	var next_side := state.current_turn if switched else ("white" if state.current_turn == "black" else "black")
	if next_side != king.color: return false
	# A forced Spit Out consumes the turn. Socratic control removes the
	# player's choice. Other pending autonomous effects are not rolled out.
	if SlimeCoreRules.is_engulfing(king) and SlimeCoreRules.turns_remaining(king) <= (0 if switched else 1): return false
	return int(state.socratic_turns_by_color.get(king.color, 0)) == 0


static func _last_rank(color: String) -> int:
	return 0 if color == "white" else 7


static func _option(state: ChessCoreState, color: String, square: Vector2i) -> Dictionary:
	var pawn := ChessCorePiece.new()
	pawn.type_id = &"slime_pawn"
	pawn.color = color
	pawn.coordinate = square
	var targets: Array[Vector2i] = []
	var direction := -1 if color == "white" else 1
	for dy in [-1, 1]:
		var to := square + Vector2i(direction, dy)
		var victim := state.occupant(to)
		if victim != null and victim.color != color and ClassicChessCore.directly_attacks_in_occupancy(pawn, square, to, state.occupancy):
			targets.append(to)
	var advance := 7 - square.x if color == "white" else square.x
	var quiet := advance * 0.10 + (3.5 - absf(square.y - 3.5)) * 0.04
	quiet += DupreFrontlinePolicy.adjacent_empty_in_occupancy(square, state.occupancy) * 0.08
	var enemy := "black" if color == "white" else "white"
	quiet += DupreFrontlinePolicy.supported_pressure_adjustment(ClassicChessCore.attackers(state, square, enemy).size(), ClassicChessCore.attackers(state, square, color).size())
	return {"square": square, "pawn": pawn, "targets": targets, "quiet": quiet}


static func _score(king: ChessCorePiece, threats: Array[ChessCorePiece], board: Dictionary, a: Dictionary, b: Dictionary, immediate: bool) -> float:
	board[a.square] = a.pawn
	if not b.is_empty(): board[b.square] = b.pawn
	var stationary := _protection(king, threats, board)
	var best := stationary # Keeping the shield is an option.
	var pressure := 0.0
	for plan: Dictionary in [a, b]:
		if plan.is_empty(): continue
		for to: Vector2i in plan.targets:
			var victim: ChessCorePiece = board[to]
			var capture := victim.current_hp <= 1
			var value := SlimeAiPolicy.material_value(victim.type_id)
			if not capture: value *= 0.25 / victim.current_hp
			if victim.is_king():
				var damage := 2 if victim.type_id == &"archer_king" and ArcherCoreRules.is_drawing(victim) else 1
				value = 1000.0 if victim.current_hp <= damage else 12.0
			pressure = maxf(pressure, minf(value, 9.0))
			if not immediate: continue # A target that can move is not a won piece.
			if capture:
				board.erase(plan.square)
				if to.x == _last_rank(king.color): board.erase(to)
				else: board[to] = plan.pawn
			# Nonlethal contact damages in place. A capture, unlike a threat,
			# can remove the original checker or reopen its line to our king.
			var protection := _protection(king, threats, board, victim if capture else null)
			best = maxf(best, protection + value)
			if capture:
				board[to] = victim
				board[plan.square] = plan.pawn
	board.erase(a.square)
	if not b.is_empty(): board.erase(b.square)
	# Quiet geometry is only a tiebreaker for tactical choices.
	# Even a pawn that must stay put to maintain the shield can usefully
	# threaten a piece. Never price that alternative as an executed capture.
	return best + pressure * (0.02 if immediate else 0.15) + 0.1 * (float(a.quiet) + float(b.get("quiet", 0.0)))


static func _protection(king: ChessCorePiece, threats: Array[ChessCorePiece], board: Dictionary, removed: ChessCorePiece = null) -> float:
	var result := 0.0
	for checker in threats:
		if checker != removed and ClassicChessCore.directly_attacks_in_occupancy(checker, checker.coordinate, king.coordinate, board):
			result -= BLOCK if checker.attack_power < king.current_hp else 100.0
	return result
