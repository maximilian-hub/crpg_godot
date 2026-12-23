extends SceneTree
const Search := preload("res://tools/dupre_depth_ladder.gd")
const RepeatCensus := preload("res://tools/dupre_repeat_census.gd")
const TerminalLeaf := preload("res://tools/dupre_terminal_leaf.gd")
const Trade := preload("res://tools/dupre_compensation_probe.gd")
const B := preload("res://scripts/ai/dupre_classic_core_backend.gd")
const Desc := preload("res://tools/dupre_last_defense_audit.gd")
# Separate untimed census. No list enumeration beyond normal search; timings
# from this arm are not used to compute profiler overhead or phase shares.
class ActionCensus extends Search:
	var listed := 0
	var batches := 0

	func actions(s: ChessCoreState) -> Array:
		var batch:=super.actions(s)
		listed+=batch.size()
		batches+=1
		return batch

# Diagnostic ONLY: the input contains one exact action identity, not a score.
# Reorder an authoritative list at the original root, never below it or in fallback.
class OfferedRoot extends Search:
	var original: ChessCoreState
	var offered: Dictionary
	var original_ranks := []

	static func promote_one(moves: Array, hint: Dictionary) -> int:
		var index := -1
		for i in moves.size():
			# Compare in the input's wire types: Godot's JSON reader decodes
			# numbers as floats, including nested coordinates and enum values.
			if JSON.parse_string(JSON.stringify(wire(moves[i])))==hint:
				if index>=0: return -1
				index=i
		if index>0:
			var native=moves.pop_at(index)
			moves.push_front(native)
		return index

	func actions(s: ChessCoreState) -> Array:
		var moves:=super.actions(s)
		if s==original:
			var index:=promote_one(moves,offered)
			original_ranks.append(index+1)
			if index<0: stop="invalid_offered_root"
		return moves

var distance := false
var pv_first := false
var sibling_first := false
var royal_first := false
var errors := []
var observations := {}

func new_search() -> Search:
	var s:=Search.new()
	s.terminal_distance=distance
	s.previous_line_first=pv_first
	s.sibling_first=sibling_first
	s.royal_first=royal_first
	return s

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, note: String) -> void:
	if not ok: errors.append(note)

func packed(s: ChessCoreState) -> String:
	return JSON.stringify(ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(s)))

func replay(s: ChessCoreState, result: Dictionary, engine: Search) -> void:
	if not s.battle_over and ClassicChessCore.legal_actions(s,s.current_turn).is_empty():
		var passed:=ClassicChessCore.resolve_forced_passes(s,false)
		check(passed.status==ChessCoreStepResult.Status.COMPLETED,"unsettled PV root pass")
		if passed.status!=ChessCoreStepResult.Status.COMPLETED: return
		s=passed.state
	var last_actor := ""
	for m in result.line:
		last_actor=s.current_turn
		var next: ChessCoreState
		for a in ClassicChessCore.legal_actions(s,s.current_turn):
			if Desc.descriptor(a)==m:
				var step:=B.resolve(s,B.describe(a))
				if step.status==ChessCoreStepResult.Status.COMPLETED: next=step.state
				break
		check(next!=null,"illegal PV")
		if next==null: return
		s=next
	if result.get("value")!=null:
		if result.line.size()>result.depth:
			check(engine is TerminalLeaf and result.depth==3 and result.line.size()==4 and s.battle_over and s.battle_result==last_actor,"unwitnessed extension")
		var adjust:int=result.get("leaf_note",{}).get("adjust",0)
		if adjust!=0:
			check(engine is Trade and not s.battle_over and result.line.size()==3 and adjust==-10 and result.leaf_note.evidence.state=="escape","invalid trade annotation")
		check(engine.score(s,result.line.size())+adjust==result.value,"PV endpoint disagrees with value")
		check(s.battle_over or result.line.size()==result.depth,"short PV")

