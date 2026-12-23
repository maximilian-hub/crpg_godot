extends "res://tools/dupre_challenger.gd"
## Offline timeout experiment. The comparison is between two fully searched
## actions at one depth. Other roots can be missing. No extra depth credit.
class PairLadder extends Ladder:
	var replay := {}

	static func prefer(r: Dictionary, rows: Array, sampled: bool) -> Dictionary:
		if r.status != "last_completed" or r.stop not in ["work","clock"] or sampled: return {}
		if r.depth < 2 or r.attempted != r.depth+1 or r.value == null: return {}
		# Preserve established terminal lines, including delaying a forced loss.
		if absf(r.value) >= 1000000.0 - r.depth: return {}
		var prior := {}
		var best := {}
		for row in rows:
			if row.bound != "exact": continue
			if row.action == r.line[0]: prior = row
			if best.is_empty() or row.value > best.value: best = row
		if prior.is_empty() or best.value <= prior.value: return {}
		for v in r.vetoes:
			if v.root == best.action: return {}
		return {"depth":r.attempted,"completed_roots":rows.size(),
			"prior":prior,"alternative":best}

	func run(s: ChessCoreState) -> Dictionary:
		# Replay the ordinary selection against a fresh CPU/model. This
		# branch has no search score, duration or depth of its own.
		if not replay.is_empty():
			return {"depth":0,"stop":"","status":"replay","iterations":[],
				"line":[replay],"value":null,"leaves":0}
		var r := super.run(s)
		return handoff(r, root_rows, assumptions.sampled_steps > 0)

	static func handoff(r: Dictionary, rows: Array, sampled: bool) -> Dictionary:
		var pair := prefer(r, rows, sampled)
		if not pair.is_empty():
			r["pair"] = pair
			r.status = "partial_comparison"
			r.line = [pair.alternative.action]
			r.value = null
		return r


var replay := {}


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := super._cpu(model,side)
	if side == model.current_turn:
		var engine := PairLadder.new()
		engine.depth_limit = depth
		engine.replay = replay
		active.engine = engine
	return cpu


func _play(item: Dictionary) -> Dictionary:
	var result := await super._play(item)
	if not result.is_empty() and result.search.has("pair"):
		replay = result.search.pair.prior.action
		var ordinary := await super._play(item)
		replay = {}
		if ordinary.is_empty(): return {}
		result["ordinary"] = ordinary.played
	return result
