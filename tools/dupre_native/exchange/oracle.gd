extends "res://tools/dupre_native/rules.gd"
## Exhaustive reference for the two Classic exchange positions. No windows,
## move ordering, native scores or hints. Every active piece has one HP.
var grader := Ladder.new()
var work := 0
var mode := 0
const NONE := Vector2i(-1,-1)


func step(s: ChessCoreState,a: ChessCoreAction) -> ChessCoreState:
	work += 1
	var result := ClassicChessCore.resolve_action(s,a,false)
	if not _require(result.status==OK_STEP and result.state.current_turn!=s.current_turn or
			result.status==OK_STEP and result.state.battle_over,"non-Classic continuation"): return null
	return result.state


func exposed(s: ChessCoreState, side: String) -> bool:
	for p in s.pieces:
		if p.is_king() and p.color==side:
			var foe := "white" if side=="black" else "black"
			return not ClassicChessCore.attackers(s,p.coordinate,foe).is_empty()
	return false


func evaluate(s: ChessCoreState, ply: int, square: Vector2i, extra: int) -> int:
	var base := int(grader.score(s,ply))
	if s.battle_over: return base
	if ply>=3:
		var foe := "white" if s.current_turn=="black" else "black"
		if exposed(s,foe):
			for a in Audit.threats_first(s):
				var target := s.occupant(a.target)
				if target!=null and target.is_king():
					var killed := step(s,a)
					_require(killed.battle_result==s.current_turn,"king survived")
					return int(grader.score(killed,ply+1))
		if extra==0 or (mode in [1,2,4] and square==NONE): return base
	var maximize := s.current_turn==grader.perspective
	var actions := ClassicChessCore.legal_actions(s,s.current_turn)
	var best := -2000000 if maximize else 2000000
	if ply>=3 and not exposed(s,s.current_turn):
		if mode==5: return base
		var candidates: Array[ChessCoreAction] = []
		for a in actions:
			if s.occupant(a.target)!=null and (mode==3 or a.target==square): candidates.append(a)
		if candidates.is_empty(): return base
		for a in actions:
			if s.occupant(a.target)!=null: continue
			var quiet := step(s,a)
			if not exposed(quiet,s.current_turn) and grader.score(quiet,ply+1)==base:
				actions = candidates
				best = base
				break
	for a in actions:
		var before := s.occupant(a.target)
		var next := step(s,a)
		var contested := NONE
		if before!=null and next.piece_by_id(before.piece_id)==null:
			var p := s.piece_by_id(a.piece_id)
			if mode!=4 or ply!=2 or (not p.is_king() and not before.is_king() and
					Backend._material_value(p)>Backend._material_value(before)):
				contested = a.target
		var child := evaluate(next,ply+1,contested,extra-int(ply>=3))
		best = maxi(best,child) if maximize else mini(best,child)
	return best


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	mode = int(item.mode)
	work = 0
	grade_setup(s)
	var scores := {}
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		scores[_move(a)] = evaluate(step(s,a),1,NONE,mini(2,mode))
	return {"id":item.id,"scores":scores,"work":work}


func grade_setup(s: ChessCoreState) -> void:
	grader.perspective = s.current_turn
	grader.terminal_distance = true
	for p in s.pieces:
		_require(p.type_id in [&"classic_king",&"pawn",&"queen",&"rook"] and p.current_hp==1 and
				p.has_moved and p.attack_power==1 and not p.stunned,"unexpected exchange board")
