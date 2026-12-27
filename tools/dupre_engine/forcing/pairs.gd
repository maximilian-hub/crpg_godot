extends "res://tools/dupre_engine/forcing/routed.gd"
## For the two-placement Slime control keep one longest opposing path per
## ordered pair. Only the commands of the opposing player reach the trial.
var _pairs := {}
var _watch := false


func visit(s: ChessCoreState,remaining: int,ply: int,commands: int) -> bool:
	if not super.visit(s,remaining,ply,commands): return false
	if _watch and s.battle_over and s.pending_choice==null:
		var line := _path(0,commands)
		if line.size()<3: return reject("incomplete placement pair")
		for j in [1,2]:
			if line[j].kind!="split" or line[j].owner==side: return reject("unexpected owner")
		var key := str(line[1].index)+"-"+str(line[2].index)
		var measured: Dictionary = _pairs.get(key,{"ply":0,"line":[]})
		if ply>measured.ply or (ply==measured.ply and commands>measured.line.size()):
			_pairs[key] = {"ply":ply,"line":line}
	return true


func _grade(item: Dictionary) -> Dictionary:
	_watch = item.get("pairs",false)
	_pairs = {}
	var result := super._grade(item)
	if _watch and result.get("error","missing")=="":
		result.pairs = _pairs
	return result
