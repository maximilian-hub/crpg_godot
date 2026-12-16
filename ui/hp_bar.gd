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
	set_notify_transform(true)

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED:
		queue_redraw()

func _draw() -> void:
	var bar := background.transform * background.get_rect()
	var pixels_per_unit := get_global_transform_with_canvas().x.length()
	if is_zero_approx(pixels_per_unit):
		return
	var tick_size := Vector2(2.0 / pixels_per_unit, bar.size.y * 0.5)
	for hp in range(1, max_hp):
		var x := bar.position.x + bar.size.x * hp / max_hp
		draw_rect(Rect2(Vector2(x - tick_size.x * 0.5, bar.position.y), tick_size), DIVIDER_COLOR)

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
