## Vài chuyển động dùng chung, để mọi màn hình vào ra cùng một nhịp.
class_name UiMotion
extends RefCounted

## Người chơi chọn giảm chuyển động: mọi màn chỉ mờ tỏ tại chỗ, không trượt, không rung, không nhấp nhô.
static var is_calm := false


## Cho phép dịch, phóng, xoay một control mà không phá bố cục của khung chứa.
static func prepare(control: Control, pivot: Vector2 = Vector2(0.5, 0.5)) -> void:
	control.offset_transform_enabled = true
	control.offset_transform_pivot_ratio = pivot


## Hiện dần và trượt về chỗ từ một độ lệch.
static func enter(control: Control, from: Vector2, seconds: float = 0.32, delay: float = 0.0) -> Tween:
	prepare(control)
	control.modulate.a = 0.0
	control.offset_transform_position = Vector2.ZERO if is_calm else from
	control.show()
	var tween := control.create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(control, "modulate:a", 1.0, seconds).set_delay(delay)
	tween.tween_property(control, "offset_transform_position", Vector2.ZERO, seconds).set_delay(delay)
	return tween


## Mờ dần rồi ẩn.
static func leave(control: Control, seconds: float = 0.22) -> Tween:
	var tween := control.create_tween().set_trans(Tween.TRANS_SINE)
	tween.tween_property(control, "modulate:a", 0.0, seconds)
	tween.tween_callback(control.hide)
	return tween


## Rung ngang vài cái, như lắc đầu.
static func shake(control: Control) -> void:
	if is_calm:
		return
	prepare(control)
	var tween := control.create_tween()
	for shift: float in [-12.0, 10.0, -7.0, 4.0, 0.0]:
		tween.tween_property(control, "offset_transform_position:x", shift, 0.055)
