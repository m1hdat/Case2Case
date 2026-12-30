## Bản đồ những chỗ Poirot đứng được, dò bằng chính va chạm của ngôi nhà: loang dần từ cửa trước, từng ô một.
## Cửa coi như mở; muốn biết khoá cửa nào thì mất lối nào, đưa tên cửa vào reached().
class_name WalkableMap
extends RefCounted

const CELL := 0.25
## Hai ô kề chênh nhau hơn mức này là bậc, không bước lên được.
const MAX_CLIMB := 0.27
## Bóng người nhỏ hơn thân Poirot một chút, vì tâm ô không trùng với đường đi thật.
const RADIUS := 0.27
const BODY_BOTTOM := 0.12
const BODY_TOP := 1.70
## Ô nằm trong lòng cửa: nửa bề rộng và nửa bề dày.
const DOORWAY := Vector2(1.0, 0.45)

## Ô -> chỗ đặt bàn chân.
var cells: Dictionary[Vector3i, Vector3] = {}

var _start: Vector3i
var _doorways: Dictionary[Vector3i, StringName] = {}
var _space: PhysicsDirectSpaceState3D
var _body := PhysicsShapeQueryParameters3D.new()


## Dò cả ngôi nhà từ một điểm trên sàn. Ngôi nhà phải ở trong cây cảnh và đã qua một nhịp vật lý.
func _init(house: Mansion, start: Vector3) -> void:
	_space = house.get_world_3d().direct_space_state
	var capsule := CapsuleShape3D.new()
	capsule.radius = RADIUS
	capsule.height = BODY_TOP - BODY_BOTTOM
	_body.shape = capsule
	_body.collision_mask = Player.WORLD_LAYER
	for door in house.doors():
		for leaf in door.find_children("*", "AnimatableBody3D", false, false):
			_body.exclude += [(leaf as AnimatableBody3D).get_rid()]
	_start = _key(start)
	cells[_start] = start
	var frontier: Array[Vector3i] = [_start]
	while not frontier.is_empty():
		var from: Vector3i = frontier.pop_back()
		for side: Vector3 in [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
			var feet := _step(cells[from] + side * CELL)
			if not feet.is_finite():
				continue
			var key := _key(feet)
			if not cells.has(key):
				cells[key] = feet
				frontier.append(key)
	for door in house.doors():
		for key in cells:
			var local := door.to_local(cells[key])
			if absf(local.x) < DOORWAY.x and absf(local.z) < DOORWAY.y and absf(local.y) < 1.0:
				_doorways[key] = door.name


## Các chỗ đứng tới được khi những cửa này khoá.
func reached(locked: Array[StringName] = []) -> Array[Vector3]:
	var seen: Dictionary[Vector3i, bool] = {_start: true}
	var frontier: Array[Vector3i] = [_start]
	var places: Array[Vector3] = []
	while not frontier.is_empty():
		var from: Vector3i = frontier.pop_back()
		places.append(cells[from])
		for x in [-1, 1]:
			_visit(from, Vector3i(x, 0, 0), locked, seen, frontier)
			_visit(from, Vector3i(0, 0, x), locked, seen, frontier)
	return places


func _visit(from: Vector3i, side: Vector3i, locked: Array[StringName], seen: Dictionary[Vector3i, bool], frontier: Array[Vector3i]) -> void:
	# Trên cầu thang, ô bên cạnh có thể thuộc nấc cao độ kề trên hoặc kề dưới.
	for rise in [0, 1, -1]:
		var key := from + side + Vector3i(0, rise, 0)
		if cells.has(key) and absf(cells[key].y - cells[from].y) <= MAX_CLIMB:
			if not seen.has(key) and not locked.has(_doorways.get(key, &"")):
				seen[key] = true
				frontier.append(key)
			return


# Chỗ đặt chân tại một điểm, hoặc vô cực khi vướng, hụt hay quá dốc.
func _step(point: Vector3) -> Vector3:
	var ray := PhysicsRayQueryParameters3D.create(point + Vector3.UP * 0.6, point + Vector3.DOWN * 0.5, Player.WORLD_LAYER, _body.exclude)
	var ground := _space.intersect_ray(ray)
	if ground.is_empty() or absf(ground.position.y - point.y) > MAX_CLIMB:
		return Vector3.INF
	_body.transform = Transform3D(Basis.IDENTITY, ground.position + Vector3.UP * (BODY_BOTTOM + BODY_TOP) / 2.0)
	return ground.position if _space.intersect_shape(_body, 1).is_empty() else Vector3.INF


func _key(feet: Vector3) -> Vector3i:
	return Vector3i(roundi(feet.x / CELL), roundi(feet.y / 1.5), roundi(feet.z / CELL))
