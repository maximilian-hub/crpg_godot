extends SceneTree

const Probe := preload("res://tools/dupre_pair_probe.gd")
var failed := []


func check(ok: bool, label: String) -> void:
	if not ok: failed.append(label)


func _initialize() -> void:
	var prior := {"piece_id":"spider","kind":0,"from":[0,0],"target":[1,1],"path":[[0,1],[1,1]]}
	var better := prior.duplicate(true)
	better.path[0] = [1,0]
	var state := {"status":"last_completed","stop":"clock","depth":2,"attempted":3,
		"line":[prior],"value":30.0,"vetoes":[]}
	var incumbent := {"action":prior,"value":-180.0,"bound":"exact"}
	var candidate := {"action":better,"value":-170.0,"bound":"exact"}
	var pair := [incumbent,candidate]
	var eligible := Probe.PairLadder.prefer(state,pair,false)
	check(eligible.get("alternative")==candidate,"compare at same depth, including full route")
	check(Probe.PairLadder.prefer(state,[candidate],false).is_empty(),"prior missing")
	check(Probe.PairLadder.prefer(state,[incumbent],false).is_empty(),"alternative missing")
	check(Probe.PairLadder.prefer(state,pair,true).is_empty(),"sampled search")
	for bound in ["upper","lower"]:
		for i in 2:
			var partial := pair.duplicate(true)
			partial[i].bound = bound
			check(Probe.PairLadder.prefer(state,partial,false).is_empty(),"bound "+bound+" on "+str(i))
	for change in [{"depth":1,"attempted":2},{"attempted":4},{"value":999999.0},{"value":-999998.0},
			{"vetoes":[{"root":better}]},{"stop":"invalid_resolution"},{"status":"completed"},
			{"status":"all_refuted"},{"status":"unverified_fallback"}]:
		var altered := state.duplicate(true)
		altered.merge(change,true)
		check(Probe.PairLadder.prefer(altered,pair,false).is_empty(),str(change))
	for value in [-180.0,-190.0]:
		candidate.value = value
		check(Probe.PairLadder.prefer(state,pair,false).is_empty(),"no strict improvement")
	for error in failed: printerr(error)
	print("Comparison guard failures: ",failed.size())
	quit(0 if failed.is_empty() else 1)
