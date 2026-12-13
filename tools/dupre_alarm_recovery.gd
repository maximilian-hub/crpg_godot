extends "res://tools/dupre_quiet_check_order.gd"
## Replay study only. Reuse the identity of a dangerous reply, never its verdict.
## Spend only what the ordinary search leaves; no extra time or work at deadline.
const EXTRA_LIMIT := 320
const ROOT_LIMIT := 24
var entries: Array[Dictionary] = []
var extra := 0
var end_usec := -1
var log_data := {}

func _select_candidates(ranked: Array[Dictionary], policy) -> Array[Dictionary]:
	entries = ranked
	return await super._select_candidates(ranked, policy)

func expired() -> bool:
	return (end_usec >= 0 and Time.get_ticks_usec() >= end_usec) or (
		think_budget_msec >= 0 and Time.get_ticks_usec() - _search_started_usec >= think_budget_msec * 1000)

func stopped() -> bool:
	# Conservatively charge each extra resolution as a work unit when the
	# ordinary reply/quiescence cap is enabled, as well as to the global core cap.
	return (extra >= EXTRA_LIMIT or _dupre_budget_exhausted() or not _search_is_current() or expired()
		or (max_reply_leaves >= 0 and extra + last_profile.quiescence_node_count + last_profile.evaluated_reply_count >= max_reply_leaves))

func resolve_extra(s: ChessCoreState, descriptor: Dictionary) -> ChessCoreState:
	if stopped(): return null
	extra += 1
	last_profile.core_resolution_count += 1
	var result := ClassicCoreBackend.resolve(s, descriptor)
	await _cooperate()
	return result.state if not expired() and _search_is_current() and result.status == ChessCoreStepResult.Status.COMPLETED else null

## Enumerate actual replies, checking king hits first. Only a completed pass
## certifies immediate survival. No empty lists, retained turns or errors as wins.
func immediate(s: ChessCoreState, side: String) -> Dictionary:
	var terminal := Check.outcome(s, side)
	if terminal != "live": return {"status":terminal}
	if s.current_turn == side or stopped(): return {"status":"unknown"}
	var replies := Check.threats_first(s)
	if replies.is_empty(): return {"status":"unknown"}
	for reply in replies:
		var outcome := Check.outcome(await resolve_extra(s, ClassicCoreBackend.describe(reply)), side)
		if outcome == "unknown": return {"status":"unknown"}
		if outcome == "loses": return {"status":"loses","hit":Wire.descriptor(reply)}
	return {"status":"holds","tested":replies.size()}

## Geometry ONLY for ordering defenses. Keep every legal path for proving
## a loss. An empty line (contact, jump, ability) confers no blocking bonus.
static func block_line(attacker: Vector2i, target: Vector2i) -> Array[Vector2i]:
	var line: Array[Vector2i] = []
	var d := target - attacker
	if d == Vector2i.ZERO or (d.x != 0 and d.y != 0 and absi(d.x) != absi(d.y)): return line
	var step := d.sign()
	var sq := attacker + step
	while sq != target:
		line.append(sq)
		sq += step
	return line

func board_for(action: ChessPrimaryAction, alarm: Dictionary, side: String) -> Dictionary:
	var child := await resolve_extra(_core_root_state, _describe_action(action))
	if child == null or child.battle_over or child.current_turn == side: return {}
	var setup: ChessCoreAction
	for a in ClassicChessCore.legal_actions(child, child.current_turn):
		if Check.matches(Wire.descriptor(a), alarm):
			setup = a
			break
	if setup == null: return {"status":"setup_absent"}
	var leaf := await resolve_extra(child, ClassicCoreBackend.describe(setup))
	if leaf == null or leaf.battle_over or leaf.current_turn != side: return {}
	var k := king(leaf, side)
	if k == null: return {}
	var line := block_line(setup.target, k.coordinate)
	var enabled_answers := []
	var urgent := []
	var rest := []
	for a in ClassicChessCore.legal_actions(leaf, side):
		var target := leaf.occupant(a.target)
		if (a.piece_id == action.piece.piece_id and a.kind == ChessCoreAction.Kind.MOVE
				and (a.target == setup.target or a.target in line)):
			enabled_answers.append(a)
		elif ((target != null and target.is_king() and target.color != side)
				or a.target == setup.target or a.target in line):
			urgent.append(a)
		else: rest.append(a)
	return {"child":child, "leaf":leaf, "urgent":enabled_answers + urgent, "rest":rest, "mover_answer":not enabled_answers.is_empty()}

func check_answers(board: Dictionary, side: String, exhaustive: bool) -> Dictionary:
	var answers: Array = board.urgent + board.rest if exhaustive else board.urgent
	if answers.is_empty(): return {"status":"unknown"}
	var hits := []
	for a in answers:
		var after := await resolve_extra(board.leaf, ClassicCoreBackend.describe(a))
		var result := await immediate(after, side)
		if result.status == "unknown": return result
		if result.status == "holds":
			return {"status":"escape","defense":Wire.descriptor(a),"tested":result.get("tested",0)}
		if not exhaustive: continue
		var pair := {"defense":Wire.descriptor(a)}
		if result.has("hit"): pair.hit = result.hit
		else: pair.terminal = true
		hits.append(pair)
	return {"status":"loss","hits":hits} if exhaustive else {"status":"unknown"}

