extends LeMayAiBrain
class_name DupreAiBrain

const DuprePolicy = preload("res://scripts/ai/dupre_move_policy.gd")
const SlimeSplitPolicy = preload("res://scripts/ai/slime_split_policy.gd")
const TacticalMap = preload("res://scripts/ai/dupre_tactical_map.gd")
const OpeningBook = preload("res://scripts/ai/dupre_opening_book.gd")
const OpeningSession = preload("res://scripts/ai/dupre_opening_session.gd")
const QuiescencePolicy = preload("res://scripts/ai/dupre_quiescence_policy.gd")
const ClassicCoreBackend = preload("res://scripts/ai/dupre_classic_core_backend.gd")
const PositionHistory = preload("res://scripts/ai/dupre_position_history.gd")
const CheckedDefense = preload("res://scripts/ai/dupre_checked_defense.gd")
const CollateralRescue = preload("res://scripts/ai/dupre_collateral_rescue.gd")
const DEFAULT_CANDIDATE_LIMIT := 6
const DEFAULT_DUPRE_BUDGET_MSEC := 7000
const DEFAULT_MAX_BOOK_MOVES := 7
const TACTICAL_SAFETY_MARGIN := 5.0
const FORCING_ABILITY_CAP := 3
const DIRECT_KING_ATTACK_CAP := 3
const MAX_OBLIGATION_RESPONSES := 4
const KING_SAFETY_CANDIDATE_CAP := 6
const WRAITH_STRATEGIC_CANDIDATE_CAP := 3
const SEVERE_MATERIAL_LOSS := 3.0

enum ScreenStatus { READY, EXACT, INCOMPLETE, INVALID, PRUNED, REFUTED, WON }
enum ExecutionStatus { COMPLETED, INCOMPLETE, INVALID }
enum QuiescenceMode { CURRENT, DISABLED, IMMEDIATE_ONLY, TACTICAL }
enum CompletionSchedule { BREADTH_FIRST, ESTABLISH_INCUMBENT, HALF_REMAINING }
enum SimulationBackend { AUTO, MODEL, CLASSIC_CORE }
enum FallbackRisk { CLEAR, UNCERTAIN, SEVERE, TERMINAL }

# Per-call, not brain state: only a settled sibling from this root supplies a ceiling.
class ReplyCeiling:
	var threshold: float
	var omitted := 0
	var stand_pat := false

	func _init(worst_exact: float) -> void:
		threshold = worst_exact

var candidate_limit := DEFAULT_CANDIDATE_LIMIT
var max_book_moves := DEFAULT_MAX_BOOK_MOVES
var quiescence_enabled := true
var quiescence_mode := QuiescenceMode.TACTICAL
var reduced_quiescence_evaluation := false
## Development A/B only. Independent of root scheduling; no sandbox or saved-game default enables it.
var quiescence_bounds_enabled := false
## Development A/B switch. Only the ordinary pure-core fallback can use this evidence.
var collateral_rescue_enabled := true
var pair_collateral_screen := true # Developer comparisons may restore ordinary breadth order.
## Zero is the synchronous reference for development comparisons.
var reply_classification_batch_size := 4
## Development reference switch; only affects Necromancer reply ordering.
var reuse_summon_reply_facts := true
## Development A/B switch. One read-only attack view per synchronous king-threat scan.
var reuse_king_threat_view := true
var completion_schedule := CompletionSchedule.BREADTH_FIRST
var simulation_backend := SimulationBackend.AUTO
## Development instrumentation only; disabled in gameplay to avoid hot-loop timers.
var core_detailed_profiling_enabled := false
var leaf_profile: ClassicCoreBackend.LeafProfile
var attack_query_probe := ClassicCoreBackend.AttackProbe.new(ClassicCoreBackend.AttackProbe.Mode.MASK)
var compact_leaf_actions := false # Experimental until whole-turn and frame gates pass.
var policy_detailed_profiling_enabled := false
var policy_slice_usec := DEFAULT_COMPUTE_SLICE_USEC
## Internal experiment/rollback switch. Game configurations leave this enabled.
var endgame_policy_enabled := true
var endgame_technique_enabled := true
var previous_own_actions: Dictionary = {}
var position_history = PositionHistory.new()
var opening_session = OpeningSession.new()
var _pending_book_action: Dictionary = {}
var _tactical_map: DupreTacticalMap
var _last_evaluation_complete := true
var _core_reply_clock_stop := false
var _evaluation_context_forcing := false
# The single active simulation and all of its extensions share one root's log.
var _assumptions: ClassicCoreBackend.Assumptions
var _active_simulation_backend := SimulationBackend.MODEL
var _core_root_state: ChessCoreState
var _core_metrics: ChessCorePerformanceMetrics
var _fallback_reference_score := 0.0


func _init(p_player) -> void:
	super(p_player)
	think_budget_msec = DEFAULT_DUPRE_BUDGET_MSEC


static func unsupported_king_ids(model: ChessBoardModel) -> Array[StringName]:
	var result: Array[StringName] = []
	for color in ["white", "black"]:
		var king := model.get_king(color)
		if king == null:
			continue
		var type_id := king.get_position_type_id()
		if not KingAiRegistry.supports_dupre(type_id) and type_id not in result:
			result.append(type_id)
	return result


