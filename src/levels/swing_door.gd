## Cửa tự mở khi Poirot tới gần và khép lại sau lưng. Cửa khép thì phòng bên kia được ẩn đi cho nhẹ máy.
class_name SwingDoor
extends Node3D

## Phát một lần mỗi khi Poirot tới gần một cánh cửa đang khoá.
signal refused(door: SwingDoor)

## Khu ở phía +z của cửa.
@export var zone_a: StringName
## Khu ở phía -z của cửa.
@export var zone_b: StringName
@export var open_distance: float = 1.9
@export var close_distance: float = 2.7
@export var open_degrees: float = 98.0
@export var open_seconds: float = 0.85
@export var close_seconds: float = 1.3
## Khoảng cách tối thiểu giữa Poirot và cánh cửa đang mở để bật lại va chạm.
@export var leaf_clearance: float = 0.55

## Cửa khoá thì không tự mở. Chương sau có thể mở khoá.
var locked := false

var _amount := 0.0
var _has_refused := false
var _swing := 1.0
var _wants_open := false
var _leaves: Array[AnimatableBody3D] = []
var _rest: Array[Basis] = []

# Tấm chắn mỏng trong lòng cửa: khi cửa khép thì phòng bên kia bị ẩn, nên phải bịt các khe quanh cánh.
@onready var _seal: Node3D = $Seal


func _ready() -> void:
	for child in get_children():
		if child is AnimatableBody3D:
			_leaves.append(child)
			_rest.append(child.basis)


## True khi cửa khép kín, không nhìn lọt qua được.
func is_closed() -> bool:
	return _amount <= 0.0


## Cập nhật theo vị trí người chơi (toạ độ thế giới, ở bàn chân).
func update_for(feet: Vector3, delta: float) -> void:
	var local := to_local(feet)
	var distance := Vector2(local.x, local.z).length() if absf(local.y) < 1.5 else INF
	if locked:
		if distance < open_distance and not _has_refused:
			_has_refused = true
			Sounds.play_in_house(&"door_locked")
			refused.emit(self)
		elif distance > close_distance:
			_has_refused = false
		distance = INF
	if not _wants_open and distance < open_distance:
		_wants_open = true
		if is_closed():
			Sounds.play_in_house(&"door_open", 0.0, randf_range(0.94, 1.05))
			# Cánh cửa luôn mở ra xa người đang bước tới.
			_swing = 1.0 if local.z > 0.0 else -1.0
	elif _wants_open and distance > close_distance:
		_wants_open = false
	var target := 1.0 if _wants_open else 0.0
	if is_equal_approx(_amount, target):
		_set_solid(is_closed() or _is_clear(feet))
		return
	_amount = move_toward(_amount, target, delta / (open_seconds if _wants_open else close_seconds))
	if is_closed():
		Sounds.play_in_house(&"door_close", 0.0, randf_range(0.94, 1.05))
	_set_solid(is_closed())
	_seal.visible = is_closed()
	var eased := smoothstep(0.0, 1.0, _amount)
	for i in _leaves.size():
		var side: float = _leaves[i].get_meta(&"side")
		_leaves[i].basis = Basis(Vector3.UP, deg_to_rad(open_degrees) * eased * _swing * -side) * _rest[i]


func _set_solid(solid: bool) -> void:
	for leaf in _leaves:
		leaf.collision_layer = 1 if solid else 0


func _is_clear(feet: Vector3) -> bool:
	for leaf in _leaves:
		var local := leaf.to_local(feet)
		var width: float = leaf.get_meta(&"width")
		if Vector2(local.x - clampf(local.x, 0.0, width), local.z).length() < leaf_clearance:
			return false
	return true
