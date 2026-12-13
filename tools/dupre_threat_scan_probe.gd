extends ChessCpuPlayer
## Counts actual production calls, not estimated conversions. No probe cache.
var wrappers := 0
var attack_checks := 0

func _new_attack_position(board: Dictionary) -> ChessAttackPosition:
	wrappers += 1
	return super._new_attack_position(board)

func _piece_attacks_square(piece: ModelPiece, origin: Vector2i, target: Vector2i, board: Dictionary, view: ChessAttackPosition = null) -> bool:
	attack_checks += 1
	return super._piece_attacks_square(piece,origin,target,board,view)

func compare_scans() -> Dictionary:
	var policy := DupreMovePolicy.new(self)
	var actions := model.get_legal_primary_actions(controlled_color)
	var king := model.get_king(controlled_color)
	var queries := []
	for action in actions:
		var projected := policy.projected_map(action)
		queries.append([policy._projected_king_coordinate(projected,king),projected.occupancy])
	var rows := []
	var expected := []
	for arm in [false,true,true,false]:
		brain.reuse_king_threat_view = arm
		attack_checks = 0
		wrappers = 0
		var counts := []
		var start := Time.get_ticks_usec()
		for q in queries: counts.append(_king_threat_count(king,q[0],q[1]))
		var elapsed := Time.get_ticks_usec()-start
		if rows.is_empty(): expected = counts
		rows.append({"reuse":arm,"scans":counts.size(),"checks":attack_checks,"wrappers":wrappers,
			"usec":elapsed,"matches":counts==expected})
	return {"rows":rows,"threat_counts":expected}
