extends "res://tools/dupre_terminal_leaf.gd"
## Online experiment in the offline challenger. No fixture/label inputs.
## Modify only an unresolved heuristic leaf, NEVER an exact terminal value.
const PROBE_CAP := 96 # per eligible leaf; same evidence irrespective of earlier visits
const DEFENSE_CAP := 2 # consecutive official legal defenses, kings first
var origin: ChessCoreState
var entry: ChessCoreState # settled after the first king hit
var accepted: ChessCoreState # settled after actual material loss
var spent:=0
var local_spent:=0
var outcomes:Dictionary={}
var examples:Dictionary={}
var probe_us:=0
var cancels:=0 # heuristic discounts only; never a cancelled action

func enemy_hp(s:ChessCoreState) -> int:
	for p in s.pieces:
		if p.color!=perspective and p.is_king(): return p.current_hp
	return -1

func balance(s:ChessCoreState) -> int:
	var total:=0
	for p in s.pieces:
		if not p.is_king(): total+=int(B._material_value(p))*(1 if p.color==perspective else -1)
	return total

func lost_major(a:ChessCoreState,b:ChessCoreState) -> bool:
	for p in a.pieces:
		if p.color==perspective and p.type_id in [&"queen",&"rook"] and b.piece_by_id(p.piece_id)==null: return true
	return false

func resolve_probe(s:ChessCoreState,a:ChessCoreAction) -> ChessCoreState:
	if expired() or local_spent>=PROBE_CAP: return null
	if work_limit>=0 and resolutions>=work_limit:
		stop="work"
		return null
	local_spent+=1; spent+=1; resolutions+=1
	var r:=B.resolve(s,B.describe(a))
	if after_step.is_valid(): after_step.call(self,r)
	if r.status!=ChessCoreStepResult.Status.COMPLETED or r.state==null:
		stop="invalid_resolution"
		return null
	return null if expired() else r.state

func examine(s:ChessCoreState,baseline:int) -> Dictionary:
	local_spent=0
	var legal:=ClassicChessCore.legal_actions(s,s.current_turn)
	var defenses:=[]
	for a in legal:
		if s.piece_by_id(a.piece_id).is_king(): defenses.append(a)
	for a in legal:
		if not s.piece_by_id(a.piece_id).is_king(): defenses.append(a)
	var refuted:=0
	for b in defenses.slice(0,DEFENSE_CAP):
		var t:=resolve_probe(s,b)
		if t==null: return {"state":"unknown_limit"}
		if t.battle_over:
			if t.battle_result!=perspective: return {"state":"escape","defense":wire(B.describe(b)),"answers":0}
			refuted+=1
			continue
		if t.current_turn!=perspective or baseline-balance(t)<5: continue
		# Quantify over ALL authoritative options (including noncontacts that
		# advance autonomous effects). One actual win refutes this defense.
		var answers:=ClassicChessCore.legal_actions(t,t.current_turn)
		var refutes:=false
		if answers.is_empty(): continue
		var holds:=true
		for a in answers:
			var u:=resolve_probe(t,a)
			if u==null: return {"state":"unknown_limit"}
			if u.battle_over:
				if u.battle_result==perspective:
					refutes=true
					break
			elif baseline-balance(u)<5:
				holds=false # an immediate material recovery makes this insufficient evidence
				break
		if refutes: refuted+=1
		elif holds: return {"state":"escape","defense":wire(B.describe(b)),"answers":answers.size()}
	return {"state":"forced" if not legal.is_empty() and refuted==legal.size() else "unknown"}

func visit(s:ChessCoreState,left:int,alpha:float,beta:float,ply:int,first:String,on_hint:bool,siblings:Variant=null) -> Dictionary:
	if ply==0: origin=s
	if ply==1:
		entry=null
		if left==2 and not s.battle_over and s.current_turn!=perspective and enemy_hp(s)<enemy_hp(origin): entry=s
	if ply==2:
		accepted=null
		if entry!=null and left==1 and not s.battle_over and s.current_turn==perspective and lost_major(entry,s): accepted=s
	var found:=super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)
	if ply!=3 or accepted==null or found.is_empty() or s.battle_over or not found.line.is_empty() or s.current_turn==perspective:
		return found
	var hp:=enemy_hp(s)
	if hp>=enemy_hp(accepted): return found
	var baseline:=balance(origin)
	if baseline-balance(s)<5: return found
	var start:=Time.get_ticks_usec()
	var evidence:=examine(s,baseline)
	probe_us+=Time.get_ticks_usec()-start
	outcomes[evidence.state]=int(outcomes.get(evidence.state,0))+1
	if expired(): return {}
	if evidence.state=="escape":
		# Conservative experiment: discount at most ONE continuation hit, by
		# one pawn (10). No root veto, no loss label, no terminal score.
		found.value-=10.0
		found["leaf_note"]={"adjust":-10,"evidence":evidence}
		cancels+=1
	if not examples.has(evidence.state):
		examples[evidence.state]={"root":JSON.parse_string(first),"evidence":evidence}
	return found

func metrics_trade() -> Dictionary:
	return {"probe_resolutions":spent,"cap":PROBE_CAP,"outcomes":outcomes,"discounts":cancels,
		"time_us":probe_us,"examples":examples}
