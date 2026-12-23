extends RefCounted
## Offline, one instance per trial. Scores are always from the initial actor's
## perspective; neither automatic turn transitions nor reactions negate them.
const B := preload("res://scripts/ai/dupre_classic_core_backend.gd")
var evaluator := "cheap"
var terminal_distance := false # Offline experimental arm; flat reproduces M3/M4.
var order := "native"
var previous_line_first := false # Offline ordering experiment, never an evaluation or a bound.
var sibling_first := false
var royal_first := false
var royal_hints := 0
var trace_roots := false
var trace_root_lines := false
var root_visits := []
var search_start := 0
var probes := 0
var matches := 0
var early_cuts := 0
var bypassed := 0 # Unranked remainder after a hint cutoff (excludes the hint).
var generated := 0
var ranked := 0
var timer: ChessCorePerformanceMetrics # Null unless explicitly profiling an isolated root.
var assumptions: B.Assumptions # Optional instrumentation for public-information trials.
var initial_streams: Dictionary
var hint_line := []
var hint_hits := 0
var hint_promotions := 0
var perspective := ""
var depth_limit := 3
var budget_ms := -1
var work_limit := -1 # primary transitions attempted, including earlier iterations
var exact_roots := false # oracle diagnostics: open a full window for each root
var after_step: Callable # deterministic fault/deadline injection in tests only
var promotion_search: Callable # optional offline branch at a primary pawn prompt
var charge_all_choices := false # route other pending choices through the same work counter
var deadline := -1
var stop := ""
var nodes := 0
var leaves := 0
var resolutions := 0
var cutoffs := 0
var eval_us := 0
var ordering_us := 0
var veto := {}
var root_rows := []
var root_started := []
var witnesses := []
var masks := B.AttackProbe.new(B.AttackProbe.Mode.MASK)

static func wire(action: Dictionary) -> Dictionary:
	var path := []
	for p in action.path: path.append([p.x,p.y])
	return {"piece_id":action.piece_id,"kind":action.kind,"from":[action.from.x,action.from.y],
		"target":[action.target.x,action.target.y],"path":path}

static func identity(action: Dictionary) -> String:
	return JSON.stringify(wire(action))

func score(s: ChessCoreState, ply := 0) -> float:
	if s.battle_over:
		var outcome := B.terminal_score(s,perspective)
		# Same root perspective at every node. Draws stay exactly neutral.
		# The CLI caps depth at five; distance cannot reverse result classes.
		return outcome - signf(outcome)*ply if terminal_distance else outcome
	if evaluator=="static":
		return B.evaluate_static(s,perspective,true,true,true,true,null,false,masks).score
	var total := 0.0
	for p in s.pieces:
		var value := 10.0 * B._material_value(p)
		if p.is_king():
			value = 50.0*p.current_hp
			var enemy := "white" if p.color=="black" else "black"
			if not ClassicChessCore.attackers(s,p.coordinate,enemy).is_empty(): value -= 10.0
		total += value if p.color==perspective else -value
	return total

func actions(s: ChessCoreState) -> Array:
	var t := Time.get_ticks_usec()
	var legal := ClassicChessCore.legal_actions(s,s.current_turn)
	if timer!=null: timer.end_span(&"search_legal",t)
	var ordered := rank_list(s,legal)
	ordering_us += Time.get_ticks_usec()-t
	return ordered

func rank_list(s: ChessCoreState, legal: Array[ChessCoreAction]) -> Array:
	var result: Array[Dictionary] = []
	if order=="tactical":
		# Classify precisely the native list, never reconstruct a shortlist.
		var start:=Time.get_ticks_usec() if timer!=null else 0
		B.append_reply_batch(s,legal,0,legal.size(),result,B.SummonReplyFacts.new(s))
		if timer!=null:
			timer.end_span(&"search_classify",start)
			start=Time.get_ticks_usec()
		B.sort_replies(result)
		if timer!=null: timer.end_span(&"search_sort",start)
	else:
		for a in legal: result.append(B.describe(a))
		if order=="reverse": result.reverse()
		if order=="shuffle": result.sort_custom(func(a,b): return identity(a).sha256_text()<identity(b).sha256_text())
	return result

