extends "res://tools/dupre_engine/forcing/routed.gd"
## Collect all complete replies to the alternative under the real rules.
var _defenses := {}


func visit(s: ChessCoreState,remaining: int,ply: int,commands: int) -> bool:
	if not super.visit(s,remaining,ply,commands): return false
	if s.battle_over and s.pending_choice==null:
		if ply!=3 or commands!=3: return reject("expected three primary actions")
		var path := _path(0,commands)
		var key := str(path[1].index)
		if _defenses.has(key) or path[1].owner==side: return reject("duplicate or retained turn")
		_defenses[key] = path
	return true


func _grade(item: Dictionary) -> Dictionary:
	_defenses = {}
	var row := super._grade(item)
	if row.get("error","missing")=="":
		row.defenses = _defenses
	return row
