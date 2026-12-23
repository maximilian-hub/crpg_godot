extends "res://tools/dupre_challenger.gd"
## Use the production tests' exact boards. Change only one private stream.
const Controls := preload("res://tests/headless/dupre_choice_characterization.gd")


func _run() -> void:
	var boards := Controls.new()
	for stream in [&"archer_volley", &"lunacy", &"wraith_curse_mark"]:
		var reference := []
		var wins := 0
		var pos := boards._chance_board(stream)
		for seed_value in range(1, 7):
			label = "%s/%d" % [stream, seed_value]
			pos.random_states[stream] = ClassicChessCore.seeded_random_state(seed_value)
			if stream == &"archer_volley":
				var state := _decode(ChessPositionCodec.to_dictionary(pos))
				var played := ClassicChessCore.resolve_action(state, _find(state,"@c3c3"))
				if played.state.battle_over: wins += 1
			var r := await _play({"id":label,"position":ChessPositionCodec.to_dictionary(pos),
				"context":{"seed":90210},"depth":2,"work":-1,"ms":-1,"staged":false})
			if r.is_empty(): break
			var m: Dictionary = r.search
			var signature := [m.line, m.value, m.status, m.root_rows, m.assumptions, m.vetoes,
				m.resolutions, m.nodes, m.cutoffs, m.leaves]
			for it in m.iterations: signature.append([it.score,it.line,it.nodes,it.resolutions])
			if reference.is_empty(): reference = signature
			_require(signature == reference, "private stream changed planning")
			_require(m.depth == 2 and m.status == "completed", "search incomplete")
			if stream != &"wraith_curse_mark": _require(m.assumptions.samples.has(stream), "missing sample")
		if stream == &"archer_volley": _require(wins == 4, "need both outcomes in real play")
		print("Checked ", stream, " over six seeds")
	boards.free()
	var a := {"kind":0,"piece_id":"a","from":[0,0],"target":[1,1],"path":[[1,0],[1,1]]}
	var b := a.duplicate(true)
	b.path[0] = [0,1]
	_require(Audit.matches(a,a) and not Audit.matches(a,b), "path identity")
	for error in errors: printerr("INVALID ", error)
	quit(0 if errors.is_empty() else 1)