func choose_plan(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
	_core_metrics = null
	_begin_profile(actions.size())
	_begin_book_profile()
	last_profile["king_support"] = _king_support_profile(player.model)
	_pending_book_action.clear()
	if actions.is_empty() or not unsupported_king_ids(player.model).is_empty():
		_finish_profile()
		return null
	_root_revision = player.model.position_revision
	if not player.model.fool_captures.is_empty():
		return await _choose_fool_match(actions)
	if player.decision_trace.is_valid(): player.decision_trace.call(&"tactical_map")
	_ensure_tactical_map()
	_populate_tactical_profile()
	if player.decision_trace.is_valid(): player.decision_trace.call(&"opening")
	_ensure_opening_session()
	var book_metrics := OpeningBook.load_metrics()
	last_profile["opening_book_load_usec"] = book_metrics.load_usec
	last_profile["opening_book_data_bytes"] = book_metrics.data_bytes
	last_profile["opening_book_family_count"] = book_metrics.family_count
	if player.decision_trace.is_valid(): player.decision_trace.call(&"policy_init")
	var policy := DuprePolicy.new(player, previous_own_actions, _tactical_map, endgame_policy_enabled, endgame_technique_enabled, policy_detailed_profiling_enabled)
	var book_plan = _try_opening_book(actions, policy)
	if book_plan != null:
		return book_plan
	var phase_started := Time.get_ticks_usec()
	if player.decision_trace.is_valid(): player.decision_trace.call(&"ranking")
	var ranked := await _rank_actions(actions, policy)
	last_profile.policy_ranking_usec += Time.get_ticks_usec() - phase_started
	if ranked.is_empty():
		_populate_policy_profile(policy)
		_finish_profile()
		return null
	phase_started = Time.get_ticks_usec()
	if player.decision_trace.is_valid(): player.decision_trace.call(&"selection")
	var candidates := await _select_candidates(ranked, policy)
	last_profile.candidate_selection_usec += Time.get_ticks_usec() - phase_started
	if not _search_is_current(): return null
	_populate_policy_profile(policy)
	last_profile["policy_candidate_count"] = candidates.size()
	last_profile["unverified_selection"] = false
	if player.decision_trace.is_valid(): player.decision_trace.call(&"root_setup")
	var root_position := _search_position()
	_configure_simulation_backend(root_position)
	_fallback_reference_score = _fallback_reference_value(player.model, player.controlled_color)
	var records: Array[Dictionary] = []
	for entry in candidates:
		records.append(_new_candidate_record(entry))
	_watch_major_exchanges(root_position, records)
	_watch_checked_defenses(root_position, records)
	if collateral_rescue_enabled and _core_root_state != null:
		CollateralRescue.arm(_core_root_state, records, player.model.get_king(player.controlled_color), _exchange_balance, int(SEVERE_MATERIAL_LOSS))
	# Preparation is deliberately breadth-first: every selected action gets a
	# fallback record before any one candidate is allowed to spend the budget on
	# opponent-reply evaluation.
	if player.decision_trace.is_valid(): player.decision_trace.call(&"root_preparation")
	for record in records:
		if _budget_exhausted(): break
		var screen_started := Time.get_ticks_usec()
		await _prepare_candidate(root_position, record)
		if not _search_is_current(): return null
		last_profile.screening_usec += Time.get_ticks_usec() - screen_started
		if record.terminal and record.score >= 1000000.0 and record.assumptions.samples.is_empty():
			last_profile.terminal_win_early_stop = true
			break
		await _cooperate()
	# First screen one forcing reply per candidate per round.
	if player.decision_trace.is_valid(): player.decision_trace.call(&"reply_search")
	var focus := _countercapture_focus(records)
	var screen_order := records
	var winning_continuation := false
	while not _budget_exhausted():
		if not _search_is_current(): return null
		var advanced := false
		var other_replies := 0
		for record in screen_order:
			if _budget_exhausted(): break
			var screen_started := Time.get_ticks_usec()
			if await _advance_candidate_reply(record, true, -INF):
				advanced = true
				if record.screen_status == ScreenStatus.WON: winning_continuation = true
				if not focus.is_empty() and not is_same(record, focus): other_replies += 1
			last_profile.screening_usec += Time.get_ticks_usec() - screen_started
		if not advanced: break
		last_profile.breadth_screen_rounds += 1
		# Finish the round to allow equally immediate setups, then return
		# the witnessed win without spending the clock on quiet alternatives.
		if winning_continuation: break
		if pair_collateral_screen and last_profile.breadth_screen_rounds == 1:
			screen_order = CollateralRescue.next_round_order(records)
		# Earn at most one extra reply per OTHER root just visited. No focus
		# work can precede the first full round or displace all other defenses.
		for _slot in range(other_replies):
			if not _search_is_current(): return null
			if (_budget_exhausted() or focus.screen_status != ScreenStatus.READY
					or focus.fallback_risk >= FallbackRisk.SEVERE or focus.known_loss > 0.0): break
			var forcing: bool = focus.forcing_replies_evaluated < focus.forcing_replies_total
			var started := Time.get_ticks_usec()
			var progress := await _advance_candidate_reply(focus, forcing, -INF)
			if forcing: last_profile.screening_usec += Time.get_ticks_usec() - started
			else: last_profile.exhaustive_verification_usec += Time.get_ticks_usec() - started
			if not progress: break
			if forcing: focus["received_extra_screen"] = true
			last_profile.countercapture_extra_replies += 1
	_finalize_forcing_coverage(records)
	# Experimentally establish one exact candidate after every root has received
	# equal forcing-reply coverage. Default behavior remains breadth-first.
	var half_window := completion_schedule == CompletionSchedule.HALF_REMAINING and think_budget_msec > 0
	if not winning_continuation and (completion_schedule == CompletionSchedule.ESTABLISH_INCUMBENT or half_window) and not _budget_exhausted():
		# Offline comparison: same incumbent, half of the remaining wall time.
		# A soft boundary BETWEEN replies; never interrupt a reply at this boundary.
		var now := Time.get_ticks_usec()
		var focus_until := now + floori((_search_started_usec + think_budget_msec * 1000 - now) * 0.5)
		var incumbent_candidates: Array = records.filter(func(record: Dictionary): return record.screen_status == ScreenStatus.READY)
		incumbent_candidates.sort_custom(func(a: Dictionary, b: Dictionary):
			if not is_equal_approx(float(a.policy), float(b.policy)): return float(a.policy) > float(b.policy)
			return int(a.replies.size() - _covered_reply_count(a)) < int(b.replies.size() - _covered_reply_count(b))
		)
		if not incumbent_candidates.is_empty():
			var incumbent: Dictionary = incumbent_candidates[0]
			while incumbent.screen_status == ScreenStatus.READY and not _budget_exhausted():
				if half_window and Time.get_ticks_usec() >= focus_until: break
				if not _search_is_current(): return null
				var verification_started := Time.get_ticks_usec()
				var advanced_incumbent := await _advance_candidate_reply(incumbent, false, -INF)
				last_profile.exhaustive_verification_usec += Time.get_ticks_usec() - verification_started
				if not advanced_incumbent: break
			last_profile.incumbent_completion_attempted = true
			last_profile.incumbent_completion_succeeded = incumbent.screen_status == ScreenStatus.EXACT
			winning_continuation = incumbent.screen_status == ScreenStatus.WON
	# Then complete remaining replies with the same round-robin fairness.
	while not winning_continuation and not _budget_exhausted():
		if not _search_is_current(): return null
		var advanced := false
		var completed_scores: Array[float] = []
		for candidate in records:
			if candidate.screen_status == ScreenStatus.EXACT and candidate.assumptions.samples.is_empty():
				completed_scores.append(float(candidate.score))
		var alpha: float = float(completed_scores.max()) - TACTICAL_SAFETY_MARGIN if not completed_scores.is_empty() else -INF
		for record in records:
			if _budget_exhausted(): break
			var verification_started := Time.get_ticks_usec()
			if await _advance_candidate_reply(record, false, alpha):
				advanced = true
				if record.screen_status == ScreenStatus.WON: winning_continuation = true
			last_profile.exhaustive_verification_usec += Time.get_ticks_usec() - verification_started
		if not advanced: break
		last_profile.breadth_completion_rounds += 1

	return _finish_candidate_search(records, ranked)


func _finish_candidate_search(records: Array[Dictionary], ranked: Array[Dictionary], fool := false) -> ChessAiPlan:
	if not _search_is_current(): return null
	var exact: Array[Dictionary] = []
	var wins: Array[Dictionary] = []
	var best_tactical := -INF
	for record in records:
		if record.retained_turn: last_profile.retained_turn_candidates += 1
		match int(record.screen_status):
			ScreenStatus.EXACT:
				exact.append(record)
				last_profile.exact_root_candidates += 1
				best_tactical = maxf(best_tactical, float(record.score))
			ScreenStatus.WON:
				wins.append(record)
				last_profile.winning_continuation_candidates += 1
				last_profile.winning_outstanding_replies += record.replies.size() - _covered_reply_count(record)
			ScreenStatus.INVALID: last_profile.invalid_root_candidates += 1
			ScreenStatus.REFUTED:
				last_profile.refuted_root_candidates += 1
				last_profile.refuted_outstanding_replies += record.replies.size() - _covered_reply_count(record)
			ScreenStatus.PRUNED: pass
			_: last_profile.incomplete_root_candidates += 1

	var selected_action: ChessPrimaryAction
	var selected_score := 0.0
	# One settled winning choice proves the maximum even if other choices
	# were never tried. Prefer a win already settled by the root itself.
	if not wins.is_empty() and not exact.any(func(r: Dictionary): return r.terminal and r.score >= 1000000.0 and r.assumptions.samples.is_empty()):
		wins.sort_custom(func(a: Dictionary, b: Dictionary): return a.adjusted_policy > b.adjusted_policy)
		var win := wins[0]
		selected_action = win.action
		selected_score = win.score
		last_profile.selected_candidate_reason = win.candidate_reason
		last_profile.selected_policy_reactions = win.policy_reactions
		last_profile.selected_status = &"winning_continuation"
	elif exact.is_empty():
		var fallback_started := Time.get_ticks_usec()
		var fallback_record := _fool_fallback(records) if fool else _choose_fallback(records, ranked)
		last_profile.fallback_classification_usec += Time.get_ticks_usec() - fallback_started
		if fool and fallback_record.is_empty():
			# Every legal route failed simulation. There is no outside shortlist.
			_finish_profile()
			return null
		var first := records[0] if not records.is_empty() else ranked[0]
		selected_action = fallback_record.get("action", first.action)
		selected_score = float(fallback_record.get("policy", first.policy))
		last_profile.fallback_used = true
		last_profile.unverified_selection = true
		if fool:
			last_profile.selected_status = &"fool_fallback"
		else:
			last_profile.selected_status = &"screened_strategic_fallback" if _is_screened_strategic_fallback(fallback_record) else &"breadth_fallback"
		if fallback_record.get("screen_status") == ScreenStatus.REFUTED:
			last_profile.selected_status = &"refuted_fallback"
			selected_score = fallback_record.score
		elif fallback_record.get("phase") == &"outside_shortlist":
			last_profile.selected_status = &"unsearched_fallback"
			last_profile.selected_fallback_risk = FallbackRisk.UNCERTAIN
		last_profile.timeout_fallback_source = fallback_record.get("phase", &"not_prepared") if not fallback_record.is_empty() else &"ranked"
		last_profile.selected_candidate_reason = fallback_record.get("candidate_reason", first.get("candidate_reason", &"policy"))
	else:
		# Fool's material and capture scale is different. Only break exact ties.
		var margin := 0.0 if fool else TACTICAL_SAFETY_MARGIN
		var safe: Array[Dictionary] = exact.filter(func(candidate: Dictionary): return float(candidate.score) >= best_tactical - margin)
		safe.sort_custom(func(a: Dictionary, b: Dictionary):
			if best_tactical >= 1000000.0 and a.assumptions.samples.is_empty() != b.assumptions.samples.is_empty():
				return a.assumptions.samples.is_empty()
			return float(a.adjusted_policy) > float(b.adjusted_policy))
		# Ordinary development can earn a high policy score merely by aiming
		# at the king. Do not use the safety margin to discard a productive
		# summon that actually had the best fully examined worst reply.
		if not fool and player.model.get_king(player.controlled_color) is NecromancerKing and safe[0].candidate_reason == &"policy" and _is_quiet_root_action(safe[0].action):
			for index in range(1, safe.size()):
				var summon := safe[index]
				if summon.candidate_reason == &"bone_strategy" and is_equal_approx(summon.score, best_tactical) and float(summon.score) > float(safe[0].score) and summon.known_loss == 0.0:
					safe.push_front(safe.pop_at(index))
					break
		selected_action = safe[0].action
		selected_score = safe[0].score
		last_profile.selected_policy_reactions = int(safe[0].get("policy_reactions", 0))
		last_profile.selected_status = &"verified"
		last_profile.selected_candidate_reason = safe[0].get("candidate_reason", &"policy")
		last_profile.selected_repetition_count = int(safe[0].get("repetition_count", 0))
		last_profile.selected_repetition_penalty = float(safe[0].get("repetition_penalty", 0.0))
	last_profile.selected_survivable_king_counterattack = last_profile.selected_candidate_reason == &"king_counterattack" or (
		last_profile.selected_candidate_reason == &"ability_counterattack" and not last_profile.unverified_selection)
	last_profile.selected_archer_context = _archer_action_context(selected_action)
	for record in records:
		if record.action != selected_action:
			continue
		var evidence: ClassicCoreBackend.Assumptions = record.assumptions
		if evidence.conditional():
			last_profile["selected_assumptions"] = evidence.summary()
			if not last_profile.unverified_selection:
				last_profile.conditional_verification = true
				if not evidence.samples.is_empty() and last_profile.selected_status != &"winning_continuation":
					last_profile.selected_status = &"sampled"
				elif last_profile.selected_status == &"verified":
					last_profile.selected_status = &"verified_policy_reactions" if last_profile.selected_policy_reactions > 0 else &"verified_conditional"
		var selected_assessment: Dictionary = record.get("ability_assessment", {})
		last_profile.selected_ability_effects = selected_assessment.get("effects", [])
		last_profile.selected_ability_requires_verification = selected_assessment.get("requires_verification", false)
		last_profile.selected_fallback_risk = int(record.get("fallback_risk", FallbackRisk.UNCERTAIN))
		last_profile.selected_forcing_coverage_complete = bool(record.get("forcing_coverage_complete", false))
		last_profile.selected_known_loss = float(record.get("known_loss", 0.0))
		last_profile.selected_next_actor = record.next_actor
		last_profile.selected_repetition_count = int(record.get("repetition_count", 0))
		last_profile.selected_repetition_penalty = float(record.get("repetition_penalty", 0.0))
		break

	var plan := ChessAiPlan.new(selected_action)
	plan.brain_id = &"dupre"
	plan.score = selected_score
	plan.analyzed_leaf_count = last_profile.evaluated_reply_count
	_finish_profile()
	plan.search_profile = get_last_profile()
	var diagnostics: Array[Dictionary] = []
	if last_profile.selected_status == &"unsearched_fallback":
		diagnostics.append({"action": ActionCodec.describe(selected_action), "policy_score": selected_score,
			"status": "outside_shortlist", "reason": "policy", "selected": true, "replies_evaluated": 0,
			"exact_reply_scores": 0, "bounded_replies": 0})
	for record in records:
		if diagnostics.size() >= 12: break
		diagnostics.append({
			"action": ActionCodec.describe(record.action),
			"policy_score": record.policy,
			"search_score": record.score,
			"status": String(record.get("phase", &"not_prepared")),
			"reason": String(record.get("candidate_reason", &"policy")),
			"replies_evaluated": _covered_reply_count(record),
			"replies_available": record.replies.size(),
			"selected": record.action == selected_action,
			"ability_effects": record.get("ability_assessment", {}).get("effects", []),
			"ability_requires_verification": record.get("ability_assessment", {}).get("requires_verification", false),
			"fallback_risk": int(record.get("fallback_risk", FallbackRisk.UNCERTAIN)),
			"forcing_replies_evaluated": int(record.get("forcing_replies_evaluated", 0)),
			"forcing_replies_total": int(record.get("forcing_replies_total", 0)),
			"forcing_coverage_complete": bool(record.get("forcing_coverage_complete", false)),
			"known_loss": float(record.get("known_loss", 0.0)),
			"repetition_count": int(record.get("repetition_count", 0)),
			"repetition_penalty": float(record.get("repetition_penalty", 0.0)),
		})
		_add_witness_diagnostics(diagnostics.back(), record)
	if not diagnostics.any(func(candidate: Dictionary): return bool(candidate.get("selected", false))):
		for record in records:
			if record.action != selected_action: continue
			if diagnostics.size() >= 12: diagnostics.pop_back()
			diagnostics.append({
				"action": ActionCodec.describe(record.action), "policy_score": record.policy,
				"search_score": record.score, "status": String(record.get("phase", &"not_prepared")),
				"reason": String(record.get("candidate_reason", &"policy")),
				"replies_evaluated": _covered_reply_count(record), "replies_available": record.replies.size(), "selected": true,
				"ability_effects": record.get("ability_assessment", {}).get("effects", []),
				"ability_requires_verification": record.get("ability_assessment", {}).get("requires_verification", false),
			})
			_add_witness_diagnostics(diagnostics.back(), record)
			break
	if diagnostics.is_empty():
		for entry in ranked.slice(0, mini(12, ranked.size())):
			diagnostics.append({"action": ActionCodec.describe(entry.action), "policy_score": entry.policy, "status": "not_searched", "reason": "policy", "ability_effects": entry.get("ability_assessment", {}).get("effects", [])})
	plan.candidates = diagnostics
	return plan


func _new_candidate_record(entry: Dictionary) -> Dictionary:
	return {
		"action": entry.action,
		"policy": entry.policy,
		"adjusted_policy": entry.policy,
		"candidate_reason": entry.get("candidate_reason", &"policy"),
		"direct_defense": entry.get("direct_defense", Vector2i.MAX),
		"countercapture": entry.get("countercapture", {}),
		"candidate_index": entry.get("index", 0),
		"ability_assessment": entry.get("ability_assessment", {}),
		"screen_status": ScreenStatus.INCOMPLETE,
		"phase": &"not_prepared",
		"screen_bound": INF,
		"next_actor": "",
		"retained_turn": false,
		"score": 0.0,
		"replies": [],
		"reply_scores": {},
		"reply_lower_bounds": {},
		"policy_reactions": 0,
		"assumptions": ClassicCoreBackend.Assumptions.new(),
		"sampled_root": false,
		"terminal": false,
		"forcing_cursor": 0,
		"completion_cursor": 0,
		"forcing_replies_total": 0,
		"forcing_replies_evaluated": 0,
		"forcing_coverage_complete": false,
		"known_worst_reply": INF,
		"known_loss": 0.0,
		"known_terminal_loss": false,
		"fallback_risk": FallbackRisk.UNCERTAIN,
		"repetition_count": 0,
		"repetition_penalty": 0.0,
	}


static func _covered_reply_count(record: Dictionary) -> int:
	return record.reply_scores.size() + record.reply_lower_bounds.size()


static func _add_witness_diagnostics(diagnostic: Dictionary, record: Dictionary) -> void:
	if record.assumptions.conditional():
		diagnostic["assumptions"] = record.assumptions.summary()
	# replies_evaluated retains its original meaning: settled slots covered.
	diagnostic["exact_reply_scores"] = record.reply_scores.size()
	diagnostic["bounded_replies"] = record.reply_lower_bounds.size()
	diagnostic["next_actor"] = record.next_actor
	if record.has("winning_continuation"):
		diagnostic["winning_continuation"] = record.winning_continuation
	elif record.screen_status in [ScreenStatus.READY, ScreenStatus.INCOMPLETE, ScreenStatus.PRUNED] and is_finite(record.screen_bound):
		diagnostic["lower_bound" if record.retained_turn else "upper_bound"] = record.screen_bound
	if not record.get("countercapture", {}).is_empty():
		diagnostic["countercapture_checker"] = record.countercapture.checker
		diagnostic["countercapture_confirmed"] = record.get("countercapture_confirmed", false)
		diagnostic["fallback_priority_reason"] = record.countercapture.fallback_reason
	if record.has("refutation"):
		diagnostic["refutation"] = record.refutation
	if record.has("checked_defense"):
		var defense: CheckedDefense = record.checked_defense
		if not defense.witness.is_empty(): diagnostic["checker_took_major"] = defense.witness
		if record.has("avoided_checker_capture"): diagnostic["avoided_checker_capture"] = record.avoided_checker_capture
	if record.has("exchange_witness"):
		diagnostic["major_exchange"] = record.exchange_witness
	if record.has("avoided_collateral"):
		diagnostic["avoided_collateral"] = record.avoided_collateral
	if record.get("rescue_clock_stop", false):
		diagnostic["rescue_clock_stop"] = true
	if record.get("exchange_rescue_preferred", false):
		diagnostic["exchange_rescue_preferred"] = true
		if record.has("avoided_exchange"):
			diagnostic["avoided_exchange"] = record.avoided_exchange


## An automatic shot or forced pass can consume the opponent's entire turn.
## Only an opponent can supply evidence for the defensive reply heuristics.
func _set_reply_actor(record: Dictionary, actor: String) -> void:
	record["sampled_root"] = not record.assumptions.samples.is_empty()
	record.next_actor = actor
	record.retained_turn = actor == player.controlled_color
	if record.retained_turn:
		record.screen_bound = -INF
		record.erase("collateral")
		record.erase("checked_defense")
		record.erase("exchange_id")


func _prepare_candidate(root_position: ChessPosition, record: Dictionary) -> void:
	_assumptions = record.assumptions
	if _active_simulation_backend == SimulationBackend.CLASSIC_CORE:
		await _prepare_core_candidate(record)
		return
	var simulation := await _make_model(root_position)
	if simulation == null:
		record.screen_status = ScreenStatus.INVALID
		record.phase = &"invalid"
		return
	var execution := await _execute_dupre_descriptor(simulation, _describe_action(record.action))
	record.policy_reactions = int(execution.policy_reactions)
	await _cooperate()
	if execution.status != ExecutionStatus.COMPLETED:
		record.screen_status = ScreenStatus.INCOMPLETE if execution.status == ExecutionStatus.INCOMPLETE else ScreenStatus.INVALID
		record.phase = &"incomplete" if execution.status == ExecutionStatus.INCOMPLETE else &"invalid"
		_free_model(simulation)
		return
	last_profile.prepared_root_candidates += 1
	if simulation.battle_over:
		_finish_terminal_root(record, simulation.battle_result, _evaluate_terminal(simulation))
		_free_model(simulation)
		return
	_set_reply_actor(record, simulation.current_turn)
	var legal_started := Time.get_ticks_usec()
	var reply_actions := simulation.get_legal_primary_actions(simulation.current_turn)
	_record_legal_generation(legal_started)
	var replies := _ordered_screen_replies(simulation, reply_actions)
	last_profile.total_available_replies += replies.size()
	if replies.is_empty():
		var score := await _evaluate_model(simulation, {simulation.current_turn: reply_actions})
		_finish_no_reply_evaluation(record, score)
		_free_model(simulation)
		return
	var capture_started := Time.get_ticks_usec()
	record["child_position"] = simulation.capture_position()
	_confirm_countercapture(record, record.child_position)
	_confirm_exchange_hit(record, record.child_position)
	if record.has("checked_defense"): record.checked_defense.observe_child(record.child_position.pieces)
	_apply_repetition_evidence(record, record.child_position)
	_record_phase(&"position_capture_usec", capture_started)
	_free_model(simulation)
	record.replies = replies
	record.forcing_replies_total = replies.filter(func(reply: Dictionary): return bool(reply.forcing)).size()
	record.screen_status = ScreenStatus.READY
	record.phase = &"prepared"


func _prepare_core_candidate(record: Dictionary) -> void:
	_assumptions = record.assumptions
	if _core_root_state == null:
		record.screen_status = ScreenStatus.INVALID
		record.phase = &"invalid"
		last_profile.core_runtime_failure_count += 1
		return
	var execution_started := Time.get_ticks_usec()
	if player.decision_trace.is_valid(): player.decision_trace.call(&"root_resolve")
	var result := ClassicCoreBackend.resolve(_core_root_state, _describe_action(record.action), null, _assumptions)
	_record_phase(&"core_resolution_usec", execution_started)
	last_profile.core_resolution_count += 1
	await _cooperate()
	if not _search_is_current(): return
	if result.status != ChessCoreStepResult.Status.COMPLETED:
		record.screen_status = ScreenStatus.INVALID
		record.phase = &"invalid"
		last_profile.core_runtime_failure_count += 1
		return
	record.policy_reactions = result.resolved_reaction_colors.size()
	_record_core_policy_reactions(result)
	if result.state.battle_over:
		last_profile.prepared_root_candidates += 1
		_finish_terminal_root(record, result.state.battle_result, ClassicCoreBackend.terminal_score(result.state, player.controlled_color))
		return
	_set_reply_actor(record, result.state.current_turn)
	if not result.state.fool_captures.is_empty():
		_prepare_fool_replies(record, result.state)
		return
	if _budget_exhausted():
		record.phase = &"preparation_interrupted"
		return
	var legal_started := Time.get_ticks_usec()
	var waited_before := int(last_profile.cooperative_wait_usec)
	var replies: Array[Dictionary] = []
	var complete := true
	if reply_classification_batch_size <= 0:
		replies = ClassicCoreBackend.ordered_replies(result.state, player.decision_trace, reuse_summon_reply_facts)
	else:
		complete = await _build_root_replies(result.state, replies)
	# Count actual generation once, not process-frame waits as compute.
	_record_core_legal_generation(legal_started + int(last_profile.cooperative_wait_usec) - waited_before)
	if not complete:
		record.phase = &"preparation_interrupted"
		return # Local buffer discarded. Empty is NOT evidence of no legal replies.
	last_profile.prepared_root_candidates += 1
	if player.decision_trace.is_valid(): player.decision_trace.call(&"root_evidence")
	last_profile.total_available_replies += replies.size()
	for reply in replies:
		if bool(reply.forcing): last_profile.forcing_reply_count += 1
		else: last_profile.quiet_reply_count += 1
	if replies.is_empty():
		var score := await _evaluate_core_state(result.state)
		_finish_no_reply_evaluation(record, score)
		return
	record["child_state"] = result.state
	for evidence: CollateralRescue in record.get("collateral", []):
		evidence.prepare(result.state, replies, record.action.target)
	var child_position := ClassicChessCore.export_position(result.state)
	_confirm_countercapture(record, child_position)
	_confirm_exchange_hit(record, child_position)
	if record.has("checked_defense"): record.checked_defense.observe_child(child_position.pieces)
	_apply_repetition_evidence(record, child_position)
	record.replies = replies
	record.forcing_replies_total = replies.filter(func(reply: Dictionary): return bool(reply.forcing)).size()
	record.screen_status = ScreenStatus.READY
	record.phase = &"prepared"


func _build_root_replies(state: ChessCoreState, replies: Array[Dictionary]) -> bool:
	var trace: Callable = player.decision_trace
	if trace.is_valid(): trace.call(&"root_reply_generation")
	var actions := ClassicCoreBackend.reply_actions(state)
	var batch_size := maxi(1, reply_classification_batch_size)
	var summon_facts := ClassicCoreBackend.SummonReplyFacts.new(state) if reuse_summon_reply_facts else null
	if trace.is_valid(): trace.call(&"root_reply_classification")
	for begin in range(0, actions.size(), batch_size):
		await _cooperate() # Uses the existing compute clock; not a frame per batch.
		if not _search_is_current() or _budget_exhausted(): return false
		ClassicCoreBackend.append_reply_batch(state, actions, begin, mini(begin + batch_size, actions.size()), replies, summon_facts)
	await _cooperate()
	if not _search_is_current() or _budget_exhausted(): return false
	if trace.is_valid(): trace.call(&"root_reply_sort")
	ClassicCoreBackend.sort_replies(replies)
	return true


func _confirm_countercapture(record: Dictionary, child: ChessPosition) -> void:
	var claim: Dictionary = record.countercapture
	if claim.is_empty() or child.current_turn == player.controlled_color: return
	var landed := false
	for p in child.pieces:
		if p.piece_id == claim.checker: return
		if p.piece_id == claim.caster:
			landed = p.coordinate == claim.landing and p.current_hp >= int(claim.hp) and not p.stunned
	record.countercapture_confirmed = landed


func _countercapture_focus(records: Array[Dictionary]) -> Dictionary:
	var best := {}
	for r in records:
		if not r.get("countercapture_confirmed", false) or r.screen_status != ScreenStatus.READY: continue
		if r.countercapture.value < 5.0: continue # Only checking rooks/queens merit extra slots.
		if best.is_empty() or r.countercapture.value > best.countercapture.value: best = r
	return best


func _finish_terminal_root(record: Dictionary, winner: String, score: float) -> void:
	record.terminal = true
	if winner in ["white", "black"] and winner != player.controlled_color and record.assumptions.samples.is_empty():
		_mark_refuted(record, score, {"source": "root", "winner": winner})
	else:
		_mark_candidate_exact(record, score)


func _mark_refuted(record: Dictionary, score: float, witness: Dictionary) -> void:
	record.screen_status = ScreenStatus.REFUTED
	record.phase = &"refuted"
	record.refutation = witness
	record.score = score
	record.screen_bound = score
	record.known_terminal_loss = true
	record.fallback_risk = FallbackRisk.TERMINAL


func _mark_candidate_exact(record: Dictionary, score: float) -> void:
	record.screen_status = ScreenStatus.EXACT
	record.phase = &"complete"
	record.score = score
	record.screen_bound = score
	_record_first_completion()


func _finish_no_reply_evaluation(record: Dictionary, score: float) -> void:
	if _last_evaluation_complete:
		_mark_candidate_exact(record, score)
	else:
		record.screen_status = ScreenStatus.INCOMPLETE
		record.phase = &"incomplete"


static func _reply_witness(reply: Dictionary, winner: String) -> Dictionary:
	var origin: Vector2i = reply.from
	var target: Vector2i = reply.target
	return {"source": "reply", "winner": winner, "kind": reply.kind, "piece_id": reply.piece_id,
		"from": [origin.x, origin.y], "target": [target.x, target.y],
		"path": reply.path.map(func(sq: Vector2i): return [sq.x, sq.y])}


func _advance_candidate_reply(record: Dictionary, forcing_only: bool, alpha: float) -> bool:
	if record.screen_status != ScreenStatus.READY: return false
	var cursor_key := "forcing_cursor" if forcing_only else "completion_cursor"
	var cursor := int(record[cursor_key])
	while cursor < record.replies.size():
		# Both passes walk the same immutable list. Its slot identifies the full
		# action (including path), without hashing or conflating destinations.
		var slot := cursor
		var reply: Dictionary = record.replies[slot]
		cursor += 1
		record[cursor_key] = cursor
		if forcing_only and not bool(reply.forcing): continue
		if not forcing_only and (record.reply_scores.has(slot) or record.reply_lower_bounds.has(slot)):
			last_profile.reused_screened_reply_count += 1
			continue
		if not _try_start_work_unit():
			record[cursor_key] = slot
			return false
		var samples_before: int = record.assumptions.sampled_steps
		var evaluated := await _evaluate_record_reply(record, reply)
		if not evaluated.valid:
			record.screen_status = ScreenStatus.INVALID
			record.phase = &"invalid"
			return true
		if not evaluated.complete:
			record.screen_status = ScreenStatus.INCOMPLETE
			record.phase = &"incomplete"
			if evaluated.get("rescue_clock_stop", false): record["rescue_clock_stop"] = true
			return true
		# Keep the scenario score, but a sampled line cannot prove a terminal
		# witness. An unrelated earlier reply may have sampled a different line.
		var sampled_line: bool = record.sampled_root or record.assumptions.sampled_steps != samples_before
		if evaluated.has("lower_bound"):
			# This covers a slot but never establishes an exact reply score.
			var lower := float(evaluated.lower_bound)
			if (record.retained_turn or not quiescence_bounds_enabled or not is_finite(lower) or not is_finite(record.screen_bound)
					or lower < float(record.screen_bound) or evaluated.has("defeated_by")
					or evaluated.has("score") or int(evaluated.get("omitted_extensions", 0)) <= 0):
				record.screen_status = ScreenStatus.INVALID
				record.phase = &"invalid"
				return true
			record.reply_lower_bounds[slot] = lower
			last_profile.bounded_reply_count += 1
			last_profile.omitted_quiescence_extensions += int(evaluated.omitted_extensions)
		else:
			record.reply_scores[slot] = evaluated.score
			if record.retained_turn:
				record.screen_bound = maxf(record.screen_bound, evaluated.score)
				if not sampled_line and evaluated.has("optional_loss"):
					record["losing_choices"] = int(record.get("losing_choices", 0)) + 1
			else:
				record.screen_bound = minf(record.screen_bound, evaluated.score)
		_record_fallback_reply_evidence(record, reply, record.screen_bound)
		record.phase = &"screening"
		if last_profile.has("fool_reply_count"):
			last_profile.fool_reply_count += 1
		elif forcing_only:
			last_profile.screened_reply_count += 1
		else:
			last_profile.exhaustive_quiet_reply_count += 1
		# Commit the result before yielding or consulting the budget again.
		# Only a cutoff with replies still outstanding is a pruning bound.
		if not sampled_line and record.retained_turn and evaluated.has("won_by"):
			record.winning_continuation = _reply_witness(reply, evaluated.won_by)
			record.screen_status = ScreenStatus.WON
			record.phase = &"winning_continuation"
			record.score = evaluated.score
			record.fallback_risk = FallbackRisk.CLEAR
			_record_first_completion()
		elif not sampled_line and evaluated.has("defeated_by"):
			_mark_refuted(record, evaluated.score, _reply_witness(reply, evaluated.defeated_by))
		elif record.retained_turn and record.get("losing_choices", 0) == record.replies.size():
			_mark_refuted(record, record.screen_bound, {"source": "all_continuations",
				"winner": evaluated.optional_loss, "choices": record.replies.size()})
		elif _covered_reply_count(record) == record.replies.size():
			_mark_candidate_exact(record, record.screen_bound)
			if record.retained_turn:
				record.known_loss = maxf(0.0, _fallback_reference_score - float(record.score))
				_refresh_fallback_risk(record)
		# At equality the final policy can still prefer this move. A later
		# reply must decide whether it stays inside the inclusive safety band.
		elif (not record.retained_turn and not forcing_only and alpha_beta_enabled and record.assumptions.samples.is_empty()
				and alpha > -INF and float(record.screen_bound) < alpha):
			record.phase = &"pruned"
			record.screen_status = ScreenStatus.PRUNED
			last_profile.pruned_root_candidates += 1
			last_profile.alpha_beta_cutoffs += 1
			last_profile.screen_pruned_candidates += 1
		await _cooperate()
		return true
	return false


func _evaluate_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	_assumptions = record.assumptions
	if _active_simulation_backend == SimulationBackend.CLASSIC_CORE:
		return await _evaluate_core_record_reply(record, reply)
	var leaf := await _make_model(record.child_position)
	if leaf == null:
		return {"valid": false}
	var execution := await _execute_dupre_descriptor(leaf, reply)
	await _cooperate()
	if execution.status != ExecutionStatus.COMPLETED:
		_free_model(leaf)
		return {"valid": execution.status != ExecutionStatus.INVALID, "complete": false}
	record.policy_reactions = int(record.get("policy_reactions", 0)) + int(execution.policy_reactions)
	_evaluation_context_forcing = bool(reply.get("forcing", false))
	var score := await _evaluate_model(leaf)
	_evaluation_context_forcing = false
	var complete := _last_evaluation_complete
	if complete and record.has("checked_defense"):
		record.checked_defense.observe_reply(reply, leaf.find_piece_by_id, _model_exchange_balance.bind(leaf),
			leaf.battle_over, score < _fallback_reference_score)
	if complete and record.has("exchange_id"):
		var survives := leaf.find_piece_by_id(record.exchange_id) != null
		if _needs_exchange_balance(record, survives):
			_observe_major_exchange(record, reply, survives, _model_exchange_balance(leaf), leaf.battle_over, leaf.battle_result)
	var evaluated := _settled_reply_result(complete, score, record.child_position.current_turn, leaf.battle_over, leaf.battle_result)
	_free_model(leaf)
	last_profile.evaluated_reply_count += 1
	return evaluated


func _evaluate_core_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	var child: ChessCoreState = record.get("child_state")
	if child == null: return {"valid": false}
	var execution_started := Time.get_ticks_usec()
	if player.decision_trace.is_valid(): player.decision_trace.call(&"reply_resolution")
	var result := ClassicCoreBackend.resolve(child, reply, null, _assumptions)
	_record_phase(&"core_resolution_usec", execution_started)
	last_profile.core_resolution_count += 1
	await _cooperate()
	if result.status != ChessCoreStepResult.Status.COMPLETED:
		last_profile.core_runtime_failure_count += 1
		return {"valid": false}
	record.policy_reactions = int(record.get("policy_reactions", 0)) + result.resolved_reaction_colors.size()
	_record_core_policy_reactions(result)
	if not child.fool_captures.is_empty():
		var value := _evaluate_fool_state(result.state)
		last_profile.evaluated_reply_count += 1
		return _settled_reply_result(true, value, child.current_turn, result.state.battle_over, result.state.battle_result)
	_evaluation_context_forcing = bool(reply.get("forcing", false))
	var ceiling := ReplyCeiling.new(record.screen_bound) if quiescence_bounds_enabled and not record.retained_turn and is_finite(record.screen_bound) else null
	var evidence: CollateralRescue
	var line: CollateralRescue.ExchangeLine
	if record.has("collateral"):
		for e: CollateralRescue in record.collateral:
			if e.watch_reply(child, reply):
				evidence = e
				if not e.rescue: line = e.exchange_line(result.state, reply)
				break
	_core_reply_clock_stop = false
	var score := await _evaluate_core_state(result.state, ceiling, line)
	_evaluation_context_forcing = false
	var complete := _last_evaluation_complete
	if complete and evidence != null:
		if evidence.rescue:
			evidence.rescue_reply(result.state)
		elif line != null and not line.compensated and quiescence_enabled and quiescence_mode != QuiescenceMode.DISABLED and (ceiling == null or ceiling.omitted == 0):
			evidence.witness = {"major":evidence.major, "taker":evidence.attacker, "reply":_reply_cache_key(reply), "net_loss":line.loss}
	if complete and record.has("checked_defense"):
		record.checked_defense.observe_reply(reply, result.state.piece_by_id, _exchange_balance.bind(result.state.pieces, player.controlled_color),
			result.state.battle_over, (ceiling == null or ceiling.omitted == 0) and score < _fallback_reference_score)
	if complete and record.has("exchange_id"):
		var survives := result.state.piece_by_id(record.exchange_id) != null
		if _needs_exchange_balance(record, survives):
			_observe_major_exchange(record, reply, survives, _exchange_balance(result.state.pieces, player.controlled_color),
				result.state.battle_over, result.state.battle_result)
	last_profile.evaluated_reply_count += 1
	if not complete and _core_reply_clock_stop and pair_collateral_screen and evidence != null and evidence.rescue and _search_is_current():
		# The opponent's move settled; only its follow-ups timed out. Never
		# return a partial score, commit the slot, or erase an observed loss.
		for e: CollateralRescue in record.collateral:
			if e.rescue: e.rescue_reply(result.state)
		return {"valid":true, "complete":false, "rescue_clock_stop":true}
	if complete and ceiling != null and ceiling.omitted > 0:
		# The opponent's immediate action has already settled and its exchange
		# evidence was collected above. Terminal states never enter extensions.
		return {"valid": true, "complete": true, "lower_bound": score,
			"omitted_extensions": ceiling.omitted, "stand_pat_cut": ceiling.stand_pat}
	return _settled_reply_result(complete, score, child.current_turn, result.state.battle_over, result.state.battle_result)


## Only inspect the immediate, settled reply state. A terminal-sized number
## from threat evaluation or a quiescence continuation is not a witness.
func _settled_reply_result(complete: bool, score: float, actor: String, battle_over: bool, winner: String) -> Dictionary:
	var result := {"valid": true, "complete": complete, "score": score}
	if complete and battle_over and winner in ["white", "black"]:
		if actor == player.controlled_color:
			result["won_by" if winner == actor else "optional_loss"] = winner
		elif actor == winner:
			result["defeated_by"] = winner
	return result


func _record_core_policy_reactions(result: ChessCoreStepResult) -> void:
	for color in result.resolved_reaction_colors:
		last_profile.policy_reactions_resolved += 1
		if color == player.controlled_color: last_profile.own_policy_reactions_resolved += 1
		else: last_profile.opponent_policy_reactions_resolved += 1


func _choose_fallback(records: Array[Dictionary], ranked: Array[Dictionary]) -> Dictionary:
	var best := _best_screened_fallback(records)
	if not best.is_empty(): return best
	var refuted: Array[Dictionary] = records.filter(func(r: Dictionary): return r.screen_status == ScreenStatus.REFUTED)
	if refuted.is_empty(): return {}
	# The shortlist isn't the whole legal set. Prefer one untested acceptable
	# action to a witnessed defeat; don't imply that it survives a reply.
	var admitted := {}
	for record in records: admitted[_action_key(record.action)] = true
	var unsearched: Dictionary = {}
	for entry in ranked:
		if admitted.has(_action_key(entry.action)): continue
		if unsearched.is_empty(): unsearched = entry
		# Prefer an unexamined move to unexamined delayed pressure. A summon
		# that actually blocks a king attack remains eligible as a defense.
		var speculative_summon: bool = NecromancerKingAiLayer.is_summon(entry.action) and not entry.get("ability_assessment", {}).get("forcing", false)
		if last_profile.get("danger_class") != &"critical" or not (LeviathanKingAiLayer.is_wave(entry.action) or speculative_summon):
			unsearched = entry
			break
	if not unsearched.is_empty():
		return {"action": unsearched.action, "policy": unsearched.policy, "phase": &"outside_shortlist",
			"screen_status": ScreenStatus.INCOMPLETE}
	# No unrefuted usable alternative. Stable policy order, not a false win
	# from an invalid branch, and not a claim of forced loss in the whole game.
	refuted.sort_custom(func(a: Dictionary, b: Dictionary):
		if a.adjusted_policy != b.adjusted_policy: return a.adjusted_policy > b.adjusted_policy
		return a.candidate_index < b.candidate_index)
	return refuted[0]


func _best_screened_fallback(records: Array[Dictionary]) -> Dictionary:
	var eligible: Array[Dictionary] = records.filter(func(record: Dictionary): return record.screen_status not in [ScreenStatus.INVALID, ScreenStatus.PRUNED, ScreenStatus.REFUTED])
	if eligible.is_empty():
		return {}
	for record in eligible:
		_refresh_fallback_risk(record)
	var minimum_risk := FallbackRisk.TERMINAL
	for record in eligible: minimum_risk = mini(minimum_risk, int(record.fallback_risk))
	eligible = eligible.filter(func(record: Dictionary): return int(record.fallback_risk) == minimum_risk)
	# Speculative benefits never become safe merely because the clock expired.
	# A prepared strategic action with complete forcing coverage and no known
	# loss may still compete as a screened (never exact) fallback.
	var settled: Array[Dictionary] = eligible.filter(func(record: Dictionary):
		return not bool(record.get("ability_assessment", {}).get("requires_verification", false)) or _is_screened_strategic_fallback(record)
	)
	if not settled.is_empty():
		eligible = settled
	# Partial minimizing scores are optimistic upper bounds. They can explain why
	# verification stopped, but must never outrank another fallback as if exact.
	eligible.sort_custom(func(a: Dictionary, b: Dictionary):
		var a_priority := _candidate_reason_priority(_fallback_reason(a))
		var b_priority := _candidate_reason_priority(_fallback_reason(b))
		if a_priority != b_priority: return a_priority > b_priority
		if bool(a.forcing_coverage_complete) != bool(b.forcing_coverage_complete): return bool(a.forcing_coverage_complete)
		# Keep progress as a tiebreak only when both screens are unfinished:
		# completing 6/6 is no safer than completing 4/4.
		if not a.forcing_coverage_complete and int(a.forcing_replies_evaluated) != int(b.forcing_replies_evaluated): return int(a.forcing_replies_evaluated) > int(b.forcing_replies_evaluated)
		if a_priority == _candidate_reason_priority(&"king_safety"):
			var a_defense: Vector2i = a.get("direct_defense", Vector2i.MAX)
			var b_defense: Vector2i = b.get("direct_defense", Vector2i.MAX)
			if a_defense != b_defense: return a_defense < b_defense
		if not is_equal_approx(float(a.adjusted_policy), float(b.adjusted_policy)): return float(a.adjusted_policy) > float(b.adjusted_policy)
		return int(a.get("candidate_index", 0)) < int(b.get("candidate_index", 0))
	)
	var best := _prefer_screened_major_rescue(eligible)
	best = _prefer_checker_capture(best, eligible)
	return _prefer_collateral_rescue(best, eligible)


static func _prefer_collateral_rescue(best: Dictionary, eligible: Array[Dictionary]) -> Dictionary:
	if not best.has("collateral") or best.candidate_reason != &"king_attack" or best.fallback_risk > FallbackRisk.UNCERTAIN: return best
	for hit: CollateralRescue in best.collateral:
		if hit.witness.is_empty(): continue
		for r in eligible:
			if is_same(r, best): continue
			if not r.has("collateral") or r.fallback_risk != best.fallback_risk or r.known_loss > 0.0: continue
			if r.screen_status != ScreenStatus.READY and not (r.screen_status == ScreenStatus.INCOMPLETE and r.get("rescue_clock_stop", false)): continue
			if r.reply_scores.is_empty(): continue
			if not r.forcing_coverage_complete and r.forcing_replies_evaluated < maxi(1, best.forcing_replies_evaluated): continue
			for e: CollateralRescue in r.collateral:
				if e.rescue and e.ready and not e.unsafe and e.major == hit.major and e.attacker == hit.attacker:
					r["avoided_collateral"] = hit.witness
					return r
	return best


func _watch_checked_defenses(root: ChessPosition, records: Array[Dictionary]) -> void:
	var escapes: Array[Dictionary] = []
	for r in records:
		var a: ChessPrimaryAction = r.action
		if r.candidate_reason == &"king_safety" and a.piece.is_king and _is_quiet_root_action(a):
			escapes.append(r)
	if escapes.is_empty(): return
	var checkers := _tactical_map.king_attackers(player.controlled_color)
	if checkers.size() != 1 or checkers[0].is_king: return
	var captures: Array[Dictionary] = []
	for r in records:
		var a: ChessPrimaryAction = r.action
		if r.candidate_reason == &"king_safety" and a.kind == ChessPrimaryAction.Kind.MOVE and player.model.board[a.target.x][a.target.y] == checkers[0]:
			captures.append(r)
	if captures.is_empty(): return
	var majors: Array[String] = []
	for p in root.pieces:
		if p.color == root.current_turn and p.type_id in [&"rook", &"queen"]: majors.append(p.piece_id)
	if majors.is_empty(): return
	var king: ModelPiece = escapes[0].action.piece
	var balance := _exchange_balance(root.pieces, root.current_turn)
	for group in [escapes, captures]:
		for r in group:
			var evidence := CheckedDefense.new()
			evidence.checker = checkers[0].piece_id
			evidence.captures_checker = is_same(group, captures)
			if evidence.captures_checker:
				evidence.capturer = r.action.piece.piece_id
				evidence.capture_square = r.action.target
			evidence.king_id = king.piece_id
			evidence.king_hp = king.current_hp
			evidence.majors = majors
			evidence.initial_balance = balance
			evidence.minimum_loss = int(SEVERE_MATERIAL_LOSS)
			r["checked_defense"] = evidence


## After normal risk, priority and strategic filtering. A specific bad reply
## can disqualify a retreat; a partial minimax score never proves a rescue.
static func _prefer_checker_capture(best: Dictionary, eligible: Array[Dictionary]) -> Dictionary:
	var hit: CheckedDefense = best.get("checked_defense")
	if hit == null or hit.witness.is_empty() or not best.forcing_coverage_complete: return best
	for r in eligible:
		var alt: CheckedDefense = r.get("checked_defense")
		if alt == null or not alt.captures_checker or alt.checker != hit.checker or not alt.ready or alt.unsafe_reply: continue
		if r.screen_status != ScreenStatus.READY or r.fallback_risk != FallbackRisk.CLEAR or not r.forcing_coverage_complete: continue
		if r.known_loss > 0.0 or r.reply_scores.is_empty() or not r.reply_lower_bounds.is_empty(): continue
		if r.direct_defense == Vector2i.MAX or r.direct_defense > best.direct_defense: continue
		r["avoided_checker_capture"] = hit.witness
		return r
	return best


## Only track pieces with an admitted ordinary direct king attack. If there
## isn't one, no reply pays for material accounting. Both backends use the
## same settled piece fields; never use a quiescence score as a capture fact.
func _watch_major_exchanges(root: ChessPosition, records: Array[Dictionary]) -> void:
	var watched := {}
	for r in records:
		var a: ChessPrimaryAction = r.action
		if r.candidate_reason != &"king_attack" or a.kind != ChessPrimaryAction.Kind.MOVE or a.piece.get_position_type_id() not in [&"rook", &"queen"]:
			continue
		for p in root.pieces:
			# The existing king_attack reason already identifies a direct hit.
			if p.coordinate == a.target and p.color != a.piece.color and p.current_hp >= 3:
				r["exchange_target"] = p.piece_id
				r["exchange_hp"] = p.current_hp
				watched[a.piece.piece_id] = true
				break
	if watched.is_empty(): return
	var balance := _exchange_balance(root.pieces, root.current_turn)
	for r in records:
		var a: ChessPrimaryAction = r.action
		if a.kind == ChessPrimaryAction.Kind.MOVE and watched.has(a.piece.piece_id):
			r["exchange_id"] = a.piece.piece_id
			r["exchange_start"] = balance


func _confirm_exchange_hit(r: Dictionary, child: ChessPosition) -> void:
	if not r.has("exchange_id"): return
	var present := false
	for p in child.pieces:
		if p.piece_id == r.exchange_id: present = true
		if p.piece_id == r.get("exchange_target", ""):
			r["exchange_hit"] = p.current_hp == int(r.exchange_hp) - 1 and p.current_hp >= 2
	if not present:
		r.erase("exchange_id") # Already gone before the reply: neither witness nor rescue.


static func _exchange_balance(pieces: Array, side: String) -> int:
	var balance := 0
	for p in pieces:
		balance += _exchange_piece_value(p.type_id, p.color, side)
		if p.type_id == &"slime_king":
			var cargo: Dictionary = p.custom_state.get("engulfed_piece", {})
			balance += _exchange_cargo_value(cargo, side)
	return balance


func _model_exchange_balance(model: ChessBoardModel) -> int:
	var balance := 0
	for row in model.board:
		for p in row:
			if p == null: continue
			balance += _exchange_piece_value(p.get_position_type_id(), p.color, player.controlled_color)
			if p is SlimeKing: balance += _exchange_cargo_value(p.engulfed_piece, player.controlled_color)
	return balance


static func _exchange_piece_value(type: StringName, color: String, side: String) -> int:
	return int(MATERIAL_VALUES.get(type, 0)) * (1 if color == side else -1)


static func _exchange_cargo_value(cargo: Dictionary, side: String) -> int:
	return _exchange_piece_value(StringName(cargo.get("type", "")), cargo.get("color", ""), side)


static func _needs_exchange_balance(r: Dictionary, survives: bool) -> bool:
	if not r.has("exchange_id"): return false
	if r.has("exchange_target"):
		return r.get("exchange_hit", false) and not survives and not r.has("exchange_witness")
	return not r.get("exchange_unsafe", false)


func _observe_major_exchange(r: Dictionary, reply: Dictionary, survives: bool, balance: int, terminal: bool, winner: String) -> void:
	if terminal and winner == player.controlled_color: return
	var loss := int(r.exchange_start) - balance
	if not r.get("exchange_hit", false):
		r["exchange_unsafe"] = not survives or loss >= SEVERE_MATERIAL_LOSS or (terminal and winner != "draw")
	elif loss >= SEVERE_MATERIAL_LOSS:
		r["exchange_witness"] = {"attacker": r.exchange_id, "reply": _reply_cache_key(reply), "net_loss": loss}


## Called AFTER existing risk and strategic filters and normal ordering. An
## unexamined candidate is not a rescue simply because it has no witness.
static func _prefer_screened_major_rescue(ordered: Array[Dictionary]) -> Dictionary:
	var hit := ordered[0]
	if not hit.has("exchange_witness"): return hit
	for r in ordered:
		if r.get("exchange_id", "") != hit.exchange_id or r.has("exchange_target"): continue
		if r.screen_status != ScreenStatus.READY or not r.forcing_coverage_complete or r.known_terminal_loss: continue
		if r.reply_scores.is_empty() or r.get("exchange_unsafe", false): continue
		r["exchange_rescue_preferred"] = true
		r["avoided_exchange"] = hit.exchange_witness
		hit["exchange_rescue_preferred"] = true
		return r
	return hit


func _is_screened_strategic_fallback(record: Dictionary) -> bool:
	if record.is_empty() or int(record.get("fallback_risk", FallbackRisk.UNCERTAIN)) != FallbackRisk.CLEAR:
		return false
	if int(record.get("screen_status", ScreenStatus.INCOMPLETE)) != ScreenStatus.READY:
		return false
	if StringName(record.get("phase", &"not_prepared")) not in [&"prepared", &"screening"]:
		return false
	var assessment: Dictionary = record.get("ability_assessment", {})
	if assessment.get("candidate_group") == &"bone_summon" and record.get("candidate_reason") != &"bone_strategy":
		return false
	return (
		bool(assessment.get("requires_verification", false))
		and int(assessment.get("strategic_priority", 0)) > 0
		and bool(record.get("forcing_coverage_complete", false))
		and not bool(record.get("known_terminal_loss", false))
	)


func _record_fallback_reply_evidence(record: Dictionary, reply: Dictionary, score: float) -> void:
	if not record.get("retained_turn", false):
		record.known_worst_reply = minf(float(record.known_worst_reply), score)
		record.known_loss = maxf(0.0, _fallback_reference_score - float(record.known_worst_reply))
		if score <= -500000.0 and (not record.has("assumptions") or record.assumptions.samples.is_empty()):
			record.known_terminal_loss = true
	if bool(reply.get("forcing", false)):
		record.forcing_replies_evaluated = int(record.forcing_replies_evaluated) + 1
	_refresh_fallback_risk(record)


func _finalize_forcing_coverage(records: Array[Dictionary]) -> void:
	for record in records:
		if record.screen_status in [ScreenStatus.INVALID, ScreenStatus.PRUNED] or record.phase in [&"not_prepared", &"preparation_interrupted"]: continue
		record.forcing_coverage_complete = int(record.forcing_replies_evaluated) >= int(record.forcing_replies_total)
		_refresh_fallback_risk(record)


func _refresh_fallback_risk(record: Dictionary) -> void:
	if bool(record.get("known_terminal_loss", false)):
		record.fallback_risk = FallbackRisk.TERMINAL
	elif record.get("screen_status") == ScreenStatus.WON:
		record.fallback_risk = FallbackRisk.CLEAR
	elif record.get("retained_turn", false) and record.get("screen_status") != ScreenStatus.EXACT:
		# An unfinished maximum is a lower bound. A poor optional move says
		# nothing about the choices left, even after the forcing pass.
		record.fallback_risk = FallbackRisk.UNCERTAIN
	elif float(record.get("known_loss", 0.0)) >= SEVERE_MATERIAL_LOSS * 10.0:
		record.fallback_risk = FallbackRisk.SEVERE
	# Coverage bought with extra slots isn't a reason to relax timeout risk
	# while the focused move is still partial. Negative evidence always stands.
	elif not bool(record.get("forcing_coverage_complete", false)) or (
			record.get("received_extra_screen", false) and record.get("screen_status") != ScreenStatus.EXACT):
		record.fallback_risk = FallbackRisk.UNCERTAIN
	# Zero forcing replies is not positive evidence. Do not elevate delayed
	# pressure over a defense, or over an alternative with less observed loss.
	elif (record.get("screen_status") != ScreenStatus.EXACT and (LeviathanKingAiLayer.is_wave(record.get("action")) or record.get("candidate_reason") == &"bone_strategy")
			and (record.get("screen_status") != ScreenStatus.READY or record.get("candidate_reason") not in [&"strategic_ability", &"bone_strategy"]
			or record.get("reply_scores", {}).is_empty()
			or float(record.get("known_loss", 0.0)) > 0.0)):
		record.fallback_risk = FallbackRisk.UNCERTAIN
	else:
		record.fallback_risk = FallbackRisk.CLEAR


func _apply_repetition_evidence(record: Dictionary, child_position: ChessPosition) -> void:
	var started := Time.get_ticks_usec() if policy_detailed_profiling_enabled else 0
	var count := position_history.count_position(child_position)
	var quiet := _candidate_reason_priority(record.get("candidate_reason", &"policy")) == 0 and _is_quiet_root_action(record.action)
	var penalty := minf(9.0, float(count) * 3.0) if quiet else 0.0
	record.repetition_count = count
	record.repetition_penalty = penalty
	record.adjusted_policy = float(record.policy) - penalty
	if policy_detailed_profiling_enabled:
		last_profile.repetition_signature_usec += Time.get_ticks_usec() - started
	if count > 0: last_profile.repeated_root_candidate_count += 1


func _is_quiet_root_action(action: ChessPrimaryAction) -> bool:
	if action.kind != ChessPrimaryAction.Kind.MOVE: return false
	var target: ModelPiece = player.model.board[action.target.x][action.target.y]
	return target == null


func _fallback_reference_value(model: ChessBoardModel, perspective: String) -> float:
	var result := 0.0
	for r in range(model.board.size()):
		for c in range(model.board[r].size()):
			var piece: ModelPiece = model.board[r][c]
			if piece == null or piece.coordinate != Vector2i(r, c): continue
			var sign_value := 1.0 if piece.color == perspective else -1.0
			if piece.is_king: result += sign_value * float(piece.current_hp) * 50.0
			else:
				var value := _material_value(piece) * 10.0
				value -= value * 0.3 * (1.0 - float(piece.current_hp) / float(maxi(1, piece.max_hp)))
				result += sign_value * value
	return result


func _fallback_reason(record: Dictionary) -> StringName:
	if record.get("candidate_reason") == &"bone_strategy":
		return &"bone_strategy" if _is_screened_strategic_fallback(record) else &"policy"
	if record.get("candidate_reason", &"policy") == &"ability_counterattack":
		return record.countercapture.fallback_reason
	if record.get("ability_assessment", {}).get("candidate_group") == &"tidal_wave" and not _is_screened_strategic_fallback(record):
		return &"policy"
	return record.get("candidate_reason", &"policy")


func _candidate_reason_priority(reason: StringName) -> int:
	match reason:
		&"immediate_win": return 7
		&"king_counterattack", &"ability_counterattack": return 6
		&"king_safety": return 5
		&"king_attack": return 4
		&"ability_effect": return 4
		&"material_obligation": return 3
		&"capture_king_attacker": return 3
		&"strategic_ability": return 2
		&"king_ability": return 2
		&"ability_verification": return 1
		&"favorable_capture": return 2
		&"bone_strategy": return 1
		&"major_piece_defense": return 1
	return 0


func _ordered_screen_replies(model: ChessBoardModel, actions: Array[ChessPrimaryAction]) -> Array[Dictionary]:
	var ordering_started := Time.get_ticks_usec()
	var result: Array[Dictionary] = []
	for index in range(actions.size()):
		var action := actions[index]
		var descriptor := _describe_action(action)
		var reply_class := _reply_class(model, action)
		descriptor["reply_class"] = reply_class
		descriptor["forcing"] = reply_class > 0
		if reply_class > 0:
			last_profile.forcing_reply_count += 1
		else:
			last_profile.quiet_reply_count += 1
		descriptor["priority"] = float(reply_class * 10000) + _reply_priority(model, action)
		descriptor["index"] = index
		result.append(descriptor)
	result.sort_custom(func(a: Dictionary, b: Dictionary):
		if not is_equal_approx(float(a.priority), float(b.priority)):
			return float(a.priority) > float(b.priority)
		return int(a.index) < int(b.index)
	)
	last_profile.reply_ordering_usec += Time.get_ticks_usec() - ordering_started
	return result


func _reply_class(model: ChessBoardModel, action: ChessPrimaryAction) -> int:
	var target: ModelPiece = model.board[action.target.x][action.target.y]
	if ArcherKingAiLayer.is_draw(model, action):
		return 1 if target.is_king or _material_value(target) >= 5.0 else 0
	if target != null and target.color != action.piece.color:
		if target.is_king and _action_damage(action) >= target.current_hp:
			return 4
		if target.is_king:
			return 3
		return 2
	if action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY:
		return 3 if _layer_action_is_forcing(model, action, action.piece.color) else 2
	if _directly_threatens_major(model, action):
		return 1
	return 0


func _reply_priority(model: ChessBoardModel, action: ChessPrimaryAction) -> float:
	if ArcherKingAiLayer.is_draw(model, action):
		var target: ModelPiece = model.board[action.target.x][action.target.y]
		return ArcherKingAiLayer.draw_value(action.piece, target)
	return super._reply_priority(model, action)


func _directly_threatens_major(model: ChessBoardModel, action: ChessPrimaryAction) -> bool:
	if action.kind != ChessPrimaryAction.Kind.MOVE:
		return false
	var occupancy := {}
	for row in model.board:
		for piece in row:
			if piece != null: occupancy[piece.coordinate] = piece
	var origin := action.piece.coordinate
	var defender: ModelPiece = model.board[action.target.x][action.target.y]
	if defender != null and defender.color != action.piece.color and defender.current_hp > action.piece.attack_power:
		return false
	occupancy.erase(origin)
	occupancy.erase(action.target)
	occupancy[action.target] = action.piece
	var position := ChessAttackPosition.from_occupancy(Vector2i(model.board.size(), model.board[0].size()), occupancy)
	for coordinate in occupancy:
		var piece = occupancy[coordinate]
		if piece is ModelPiece and piece.color != action.piece.color and not piece.is_king and _material_value(piece) >= 5.0:
			if action.piece.can_directly_attack_square(action.target, coordinate, position):
				return true
	return false


func _action_damage(action: ChessPrimaryAction) -> int:
	if action.kind == ChessPrimaryAction.Kind.MOVE:
		if action.piece is ArcherKing: return 0
		return action.piece.attack_power
	if action.piece is ArakneKing:
		return ArakneKing.SPIKE_BURST_DAMAGE
	if action.piece is MinotaurKing:
		return 2
	return 0


func _is_dupre_immediate_win(action: ChessPrimaryAction) -> bool:
	return DuprePolicy.is_immediate_win(player, action)


func _has_dupre_lethal_action(model: ChessBoardModel, actions: Array, defender_color: String) -> bool:
	var immediate_actions: Array = []
	for action in actions:
		if action is ChessPrimaryAction and ArcherKingAiLayer.is_draw(model, action): continue
		immediate_actions.append(action)
	return super._has_lethal_action(model, immediate_actions, defender_color)


func _reply_cache_key(reply: Dictionary) -> String:
	return "%s|%s|%s|%s" % [reply.kind, reply.piece_id, reply.target, reply.path]


func _material_value(piece: ModelPiece) -> float:
	return float(MATERIAL_VALUES.get(piece.get_position_type_id(), 1.0))


func _evaluate_model(model: ChessBoardModel, cached_actions: Dictionary = {}) -> float:
	_last_evaluation_complete = true
	var static_result := await _evaluate_dupre_static(model, cached_actions, _evaluation_context_forcing)
	if not quiescence_enabled or quiescence_mode == QuiescenceMode.DISABLED or model.battle_over or model.current_turn != player.controlled_color:
		return static_result.score
	var forcing: Array[Dictionary] = []
	var classification_started := Time.get_ticks_usec()
	for index in range(static_result.own_actions.size()):
		var action: ChessPrimaryAction = static_result.own_actions[index]
		var classification: Dictionary
		if quiescence_mode == QuiescenceMode.CURRENT:
			var legacy_forcing := _reply_class(model, action) >= 2
			classification = {
				"category": QuiescencePolicy.Category.TACTICAL if legacy_forcing else QuiescencePolicy.Category.QUIET,
				"priority": _reply_priority(model, action),
				"reason": &"legacy_forcing" if legacy_forcing else &"legacy_quiet",
			}
		elif quiescence_mode == QuiescenceMode.IMMEDIATE_ONLY:
			var immediate := _is_immediate_quiescence_action(model, action)
			classification = {
				"category": QuiescencePolicy.Category.TACTICAL if immediate else QuiescencePolicy.Category.QUIET,
				"priority": _reply_priority(model, action),
				"reason": &"experimental_immediate" if immediate else &"experimental_quiet",
			}
		else:
			classification = QuiescencePolicy.classify(model, action, static_result.tactical_map)
		_record_quiescence_classification(classification)
		if int(classification.category) > QuiescencePolicy.Category.QUIET:
			forcing.append({
				"action": action,
				"category": classification.category,
				"priority": classification.priority,
				"reason": classification.reason,
				"index": index,
			})
			last_profile.quiescence_forcing_action_count += 1
			if action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY:
				last_profile.quiescence_ability_action_count += 1
			elif model.board[action.target.x][action.target.y] != null:
				last_profile.quiescence_capture_action_count += 1
	last_profile.quiescence_classification_usec += Time.get_ticks_usec() - classification_started
	forcing.sort_custom(func(a: Dictionary, b: Dictionary):
		if int(a.category) != int(b.category): return int(a.category) > int(b.category)
		if not is_equal_approx(float(a.priority), float(b.priority)): return float(a.priority) > float(b.priority)
		return int(a.index) < int(b.index)
	)
	var unstable := not forcing.is_empty() or (_evaluation_context_forcing and _has_hanging_major(static_result.tactical_map))
	if not unstable:
		return static_result.score
	var best := float(static_result.score)
	var position: ChessPosition = model.capture_position()
	for entry in forcing:
		var action: ChessPrimaryAction = entry.action
		if not _try_start_work_unit():
			_last_evaluation_complete = false
			last_profile.quiescence_incomplete_count = int(last_profile.get("quiescence_incomplete_count", 0)) + 1
			return best
		var continuation := await _make_model(position)
		if continuation == null:
			_last_evaluation_complete = false
			last_profile.quiescence_incomplete_count = int(last_profile.get("quiescence_incomplete_count", 0)) + 1
			return best
		var execution := await _execute_dupre_descriptor(continuation, _describe_action(action))
		await _cooperate()
		if execution.status != ExecutionStatus.COMPLETED:
			_free_model(continuation)
			_last_evaluation_complete = false
			last_profile.quiescence_incomplete_count = int(last_profile.get("quiescence_incomplete_count", 0)) + 1
			return best
		var result := await _evaluate_dupre_static(continuation, {}, true, not reduced_quiescence_evaluation)
		best = maxf(best, float(result.score))
		last_profile.quiescence_node_count = int(last_profile.get("quiescence_node_count", 0)) + 1
		if last_profile.quiescence_extension_order.size() < 64:
			last_profile.quiescence_extension_order.append({
				"reason": entry.reason,
				"category": entry.category,
				"action": ActionCodec.describe(action),
			})
		_free_model(continuation)
		await _cooperate()
	return best


func _evaluate_core_state(state: ChessCoreState, ceiling: ReplyCeiling = null, exchange_line: CollateralRescue.ExchangeLine = null) -> float:
	if player.decision_trace.is_valid(): player.decision_trace.call(&"static_evaluation")
	_last_evaluation_complete = true
	# Aggregate evaluation timing is exported even without detailed profiling.
	var started := Time.get_ticks_usec()
	var static_result := ClassicCoreBackend.evaluate_static(state, player.controlled_color, _evaluation_context_forcing, true, endgame_policy_enabled, endgame_technique_enabled, null, false, attack_query_probe)
	if core_detailed_profiling_enabled: last_profile.core_static_usec += Time.get_ticks_usec() - started
	_record_endgame_evaluation(static_result.get("endgame", {}))
	last_profile.core_evaluation_count += 1
	last_profile.core_legal_generation_count += 2
	last_profile.legal_action_generation_count += 2
	var yielded_usec := await _cooperate()
	if not quiescence_enabled or quiescence_mode == QuiescenceMode.DISABLED or state.battle_over or state.current_turn != player.controlled_color:
		_record_evaluation(started, yielded_usec)
		return float(static_result.score)
	var forcing: Array[Dictionary] = []
	var classification_started := Time.get_ticks_usec()
	if player.decision_trace.is_valid(): player.decision_trace.call(&"quiescence_classification")
	for index in range(static_result.own_actions.size()):
		var action: ChessCoreAction = static_result.own_actions[index]
		var classification := ClassicCoreBackend.classify_quiescence(state, action)
		_record_quiescence_classification(classification)
		if int(classification.category) > QuiescencePolicy.Category.QUIET:
			forcing.append({
				"action": action, "category": classification.category,
				"priority": classification.priority, "reason": classification.reason,
				"index": index,
			})
			last_profile.quiescence_forcing_action_count += 1
			if state.occupant(action.target) != null: last_profile.quiescence_capture_action_count += 1
	last_profile.quiescence_classification_usec += Time.get_ticks_usec() - classification_started
	forcing.sort_custom(func(a: Dictionary, b: Dictionary):
		if int(a.category) != int(b.category): return int(a.category) > int(b.category)
		if not is_equal_approx(float(a.priority), float(b.priority)): return float(a.priority) > float(b.priority)
		return int(a.index) < int(b.index)
	)
	var unstable := not forcing.is_empty() or (_evaluation_context_forcing and _core_has_hanging_major(state))
	if not unstable:
		_record_evaluation(started, yielded_usec)
		return float(static_result.score)
	var best := float(static_result.score)
	if player.decision_trace.is_valid(): player.decision_trace.call(&"quiescence_extensions")
	for index in range(forcing.size()):
		# Stand pat is already an alternative in this max evaluator. Equality
		# suffices: even a better follow-up cannot lower this root's minimum.
		if ceiling != null and best >= ceiling.threshold:
			ceiling.omitted = forcing.size() - index
			ceiling.stand_pat = index == 0
			break
		if not _try_start_work_unit():
			_last_evaluation_complete = false
			_core_reply_clock_stop = _only_wall_deadline_reached()
			last_profile.quiescence_incomplete_count += 1
			_record_evaluation(started, yielded_usec)
			return best
		var entry := forcing[index]
		var resolve_started := Time.get_ticks_usec()
		if player.decision_trace.is_valid(): player.decision_trace.call(&"extension_resolve")
		var result := ClassicCoreBackend.resolve(state, ClassicCoreBackend.describe(entry.action), null, _assumptions)
		_record_phase(&"core_resolution_usec", resolve_started)
		last_profile.core_resolution_count += 1
		if result.status != ChessCoreStepResult.Status.COMPLETED:
			_last_evaluation_complete = false
			last_profile.core_runtime_failure_count += 1
			last_profile.quiescence_incomplete_count += 1
			_record_evaluation(started, yielded_usec)
			return best
		_record_core_policy_reactions(result)
		if exchange_line != null: exchange_line.observe(result.state)
		var static_started := Time.get_ticks_usec() if core_detailed_profiling_enabled else 0
		if player.decision_trace.is_valid(): player.decision_trace.call(&"extension_static")
		var continuation := ClassicCoreBackend.evaluate_static(result.state, player.controlled_color, true, not reduced_quiescence_evaluation, endgame_policy_enabled, endgame_technique_enabled, leaf_profile, compact_leaf_actions, attack_query_probe)
		if player.decision_trace.is_valid(): player.decision_trace.call(&"extension_bookkeeping")
		if core_detailed_profiling_enabled: last_profile.core_static_usec += Time.get_ticks_usec() - static_started
		last_profile.core_evaluation_count += 1
		if not reduced_quiescence_evaluation:
			last_profile.core_legal_generation_count += 2
			last_profile.legal_action_generation_count += 2
		best = maxf(best, float(continuation.score))
		last_profile.quiescence_node_count += 1
		if last_profile.quiescence_extension_order.size() < 64:
			last_profile.quiescence_extension_order.append({
				"reason": entry.reason, "category": entry.category,
				"action": ClassicCoreBackend.describe(entry.action),
			})
		yielded_usec += await _cooperate()
	_record_evaluation(started, yielded_usec)
	return best


func _core_has_hanging_major(state: ChessCoreState) -> bool:
	var batch := attack_query_probe.begin(state) if attack_query_probe != null else null
	for piece in state.pieces:
		if not piece.is_king() and _material_value_id(piece.type_id) >= 5.0 and ClassicCoreBackend.is_hanging(state, piece, batch):
			return true
	return false


func _material_value_id(type_id: StringName) -> float:
	return float(MATERIAL_VALUES.get(type_id, 1.0))


func _record_quiescence_classification(classification: Dictionary) -> void:
	match int(classification.category):
		QuiescencePolicy.Category.CRITICAL:
			last_profile.quiescence_critical_classification_count += 1
		QuiescencePolicy.Category.TACTICAL:
			last_profile.quiescence_tactical_classification_count += 1
		_:
			last_profile.quiescence_quiet_classification_count += 1
	var reason := StringName(classification.reason)
	var reasons: Dictionary = last_profile.quiescence_classification_reasons
	reasons[reason] = int(reasons.get(reason, 0)) + 1


func _is_immediate_quiescence_action(model: ChessBoardModel, action: ChessPrimaryAction) -> bool:
	var target: ModelPiece = model.board[action.target.x][action.target.y]
	if action.kind == ChessPrimaryAction.Kind.MOVE:
		return target != null and target.color != action.piece.color and not ArcherKingAiLayer.is_draw(model, action)
	if action.kind != ChessPrimaryAction.Kind.ACTIVE_ABILITY or not action.piece is KingPiece:
		return false
	var layer = KingAiRegistry.layer_for(action.piece.get_position_type_id())
	if layer == null:
		return false
	for effect in layer.describe_ability_action(model, action, TacticalMap.from_model(model).occupancy):
		if effect.certainty == DupreAbilityEffect.Certainty.CERTAIN and (effect.damage > 0 or effect.kind == DupreAbilityEffect.Kind.FORCED_MOVEMENT):
			return true
	return false


func _evaluate_dupre_static(model: ChessBoardModel, cached_actions: Dictionary = {}, tactical_detail := true, generate_actions := true) -> Dictionary:
	var started := Time.get_ticks_usec()
	var yielded_usec := 0
	var component_usec := 0
	if model.battle_over:
		var terminal := _evaluate_terminal(model)
		_record_evaluation(started)
		return {"score": terminal, "own_actions": [], "enemy_actions": [], "tactical_map": TacticalMap.from_model(model)}
	var enemy := model.get_other_color(player.controlled_color)
	var component_started := Time.get_ticks_usec()
	var score := 0.0
	for r in range(model.board.size()):
		for c in range(model.board[r].size()):
			var piece: ModelPiece = model.board[r][c]
			if piece == null or piece.coordinate != Vector2i(r, c): continue
			var sign_value := 1.0 if piece.color == player.controlled_color else -1.0
			if piece.is_king:
				score += sign_value * float(piece.current_hp) * 50.0
			else:
				var value := _material_value(piece) * 10.0
				var hp_ratio := float(piece.current_hp) / float(maxi(1, piece.max_hp))
				value -= value * 0.3 * (1.0 - hp_ratio)
				score += sign_value * value
	var material_usec := Time.get_ticks_usec() - component_started
	last_profile.evaluation_material_usec += material_usec
	component_usec += material_usec
	yielded_usec += await _cooperate()
	var own_actions: Array = cached_actions.get(player.controlled_color, [])
	if generate_actions and not cached_actions.has(player.controlled_color):
		component_started = Time.get_ticks_usec()
		own_actions = _collect_actions_for(model, player.controlled_color)
		var own_generation_usec := Time.get_ticks_usec() - component_started
		last_profile.evaluation_legal_generation_usec += own_generation_usec
		component_usec += own_generation_usec
		yielded_usec += await _cooperate()
	var enemy_actions: Array = cached_actions.get(enemy, [])
	if generate_actions and not cached_actions.has(enemy):
		component_started = Time.get_ticks_usec()
		enemy_actions = _collect_actions_for(model, enemy)
		var enemy_generation_usec := Time.get_ticks_usec() - component_started
		last_profile.evaluation_legal_generation_usec += enemy_generation_usec
		component_usec += enemy_generation_usec
		yielded_usec += await _cooperate()
	score += float(own_actions.size() - enemy_actions.size()) * 0.1
	component_started = Time.get_ticks_usec()
	var tactical := TacticalMap.from_model(model)
	if tactical_detail:
		for coordinate in tactical.occupancy:
			var piece = tactical.occupancy[coordinate]
			# Minor pieces are already valued by material and by the actual opponent
			# replies. Reserve the horizon penalty for majors to keep leaf evaluation
			# cheap enough for the authoritative simulator.
			if not piece is ModelPiece or piece.is_king or _material_value(piece) < 5.0:
				continue
			if tactical.is_hanging(piece):
				var penalty := _material_value(piece) * 4.0
				score += -penalty if piece.color == player.controlled_color else penalty
		score -= float(tactical.king_attackers(player.controlled_color).size()) * 25.0
		score += float(tactical.king_attackers(enemy).size()) * 25.0
	if generate_actions and _has_dupre_lethal_action(model, enemy_actions, player.controlled_color): score -= 500.0
	if generate_actions and _has_dupre_lethal_action(model, own_actions, enemy): score += 500.0
	var tactical_usec := Time.get_ticks_usec() - component_started
	last_profile.evaluation_tactical_usec += tactical_usec
	component_usec += tactical_usec
	component_started = Time.get_ticks_usec()
	var evaluated_layers := {}
	for color in [player.controlled_color, enemy]:
		var king: ModelPiece = model.get_king(color)
		if king != null and not evaluated_layers.has(king.get_position_type_id()):
			var layer = KingAiRegistry.layer_for(king.get_position_type_id())
			if layer != null:
				evaluated_layers[king.get_position_type_id()] = true
				score += float(layer.evaluation_bonus(model, player.controlled_color))
	var layer_usec := Time.get_ticks_usec() - component_started
	last_profile.evaluation_layer_usec += layer_usec
	component_usec += layer_usec
	var endgame := DupreEndgamePolicy.analyze_model(model, player.controlled_color, endgame_technique_enabled) if endgame_policy_enabled else DupreEndgamePolicy.middlegame_analysis()
	score += float(endgame.score)
	_record_endgame_evaluation(endgame)
	last_profile.evaluation_other_usec += maxi(0, Time.get_ticks_usec() - started - yielded_usec - component_usec)
	_record_evaluation(started, yielded_usec)
	return {"score": score, "own_actions": own_actions, "enemy_actions": enemy_actions, "tactical_map": tactical, "endgame": endgame}


func _has_hanging_major(tactical: DupreTacticalMap) -> bool:
	for coordinate in tactical.occupancy:
		var piece = tactical.occupancy[coordinate]
		if piece is ModelPiece and not piece.is_king and _material_value(piece) >= 5.0 and tactical.is_hanging(piece):
			return true
	return false


## Reserve before simulating a reply or tactical extension. The reply owns
## its unit throughout evaluation, including any nested extension attempts.
## Coverage and successful evaluations are recorded separately after settlement.
func _try_start_work_unit() -> bool:
	if _budget_exhausted(): return false
	last_profile.work_units_started += 1
	return true


func _budget_exhausted() -> bool:
	return _dupre_work_limit_reached() or _wall_deadline_reached()


func _dupre_work_limit_reached() -> bool:
	return max_reply_leaves >= 0 and int(last_profile.work_units_started) >= max_reply_leaves


func _wall_deadline_reached() -> bool:
	return think_budget_msec >= 0 and Time.get_ticks_usec() - _search_started_usec >= think_budget_msec * 1000


## Only called at a core quiescence budget checkpoint, never to infer the
## cause after a failed resolve. If both limits bound the search, fail closed.
func _only_wall_deadline_reached() -> bool:
	return _wall_deadline_reached() and not _dupre_work_limit_reached()


func choose_reaction_target(model: ChessBoardModel, calling_piece: ModelPiece, action_type: String, event_data, targets: Array):
	if targets.is_empty():
		return null
	if action_type == "split" and calling_piece is SlimeKing:
		var state := model.copy_pending_choice_state()
		if state == null or state.pending_choice.kind != &"split" or state.pending_choice.piece_id != calling_piece.piece_id:
			return null
		return SlimeSplitPolicy.choose(state, state.pending_choice, targets)
	var layer = KingAiRegistry.layer_for(calling_piece.get_position_type_id())
	if layer == null:
		return null
	var tactical := TacticalMap.from_model(model)
	var best_target = null
	var best_score := -INF
	for target in targets:
		if not target is Vector2i:
			continue
		var score := float(layer.reaction_target_score(model, calling_piece, action_type, event_data, target, calling_piece.color, tactical))
		if score > best_score:
			best_score = score
			best_target = target
	return best_target


func choose_movement_type_grant(model: ChessBoardModel, king: QuarterlyInitiativeKing, target: ModelPiece, options: Array[StringName]):
	# During the actual prompt analysis_actions() is empty by design. Use
	# the same geometry as search, without clearing a live pending choice.
	if model._classic_core_bridge != null and model._classic_core_bridge.active:
		var state: ChessCoreState = model._classic_core_bridge.state
		var pending := state.pending_choice
		if pending != null and pending.kind == &"movement_type_grant" and pending.piece_id == king.piece_id and pending.target_piece_id == target.piece_id:
			var grant = ClassicCoreBackend.policy_option(state, pending)
			if grant in options: return grant
	var layer = KingAiRegistry.layer_for(king.get_position_type_id())
	if layer == null:
		return null
	var choice: StringName = layer.choose_movement_type_grant(model, king, target, options)
	return choice if choice != &"" else null


func _execute_dupre_descriptor(simulation: ChessBoardModel, descriptor: Dictionary) -> Dictionary:
	# Keep the promotion observer connected through nested reactions. LeMay's
	# primary-action resolver disconnects before a forced release can promote.
	var evidence := _assumptions
	var streams: Dictionary = simulation.capture_random_states() if evidence != null else {}
	var progress := {"primary_done": false, "promoted": false}
	var promotion := func(pawn: ModelPiece, options: Array[StringName]):
		progress.promoted = true
		if evidence != null: evidence.choice(&"promotion", pawn.color, options.size())
		if progress.primary_done and &"queen" in options:
			simulation.call_deferred("submit_promotion_selection", &"queen")
	simulation.promotion_selection_requested.connect(promotion)
	var result := await _settle_model_action(simulation, descriptor, progress)
	simulation.promotion_selection_requested.disconnect(promotion)
	# A deferred promotion can resume the simulation inside its own signal.
	if progress.promoted: await player.get_tree().process_frame
	if evidence != null and result.status == ExecutionStatus.COMPLETED:
		evidence.observe_streams(streams, simulation.capture_random_states())
	return result


func _settle_model_action(simulation: ChessBoardModel, descriptor: Dictionary, progress: Dictionary) -> Dictionary:
	var descriptor_piece: ModelPiece = simulation.find_piece_by_id(descriptor.piece_id)
	var secondary_selection_expected: bool = int(descriptor.kind) == ChessPrimaryAction.Kind.ACTIVE_ABILITY and descriptor_piece is QuarterlyInitiativeKing
	var secondary_resolver := func(king: QuarterlyInitiativeKing, target: ModelPiece, options: Array[StringName]):
		if _assumptions != null: _assumptions.choice(&"movement_type_grant", king.color, options.size())
		var choice = choose_movement_type_grant(simulation, king, target, options)
		if choice is StringName and choice in options:
			simulation.call_deferred("submit_movement_type_grant", choice)
	simulation.movement_type_selection_requested.connect(secondary_resolver)
	var accepted := await super._execute_descriptor(simulation, descriptor)
	progress.primary_done = true
	if simulation.movement_type_selection_requested.is_connected(secondary_resolver):
		simulation.movement_type_selection_requested.disconnect(secondary_resolver)
	# The model's awaited action resumes inside the deferred signal submitter.
	# Leave that call stack before callers are allowed to destroy the simulation.
	if secondary_selection_expected:
		await player.get_tree().process_frame
	if not accepted:
		return {"status": ExecutionStatus.INVALID, "policy_reactions": 0}
	var reaction_count := 0
	while simulation.has_pending_reaction():
		# A required reaction finishes the admitted action, even on the last unit.
		if _wall_deadline_reached():
			return {"status": ExecutionStatus.INCOMPLETE, "policy_reactions": reaction_count}
		var pending := simulation.get_pending_reaction()
		var calling_piece: ModelPiece = pending.get("calling_piece")
		var targets: Array = pending.get("targets", [])
		if not is_instance_valid(calling_piece) or targets.is_empty():
			return {"status": ExecutionStatus.INVALID, "policy_reactions": reaction_count}
		if _assumptions != null:
			_assumptions.choice(StringName(pending.action_type), calling_piece.color, targets.size())
		var target = choose_reaction_target(simulation, calling_piece, String(pending.get("action_type", "")), pending.get("event_data"), targets)
		if not target is Vector2i or target not in targets:
			return {"status": ExecutionStatus.INVALID, "policy_reactions": reaction_count}
		if not await simulation.submit_reaction_selection(target):
			return {"status": ExecutionStatus.INVALID, "policy_reactions": reaction_count}
		reaction_count += 1
		last_profile.policy_reactions_resolved += 1
		if calling_piece.color == player.controlled_color:
			last_profile.own_policy_reactions_resolved += 1
		else:
			last_profile.opponent_policy_reactions_resolved += 1
		await _cooperate()
	if not simulation.is_settled():
		return {"status": ExecutionStatus.INVALID, "policy_reactions": reaction_count}
	return {"status": ExecutionStatus.COMPLETED, "policy_reactions": reaction_count}


func _record_first_completion() -> void:
	if int(last_profile.get("time_to_first_completed_usec", -1)) < 0:
		last_profile.time_to_first_completed_usec = Time.get_ticks_usec() - _search_started_usec


## Search owns its snapshot. Siblings start with the same public scenario and
## advance it within each line. Never give a simulation the live replay stream.
func _search_position() -> ChessPosition:
	var position: ChessPosition = player.model.capture_position()
	position.random_states.clear()
	for stream in [&"archer_volley", &"lunacy", &"wraith_curse_mark"]:
		var key := "dupre-v1/%s/%s/%d" % [stream, position.current_turn, position.global_turn_number]
		position.random_states[stream] = ClassicChessCore.seeded_random_state(key.hash())
	last_profile["chance_policy"] = &"public_sample_v1"
	return position


func _configure_simulation_backend(position: ChessPosition) -> void:
	_core_root_state = null
	_core_metrics = null
	_active_simulation_backend = SimulationBackend.MODEL
	last_profile.simulation_backend_requested = SimulationBackend.keys()[simulation_backend].to_lower()
	last_profile.simulation_backend = &"model"
	last_profile.simulation_backend_fallback_reason = &"forced_model" if simulation_backend == SimulationBackend.MODEL else &""
	# Fool has always required the pure rules path, including in mixed games.
	if simulation_backend == SimulationBackend.MODEL and position.fool_captures.is_empty(): return
	var started := Time.get_ticks_usec()
	var imported := ClassicChessCore.import_position(position)
	last_profile.core_import_count += 1
	last_profile.core_import_usec += Time.get_ticks_usec() - started
	if not imported.ok:
		last_profile.simulation_backend_fallback_reason = &"unsupported_position"
		last_profile.simulation_backend_fallback_detail = String(imported.get("error", ""))
		return
	_core_root_state = imported.state
	_core_metrics = ChessCorePerformanceMetrics.new()
	_core_metrics.detailed_analysis_enabled = core_detailed_profiling_enabled
	_core_root_state.performance_metrics = _core_metrics
	_active_simulation_backend = SimulationBackend.CLASSIC_CORE
	last_profile.simulation_backend = &"classic_core"
	last_profile.simulation_backend_fallback_reason = &""


func _finish_profile() -> void:
	_assumptions = null
	last_profile["covered_reply_count"] = (int(last_profile.screened_reply_count)
		+ int(last_profile.exhaustive_quiet_reply_count) + int(last_profile.get("fool_reply_count", 0)))
	last_profile["exact_reply_score_count"] = last_profile.covered_reply_count - last_profile.bounded_reply_count
	_sync_core_metrics_profile()
	super._finish_profile()


func _sync_core_metrics_profile() -> void:
	if _core_metrics == null:
		return
	var metrics := _core_metrics.snapshot()
	for key in metrics:
		last_profile[key] = metrics[key]


func reset_session(_reason: StringName = &"reset") -> void:
	opening_session.reset()
	# A reset makes the next valid position eligible for a fresh family.  The
	# reason is intentionally not an exit state, which would permanently suppress
	# reinitialization after sandbox position replacement.
	_pending_book_action.clear()
	previous_own_actions.clear()
	position_history.clear()
	_tactical_map = null


func capture_debug_state() -> Dictionary:
	return {
		"candidate_limit": candidate_limit, "max_book_moves": max_book_moves, "quiescence_enabled": quiescence_enabled,
		"think_budget_msec": think_budget_msec, "max_reply_leaves": max_reply_leaves,
		"previous_own_actions": previous_own_actions.duplicate(true),
		"position_history": position_history.snapshot(),
		"opening": {
			"active": opening_session.active, "family": String(opening_session.selected_family_id), "node_id": opening_session.node_id,
			"book_moves_played": opening_session.book_moves_played, "own_actions_played": opening_session.own_actions_played,
			"started_global_turn": opening_session.started_global_turn, "deviated": opening_session.deviated,
			"exit_reason": String(opening_session.exit_reason), "last_observed_enemy_move": opening_session.last_observed_enemy_move,
		},
	}


func on_action_executed(action: ChessPrimaryAction, origin: Vector2i) -> void:
	_remember_action(action, origin)
	if not opening_session.active:
		_pending_book_action.clear()
		return
	opening_session.own_actions_played += 1
	if not _pending_book_action.is_empty() and _descriptor_matches_executed_action(_pending_book_action, action, origin):
		opening_session.book_moves_played += 1
		if not opening_session.deviated:
			_advance_node_for_descriptor(_pending_book_action)
		if opening_session.book_moves_played >= max_book_moves:
			opening_session.leave(&"move_limit")
	_pending_book_action.clear()
	_expire_opening_session()


func on_position_settled(position: ChessPosition) -> void:
	position_history.observe_position(position)


func _begin_book_profile() -> void:
	_assumptions = null
	last_profile["work_units_started"] = 0
	last_profile["simulation_backend_requested"] = SimulationBackend.keys()[simulation_backend].to_lower()
	last_profile["simulation_backend"] = &"book_fast_path"
	last_profile["simulation_backend_fallback_reason"] = &""
	last_profile["simulation_backend_fallback_detail"] = ""
	last_profile["core_import_count"] = 0
	last_profile["core_import_usec"] = 0
	last_profile["core_resolution_count"] = 0
	last_profile["core_resolution_usec"] = 0
	last_profile["core_static_usec"] = 0
	last_profile["core_legal_generation_count"] = 0
	last_profile["core_evaluation_count"] = 0
	last_profile["core_runtime_failure_count"] = 0
	last_profile["state_copy_count"] = 0
	last_profile["state_copy_usec"] = 0
	last_profile["average_state_copy_usec"] = 0.0
	last_profile["maximum_state_copy_usec"] = 0
	last_profile["silent_event_count"] = 0
	last_profile["resolution_by_action_kind"] = {}
	last_profile["resolution_by_king_type"] = {}
	last_profile["endgame_policy_enabled"] = endgame_policy_enabled
	last_profile["endgame_technique_enabled"] = endgame_technique_enabled
	last_profile["endgame_weight"] = 0.0
	last_profile["endgame_phase"] = &"middlegame"
	last_profile["endgame_material_balance"] = 0.0
	last_profile["endgame_friendly_passed_pawns"] = 0
	last_profile["endgame_enemy_passed_pawns"] = 0
	last_profile["endgame_friendly_fastest_promotion_plies"] = -1
	last_profile["endgame_enemy_fastest_promotion_plies"] = -1
	last_profile["endgame_blocked_passed_pawns"] = 0
	last_profile["endgame_promotion_race_score"] = 0.0
	last_profile["endgame_king_escort_score"] = 0.0
	last_profile["endgame_rook_technique_score"] = 0.0
	last_profile["endgame_policy_usec"] = 0
	last_profile["endgame_evaluation_usec"] = 0
	last_profile["endgame_evaluation_count"] = 0
	last_profile["endgame_cache_hits"] = 0
	last_profile["endgame_policy_candidate_count"] = 0
	last_profile["opening_book_hit"] = false
	last_profile["opening_book_fallback"] = false
	last_profile["opening_book_override"] = false
	last_profile["opening_book_active"] = false
	last_profile["opening_family"] = &""
	last_profile["opening_book_moves_played"] = 0
	last_profile["opening_exit_reason"] = &""
	last_profile["opening_ability_override_reason"] = &""
	last_profile["opening_book_load_usec"] = 0
	last_profile["opening_book_data_bytes"] = 0
	last_profile["opening_book_family_count"] = 0
	last_profile["opening_book_posture_rejection"] = &""
	last_profile["tactical_map_build_usec"] = 0
	last_profile["tactical_map_direct_attack_calls"] = 0
	last_profile["tactical_projection_count"] = 0
	last_profile["tactical_incremental_recalculations"] = 0
	last_profile["tactical_projection_attack_calls"] = 0
	last_profile["tactical_projection_usec"] = 0
	last_profile["mandatory_candidate_count"] = 0
	last_profile["king_safety_candidates_retained"] = 0
	last_profile["king_safety_candidates_deferred"] = 0
	last_profile["strategic_ability_candidates_retained"] = 0
	last_profile["strategic_ability_candidates_deferred"] = 0
	last_profile["selected_candidate_reason"] = &""
	last_profile["selected_survivable_king_counterattack"] = false
	last_profile["countercapture_extra_replies"] = 0
	last_profile["fallback_classification_usec"] = 0
	last_profile["selected_fallback_risk"] = FallbackRisk.UNCERTAIN
	last_profile["selected_forcing_coverage_complete"] = false
	last_profile["selected_known_loss"] = 0.0
	last_profile["selected_repetition_count"] = 0
	last_profile["selected_repetition_penalty"] = 0.0
	last_profile["repetition_signature_usec"] = 0
	last_profile["repeated_root_candidate_count"] = 0
	last_profile["screened_reply_count"] = 0
	last_profile["reused_screened_reply_count"] = 0
	last_profile["exhaustive_quiet_reply_count"] = 0
	last_profile["screen_pruned_candidates"] = 0
	last_profile["refuted_root_candidates"] = 0
	last_profile["refuted_outstanding_replies"] = 0
	last_profile["retained_turn_candidates"] = 0
	last_profile["winning_continuation_candidates"] = 0
	last_profile["winning_outstanding_replies"] = 0
	last_profile["selected_next_actor"] = ""
	last_profile["quiescence_node_count"] = 0
	last_profile["quiescence_bounds_enabled"] = quiescence_bounds_enabled
	last_profile["bounded_reply_count"] = 0
	last_profile["omitted_quiescence_extensions"] = 0
	last_profile["quiescence_incomplete_count"] = 0
	last_profile["forcing_reply_count"] = 0
	last_profile["quiet_reply_count"] = 0
	last_profile["screening_usec"] = 0
	last_profile["exhaustive_verification_usec"] = 0
	last_profile["time_to_first_completed_usec"] = -1
	last_profile["forcing_ability_retained"] = 0
	last_profile["forcing_ability_deferred"] = 0
	last_profile["policy_reactions_resolved"] = 0
	last_profile["own_policy_reactions_resolved"] = 0
	last_profile["opponent_policy_reactions_resolved"] = 0
	last_profile["selected_policy_reactions"] = 0
	last_profile["conditional_verification"] = false
	last_profile["danger_class"] = &"quiet"
	last_profile["material_obligation_count"] = 0
	last_profile["ability_obligation_count"] = 0
	last_profile["scheduled_hazard_obligation_count"] = 0
	last_profile["ability_threat_current_count"] = 0
	last_profile["ability_threat_next_turn_count"] = 0
	last_profile["ability_threat_query_count"] = 0
	last_profile["ability_threat_query_usec"] = 0
	last_profile["ability_effect_collection_count"] = 0
	last_profile["ability_effect_collection_usec"] = 0
	last_profile["ability_effect_cache_hits"] = 0
	last_profile["ability_effect_count"] = 0
	last_profile["ability_action_effect_collection_count"] = 0
	last_profile["ability_action_effect_collection_usec"] = 0
	last_profile["policy_ranking_usec"] = 0
	last_profile["candidate_selection_usec"] = 0
	last_profile["policy_component_metrics"] = {}
	last_profile["candidate_component_metrics"] = {}
	last_profile["reply_ordering_usec"] = 0
	last_profile["quiescence_forcing_action_count"] = 0
	last_profile["quiescence_ability_action_count"] = 0
	last_profile["quiescence_capture_action_count"] = 0
	last_profile["quiescence_classification_usec"] = 0
	last_profile["quiescence_critical_classification_count"] = 0
	last_profile["quiescence_tactical_classification_count"] = 0
	last_profile["quiescence_quiet_classification_count"] = 0
	last_profile["quiescence_classification_reasons"] = {}
	last_profile["quiescence_extension_order"] = []
	last_profile["incumbent_completion_attempted"] = false
	last_profile["incumbent_completion_succeeded"] = false
	last_profile["evaluation_material_usec"] = 0
	last_profile["evaluation_legal_generation_usec"] = 0
	last_profile["evaluation_tactical_usec"] = 0
	last_profile["evaluation_layer_usec"] = 0
	last_profile["evaluation_other_usec"] = 0
	last_profile["ability_effect_candidates"] = 0
	last_profile["ability_verification_candidates"] = 0
	last_profile["selected_ability_effects"] = []
	last_profile["selected_ability_requires_verification"] = false
	last_profile["obligation_response_count"] = 0
	last_profile["exchange_analysis_calls"] = 0
	last_profile["exchange_analysis_usec"] = 0
	last_profile["exchange_high_confidence"] = 0
	last_profile["exchange_medium_confidence"] = 0
	last_profile["exchange_low_confidence"] = 0
	last_profile["terminal_win_early_stop"] = false
	last_profile["prepared_root_candidates"] = 0
	last_profile["breadth_screen_rounds"] = 0
	last_profile["breadth_completion_rounds"] = 0
	last_profile["timeout_fallback_source"] = &""
	last_profile["archer_draw_candidate_count"] = 0
	last_profile["archer_volley_candidate_count"] = 0
	last_profile["archer_recovery_candidate_count"] = 0
	last_profile["archer_denial_candidate_count"] = 0
	last_profile["selected_archer_context"] = &""


func _ensure_opening_session() -> void:
	if opening_session.active or opening_session.exit_reason != &"not_started":
		return
	if max_book_moves <= 0:
		opening_session.leave(&"disabled")
		return
	if not _is_compatible_opening_position():
		opening_session.leave(&"incompatible_position")
		return
	var families: Array[Dictionary] = OpeningBook.families()
	if families.is_empty():
		opening_session.leave(&"book_data_unavailable")
		return
	var eligible: Array[Dictionary] = []
	eligible.assign(families)
	var initial_node := 0
	var last := _last_move_descriptor()
	if player.controlled_color == "black" and not last.is_empty() and last.color == "white":
		eligible.clear()
		for family in families:
			if OpeningBook.matching_child_node(StringName(family.id), 0, last) >= 0: eligible.append(family)
		if eligible.is_empty(): eligible.assign(families)
	var selected: Dictionary = eligible[player.rng.randi_range(0, eligible.size() - 1)]
	if player.controlled_color == "black" and not last.is_empty() and last.color == "white":
		initial_node = OpeningBook.matching_child_node(StringName(selected.id), 0, last)
	opening_session.begin(StringName(selected.id), player.model.global_turn_number, maxi(initial_node, 0))
	if player.controlled_color == "black" and initial_node < 0:
		opening_session.deviated = true
	if not last.is_empty() and last.color != player.controlled_color:
		opening_session.last_observed_enemy_move = _descriptor_key(last)


func _try_opening_book(actions: Array[ChessPrimaryAction], policy: DuprePolicy):
	if not opening_session.active:
		_populate_book_profile()
		return null
	_expire_opening_session()
	if not opening_session.active:
		_populate_book_profile()
		return null
	_sync_opponent_move()
	if _has_mandatory_override(actions, policy):
		last_profile.opening_book_override = true
		last_profile.opening_book_fallback = true
		_populate_book_profile()
		return null
	var matches: Array[ChessPrimaryAction] = []
	var unsafe_book_match := false
	var losing_recovery := false
	var descriptors := _current_book_descriptors()
	# This batch is either recognized children or family-wide recovery moves.
	# Even if theory has simply run out of children, recovery is not a line.
	if not descriptors.is_empty() and int(descriptors[0].node) < 0 and policy.has_pawn_attack_on_minor():
		opening_session.leave(&"recovery_pawn_attacks_minor")
		last_profile.opening_book_fallback = true
		_populate_book_profile()
		return null
	for descriptor in descriptors:
		for action in actions:
			if not _descriptor_matches_action(descriptor, action) or not player._is_acceptable_primary_action(action):
				continue
			var own_layer = KingAiRegistry.layer_for(action.piece.get_position_type_id()) if action.piece is KingPiece else null
			if own_layer != null and not own_layer.accepts_opening_book_action(player.model, action):
				last_profile["opening_book_posture_rejection"] = &"frontline_castle"
				continue
			var assessment: Dictionary = policy.action_effect_assessment(action) if policy.action_may_have_effects(action) else {}
			if (bool(assessment.get("requires_verification", false)) and bool(assessment.get("high_impact", false))) or policy.creates_new_ability_emergency(action):
				unsafe_book_match = true
				continue
			if policy.creates_new_king_threat(action) or policy.newly_exposed_undefended_value(action) > 0.0 or policy.score(action) < -2.0 or action in matches:
				continue
			# Recovery descriptors have no child in the matched line. Development
			# bonuses should not fast-play a bishop for a pawn on an unfamiliar board.
			if int(descriptor.node) < 0 and policy.losing_quiet_recovery(action):
				losing_recovery = true
				continue
			matches.append(action)
	if matches.is_empty():
		if unsafe_book_match:
			last_profile.opening_book_override = true
			last_profile.opening_book_fallback = true
			last_profile.opening_ability_override_reason = &"uncertain_or_new_ability_danger"
			_populate_book_profile()
			return null
		opening_session.leave(&"unsafe_recovery_exchange" if losing_recovery else &"no_legal_continuation")
		last_profile.opening_book_fallback = true
		_populate_book_profile()
		return null
	var selected: ChessPrimaryAction = matches[player.rng.randi_range(0, matches.size() - 1)]
	_pending_book_action = _action_descriptor(selected)
	last_profile.opening_book_hit = true
	last_profile.selected_status = &"book_fast_path"
	last_profile.selected_candidate_reason = &"opening_book"
	_populate_book_profile()
	var plan := ChessAiPlan.new(selected)
	plan.brain_id = &"dupre"
	plan.score = policy.score(selected)
	_populate_policy_profile(policy)
	plan.analyzed_leaf_count = 0
	_finish_profile()
	plan.search_profile = get_last_profile()
	for match_action in matches.slice(0, mini(12, matches.size())):
		plan.candidates.append({"action": ActionCodec.describe(match_action), "score": policy.score(match_action), "status": "book", "reason": "opening_book"})
	return plan


## In mixed and mirror matches the normal royal-target shortlist is unsound.
## Keep every legal route, including distinct jumps with the same endpoint.
func _choose_fool_match(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
	_configure_simulation_backend(_search_position())
	if _core_root_state == null:
		_finish_profile()
		return null
	last_profile["fool_reply_count"] = 0
	last_profile["policy_candidate_count"] = actions.size()
	last_profile["unverified_selection"] = false
	_fallback_reference_score = _evaluate_fool_state(_core_root_state)
	var records: Array[Dictionary] = []
	for action in actions:
		records.append(_new_candidate_record({"action":action, "index":records.size(),
			"policy":0.0, "candidate_reason":&"fool"}))

	# Preparing a legal root costs time but no reply units. A zero reply
	# allowance still admits a settled immediate win and a static fallback.
	var best := -INF
	if player.decision_trace.is_valid(): player.decision_trace.call(&"root_preparation")
	for record in records:
		if _wall_deadline_reached(): break
		await _prepare_core_candidate(record)
		if not _search_is_current(): return null
		if record.screen_status == ScreenStatus.EXACT and record.assumptions.samples.is_empty():
			best = maxf(best, record.score)
			if best >= 1000000.0 and alpha_beta_enabled:
				last_profile.terminal_win_early_stop = true
				break

	# Complete one alternative before moving to the next. Only a finished
	# minimum or maximum can become the incumbent. Try shorter ties first.
	var pending := records.filter(func(r: Dictionary): return r.screen_status == ScreenStatus.READY)
	pending.sort_custom(func(a: Dictionary, b: Dictionary):
		if a.policy != b.policy: return a.policy > b.policy
		if a.replies.size() != b.replies.size(): return a.replies.size() < b.replies.size()
		return a.candidate_index < b.candidate_index)
	if player.decision_trace.is_valid(): player.decision_trace.call(&"reply_search")
	for record in pending:
		if _budget_exhausted() or (best >= 1000000.0 and alpha_beta_enabled): break
		while record.screen_status == ScreenStatus.READY:
			if not await _advance_candidate_reply(record, false, best): break
			if not _search_is_current(): return null
		if record.screen_status in [ScreenStatus.EXACT, ScreenStatus.WON] and record.assumptions.samples.is_empty():
			best = maxf(best, record.score)
		elif record.screen_status == ScreenStatus.READY:
			record.screen_status = ScreenStatus.INCOMPLETE
			record.phase = &"incomplete"
	return _finish_candidate_search(records, records, true)


func _prepare_fool_replies(record: Dictionary, child: ChessCoreState) -> void:
	# The child value orders roots. A mandatory reply cannot be replaced by
	# standing still. _set_reply_actor supplied +INF (opponent) or -INF (us).
	record.policy = _evaluate_fool_state(child)
	record.adjusted_policy = record.policy
	record.phase = &"preparation_interrupted"
	if _budget_exhausted(): return
	if player.decision_trace.is_valid(): player.decision_trace.call(&"root_reply_generation")
	if _wall_deadline_reached(): return
	var started := Time.get_ticks_usec()
	var actions := ClassicChessCore.legal_actions(child, child.current_turn)
	_record_core_legal_generation(started)
	if actions.is_empty():
		# The core settles forced passes, elimination and immobility itself.
		# Never silently treat a missing decision as a static leaf.
		record.screen_status = ScreenStatus.INVALID
		record.phase = &"invalid"
		last_profile.core_runtime_failure_count += 1
		return
	for action in actions:
		var reply := ClassicCoreBackend.describe(action)
		reply["forcing"] = false # No conventional forcing/quiet screen in Fool.
		record.replies.append(reply)
	record["child_state"] = child
	record.screen_status = ScreenStatus.READY
	record.phase = &"prepared"
	last_profile.total_available_replies += record.replies.size()
	last_profile.prepared_root_candidates += 1


func _evaluate_fool_state(state: ChessCoreState) -> float:
	var started := Time.get_ticks_usec()
	var value := _fool_position_score(state, player.controlled_color)
	last_profile.core_evaluation_count += 1
	_record_evaluation(started)
	return value


static func _fool_fallback(records: Array[Dictionary]) -> Dictionary:
	# Use the settled position's static value only. Neither an optimistic
	# partial minimum nor a disappointing optional continuation is exact.
	var best := {}
	var unexamined := {}
	var refuted := {}
	for record in records:
		if record.screen_status in [ScreenStatus.INVALID, ScreenStatus.PRUNED]: continue
		if record.screen_status == ScreenStatus.REFUTED:
			if refuted.is_empty(): refuted = record
		elif record.phase == &"not_prepared":
			if unexamined.is_empty(): unexamined = record
		elif best.is_empty() or record.policy > best.policy:
			best = record
	if not best.is_empty(): return best
	if not unexamined.is_empty(): return unexamined
	return refuted


func _fool_position_score(state: ChessCoreState, side: String) -> float:
	if state.battle_over: return ClassicCoreBackend.terminal_score(state, side)
	var score := 0.0
	for piece in state.pieces:
		var value := float(ClassicCoreBackend.MATERIAL_VALUES.get(piece.type_id, 1.0))
		if piece.is_king(): value = 8.0 * piece.current_hp
		if piece.type_id == &"checker":
			var advancement := 7 - piece.coordinate.x if piece.color == "white" else piece.coordinate.x
			value = 5.0 if piece.custom_state.get("crowned", false) else 3.0 + advancement * 0.12
		score += value if piece.color == side else -value
	if state.fool_captures.size() == 1:
		var fool := String(state.fool_captures.keys()[0])
		score += float(state.fool_captures[fool]) * (8.0 if fool == side else -8.0)
	return score


func _has_mandatory_override(actions: Array[ChessPrimaryAction], policy: DuprePolicy = null) -> bool:
	for action in actions:
		if player._is_acceptable_primary_action(action) and _is_dupre_immediate_win(action): return true
	for action in actions:
		if player._is_acceptable_primary_action(action) and _is_direct_king_attack(action): return true
	var king: ModelPiece = player.model.get_king(player.controlled_color)
	if king == null: return true
	if player._king_threat_count(king, king.coordinate, player._current_board_state()) > 0: return true
	if policy == null:
		policy = DuprePolicy.new(player, previous_own_actions, _tactical_map, endgame_policy_enabled, endgame_technique_enabled, policy_detailed_profiling_enabled)
	for obligation in policy.ability_obligations(1):
		var threatened: ModelPiece = obligation.piece
		if threatened.is_king or _material_value(threatened) >= 3.0:
			last_profile.opening_ability_override_reason = &"certain_ability_threat"
			return true
	for obligation in policy.scheduled_hazard_obligations(1):
		if obligation.piece.is_king or _material_value(obligation.piece) >= 3.0:
			last_profile.opening_ability_override_reason = &"imminent_scheduled_hazard"
			return true
	for row in player.model.board:
		for piece in row:
			if piece == null or piece.color != player.controlled_color:
				continue
			if policy.is_valuable_piece_threatened(piece):
				return true
	# Scan the whole action set for explicit strategic obligations before the
	# broader high-impact gate, whose legal-action order is not strategic order.
	for action in actions:
		if not player._is_acceptable_primary_action(action):
			continue
		var strategic_assessment: Dictionary = policy.action_effect_assessment(action) if policy.action_may_have_effects(action) else {}
		if int(strategic_assessment.get("strategic_priority", 0)) > 0:
			last_profile.opening_ability_override_reason = StringName(strategic_assessment.get("strategic_reason", &"strategic_ability_action"))
			return true
	for action in actions:
		if not player._is_acceptable_primary_action(action):
			continue
		var assessment: Dictionary = policy.action_effect_assessment(action) if policy.action_may_have_effects(action) else {}
		# Conditional attacks from a disposable pawn alone do not interrupt theory.
		if NecromancerKingAiLayer.is_summon(action) and not assessment.get("forcing", false): continue
		if bool(assessment.get("high_impact", false)):
			last_profile.opening_ability_override_reason = &"high_impact_ability_action"
			return true
		if (
			action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY
			and player._is_acceptable_primary_action(action)
			and (_layer_action_is_forcing(player.model, action, player.controlled_color) or policy.score(action) >= 8.0)
		):
			return true
	return false


func _sync_opponent_move() -> void:
	var descriptor := _last_move_descriptor()
	if descriptor.is_empty() or descriptor.color == player.controlled_color: return
	var key := _descriptor_key(descriptor)
	if key == opening_session.last_observed_enemy_move: return
	opening_session.last_observed_enemy_move = key
	if opening_session.deviated: return
	var matching_node := OpeningBook.matching_child_node(opening_session.selected_family_id, opening_session.node_id, descriptor)
	if matching_node < 0:
		opening_session.deviated = true
		return
	opening_session.node_id = matching_node


func _current_book_descriptors() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	var keys := {}
	if not opening_session.deviated:
		for descriptor in OpeningBook.child_descriptors(opening_session.selected_family_id, opening_session.node_id, player.controlled_color):
			_append_descriptor(result, keys, descriptor)
	if not result.is_empty(): return result
	for descriptor in OpeningBook.recovery_descriptors(opening_session.selected_family_id, player.controlled_color, opening_session.book_moves_played):
		_append_descriptor(result, keys, descriptor)
	return result


func _append_descriptor(result: Array[Dictionary], keys: Dictionary, descriptor: Dictionary) -> void:
	var key := _descriptor_key(descriptor)
	if keys.has(key): return
	keys[key] = true
	result.append(descriptor)


func _advance_node_for_descriptor(descriptor: Dictionary) -> void:
	var matching_node := OpeningBook.matching_child_node(opening_session.selected_family_id, opening_session.node_id, descriptor)
	if matching_node < 0:
		opening_session.deviated = true
		return
	opening_session.node_id = matching_node


func _is_compatible_opening_position() -> bool:
	if player.model.board.size() != 8 or player.model.board[0].size() != 8: return false
	for color in ["white", "black"]:
		var king: ModelPiece = player.model.get_king(color)
		if king == null: return false
		var layer = KingAiRegistry.layer_for(king.get_position_type_id())
		if layer == null or not layer.allows_traditional_opening(): return false
		var counts := {&"pawn": 0, &"knight": 0, &"bishop": 0, &"rook": 0, &"queen": 0}
		for row in player.model.board:
			for piece in row:
				if piece != null and piece.color == color and counts.has(piece.get_position_type_id()): counts[piece.get_position_type_id()] += 1
		if counts[&"pawn"] < 8 or counts[&"knight"] < 2 or counts[&"bishop"] < 2 or counts[&"rook"] < 2 or counts[&"queen"] < 1: return false
	return true


func _expire_opening_session() -> void:
	if not opening_session.active: return
	if opening_session.book_moves_played >= max_book_moves: opening_session.leave(&"move_limit")
	elif opening_session.own_actions_played >= maxi(max_book_moves * 2, 8): opening_session.leave(&"own_action_expiry")
	elif player.model.global_turn_number - opening_session.started_global_turn >= maxi(max_book_moves * 3, 10): opening_session.leave(&"turn_expiry")


func _populate_book_profile() -> void:
	last_profile.opening_book_active = opening_session.active
	last_profile.opening_family = opening_session.selected_family_id
	last_profile.opening_book_moves_played = opening_session.book_moves_played
	last_profile.opening_exit_reason = opening_session.exit_reason


func _last_move_descriptor() -> Dictionary:
	var last: Dictionary = player.model.last_move
	var piece: ModelPiece = last.get("piece")
	if piece == null or not is_instance_valid(piece): return {}
	return {"kind": ChessPrimaryAction.Kind.MOVE, "color": piece.color, "piece": _opening_piece_type(piece), "from": last.get("from"), "to": last.get("to"), "path": [last.get("to")]}


func _action_descriptor(action: ChessPrimaryAction) -> Dictionary:
	return {"kind": action.kind, "color": action.piece.color, "piece": _opening_piece_type(action.piece), "from": action.piece.coordinate, "to": action.target, "path": action.path.duplicate()}


func _descriptor_matches_action(descriptor: Dictionary, action: ChessPrimaryAction) -> bool:
	return int(descriptor.kind) == action.kind and descriptor.color == action.piece.color and StringName(descriptor.piece) == _opening_piece_type(action.piece) and descriptor.from == action.piece.coordinate and descriptor.to == action.target and descriptor.get("path", [descriptor.to]) == action.path


func _descriptor_matches_executed_action(descriptor: Dictionary, action: ChessPrimaryAction, origin: Vector2i) -> bool:
	return int(descriptor.kind) == action.kind and descriptor.color == action.piece.color and StringName(descriptor.piece) == _opening_piece_type(action.piece) and descriptor.from == origin and descriptor.to == action.target and descriptor.get("path", [descriptor.to]) == action.path


func _descriptor_key(descriptor: Dictionary) -> String:
	return "%s|%s|%s|%s|%s|%s" % [descriptor.get("kind", -1), descriptor.get("color", ""), descriptor.get("piece", ""), descriptor.get("from", Vector2i(-1, -1)), descriptor.get("to", Vector2i(-1, -1)), descriptor.get("path", [])]


func _rank_actions(actions: Array[ChessPrimaryAction], policy) -> Array[Dictionary]:
	var ranked: Array[Dictionary] = []
	for index in range(actions.size()):
		var action := actions[index]
		if not player._is_acceptable_primary_action(action) and not policy.is_emergency_allied_charge(action):
			continue
		match _archer_action_context(action):
			&"draw": last_profile.archer_draw_candidate_count += 1
			&"volley": last_profile.archer_volley_candidate_count += 1
			&"recovery": last_profile.archer_recovery_candidate_count += 1
			&"denial": last_profile.archer_denial_candidate_count += 1
		if player.decision_trace.is_valid(): player.decision_trace.call(&"ranking_prepare")
		await policy.prepare_action_cooperatively(action, Callable(self, "_cooperate_policy"))
		if player.decision_trace.is_valid(): player.decision_trace.call(&"ranking_score")
		var policy_score: float = policy.score(action)
		ranked.append({
			"action": action,
			"policy": policy_score,
			"index": index,
			"immediate_win": _is_dupre_immediate_win(action),
			"direct_king_attack": _is_direct_king_attack(action),
			"ability_assessment": policy.action_effect_assessment(action) if policy.action_may_have_effects(action) else {},
			"endgame_assessment": policy.endgame_action_assessment(action),
		})
		await _cooperate()
	ranked.sort_custom(func(a: Dictionary, b: Dictionary):
		if not is_equal_approx(float(a.policy), float(b.policy)):
			return float(a.policy) > float(b.policy)
		return int(a.index) < int(b.index)
	)
	return ranked


func _archer_action_context(action: ChessPrimaryAction) -> StringName:
	if action == null:
		return &""
	if action.piece is ArcherKing:
		if action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY:
			return &"volley"
		if ArcherKingAiLayer.is_draw(player.model, action): return &"draw"
	if action.kind != ChessPrimaryAction.Kind.MOVE:
		return &""
	for effect in player.model.tile_effects:
		if effect.type_id != &"archer_arrow" or effect.coordinate != action.target:
			continue
		return &"recovery" if effect.owner_color == action.piece.color else &"denial"
	return &""


func _select_candidates(ranked: Array[Dictionary], policy) -> Array[Dictionary]:
	var selection_revision: int = player.model.position_revision
	var king: ModelPiece = player.model.get_king(player.controlled_color)
	if king is LeviathanKing:
		ranked = _limit_root_waves(ranked)
	var selected: Array[Dictionary] = []
	var selected_keys := {}
	# Mandatory tactical actions are searched before the ordinary policy slots so
	# a soft timeout cannot strand an obvious win or check response at the end.
	for entry in ranked:
		if bool(entry.get("immediate_win", _is_dupre_immediate_win(entry.action))):
			_append_unique(selected, selected_keys, entry, &"immediate_win")
		await _cooperate()
	if player.decision_trace.is_valid(): player.decision_trace.call(&"select_king_defenses")
	var king_danger := false
	var checkers: Array = policy.tactical_map.king_attackers(player.controlled_color) if king != null else []
	if king != null:
		var current_threats: int = maxi(
			checkers.size(),
			player._king_threat_count(king, king.coordinate, player._current_board_state())
		)
		if current_threats > 0:
			king_danger = true
			var defensive: Array[Dictionary] = []
			for entry in ranked:
				if LeviathanKingAiLayer.is_wave(entry.action): continue # No immediate block or relocation.
				var exposure: Vector2i = policy.direct_king_exposure_after(entry.action)
				if not checkers.is_empty():
					entry["direct_defense"] = exposure
				defensive.append({
					"entry": entry,
					"counterattack": policy.is_survivable_king_counterattack(entry.action),
					"damage": exposure.x,
					"threats": _entry_king_threat_after(entry, policy, exposure.y),
				})
				await _cooperate()
			defensive.sort_custom(func(a: Dictionary, b: Dictionary):
				if bool(a.counterattack) != bool(b.counterattack): return bool(a.counterattack)
				if int(a.damage) != int(b.damage): return int(a.damage) < int(b.damage)
				if int(a.threats) != int(b.threats): return int(a.threats) < int(b.threats)
				return float(a.entry.policy) > float(b.entry.policy)
			)
			var retained_defenses := mini(KING_SAFETY_CANDIDATE_CAP, defensive.size())
			for index in range(retained_defenses):
				var defense: Dictionary = defensive[index]
				_append_unique(selected, selected_keys, defense.entry, &"king_counterattack" if bool(defense.counterattack) else &"king_safety")
			last_profile.king_safety_candidates_retained = retained_defenses
			last_profile.king_safety_candidates_deferred = maxi(0, defensive.size() - retained_defenses)
	if player.decision_trace.is_valid(): player.decision_trace.call(&"select_attacks_and_effects")
	var retained_king_attacks := 0
	for entry in ranked:
		if retained_king_attacks >= DIRECT_KING_ATTACK_CAP: break
		if bool(entry.get("direct_king_attack", _is_direct_king_attack(entry.action))) and not bool(entry.get("immediate_win", _is_dupre_immediate_win(entry.action))):
			var before := selected.size()
			_append_unique(selected, selected_keys, entry, &"king_attack")
			if selected.size() > before: retained_king_attacks += 1
		await _cooperate()
	var retained_effects := 0
	var verification_effects := 0
	var strategic_groups := {}
	for entry in ranked:
		var assessment: Dictionary = entry.get("ability_assessment", {})
		if assessment.is_empty() or not bool(assessment.get("high_impact", false)):
			continue
		# Waves compete inside the ordinary width; multiple overlapping lanes
		# must not each buy an extra root just by being marked high impact.
		if LeviathanKingAiLayer.is_wave(entry.action): continue
		if NecromancerKingAiLayer.is_summon(entry.action) and not assessment.get("forcing", false): continue
		var group := StringName(assessment.get("candidate_group", &""))
		var strategic := int(assessment.get("strategic_priority", 0)) > 0 and group != &"bone_summon"
		if group == &"wraith_summon":
			var group_count := int(strategic_groups.get(group, 0))
			if group_count >= WRAITH_STRATEGIC_CANDIDATE_CAP:
				last_profile.strategic_ability_candidates_deferred += 1
				continue
			strategic_groups[group] = group_count + 1
		var reason := &"strategic_ability" if strategic else (&"ability_verification" if bool(assessment.get("requires_verification", false)) else &"ability_effect")
		var before := selected.size()
		_append_unique(selected, selected_keys, entry, reason)
		if selected.size() > before:
			retained_effects += 1
			if strategic: last_profile.strategic_ability_candidates_retained += 1
			if reason == &"ability_verification":
				verification_effects += 1
		await _cooperate()
	last_profile.ability_effect_candidates = retained_effects
	last_profile.ability_verification_candidates = verification_effects
	if player.decision_trace.is_valid(): player.decision_trace.call(&"select_ability_obligations")
	for obligation in policy.ability_obligations(1):
		if not obligation.piece.is_king:
			continue
		king_danger = true
		var best_loss := float(obligation.loss)
		var responses: Array[Dictionary] = []
		for entry in ranked:
			var remaining_loss: float = float(policy.ability_loss_after(entry.action, obligation.piece, 1))
			if remaining_loss < best_loss:
				best_loss = remaining_loss
				responses.assign([entry])
			elif is_equal_approx(remaining_loss, best_loss) and remaining_loss < float(obligation.loss):
				responses.append(entry)
			await _cooperate()
		for entry in responses:
			_append_unique(selected, selected_keys, entry, &"king_safety")
	if player.decision_trace.is_valid(): player.decision_trace.call(&"select_hazards")
	var hazard_obligations: Array = policy.scheduled_hazard_obligations(1)
	last_profile.scheduled_hazard_obligation_count = hazard_obligations.size()
	for obligation in hazard_obligations:
		var best_hazard_loss := float(obligation.loss)
		var hazard_responses: Array[Dictionary] = []
		for entry in ranked:
			var remaining_hazard_loss := float(policy.scheduled_hazard_loss_after(entry.action, obligation))
			if remaining_hazard_loss < best_hazard_loss:
				best_hazard_loss = remaining_hazard_loss
				hazard_responses.assign([entry])
			elif is_equal_approx(remaining_hazard_loss, best_hazard_loss) and remaining_hazard_loss < float(obligation.loss):
				hazard_responses.append(entry)
			await _cooperate()
		for entry in hazard_responses:
			_append_unique(selected, selected_keys, entry, &"scheduled_hazard")
		if obligation.piece.is_king:
			king_danger = true
	if player.decision_trace.is_valid(): player.decision_trace.call(&"select_material")
	var obligations := await _material_obligations(policy)
	last_profile.material_obligation_count = obligations.size()
	for obligation in obligations:
		var responses: Array[Dictionary] = []
		var attacker_ids := {}
		for exchange_step in obligation.get("sequence", []):
			attacker_ids[String(exchange_step.get("attacker", ""))] = true
		for entry in ranked:
			var risk: Dictionary
			if bool(obligation.get("ability", false)):
				risk = {"loss": policy.ability_loss_after(entry.action, obligation.piece, 1), "confidence": DupreExchangeAnalyzer.Confidence.HIGH}
			else:
				risk = policy.material_risk_after(entry.action, obligation.piece)
			if float(risk.loss) + 0.01 < float(obligation.loss):
				var target_piece: ModelPiece = player.model.board[entry.action.target.x][entry.action.target.y]
				responses.append({
					"entry": entry,
					"loss": float(risk.loss),
					"confidence": int(risk.confidence),
					"captures_attacker": target_piece != null and attacker_ids.has(target_piece.piece_id),
				})
			await _cooperate()
		responses.sort_custom(func(a: Dictionary, b: Dictionary):
			if bool(a.captures_attacker) != bool(b.captures_attacker): return bool(a.captures_attacker)
			if not is_equal_approx(float(a.loss), float(b.loss)): return float(a.loss) < float(b.loss)
			if int(a.confidence) != int(b.confidence): return int(a.confidence) > int(b.confidence)
			return float(a.entry.policy) > float(b.entry.policy)
		)
		for index in range(mini(MAX_OBLIGATION_RESPONSES, responses.size())):
			var before := selected.size()
			_append_unique(selected, selected_keys, responses[index].entry, &"material_obligation")
			if selected.size() > before: last_profile.obligation_response_count += 1
	if player.decision_trace.is_valid(): player.decision_trace.call(&"select_countercaptures")
	for entry in ranked:
		var claim: Dictionary = policy.ability_countercapture(entry.action, checkers) if not checkers.is_empty() and entry.action.kind == ChessPrimaryAction.Kind.ACTIVE_ABILITY else {}
		if not claim.is_empty() and entry.get("candidate_reason", &"") != &"immediate_win":
			# Preserve the original six defensive slots and fallback preference.
			# This tag buys search, never an optimistic timeout selection.
			_append_unique(selected, selected_keys, entry, &"ability_effect")
			claim.fallback_reason = entry.candidate_reason
			entry.candidate_reason = &"ability_counterattack"
			entry.countercapture = claim
		elif policy.is_survivable_king_counterattack(entry.action):
			_append_unique(selected, selected_keys, entry, &"king_counterattack")
		elif policy.captures_current_king_attacker(entry.action):
			_append_unique(selected, selected_keys, entry, &"capture_king_attacker")
		elif policy.capture_material_swing(entry.action) >= 3.0:
			_append_unique(selected, selected_keys, entry, &"favorable_capture")
		await _cooperate()
	var retained_forcing := 0
	if player.decision_trace.is_valid(): player.decision_trace.call(&"forcing_scan")
	for entry in ranked:
		# Rejected summons can cost just as much to classify as retained ones.
		await _cooperate()
		if player.model.position_revision != selection_revision: return []
		if NecromancerKingAiLayer.is_summon(entry.action): continue # Blocks and real rescues already admitted above.
		if not _entry_layer_forcing(entry):
			continue
		if retained_forcing < FORCING_ABILITY_CAP:
			var before := selected.size()
			_append_unique(selected, selected_keys, entry, &"king_ability")
			if selected.size() > before:
				retained_forcing += 1
		else:
			last_profile.forcing_ability_deferred += 1
	last_profile.forcing_ability_retained = retained_forcing
	if player.decision_trace.is_valid(): player.decision_trace.call(&"finish_selection")
	if king_danger or not obligations.is_empty() or not hazard_obligations.is_empty():
		last_profile.danger_class = &"critical"
	elif retained_forcing > 0 or selected.size() > 0:
		last_profile.danger_class = &"tactical"
	last_profile.mandatory_candidate_count = selected.size()
	selected.sort_custom(func(a: Dictionary, b: Dictionary):
		var a_priority := _candidate_reason_priority(a.get("candidate_reason", &"policy"))
		var b_priority := _candidate_reason_priority(b.get("candidate_reason", &"policy"))
		if a_priority != b_priority: return a_priority > b_priority
		return int(a.get("index", 0)) < int(b.get("index", 0))
	)
	var ordinary_count := 0
	var reserve_summons: bool = king is NecromancerKing and last_profile.danger_class != &"critical"
	var has_ordinary_summon := false
	if reserve_summons:
		for reasons in [[&"bone_kick", &"bone_block"], [&"bone_foothold"]]:
			if ordinary_count >= candidate_limit: break
			for entry in ranked:
				if entry.get("ability_assessment", {}).get("strategic_reason") not in reasons: continue
				if selected_keys.has(_action_key(entry.action)): continue
				_append_unique(selected, selected_keys, entry, &"bone_strategy")
				last_profile.strategic_ability_candidates_retained += 1
				ordinary_count += 1
				has_ordinary_summon = true
				break
	for entry in ranked:
		if ordinary_count >= candidate_limit:
			break
		# With no strategic idea, one ordinary placement may still compete
		# on raw policy (e.g. in a sparse endgame); it earns no reserved slot.
		if reserve_summons and NecromancerKingAiLayer.is_summon(entry.action):
			if has_ordinary_summon or selected_keys.has(_action_key(entry.action)): continue
			has_ordinary_summon = true
		var before := selected.size()
		var reason := &"policy"
		if (LeviathanKingAiLayer.is_wave(entry.action) and last_profile.danger_class != &"critical"
				and entry.get("ability_assessment", {}).get("candidate_group") == &"tidal_wave"):
			reason = &"strategic_ability"
		_append_unique(selected, selected_keys, entry, reason)
		if selected.size() > before:
			ordinary_count += 1
			if reason == &"strategic_ability": last_profile.strategic_ability_candidates_retained += 1
		await _cooperate()
	if (king is CannonKing and last_profile.danger_class == &"quiet"
			and player.model.autonomous_entities.is_empty() and player.model.position_revision == selection_revision):
		await _consider_cannon_setup(king, ranked, selected, policy, selection_revision)
	return selected


## The input remains the full legal-policy ranking for outside-shortlist
## recovery. Limit only speculative wave roots, never the opponent's replies.
func _limit_root_waves(ranked: Array[Dictionary]) -> Array[Dictionary]:
	var waves := {}
	# Within each class ranked is already stable, best net pressure first.
	# Prefer clean, productive lanes to expensive friendly-fire trades.
	for strategic in [true, false]:
		for entry in ranked:
			if not LeviathanKingAiLayer.is_wave(entry.action): continue
			if (entry.get("ability_assessment", {}).get("candidate_group") == &"tidal_wave") != strategic: continue
			waves[entry.action] = true
			if waves.size() == LeviathanKingAiLayer.ROOT_WAVE_CAP: break
		if waves.size() == LeviathanKingAiLayer.ROOT_WAVE_CAP: break
	if waves.is_empty(): return ranked
	var result: Array[Dictionary] = []
	for entry in ranked:
		if not LeviathanKingAiLayer.is_wave(entry.action) or waves.has(entry.action): result.append(entry)
	return result


func _consider_cannon_setup(king: CannonKing, ranked: Array[Dictionary], selected: Array[Dictionary], policy, revision: int) -> void:
	var slot := CannonKingAiLayer.redundant_shot_slot(selected)
	if slot < 0: return
	var anchors := CannonKingAiLayer.new_pressure_anchors(player.model, king)
	if anchors.is_empty(): return
	# Ranked contains the original legal actions and their paths. The geometry
	# proposes an idea; both the threat checks and ordinary search still apply.
	var best := {}
	for entry in ranked:
		var action: ChessPrimaryAction = entry.action
		if action.kind != ChessPrimaryAction.Kind.MOVE or action.piece != king: continue
		var delta := action.target - king.coordinate
		if maxi(absi(delta.x), absi(delta.y)) != 1 or player.model.board[action.target.x][action.target.y] != null: continue
		if not CannonKingAiLayer.reaches_pressure(action.target, anchors): continue
		await _cooperate()
		if player.model.position_revision != revision: return
		if _entry_king_threat_after(entry, policy) > 0 or policy.creates_new_ability_emergency(action): continue
		# If a safe setup already has an ordinary slot, keep the original list.
		if entry.get("candidate_reason") == &"policy": return
		if best.is_empty(): best = entry
	if not best.is_empty():
		selected[slot].erase("candidate_reason")
		best.candidate_reason = &"cannon_setup"
		selected[slot] = best


func _cooperate_policy() -> int:
	# Separate threshold for reproducing the previous 10 ms policy experiment.
	_record_slice()
	if Time.get_ticks_usec() - _slice_started_usec < policy_slice_usec:
		return 0
	return await _cooperate()


func _entry_king_threat_after(entry: Dictionary, policy, direct_count := -1) -> int:
	if entry.has("king_threat_after"):
		return int(entry.king_threat_after)
	var started := Time.get_ticks_usec()
	if direct_count < 0: direct_count = policy.direct_king_threat_count_after(entry.action)
	entry["king_threat_after"] = maxi(direct_count, policy.comprehensive_king_threat_count_after(entry.action))
	_record_candidate_operation(&"king_threat_after", started, entry.action)
	return int(entry.king_threat_after)


func _entry_layer_forcing(entry: Dictionary) -> bool:
	if entry.has("layer_forcing"):
		return bool(entry.layer_forcing)
	var started := Time.get_ticks_usec()
	entry["layer_forcing"] = _layer_action_is_forcing(player.model, entry.action, player.controlled_color)
	_record_candidate_operation(&"layer_forcing", started, entry.action)
	return bool(entry.layer_forcing)


func _record_candidate_operation(component: StringName, started_usec: int, action: ChessPrimaryAction) -> void:
	if not policy_detailed_profiling_enabled:
		return
	var elapsed := Time.get_ticks_usec() - started_usec
	var metrics: Dictionary = last_profile.get("candidate_component_metrics", {})
	var bucket: Dictionary = metrics.get(component, {"count": 0, "usec": 0, "maximum_usec": 0, "worst_action": ""})
	bucket.count = int(bucket.count) + 1
	bucket.usec = int(bucket.usec) + elapsed
	if elapsed > int(bucket.maximum_usec):
		bucket.maximum_usec = elapsed
		bucket.worst_action = _action_key(action)
	metrics[component] = bucket
	last_profile.candidate_component_metrics = metrics


func _action_key(action: ChessPrimaryAction) -> String:
	return "%s|%s|%s|%s" % [action.piece.piece_id, action.kind, action.target, action.path]


func _is_direct_king_attack(action: ChessPrimaryAction) -> bool:
	if action == null: return false
	var target: ModelPiece = player.model.board[action.target.x][action.target.y]
	return target != null and target.color != action.piece.color and target.is_king and _action_damage(action) > 0


func _material_obligations(policy) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	var ability_piece_ids := {}
	for obligation in policy.ability_obligations(1):
		var threatened: ModelPiece = obligation.piece
		if threatened.is_king or _material_value(threatened) < 3.0:
			continue
		result.append({
			"piece": threatened,
			"loss": obligation.loss,
			"confidence": DupreExchangeAnalyzer.Confidence.HIGH,
			"sequence": [],
			"ability": true,
			"ability_id": obligation.ability_id,
			"effect": obligation.effect,
		})
		ability_piece_ids[threatened.piece_id] = true
		last_profile.ability_obligation_count += 1
		if obligation.effect.ready_in_turn_entries == 0:
			last_profile.ability_threat_current_count += 1
		else:
			last_profile.ability_threat_next_turn_count += 1
		await _cooperate()
	for coordinate in policy.tactical_map.occupancy:
		var piece = policy.tactical_map.occupancy[coordinate]
		if not piece is ModelPiece or piece.color != player.controlled_color or piece.is_king:
			continue
		var value := _material_value(piece)
		if value < 3.0:
			continue
		if ability_piece_ids.has(piece.piece_id):
			continue
		var risk: Dictionary = policy.material_risk(piece)
		var threshold := 0.01 if value >= 5.0 else SEVERE_MATERIAL_LOSS
		if float(risk.loss) >= threshold:
			result.append({"piece": piece, "loss": float(risk.loss), "confidence": int(risk.confidence), "sequence": risk.sequence})
		await _cooperate()
	result.sort_custom(func(a: Dictionary, b: Dictionary): return float(a.loss) > float(b.loss))
	return result


func _append_unique(result: Array[Dictionary], keys: Dictionary, entry: Dictionary, reason: StringName = &"") -> void:
	var action: ChessPrimaryAction = entry.action
	var key := _action_key(action)
	if keys.has(key):
		return
	keys[key] = true
	entry["candidate_reason"] = reason
	result.append(entry)


func _ensure_tactical_map() -> void:
	if _tactical_map == null or _tactical_map.revision != player.model.position_revision:
		_tactical_map = TacticalMap.from_model(player.model)


func _populate_tactical_profile() -> void:
	if _tactical_map == null:
		return
	last_profile.tactical_map_build_usec = _tactical_map.build_usec
	last_profile.tactical_map_direct_attack_calls = _tactical_map.direct_attack_calls


func _record_core_legal_generation(started_usec: int) -> void:
	last_profile.core_legal_generation_count += 1
	last_profile.legal_action_generation_count += 1
	_record_phase(&"legal_action_generation_usec", started_usec)


func _populate_policy_profile(policy) -> void:
	var metrics: Dictionary = policy.projection_metrics()
	last_profile.policy_component_metrics = metrics.get("components", {})
	last_profile.ability_threat_query_count += int(metrics.get("ability_threat_queries", 0))
	last_profile.ability_threat_query_usec += int(metrics.get("ability_threat_usec", 0))
	last_profile.ability_effect_collection_count += int(metrics.get("ability_effect_collections", 0))
	last_profile.ability_effect_collection_usec += int(metrics.get("ability_effect_collection_usec", 0))
	last_profile.ability_effect_cache_hits += int(metrics.get("ability_effect_cache_hits", 0))
	last_profile.ability_effect_count += int(metrics.get("ability_effect_count", 0))
	last_profile.ability_action_effect_collection_count += int(metrics.get("ability_action_effect_collections", 0))
	last_profile.ability_action_effect_collection_usec += int(metrics.get("ability_action_effect_collection_usec", 0))
	last_profile.tactical_map_direct_attack_calls = _tactical_map.direct_attack_calls
	last_profile.tactical_map_build_usec = _tactical_map.build_usec + _tactical_map.query_usec
	last_profile.tactical_projection_count = metrics.count
	last_profile.tactical_incremental_recalculations = metrics.recalculations
	last_profile.tactical_projection_attack_calls = metrics.attack_calls
	last_profile.tactical_projection_usec = metrics.usec
	var exchange: Dictionary = metrics.get("exchange", {})
	last_profile.exchange_analysis_calls = int(exchange.get("calls", 0))
	last_profile.exchange_analysis_usec = int(exchange.get("usec", 0))
	last_profile.exchange_high_confidence = int(exchange.get("high", 0))
	last_profile.exchange_medium_confidence = int(exchange.get("medium", 0))
	last_profile.exchange_low_confidence = int(exchange.get("low", 0))
	var endgame: Dictionary = metrics.get("endgame", {})
	var analysis: Dictionary = endgame.get("analysis", {})
	last_profile.endgame_policy_usec += int(endgame.get("analysis_usec", 0))
	last_profile.endgame_cache_hits += int(endgame.get("cache_hits", 0))
	last_profile.endgame_policy_candidate_count += int(endgame.get("assessed_actions", 0))
	last_profile.endgame_weight = float(analysis.get("endgame_weight", 0.0))
	last_profile.endgame_phase = analysis.get("phase", &"middlegame")
	last_profile.endgame_material_balance = float(analysis.get("material_balance", 0.0))
	last_profile.endgame_friendly_passed_pawns = int(analysis.get("friendly_passed_pawns", 0))
	last_profile.endgame_enemy_passed_pawns = int(analysis.get("enemy_passed_pawns", 0))
	last_profile.endgame_friendly_fastest_promotion_plies = int(analysis.get("friendly_fastest_promotion_plies", -1))
	last_profile.endgame_enemy_fastest_promotion_plies = int(analysis.get("enemy_fastest_promotion_plies", -1))
	last_profile.endgame_blocked_passed_pawns = int(analysis.get("blocked_passed_pawns", 0))
	var components: Dictionary = analysis.get("components", {})
	last_profile.endgame_promotion_race_score = float(components.get("promotion_race", 0.0))
	last_profile.endgame_king_escort_score = float(components.get("king_escort", 0.0))
	last_profile.endgame_rook_technique_score = float(components.get("rook_technique", 0.0))


func _record_endgame_evaluation(analysis: Dictionary) -> void:
	if analysis.is_empty(): return
	last_profile.endgame_evaluation_count += 1
	last_profile.endgame_evaluation_usec += int(analysis.get("analysis_usec", 0))
	if bool(analysis.get("cache_hit", false)): last_profile.endgame_cache_hits += 1


func _remember_action(action: ChessPrimaryAction, origin: Vector2i = Vector2i(-1, -1)) -> void:
	previous_own_actions[action.piece.piece_id] = {
		"from": action.piece.coordinate if origin == Vector2i(-1, -1) else origin,
		"to": action.target,
	}


func _layer_action_is_forcing(model: ChessBoardModel, action: ChessPrimaryAction, perspective: String) -> bool:
	if not action.piece is KingPiece:
		return false
	var layer = KingAiRegistry.layer_for(action.piece.get_position_type_id())
	return layer != null and layer.action_is_forcing(model, action, perspective)


func _opening_piece_type(piece: ModelPiece) -> StringName:
	if piece is KingPiece:
		var layer = KingAiRegistry.layer_for(piece.get_position_type_id())
		if layer != null and layer.allows_traditional_opening():
			return &"classic_king"
	return piece.get_position_type_id()


static func _king_support_profile(model: ChessBoardModel) -> Dictionary:
	var result := {}
	for color in ["white", "black"]:
		var king := model.get_king(color)
		if king == null and not model.fool_captures.has(color):
			continue
		var type_id := king.get_position_type_id() if king != null else &"fool_king"
		result[color] = {
			"type": type_id,
			"level": KingAiRegistry.dupre_support_level(type_id),
			"reason": KingAiRegistry.dupre_unsupported_reason(type_id),
		}
	return result
