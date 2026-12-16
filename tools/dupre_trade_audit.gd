extends SceneTree
## Offline explanation of settled positions. No evaluator or search calls this.
const Search := preload("res://tools/dupre_depth_ladder.gd")
const Audit := preload("res://tools/dupre_previous_defense_audit.gd")
const Desc := preload("res://tools/dupre_last_defense_audit.gd")
const Census := preload("res://tools/dupre_repeat_census.gd")
var scorer:=Search.new()
var errors:=[]

func check(ok:bool, label:String) -> void:
	if not ok: errors.append(label)

func ledger(s:ChessCoreState, ply:int) -> Dictionary:
	var material:=0; var hp:=0; var exposed:=0
	var kings:={}
	for p in s.pieces:
		var sign_:int=1 if p.color==scorer.perspective else -1
		if not p.is_king():
			material+=sign_*int(10*Search.B._material_value(p))
			continue
		var enemy:="white" if p.color=="black" else "black"
		var attackers:=ClassicChessCore.attackers(s,p.coordinate,enemy)
		kings[p.color]={"hp":p.current_hp,"attackers":attackers.map(func(a):return a.piece_id)}
		hp+=sign_*50*p.current_hp
		if not attackers.is_empty(): exposed-=sign_*10
	var value:=scorer.score(s,ply)
	var total:=material+hp+exposed
	var winner:=s.battle_result if s.battle_over else ""
	if winner=="": check(total==value,"nonterminal terms did not reconcile")
	else:
		var result:int=0 if winner=="draw" else (1000000-ply)*(1 if winner==scorer.perspective else -1)
		check(result==value,"terminal score must replace ordinary terms")
	return {"material":material,"hp":hp,"exposure":exposed,"kings":kings,"value":value,"winner":winner,"actor":s.current_turn}

func changes(before:ChessCoreState,after:ChessCoreState,a:ChessCoreAction) -> Dictionary:
	var gone:=[]; var added:=[]; var promotion:={}
	for p in before.pieces:
		if after.piece_by_id(p.piece_id)==null: gone.append([p.piece_id,p.color,String(p.type_id)])
	for p in after.pieces:
		if before.piece_by_id(p.piece_id)==null: added.append([p.piece_id,p.color,String(p.type_id)])
	var mover:=before.piece_by_id(a.piece_id)
	var replacement:=after.occupant(a.target)
	if mover.type_id==&"pawn" and after.piece_by_id(a.piece_id)==null and replacement!=null and replacement.color==a.color and replacement.type_id==&"queen" and before.piece_by_id(replacement.piece_id)==null:
		promotion={"pawn":a.piece_id,"queen":replacement.piece_id}
	return {"removed":gone,"added":added,"promotion":promotion}

func native(s:ChessCoreState,d:Dictionary) -> ChessCoreAction:
	var found:ChessCoreAction
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		if not Audit.matches(d,Desc.descriptor(a)): continue
		if found!=null:
			# A Quarterly pawn can reach the identical square, with the
			# identical path, via both its ordinary and its granted movement.
			var one:=Audit.step(s,found)
			var two:=Audit.step(s,a)
			if one==null or two==null or Census.state_bytes(one)!=Census.state_bytes(two):
				errors.append("ambiguous replay with different settled states")
				return null
			continue
		found=a
	check(found!=null,"unavailable replay action")
	return found

# Full ordinary legal set, including abilities. These are next-action facts,
# NOT a new exact minimax score for the original root.
func replies(s:ChessCoreState,ply:int) -> Dictionary:
	var side:=s.current_turn
	var best:float=-INF if side==scorer.perspective else INF
	var choice:={}
	var wins:=[]
	var actions:=ClassicChessCore.legal_actions(s,side)
	check(s.battle_over or not actions.is_empty(),"unsettled reply node")
	for a in actions:
		var child:=Audit.step(s,a)
		if child==null:
			errors.append("unsettled reply")
			continue
		if child.battle_over and child.battle_result==side: wins.append(Desc.descriptor(a))
		var v:=scorer.score(child,ply+1)
		if (v>best if side==scorer.perspective else v<best):
			best=v; choice=Desc.descriptor(a)
	return {"actions":actions.size(),"wins":wins,"best":choice,"best_value":null if choice.is_empty() else best}

func defense_census(s:ChessCoreState) -> Dictionary:
	var own:=s.current_turn
	var all:=ClassicChessCore.legal_actions(s,own)
	var stops:=[]; var loses:=0
	for a in all:
		var next:=Audit.step(s,a)
		var fact:=Audit.immediate(next,own)
		check(fact.status in ["holds","loses"],"unsettled defense census")
		if fact.status=="holds": stops.append(Desc.descriptor(a))
		elif fact.status=="loses": loses+=1
	return {"total":all.size(),"avoids_next_kill":stops,"allows_next_kill":loses}

