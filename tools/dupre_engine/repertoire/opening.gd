extends RefCounted
## Opening proposal owned by one ticket. Planning happens synchronously on
## a copy. Only a successfully submitted action can advance the real book.
const Policy := preload("res://scripts/ai/dupre_move_policy.gd")

var prepared: DupreOpeningSession
var before := 0
var after := 0
var candidate := {}
var pending := {}
var matched := false
var hit := false
var reason := ""
var recovery := false
var cost := 0


static func _copy(source: DupreOpeningSession) -> DupreOpeningSession:
	var fresh := DupreOpeningSession.new()
	fresh.active = source.active
	fresh.selected_family_id = source.selected_family_id
	fresh.node_id = source.node_id
	fresh.book_moves_played = source.book_moves_played
	fresh.own_actions_played = source.own_actions_played
	fresh.started_global_turn = source.started_global_turn
	fresh.deviated = source.deviated
	fresh.exit_reason = source.exit_reason
	fresh.last_observed_enemy_move = source.last_observed_enemy_move
	return fresh


func propose(cpu: ChessCpuPlayer, brain: DupreAiBrain, actions: Array[ChessPrimaryAction]) -> void:
	var session: DupreOpeningSession = brain.opening_session
	if not session.active and session.exit_reason != &"not_started": return
	var began := Time.get_ticks_usec()
	var trial := DupreAiBrain.new(cpu)
	trial.previous_own_actions = brain.previous_own_actions.duplicate(true)
	trial.max_book_moves = brain.max_book_moves
	prepared = _copy(session)
	trial.opening_session = prepared
	trial._begin_profile(actions.size())
	trial._begin_book_profile()
	trial._root_revision = cpu.model.position_revision
	# No signal, asynchronous work or board edit during these calls.
	before = cpu.rng.state
	trial._ensure_opening_session()
	if prepared.active:
		trial._ensure_tactical_map()
		trial._populate_tactical_profile()
		var policy := Policy.new(cpu,trial.previous_own_actions,trial._tactical_map,
				brain.endgame_policy_enabled,brain.endgame_technique_enabled,brain.policy_detailed_profiling_enabled)
		var plan: ChessAiPlan = trial._try_opening_book(actions,policy)
		if plan:
			var action := plan.action
			if action.kind == ChessPrimaryAction.Kind.MOVE and action.path.size()==1:
				candidate = ChessActionCodec.describe(action)
				candidate.erase("piece_type")
				pending = trial._pending_book_action.duplicate(true)
				var options := trial._current_book_descriptors()
				recovery = not options.is_empty() and int(options[0].node)<0
			else:
				reason = "special_action"
		elif trial.last_profile.get("opening_book_override",false):
			reason = String(trial.last_profile.get("opening_ability_override_reason",""))
			if reason.is_empty(): reason = "tactical_override"
	if not prepared.active: reason = String(prepared.exit_reason)
	after = cpu.rng.state
	cpu.rng.state = before
	cost = Time.get_ticks_usec() - began


func confirm(brain: DupreAiBrain, action: ChessPrimaryAction, worker: bool, forecast: Dictionary) -> bool:
	hit = forecast.get("stop","")=="book"
	matched = worker and not pending.is_empty() and brain._descriptor_matches_action(pending,action) and \
			candidate.get("piece_id")==action.piece.piece_id
	if hit:
		# Godot decodes JSON numbers as floats. Check the exact value
		# without rounding a malformed depth to an acceptable integer.
		var depth = forecast.get("depth",0)
		if not matched or forecast.get("status")!="completed" or (depth!=5 and depth!=6) or \
				forecast.get("verification")!="none" or forecast.get("value")==null: return false
		var rows: Array = forecast.get("root_rows",[])
		if rows.is_empty() or rows[0].get("bound")!="exact" or rows[0].get("value")!=forecast.value or \
				rows[0].get("action")!=forecast.line[0]: return false
	if not candidate.is_empty() and not hit: reason = "matched_by_search" if matched else "search_preferred_other"
	return true


func profile() -> Dictionary:
	if not prepared: return {}
	return {"family":String(prepared.selected_family_id),"previous":prepared.book_moves_played,
			"node":prepared.node_id,"recovery":recovery,"proposed":candidate.duplicate(true),
			"hit":hit,"matched":matched,"reason":reason,"prepare_us":cost}


func commit(cpu: ChessCpuPlayer, brain: DupreAiBrain, action: ChessPrimaryAction, origin: Vector2i) -> void:
	brain._pending_book_action.clear()
	if prepared:
		# An actual prompt can have consumed randomness during submission.
		# Never rewind its answer or restore a seed from an obsolete ticket.
		if cpu.rng.state==before: cpu.rng.state = after
		brain.opening_session = prepared
		if matched and brain._descriptor_matches_executed_action(pending,action,origin):
			brain._pending_book_action = pending.duplicate(true)
	var session: DupreOpeningSession = brain.opening_session
	if session.active and brain._pending_book_action.is_empty() and not session.deviated:
		# An ordinary search can choose another move from this very line.
		# Otherwise switch to the family's recovery pool on the next turn.
		var played := brain._action_descriptor(action)
		played.from = origin
		brain._advance_node_for_descriptor(played)
