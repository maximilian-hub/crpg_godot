extends "res://tools/dupre_schedule_probe.gd"
## Offline only: run the chosen schedule through its first exact
## candidate. Observe real evaluations; never replay or approximate a reply.

var screen_end := {}
var first_exact := {}
var extension_start := -1
var reasons := {}

func _stamp() -> Dictionary:
	var wall := Time.get_ticks_usec() - _search_started_usec
	return {"wall": wall, "active": wall - int(last_profile.cooperative_wait_usec)}

func _budget_exhausted() -> bool:
	return not first_exact.is_empty() or super._budget_exhausted()

func _finalize_forcing_coverage(roots: Array[Dictionary]) -> void:
	super._finalize_forcing_coverage(roots)
	screen_end = _stamp()

func _mark_candidate_exact(record: Dictionary, score: float) -> void:
	super._mark_candidate_exact(record, score)
	if first_exact.is_empty():
		first_exact = _stamp()
		first_exact.merge({"action": ActionCodec.describe(record.action), "score": score,
			"available": record.replies.size(), "covered": _covered_reply_count(record),
			"exact_reply_scores": record.reply_scores.size(), "bounded_replies": record.reply_lower_bounds.size()})

func observe_phase(phase: StringName) -> void:
	if phase == &"quiescence_extensions":
		extension_start = _stamp().active

func _record_quiescence_classification(classification: Dictionary) -> void:
	super._record_quiescence_classification(classification)
	if int(classification.category) > QuiescencePolicy.Category.QUIET:
		var reason := StringName(classification.reason)
		reasons[reason] = int(reasons.get(reason, 0)) + 1

func _evaluate_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	var start := _stamp()
	var nodes := int(last_profile.quiescence_node_count)
	var resolved := int(last_profile.core_resolution_count)
	var static_time := int(last_profile.core_static_usec)
	var resolution_time := int(last_profile.core_resolution_usec)
	extension_start = -1
	reasons = {}
	var result := await super._evaluate_record_reply(record, reply)
	var end := _stamp()
	var completion_phase := "breadth" if completion_schedule == CompletionSchedule.BREADTH_FIRST else "incumbent"
	trace.back()["cost"] = {"phase": "screen" if screen_end.is_empty() else completion_phase,
		"start": start, "end": end, "nodes": last_profile.quiescence_node_count - nodes,
		"resolutions": last_profile.core_resolution_count - resolved,
		"reasons": reasons, "extension_active": end.active - extension_start if extension_start >= 0 else 0,
		"static": last_profile.core_static_usec - static_time,
		"resolve": last_profile.core_resolution_usec - resolution_time}
	return result
