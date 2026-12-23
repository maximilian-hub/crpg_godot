extends "res://tools/dupre_native/depth/player.gd"
## The game exposes both native and granted routes. Preserve their multiplicity
## throughout search. Only the final lookup can use a single representative of
## an identical command on the same live piece.
class GrantPlayer extends Challenger:
	func choose_plan(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
		var seen := {}
		var lookup: Array[ChessPrimaryAction] = []
		for a in actions:
			var key := [a.piece,a.kind,a.target,a.path]
			if seen.has(key):
				if a.kind!=ChessPrimaryAction.Kind.MOVE or a.piece.granted_movement_types.is_empty():
					return null
				continue
			seen[key] = true
			lookup.append(a)
		# The parent hands the entire public snapshot to search. Its action
		# argument is used to look up the resulting command in the live list.
		var result := super.choose_plan(lookup)
		if result!=null: measurement.legal = actions.size()
		return result


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := super._cpu(model,side)
	if side==model.current_turn:
		active = GrantPlayer.new(cpu)
		active.engine_factory = _new_search
		cpu.brain = active
		cpu.decision_trace = active.trace
	return cpu


func _find(s: ChessCoreState, move) -> ChessCoreAction:
	if move is String: return super._find(s,move)
	var p := s.piece_by_id(move.piece_id)
	if p==null or p.granted_movement_types.is_empty(): return super._find(s,move)
	# A descriptor includes piece, color, kind, both squares and every landing.
	# The authoritative core accepts the same descriptor for either origin.
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		if a.color==move.color and Audit.matches(move,Desc.descriptor(a)): return a
	_require(false,"unavailable command on granted piece")
	return null
