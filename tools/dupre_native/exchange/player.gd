extends "res://tools/dupre_native/depth/player.gd"
## Keep the verified CPU setup, forecast replay and retained-turn player.
## This transport also sends the bounded exchange policy.
var mode := 0


class Extended extends Deep:
	var mode := 0

	func run(s: ChessCoreState) -> Dictionary:
		var start := Time.get_ticks_usec()
		perspective = s.current_turn
		snapshot = ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(s))
		var body := JSON.stringify(snapshot)
		var ms := -1
		if budget_ms >= 0:
			ms = maxi(0,budget_ms-ceili((Time.get_ticks_usec()-start)/1000.0))
		var payload := '{"position":%s,"depth":%d,"work":%d,"ms":%d,"witness":%s,"exchange":%d}' % [
			body,depth_limit,work_limit,ms,JSON.stringify(enabled),mode]
		var sent := Time.get_ticks_usec()
		calls += 1
		var response: String = ClassDB.class_call_static(Pilot.PROBE,&"think",payload)
		var received := Time.get_ticks_usec()
		var result: Dictionary = restore(JSON.parse_string(response))
		if result.get("status")=="unsupported": return result
		assumptions.choices = result.assumptions.choices
		for it in result.iterations:
			it.elapsed_us += sent-start
		result["prepare_us"] = sent-start
		result["call_us"] = received-sent
		result["elapsed_us"] = Time.get_ticks_usec()-start
		result["return_us"] = result.elapsed_us - (received-start)
		return result


func _new_search() -> PromotionLadder:
	if not replay.is_empty(): return super._new_search()
	var e := Extended.new()
	e.depth_limit = depth
	e.enabled = witness
	e.mode = mode
	engines.append(e)
	return e


func _play(item: Dictionary) -> Dictionary:
	mode = int(item.exchange)
	return await super._play(item)
