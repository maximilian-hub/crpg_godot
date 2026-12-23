extends "res://tools/dupre_native/quarterly/player.gd"
## Keep the original oracle, CPU command replay and retained-turn tests.
const WorkerCpu := preload("res://tools/dupre_native/worker/cpu.gd")
var background := OS.get_environment("DUPRE_BACKGROUND")=="1"
var spans := []


class Observed extends Challenger:
	func choose_plan(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
		engine = engine_factory.call()
		var job = player.ticket
		var plan: ChessAiPlan = await job.decide(actions)
		if plan==null or job.actual!="worker": return plan
		snapshot = job.snapshot
		engine.snapshot = job.position
		engine.calls = job.calls
		engine.terminal_distance = true
		engine.perspective = snapshot.current_turn
		measurement = Pilot.Native.restore(job.forecast.duplicate(true))
		return plan


# Sample the main loop only inside think(). Include the two edge intervals,
# so a fully synchronous decision with no process_frame still records a gap.
class Meter extends RefCounted:
	var spans: Array
	var tree: SceneTree
	var last := 0
	var gaps := []

	func _init(player: ChessCpuPlayer, samples: Array) -> void:
		tree = player.get_tree()
		spans = samples
		player.thinking_changed.connect(change)

	func tick() -> void:
		var now := Time.get_ticks_usec()
		gaps.append(now-last)
		last = now

	func change(thinking: bool) -> void:
		if thinking:
			gaps = []
			tree.process_frame.connect(tick)
			last = Time.get_ticks_usec()
		else:
			tick()
			tree.process_frame.disconnect(tick)
			spans.append(gaps)


static func attach(cpu: ChessCpuPlayer, factory: Callable) -> Challenger:
	var observed := Observed.new(cpu)
	observed.engine_factory = factory
	cpu.brain = observed
	cpu.decision_trace = observed.trace
	return observed


func _run() -> void:
	var config := OS.get_environment("DUPRE_WORKER_EXTENSION")
	if not config.is_empty() and GDExtensionManager.load_extension(config)!=GDExtensionManager.LOAD_STATUS_OK:
		printerr("Worker extension failed to load")
		quit(1)
		return
	await super._run()


func _new_cpu() -> ChessCpuPlayer:
	return WorkerCpu.new() if background and replay.is_empty() else super._new_cpu()


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := super._cpu(model,side)
	if background and replay.is_empty() and side==model.current_turn: active = attach(cpu,_new_search)
	return cpu


func _turn(item: Dictionary,cpu: ChessCpuPlayer,other: ChessCpuPlayer,start: ChessCoreState) -> Dictionary:
	spans.clear()
	var meter := Meter.new(cpu,spans)
	var row := await super._turn(item,cpu,other,start)
	cpu.thinking_changed.disconnect(meter.change)
	if row.is_empty(): return {}
	_require(spans.size()==(2 if row.has("follow") else 1),"lost frame samples")
	row["gaps_us"] = spans[0]
	if row.has("follow"): row.follow["gaps_us"] = spans[1]
	return row