# Plain exhaustive minimax: no search windows, incumbent, ordering helper,
# or cutoffs. Store each root's score, including ties.
func oracle(s: ChessCoreState, left: int, engine: Search, roots: Dictionary, root_level: bool, ply := 0) -> float:
	if s.battle_over and distance:
		# Independent of the search scorer; count actual primary transitions.
		if s.battle_result=="draw": return 0
		return (1000000-ply) * (1 if s.battle_result==engine.perspective else -1)
	if left==0 or s.battle_over: return engine.score(s)
	var values := []
	var legal:=ClassicChessCore.legal_actions(s,s.current_turn)
	# Diagnostic only: equality of the full ordered multiset, not just
	# equality of best values (which could hide an omitted losing reply).
	engine.order="tactical"
	var sorted_ids:=engine.actions(s).map(func(m):return Search.identity(m))
	var legal_ids:=legal.map(func(a):return JSON.stringify(Desc.descriptor(a)))
	sorted_ids.sort()
	legal_ids.sort()
	check(sorted_ids==legal_ids,"ordering changed legal multiset")
	for a in legal:
		var r:=B.resolve(s,B.describe(a))
		if r.status!=ChessCoreStepResult.Status.COMPLETED:
			errors.append("oracle invalid action")
			return NAN
		var value:=oracle(r.state,left-1,engine,roots,false,ply+1)
		if root_level: roots[JSON.stringify(Desc.descriptor(a))]=value
		values.append(value)
	if values.is_empty():
		errors.append("unsettled oracle state")
		return NAN
	return values.max() if s.current_turn==engine.perspective else values.min()

func run_oracle(s: ChessCoreState) -> void:
	for ev in ["cheap","static"]:
		for d in range(1,4):
			var scorer:=new_search()
			scorer.perspective=s.current_turn
			scorer.evaluator=ev
			var truth:={}
			var best:=oracle(s,d,scorer,truth,true)
			for order in ["native","tactical","reverse","shuffle"]:
				var engine:=new_search()
				engine.order=order
				engine.evaluator=ev
				engine.depth_limit=d
				engine.exact_roots=true
				var r:=engine.run(s)
				check(r.depth==d and r.value==best,"oracle value "+order)
				var actual:={}
				for row in r.root_rows:
					check(row.bound=="exact","bounded diagnostic root")
					actual[JSON.stringify(row.action)]=row.value
				check(actual==truth,"oracle roots "+order)
				replay(s,r,engine)
			# Also check the normal narrow-window root traversal. Tied roots
			# need not be returned as exact under this traversal.
			for order in ["native","tactical"]:
				var normal:=new_search()
				normal.order=order
				normal.evaluator=ev
				normal.depth_limit=d
				var r:=normal.run(s)
				check(r.value==best and truth[JSON.stringify(r.line[0])]==best,"production windows")
				replay(s,r,normal)
				observations["%s/%s/%d"%[ev,order,d]]=r.iterations.back()

func checkpoints(s: ChessCoreState) -> void:
	if sibling_first: check_sibling_probe(s)
	if pv_first:
		# Identical endpoints, different traversed squares: only the exact
		# descriptor moves to the front. An unavailable hint does nothing.
		var hint_test:=new_search()
		var a:={"piece_id":"spider","kind":0,"from":Vector2i(0,0),"target":Vector2i(1,1),
			"path":[Vector2i(0,1),Vector2i(1,1)]}
		var b:=a.duplicate(true)
		b.path[0]=Vector2i(1,0)
		var c:=a.duplicate(true)
		c.piece_id="other"
		var batch:=[a,c,b]
		check(hint_test.prefer_hint(batch,Search.wire(b)) and batch==[b,a,c],"path-exact stable promotion")
		var absent:=Search.wire(b)
		absent.kind=99
		check(not hint_test.prefer_hint(batch,absent) and batch==[b,a,c],"ignore stale hint")
	var first:=new_search()
	first.work_limit=0
	var r:=first.run(s)
	check(r.depth==0 and r.status=="unverified_fallback" and r.value==null,"initial timeout")
	first=new_search()
	first.depth_limit=1
	var one:=first.run(s)
	var later:=new_search()
	later.work_limit=one.resolutions+1
	r=later.run(s)
	check(r.depth==1 and r.status=="last_completed" and r.line==one.line,"partial second iteration")
	var invalid:=new_search()
	invalid.after_step=func(_engine,step): step.status=ChessCoreStepResult.Status.REJECTED
	r=invalid.run(s)
	check(r.stop=="invalid_resolution" and r.value==null,"invalid not favorable")

