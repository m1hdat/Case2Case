## Vòng khoanh bằng bút chì đỏ quanh một tấm ảnh, hơi lệch như vẽ tay.
class_name PencilRing
extends Control

const RED := Color(0.72, 0.10, 0.06, 0.92)
const POINTS := 72

## Phần vòng đã vẽ, từ 0 tới 1.
var drawn := 1.0:
	set(value):
		drawn = value
		queue_redraw()


## Khoanh dần cho tới hết vòng.
func trace(seconds: float) -> void:
	drawn = 0.0
	create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT).tween_property(self, "drawn", 1.0, seconds)


func _draw() -> void:
	var line := PackedVector2Array()
	# Hai đầu nét chồng lên nhau một đoạn, bán kính nhích dần ra ngoài.
	for i in roundi(POINTS * 1.12 * drawn) + 1:
		var turn := i / float(POINTS)
		var angle := turn * TAU - 2.2
		var reach := 0.94 + 0.05 * turn + 0.012 * sin(angle * 3.0 + 1.0)
		line.append(size * 0.5 + Vector2(cos(angle), sin(angle)) * size * 0.5 * reach)
	if line.size() > 1:
		draw_polyline(line, RED, 4.5, true)
