extends SceneTree
## Scheduling-state contract; replay tests separately verify the actual moves.
const Probe := preload("res://tools/dupre_pressure_probe.gd")
var failed := false

func check(ok: bool, label: String) -> void:
	if not ok:
		printerr(label)
		failed = true

func root_record(name_: String) -> Dictionary:
	return {"action":null, "phase":"screening", "screen_status":DupreAiBrain.ScreenStatus.READY,
		"pressure_witness":{"answer":name_}, "reply_scores":{}, "reply_lower_bounds":{},
		"known_loss":0.0, "known_terminal_loss":false}

func _initialize() -> void:
	var p := Probe.new(null)
	var first := root_record("A")
	var second := root_record("B")
	var untested := root_record("C")
	untested.erase("pressure_witness")
	p.roots.assign([untested, first, second])
	p.credit = 2
	p.probes = 3
	p._pick_focus()
	check(is_same(p.focus, first), "A geometric threat alone does not own a slot")
	first.received_extra_screen = true
	first.pressure_negative = "completed opponent reply"
	p._pick_focus()
	check(is_same(p.focus, second) and p.witness.answer == "B", "B must earn its own independent witness")
	check(first.received_extra_screen and not second.has("received_extra_screen"), "No transfer of safety labels")
	check(p.credit == 2 and p.probes == 3, "Release cannot mint probes or scheduling credit")
	second.screen_status = DupreAiBrain.ScreenStatus.INCOMPLETE
	p._pick_focus()
	check(p.focus.is_empty() and p.witness.is_empty(), "No viable backup: ordinary round-robin")
	second.screen_status = DupreAiBrain.ScreenStatus.READY
	for field in ["known_terminal_loss","pressure_veto"]:
		second[field] = true
		check(not p._can_focus(second), "Rejected root cannot buy work: " + field)
		second[field] = false
	second.known_loss = 1.0
	check(not p._can_focus(second), "Existing negative evidence stops work")
	check(p.handoff_log.map(func(e): return e.event) == ["focus","release","focus","release"], "Stable focus/release history")
	var args := OS.get_cmdline_user_args()
	if args.size() == 1: check_rook_lines(args[0])
	if not failed: print("Pressure handoff checks: PASS")
	quit(1 if failed else 0)

# Outside search and timing: replay both concrete opponent answers. Insist
# on exactly one legal path instead of manufacturing a move for the square.
func play(state: ChessCoreState, origin: Vector2i, target: Vector2i) -> ChessCoreState:
	if state == null: return null
	var legal := ClassicChessCore.legal_actions(state, state.current_turn).filter(
		func(a): return a.kind == ChessCoreAction.Kind.MOVE and a.from == origin and a.target == target)
	check(legal.size() == 1, "Expected one legal move: %s -> %s" % [origin,target])
	if legal.size() != 1: return null
	var step := DupreClassicCoreBackend.resolve(state, DupreClassicCoreBackend.describe(legal[0]))
	check(step.status == ChessCoreStepResult.Status.COMPLETED, "Unsettled move")
	return step.state if step.status == ChessCoreStepResult.Status.COMPLETED else null

func check_rook_lines(file: String) -> void:
	var fixture = JSON.parse_string(FileAccess.get_file_as_string(file))
	if not fixture is Dictionary or fixture.get("source",{}).get("frame") != 166:
		check(false,"Expected Slime 166 fixture")
		return
	var decoded := ChessPositionCodec.from_dictionary(fixture.position)
	var initial: ChessCoreState = ClassicChessCore.import_position(decoded.position).state
	var ours := initial.occupant(Vector2i(4,0)).piece_id
	var queen := initial.occupant(Vector2i(5,2)).piece_id
	var ra3 := play(initial,Vector2i(4,0),Vector2i(5,0))
	var reply := play(ra3,Vector2i(6,1),Vector2i(5,0))
	check(reply != null and reply.piece_by_id(ours) == null and reply.piece_by_id(queen) != null, "b2xa3 takes the rook without paying the queen")
	var rc4 := play(initial,Vector2i(4,0),Vector2i(4,2))
	reply = play(rc4,Vector2i(5,2),Vector2i(4,2))
	var answer := play(reply,Vector2i(6,0),Vector2i(4,2))
	check(answer != null and answer.piece_by_id(ours) == null and answer.piece_by_id(queen) == null, "Qc3xc4 Qa2xc4 exchanges the rook for the queen")
	check(initial.piece_by_id(ours) != null and initial.piece_by_id(queen) != null, "Initial position was modified")
