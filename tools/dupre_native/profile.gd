extends "res://tools/dupre_danger_window.gd"
## This collector exists only on a private CPU snapshot. Untimed replays,
## model execution and the serialization below never enter the search timers.
var instrument := false


class Profile extends WindowLadder:
	var witness_core_us := 0
	var witness_eval_us := 0

	func primary_us() -> int:
		var total := 0
		for bucket in timer.resolution_by_action_kind.values(): total += int(bucket.usec)
		return total

	func witness(s: ChessCoreState,ply: int) -> Dictionary:
		var earlier := primary_us()
		var before := eval_us
		var answer := super.witness(s,ply)
		witness_core_us += primary_us()-earlier
		witness_eval_us += eval_us-before
		return answer

	func choose(s: ChessCoreState,option) -> ChessCoreStepResult:
		var start := Time.get_ticks_usec()
		var result := super.choose(s,option)
		timer.end_span(&"choice",start)
		return result

	func run(s: ChessCoreState) -> Dictionary:
		timer = ChessCorePerformanceMetrics.new()
		timer.transition_timing = true
		timer.detailed_analysis_enabled = true
		s.performance_metrics = timer
		var result := super.run(s)
		s.performance_metrics = null
		result["profile"] = {"spans":timer.transition_usec,"calls":timer.transition_calls,
			"core":timer.snapshot(),"witness_core_us":witness_core_us,"witness_eval_us":witness_eval_us}
		return result


func _new_search() -> PromotionLadder:
	if not instrument: return super._new_search()
	var e := Profile.new()
	e.depth_limit = depth
	e.replay = replay
	e.charge_all_choices = true
	e.verify_immediate = true
	e.inspect_danger = true
	return e


func _play(item: Dictionary) -> Dictionary:
	instrument = item.instrument
	return await super._play(item)


func _turn(item: Dictionary,cpu: ChessCpuPlayer,other: ChessCpuPlayer,start: ChessCoreState) -> Dictionary:
	var row := await super._turn(item,cpu,other,start)
	if row.is_empty(): return {}
	_require(not row.has("follow"),"profile expects a single turn")
	row["public"] = _position(active.snapshot)
	return row
