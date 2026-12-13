extends SceneTree
## Post-decision check: a legal recapture is not necessarily a safe recapture.
func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		quit(2)
		return
	var fixture = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	if not fixture is Dictionary or fixture.get("source", {}).get("record") != "laptop_player_QI_v_dupre_minotaur" or fixture.source.frame != 42:
		quit(2)
		return
	var decoded := ChessPositionCodec.from_dictionary(fixture.position)
	var state: ChessCoreState = ClassicChessCore.import_position(decoded.position).state
	for pair: Array in [[Vector2i(2,3),Vector2i(2,6)], [Vector2i(3,5),Vector2i(2,6)], [Vector2i(1,7),Vector2i(2,6)]]:
		var moves := ClassicChessCore.legal_actions(state, state.current_turn).filter(
			func(a): return a.kind == ChessCoreAction.Kind.MOVE and a.from == pair[0] and a.target == pair[1])
		if moves.size() != 1:
			printerr("Missing or ambiguous legal move ", pair)
			quit(1)
			return
		var step := DupreClassicCoreBackend.resolve(state, DupreClassicCoreBackend.describe(moves[0]))
		if step.status != ChessCoreStepResult.Status.COMPLETED:
			quit(1)
			return
		state = step.state
	var wins := []
	var rook_can_finish := false
	var replies := ClassicChessCore.legal_actions(state, state.current_turn)
	for a in replies:
		var step := DupreClassicCoreBackend.resolve(state, DupreClassicCoreBackend.describe(a))
		if step.status != ChessCoreStepResult.Status.COMPLETED:
			quit(1)
			return
		if step.state.battle_over and step.state.battle_result == a.color:
			wins.append(DupreClassicCoreBackend.describe(a))
			if a.kind == ChessCoreAction.Kind.MOVE and a.from == Vector2i(7,6) and a.target == Vector2i(2,6) and state.piece_by_id(a.piece_id).type_id == &"rook":
				rook_can_finish = true
	print("After Qg6 Qxg6 Kxg6: ", replies.size(), " settled replies; immediate wins: ", wins)
	quit(0 if rook_can_finish else 1)
