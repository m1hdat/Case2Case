## Đồ vật có thể chạm để cầm lên xem. Vùng chạm rộng hơn vật thật để dễ bấm.
class_name Inspectable
extends Interactable

## Mã của vật trong items.json.
@export var item_id: String = ""


## Ẩn vật khỏi thế giới khi đang cầm, hiện lại đúng chỗ khi đặt xuống.
func set_held(held: bool) -> void:
	set_available(not held)
