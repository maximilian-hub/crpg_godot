extends RefCounted
## Offline four-half-move witness checker. Never used by the game or by
## a timed decision. Quantify over legal actions, not over Dupre's shortlist.
const Last := preload("res://tools/dupre_last_defense_audit.gd")
const Backend := preload("res://scripts/ai/dupre_classic_core_backend.gd")

static func matches(a: Dictionary, d: Dictionary) -> bool:
	if a.piece_id != d.piece_id or int(a.kind) != int(d.kind) or a.path.size() != d.path.size(): return false
	for field in ["from", "target"]:
		if Vector2i(int(a[field][0]), int(a[field][1])) != Vector2i(int(d[field][0]), int(d[field][1])): return false
	for i in a.path.size():
		if Vector2i(int(a.path[i][0]), int(a.path[i][1])) != Vector2i(int(d.path[i][0]), int(d.path[i][1])): return false
	return true

static func step(s: ChessCoreState, a: ChessCoreAction) -> ChessCoreState:
	var r := Backend.resolve(s, Backend.describe(a))
	return r.state if r.status == ChessCoreStepResult.Status.COMPLETED else null

static func outcome(s: ChessCoreState, own: String) -> String:
	if s == null: return "unknown"
	if not s.battle_over: return "live"
	if s.battle_result == own or s.battle_result == "draw": return "holds"
	if s.battle_result == ("white" if own == "black" else "black"): return "loses"
	return "unknown"

## Check likely king hits first to find loss witnesses cheaply. Every legal
## reply is still examined before a root is called survivable.
static func threats_first(s: ChessCoreState) -> Array[ChessCoreAction]:
	var first: Array[ChessCoreAction] = []
	var rest: Array[ChessCoreAction] = []
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		var target: ChessCorePiece = s.occupancy.get(a.target)
		if target != null and target.is_king() and target.color != a.color: first.append(a)
		else: rest.append(a)
	first.append_array(rest)
	return first

static func immediate(s: ChessCoreState, own: String) -> Dictionary:
	var terminal := outcome(s, own)
	if terminal != "live": return {"status":terminal}
	if s.current_turn == own: return {"status":"unknown", "retained_turn":true}
	var replies := threats_first(s)
	var uncertain := replies.is_empty()
	for a in replies:
		var result := outcome(step(s, a), own)
		if result == "unknown": uncertain = true
		if result == "loses": return {"status":"loses", "hit":Last.descriptor(a)}
	return {"status":"unknown" if uncertain else "holds", "reply_count":replies.size()}

## Given the board after an enemy setup, does at least one defense survive
## ALL next replies? No inferred win from an illegal or unsettled branch.
static func escape(s: ChessCoreState, own: String, enumerate_defenses := false) -> Dictionary:
	var terminal := outcome(s, own)
	if terminal != "live": return {"status":terminal}
	# Extra enemy turn: not the alternating threat studied here.
	if s.current_turn != own: return {"status":"unknown"}
	var actions := threats_first(s)
	var uncertain := actions.is_empty()
	var witnesses := []
	var first := {}
	var losses := 0
	for a in actions:
		var res := immediate(step(s, a), own)
		if res.status == "unknown": uncertain = true
		if res.status == "loses": losses += 1
		if res.status == "holds":
			res.defense = Last.descriptor(a)
			if not enumerate_defenses: return res
			if first.is_empty(): first = res
			witnesses.append({"defense":res.defense, "quiescence":Backend.classify_quiescence(s, a)})
	if enumerate_defenses and not first.is_empty():
		first.merge({"witnesses":witnesses, "losing_answers":losses, "answers":actions.size(),
			"unknown_answers":actions.size() - losses - witnesses.size()})
		return first
	return {"status":"unknown" if uncertain else "loses", "defenses":actions.size()}

static func differences(s: ChessCoreState, archived: Dictionary) -> Array:
	if s == null: return ["unsettled"]
	var expected := ChessPositionCodec.from_dictionary(archived)
	if expected.position == null: return ["invalid_archive"]
	var left := ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(s))
	var right := ChessPositionCodec.to_dictionary(expected.position)
	var changed := []
	for k in left:
		if JSON.stringify(left[k]) == JSON.stringify(right[k]): continue
		if k not in ["pieces", "tile_effects", "autonomous_entities"]:
			changed.append(k)
			continue
		var by_id := {}
		for item in right[k]: by_id[item.id] = item
		for item in left[k]:
			if not by_id.has(item.id):
				changed.append("%s.%s.added" % [k, item.id])
				continue
			for field in item:
				if JSON.stringify(item[field]) != JSON.stringify(by_id[item.id].get(field)):
					changed.append("%s.%s.%s" % [k, item.id, field])
			by_id.erase(item.id)
		for id in by_id: changed.append("%s.%s.absent" % [k, id])
	return changed

static func audit(position: ChessPosition, study: Dictionary, choice: Dictionary, enumerate_recorded_defenses := false) -> Dictionary:
	var imported := ClassicChessCore.import_position(position)
	if not imported.ok: return {"error":"invalid root"}
	var s: ChessCoreState = imported.state
	var own := s.current_turn
	var rows := []
	var historical := {}
	for a in ClassicChessCore.legal_actions(s, own):
		var descriptor := Last.descriptor(a)
		if not choice.is_empty() and not matches(descriptor, choice): continue
		var child := step(s, a)
		var direct := immediate(child, own)
		var row := {"action":descriptor, "immediate":direct, "setup":{"status":"not tested"}}
		rows.append(row)
		var recorded := matches(descriptor, study.root)
		if recorded: historical["after_root_diff"] = differences(child, study.after_root)
		if outcome(child, own) != "live" or child.current_turn == own:
			row.setup = {"status":"no enemy turn" if child != null else "unknown"}
			continue
		var examined := 0
		var uncertain := false
		var replies := threats_first(child)
		for b in replies:
			var same := matches(Last.descriptor(b), study.setup)
			if choice.is_empty() and not same: continue
			var after := step(child, b)
			var answer := escape(after, own, enumerate_recorded_defenses and same)
			examined += 1
			if same:
				row.setup = answer
				if recorded: historical["after_setup_diff"] = differences(after, study.after_setup)
			if not choice.is_empty() and answer.status == "loses":
				return {"roots":rows, "status":"refuted", "setup":Last.descriptor(b), "answer":answer, "tested":examined, "total":replies.size()}
			if answer.status == "unknown": uncertain = true
			if choice.is_empty(): break
		if not choice.is_empty():
			return {"roots":rows, "status":"unknown" if uncertain or replies.is_empty() else "holds all setups", "tested":examined, "total":replies.size()}
		if examined == 0: row.setup = {"status":"not legal"}
	if not choice.is_empty():
		if rows.size() != 1: return {"error":"missing or ambiguous challenge action"}
		return {"roots":rows, "status":rows[0].immediate.status}
	return {"roots":rows, "historical":historical}
