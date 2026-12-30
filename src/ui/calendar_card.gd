## Tờ lịch bóc của thẻ chương: tờ hôm trước rơi xuống, để lộ ngày của chương.
class_name CalendarCard
extends Control

@export var wait_seconds: float = 0.75
@export var fall_seconds: float = 0.85
@export var fall_shift := Vector2(-70.0, 420.0)
@export var fall_turn_degrees: float = -24.0

@onready var _day: Label = %Day
@onready var _old_day: Label = %OldDay
@onready var _leaf: Control = %Leaf


func _ready() -> void:
	UiMotion.prepare(_leaf, Vector2(0.06, 0.03))


## Hiện ngày của chương. "previous" khác "day" thì bóc tờ cũ đi; "is_still" thì khỏi bóc.
func show_day(day: int, previous: int, is_still: bool) -> void:
	_day.text = str(day)
	_old_day.text = str(previous)
	_leaf.visible = previous != day and not is_still
	if not _leaf.visible:
		return
	_leaf.modulate.a = 1.0
	_leaf.offset_transform_position = Vector2.ZERO
	_leaf.offset_transform_rotation = 0.0
	var tween := _leaf.create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_interval(wait_seconds)
	tween.tween_callback(Sounds.play.bind(&"paper"))
	tween.tween_property(_leaf, "offset_transform_rotation", deg_to_rad(fall_turn_degrees), fall_seconds)
	tween.parallel().tween_property(_leaf, "offset_transform_position", fall_shift, fall_seconds)
	tween.parallel().tween_property(_leaf, "modulate:a", 0.0, fall_seconds * 0.45).set_delay(fall_seconds * 0.55)
	tween.tween_callback(_leaf.hide)
