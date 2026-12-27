extends "res://tools/dupre_engine/forcing/routed.gd"
## A grant is part of a specific friendly primary action. Track which
## restart would have to submit each one and its exact recipient.
var _grants := {}
var _recipients := {}
var _portable := []
var _ranges := {}
var _quarterly := {}


## Do not change the referee's order. Independently derive the numbers
## used between turns from the actual squares offered in this position.
func _order(s: ChessCoreState) -> Array:
	var actions := ClassicChessCore.legal_actions(s,s.current_turn)
	var slots := []
	var square := {}
	for i in actions.size():
		var a: ChessCoreAction = actions[i]
		if a.kind!=ChessCoreAction.Kind.ACTIVE_ABILITY: continue
		if s.piece_by_id(a.piece_id).type_id!=&"quarterly_initiative_king": continue
		slots.append(i)
		square[8*a.target.x+a.target.y] = i
	if slots.size()<2: return []
	var keys := square.keys()
	keys.sort()
	var indices := range(actions.size())
	var changed := false
	for j in slots.size():
		indices[slots[j]] = square[keys[j]]
		if indices[slots[j]]!=slots[j]: changed = true
	return indices if changed else []


func visit(s: ChessCoreState,remaining: int,ply: int,commands: int) -> bool:
	if _ranges.has(commands-1): _ranges[commands-1].append(cursor)
	var first := cursor
	var entry := restarts.size()
	var main := s.pending_choice==null and not s.battle_over and remaining>0
	var own := main and s.current_turn==side
	var order := []
	if main and cursor<tokens.size() and _quarterly.has(s.current_turn):
		order = _order(s)
		if not order.is_empty():
			if own:
				_portable[first] = order.find(int(tokens[first])-1)+1
			else:
				_ranges[commands] = []
	if not super.visit(s,remaining,ply,commands): return false
	if _ranges.has(commands):
		var edges: Array = _ranges[commands]
		_ranges.erase(commands)
		if edges.size()!=order.size(): return reject("incomplete grant defenses")
		edges.append(cursor)
		var ordered := []
		for i in order: ordered.append_array(_portable.slice(edges[i],edges[i+1]))
		if ordered.size()!=cursor-first-1: return reject("lost grant subtree")
		for i in ordered.size(): _portable[first+1+i] = ordered[i]
	if own: restarts[entry].portable = _portable.slice(first,cursor)
	return true


func _own(s: ChessCoreState,c: ChessCoreChoice,commands: int) -> bool:
	if c.kind!=&"movement_type_grant": return super._own(s,c,commands)
	var key := str(_study_parent)
	if _study_parent<0 or _grants.has(key) or _direct.has(key) or commands<1 or \
			cursor!=restarts[_study_parent].first+1: return reject("indirect grant")
	if cursor>=tokens.size(): return reject("missing grant")
	var k := int(tokens[cursor])-1
	if k<0 or k>=c.options.size(): return reject("invalid movement")
	var before := _trail[commands-1]
	if before.pending_choice!=null or before.current_turn!=side: return reject("wrong actor")
	var action := ClassicChessCore.legal_actions(before,side)[_picked[commands-1]]
	var king := s.piece_by_id(c.piece_id)
	var recipient := s.piece_by_id(c.target_piece_id)
	if action.color!=side or action.kind!=ChessCoreAction.Kind.ACTIVE_ABILITY or \
			king==null or king.type_id!=&"quarterly_initiative_king" or king.color!=side or \
			king.piece_id!=action.piece_id or recipient==null or recipient==king or \
			recipient.color!=side or recipient.coordinate!=action.target:
		return reject("wrong grant recipient")
	_grants[key] = String(c.options[k])
	_recipients[key] = {"id":recipient.piece_id,"square":[action.target.x,action.target.y]}
	return true


func _grade(item: Dictionary) -> Dictionary:
	_grants = {}
	_recipients = {}
	_quarterly = {}
	for piece in item.position.pieces:
		if piece.type=="quarterly_initiative_king": _quarterly[piece.color] = true
	_portable = item.tokens.duplicate()
	_ranges = {}
	var row := super._grade(item)
	_portable.clear()
	_ranges.clear()
	if row.get("error","missing")=="":
		row.grants = _grants
		row.recipients = _recipients
	return row
