extends "res://tools/dupre_native/rules.gd"
## Independent finite-horizon proof. Use legal actions and resolved outcomes,
## including every relevant prompt option. No scores, attack masks or policy.
var own := ""
var win_required := false
var work := 0
var prompts := 0


func transition(s: ChessCoreState, a: ChessCoreAction, option=null) -> ChessCoreState:
	var step := ClassicChessCore.resolve_action(s,a,false) if a else ClassicChessCore.resolve_choice(s,option,false)
	work += 1
	if not _require(step.status in [OK_STEP,PENDING] and step.state.random_states==s.random_states,
			"unresolved or stochastic transition"): return null
	return step.state


func proves(s: ChessCoreState, left: int) -> bool:
	if s==null: return false
	if s.battle_over:
		return s.battle_result==own or (not win_required and s.battle_result=="draw")
	if s.pending_choice!=null:
		prompts += 1
		var choice := s.pending_choice
		var friendly := s.piece_by_id(choice.piece_id).color==own
		if not _require(not choice.options.is_empty(),"empty prompt"): return false
		for opt in choice.options:
			if proves(transition(s,null,opt),left)==friendly: return friendly
		return not friendly
	if left==0: return not win_required
	var defending := s.current_turn==own
	var actions := Audit.threats_first(s)
	if not _require(not actions.is_empty(),"unsettled turn"): return false
	for a in actions:
		if proves(transition(s,a),left-1)==defending: return defending
	return not defending


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null: return {}
	for entity in s.autonomous_entities:
		entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	var before := immutable(s)
	own = s.current_turn
	win_required = item.win
	work = 0
	prompts = 0
	var rows := []
	for a in ClassicChessCore.legal_actions(s,own):
		var child := transition(s,a)
		if child==null: return {}
		var picks := [null]
		if child.pending_choice!=null and child.pending_choice.kind==&"promotion":
			picks.assign(child.pending_choice.options)
		for pick in picks:
			var settled := child if pick==null else transition(child,null,pick)
			var row := {"action":Ladder.wire(Backend.describe(a)),"move":_move(a),"proofs":[]}
			if pick!=null: row.action["promotion"] = String(pick)
			for horizon in item.horizons:
				row.proofs.append(proves(settled,int(horizon)-1))
			rows.append(row)
	_require(before==immutable(s),"proof mutated root")
	return {"id":item.id,"rows":rows,"work":work,"prompts":prompts}
