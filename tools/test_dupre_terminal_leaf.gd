extends SceneTree
const Leaf := preload("res://tools/dupre_terminal_leaf.gd")
const Census := preload("res://tools/dupre_repeat_census.gd")
var failures := []
var checks := 0

func check(ok: bool, label: String) -> void:
	checks+=1
	if not ok: failures.append(label)

func piece(s: ChessCoreState, kind: StringName, side: String, at: Vector2i, hp := 1) -> ChessCorePiece:
	var p:=ChessCorePiece.new()
	p.type_id=kind; p.color=side; p.piece_id=side+String(kind); p.coordinate=at
	p.current_hp=hp; p.max_hp=hp; p.has_moved=true
	s.add_piece(p)
	return p

func board(kind: StringName, hp: int, king_at: Vector2i) -> ChessCoreState:
	var s:=ChessCoreState.new()
	piece(s,kind,"white",Vector2i(7,0))
	piece(s,&"classic_king","black",king_at,hp)
	return s

func searcher() -> Leaf:
	var e:=Leaf.new()
	e.perspective="black" # The ACTOR is white; a winning white leaf must be negative.
	e.terminal_distance=true
	return e

func evaluate(s: ChessCoreState, e: Leaf) -> Dictionary:
	var before:=Census.state_bytes(s)
	var r:=e.visit(s,0,-INF,INF,3,"",false)
	check(Census.state_bytes(s)==before,"leaf mutated rules state or RNG")
	return r

# Slow reference for the tiny Classic-only fixture below: enumerate ALL legal
# fourth moves, keep only an actual win for the actor; otherwise stand pat.
# No nomination screen, alpha-beta, or sibling hint in this reference.
func exhaustive(s: ChessCoreState, ply: int, scorer: Leaf, roots: Array) -> float:
	if s.battle_over: return scorer.score(s,ply)
	var best:float=-INF if s.current_turn==scorer.perspective else INF
	var values:=[]
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		var step:=Leaf.B.resolve(s,Leaf.B.describe(a))
		check(step.status==ChessCoreStepResult.Status.COMPLETED,"settled exhaustive control")
		if ply==3:
			if step.state.battle_over and step.state.battle_result==s.current_turn:
				return scorer.score(step.state,4)
			continue
		var v:=exhaustive(step.state,ply+1,scorer,roots)
		best=maxf(v,best) if s.current_turn==scorer.perspective else minf(v,best)
		if ply==0: values.append([Leaf.wire(Leaf.B.describe(a)),v])
	if ply==0:
		for pair in values:
			if pair[1]==best: roots.append(pair[0])
	return scorer.score(s,3) if ply==3 else best

func _initialize() -> void:
	# Resolve every legal primary action independently on a tiny position to
	# check that the logged action is really one of the actual terminal wins.
	for kind in [&"classic_king",&"arakne_king",&"minotaur_king"]:
		var s:=board(kind,1,Vector2i(6,1) if kind!=&"minotaur_king" else Vector2i(1,0))
		s.pieces[0].attack_power=1 if kind==&"classic_king" else 0 # isolate active
		var winning:=[]
		for a in ClassicChessCore.legal_actions(s,s.current_turn):
			var step:=Leaf.B.resolve(s,Leaf.B.describe(a))
			if step.status==ChessCoreStepResult.Status.COMPLETED and step.state.battle_over and step.state.battle_result=="white":
				winning.append(Leaf.wire(Leaf.B.describe(a)))
		var e:=searcher()
		var r:=evaluate(s,e)
		check(r.get("value")==-999996 and r.line.size()==1 and winning.has(r.line[0]),"terminal witness "+String(kind))
		check(e.tries==1 and e.wins==1 and e.resolutions==1,"charged for actual extension")
		if kind!=&"classic_king": check(r.line[0].kind==ChessCoreAction.Kind.ACTIVE_ABILITY,"ability not melee")
		e=searcher()
		e.perspective="white"
		check(evaluate(s,e).value==999996,"retained actor same as root perspective")
	# Existing nomination deliberately over-includes Spike Burst at two HP.
	# It hits; it does not kill. The resulting damage is NOT a leaf bonus.
	var tank:=board(&"arakne_king",2,Vector2i(6,1))
	var probe:=searcher()
	var result:=evaluate(tank,probe)
	check(probe.tries==1 and probe.nonwins==1 and result.line.is_empty() and result.value==probe.score(tank,3),"nonlethal ability")
	var quiet:=board(&"classic_king",1,Vector2i(0,7))
	probe=searcher()
	result=evaluate(quiet,probe)
	check(probe.tested==1 and probe.lists==0 and probe.tries==0 and result.value==probe.score(quiet,3),"quiet miss requires no list or simulation")
	var hot:=board(&"classic_king",1,Vector2i(6,1))
	for fault in ["deadline","invalid","work"]:
		probe=searcher()
		if fault=="deadline": probe.after_step=func(e,_step): e.deadline=Time.get_ticks_usec()-1
		if fault=="invalid": probe.after_step=func(_e,step): step.status=ChessCoreStepResult.Status.REJECTED
		if fault=="work": probe.work_limit=0
		check(evaluate(hot,probe).is_empty() and probe.wins==0,"interrupted leaf published no score: "+fault)
		check(probe.stop=={"deadline":"clock","invalid":"invalid_resolution","work":"work"}[fault],"failure explicit: "+fault)
	probe=searcher()
	result=probe.visit(hot,0,-INF,INF,2,"",false)
	check(probe.tested==0 and result.line.is_empty(),"first two completed iterations unchanged")
	var small:=board(&"classic_king",1,Vector2i(5,2))
	probe=searcher()
	probe.sibling_first=true
	probe.order="tactical"
	var searched:=probe.run(small)
	var optimal:=[]
	var expected:=exhaustive(small,0,probe,optimal)
	check(probe.wins>0 and searched.depth==3 and searched.value==expected and optimal.has(searched.line[0]),"matches exhaustive selective horizon")
	probe=searcher()
	probe.sibling_first=true
	probe.order="tactical"
	probe.after_step=func(e,_step):
		if e.tries>0: e.deadline=Time.get_ticks_usec()-1
	result=probe.run(small)
	check(result.stop=="clock" and result.depth==2 and result.iterations.size()==2 and result.value==searched.iterations[1].score,"aborted extension must retain completed shallow value")
	if failures: printerr(failures)
	print("Terminal leaf controls: ",checks," checks, ",failures.size()," failures")
	quit(1 if failures else 0)
