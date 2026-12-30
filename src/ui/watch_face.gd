## Hai kim của chiếc đồng hồ quả quýt, chỉ đúng giờ trong truyện. Đặt ở tâm mặt số; bán kính tính theo bề ngang của ảnh đồng hồ.
class_name WatchFace
extends Control

const INK := Color(0.075, 0.085, 0.16)
const SHADOW := Color(0.0, 0.0, 0.0, 0.28)
## Bán kính mặt số so với bề ngang tấm ảnh (xem make_desk.py).
const DIAL_SHARE := 0.355

## Số phút tính từ nửa đêm.
var minutes := 0.0:
	set(value):
		minutes = value
		queue_redraw()


## Quay kim tới giờ mới, đi qua vài vòng nhỏ cho thấy là kim đang chạy.
func turn_to(target: float, seconds: float) -> void:
	minutes = target - 42.0
	var tween := create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(self, "minutes", target, seconds)


func _draw() -> void:
	# Ảnh giữ tỉ lệ trong khung nên phải đo theo cạnh nào đang chạm khung trước.
	var frame := get_parent_control().size
	var width := minf(frame.x, frame.y * 0.76)
	var reach := width * DIAL_SHARE
	var hour := minutes / 720.0 * TAU
	var minute := minutes / 60.0 * TAU
	for pass_index in 2:
		var shift := Vector2(2.5, 3.5) if pass_index == 0 else Vector2.ZERO
		var color := SHADOW if pass_index == 0 else INK
		_hand(shift, hour, reach * 0.50, reach * 0.055, color)
		_hand(shift, minute, reach * 0.78, reach * 0.040, color)
		draw_circle(shift, reach * 0.052, color, true, -1.0, true)
	draw_circle(Vector2.ZERO, reach * 0.022, Color(0.80, 0.62, 0.30), true, -1.0, true)


# Kim kiểu lá: thon ở gốc, phình gần đầu rồi nhọn lại.
func _hand(at: Vector2, angle: float, length: float, width: float, color: Color) -> void:
	var shape := PackedVector2Array()
	for point: Vector2 in [Vector2(-0.35, 0.16), Vector2(-0.30, -0.45), Vector2(-1.0, -0.70), Vector2(0.0, -1.0), Vector2(1.0, -0.70), Vector2(0.30, -0.45), Vector2(0.35, 0.16)]:
		shape.append(at + Vector2(point.x * width, point.y * length).rotated(angle))
	draw_colored_polygon(shape, color)
	shape.append(shape[0])
	draw_polyline(shape, color, 1.2, true)
