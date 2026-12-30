## Thứ có thể chạm vào trong nhà: người, chỗ cần khám, đồ vật cầm được.
class_name Interactable
extends Area3D

const GROUP := &"interactable"
const LAYER := 2

## Tên hiện cho người chơi.
@export var display_name: String = ""
## Đứng cách bao xa thì chạm tới (m).
@export var reach: float = 2.0
## Biểu tượng trên màn hình, tên tệp trong src/ui/icons.
@export var icon_name: String = "hand"
## Chỗ đặt vòng sáng, tính từ gốc của vật.
@export var marker_offset := Vector3.ZERO

## Khu chứa vật; khu bị ẩn thì vật cũng không chạm được.
var zone := &""


func _init() -> void:
	collision_layer = LAYER
	collision_mask = 0
	monitoring = false
	add_to_group(GROUP)


## Điểm trong nhà mà vòng sáng chỉ vào.
func marker_position() -> Vector3:
	return to_global(marker_offset)


## Bật hoặc tắt hẳn: tắt thì vừa ẩn vừa không chạm được.
func set_available(available: bool) -> void:
	visible = available
	collision_layer = LAYER if available else 0
