extends "res://tools/dupre_schedule_probe.gd"
## Offline only. Existing budget/yields, resolution, ordering and evaluator.
## Store transition times rather than timing an approximation of the work.
var events := []
var reply_windows := []
var forcing_end := {}
var origin_usec := -1

func observe_phase(phase: StringName) -> void:
	var now := Time.get_ticks_usec()
	if origin_usec < 0: origin_usec = now
	events.append([now - origin_usec, phase])

func _evaluate_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	observe_phase(&"attempt")
	var start := events.size() - 1
	var nodes := int(last_profile.quiescence_node_count)
	var result := await super._evaluate_record_reply(record, reply)
	observe_phase(&"between_replies")
	reply_windows.append([start, events.size() - 1, int(last_profile.quiescence_node_count) - nodes])
	return result

func _finalize_forcing_coverage(roots: Array[Dictionary]) -> void:
	super._finalize_forcing_coverage(roots)
	observe_phase(&"end_forcing_pass")
	# This hook runs on timeout too: record missing work rather than claiming
	# all roots survived a complete forcing screen merely because it returned.
	var coverage := []
	for root in roots:
		coverage.append({"action":ActionCodec.describe(root.action), "phase":String(root.phase),
			"done":root.forcing_replies_evaluated,"total":root.forcing_replies_total,
			"screen_complete":root.forcing_coverage_complete})
	forcing_end = {"event":events.size()-1, "roots":coverage}