static func legal_hint_index(legal: Array[ChessCoreAction], hint: Dictionary) -> int:
	for i in legal.size():
		var a:=legal[i]
		if a.piece_id==hint.piece_id and a.kind==hint.kind and a.from==hint.from and a.target==hint.target and a.path==hint.path:
			return i
	return -1

# A quiet move can threaten the last HP. Project only for ordering, never
# for scoring or legality. Keep lethal hits first and preserve stable ties.
func prefer_royal_threats(s: ChessCoreState, moves: Array) -> Array:
	var king: ChessCorePiece
	for piece in s.pieces:
		if piece.color != s.current_turn and piece.is_king():
			king = piece
			break
	if king == null: return moves
	var cells := ChessPieceCatalog.footprint(king.type_id, king.coordinate)
	var hits := []
	var threats := []
	var rest := []
	for move in moves:
		if move.reply_class >= 4:
			hits.append(move)
			continue
		var threat := false
		if move.kind == ChessCoreAction.Kind.MOVE and not s.occupancy.has(move.target):
			var unit := s.piece_by_id(move.piece_id)
			if unit.attack_power >= king.current_hp:
				var projected := s.occupancy.duplicate()
				projected.erase(move.from)
				projected[move.target] = unit
				for cell in cells:
					if ClassicChessCore.geometrically_attacks_in_occupancy(unit,move.target,cell,projected):
						threat = true
						break
		if threat: threats.append(move)
		else: rest.append(move)
	if threats.is_empty(): return moves
	royal_hints += threats.size()
	return hits + threats + rest

func expired() -> bool:
	if deadline>=0 and Time.get_ticks_usec()>=deadline and stop.is_empty(): stop="clock"
	return not stop.is_empty()

# Only rearrange actions already generated at this node. Compare the entire
# native identity: two Skitter paths to the same target are not interchangeable.
func prefer_hint(moves: Array, hint: Dictionary) -> bool:
	for i in moves.size():
		if wire(moves[i])!=hint: continue
		hint_hits+=1
		if i!=0:
			hint_promotions+=1
			moves.push_front(moves.pop_at(i))
		return true
	return false

