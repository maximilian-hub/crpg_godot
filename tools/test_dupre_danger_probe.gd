extends "res://tools/test_dupre_terminal_leaf.gd"
## Test the candidate through its own counter, clock and promotion code.
const Probe := preload("res://tools/dupre_danger_probe.gd")
const Controls := preload("res://tests/headless/dupre_choice_characterization.gd")
const WindowProbe := preload("res://tools/dupre_danger_window.gd")


func trial(s: ChessCoreState,window := false) -> Probe.DangerLadder:
	var e := WindowProbe.WindowLadder.new() if window else Probe.DangerLadder.new()
	e.depth_limit = 3
	e.inspect_danger = true
	e.verify_immediate = true
	e.charge_all_choices = true
	e.terminal_distance = true
	e.perspective = "black"
	e.assumptions = Leaf.B.Assumptions.new()
	e.initial_streams = s.random_states.duplicate()
	return e


func frontier(s: ChessCoreState,e: Probe.DangerLadder,ply:=3) -> Dictionary:
	var saved := Census.state_bytes(s)
	var r := e.visit(s,0,-INF,INF,ply,"",false)
	check(saved==Census.state_bytes(s),"mutated position or RNG")
	return r


func eligibility() -> void:
	var hot := board(&"classic_king",1,Vector2i(6,1))
	for i in [1,2,3,4]:
		var e := trial(hot)
		var result := frontier(hot,e,i)
		check(e.extension.tested==int(i==3) and result.line.size()==int(i==3),"wrong horizon")
		if i==3: check(result.value==-999996,"wrong side of terminal")
	var plain := trial(hot)
	plain.inspect_danger = false
	check(frontier(hot,plain).line.is_empty() and plain.extension.tested==0,"control leakage")
	for fault in ["work","deadline","invalid","choice","random","prefix","draw","enemy"]:
		var e := trial(hot)
		if fault=="work": e.work_limit = 0
		if fault=="prefix": e.initial_streams["lunacy"] = "earlier"
		e.after_step = func(search,step):
			match fault:
				"deadline": search.deadline = 0
				"invalid": step.status = ChessCoreStepResult.Status.REJECTED
				"choice": step.status = ChessCoreStepResult.Status.PENDING_CHOICE
				"random": step.state.random_states["lunacy"] = "changed"
				"draw": step.state.battle_result = "draw"
				"enemy": step.state.battle_result = "black"
		var r := frontier(hot,e)
		check(e.extension.wins==0 and e.resolutions==e.extension.resolutions,"unpaid attempt "+fault)
		check(e.resolutions==int(fault not in ["work","prefix"]),"resolution count "+fault)
		if fault in ["work","deadline","invalid"]:
			check(r.is_empty() and e.stop=={"deadline":"clock","invalid":"invalid_resolution","work":"work"}[fault],
					"interrupted action published "+fault)
		else:
			check(e.stop.is_empty() and r.line.is_empty() and r.value==e.score(hot,3),"false win "+fault)
	for hp in [1,2]:
		var arakne := board(&"arakne_king",hp,Vector2i(6,1))
		arakne.pieces[0].attack_power = 0
		var e := trial(arakne)
		var r := frontier(arakne,e)
		check(e.extension.resolutions==1 and e.extension.wins==int(hp==1),"ability damage")
		check((not r.line.is_empty())==(hp==1),"nonlethal ability in line")


func after_pass() -> void:
	var controls := Controls.new()
	var pos := controls._board([["classic_king","white",7,7],["knight","white",1,3],
		["classic_king","black",2,0]])
	controls.free()
	for duration in [0,2]:
		pos.pieces[2].stunned = duration>0
		pos.pieces[2].stun_timer = duration
		var s: ChessCoreState = ClassicChessCore.import_position(pos).state
		var jumps := 0
		for a in ClassicChessCore.legal_actions(s,"white"):
			if a.target!=Vector2i(0,1): continue
			jumps += 1
			var next := ClassicChessCore.resolve_action(s,a,false).state
			var e := trial(next)
			e.perspective = "white"
			var r := frontier(next,e)
			if duration:
				check(next.current_turn=="white" and r.value==999996 and r.line[0].target==[2,0],
						"missed actual retained turn")
			else: check(next.current_turn=="black" and r.line.is_empty(),"assumed a pass")
		check(jumps==1,"missing setup")


func cuts() -> void:
	var small := board(&"classic_king",1,Vector2i(5,2))
	var full := trial(small)
	var hits := []
	full.after_step = func(e,_step):
		if e.extension.resolutions>hits.size(): hits.append(e.resolutions)
	var result := full.run(small)
	var roots := []
	var ref := searcher()
	ref.perspective = small.current_turn
	var expected := exhaustive(small,0,ref,roots)
	check(result.value==expected and roots.has(result.line[0]),"wrong exhaustive answer")
	check(result.depth==3 and full.extension.wins>0 and not hits.is_empty(),"no extension")
	for clock in [false,true]:
		var e := trial(small)
		if clock:
			e.after_step = func(search,_step):
				if search.extension.resolutions: search.deadline = 0
		else: e.work_limit = hits[0]-1
		var r := e.run(small)
		check(r.depth==2 and r.attempted==3 and r.stop==("clock" if clock else "work"),"cutoff depth")
		check(r.resolutions==hits[0]-int(not clock) and e.extension.wins==0,"unsettled hit counted")
		check(r.iterations[1].line==result.iterations[1].line and r.iterations[1].score==result.iterations[1].score,
				"changed shallow answer")


func windows() -> void:
	var hot := board(&"classic_king",1,Vector2i(6,1))
	for actor: bool in [true,false]:
		for delta: int in [-1,0,1]:
			var e := trial(hot,true) as WindowProbe.WindowLadder
			e.perspective = "white" if actor else "black"
			var v := e.score(hot,3)
			var alpha := -INF if actor else v+delta
			var beta := v+delta if actor else INF
			var bound := delta<=0 if actor else delta>=0
			var r := e.visit(hot,0,alpha,beta,3,"",false)
			check(e.skipped==int(bound) and e.resolutions==int(not bound),"wrong directional cutoff")
			check(r.value==(v if bound else (999996 if actor else -999996)),"wrong directional value")
			check(r.line.size()==int(not bound),"invented win on a cutoff")
		# A hit might reverse this comparison, so an apparent failure for
		# the actor is never grounds for omitting the probe.
		var e := trial(hot,true)
		e.perspective = "white" if actor else "black"
		var v := e.score(hot,3)
		var r := e.visit(hot,0,v+1 if actor else -INF,INF if actor else v-1,3,"",false)
		check(r.line.size()==1 and e.extension.wins==1,"reversed cutoff hid a victory")
	var small := board(&"classic_king",1,Vector2i(5,2))
	var reference := trial(small).run(small)
	var bounded := trial(small,true).run(small)
	check(bounded.skipped>0 and bounded.line==reference.line and bounded.value==reference.value,
			"window changed complete answer")
	check(bounded.resolutions<=reference.resolutions,"extra work")


func _initialize() -> void:
	eligibility()
	after_pass()
	cuts()
	windows()
	if failures: printerr(failures)
	print("Combined king danger checks ",checks,", failures ",failures.size())
	quit(1 if failures else 0)
