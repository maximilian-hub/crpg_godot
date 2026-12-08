extends DupreAiBrain
## Replay experiment only. Move at most one additional forcing reply forward;
## do not alter ordering inside a root, evidence, scoring or fallback selection.
var reply_budget := 1
var resolution_budget := -1
var finish_defense := false
var records: Array[Dictionary] = []
var promotion: Dictionary = {}
var trace_replies := false
var trace: Array[Dictionary] = []

func _budget_exhausted() -> bool:
	return (int(last_profile.get("evaluated_reply_count", 0)) >= reply_budget
		or (resolution_budget >= 0 and int(last_profile.get("core_resolution_count", 0)) >= resolution_budget)
		or super._budget_exhausted())

func choose_plan(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
	records.clear()
	promotion.clear()
	trace.clear()
	var plan := await super.choose_plan(actions)
	records.clear()
	return plan

func _new_candidate_record(entry: Dictionary) -> Dictionary:
	var record := super._new_candidate_record(entry)
	records.append(record)
	return record

func _advance_candidate_reply(record: Dictionary, forcing_only: bool, alpha: float) -> bool:
	var advanced := await super._advance_candidate_reply(record, forcing_only, alpha)
	if not (advanced and forcing_only and finish_defense and promotion.is_empty()):
		return advanced
	# A full first round is guaranteed even for candidates admitted past the cap.
	if int(last_profile.breadth_screen_rounds) < 1 or _budget_exhausted():
		return advanced
	if not _is_defense(record) or int(record.forcing_replies_total) - int(record.forcing_replies_evaluated) != 1:
		return advanced
	# Only the best viable policy defense qualifies; ties retain shortlist order.
	var best: Dictionary = {}
	for root in records:
		if _is_defense(root) and (best.is_empty() or float(root.adjusted_policy) > float(best.adjusted_policy)):
			best = root
	if is_same(record, best):
		promotion = {"root": ActionCodec.describe(record.action), "after_reply": last_profile.evaluated_reply_count}
		await super._advance_candidate_reply(record, true, alpha)
	return advanced

func _is_defense(record: Dictionary) -> bool:
	return record.screen_status == ScreenStatus.READY and not record.known_terminal_loss and record.candidate_reason in [&"king_safety", &"king_counterattack"]

func _evaluate_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	var result := await super._evaluate_record_reply(record, reply)
	if trace_replies:
		var path := []
		for square: Vector2i in reply.path: path.append([square.x, square.y])
		trace.append({"root": ActionCodec.describe(record.action), "piece": reply.piece_id, "kind":reply.kind,
			"from":[reply.from.x,reply.from.y], "target":[reply.target.x,reply.target.y], "path":path,
			"forcing": reply.forcing, "complete":result.get("complete", false), "valid":result.valid,
			"score":result.get("score"), "defeated_by":result.get("defeated_by", "")})
	return result
