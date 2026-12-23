extends "res://tools/dupre_combined_probe.gd"
## Use the same CPU, promotion handoff, retained-turn player and independent
## Godot replay as the pilot. The only new search input is a policy switch.
const Pilot := preload("res://tools/dupre_native/player.gd")
var witness := false
var engines := []


class Deep extends Pilot.Native:
	var enabled := false
	var snapshot := {}

	func run(s: ChessCoreState) -> Dictionary:
		var start := Time.get_ticks_usec()
		perspective = s.current_turn
		snapshot = ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(s))
		var body := JSON.stringify(snapshot)
		var ms := -1
		if budget_ms >= 0:
			ms = maxi(0,budget_ms-ceili((Time.get_ticks_usec()-start)/1000.0))
		var payload := '{"position":%s,"depth":%d,"work":%d,"ms":%d,"witness":%s}' % [
			body,depth_limit,work_limit,ms,JSON.stringify(enabled)]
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


func _run() -> void:
	var config := OS.get_environment("DUPRE_SEARCH_EXTENSION")
	if config.is_empty() or GDExtensionManager.load_extension(config)!=GDExtensionManager.LOAD_STATUS_OK or not ClassDB.class_exists(Pilot.PROBE):
		printerr("Cannot load temporary search extension")
		quit(1)
		return
	await super._run()


func _decode(data: Dictionary) -> ChessCoreState:
	var s := super._decode(data)
	if s!=null:
		for entity in s.autonomous_entities:
			entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	return s


func _new_search() -> PromotionLadder:
	if not replay.is_empty(): return super._new_search()
	var e := Deep.new()
	e.depth_limit = depth
	e.enabled = witness
	engines.append(e)
	return e


func _play(item: Dictionary) -> Dictionary:
	witness = item.witness
	return await super._play(item)


func _turn(item: Dictionary,cpu: ChessCpuPlayer,other: ChessCpuPlayer,start: ChessCoreState) -> Dictionary:
	engines.clear()
	var row := await super._turn(item,cpu,other,start)
	if row.is_empty(): return {}
	if replay.is_empty():
		_require(engines.size()==(2 if row.has("follow") else 1),"wrong number of decisions")
		for engine in engines: _require(engine.calls==1,"expected one request per decision")
		row["public"] = engines[0].snapshot
		if row.has("follow"): row.follow["public"] = engines[1].snapshot
	engines.clear()
	return row
