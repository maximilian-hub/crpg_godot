extends SceneTree
## Offline grading only. No search decision receives these challenges.
const Audit = preload("res://tools/dupre_previous_defense_audit.gd")
const Desc = preload("res://tools/dupre_last_defense_audit.gd")
var failed := false

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var f: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var choices: Array = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var initial := ClassicChessCore.import_position(ChessPositionCodec.from_dictionary(f.position).position)
	if not initial.ok:
		quit(1)
		return
	var state: ChessCoreState = initial.state
	var rows := []
	for a in ClassicChessCore.legal_actions(state,state.current_turn):
		var action := Desc.descriptor(a)
		if not choices.any(func(c): return Audit.matches(c,action)): continue
		var s := Audit.step(state,a)
		if s == null:
			failed = true
			continue
		var r := {"action":action}
		match String(args[2]):
			"race","race_control":
				# Every legal action (including first moves from unusual ranks).
				# Unresolved horizon endpoints aren't draws.
				var totals := {}
				r["first_promotion_or_king_result"] = race(s, 3, totals)
				r["four_ply_endpoints"] = totals
			"quarterly100":
				if not s.entities_by_id.has("entity_39"): failed = true
				var result := survive(s, "entity_39", 6)
				r["survive_to_impact"] = result
			"cannon34":
				var possible := []
				var escaped := []
				var escape_line := []
				var target := Vector2i(6,3) if a.kind==ChessCoreAction.Kind.MOVE else a.target # d2 covers d1/e1
				var area := CannonCoreRules.area(target)
				for reply in ClassicChessCore.legal_actions(s,s.current_turn):
					var t := Audit.step(s,reply)
					if t == null:
						failed = true
						continue
					var other := t.piece_by_id(reply.piece_id)
					if reply.from in area and other != null and other.coordinate not in area:
						escaped.append(Desc.descriptor(reply))
					if a.kind==ChessCoreAction.Kind.MOVE and t.current_turn==a.color:
						for next in ClassicChessCore.legal_actions(t,t.current_turn):
							if next.piece_id==a.piece_id and next.kind==ChessCoreAction.Kind.ACTIVE_ABILITY and next.target==target:
								possible.append(Desc.descriptor(reply))
								if escape_line.is_empty():
									var fired := Audit.step(t,next)
									if fired != null:
										for evasion in ClassicChessCore.legal_actions(fired,fired.current_turn):
											if evasion.from!=Vector2i(7,3): continue # d1 queen
											var escapes := Audit.step(fired,evasion)
											if escapes==null: continue
											var queen := escapes.piece_by_id(evasion.piece_id)
											if queen!=null and queen.type_id==&"queen" and queen.coordinate not in area:
												escape_line=[action,Desc.descriptor(reply),Desc.descriptor(next),Desc.descriptor(evasion)]
												break
								break
				r["target_area"] = str(area)
				r["replies_allowing_followup_shot"] = possible
				r["target_escape_examples"] = escaped
				r["escape_after_shot"] = escape_line
		rows.append(r)
	print("CHALLENGE ",JSON.stringify(rows))
	quit(1 if failed or rows.size()!=choices.size() else 0)

func race(s: ChessCoreState, left: int, totals: Dictionary) -> int:
	var label := ""
	if s.battle_over: label = "terminal:"+s.battle_result
	else:
		for p in s.pieces:
			if not p.is_king() and p.type_id != &"pawn": label = "promotion:"+p.color
	if label.is_empty() and left==0: label="still_live"
	if not label.is_empty():
		totals[label]=totals.get(label,0)+1
		return 1 if label.ends_with(":white") else -1 if label.ends_with(":black") else 0
	var actions := ClassicChessCore.legal_actions(s,s.current_turn)
	if actions.is_empty():
		failed=true
		return 0
	var value := -1 if s.current_turn=="white" else 1
	for a in actions:
		var t := Audit.step(s,a)
		if t == null: failed=true
		else:
			var child := race(t,left-1,totals)
			value = maxi(value, child) if s.current_turn=="white" else mini(value,child)
	return value

# Existential Black defense, universal White reply; only until the recorded
# projectile lands. 1 = survives, -1 = forced loss, 0 = unknown.
func survive(s: ChessCoreState, entity_id: String, left: int) -> int:
	if s.battle_over: return -1 if s.battle_result=="white" else 1
	if not s.entities_by_id.has(entity_id): return 1
	if left==0: return 0
	var existential := s.current_turn=="black"
	var sought := 1 if existential else -1
	var actions := Audit.threats_first(s)
	var unknown := actions.is_empty()
	for a in actions:
		var t := Audit.step(s,a)
		var value := survive(t,entity_id,left-1) if t!=null else 0
		if value==sought: return value
		if value==0: unknown=true
	return 0 if unknown else -sought
