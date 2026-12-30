## Ánh sáng đo sẵn trong từng phòng, để người và đồ đặt thêm sáng đúng như chỗ họ đứng.
## Số liệu do src/levels/source/build_manor.py đo lúc nướng: mỗi điểm có sáu màu, theo +x, -x, +y, -y, +z, -z.
class_name RoomLight
extends RefCounted

const DATA := "res://src/levels/light_probes.json"
const FACES := 6
const NUMBERS_PER_POINT := FACES * 3
## Hai điểm lệch nhau hơn mức này theo chiều cao là ở hai tầng khác nhau.
const SAME_FLOOR := 2.4
## Làm mềm phép nội suy khi đứng sát một điểm đo (m²).
const SOFTNESS := 0.12

var _zones: Dictionary


func _init(zones: Dictionary = {}) -> void:
	_zones = zones


## Đọc số liệu của biệt thự.
static func of_manor() -> RoomLight:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	return RoomLight.new(parsed if parsed is Dictionary else {})


## Sáu màu sáng (tuyến tính) tại một điểm trong khu; khu không có số liệu thì trả về mảng rỗng.
func at(zone: StringName, point: Vector3) -> PackedVector3Array:
	if not _zones.has(String(zone)):
		return PackedVector3Array()
	var places: Array = _zones[String(zone)].at
	var lights: Array = _zones[String(zone)].light
	var sum := PackedVector3Array()
	sum.resize(FACES)
	var total := 0.0
	for i in places.size() / 3:
		var offset := Vector3(places[i * 3], places[i * 3 + 1], places[i * 3 + 2]) - point
		if absf(offset.y) > SAME_FLOOR:
			continue
		var weight := 1.0 / pow(offset.x * offset.x + offset.z * offset.z + SOFTNESS, 2.0)
		total += weight
		for face in FACES:
			var first := i * NUMBERS_PER_POINT + face * 3
			sum[face] += weight * Vector3(lights[first], lights[first + 1], lights[first + 2])
	if total <= 0.0:
		return PackedVector3Array()
	for face in FACES:
		sum[face] /= total
	return sum
