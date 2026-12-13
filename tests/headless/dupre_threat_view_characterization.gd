extends Node

const Probe := preload("res://tools/dupre_threat_scan_probe.gd")
var cpu := Probe.new()
var failures: Array[String] = []
var checks := 0


func _ready() -> void:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	add_child(model)
	for i in range(8): model.board.append([null,null,null,null,null,null,null,null])
	model.is_initialized = true
	cpu.model = model
	add_child(cpu)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	_expect(cpu.brain.reuse_king_threat_view, "Dupre defaults to reuse")
	var king := ClassicKing.new("white",Vector2i(4,4))
	var knight := Knight.new("black",Vector2i(2,3))
	var pawn := Pawn.new("black",Vector2i(0,4))
	for piece in [king,knight,pawn]: model.add_piece(piece,piece.coordinate)
	pawn.grant_movement_type(&"rook")
	var board := cpu._current_board_state()
	_compare(king,board,2,"ordinary knight and granted rook")
	for kind in [ChessCpuPlayer.BrainKind.RYCK,ChessCpuPlayer.BrainKind.LEMAY]:
		cpu.set_brain(kind)
		cpu.wrappers = 0
		_expect(cpu._king_threat_count(king,king.coordinate,board)==2 and cpu.wrappers==2,
			"other brains still construct their original per-piece views")
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	pawn.stunned = true
	_compare(king,board,1,"between scans, observe stun")
	pawn.stunned = false
	var minotaur := MinotaurKing.new("black",Vector2i(4,0))
	var spider := ArakneKing.new("black",Vector2i(3,4))
	var rhetorician := RhetoricianKing.new("white",king.coordinate)
	var archer := ArcherKing.new("black",Vector2i(4,2))
	var leviathan := LeviathanKing.new("black",Vector2i(2,2))
	for piece in [minotaur,spider,rhetorician,archer,leviathan]: add_child(piece)
	board = {king.coordinate:king, minotaur.coordinate:minotaur}
	minotaur.set_cooldown(0)
	_compare(king,board,1,"ready Charge")
	board[Vector2i(4,1)] = {"color":"white","type":"bone_pawn"}
	_compare(king,board,0,"synthetic blocker on Charge line")
	board.erase(Vector2i(4,1))
	minotaur.set_cooldown(1)
	_compare(king,board,0,"Charge cooldown honored on next scan")
	board = {king.coordinate:king,spider.coordinate:spider}
	spider.set_cooldown(0)
	spider.stunned = true # direct attack disabled; exercise the existing ability branch
	_compare(king,board,1,"ready Spike Burst branch")
	spider.set_cooldown(1)
	_compare(king,board,0,"Spike Burst not ready")
	board[king.coordinate] = rhetorician
	spider.set_cooldown(0)
	_compare(rhetorician,board,0,"Rhetorician adjacency skips even a ready ability")
	board = {king.coordinate:king, archer.coordinate:archer}
	_compare(king,board,1,"unsuppressed Archer can shoot")
	archer.arrows = 0
	_compare(king,board,0,"empty quiver between scans")
	archer.arrows = 2
	board[Vector2i(3,2)] = rhetorician
	_compare(king,board,0,"suppressed Archer")
	# Some projected boards alias the same Leviathan in four occupancy slots.
	# A coordinate read through any alias must have the same initial value
	# after each direct query, even in a different insertion order.
	var cells := ChessPieceCatalog.footprint(&"leviathan_king",leviathan.coordinate)
	for order in range(2):
		board = {king.coordinate:king,knight.coordinate:knight}
		for sq in cells: board[sq] = leviathan
		var view := cpu._new_attack_position(board)
		var core: ChessCorePiece = view.get_core_occupancy()[leviathan.coordinate]
		var initial := core.coordinate
		for sq in cells:
			var old := cpu._piece_attacks_square(leviathan,sq,king.coordinate,board)
			_expect(cpu._piece_attacks_square(leviathan,sq,king.coordinate,board,view)==old
				and core.coordinate==initial, "restore aliased footprint origin after each attack")
		_compare(king,board,-1,"footprint and second attacker")
		cells.reverse()
	if failures.is_empty(): print("DUPRE THREAT VIEW: PASS (",checks," checks)")
	else:
		for msg in failures: printerr("FAIL ",msg)
	get_tree().quit(0 if failures.is_empty() else 1)


func _compare(king: ModelPiece, board: Dictionary, expected: int, label: String) -> void:
	var snapshot := ChessPositionCodec.to_json(cpu.model.capture_position(),false)
	var state := cpu.rng.state
	var original := -1
	var queries := 0
	for arm in [false,true]:
		cpu.brain.reuse_king_threat_view = arm
		cpu.wrappers = 0
		cpu.attack_checks = 0
		var count := cpu._king_threat_count(king,king.coordinate,board)
		if not arm:
			original = count
			queries = cpu.attack_checks
		_expect(count==original and (expected==-1 or count==expected) and cpu.attack_checks==queries
			and cpu.wrappers==(mini(queries,1) if arm else queries), label + " (reuse=" + str(arm) + ")")
	_expect(cpu.rng.state==state and ChessPositionCodec.to_json(cpu.model.capture_position(),false)==snapshot,
		label + " leaves the live model and RNG alone")


func _expect(ok: bool, message: String) -> void:
	checks += 1
	if not ok: failures.append(message)
