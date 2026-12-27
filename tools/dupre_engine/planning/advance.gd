extends "res://tools/dupre_engine/lines.gd"
## Settle a forecast under the same explicit promotion + prompt policy
## as the score oracle, returning the authentic state for a fresh decision.
var last: ChessCoreState
var observations := []


func resolve(s: ChessCoreState, a: ChessCoreAction, option = null) -> ChessCoreStepResult:
	var step := super.resolve(s,a,option)
	if step == null: return null
	last = step.state
	for e in step.events:
		if e.kind in [&"arc_mortar_impact", &"piece_damaged", &"piece_destroyed", &"turn_passed", &"battle_ended"]:
			observations.append({"kind":String(e.kind), "data":plain(e.data)})
	return step


func _grade(item: Dictionary) -> Dictionary:
	last = null
	observations.clear()
	var data := super._grade(item)
	if not _require(last != null and last.pending_choice == null,"incomplete line"): return {}
	data.position = _position(last)
	data.events = observations.duplicate()
	if item.get("legal",false):
		data.legal = []
		for a in ClassicChessCore.legal_actions(last, last.current_turn):
			data.legal.append(plain(Desc.descriptor(a)))
	last = null
	return data
