extends "res://tools/dupre_win_probe.gd"
## Exercise the exact first-iteration boundary and the independent replay.
const Controls := preload("res://tests/headless/dupre_choice_characterization.gd")
const Census := preload("res://tools/dupre_repeat_census.gd")
var boards := Controls.new()
var checks := 0


func check(ok: bool, why: String) -> void:
	checks += 1
	_require(ok,why)


func engine(order := "native") -> WinLadder:
	var e := WinLadder.new()
	e.depth_limit = 2
	e.terminal_distance = true
	e.order = order
	e.assumptions = Backend.Assumptions.new()
	return e


func wins(side: String) -> ChessCoreState:
	var enemy := "black" if side == "white" else "white"
	return _decode(ChessPositionCodec.to_dictionary(boards._board([
		["classic_king",side,7,7],["classic_king",enemy,0,0],
		["rook",side,7,0],["rook",side,0,7]],side)))


func boundaries(side: String) -> void:
	label = side
	var s := wins(side)
	var before := Census.state_bytes(s)
	var legal := ClassicChessCore.legal_actions(s,side)
	var winning := []
	for a in legal:
		var step := ClassicChessCore.resolve_action(s,a,false)
		check(step.status == OK_STEP,"unsettled small control")
		if step.state.battle_over and step.state.battle_result == side:
			winning.append(Desc.descriptor(a))
	check(winning.size()==2,"two different wins")
	for order in ["native","reverse"]:
		var expected: Dictionary = winning.front() if order=="native" else winning.back()
		var n := legal.size()
		for clock in [false,true]:
			for cut in [n-1,n,n+1,n+2]:
				var e := engine(order)
				if clock:
					e.after_step = func(search, _step):
						if search.resolutions == cut: search.deadline = 0
				else:
					e.work_limit = cut
				var r := e.run(s)
				var committed: bool = cut > n if clock else cut >= n
				var proved: bool = cut > n+1 if clock else cut >= n+1
				check(r.depth==int(committed) and r.attempted==1,"no fictitious depth")
				check(r.iterations.size()==r.depth and r.resolutions==mini(cut,n+1),"charged check")
				check((r.verification=="won")==proved,"proof across interruption")
				check(r.stop==("" if proved else ("clock" if clock else "work")),"stop reason")
				if committed:
					check(r.line==[expected] and r.value==999999,"last complete selection")
					check(r.iterations[0].resolutions==n,"no verification in depth count")
				else:
					check(r.status=="unverified_fallback" and r.value==null,"interrupted first depth")
		var flat := engine(order)
		flat.terminal_distance = false
		var full := flat.run(s)
		check(full.depth==2 and full.verification=="none","flat scoring continued")
	check(before==Census.state_bytes(s),"search changed original board")


# Feed a deliberately untrustworthy score to the check. The actual rules
# must establish the terminal result, even with an apparently exact root.
func candidate(s: ChessCoreState, a: ChessCoreAction, bound := "exact", mutate := "") -> WinLadder:
	var e := engine()
	e.perspective = s.current_turn
	e.initial_streams = s.random_states.duplicate()
	var legal := ClassicChessCore.legal_actions(s,s.current_turn)
	var selected := Desc.descriptor(a)
	for other in legal:
		var move := Desc.descriptor(other)
		e.root_rows.append({"action":move,"bound":bound,"value":999999 if move==selected else 0})
	if mutate == "path": selected.path.append([7,7])
	if mutate == "missing": e.root_rows.pop_back()
	if mutate in ["draw","opponent"]:
		e.after_step = func(_search, step):
			step.state.battle_result = "draw" if mutate=="draw" else "black"
	var accepted := e.stop_after_first(s,legal,{"value":999999,"line":[selected]})
	check(not accepted and e.verification!="won","accepted "+label+" "+bound+" "+mutate)
	return e


func denials() -> void:
	label = "incomplete or altered result"
	var s := wins("white")
	var hit := _find(s,"a1a8")
	for bound in ["upper","lower"]:
		check(candidate(s,hit,bound).resolutions==0,"bound was replayed")
	for kind in ["path","missing","draw","opponent"]:
		var e := candidate(s,hit,"exact",kind)
		check(e.resolutions==int(kind in ["draw","opponent"]),"verification cost "+kind)
	label = "delayed archer shot"
	s = _decode(ChessPositionCodec.to_dictionary(boards._board([
		["archer_king","white",4,4],["classic_king","black",2,4],["rook","white",2,0]])))
	var draw := _find(s,"e4e6")
	check(not ClassicChessCore.resolve_action(s,draw,false).state.battle_over,"expected delayed shot")
	check(candidate(s,draw).resolutions==1,"recheck delayed action")
	for side in ["white","black"]:
		for kind in [&"promotion",&"movement_type_grant",&"raise_dead",&"split",&"engulf_release"]:
			label = side+" "+String(kind)
			var fixture := boards._fixture(kind,side)
			s = _decode(ChessPositionCodec.to_dictionary(fixture.pos))
			var action := boards._find(s,fixture.origin,fixture.target,kind==&"movement_type_grant")
			if not _require(action!=null,"missing prompt action"): continue
			check(ClassicChessCore.resolve_action(s,action,false).status==PENDING,"expected prompt")
			check(candidate(s,action).resolutions==1,"prompt rechecked once")
	label = "sampled win"
	var hits := 0
	for seed_value in range(1,7):
		var pos := boards._chance_board(&"archer_volley")
		pos.random_states.archer_volley = ClassicChessCore.seeded_random_state(seed_value)
		s = _decode(ChessPositionCodec.to_dictionary(pos))
		var volley := _find(s,"@c3c3")
		var outcome := ClassicChessCore.resolve_action(s,volley,false)
		if outcome.state.battle_over: hits += 1
		check(candidate(s,volley).resolutions==1,"sampled action rechecked")
		var result := engine().run(s)
		check(result.verification!="won" and result.depth==2,"sampled victory cannot end iteration")
	check(hits==4,"expected both winning and nonwinning samples")


func _run() -> void:
	for side in ["white","black"]: boundaries(side)
	denials()
	boards.free()
	for error in errors: printerr("INVALID ",error)
	print("First-iteration checks ",checks,", failures ",errors.size())
	quit(0 if errors.is_empty() else 1)
