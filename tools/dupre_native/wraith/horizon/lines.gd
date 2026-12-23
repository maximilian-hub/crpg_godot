extends "res://tools/dupre_native/wraith/play/oracle.gd"
## Re-score the native forecast with actual Godot projectile routes. No
## bitboards or native timer calculations are used in this check.
class Estimate extends Ladder:
	var cost := 50

	func hit(s: ChessCoreState, start: Vector2i, target: ChessCorePiece) -> bool:
		var copy := s.copy()
		var at := start
		while true:
			at = WraithCoreRules.next_projectile_square(copy,at,target)
			if at == target.coordinate: return true
			if not ClassicChessCore._remove_cursed_mark(copy,at,[],false): return false
		return false

	func exposed(s: ChessCoreState, entity, king: ChessCorePiece) -> bool:
		var actor := s.current_turn
		var turn := s.global_turn_number
		var walks := 0
		while actor != entity.owner_color or turn < entity.custom_state.next_move_turn:
			if actor == king.color: walks += 1
			if walks > 3: return false
			if actor == "black": turn += 1
			actor = "black" if actor=="white" else "white"
		var home := Vector2i(7 if king.color=="white" else 0,4)
		if walks and (king.type_id==&"arakne_king" or not king.granted_movement_types.is_empty()
				or (not king.has_moved and king.coordinate==home)): return false
		var target := king.copy()
		for r in 8:
			for c in 8:
				target.coordinate = Vector2i(r,c)
				var d := (target.coordinate-king.coordinate).abs()
				if maxi(d.x,d.y)<=walks and not hit(s,entity.coordinate,target): return false
		return true

	func score(s: ChessCoreState, ply := 0) -> float:
		var value := super.score(s,ply)
		if s.battle_over: return value
		for e in s.autonomous_entities:
			if e.type_id != &"wraith": continue
			var k := s.piece_by_id(e.target_piece_id)
			if k!=null and k.is_king() and k.current_hp==1 and exposed(s,e,k):
				value += -cost if k.color==perspective else cost
		return value


func _grade(item: Dictionary) -> Dictionary:
	if not item.has("play"):
		evaluator = Ladder.new()
		if item.cost:
			var estimate := Estimate.new()
			estimate.cost = int(item.cost)
			evaluator = estimate
		return super._grade(item)
	# Fresh decisions on each defending turn, with the same opposing
	# shuffle used in the exhaustive loss demonstration.
	var s := _decode(item.position)
	if s==null: return {}
	var cmd: Dictionary = item.play
	cmd.color = s.current_turn
	var moves := []
	for move in [cmd,item.reply]:
		var a: ChessCoreAction
		if move is String:
			var options := ClassicChessCore.legal_actions(s,s.current_turn).filter(func(x): return _move(x)==move)
			if not _require(options.size()==1,"missing reply"): return {}
			a = options.front()
		else:
			a = _find(s,move)
		if a==null: return {}
		var result := resolve(s,a)
		if result==null or not _require(result.status==OK_STEP,"unsettled move"): return {}
		moves.append(_move(a))
		s = result.state
		if s.battle_over: break
	return {"id":label,"position":_position(s),"moves":moves,"winner":s.battle_result}
