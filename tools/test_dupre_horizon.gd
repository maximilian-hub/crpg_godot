extends SceneTree
## Independent, unpruned references for the three declared leaf rules.
const Probe := preload("res://tools/dupre_exchange_probe.gd")
const Leaf := preload("res://tools/dupre_terminal_leaf.gd")
const Census := preload("res://tools/dupre_repeat_census.gd")
const B := preload("res://scripts/ai/dupre_classic_core_backend.gd")
var failures := []
var checks := 0
var count := 0
var extra := 0


func check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok: failures.append(reason)


func put(s: ChessCoreState, side: String, kind: StringName, at: Vector2i) -> void:
	var piece := ChessCorePiece.new()
	piece.type_id = kind
	piece.piece_id = "p%d" % s.pieces.size()
	piece.coordinate = at
	piece.color = side
	piece.has_moved = true
	piece.current_hp = 1
	piece.max_hp = 1
	s.add_piece(piece)


func kings(second := Vector2i(0,7)) -> ChessCoreState:
	var s := ChessCoreState.new()
	put(s,"white",&"classic_king",Vector2i(7,0))
	put(s,"black",&"classic_king",second)
	return s


func searcher(mode: String) -> Leaf:
	var e: Leaf = Probe.Exchange.new() if mode == "exchange" else Probe.Horizon.new()
	e.enabled = mode != "plain"
	e.perspective = "white"
	e.assumptions = B.Assumptions.new()
	e.order = "tactical"
	e.terminal_distance = true
	return e


# On these Classic positions all captures displace the attacker and there
# are no prompts. Enumerate *every* legal move to identify an actual kill.
# For the exchange option, derive the contested square from the predecessor
# and submitted action, independently of last_move and the optimized screen.
func reference(s: ChessCoreState, e: Leaf, mode: String, ply: int, roots: Dictionary,
		square := Vector2i(-1,-1)) -> float:
	if s.battle_over or (ply == 3 and mode == "plain"): return e.score(s,ply)
	var maximize := s.current_turn == e.perspective
	var best := -INF if maximize else INF
	if ply >= 3: best = e.score(s,ply)
	for action in ClassicChessCore.legal_actions(s,s.current_turn):
		var step := ClassicChessCore.resolve_action(s,action,false)
		count += 1
		if step.status != ChessCoreStepResult.Status.COMPLETED:
			failures.append("unsettled oracle")
			return 0.0
		var taken := s.occupant(action.target)
		var captures := taken != null and not taken.is_king() and step.state.piece_by_id(taken.piece_id) == null
		if ply >= 3:
			if step.state.battle_over and step.state.battle_result == s.current_turn:
				return e.score(step.state,ply+1)
			if mode != "exchange" or not captures or ply >= 5 or square != action.target: continue
			extra += 1
		var next := action.target if captures else Vector2i(-1,-1)
		var value := reference(step.state,e,mode,ply+1,roots,next)
		if ply == 0: roots[Leaf.identity(B.describe(action))] = value
		best = maxf(best,value) if maximize else minf(best,value)
	return best


func compare(s: ChessCoreState, label: String) -> void:
	var before := Census.state_bytes(s)
	for mode in ["plain","kill","exchange"]:
		var e := searcher(mode)
		var expected := {}
		var value := reference(s,e,mode,0,expected)
		var best := expected.keys().filter(func(k): return expected[k] == value)
		for open in [true,false]:
			e = searcher(mode)
			e.exact_roots = open
			var r := e.run(s)
			var msg := "%s/%s open=%s" % [label,mode,open]
			check(r.depth == 3 and r.value == value and JSON.stringify(r.line[0]) in best, msg+" choice")
			if open:
				var full := {}
				for row in r.root_rows:
					check(row.bound == "exact",msg+" bound")
					full[JSON.stringify(row.action)] = row.value
				check(full == expected, msg+" full values and optimal set")
			check(Census.state_bytes(s) == before, msg+" changed source or streams")


func tactical(valuable: bool) -> ChessCoreState:
	var s := kings()
	s.current_turn = "black"
	# The white rook on d7 can only retake on d5 after d6 is vacated.
	put(s,"white",&"queen" if valuable else &"pawn",Vector2i(3,3))
	put(s,"black",&"rook",Vector2i(2,3))
	put(s,"white",&"rook",Vector2i(1,3))
	return s


func direct(e: Probe.Exchange, s: ChessCoreState) -> Dictionary:
	var before := Census.state_bytes(s)
	var r := e.continuation(s,Vector2i(3,3),3,2,-INF,INF)
	check(before == Census.state_bytes(s),"recapture mutated source")
	return r


func _initialize() -> void:
	compare(kings(Vector2i(5,2)),"contact")
	var s := kings()
	put(s,"white",&"pawn",Vector2i(5,3))
	put(s,"black",&"pawn",Vector2i(3,4))
	put(s,"black",&"pawn",Vector2i(2,5))
	compare(s,"recapture")
	check(extra > 0,"exhaustive search reached no contested square")
	for valuable in [true,false]:
		var board := tactical(valuable)
		var e := Probe.Exchange.new()
		e.perspective = "white"
		e.terminal_distance = true
		var r := direct(e,board)
		check(e.captures == 2 and e.counters == 1 and e.resolutions == 2,"charge both captures")
		check(r.line.size() == (2 if valuable else 0),"take valuable piece or decline poisoned pawn")
		check(r.value == (50.0 if valuable else e.score(board,3)),"full exchange score")
		board.current_turn = "white"
		e = Probe.Exchange.new()
		e.perspective = "white"
		check(direct(e,board).line.is_empty() and e.resolutions == 0,"same actor cannot recapture own piece")
	for fault in ["clock","work","invalid"]:
		var e := Probe.Exchange.new()
		e.perspective = "white"
		if fault == "clock": e.after_step = func(p,_step): p.deadline = Time.get_ticks_usec()-1
		if fault == "work": e.work_limit = 1
		if fault == "invalid": e.after_step = func(_p,step): step.status = ChessCoreStepResult.Status.REJECTED
		check(direct(e,tactical(true)).is_empty() and e.resolutions == 1,"never publish interrupted exchange "+fault)
		check(e.stop == ("invalid_resolution" if fault == "invalid" else fault),"stop reason "+fault)
	for note in failures: printerr(note)
	print("Horizon: ",checks," checks, ",count," reference transitions, ",extra," extra captures, ",failures.size()," failures")
	quit(0 if failures.is_empty() else 1)
