extends DupreAiBrain
## Offline only. Admit no new roots and never award points for "escaping".
## A witnessed loss changes this reply; unknown falls back to ordinary evaluation.
const Wire := preload("res://tools/dupre_last_defense_audit.gd")
const Check := preload("res://tools/dupre_previous_defense_audit.gd")
const LEAF_LIMIT := 192
var enabled := false
var resolution_cap := -1
var active_reply := false
var loss := {}
var probes := 0
var steps := 0
var escapes := 0
var unknowns := 0
var losses: Array[Dictionary] = []
var remaining := 0
var watch := {}
var watching := false
var watched := {}
var advance_watched := false # Oracle diagnostic only; never part of the ordinary A/B.
var advanced := false

func _budget_exhausted() -> bool:
	return (resolution_cap >= 0 and last_profile.get("core_resolution_count", 0) >= resolution_cap) or super._budget_exhausted()

func _prepare_core_candidate(record: Dictionary) -> void:
	await super._prepare_core_candidate(record)
	if not advance_watched or record.screen_status != ScreenStatus.READY or not Check.matches(ActionCodec.describe(record.action), watch.root):
		return
	# Only change traversal. A "forcing" tag also feeds fallback/evaluation,
	# so do not relabel the reply. Evaluate it first in the following hook.
	for i in record.replies.size():
		if not record.replies[i].forcing and Check.matches(_wire_reply(record.replies[i]), watch.setup):
			record.replies.push_front(record.replies.pop_at(i))
			advanced = true
			break

func _advance_candidate_reply(record: Dictionary, forcing_only: bool, alpha: float) -> bool:
	# Consume slot zero exactly once in the normal scorer with its original
	# metadata. Completion skips the cached slot, and forcing coverage does
	# not get credit for an originally quiet action.
	if advance_watched and advanced and forcing_only and record.screen_status == ScreenStatus.READY and record.completion_cursor == 0 and record.forcing_cursor == 0 and Check.matches(ActionCodec.describe(record.action), watch.root):
		return await super._advance_candidate_reply(record, false, -INF)
	return await super._advance_candidate_reply(record, forcing_only, alpha)

func _evaluate_core_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	watching = (not watch.is_empty() and record.action.piece.piece_id == watch.root.piece_id
		and reply.piece_id == watch.setup.piece_id and Check.matches(ActionCodec.describe(record.action), watch.root)
		and Check.matches(_wire_reply(reply), watch.setup))
	if watching: watched = {"reply_number":int(last_profile.evaluated_reply_count) + 1, "outcome":"not probed"}
	if not enabled: return await super._evaluate_core_record_reply(record, reply)
	loss = {}
	active_reply = true
	var result := await super._evaluate_core_record_reply(record, reply)
	active_reply = false
	if not loss.is_empty():
		assert(result.valid and result.complete and not result.has("lower_bound"))
		loss.root = ActionCodec.describe(record.action)
		loss.setup = _wire_reply(reply)
		losses.append(loss)
		# Feed the ordinary cutoff only after checking every defense. Replace
		# its immediate-terminal label below: the setup did not end the game.
		result.defeated_by = record.child_state.current_turn
	return result

func _wire_reply(reply: Dictionary) -> Dictionary:
	return {"piece_id":reply.piece_id, "kind":reply.kind, "from":[reply.from.x, reply.from.y],
		"target":[reply.target.x, reply.target.y], "path":reply.path.map(func(s): return [s.x, s.y])}

func _mark_refuted(record: Dictionary, score: float, witness: Dictionary) -> void:
	if witness.get("source") == "reply" and not loss.is_empty():
		witness = {"source":"forced_king_net", "winner":witness.winner, "setup":loss.setup, "defenses":loss.hits.size()}
		loss = {}
	super._mark_refuted(record, score, witness)

func _evaluate_core_state(s: ChessCoreState, ceiling: ReplyCeiling = null, line: CollateralRescue.ExchangeLine = null) -> float:
	if enabled and active_reply and not _dupre_budget_exhausted() and eligible(s, player.controlled_color):
		var proof := await examine(s, player.controlled_color, LEAF_LIMIT)
		if watching: watched.outcome = proof.status
		if proof.status == "loss":
			loss = proof
			_last_evaluation_complete = true
			return -1000000.0
		if _dupre_budget_exhausted() or not _search_is_current():
			_last_evaluation_complete = false
			return 0.0
	return await super._evaluate_core_state(s, ceiling, line)

static func eligible(s: ChessCoreState, side: String) -> bool:
	if s == null or s.battle_over or s.current_turn != side: return false
	for p in s.pieces:
		if p.color == side and p.is_king():
			return p.current_hp == 1 and not ClassicCoreBackend.king_attackers(s, side).is_empty()
	return false

func _stopped() -> bool:
	# A headless standalone certificate test needn't create a live player.
	return remaining <= 0 or (player != null and (_dupre_budget_exhausted() or not _search_is_current()))

func _step(s: ChessCoreState, a: ChessCoreAction) -> ChessCoreState:
	remaining -= 1
	steps += 1
	if player != null: last_profile.core_resolution_count += 1
	var r := ClassicCoreBackend.resolve(s, ClassicCoreBackend.describe(a))
	if player != null: await _cooperate()
	return r.state if r.status == ChessCoreStepResult.Status.COMPLETED else null

func _unknown() -> Dictionary:
	unknowns += 1
	return {"status":"unknown"}

func _escape(a: ChessCoreAction) -> Dictionary:
	escapes += 1
	return {"status":"escape", "defense":Wire.descriptor(a)}

func examine(s: ChessCoreState, side: String, limit: int) -> Dictionary:
	probes += 1
	remaining = limit
	var defenses := ClassicCoreBackend.reply_actions(s)
	if defenses.is_empty(): return _unknown()
	var hits := []
	for a in defenses:
		if _stopped(): return _unknown()
		var child := await _step(s, a)
		match Check.outcome(child, side):
			"unknown": return _unknown()
			"holds": return _escape(a)
			"loses":
				hits.append({"defense":Wire.descriptor(a), "terminal":true})
				continue
		if child.current_turn != ("black" if side == "white" else "white"): return _unknown()
		# Use king contact only for ordering. Other abilities, passives and
		# paths remain legal witnesses; lack of a contact is NOT an escape.
		var enemy := Check.threats_first(child)
		if enemy.is_empty(): return _unknown()
		var witness := {}
		for b in enemy:
			if _stopped(): return _unknown()
			var leaf := await _step(child, b)
			match Check.outcome(leaf, side):
				"unknown": return _unknown()
				"loses":
					witness = Wire.descriptor(b)
					break
		if witness.is_empty(): return _escape(a)
		hits.append({"defense":Wire.descriptor(a), "hit":witness})
	return {"status":"loss", "hits":hits}

func report() -> Dictionary:
	return {"enabled":enabled, "per_leaf_cap":LEAF_LIMIT, "resolution_cap":resolution_cap,
		"probes":probes, "steps":steps, "escapes":escapes, "unknowns":unknowns, "losses":losses, "watched":watched,
		"advanced_recorded_setup":advanced}
