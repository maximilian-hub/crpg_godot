extends RefCounted
## Independent and untimed. Never called from decision-making.
const Cert := preload("res://tools/dupre_king_net_check.gd")
const Oracle := preload("res://tools/dupre_previous_defense_audit.gd")

class AlarmGateControl extends "res://tools/dupre_alarm_recovery.gd":
	func _search_is_current() -> bool: return true
	func _cooperate() -> int: return 0

## Run the exact new immediate-loss gate on every legal root, including
## candidates never reached before the timed pass found a replacement.
static func controls(position: ChessPosition) -> Dictionary:
	var imported := ClassicChessCore.import_position(position)
	if not imported.ok: return {"error":"invalid position"}
	var root: ChessCoreState = imported.state
	var checked := 0
	var losses := 0
	var side := root.current_turn
	for action in ClassicChessCore.legal_actions(root,side):
		var child := Oracle.step(root,action)
		var ref := Oracle.immediate(child,side)
		var probe := AlarmGateControl.new(null)
		probe.think_budget_msec = -1
		probe.max_reply_leaves = -1
		probe.last_profile = {"core_resolution_count":0}
		var actual := await probe.immediate(child,side)
		if ref.status == "unknown" or actual.status != ref.status: return {"error":"incorrect immediate gate"}
		losses += int(actual.status == "loses")
		checked += 1
		if ref.status == "holds" and ref.get("reply_count",0) > 1:
			probe.extra = probe.EXTRA_LIMIT - 1
			if (await probe.immediate(child,side)).status != "unknown" or probe.extra != probe.EXTRA_LIMIT:
				return {"error":"incomplete immediate screen claimed safety"}
	return {"checked":checked,"immediate_losses":losses}

static func follow(s: ChessCoreState, d: Dictionary) -> ChessCoreState:
	if s == null: return null
	var action := Cert.find_action(s,d)
	return Oracle.step(s,action) if action != null else null

static func run(position: ChessPosition, trial: Dictionary) -> Dictionary:
	var imported := ClassicChessCore.import_position(position)
	if not imported.ok: return {"error":"invalid position"}
	var root: ChessCoreState = imported.state
	var side := root.current_turn
	var search: Dictionary = trial.king_net
	var recovery: Dictionary = search.recovery
	if recovery.is_empty(): return {"checked":0}
	if search.losses.size() != 1 or not Oracle.matches(search.losses[0].setup,recovery.alarm):
		return {"error":"alarm without original loss"}
	var checked := 0
	for item in [[search.losses[0].root,search.losses[0]], [recovery.incumbent,recovery.incumbent_test]]:
		var claim: Dictionary = item[1]
		if claim.get("status","unknown") == "unknown": continue
		var leaf := follow(follow(root,item[0]), recovery.alarm)
		if leaf == null or not Cert.verify(leaf, claim, side): return {"error":"invalid root-specific certificate"}
		checked += 1
	var winners := 0
	for row in recovery.tested_roots:
		var child := follow(root,row.root)
		if row.status == "immediate_loss":
			if Oracle.outcome(follow(child,row.hit),side) != "loses": return {"error":"invalid immediate loss"}
		if not row.has("answer"): continue
		var leaf := follow(child,recovery.alarm)
		if leaf == null or not Cert.verify(leaf,row.answer,side): return {"error":"invalid answer to setup"}
		checked += 1
		if row.status != "answers_alarm": continue
		var immediate := Oracle.immediate(child,side)
		if immediate.status != "holds" or row.immediate.status != "holds" or int(immediate.reply_count) != int(row.immediate.tested):
			return {"error":"not all immediate replies survived"}
		var chosen: Array = trial.legal.filter(func(d): return Oracle.matches(d,row.root))
		if chosen.size() != 1 or not Oracle.matches(row.root,trial.chosen_native): return {"error":"wrong replacement"}
		winners += 1
	if winners != int(recovery.result == "replaced"): return {"error":"missing or ambiguous replacement"}
	if winners and (recovery.incumbent_test.get("status") != "loss" or not trial.performance.unverified):
		return {"error":"replacement lacks a proved loss or claimed general verification"}
	return {"checked":checked, "replaced":winners==1}