# A result carries a line only while complete. A bound from a child cannot
# replace the incumbent on equality, which would publish a spurious PV.
func visit(s: ChessCoreState, left: int, alpha: float, beta: float, ply: int, first: String, on_hint: bool, siblings: Variant=null) -> Dictionary:
	nodes+=1
	if expired(): return {}
	if left==0 or s.battle_over:
		var t := Time.get_ticks_usec()
		var value := score(s,ply)
		eval_us+=Time.get_ticks_usec()-t
		leaves+=1
		return {} if expired() else {"value":value,"line":[]}
	var maximize := s.current_turn==perspective
	var pending: Array[ChessCoreAction]
	var moves: Array
	var tried_hint := false
	var promote := royal_first and order == "tactical" and ply > 0 and left > 1
	# Each parent owns this slot for its immediate children only. A retained
	# turn may change the actor at the same ply. No state/score is cached.
	var child_slots: Variant={} if sibling_first and left>1 else null
	if sibling_first and siblings!=null and siblings.has(s.current_turn) and (beta<INF if maximize else alpha>-INF):
		var tick:=Time.get_ticks_usec()
		probes+=1
		pending=ClassicChessCore.legal_actions(s,s.current_turn)
		generated+=pending.size()
		var idx:=legal_hint_index(pending,siblings[s.current_turn])
		if idx>=0:
			matches+=1
			tried_hint=true
			moves=[B.describe(pending[idx])]
			# The authoritative generator returns a fresh array. Remove just
			# this occurrence, leaving every other native action in order.
			pending.remove_at(idx)
		else:
			ranked+=pending.size()
			moves=rank_list(s,pending)
		ordering_us+=Time.get_ticks_usec()-tick
	else:
		moves=actions(s)
		if sibling_first or trace_roots:
			generated+=moves.size()
			ranked+=moves.size()
	if promote and not tried_hint:
		var tick := Time.get_ticks_usec()
		moves = prefer_royal_threats(s, moves)
		ordering_us += Time.get_ticks_usec()-tick
	if moves.is_empty():
		stop="invalid_unsettled_turn"
		return {}
	var best := -INF if maximize else INF
	var line := []
	var leaf_note:Variant=null
	var follow := on_hint and ply<hint_line.size() and prefer_hint(moves,hint_line[ply])
	var index:=0
	while index<moves.size():
		var a: Dictionary=moves[index]
		index+=1
		if expired(): return {}
		if work_limit>=0 and resolutions>=work_limit:
			stop="work"
			return {}
		var root_id := identity(a) if ply==0 else first
		if ply==0:
			root_started.append(wire(a))
			if trace_roots:
				root_visits.append({"depth":left,"index":root_started.size(),"action":root_started.back(),
					"start_us":Time.get_ticks_usec()-search_start,"prior":resolutions})
		resolutions+=1
		var started:=Time.get_ticks_usec() if timer!=null else 0
		var expand: bool = promotion_search.is_valid() and (charge_all_choices or (a.kind==ChessCoreAction.Kind.MOVE and \
			a.target.x==(0 if s.current_turn=="white" else 7) and s.piece_by_id(a.piece_id).type_id==&"pawn"))
		var r := ClassicChessCore.resolve_action(s,B.action_for_descriptor(s,a),false) if expand else B.resolve(s,a,timer,assumptions)
		if timer!=null: timer.end_span(&"resolve_total",started)
		if after_step.is_valid(): after_step.call(self,r)
		var prompt := expand and r.status==ChessCoreStepResult.Status.PENDING_CHOICE
		if (not prompt and r.status!=ChessCoreStepResult.Status.COMPLETED) or r.state==null:
			stop="invalid_resolution"
			return {}
		if expand and not prompt and assumptions!=null:
			assumptions.observe_streams(s.random_states,r.state.random_states)
		# A settled witness survives a timeout on this very transition.
		# A draw from a random stream on either edge is only a scenario.
		# Never use it to veto an earlier complete answer after interruption.
		if not prompt and ply==1 and not maximize and r.state.battle_over and r.state.battle_result==s.current_turn and r.state.random_states==initial_streams:
			if not veto.has(first): witnesses.append({"root":JSON.parse_string(first),"reply":wire(a)})
			veto[first]=true
		if expired(): return {}
		var lo := -INF if ply==0 and exact_roots else alpha
		var hi := INF if ply==0 and exact_roots else beta
		var child: Dictionary
		if prompt:
			child = promotion_search.call(s,r,a,left,lo,hi,ply,root_id)
		else:
			child = visit(r.state,left-1,lo,hi,ply+1,root_id,follow,child_slots)
		follow=false # Only the matching first child may inherit the rest of the line.
		if child.is_empty() or expired(): return {}
		var v := float(child.value)
		if ply==0:
			root_rows.append({"action":child.primary if prompt else wire(a),"value":v,"bound":"upper" if v<=lo else "lower" if v>=hi else "exact"})
			if trace_roots:
				if prompt: root_visits.back().action = child.primary
				root_visits.back().merge({"finish_us":Time.get_ticks_usec()-search_start,"through":resolutions,
					"value":v,"bound":root_rows.back().bound})
				if trace_root_lines and root_rows.back().bound=="exact":
					root_visits.back()["line"] = [root_rows.back().action] + child.line
		if (maximize and v>best) or (not maximize and v<best):
			best=v
			line=[child.primary if prompt else wire(a)]+child.line
			leaf_note=child.get("leaf_note")
		if maximize: alpha=maxf(alpha,best)
		else: beta=minf(beta,best)
		if alpha>=beta:
			cutoffs+=1
			if sibling_first and siblings!=null:
				siblings[s.current_turn]=a
				if tried_hint:
					early_cuts+=1
					bypassed+=pending.size()
			break
		if tried_hint:
			tried_hint=false
			if expired(): return {}
			var tick:=Time.get_ticks_usec()
			moves=rank_list(s,pending)
			ranked+=pending.size()
			if promote: moves = prefer_royal_threats(s, moves)
			ordering_us+=Time.get_ticks_usec()-tick
			index=0
	var result:={"value":best,"line":line}
	if leaf_note!=null: result["leaf_note"]=leaf_note
	return result

