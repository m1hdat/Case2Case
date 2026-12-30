## Ba bộ ria là ba điểm uy tín của Poirot. Mất điểm thì một bộ ria mờ đi.
class_name CredibilityRow
extends HBoxContainer

@export var kept_color := Color(0.93, 0.76, 0.45)
@export var lost_color := Color(0.42, 0.34, 0.28, 0.55)


## Hiện số điểm còn lại. "is_loss" để rung lên khi vừa mất một điểm.
func set_points(left: int, is_loss: bool = false) -> void:
	for i in 3:
		var icon := get_node("Point%d" % (i + 1)) as TextureRect
		icon.self_modulate = kept_color if i < left else lost_color
	if not is_loss:
		return
	Sounds.play(&"wrong")
	UiMotion.shake(self)
