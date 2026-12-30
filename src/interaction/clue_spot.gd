## Một chỗ cần khám ở hiện trường. Chạm vào thì máy quay lướt lại gần và Poirot nói điều mình thấy.
## Dữ liệu từng chỗ nằm trong clues.json.
class_name ClueSpot
extends Interactable

const DEFAULT_REACH := 3.4

var clue_id := ""
var data: Dictionary = {}


## Tạo một chỗ khám từ dữ liệu.
static func create(id: String, entry: Dictionary) -> ClueSpot:
	var spot := ClueSpot.new()
	spot.name = id
	spot.clue_id = id
	spot.data = entry
	spot.display_name = entry.name
	spot.icon_name = "evidence"
	spot.reach = entry.get("reach", DEFAULT_REACH)
	spot.position = to_vector(entry.at)
	var box := BoxShape3D.new()
	box.size = to_vector(entry.size)
	var shape := CollisionShape3D.new()
	shape.shape = box
	spot.add_child(shape)
	return spot


## Đổi [x, y, z] trong JSON thành toạ độ.
static func to_vector(list: Array) -> Vector3:
	return Vector3(list[0], list[1], list[2])
