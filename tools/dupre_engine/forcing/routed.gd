extends "res://tools/dupre_engine/forcing/restart.gd"
## Check all owners in the proof. Save each actual placement problem and
## one full line, including the choices that belong to the other side.
const Responses := preload("res://tools/dupre_engine/advanced/response.gd")
var _trail: Array[ChessCoreState] = []
var _picked := []
var _direct := {}
var _placements := []
var _longest := []
var _last_ply := 0
var _last_prompts := 0


func _path(first: int, end: int) -> Array:
	var trace := []
	for j in range(first,end):
		var previous := _trail[j]
		var c := previous.pending_choice
		var k: int = _picked[j]
		if c == null:
			var legal := ClassicChessCore.legal_actions(previous,previous.current_turn)
			trace.append({"owner":previous.current_turn,"kind":"primary","index":k,"value":Desc.descriptor(legal[k])})
		else:
			trace.append({"owner":previous.piece_by_id(c.piece_id).color,"kind":String(c.kind),
				"index":k,"value":_wire(c.options[k])})
	return trace


func _own(s: ChessCoreState,c: ChessCoreChoice,commands: int) -> bool:
	if cursor>=tokens.size(): return reject("missing choice")
	var k := int(tokens[cursor])-1
	if k<0 or k>=c.options.size(): return reject("invalid choice")
	var selected = c.options[k]
	if c.kind==&"promotion":
		if _study_parent<0 or _direct.has(str(_study_parent)) or commands==0 or \
				cursor!=restarts[_study_parent].first+1: return reject("indirect promotion")
		var before := _trail[commands-1]
		if before.pending_choice!=null: return reject("wrong actor")
		var action := ClassicChessCore.legal_actions(before,before.current_turn)[_picked[commands-1]]
		var pawn := s.piece_by_id(c.piece_id)
		if action.color!=side or pawn.piece_id!=action.piece_id or pawn.coordinate!=action.target or \
				pawn.type_id!=&"pawn" or action.kind!=ChessCoreAction.Kind.MOVE:
			return reject("wrong promoting pawn")
		_direct[str(_study_parent)] = String(selected)
		return true
	if c.kind not in [&"split",&"raise_dead"]: return reject("unhandled prompt")
	if not Responses.Raise.supported(s) or Responses.forecast(s,c)!=selected:
		return reject("policy differs")
	var first := commands-1
	while first>=0 and _trail[first].pending_choice!=null: first -= 1
	if first<0: return reject("missing primary")
	_placements.append({"position":_position(_trail[first]),"before":_path(first,commands),
		"owner":side,"caller":c.piece_id,"kind":String(c.kind),"pick":_wire(selected),
		"options":c.options.map(func(x): return _wire(x))})
	return true


func visit(s: ChessCoreState,remaining: int,ply: int,commands: int) -> bool:
	if commands: _picked[commands-1] += 1
	if s.battle_over and s.pending_choice==null:
		if ply>_last_ply or (ply==_last_ply and commands-ply>_last_prompts):
			_longest = _path(0,commands)
			_last_ply = ply
			_last_prompts = commands-ply
	elif cursor<tokens.size():
		_trail.resize(commands+1)
		_trail[commands] = s
		_picked.resize(commands+1)
		_picked[commands] = maxi(0,int(tokens[cursor])-1)-1
		var c := s.pending_choice
		if c!=null:
			var unit := s.piece_by_id(c.piece_id)
			if unit==null: return reject("missing caller")
			if unit.color==side and not _own(s,c,commands): return false
	return super.visit(s,remaining,ply,commands)


func _grade(item: Dictionary) -> Dictionary:
	_direct = {}
	_placements = []
	_longest = []
	_last_ply = 0
	_last_prompts = 0
	var row := super._grade(item)
	if row.get("error","missing")=="":
		row.promotions = _direct
		row.placements = _placements
		row.longest = _longest
	_trail.clear()
	_picked.clear()
	return row
