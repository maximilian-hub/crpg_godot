extends "res://tools/dupre_native/wraith/pursuit/oracle.gd"
## Offline referee. It has no access to the native code, assessment or move
## ordering. Reconstruct legal decisions at every node from the original game.
var tokens: Array
var cursor: int
var side: String
var win: bool
var summary: Dictionary
var branch: Dictionary
var error := ""


func reject(reason: String) -> bool:
	error = reason
	return false


func visit(s: ChessCoreState, remaining: int, ply: int, commands: int) -> bool:
	var c := s.pending_choice
	var primary := c == null
	if primary and (s.battle_over or remaining == 0):
		var reached := s.battle_result == side
		var safe := reached or not s.battle_over or s.battle_result == "draw"
		if s.battle_over and s.battle_result not in ["black","white","draw"]: return reject("unknown result")
		if (win and not reached) or (not win and not safe): return reject("false leaf")
		summary.leaves += 1
		var kind: String = s.battle_result if s.battle_over else "live"
		summary.results[kind] = summary.results.get(kind,0)+1
		if not branch.is_empty():
			branch.leaves += 1
			branch.latest = maxi(branch.latest,ply)
		summary.latest = maxi(summary.latest,ply)
		return true
	if commands>=128 or cursor>=tokens.size(): return reject("missing continuation")
	var owner := s.current_turn
	var options: Array
	if primary:
		options = ClassicChessCore.legal_actions(s,owner)
	else:
		var unit := s.piece_by_id(c.piece_id)
		if unit == null: return reject("missing owner")
		owner = unit.color
		options = c.options
	if owner not in ["black","white"] or options.is_empty(): return reject("unsettled state")
	var value = tokens[cursor]
	cursor += 1
	if typeof(value) not in [TYPE_INT,TYPE_FLOAT] or value != int(value): return reject("invalid token")
	var index := int(value)
	var claim := owner == side
	if claim:
		if index<1 or index>options.size(): return reject("invalid selection")
		summary.selected += 1
	else:
		if index != -options.size(): return reject("missing alternatives")
		summary.all += 1
	for i in range(index-1 if claim else 0,index if claim else options.size()):
		var step: ChessCoreStepResult
		if primary:
			var a: ChessCoreAction = options[i]
			if a.color != owner: return reject("wrong actor")
			if ply == 0:
				branch = {"action":plain(Desc.descriptor(a)), "leaves":0, "latest":0, "replies":[]}
				summary.roots.append(branch)
			elif ply == 1 and claim:
				var m := plain(Desc.descriptor(a)) as Dictionary
				if m not in branch.replies: branch.replies.append(m)
			step = ClassicChessCore.resolve_action(s,a,false)
			summary.actions += 1
		else:
			step = ClassicChessCore.resolve_choice(s,options[i],false)
			summary.prompts += 1
			var name := owner+"/"+String(c.kind)
			summary.answers[name] = summary.answers.get(name,0)+1
		if step.status not in [OK_STEP,PENDING]: return reject("resolution failed")
		if step.state.random_states != s.random_states: return reject("random transition")
		if (step.state.pending_choice!=null) != (step.status==PENDING): return reject("invalid choice")
		if not visit(step.state,remaining-int(primary),ply+int(primary),commands+1): return false
	return true


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null or not _require(normalize_cargo(s),"invalid cargo"): return {}
	var before := immutable(s)
	error = ""
	tokens = item.tokens
	cursor = 0
	branch = {}
	side = item.side
	win = item.win
	var depth := int(item.depth)
	summary = {"selected":0,"all":0,"leaves":0,"actions":0,"prompts":0,"answers":{},
		"latest":0,"results":{},"roots":[]}
	if side not in ["white","black"] or depth<0 or depth>24 or depth!=item.depth or typeof(item.win)!=TYPE_BOOL:
		error = "invalid claim"
	elif visit(s,depth,0,0) and cursor != tokens.size(): error = "extra continuation"
	if not _require(immutable(s)==before,"mutated initial state"): return {}
	var row := {"id":label,"error":error}
	if error.is_empty(): row.summary = summary
	return row
