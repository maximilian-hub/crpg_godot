extends DupreAiBrain
## Offline counterfactual: append one already-ranked legal action without
## changing its score, priority, reply ordering, or the decision budget.
var requested := {}
var admitted := false

func _select_candidates(ranked: Array[Dictionary], policy) -> Array[Dictionary]:
	var ordinary := await super._select_candidates(ranked, policy)
	admitted = append_for_study(ordinary, ranked, requested)
	return ordinary

## Shared by the optional "admit + reserve" diagnostic. No policy or order
## bonus; existing shortlist entries and their full paths remain untouched.
static func append_for_study(ordinary: Array[Dictionary], ranked: Array[Dictionary], choice: Dictionary) -> bool:
	for entry in ranked:
		var d := ChessActionCodec.describe(entry.action)
		if not preload("res://tools/dupre_previous_defense_audit.gd").matches(d, choice): continue
		if ordinary.has(entry): return false
		entry.candidate_reason = &"policy"
		ordinary.append(entry)
		return true
	return false
