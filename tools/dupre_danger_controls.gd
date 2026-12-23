extends "res://tools/dupre_supplement.gd"
## Pre-trial survival sets for small development boards. No Dupré evaluation,
## prompt policy, attack screen or proposed answer is used to mark a route.
const Boards := preload("res://tests/headless/dupre_choice_characterization.gd")
const SETUPS := {
	"block":[["classic_king","white",7,0],["queen","white",3,5],
		["classic_king","black",5,1],["rook","black",7,7]],
	"net":[["classic_king","white",7,0],["knight","white",3,1],
		["classic_king","black",5,1],["rook","black",4,7],["pawn","black",2,3]],
	"stun":[["classic_king","white",7,0],["pawn","white",5,2],["pawn","white",5,5],
		["classic_king","black",0,7],["knight","black",4,3]]
}
var actor := ""
var transitions := 0


func step(s: ChessCoreState,a: ChessCoreAction) -> ChessCoreState:
	var result := ClassicChessCore.resolve_action(s,a,false)
	transitions += 1
	if not _require(result.status==OK_STEP and result.state.random_states==s.random_states,
			"unexpected choice, chance or rejection"): return null
	return result.state


# At each settled turn the defender needs one successful answer and the
# attacker needs one refutation. Omit only branches made irrelevant by that
# quantifier. Reaching the cutoff alive says nothing about the eventual result.
func survives(s: ChessCoreState,left: int) -> bool:
	if s==null: return false
	if s.battle_over: return s.battle_result in [actor,"draw"]
	if left==0: return true
	var defending := s.current_turn==actor
	var actions := Audit.threats_first(s)
	if not _require(not actions.is_empty(),"unsettled turn"): return false
	for action in actions:
		if survives(step(s,action),left-1)==defending: return defending
	return not defending


func proof(s: ChessCoreState) -> Array:
	var roots := []
	for a in ClassicChessCore.legal_actions(s,actor):
		var child := step(s,a)
		if not _require(child!=null and not child.battle_over and child.current_turn!=actor,
				"expected opposing setup"): return []
		var row := {"action":Desc.descriptor(a),"move":_move(a),"holds_two":true,"holds_four":true}
		var replies := Audit.threats_first(child)
		if not _require(not replies.is_empty(),"missing opposing setup"): return []
		for reply in replies:
			var after := step(child,reply)
			if not survives(after,0):
				row.holds_two = false
				row.holds_four = false
				row["refutation"] = _move(reply)
				break
			if row.holds_four and not survives(after,2):
				row.holds_four = false
				row["refutation"] = _move(reply)
		roots.append(row)
	return roots


func _run() -> void:
	var boards := Boards.new()
	var controls := PackedStringArray()
	for name in SETUPS:
		for hp in [1,2]:
			for side in ["white","black"]:
				actor = side
				label = "%s_%d_%s" % [name,hp,actor]
				var units: Array = SETUPS[name].duplicate(true)
				if side=="black":
					for u in units:
						u[1] = "black" if u[1]=="white" else "white"
						u[2] = 7-u[2]
				var pos := boards._board(units,actor)
				pos.pieces[0].max_hp = hp
				pos.pieces[0].current_hp = hp
				if name=="stun":
					pos.pieces[0].stunned = true
					pos.pieces[0].stun_timer = 2
				var position := ChessPositionCodec.to_dictionary(pos)
				transitions = 0
				var roots := proof(_decode(position))
				var lines := PackedStringArray()
				for row in roots: lines.append(JSON.stringify(row))
				controls.append(JSON.stringify(label)+':{"position":'+JSON.stringify(position)+
						',"transitions":'+str(transitions)+',"roots":[\n'+",\n".join(lines)+"\n]}")
				print(label," roots ",roots.size()," safe in two ",roots.filter(func(r): return r.holds_two).size(),
						" safe in four ",roots.filter(func(r): return r.holds_four).map(func(r):return r.move),
						" work ",transitions)
	boards.free()
	if errors.is_empty():
		var file := FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
		if _require(file!=null,"cannot create output"):
			file.store_string("{\n"+",\n".join(controls)+"\n}\n")
			file.close()
	for error in errors: printerr("INVALID ",error)
	quit(0 if errors.is_empty() else 1)