func check_sibling_probe(s: ChessCoreState) -> void:
	var legal:=ClassicChessCore.legal_actions(s,s.current_turn)
	var hint:=B.describe(legal.back())
	var slots:={}; slots[s.current_turn]=hint
	# Wide but finite window: the hint cannot cut, so visit the entire
	# original multiset once. Work limit one then interrupts before move two.
	var e:=new_search()
	e.perspective=s.current_turn
	var full:=e.visit(s,1,-INF,1e12,1,"",false,slots)
	check(not full.is_empty() and e.matches==1 and e.early_cuts==0 and e.resolutions==legal.size() and e.ranked==legal.size()-1,"unproven hint requires full remainder")
	var cut:=new_search()
	cut.perspective=s.current_turn
	var bounded:=cut.visit(s,1,-INF,-1e12,1,"",false,slots)
	check(not bounded.is_empty() and cut.resolutions==1 and cut.early_cuts==1 and cut.ranked==0,"first hint cutoff requires a searched child")
	var invalid:=new_search()
	invalid.perspective=s.current_turn
	invalid.after_step=func(_e,step): step.status=ChessCoreStepResult.Status.REJECTED
	check(invalid.visit(s,1,-INF,-1e12,1,"",false,slots).is_empty() and invalid.stop=="invalid_resolution" and invalid.early_cuts==0,"failed hint is not a cutoff")
	var short:=new_search()
	short.perspective=s.current_turn
	short.work_limit=1
	check(short.visit(s,1,-INF,1e12,1,"",false,slots).is_empty() and short.stop=="work","interrupted hint cannot publish value")
	var stale:=hint.duplicate(true)
	stale.path.append(Vector2i(-1,-1))
	check(Search.legal_hint_index(legal,stale)==-1,"stale path must not match by endpoint")
	var left:=ChessCoreAction.new()
	left.piece_id="spider"; left.target=Vector2i(1,1)
	left.path.assign([Vector2i(1,0),left.target])
	var right:=left.copy()
	right.path[0]=Vector2i(0,1)
	var paths:Array[ChessCoreAction]=[left,right]
	check(Search.legal_hint_index(paths,B.describe(right))==1,"preserve same-endpoint path identity")

func leaf_sample(s: ChessCoreState) -> Dictionary:
	# Same native two-ply traversal; separate fresh copies so neither arm
	# warms the other's per-state cache. Copy cost is outside the timer.
	var samples: Array[ChessCoreState]=[]
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		var t:=B.resolve(s,B.describe(a)).state
		if t.battle_over: samples.append(t)
		for b in ClassicChessCore.legal_actions(t,t.current_turn):
			samples.append(B.resolve(t,B.describe(b)).state)
	var totals:={"cheap":0,"static":0}
	var idx:=0
	var engine:=new_search()
	engine.perspective=s.current_turn
	for leaf in samples:
		for ev in (["cheap","static"] if idx%2==0 else ["static","cheap"]):
			var fresh:=leaf.copy()
			engine.evaluator=ev
			var start:=Time.get_ticks_usec()
			engine.score(fresh)
			totals[ev]+=Time.get_ticks_usec()-start
		idx+=1
	totals["leaves"]=idx
	return totals

