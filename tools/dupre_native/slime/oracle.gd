extends "res://tools/dupre_native/rules.gd"
## Start each comparison from the same public position. Enumerate every
## legal action and every answer, including promotions owned by the cargo.
func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null: return {}
	if not _require(normalize_cargo(s), "invalid cargo"): return {}
	var before := immutable(s)
	var initial := inspect_state(s)
	var roots := []
	var rejected := []
	var moves := ClassicChessCore.legal_actions(s, s.current_turn)
	for a in moves:
		roots.append(expand(s, a))
	if not moves.is_empty():
		var wrong := moves.front().copy() as ChessCoreAction
		wrong.piece_id = "missing"
		rejected.append(rejection(s, wrong))
		var bad_path := moves.back().copy() as ChessCoreAction
		bad_path.path.push_front(Vector2i(-1,-1))
		rejected.append(rejection(s, bad_path))
	var lines := {}
	for key in item.lines:
		lines[key] = line(s, item.lines[key])
	_require(before == immutable(s), "Slime probe changed its input")
	return {"id":item.id, "initial":initial, "roots":roots, "rejected":rejected, "lines":lines}


static func normalize_cargo(s: ChessCoreState) -> bool:
	# JSON numbers inside the untyped custom dictionary arrive as floats.
	# Recreate the integer fields written by a real Engulf before comparing.
	for piece in s.pieces:
		if piece.type_id != &"slime_king" or not SlimeCoreRules.is_engulfing(piece): continue
		var raw := SlimeCoreRules.engulfed_snapshot(piece)
		var restored := SlimeCoreRules.restore_snapshot(raw, Vector2i(raw.coordinate[0],raw.coordinate[1]))
		if restored == null: return false
		piece.custom_state.engulfed_piece = SlimeCoreRules.snapshot_piece(restored)
	return true
