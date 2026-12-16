extends Node2D

const DIVIDER_COLOR := Color("#242124")

@export var max_hp := 4:
	set(value):
		max_hp = maxi(1, value)
		queue_redraw()
var current_hp := 4

@onready var background: Sprite2D = $Background
@onready var foreground: Sprite2D = $Foreground
@onready var full_width: float = background.scale.x

func _ready() -> void:
	foreground.scale.x = _fill_width()

func _draw() -> void:
	var bar := background.transform * background.get_rect()
	for hp in range(1, max_hp):
		var x := bar.position.x + bar.size.x * hp / max_hp
		draw_line(Vector2(x, bar.position.y), Vector2(x, bar.end.y), DIVIDER_COLOR, 1.0)

func set_hp(hp: int, maxhp: int = -1) -> void:
	if maxhp != -1 and maxhp != max_hp:
		max_hp = maxhp
	current_hp = clampi(hp, 0, max_hp)
	var tween = create_tween()
	tween.tween_property(
		foreground,
		"scale:x",
		_fill_width(),
		0.1
	).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)

func _fill_width() -> float:
	return full_width * current_hp / max_hp
