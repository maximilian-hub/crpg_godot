extends RefCounted
## Independent check of the offline prototype's certificates. Never interpret
## an escape from ONE setup as safety against every enemy setup.
const Oracle := preload("res://tools/dupre_previous_defense_audit.gd")
const Wire := preload("res://tools/dupre_last_defense_audit.gd")
const Probe := preload("res://tools/dupre_king_net_probe.gd")
const ReserveProbe := preload("res://tools/dupre_quiet_check_order.gd")

static func find_action(s: ChessCoreState, descriptor: Dictionary) -> ChessCoreAction:
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		if Oracle.matches(Wire.descriptor(a), descriptor): return a
	return null

static func verify(s: ChessCoreState, proof: Dictionary, side: String) -> bool:
	if proof.status == "unknown": return true
	if proof.status == "escape":
		var a := find_action(s, proof.defense)
		return a != null and Oracle.immediate(Oracle.step(s, a), side).status == "holds"
	if proof.status != "loss": return false
	var legal := ClassicChessCore.legal_actions(s, side)
	if legal.is_empty() or legal.size() != proof.hits.size(): return false
	var seen := {}
	for pair in proof.hits:
		var a := find_action(s, pair.defense)
		if a == null or seen.has(a.key()): return false
		seen[a.key()] = true
		var child := Oracle.step(s, a)
		if pair.get("terminal", false):
			if Oracle.outcome(child, side) != "loses": return false
			continue
		if child == null or child.current_turn == side or child.battle_over: return false
		var hit := find_action(child, pair.hit)
		if hit == null or Oracle.outcome(Oracle.step(child, hit), side) != "loses": return false
	return true

static func run(position: ChessPosition, study: Dictionary, alternative: Dictionary, events: Array) -> Dictionary:
	var imported := ClassicChessCore.import_position(position)
	if not imported.ok: return {"error":"invalid root"}
	var s: ChessCoreState = imported.state
	var side := s.current_turn
	var probe := Probe.new(null)
	var cases := [{"root":study.root, "setup":study.setup}]
	if not alternative.is_empty(): cases.append({"root":alternative, "setup":study.setup})
	for e in events: cases.append(e)
	var rows := []
	for c in cases:
		var leaf := s
		for d: Dictionary in [c.root, c.setup]:
			var a := find_action(leaf, d)
			if a == null: return {"error":"non-legal replay step"}
			leaf = Oracle.step(leaf, a)
			if leaf == null: return {"error":"unsettled replay"}
		var expected := Oracle.escape(leaf, side)
		if not c.has("hits"):
			var bounded := {"status":"not triggered"}
			var bypass := {}
			if Probe.eligible(leaf, side):
				if (await probe.examine(leaf, side, 1)).status != "unknown":
					return {"error":"partial probe claimed a result on the control board"}
				bounded = await probe.examine(leaf, side, Probe.LEAF_LIMIT)
				if not verify(leaf, bounded, side): return {"error":"invalid standalone certificate"}
			elif expected.status == "holds":
				# Verify the escape branch too, independently of the cheap trigger.
				bypass = await probe.examine(leaf, side, Probe.LEAF_LIMIT)
				if bypass.status != "escape" or not verify(leaf, bypass, side):
					return {"error":"expected an independently checkable escape on this safe control"}
			if bounded.status == "loss":
				var partial := bounded.duplicate(true)
				partial.hits.pop_back()
				if verify(leaf, partial, side): return {"error":"incomplete certificate accepted"}
				# Even on a known losing board, neither cutoff can mint a loss.
				var capped := ReserveProbe.new(null)
				capped.reserve = true
				capped.steps = ReserveProbe.DECISION_PROOF_CAP - 1
				if (await capped.examine(leaf, side, Probe.LEAF_LIMIT)).status != "unknown" or capped.steps != ReserveProbe.DECISION_PROOF_CAP:
					return {"error":"decision-wide resolution guard did not stop an unfinished proof"}
				var expired := ReserveProbe.new(null)
				expired.reserve = true
				expired.reserve_clock_end = 0
				if (await expired.examine(leaf, side, Probe.LEAF_LIMIT)).status != "unknown" or expired.steps != 0:
					return {"error":"expired optional clock did not abstain"}
			if (bounded.status == "escape" and expected.status != "holds") or (bounded.status == "loss" and expected.status != "loses"):
				return {"error":"bounded result disagrees with independent oracle"}
			rows.append({"oracle":expected.status,"bounded":bounded,"bypassed_gate":bypass})
		elif expected.status != "loses" or not verify(leaf, c, side):
			return {"error":"invalid search certificate"}
	return {"positions":rows,"certificates_checked":events.size()}
