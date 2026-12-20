extends RefCounted
class_name FoolCoreRules

const GOAL := 3
const LEGACY_GOAL := 6
const BOARD := Rect2i(0, 0, 8, 8)

static func can_cross(piece: ChessCorePiece, delta: Vector2i) -> bool:
	return absi(delta.x) == 1 and absi(delta.y) == 1 and (
		piece.custom_state.get("crowned", false) or delta.x == (-1 if piece.color == "white" else 1))

## Generate for the whole side because any available jump suppresses every quiet step.
static func paths(state: ChessCoreState, color: String) -> Dictionary:
	var key := "checker_paths_" + color
	if state.analysis_cache.has(key):
		return state.analysis_cache[key]
	var steps := {}
	var jumps := {}
	for piece in state.pieces:
		if piece.color != color or piece.type_id != &"checker" or piece.stunned:
			continue
		var routes: Array[Array] = []
		_extend(state, piece, [], [], routes)
		if not routes.is_empty():
			jumps[piece.piece_id] = routes
		elif jumps.is_empty():
			var quiet: Array[Array] = []
			for row in [-1, 1]:
				for file in [-1, 1]:
					var direction := Vector2i(row, file)
					var target := piece.coordinate + direction
					if can_cross(piece, direction) and BOARD.has_point(target) and state.occupant(target) == null:
						quiet.append([target])
			steps[piece.piece_id] = quiet
	var result := steps if jumps.is_empty() else jumps
	state.analysis_cache[key] = result
	return result


static func _extend(state: ChessCoreState, piece: ChessCorePiece, path: Array, crossed: Array, routes: Array[Array]) -> void:
	var extended := false
	for row in [-1, 1]:
		for file in [-1, 1]:
			var direction := Vector2i(row, file)
			var contact := piece.coordinate + direction
			var landing := contact + direction
			if not can_cross(piece, direction) or not BOARD.has_point(landing) or state.occupant(landing) != null:
				continue
			var victim := state.occupant(contact)
			if victim == null or victim.color == piece.color or victim.piece_id in crossed or RhetoricianCoreRules.blocks_direct_attack(state, piece, contact):
				continue
			extended = true
			var child := state.copy()
			var mover := child.piece_by_id(piece.piece_id)
			var next := path + [landing]
			var newly_crowned := step(child, mover, landing, [], false)
			if newly_crowned or mover.current_hp <= 0 or not child.defeated_king_colors.is_empty() or not outcome(child).is_empty():
				routes.append(next)
			else:
				_extend(child, mover, next, crossed + [victim.piece_id], routes)
	if not extended and not path.is_empty():
		routes.append(path)


static func step(state: ChessCoreState, piece: ChessCorePiece, landing: Vector2i, events: Array[ChessCoreEvent], emit_events: bool) -> bool:
	var origin := piece.coordinate
	var victim: ChessCorePiece
	if absi(landing.x - origin.x) == 2:
		victim = state.occupant(origin + (landing - origin).sign())
	if victim != null:
		ClassicChessCore._deal_damage(state, victim, 1, events, emit_events)
		if victim.current_hp <= 0:
			state.fool_captures[piece.color] += 1
	state.move_piece(piece, landing)
	if emit_events:
		if victim != null and victim.current_hp <= 0:
			ClassicChessCore._append_event(events, true, &"piece_captured", {
				"attacker_id": piece.piece_id, "defender_id": victim.piece_id,
				"from": origin, "to": landing, "captured_at": origin + (landing - origin).sign()})
		else:
			ClassicChessCore._append_event(events, true, &"piece_moved", {"piece_id": piece.piece_id, "from": origin, "to": landing})
	piece.has_moved = true
	var crown := not bool(piece.custom_state.get("crowned", false)) and ClassicChessCore._is_terminal_rank(piece)
	if crown:
		piece.custom_state["crowned"] = true
	ClassicChessCore._append_event(events, emit_events, &"checker_step", {
		"piece_id": piece.piece_id, "from": origin, "to": landing, "crowned": crown,
		"victim": victim.piece_id if victim != null else "", "captured": victim != null and victim.current_hp <= 0})
	ClassicChessCore._append_event(events, emit_events, &"piece_landed", {"piece_id": piece.piece_id, "from": origin, "to": landing})
	if state.defeated_king_colors.is_empty() and outcome(state).is_empty():
		ClassicChessCore._collect_archer_arrows(state, piece, landing, events, emit_events)
		ClassicChessCore._resolve_wraith_contact(state, piece, events, emit_events)
	return crown


static func remaining(pieces: Array, color: String) -> int:
	var count := 0
	for piece in pieces:
		if piece.type_id == &"checker" and piece.color == color:
			count += 1
		elif piece.type_id == &"slime_king":
			var swallowed: Dictionary = piece.custom_state.get("engulfed_piece", {})
			if swallowed.get("type") == "checker" and swallowed.get("color") == color:
				count += 1
	return count


static func outcome(state: ChessCoreState) -> Dictionary:
	for color in state.fool_captures:
		if state.fool_captures.size() == 1 and state.fool_captures[color] >= GOAL:
			return {"winner": color, "reason": "capture_goal"}
		if remaining(state.pieces, color) == 0:
			return {"winner": "black" if color == "white" else "white", "reason": "checkers_eliminated"}
	return {}
