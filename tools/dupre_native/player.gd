extends "res://tools/dupre_danger_window.gd"
## Only the offline driver loads the temporary library. The inherited player
## revalidates every route, plays it, and independently rebuilds each forecast.
const PROBE := &"DupreSearchProbe"
var use_native := false


class Native extends PromotionLadder:
	var calls := 0

	# JSON.parse_string maps all numbers to floats. Restore the descriptor
	# and counter types, preserving scores and the reference's parsed veto key.
	static func restore(v, key := ""):
		if key == "root": return v
		if v is Dictionary:
			for k in v: v[k] = restore(v[k],k)
		elif v is Array:
			for i in v.size(): v[i] = restore(v[i])
		elif v is float and key not in ["score","value"]:
			return int(v)
		return v

	func run(s: ChessCoreState) -> Dictionary:
		if not replay.is_empty(): return super.run(s)
		var start := Time.get_ticks_usec()
		perspective = s.current_turn
		var position := ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(s))
		var body := JSON.stringify(position)
		var ms := -1
		if budget_ms >= 0:
			ms = maxi(0,budget_ms-ceili((Time.get_ticks_usec()-start)/1000.0))
		var payload := '{"position":%s,"depth":%d,"work":%d,"ms":%d}' % [body,depth_limit,work_limit,ms]
		var sent := Time.get_ticks_usec()
		calls += 1
		var response: String = ClassDB.class_call_static(PROBE,&"think",payload)
		var received := Time.get_ticks_usec()
		var result: Dictionary = restore(JSON.parse_string(response))
		if result.get("status") == "unsupported": return result
		assumptions.choices = result.assumptions.choices
		for it in result.iterations:
			it.elapsed_us += sent-start
		result["prepare_us"] = sent-start
		result["call_us"] = received-sent
		result["elapsed_us"] = Time.get_ticks_usec()-start
		result["return_us"] = result.elapsed_us - (received-start)
		result["overrun_us"] = maxi(0,result.elapsed_us-budget_ms*1000) if budget_ms>=0 else 0
		return result


func _run() -> void:
	var config := OS.get_environment("DUPRE_SEARCH_EXTENSION")
	if config.is_empty() or GDExtensionManager.load_extension(config)!=GDExtensionManager.LOAD_STATUS_OK or not ClassDB.class_exists(PROBE):
		printerr("Cannot load temporary search extension")
		quit(1)
		return
	await super._run()


func _new_search() -> PromotionLadder:
	if not use_native or not replay.is_empty(): return super._new_search()
	var e := Native.new()
	e.depth_limit = depth
	return e


func _play(item: Dictionary) -> Dictionary:
	use_native = item.native
	return await super._play(item)


func _turn(item: Dictionary,cpu: ChessCpuPlayer,other: ChessCpuPlayer,start: ChessCoreState) -> Dictionary:
	var row := await super._turn(item,cpu,other,start)
	if row.is_empty(): return {}
	if use_native and replay.is_empty():
		_require(active.engine is Native and active.engine.calls == 1,"expected one native request")
	if not row.has("follow"): row["public"] = _position(active.snapshot)
	return row
