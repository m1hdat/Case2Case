## Gorston Hall và vườn: chia thành từng khu và chỉ vẽ khu Poirot có thể nhìn thấy.
## Sơ đồ phòng: CASE-01.md mục 2.
class_name Mansion
extends Node3D

## Phát khi một khu bắt đầu hoặc thôi được vẽ.
signal zone_shown(zone: StringName, shown: bool)

## Các hộp bao -> tên khu. Khu hình chữ L gồm nhiều hộp.
@export var zone_boxes: Dictionary[AABB, StringName] = {}
## Khu -> số thứ tự lớp hiển thị (0 đến 19). Hai khu không bao giờ cùng được vẽ ở gần nhau thì dùng chung một lớp.
@export var zone_layers: Dictionary[StringName, int] = {}
## Các cặp khu thông nhau bằng lối đi luôn mở.
@export var open_links: Array[PackedStringArray] = []
## Khu -> các khu thông với nó nhưng đứng trong đó không bao giờ thấy, nên khỏi vẽ.
@export var blind_views: Dictionary[StringName, PackedStringArray] = {}
## Khu chỉ để nhìn, không đi vào được (mặt sau nhà, sân trước, núi và trời).
@export var view_only_zones: PackedStringArray = []
## Khu -> các khu thấy qua cửa sổ của nó.
@export var window_views: Dictionary[StringName, PackedStringArray] = {}
## Khu -> các khu chỉ thấy khi đang đứng ngay trong khu đó (từ vườn nhìn lại nhà).
@export var standing_views: Dictionary[StringName, PackedStringArray] = {}
## Nhóm đồ vật chỉ có mặt ở một số chương -> khu chứa nó. Xem set_props.
@export var prop_zones: Dictionary[StringName, StringName] = {}
## Mặt sàn của mỗi khu (wood, stone, grass...), để chọn tiếng bước chân.
@export var zone_floors: Dictionary[StringName, StringName] = {}
## Chỗ mặt sàn khác với phần còn lại của khu: tấm thảm, cầu thang, lối sỏi. Hộp đứng trước được xét trước.
@export var floor_patches: Dictionary[AABB, StringName] = {}
## Số lần nhìn xuyên qua cửa đang mở từ khu đang đứng.
@export var sight_depth: int = 2
## Độ cao (tính từ bàn chân) dùng để biết đang ở khu nào.
@export var probe_height: float = 0.8

## Người mà ngôi nhà dõi theo để mở cửa và ẩn hiện các khu.
var observer: Node3D

var _current: StringName
var _doors: Array[SwingDoor] = []
var _shown: Dictionary[StringName, bool] = {}
var _zones: Array[StringName] = []
var _props: Dictionary[StringName, bool] = {}

@onready var _models: Array[Node3D] = [$Manor, $Grounds]
@onready var _effects: Node3D = $Effects


func _ready() -> void:
	_zones.assign(zones() + Array(view_only_zones))
	for node in $Doors.get_children():
		var door := node as SwingDoor
		_doors.append(door)
		for leaf in door.get_children():
			var mesh := _find_model("door_%s_%s" % [door.name, leaf.name])
			if mesh:
				mesh.reparent(leaf)
				_set_layers(mesh, _layer_of(door.zone_a) | _layer_of(door.zone_b))
	for zone in _zones:
		_set_layers(_find_model(zone), _layer_of(zone))
		var effects := _effects.get_node_or_null(NodePath(zone))
		if effects:
			# Đèn động không xuyên tường sang phòng bên.
			for light: Light3D in effects.find_children("*", "Light3D", true, false):
				light.light_cull_mask = _layer_of(zone)
		_show_zone(zone, false)
	for prop in prop_zones:
		_set_layers(_find_model(prop), _layer_of(prop_zones[prop]))
	set_props(PackedStringArray())


func _physics_process(delta: float) -> void:
	if observer == null:
		return
	var feet := observer.global_position
	for door in _doors:
		door.update_for(feet, delta)
	_current = zone_at(feet)
	var visible_zones := visible_from(_current)
	for zone in _zones:
		if _shown[zone] != visible_zones.has(zone):
			_show_zone(zone, visible_zones.has(zone))


## Khu Poirot đang đứng.
func current_zone() -> StringName:
	return _current


## Tên mọi khu đi vào được.
func zones() -> Array[StringName]:
	var names: Array[StringName] = []
	for box in zone_boxes:
		if not names.has(zone_boxes[box]):
			names.append(zone_boxes[box])
	return names


