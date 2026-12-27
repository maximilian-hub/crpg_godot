extends "res://tools/dupre_native/wraith/horizon/lines.gd"
## At action eleven a pawn can promote before the scheduled Wraith moves.
## Resolve every option through the game without charging another primary.
var promotion_nodes := 0


func exhaustive(s: ChessCoreState, left: int, ply: int) -> int:
	if left == 0 or s.battle_over: return int(evaluator.score(s,ply))
	var values := []
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		var step := resolve(s,a)
		if step == null: return 0
		if step.status == OK_STEP:
			values.append(exhaustive(step.state,left-1,ply+1))
			continue
		if not _require(step.choice.kind==&"promotion" and step.choice.piece_id==a.piece_id and
				step.choice.options.size()==4,"unexpected prompt in clock panel"): return 0
		promotion_nodes += 1
		for option in step.choice.options:
			var final := resolve(step.state,null,option)
			if final==null or not _require(final.status==OK_STEP,"failed promotion"): return 0
			values.append(exhaustive(final.state,left-1,ply+1))
	if not _require(not values.is_empty(),"unsettled turn"): return 0
	return values.max() if s.current_turn==evaluator.perspective else values.min()


func _grade(item: Dictionary) -> Dictionary:
	promotion_nodes = 0
	var row := super._grade(item)
	row.promotions = promotion_nodes
	return row
