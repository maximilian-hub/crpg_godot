extends "res://tools/dupre_preview/check.gd"
## Compare the unsupported-roster route with selecting regular Dupré explicitly.
## Stop after Think so neither animation nor another turn can affect the sample.
var trace := {}
var start := 0


func mark(stage: StringName) -> void:
	trace[String(stage)] = Time.get_ticks_usec() - start


func exercise() -> void:
	for i in 6:
		await load_board("wraith42")
		var route := "fallback" if i in [0,3,4] else "direct"
		select_brain("black",Preview.EXPERIMENT if route=="fallback" else ChessCpuPlayer.BrainKind.DUPRE)
		box._configure_ai(Mode.MANUAL)
		box._set_mode(BoardSandbox.Mode.PLAY)
		var cpu := box.game.black_cpu_player
		if not check(cpu==box.regular.black and cpu.brain is DupreAiBrain and
				not box.workers.black.is_enabled and not box.think_button.disabled,"wrong player"): return
		cpu.brain.think_budget_msec = 300
		cpu.decision_trace = mark
		trace = {}
		begin(str(i))
		start = Time.get_ticks_usec()
		await box.think_ai()
		var elapsed := Time.get_ticks_usec()-start
		await process_frame
		phase = ""
		cpu.decision_trace = Callable()
		check(cpu.last_thought!=null and box.history.cursor==0 and box.model.is_settled(),"missing Think")
		results.append({"route":route,"budget_ms":cpu.brain.think_budget_msec,"elapsed_us":elapsed,
			"trace":trace,"max_gap_us":metrics[str(i)].max()})
