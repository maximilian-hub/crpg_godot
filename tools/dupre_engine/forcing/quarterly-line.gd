extends "res://tools/dupre_engine/forcing/placements.gd"
## One primary can be legal through both pawn and bishop movement. Keep
## every distinct route. Collapse only identical commands for execution.
func _find(s: ChessCoreState, move) -> ChessCoreAction:
	if not move is String: return super._find(s,move)
	var found: ChessCoreAction = null
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		if _move(a)!=move: continue
		if found!=null:
			if not _require(a.kind==ChessCoreAction.Kind.MOVE and a.color==found.color and
					not s.piece_by_id(a.piece_id).granted_movement_types.is_empty() and
					Desc.descriptor(a)==Desc.descriptor(found),"ambiguous study move "+move): return null
		else: found = a
	if not _require(found!=null,"unavailable study move "+move): return null
	return found
