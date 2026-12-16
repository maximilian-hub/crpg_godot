extends SceneTree
## Export the existing four-piece soak board without starting its AI games.
class Fixture extends "res://tests/headless/dupre_endgame_soak.gd":
	func _ready() -> void: pass

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var source := Fixture.new()
	root.add_child(source)
	var model := source._fixture(&"pawn_race")
	var p := model.capture_position()
	# Synthetic fixture, no historical random streams. Pin each independently.
	for stream in p.random_states: p.random_states[stream] = 90210
	print("RACE ", JSON.stringify(ChessPositionCodec.to_dictionary(p)))
	source.queue_free()
	quit()
