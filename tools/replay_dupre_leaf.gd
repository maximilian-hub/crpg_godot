extends SceneTree
## Re-evaluate captured leaves with fresh imports; no search, rendering or deadline.
const Tail := preload("res://tools/dupre_leaf_tail_probe.gd")
const Backend := preload("res://scripts/ai/dupre_classic_core_backend.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		printerr("Expected the leaf-fixture JSON path")
		quit(2)
		return
	var fixtures = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	if not fixtures is Dictionary or fixtures.is_empty():
		quit(2)
		return
	var masks := Backend.AttackProbe.new(Backend.AttackProbe.Mode.MASK)
	var rows := {}
	var ids: Array = fixtures.keys()
	# Rotate fixtures so temperature/cache/order do not systematically favor one.
	for i in range(25):
		for j in range(ids.size()):
			var id = ids[(i+j)%ids.size()]
			var fx: Dictionary = fixtures[id]
			var imported := ClassicChessCore.import_position(ChessPositionCodec.from_dictionary(fx.position).position)
			if not imported.ok:
				printerr(imported)
				quit(1)
				return
			var profile := Tail.new()
			var result := Backend.evaluate_static(imported.state,fx.perspective,true,true,true,true,profile,false,masks)
			var sample: Dictionary = profile.rows[0]
			if not is_equal_approx(result.score,fx.sample.score) or sample.actions[0] != int(fx.sample.actions[0]) or sample.actions[1] != int(fx.sample.actions[1]):
				printerr("Replay score/action counts changed: ",id)
				quit(1)
				return
			if i == 0:
				var fresh := ClassicChessCore.import_position(ChessPositionCodec.from_dictionary(fx.position).position)
				var plain := Backend.evaluate_static(fresh.state,fx.perspective,true,true,true,true,null,false,masks)
				if plain.score != result.score or plain.endgame != result.endgame or not _same_actions(plain.own_actions,result.own_actions) or not _same_actions(plain.enemy_actions,result.enemy_actions):
					printerr("Enabling instrumentation changed leaf evaluation: ",id)
					quit(1)
					return
			rows.get_or_add(id,[]).append(sample)
	print("REPLAY ",JSON.stringify(rows))
	quit()

func _same_actions(left: Array, right: Array) -> bool:
	if left.size() != right.size(): return false
	for i in range(left.size()):
		if Backend.describe(left[i]) != Backend.describe(right[i]): return false
	return true
