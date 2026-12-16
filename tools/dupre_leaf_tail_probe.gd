extends DupreClassicCoreBackend.LeafProfile
## Offline only. No position hashing, copying, JSON or file I/O during decisions.
const WATCH := 166
var rows := []
var captures := {}
var _parts := {}
var _start := 0
var _own_end := 0
var _peak := -1

func mark(stage: StringName, start: int) -> int:
	var end := Time.get_ticks_usec()
	if stage in [&"material", &"terminal"]:
		_start = start
		_own_end = 0
		_parts = {}
	if stage == &"mobility" and _own_end > 0:
		_parts["own_mobility"] = _own_end - start
		_parts["enemy_mobility"] = end - _own_end
	else: _parts[String(stage)] = end - start
	return end

func own_mobility_done() -> void:
	_own_end = Time.get_ticks_usec()

func finish(state: ChessCoreState, perspective: String, score: float, own: int, enemy: int) -> void:
	var total := Time.get_ticks_usec() - _start
	var entry := {"ordinal":calls,"total":total,"stages":_parts,"score":score,"actions":[own,enemy]}
	rows.append(entry)
	if total > _peak or calls == WATCH:
		var kept := {"state":state,"perspective":perspective,"sample":entry}
		if calls == WATCH: captures["watch"] = kept
		if total > _peak:
			captures["peak"] = kept
			_peak = total

func report() -> Dictionary:
	var fixtures := {}
	for tag in captures:
		var data: Dictionary = captures[tag]
		fixtures[tag] = {"position":ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(data.state)),
			"perspective":data.perspective,"sample":data.sample}
	return {"rows":rows,"fixtures":fixtures}