func trace_win(s:ChessCoreState,d:Dictionary) -> Array:
	var a:=native(s,d)
	if a==null: return []
	var standard:=Audit.step(s,a)
	var resolved:=ClassicChessCore.resolve_action(s,a,true)
	check(standard!=null and resolved.status==ChessCoreStepResult.Status.COMPLETED and Census.state_bytes(standard)==Census.state_bytes(resolved.state),"event replay disagrees with settled witness")
	return resolved.events.map(func(e):return e.to_dictionary())

func replay(s:ChessCoreState,r:Dictionary,compare:bool) -> Dictionary:
	var steps:=[ledger(s,0)]
	var line:=[]
	var ply:=0
	var defense:={}
	for d in r.line:
		var a:=native(s,d)
		if a==null: return {}
		var next:=Audit.step(s,a)
		if next==null:
			errors.append("unsettled replay")
			return {}
		ply+=1
		line.append(Desc.descriptor(a))
		var row:=ledger(next,ply)
		row["changes"]=changes(s,next,a)
		steps.append(row)
		s=next
		if compare and ply==3: defense=defense_census(s)
	check(steps.back().value==r.value,"archived root value disagrees with replay endpoint")
	var follow:=replies(s,ply)
	var result:={"mode":r.mode,"line":line,"steps":steps,"next_action_check":follow}
	if not defense.is_empty():
		result["defenses_before_promotion"]=defense
		if not follow.wins.is_empty(): result["winning_reply_events"]=trace_win(s,follow.wins[0])
	return result

# Every response to the queen hit, not just a cooperative recapture.
func sacrifice(s:ChessCoreState,d:Dictionary) -> Dictionary:
	var a:=native(s,d)
	if a==null: return {}
	var hit:=Audit.step(s,a)
	if hit==null or hit.battle_over:
		errors.append("expected a nonterminal queen hit")
		return {}
	var result:={"before":ledger(s,0),"after_hit":ledger(hit,1),"responses":[]}
	for b in ClassicChessCore.legal_actions(hit,hit.current_turn):
		var response:=Audit.step(hit,b)
		if response==null:
			errors.append("unsettled response to sacrifice")
			continue
		var accepted:=response.piece_by_id(a.piece_id)==null
		var next:=replies(response,2)
		var witness:Dictionary={}
		if not response.battle_over and response.current_turn==a.color and not next.wins.is_empty():
			witness=next.wins[0]
		result.responses.append({"reply":Desc.descriptor(b),"accepted":accepted,"position":ledger(response,2),"witness":witness,"legal_next":next.actions})
	return result

# After the archived queen acceptance, can ANY Wraith continuation force
# a win by its next action? A defender escape needs to survive every reply.
func after_acceptance(s:ChessCoreState,prefix:Array) -> Dictionary:
	var own:=s.current_turn
	for d in prefix:
		var move:=native(s,d)
		if move==null: return {}
		s=Audit.step(s,move)
		if s==null: return {}
	check(s.current_turn==own and not s.battle_over,"expected counterattack opportunity")
	var other:="white" if own=="black" else "black"
	var rows:=[]
	for a in ClassicChessCore.legal_actions(s,own):
		var t:=Audit.step(s,a)
		var result:=Audit.escape(t,other)
		check(result.status in ["holds","loses"],"unknown reply in accepted-queen audit")
		rows.append({"move":Desc.descriptor(a),"defender":result})
	return {"continuations":rows}

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=1:
		quit(2)
		return
	var spec=JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var decoded:=ChessPositionCodec.from_dictionary(spec.position)
	if decoded.position==null:
		quit(2)
		return
	var initial:=ClassicChessCore.import_position(decoded.position)
	if not initial.ok:
		quit(2)
		return
	var s:ChessCoreState=initial.state
	scorer.evaluator="cheap"; scorer.terminal_distance=true; scorer.perspective=s.current_turn
	var snapshot:=Census.state_bytes(s)
	var report:={}
	if spec.has("lines"):
		var records:=[]
		for r in spec.lines: records.append(replay(s,r,r.mode=="full4"))
		report["records"]=records
		if spec.has("accepted_prefix"):
			report["after_acceptance"]=after_acceptance(s,spec.accepted_prefix)
	else:
		report=sacrifice(s,spec.hit)
	check(snapshot==Census.state_bytes(s),"audit modified input including RNG")
	if errors: printerr(errors)
	print("TRADES ",JSON.stringify(report))
	quit(1 if errors else 0)