func recover(plan: ChessAiPlan) -> void:
	var side: String = player.controlled_color
	var alarm: Dictionary = losses[0].setup
	log_data = {"incumbent":ActionCodec.describe(plan.action),"alarm":alarm,
		"result":"no_budget","tested_roots":[],"incumbent_test":{}}
	if stopped(): return
	var current := await board_for(plan.action, alarm, side)
	if not current.has("leaf"):
		log_data.result = current.get("status","unknown_incumbent")
		return
	var verdict := await check_answers(current, side, true)
	log_data.incumbent_test = verdict
	log_data.result = "incumbent_" + str(verdict.status)
	if verdict.status != "loss": return
	last_profile.merge({"selected_status":&"alarm_refuted_fallback","fallback_used":true,
		"selected_fallback_risk":FallbackRisk.TERMINAL,"unverified_selection":true,"timeout_fallback_source":&"alarm_refuted"},true)
	for c in plan.candidates:
		if c.get("selected",false): c["alarm_refuted"] = true
	# Don't change a selection merely because a different root once lost.
	# Prepare across roots before spending on any answer. Prefer a move whose
	# own piece could now block or take the checker. This orders work, not scores.
	var first := []
	var others := []
	for e in entries:
		if stopped() or log_data.tested_roots.size() >= ROOT_LIMIT: break
		var a: ChessPrimaryAction = e.action
		var d := ActionCodec.describe(a)
		if a == plan.action or Check.matches(d, losses[0].root): continue
		var row := {"root":d,"status":"unknown"}
		log_data.tested_roots.append(row)
		var board := await board_for(a, alarm, side)
		if not board.has("leaf"):
			row.status = board.get("status","unknown")
			continue
		var item := {"entry":e,"board":board,"row":row}
		if board.mover_answer: first.append(item)
		else: others.append(item)
	for item in first + others:
		if stopped(): break
		var board: Dictionary = item.board
		var row: Dictionary = item.row
		var e: Dictionary = item.entry
		var a: ChessPrimaryAction = e.action
		var d: Dictionary = row.root
		# Cheap early rejection; the later full pass is still mandatory.
		var unsafe := false
		for b in ClassicChessCore.legal_actions(board.child, board.child.current_turn):
			var target: ChessCorePiece = board.child.occupant(b.target)
			if target == null or target.color != side or not target.is_king(): continue
			var result := Check.outcome(await resolve_extra(board.child, ClassicCoreBackend.describe(b)), side)
			if result == "loses" or result == "unknown":
				unsafe = true
				if result == "loses": row.merge({"hit":Wire.descriptor(b),"status":"immediate_loss"},true)
				break
		if unsafe: continue
		var answer := await check_answers(board, side, false)
		if answer.status != "escape": continue
		row.answer = answer
		var all_now := await immediate(board.child, side)
		row.immediate = all_now
		if all_now.status != "holds" or not _search_is_current(): continue
		row.status = "answers_alarm"
		log_data.result = "replaced"
		# A policy fallback with two specific witnesses, never an exact root
		# score or a claim that every enemy setup has an answer.
		plan.action = a
		plan.score = e.policy
		for i in range(plan.candidates.size()-1,-1,-1):
			if Check.matches(plan.candidates[i].action,d): plan.candidates.remove_at(i)
			else: plan.candidates[i]["selected"] = false
		plan.candidates.push_front({"action":d,"selected":true,"status":"alarm_specific_fallback",
			"reason":"alarm_recovery","policy_score":e.policy})
		last_profile.merge({"selected_status":&"alarm_specific_fallback","selected_candidate_reason":&"alarm_recovery",
			"fallback_used":true,"unverified_selection":true,"selected_fallback_risk":FallbackRisk.UNCERTAIN,
			"selected_forcing_coverage_complete":false,"selected_known_loss":0.0,
			"conditional_verification":false,"selected_policy_reactions":0,"timeout_fallback_source":&"alarm_recovery",
			"selected_repetition_count":0,"selected_repetition_penalty":0.0,"selected_ability_effects":[],
			"selected_ability_requires_verification":false,"selected_survivable_king_counterattack":false,
			"selected_archer_context":_archer_action_context(a)},true)
		return
	log_data.result = "no_proven_replacement"

func choose_plan(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
	# This probe is deliberately single-decision, like its reserve parent.
	var plan := await super.choose_plan(actions)
	if plan != null and losses.size() == 1 and reserve_screen_complete and plan.score < 1000000.0:
		if think_budget_msec >= 0: end_usec = Time.get_ticks_usec() + think_budget_msec * 250
		await recover(plan)
		if not _search_is_current(): return null
		_finish_profile()
		plan.search_profile = get_last_profile()
	entries.clear()
	return plan

func report() -> Dictionary:
	var r := super.report()
	r["recovery"] = log_data
	r["recovery_resolutions"] = extra
	return r
