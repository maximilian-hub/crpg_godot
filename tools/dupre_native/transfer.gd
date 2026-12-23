extends SceneTree
## Runs only in a disposable empty project. No game scripts or rules here.
const PROBE := &"DupreTransferProbe"
const WARMUP := 5
const REPETITIONS := 100


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var status := GDExtensionManager.load_extension("res://probe.gdextension")
	if status!=GDExtensionManager.LOAD_STATUS_OK or not ClassDB.class_exists(PROBE):
		printerr("Cannot load extension ",status)
		quit(1)
		return
	var control := "Dupré ♞ — 雪"
	if ClassDB.class_call_static(PROBE,&"transfer",control)!=control:
		printerr("Unicode round trip failed")
		quit(1)
		return
	var positions: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var results := {}
	for key in positions:
		var position: Dictionary = positions[key]
		var samples := []
		var size := 0
		for i in WARMUP+REPETITIONS:
			var start := Time.get_ticks_usec()
			var payload := JSON.stringify(position)
			var sent := Time.get_ticks_usec()
			var response: String = ClassDB.class_call_static(PROBE,&"transfer",payload)
			var returned := Time.get_ticks_usec()
			var decoded = JSON.parse_string(response)
			var end := Time.get_ticks_usec()
			if response!=payload or decoded!=position:
				printerr("Transfer mismatch ",key)
				quit(1)
				return
			if i==0: size = payload.to_utf8_buffer().size()
			if i>=WARMUP: samples.append([sent-start,returned-sent,end-returned,end-start])
		results[key] = {"bytes":size,"samples":samples}
	var out := FileAccess.open(args[1],FileAccess.WRITE)
	out.store_string(JSON.stringify(results))
	out.close()
	quit(0)
