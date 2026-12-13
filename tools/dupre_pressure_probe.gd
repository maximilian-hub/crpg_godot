extends DupreAiBrain
## Offline only. A witnessed exchange may buy work, never a score or a safe label.
var enabled := false
var handoff := false
var nomination_limit := 3
var resolution_cap := -1
var roots: Array[Dictionary] = []
var focus := {}
var probing := {}
var nominated := []
var king_id := ""
var initial_hp := 0
var initial_balance := 0
var active_reply := {}
var witness := {}
var stopped := false
var probes := 0
var bonus_replies := 0
var credit := 0
var report := {}
var handoff_log: Array[Dictionary] = []
var total_earned := 0

func _budget_exhausted() -> bool:
	return (resolution_cap >= 0 and int(last_profile.get("core_resolution_count",0)) >= resolution_cap) or super._budget_exhausted()

func _new_candidate_record(entry: Dictionary) -> Dictionary:
	var r := super._new_candidate_record(entry)
	roots.append(r)
	return r

func choose_plan(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
	# The fixture harness instantiates this single-decision brain once per run.
	assert(roots.is_empty() and report.is_empty())
	var plan := await super.choose_plan(actions)
	report = {"enabled":enabled, "focus":{} if focus.is_empty() else ActionCodec.describe(focus.action),
		"witness":witness, "veto":stopped, "probes":probes, "bonus_replies":bonus_replies, "nominated":nominated}
	if handoff:
		report.merge({"events":handoff_log, "earned_slots":total_earned})
	focus = {}
	roots.clear()
	return plan

func _countercapture_focus(records: Array[Dictionary]) -> Dictionary:
	var existing := super._countercapture_focus(records)
	if not enabled or not existing.is_empty() or _core_root_state == null: return existing
	# Don't divert any emergency, king-hit, or witnessed major-rescue work.
	for r in records:
		if r.screen_status != ScreenStatus.READY or r.candidate_reason in [
			&"immediate_win",&"king_safety",&"king_attack",&"ability_counterattack",&"king_counterattack"
		] or r.has("exchange_id"): return existing
	var best := 0
	var nominations: Array[Dictionary] = []
	var side: String = player.controlled_color
	for p in _core_root_state.pieces:
		if p.color == side and p.is_king():
			king_id = p.piece_id
			initial_hp = p.current_hp
	for r in records:
		var state: ChessCoreState = r.get("child_state")
		if state == null or state.current_turn == side: continue
		var actor := state.occupant(r.action.target)
		if actor == null or actor.color != side or actor.is_king() or actor.stunned: continue
		var before := _core_root_state.piece_by_id(actor.piece_id)
		if before != null and (actor.piece_id != r.action.piece.piece_id or before.coordinate == actor.coordinate): continue
		var king := state.piece_by_id(king_id)
		if king == null or king.current_hp < initial_hp or not ClassicCoreBackend.king_attackers(state, side).is_empty(): continue
		for victim in state.pieces:
			if victim.color == side or victim.type_id not in [&"queen",&"rook"]: continue
			var gap := int(MATERIAL_VALUES[victim.type_id]) - int(MATERIAL_VALUES.get(actor.type_id, 99))
			if gap <= 0 or gap < best or not ClassicChessCore.directly_attacks_square(state, actor, victim.coordinate): continue
			if before != null and ClassicChessCore.directly_attacks_square(_core_root_state, before, victim.coordinate): continue
			if gap > best: nominations.clear()
			best = gap
			if nominations.size() >= nomination_limit or (not nominations.is_empty() and is_same(nominations.back(), r)): continue
			nominations.append(r)
			r["pressure_source"] = actor.piece_id
			r["pressure_major"] = victim.piece_id
	if not nominations.is_empty():
		initial_balance = _exchange_balance(_core_root_state.pieces, side)
	for r in nominations:
		nominated.append(ActionCodec.describe(r.action))
		r["sample_pressure"] = true
		# Before any slot has been visited: keep every path and forcing flag.
		# Never postpone a king hit; then test capture of the attacker, captures
		# made by the threatened major, and captures that ignore it.
		var ordered: Array = []
		var buckets := [[], [], [], [], []]
		var child: ChessCoreState = r.child_state
		for reply in r.replies:
			var category := 4
			if reply.reply_class >= 3: category = 0
			elif reply.forcing and reply.kind == ChessCoreAction.Kind.MOVE:
				var target := child.occupant(reply.target)
				if target != null and target.color == side:
					if target.piece_id == r.pressure_source: category = 1
					elif reply.piece_id == r.pressure_major: category = 2
					elif MATERIAL_VALUES.get(target.type_id, 0) >= 3: category = 3
			buckets[category].append(reply)
		for bucket in buckets: ordered.append_array(bucket)
		r.replies.assign(ordered)
	return existing

func _evaluate_record_reply(r: Dictionary, reply: Dictionary) -> Dictionary:
	var available := focus.is_empty()
	if handoff:
		# Reserve a single sample per nominee; do not miss an alternative's
		# distinguishing capture merely because another root currently owns focus.
		available = not r.has("pressure_sampled") and not r.has("pressure_negative")
	var inspect: bool = r.get("sample_pressure", false) and available and not r.get("pressure_veto",false) and probes < 3 and reply.kind == ChessCoreAction.Kind.MOVE
	if inspect:
		var target: ChessCorePiece = r.child_state.occupant(reply.target)
		inspect = target != null and target.color == player.controlled_color and (
			target.piece_id == r.pressure_source or (reply.piece_id != r.pressure_major and MATERIAL_VALUES.get(target.type_id, 0) >= 3))
	if inspect:
		active_reply = reply
		probing = r
	var watch_escape: bool = r.get("sample_pressure",false) and reply.piece_id == r.pressure_major and reply.kind == ChessCoreAction.Kind.MOVE
	var escaped_with_tempo := false
	if watch_escape and r.has("child_state"):
		var target: ChessCorePiece = r.child_state.occupant(reply.target)
		escaped_with_tempo = target != null and target.color == player.controlled_color and (
			target.is_king() or (target.piece_id != r.pressure_source and target.type_id in [&"queen",&"rook"]))
	var result := await super._evaluate_record_reply(r, reply)
	active_reply = {}
	probing = {}
	if escaped_with_tempo and result.get("complete", false) and result.valid and result.get("score", -INF) < _fallback_reference_score:
		r["pressure_veto"] = true
		if is_same(r, focus): stopped = true
	if handoff and r.get("sample_pressure", false) and result.valid and result.get("complete", false) and result.has("score"):
		# A completed individual reply is evidence against spending slots. It
		# is NOT an exact score for an unfinished root, or proof of a lost game.
		if result.has("defeated_by") or result.score < _fallback_reference_score or r.get("pressure_veto",false):
			if not r.has("pressure_negative"):
				r["pressure_negative"] = _reply_cache_key(reply)
				_log_event("counterplay", r, {"reply":r.pressure_negative, "score":result.score})
	return result

func _evaluate_core_state(state: ChessCoreState, ceiling: ReplyCeiling = null, exchange_line: CollateralRescue.ExchangeLine = null) -> float:
	var score := await super._evaluate_core_state(state, ceiling, exchange_line)
	if active_reply.is_empty() or not _last_evaluation_complete or _dupre_budget_exhausted() or not _search_is_current(): return score
	probes += 1
	if handoff: probing["pressure_sampled"] = true
	var own: String = player.controlled_color
	var major_id: String = probing.pressure_major
	var source_id: String = probing.pressure_source
	var king := state.piece_by_id(king_id)
	var victim := state.piece_by_id(major_id)
	if state.battle_over or state.current_turn != own or king == null or king.current_hp < initial_hp or victim == null: return score
	# Use an actual legal continuation including path; geometry only nominates.
	# One answer per sampled reply; failure to find one is not a refutation.
	var actions := ClassicChessCore.legal_actions(state, own)
	last_profile.core_legal_generation_count += 1
	last_profile.legal_action_generation_count += 1
	await _cooperate()
	for a in actions:
		if a.kind != ChessCoreAction.Kind.MOVE or a.target != victim.coordinate: continue
		if state.piece_by_id(source_id) != null and a.piece_id != source_id: continue
		if _dupre_budget_exhausted() or not _search_is_current(): return score
		var result := ClassicCoreBackend.resolve(state, ClassicCoreBackend.describe(a))
		last_profile.core_resolution_count += 1
		if result.status != ChessCoreStepResult.Status.COMPLETED: return score
		var after := result.state
		var survivor := after.piece_by_id(king_id)
		var gain := _exchange_balance(after.pieces, own) - initial_balance
		if after.piece_by_id(major_id) == null and survivor != null and survivor.current_hp >= initial_hp and gain > 0 and (
			(after.battle_over and after.battle_result == own) or (not after.battle_over and ClassicCoreBackend.king_attackers(after, own).is_empty())):
			var line := {"reply":_reply_cache_key(active_reply),"answer":a.key(),"net_gain":gain}
			if handoff:
				probing["pressure_witness"] = line
				_log_event("witness", probing, line)
			else:
				witness = line
				focus = probing
		break
	if (not probing.has("pressure_witness") if handoff else witness.is_empty()) and state.piece_by_id(source_id) == null:
		probing["pressure_veto"] = true
	return score

func _log_event(kind: String, r: Dictionary, details := {}) -> void:
	var event := {"event":kind, "root":ActionCodec.describe(r.action),
		"covered":_covered_reply_count(r), "probes":probes, "bonus":bonus_replies}
	event.merge(details)
	handoff_log.append(event)

func _can_focus(r: Dictionary) -> bool:
	return r.has("pressure_witness") and not r.has("pressure_negative") and not r.get("pressure_veto",false) and r.screen_status == ScreenStatus.READY and r.known_loss <= 0 and not r.known_terminal_loss

func _pick_focus() -> void:
	if not focus.is_empty():
		if _can_focus(focus): return
		_log_event("release", focus, {"phase":focus.phase, "reply":focus.get("pressure_negative","")})
		focus = {}
		witness = {}
	for r in roots:
		if _can_focus(r):
			focus = r
			witness = r.pressure_witness
			_log_event("focus", r)
			break

func _advance_candidate_reply(r: Dictionary, forcing_only: bool, alpha: float) -> bool:
	var advanced := await super._advance_candidate_reply(r, forcing_only, alpha)
	if nominated.is_empty(): return advanced
	if advanced and not is_same(r, focus):
		credit += 1
		if handoff: total_earned += 1
	if not is_same(r, roots.back()): return advanced
	# At most half the reply slots. First pay a complete round to other roots.
	var allowance := credit
	credit = 0
	for i in range(allowance):
		if _dupre_budget_exhausted() or not _search_is_current(): break
		if handoff: _pick_focus()
		if focus.is_empty() or witness.is_empty() or (stopped and not handoff) or focus.screen_status != ScreenStatus.READY or focus.known_loss > 0: break
		var forcing: bool = focus.forcing_replies_evaluated < focus.forcing_replies_total
		if not await super._advance_candidate_reply(focus, forcing, alpha): break
		if handoff:
			# This is evidence that the focus actually received extra work,
			# before any possible transfer. Never clear this flag on release.
			if not focus.get("received_extra_screen", false): _log_event("first_bonus", focus)
		focus.received_extra_screen = true # Existing caution: a partial focus doesn't become CLEAR from extra slots.
		bonus_replies += 1
		advanced = true
	return advanced
