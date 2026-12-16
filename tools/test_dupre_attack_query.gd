extends SceneTree
const Probe := preload("res://scripts/ai/dupre_attack_query_probe.gd")
var errors: Array[String] = []
var comparisons := 0

func _initialize() -> void:
	call_deferred("_run")

func _add(state: ChessCoreState, kind: StringName, square: Vector2i, color: String) -> ChessCorePiece:
	var p := ChessCorePiece.new()
	p.type_id = kind
	p.coordinate = square
	p.color = color
	p.piece_id = "%s:%s" % [kind, square]
	state.add_piece(p)
	return p

func _sweep(state: ChessCoreState, label: String) -> void:
	var before := ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(state))
	for mode in [Probe.Mode.FLAT,Probe.Mode.MASK]:
		var batch := Probe.new(mode).begin(state)
		for n in range(64):
			var target := Vector2i(n >> 3,n & 7)
			for side in ["", "white","black"]:
				comparisons += 1
				if batch.find(target,side) != ClassicChessCore.attackers(state,target,side):
					errors.append("%s mode %s target %s side %s" % [label,mode,target,side])
					return
	if ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(state)) != before:
		errors.append(label + ": query mutated authoritative state")

func _run() -> void:
	var state := ChessCoreState.new()
	var bishop := _add(state,&"bishop",Vector2i(7,7),"black")
	var blocker := _add(state,&"knight",Vector2i(5,5),"white")
	var king := _add(state,&"minotaur_king",Vector2i(3,3),"white")
	_add(state,&"pawn",Vector2i(0,7),"black")
	var pawn := _add(state,&"pawn",Vector2i(7,0),"white")
	pawn.granted_movement_types.assign([&"rook"])
	if bishop in ClassicChessCore.attackers(state,king.coordinate): errors.append("blocked fixture")
	_sweep(state,"blocked and granted")
	state.move_piece(blocker, Vector2i(3,4))
	if bishop not in ClassicChessCore.attackers(state,king.coordinate): errors.append("discovery fixture")
	_sweep(state,"discovered")
	bishop.stunned = true
	if bishop in ClassicChessCore.attackers(state,king.coordinate): errors.append("stun fixture")
	_sweep(state,"stun after discovery")
	state = ChessCoreState.new()
	var archer := _add(state,&"archer_king",Vector2i(4,2),"black")
	var victim := _add(state,&"pawn",Vector2i(4,4),"white")
	if archer not in ClassicChessCore.attackers(state,victim.coordinate): errors.append("range fixture")
	_sweep(state,"ranged")
	archer.custom_state["arrows"] = 0
	if archer in ClassicChessCore.attackers(state,victim.coordinate): errors.append("quiver fixture")
	_sweep(state,"empty quiver")
	state = ChessCoreState.new()
	var rhet := _add(state,&"rhetorician_king",Vector2i(1,1),"black")
	var rook := _add(state,&"rook",Vector2i(1,0),"white")
	if rook in ClassicChessCore.attackers(state,rhet.coordinate): errors.append("suppression fixture")
	_sweep(state,"suppression")
	state = ChessCoreState.new()
	var future := _add(state,&"future_unknown_geometry",Vector2i(7,7),"black")
	future.granted_movement_types.assign([&"knight"])
	if future not in ClassicChessCore.attackers(state,Vector2i(5,6)): errors.append("unregistered type fixture")
	_sweep(state,"unknown type at signed high bit")
	for file in ["leviathan","necro42","wraith","slime43","arakne68","quarterly50","rhetorician"]:
		var bytes := FileAccess.get_file_as_bytes("res://tests/fixtures/dupre_completion/%s.json.gz" % file)
		var data = JSON.parse_string(bytes.decompress_dynamic(4194304, FileAccess.COMPRESSION_GZIP).get_string_from_utf8())
		var imported := ClassicChessCore.import_position(ChessPositionCodec.from_dictionary(data.position).position)
		if not imported.ok:
			errors.append(file + " import failed")
			continue
		_sweep(imported.state,file)
		var children := 0
		for action in ClassicChessCore.legal_actions(imported.state,imported.state.current_turn):
			var child := DupreClassicCoreBackend.resolve(imported.state, DupreClassicCoreBackend.describe(action))
			if child.status != ChessCoreStepResult.Status.COMPLETED: continue
			_sweep(child.state,file + " child")
			children += 1
			if children == 2: break
		if children != 2: errors.append(file + " missing children")
	if not errors.is_empty(): printerr(errors)
	print("ATTACK QUERY: ", "PASS" if errors.is_empty() else "FAIL", " (",comparisons," ordered comparisons)")
	quit(0 if errors.is_empty() else 1)
