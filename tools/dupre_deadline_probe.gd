extends DupreAiBrain
## Offline observer. The evidence hook runs AFTER the reply slot is committed:
## a started, invalid or interrupted evaluation never becomes a witness.
var evidence := []
var roots := []
var fallback_usec := -1
var decisive_detail := false

func _new_candidate_record(entry: Dictionary) -> Dictionary:
	var r := super._new_candidate_record(entry)
	roots.append(r)
	return r

func _record_fallback_reply_evidence(r: Dictionary, reply: Dictionary, score: float) -> void:
	super._record_fallback_reply_evidence(r, reply, score)
	var entry := [Time.get_ticks_usec() - _search_started_usec, r.candidate_index, reply]
	if decisive_detail:
		entry.append(score) # Running minimum of completed replies, not an exact root value.
		entry.append(r.get("collateral", []).any(func(e): return not e.witness.is_empty()))
	evidence.append(entry)

func _choose_fallback(records: Array[Dictionary], ranked: Array[Dictionary]) -> Dictionary:
	fallback_usec = Time.get_ticks_usec() - _search_started_usec
	return super._choose_fallback(records, ranked)

func export_trace() -> Dictionary:
	# Serialize only after the decision; don't run a second simulation against the clock.
	var seen := []
	var candidates := []
	for entry in evidence:
		var a: Dictionary = entry[2]
		seen.append({"usec":entry[0], "index":entry[1], "reply":{"piece_id":a.piece_id,"kind":a.kind,
			"from":[a.from.x,a.from.y],"target":[a.target.x,a.target.y],"path":a.path.map(func(s): return [s.x,s.y])}})
		if decisive_detail:
			seen.back().merge({"worst_seen":entry[3],"collateral_witness":entry[4]})
	for r in roots:
		candidates.append({"index":r.candidate_index, "action":ActionCodec.describe(r.action), "status":String(r.phase),
			"reason":String(r.candidate_reason),"risk":r.fallback_risk,"known_loss":r.known_loss,
			"covered":_covered_reply_count(r),"total":r.replies.size(),"forcing_done":r.forcing_replies_evaluated,
			"forcing_total":r.forcing_replies_total})
		if decisive_detail:
			candidates.back().merge({"score":r.score, "rescue_clock_stop":r.get("rescue_clock_stop", false),
				"collateral":r.get("collateral",[]).map(func(e): return {"ready":e.ready,"rescue":e.rescue,"unsafe":e.unsafe,"witness":e.witness})})
	roots.clear()
	evidence.clear()
	return {"committed":seen,"deadline_roots":candidates,"fallback_usec":fallback_usec}