# Only the offline immediate-win trial overrides this hook. The first
# iteration, including its fallback information, is already committed.
func stop_after_first(_s: ChessCoreState, _legal: Array[ChessCoreAction], _found: Dictionary) -> bool:
	return false

func run(s: ChessCoreState) -> Dictionary:
	var start := Time.get_ticks_usec()
	search_start = start
	initial_streams=s.random_states.duplicate()
	var stats := []
	var last := {}
	var previous := []
	deadline=start+budget_ms*1000 if budget_ms>=0 else -1
	# An imported turn can require a forced pass before any player decision.
	if not s.battle_over and ClassicChessCore.legal_actions(s,s.current_turn).is_empty():
		var pass_result := ClassicChessCore.resolve_forced_passes(s,false)
		if pass_result.status!=ChessCoreStepResult.Status.COMPLETED:
			return {"status":"invalid_pass","depth":0,"line":[]}
		s=pass_result.state
	perspective=s.current_turn
	if s.battle_over: return {"status":"terminal","depth":0,"value":score(s),"line":[]}
	var legal := ClassicChessCore.legal_actions(s,perspective)
	var completed := 0
	var attempted := 0
	for depth in range(1,depth_limit+1):
		attempted=depth
		root_rows=[]; root_started=[]
		hint_line=last.get("line",[]) if previous_line_first else []
		var found := visit(s,depth,-INF,INF,0,"",not hint_line.is_empty())
		if found.is_empty() or expired(): break
		completed=depth
		last=found
		previous=root_rows
		stats.append({"depth":depth,"score":found.value,"line":found.line,"elapsed_us":Time.get_ticks_usec()-start,
			"nodes":nodes,"leaves":leaves,"resolutions":resolutions,"cutoffs":cutoffs,"eval_us":eval_us,"ordering_us":ordering_us,
			"hint_hits":hint_hits,"hint_promotions":hint_promotions})
		if found.has("leaf_note"): stats.back()["leaf_note"]=found.leaf_note
		if trace_roots:
			stats.back().merge({"generated":generated,"ranked":ranked,"royal_hints":royal_hints})
		if depth == 1 and depth_limit > 1 and (stop_after_first(s,legal,found) or expired()):
			break
	var status := "completed" if stop.is_empty() else "last_completed"
	var line: Array=last.get("line",[])
	var value=last.get("value")
	# A two-action witness can refute the one-ply choice. At depth two or
	# more it is already included in the completed minimax comparison.
	# Reusing it as a new veto can replace a delayed loss with instant death.
	if line.is_empty() or (completed < 2 and not stop.is_empty() and veto.has(JSON.stringify(line[0]))):
		var replacement := {}
		# Prior exact root values first; never sort upper bounds as exact.
		var best_value := -INF
		for row in previous:
			if row.bound=="exact" and not veto.has(JSON.stringify(row.action)) and row.value>best_value:
				replacement=row.action
				best_value=row.value
		if replacement.is_empty():
			var priority := -INF
			for a in legal:
				var w:=wire(B.describe(a))
				if veto.has(JSON.stringify(w)): continue
				# An unplanned promotion executes the queen default. Do not
				# resurrect that option after witnessing a loss against it.
				if promotion_search.is_valid() and veto.has(JSON.stringify(w.merged({"promotion":"queen"}))): continue
				var p:=B._reply_priority(s,a)
				if p>priority:
					priority=p
					replacement=w
		status="unverified_fallback"
		if replacement.is_empty():
			status="all_refuted"
			replacement=wire(B.describe(legal[0]))
		line=[replacement]
		value=null
	var elapsed:=Time.get_ticks_usec()-start
	return {"depth":completed,"attempted":attempted,"status":status,"stop":stop,"line":line,"value":value,
		"iterations":stats,"nodes":nodes,"leaves":leaves,"resolutions":resolutions,"cutoffs":cutoffs,
		"sibling":{"probes":probes,"matches":matches,"early_cuts":early_cuts,"unranked_remainder":bypassed,"generated":generated,"ranked":ranked},
		"eval_us":eval_us,"ordering_us":ordering_us,"elapsed_us":elapsed,
		"overrun_us":maxi(0,elapsed-budget_ms*1000) if budget_ms>=0 else 0,"root_rows":previous,
		"last_iteration_started":root_started,"vetoes":witnesses}
