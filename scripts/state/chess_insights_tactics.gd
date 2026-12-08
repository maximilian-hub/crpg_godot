extends RefCounted
## Resumable check / unavoidable-damage queries on one detached position.
## Each advance performs at most one authoritative enumeration or resolution.
## Cursors, including pending choice trees, belong only to this job.

enum Phase { START_CHECK, CHECK, START_MATE, RESPONSE, START_REPLY, REPLY, DONE }

var phase := Phase.START_CHECK
var in_check := false
var in_mate := false
var state: ChessCoreState
var color: String
var attacker: String
var attacks: Outcomes
var responses: Outcomes
var replies: Outcomes
var response: ChessCoreState
var saw_response := false


## Depth-first stream of settled outcomes. An empty/rejected branch yields
## nothing. A forced pass is an explicit operation, not an invented move.
class Outcomes:
	var source: ChessCoreState
	var actions: Array[ChessCoreAction]
	var index := 0
	var pass_pending: bool
	var choices: Array[ChessCoreStepResult] = []
	var indices: Array[int] = []

	func _init(s: ChessCoreState, a: Array[ChessCoreAction], pass_if_empty: bool) -> void:
		source = s
		actions = a
		pass_pending = a.is_empty() and pass_if_empty

	func exhausted() -> bool:
		return choices.is_empty() and index == actions.size() and not pass_pending

	func advance() -> ChessCoreState:
		var result: ChessCoreStepResult
		if not choices.is_empty():
			var pending := choices.back() as ChessCoreStepResult
			var i: int = indices.back()
			var option = pending.choice.options[i]
			if i + 1 == pending.choice.options.size():
				choices.pop_back()
				indices.pop_back()
			else:
				indices[-1] = i + 1
			result = ClassicChessCore.resolve_choice(pending.state, option, false)
		elif pass_pending:
			pass_pending = false
			result = ClassicChessCore.resolve_forced_passes(source, false)
		elif index < actions.size():
			result = ClassicChessCore.resolve_action(source, actions[index], false)
			index += 1
		if result != null:
			if result.status == ChessCoreStepResult.Status.COMPLETED:
				return result.state
			if result.status == ChessCoreStepResult.Status.PENDING_CHOICE and result.choice != null and not result.choice.options.is_empty():
				choices.append(result)
				indices.append(0)
		return null


func _init(position: ChessCoreState, king_color: String) -> void:
	state = position
	color = king_color
	attacker = "black" if color == "white" else "white"
	if state == null or state.battle_over or _king(state) == null:
		phase = Phase.DONE


func advance() -> void:
	match phase:
		Phase.START_CHECK:
			var attack_turn := state.copy()
			attack_turn.current_turn = attacker
			attack_turn.resolution_context.clear()
			attack_turn.pending_choice = null
			attacks = Outcomes.new(attack_turn, ClassicChessCore.analysis_actions(attack_turn, attacker), false)
			phase = Phase.CHECK
		Phase.CHECK:
			in_check = _next_damages_king(attacks)
			if in_check or attacks.exhausted():
				attacks = null
				phase = Phase.START_MATE
		Phase.START_MATE:
			if state.current_turn != color:
				phase = Phase.DONE
				return
			responses = Outcomes.new(state, ClassicChessCore.legal_actions(state, color), true)
			phase = Phase.RESPONSE
		Phase.RESPONSE:
			if responses.exhausted():
				# A forced pass with no settled outcome isn't a proof of damage.
				in_mate = not responses.actions.is_empty() or saw_response
				phase = Phase.DONE
				return
			response = responses.advance()
			if response == null:
				return
			saw_response = true
			if _king(response) == null:
				return
			if response.battle_over:
				if response.battle_result == color:
					phase = Phase.DONE
			elif response.current_turn != attacker:
				phase = Phase.DONE
			else:
				phase = Phase.START_REPLY
		Phase.START_REPLY:
			replies = Outcomes.new(response, ClassicChessCore.legal_actions(response, attacker), true)
			phase = Phase.REPLY
		Phase.REPLY:
			if _next_damages_king(replies):
				# This defense fails; try the next settled response.
				replies = null
				phase = Phase.RESPONSE
			elif replies.exhausted():
				# One response survived every reply.
				phase = Phase.DONE


func _next_damages_king(stream: Outcomes) -> bool:
	var after := stream.advance()
	if after == null:
		return false
	var before := _king(stream.source)
	var survivor := after.piece_by_id(before.piece_id)
	return survivor == null or survivor.current_hp < before.current_hp


func _king(position: ChessCoreState) -> ChessCorePiece:
	for piece in position.pieces:
		if piece.color == color and piece.is_king():
			return piece
	return null
