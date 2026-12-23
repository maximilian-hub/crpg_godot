extends "res://tools/dupre_native/quarterly/mirror.gd"
## Reuse both frozen 16-action openings and their unmodified end states.
const Harness := preload("res://tools/dupre_native/worker/player.gd")


func _run() -> void:
	if GDExtensionManager.load_extension(OS.get_environment("DUPRE_WORKER_EXTENSION"))!=GDExtensionManager.LOAD_STATUS_OK:
		quit(1)
		return
	await super._run()


func _new_cpu() -> ChessCpuPlayer:
	return Harness.WorkerCpu.new()


func _turn(item: Dictionary,cpu: ChessCpuPlayer,other: ChessCpuPlayer,start: ChessCoreState) -> Dictionary:
	if not active is Harness.Observed:
		active = Harness.attach(cpu,_new_search)
		active.max_book_moves = 0
		active.think_budget_msec = 7000
		active.max_reply_leaves = -1
	return await super._turn(item,cpu,other,start)