func _run() -> void:
	var args:=OS.get_cmdline_user_args()
	var transitions:=false
	while args.size()>0 and args[-1] in ["--distance","--pv-first","--profile-transitions","--sibling-first","--royal-first"]:
		if args[-1]=="--distance": distance=true
		elif args[-1]=="--sibling-first": sibling_first=true
		elif args[-1]=="--royal-first": royal_first=true
		elif args[-1]=="--profile-transitions": transitions=true
		else: pv_first=true
		args.resize(args.size()-1)
	if args.size()<2 or (sibling_first and (pv_first or transitions or args[1]=="action-census")):
		printerr("Expected fixture.json and oracle|trial|boundary")
		quit(2)
		return
	var doc=JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	if not doc is Dictionary or not doc.get("position") is Dictionary:
		printerr("Expected a frozen fixture with a position object")
		quit(2)
		return
	var decoded:=ChessPositionCodec.from_dictionary(doc.position)
	if decoded.position==null:
		quit(2)
		return
	var initial:=ClassicChessCore.import_position(decoded.position)
	if not initial.ok:
		quit(2)
		return
	var s:ChessCoreState=initial.state
	var snapshot:=packed(s)
	var result:={}
	match args[1]:
		"leaf-diagnose":
			# POST-grading only: independent full windows on already-selected
			# roots distinguish a genuine preference from a cutoff on equality.
			if not distance or not sibling_first or not doc.get("compare") is Array:
				quit(2)
				return
			result["rows"]=[]
			for wanted in doc.compare:
				var count:=0
				for a in ClassicChessCore.legal_actions(s,s.current_turn):
					if JSON.parse_string(JSON.stringify(Desc.descriptor(a)))!=wanted: continue
					count+=1
					for mode in ["base3","leaf","full4"]:
						var e:Search=TerminalLeaf.new() if mode=="leaf" else new_search()
						e.terminal_distance=true; e.sibling_first=true; e.order="tactical"
						e.evaluator="cheap"; e.perspective=s.current_turn
						var depth:=4 if mode=="full4" else 3
						var root:=B.describe(a)
						var next:=B.resolve(s,root)
						check(next.status==ChessCoreStepResult.Status.COMPLETED,"unsettled diagnostic root")
						if next.status!=ChessCoreStepResult.Status.COMPLETED: continue
						var val:=e.visit(next.state,depth-1,-INF,INF,1,Search.identity(root),false)
						check(not val.is_empty(),"unsettled diagnostic branch")
						if val.is_empty(): continue
						var entry:={"mode":mode,"depth":depth,"value":val.value,"line":[Search.wire(root)]+val.line}
						replay(s,entry,e)
						result.rows.append(entry)
				check(count==1,"unknown or ambiguous post hoc diagnostic root")
		"oracle":
			run_oracle(s)
			checkpoints(s)
			result={"matched_depth":observations,"leaf_sample":leaf_sample(s)}
		"trial","terminal-leaf","trade-leaf","offered-root","exact-roots","action-census","repeat-trace","repeat-census":
			if (args.size()!=7 or args[2] not in ["cheap","static"] or args[3] not in ["native","tactical"]
				or not args[4].is_valid_int() or int(args[4]) not in range(1,6)
				or not args[5].is_valid_int() or int(args[5]) < -1 or not args[6].is_valid_int() or int(args[6]) < -1):
				quit(2)
				return
			var engine:=new_search()
			if args[1] in ["terminal-leaf","trade-leaf"]:
				if not distance or pv_first or transitions or args[2]!="cheap" or int(args[4])!=3:
					quit(2)
					return
				engine=Trade.new() if args[1]=="trade-leaf" else TerminalLeaf.new()
				engine.sibling_first=sibling_first
				engine.terminal_distance=true
			if args[1]=="offered-root":
				if pv_first or transitions or not doc.get("offered_root") is Dictionary:
					quit(2)
					return
				var offered_engine:=OfferedRoot.new()
				offered_engine.original=s
				offered_engine.offered=doc.offered_root
				offered_engine.terminal_distance=distance
				offered_engine.sibling_first=sibling_first
				engine=offered_engine
			if args[1] in ["repeat-trace","repeat-census"]:
				if int(args[5])!=-1 or int(args[6])!=-1 or transitions:
					quit(2)
					return
				var observer:=RepeatCensus.new()
				observer.keyed=args[1]=="repeat-census"
				observer.terminal_distance=distance
				observer.previous_line_first=pv_first
				observer.sibling_first=sibling_first
				engine=observer
			if args[1]=="action-census":
				engine=ActionCensus.new()
				engine.terminal_distance=distance
				engine.previous_line_first=pv_first
			engine.exact_roots=args[1]=="exact-roots"
			engine.evaluator=args[2]
			engine.order=args[3]
			engine.depth_limit=int(args[4])
			engine.budget_ms=int(args[5])
			engine.work_limit=int(args[6])
			if transitions:
				engine.timer=ChessCorePerformanceMetrics.new()
				engine.timer.transition_timing=true
				engine.timer.detailed_analysis_enabled=true
				s.performance_metrics=engine.timer
			result=engine.run(s)
			if engine is Trade:
				result["trade_probe"]=engine.metrics_trade()
				if result.get("value")!=null and not result.iterations.is_empty() and result.iterations.back().has("leaf_note"):
					result["leaf_note"]=result.iterations.back().leaf_note
			if engine is TerminalLeaf: result["terminal_leaf"]=engine.metrics()
			if engine is OfferedRoot:
				result["offered_original_ranks"]=engine.original_ranks
				check(not engine.original_ranks.is_empty() and not engine.original_ranks.has(0),"offered root absent, ambiguous or unsettled")
			if engine is RepeatCensus:
				result["census"]={"rows":engine.rows,"key_us":engine.key_us,"intern_us":engine.intern_us,
					"unique":engine.ids.size(),"total_bytes":engine.key_bytes,"unique_bytes":engine.unique_bytes}
			if engine is ActionCensus:
				result["action_census"]={"listed":engine.listed,"batches":engine.batches}
			if transitions:
				# Freeze before legal PV replay or exporting the position.
				result["transition_profile"]={"spans":engine.timer.transition_usec.duplicate(),
					"calls":engine.timer.transition_calls.duplicate(),"core":engine.timer.snapshot()}
				s.performance_metrics=null
				engine.timer=null
			if not result.has("line"):
				errors.append("missing search result")
			else: replay(s,result,engine)
			for it in result.get("iterations",[]):
				replay(s,{"line":it.line,"depth":it.depth,"value":it.score,"leaf_note":it.get("leaf_note",{})},engine)
		"boundary":
			var engine:=new_search()
			match String(doc.test):
				"fast_win":
					# A stunned enemy has no primary decision between these
					# two attacks. A pass is not an extra ply for scoring.
					engine.depth_limit=2
					engine.exact_roots=true
					result=engine.run(s)
					replay(s,result,engine)
					var values:={}
					for row in result.root_rows: values[row.value]=true
					check(result.depth==2 and result.value==999999 and result.line.size()==1 and values.has(999998.0),"fast win vs delayed win")
					var terminal:=s.copy()
					terminal.battle_over=true
					for side in ["white","black"]:
						engine.perspective=side
						terminal.battle_result="draw"
						var draw:=engine.score(terminal,4)
						terminal.battle_result="black" if side=="white" else "white"
						var late_loss:=engine.score(terminal,4)
						check(engine.score(terminal,1)<late_loss and late_loss<draw and draw==0,"loss < draw")
						terminal.battle_result=side
						check(engine.score(terminal,1)>engine.score(terminal,4) and engine.score(terminal,4)>draw,"win > draw")
				"reaction":
					engine.after_step=func(e,r):
						if not r.resolved_reaction_colors.is_empty(): e.deadline=Time.get_ticks_usec()-1
					result=engine.run(s)
					check(result.stop=="clock" and result.value==null and result.depth==0,"discard reaction crossing deadline")
				"pass":
					var passed:=ClassicChessCore.resolve_forced_passes(s,false)
					check(passed.state.current_turn!=s.current_turn and not passed.state.battle_over,"forced root pass")
					engine.depth_limit=2
					result=engine.run(s)
					replay(passed.state,result,engine)
					check(result.depth==2 and engine.perspective==passed.state.current_turn,"pass not a ply")
				"retain":
					var retained:=false
					for a in ClassicChessCore.legal_actions(s,s.current_turn):
						var t:=B.resolve(s,B.describe(a)).state
						if not t.battle_over and t.current_turn==s.current_turn: retained=true
					check(retained,"fixture actually retains turn")
					run_oracle(s)
				"veto":
					var one:=new_search()
					one.depth_limit=1
					var prev:=one.run(s)
					engine.after_step=func(e,r):
						if e.root_started.back()==prev.line[0] and r.state.battle_over and r.state.battle_result!=s.current_turn:
							e.deadline=Time.get_ticks_usec()-1
					result=engine.run(s)
					check(result.depth==1 and result.status=="unverified_fallback" and result.line[0]!=prev.line[0] and result.vetoes.size()>0,"retain concrete lethal veto")
					# Inject stream consumption on each edge separately. The
					# same terminal must no longer discard a completed answer.
					for edge in [1,2]:
						var sampled:=new_search()
						sampled.after_step=func(e,r):
							if e.root_started.back()!=prev.line[0]: return
							if (edge==1 and r.state.current_turn!=s.current_turn and not r.state.battle_over) or (edge==2 and r.state.battle_over):
								r.state.random_states[&"lunacy"]=ClassicChessCore.seeded_random_state(17)
							if r.state.battle_over and r.state.battle_result!=s.current_turn:
								e.deadline=Time.get_ticks_usec()-1
						var interrupted:=sampled.run(s)
						check(interrupted.stop=="clock" and interrupted.status=="last_completed" and interrupted.line==prev.line,"no veto from sampled edge "+str(edge))
				_:
					quit(2)
					return
		_:
			quit(2)
			return
	check(packed(s)==snapshot,"mutated initial position or RNG")
	if errors: printerr(errors)
	result["terminal_scoring"]="distance" if distance else "flat"
	result["previous_line_first"]=pv_first
	result["sibling_first"]=sibling_first
	result["royal_first"]=royal_first
	print("DEPTH ",JSON.stringify(result))
	quit(0 if errors.is_empty() else 1)