## Hộp bao trọn một khu.
func bounds_of(zone: StringName) -> AABB:
	var whole := AABB()
	for box in zone_boxes:
		if zone_boxes[box] == zone:
			whole = whole.merge(box) if whole.has_volume() else box
	return whole


## Mọi cánh cửa trong nhà.
func doors() -> Array[SwingDoor]:
	return _doors


## Hình của một cánh cửa, nằm trong bản lề của nó; null nếu không có cửa tên này.
func leaf_of(door_name: StringName) -> Node3D:
	for door in _doors:
		if door.name == door_name:
			for node in door.find_children("door_*", "Node3D", true, false):
				return node
	return null


## True khi khu này đang được vẽ.
func is_shown(zone: StringName) -> bool:
	return _shown.get(zone, false)


## Lớp hiển thị của một khu, để đèn trong khu chỉ rọi đồ của khu.
func layer_of(zone: StringName) -> int:
	return _layer_of(zone)


## Chọn các nhóm đồ vật có mặt trong chương này; nhóm không có tên thì biến mất.
func set_props(names: PackedStringArray) -> void:
	for prop in prop_zones:
		_props[prop] = names.has(prop)
		_show_prop(prop)


## Khu chứa một điểm ở mặt sàn; giữa hai khu (trong khung cửa) thì giữ khu gần nhất.
func zone_at(feet: Vector3) -> StringName:
	var point := feet + Vector3.UP * probe_height
	var best := _current
	var best_distance := INF
	for box in zone_boxes:
		var distance := point.distance_to(point.clamp(box.position, box.end))
		if distance < best_distance:
			best_distance = distance
			best = zone_boxes[box]
	return best


## Khu chứa một điểm bất kỳ trong nhà, ví dụ chỗ đặt máy quay khi khám.
func zone_of_point(point: Vector3) -> StringName:
	return zone_at(point - Vector3.UP * probe_height)


## Loại mặt sàn dưới bàn chân.
func floor_at(feet: Vector3) -> StringName:
	for patch in floor_patches:
		if patch.has_point(feet):
			return floor_patches[patch]
	return zone_floors.get(zone_at(feet), &"wood")


## Các khu nhìn thấy được từ một khu, tính cả qua cửa đang mở và cửa sổ.
func visible_from(zone: StringName) -> Dictionary[StringName, bool]:
	var found: Dictionary[StringName, bool] = {zone: true}
	var blind := blind_views.get(zone, PackedStringArray()) as PackedStringArray
	var frontier: Array[StringName] = [zone]
	for step in sight_depth:
		var next: Array[StringName] = []
		for from in frontier:
			for to in _neighbours(from):
				if not found.has(to) and not blind.has(to):
					found[to] = true
					next.append(to)
		frontier = next
	for from: StringName in found.keys():
		for to in window_views.get(from, PackedStringArray()):
			found[StringName(to)] = true
	for to in standing_views.get(zone, PackedStringArray()):
		found[StringName(to)] = true
	return found


func _neighbours(zone: StringName) -> Array[StringName]:
	var result: Array[StringName] = []
	for link in open_links:
		if link[0] == zone:
			result.append(StringName(link[1]))
		elif link[1] == zone:
			result.append(StringName(link[0]))
	for door in _doors:
		if door.is_closed():
			continue
		if door.zone_a == zone:
			result.append(door.zone_b)
		elif door.zone_b == zone:
			result.append(door.zone_a)
	return result


func _show_zone(zone: StringName, shown: bool) -> void:
	_shown[zone] = shown
	_find_model(zone).visible = shown
	var effects := _effects.get_node_or_null(NodePath(zone)) as Node3D
	if effects:
		effects.visible = shown
	for prop in prop_zones:
		if prop_zones[prop] == zone:
			_show_prop(prop)
	zone_shown.emit(zone, shown)


func _show_prop(prop: StringName) -> void:
	var zone := prop_zones[prop]
	var is_there: bool = _props.get(prop, false) and is_shown(zone)
	_find_model(prop).visible = is_there
	# Món đồ có thể có đèn riêng, đặt cùng tên trong Effects/<khu>.
	var light := _effects.get_node_or_null("%s/%s" % [zone, prop]) as Node3D
	if light:
		light.visible = is_there


func _layer_of(zone: StringName) -> int:
	return 1 << zone_layers.get(zone, 0)


func _find_model(node_name: String) -> Node3D:
	for model in _models:
		var found := model.get_node_or_null(NodePath(node_name)) as Node3D
		if found:
			return found
	return null


func _set_layers(node: Node, mask: int) -> void:
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.layers = mask
