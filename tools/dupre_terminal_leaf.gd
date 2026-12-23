extends "res://tools/dupre_depth_ladder.gd"
## Offline depth-three horizon. Missing a witness just leaves the cheap evaluation.
var enabled := true
var tested := 0
var lists := 0
var tries := 0
var wins := 0
var nonwins := 0
var miss_us := 0
var hit_us := 0
var abort_us := 0

func visit(s: ChessCoreState, left: int, alpha: float, beta: float, ply: int, first: String, on_hint: bool, siblings: Variant=null) -> Dictionary:
	if not enabled or left!=0 or ply!=3 or s.battle_over:
		return super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)
	if expired(): return {}
	var start:=Time.get_ticks_usec()
	var w:=witness(s,ply)
	var cost:=Time.get_ticks_usec()-start
	if expired():
		abort_us+=cost
		return {}
	if not w.is_empty():
		hit_us+=cost
		nodes+=1
		leaves+=1
		return w
	miss_us+=cost
	return super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)

static func threatened_king(s: ChessCoreState) -> ChessCorePiece:
	var king: ChessCorePiece
	for p in s.pieces:
		if p.color!=s.current_turn and p.is_king():
			king=p
			break
	if king==null: return null
	# A cheap nomination, not a second move generator or a negative proof.
	# Use the same existing damage screen as Dupre; include native ability
	# targets even when they don't coincide with ordinary move geometry.
	var possible:=false
	for p in s.pieces:
		if p.color!=s.current_turn or p.stunned: continue
		if B._eligible_lethal_hit(p,ChessCoreAction.Kind.MOVE,king.current_hp) and ClassicChessCore.directly_attacks_square(s,p,king.coordinate):
			possible=true
			break
		if B._eligible_lethal_hit(p,ChessCoreAction.Kind.ACTIVE_ABILITY,king.current_hp) and ClassicChessCore._ability_ready(s,p):
			if king.coordinate in ChessCoreKingRules.for_type(p.type_id).active_targets(s,p):
				possible=true
				break
	return king if possible else null

static func candidate(s: ChessCoreState, a: ChessCoreAction, king: ChessCorePiece) -> bool:
	var p:=s.piece_by_id(a.piece_id)
	return B._eligible_lethal_hit(p,a.kind,king.current_hp) and B._lethal_hit_lands(s,p,a.kind,a.target,king)

func witness(s: ChessCoreState, ply: int) -> Dictionary:
	tested+=1
	var king:=threatened_king(s)
	if king==null or expired(): return {}
	lists+=1
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		if expired(): return {}
		if not candidate(s,a,king): continue
		if work_limit>=0 and resolutions>=work_limit:
			stop="work"
			return {}
		var d:=B.describe(a)
		tries+=1
		resolutions+=1
		var r:=B.resolve(s,d,timer,assumptions)
		if after_step.is_valid(): after_step.call(self,r)
		if r.status!=ChessCoreStepResult.Status.COMPLETED or r.state==null:
			stop="invalid_resolution"
			return {}
		if expired(): return {}
		if r.state.battle_over and r.state.battle_result==s.current_turn:
			wins+=1
			return {"value":score(r.state,ply+1),"line":[wire(d)]}
		nonwins+=1
	return {}

func metrics() -> Dictionary:
	return {"tested":tested,"lists":lists,"resolutions":tries,"wins":wins,"nonwins":nonwins,
		"miss_us":miss_us,"hit_us":hit_us,"abort_us":abort_us}
