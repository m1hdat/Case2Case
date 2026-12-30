## Poirot ở góc nhìn thứ nhất: đi, nhìn, tìm thứ trong tầm tay, và cho mượn máy quay trong các cảnh cận.
## Thiết kế: CASE-01.md mục 1 (điều khiển) và mục 9 (mốc 1).
class_name Player
extends CharacterBody3D

## Phát mỗi khi đặt một bước chân.
signal stepped

const WORLD_LAYER := 1

@export var config: ControlConfig

## Hướng đi từ cần ảo: x sang phải, y về phía sau, độ dài tối đa 1.
var move_input := Vector2.ZERO
## Khi false, Poirot đứng yên (đang xem đồ vật, đang nói chuyện).
var controls_enabled := true
## Lựa chọn của người chơi; null thì dùng mặc định.
var options: GameOptions

# Góc đích, cộng dồn không giới hạn để vuốt nhanh nhiều vòng vẫn quay đúng chiều.
var _yaw := 0.0
var _shown_yaw := 0.0
var _pitch := 0.0
var _bob_phase := 0.0
var _bob_weight := 0.0
var _is_gliding := false
var _glide: Tween

@onready var camera: Camera3D = $Camera3D
@onready var _eye_height := camera.position.y
@onready var _rest_fov := camera.fov


func _ready() -> void:
	_yaw = rotation.y
	_shown_yaw = _yaw


func _process(delta: float) -> void:
	# Góc nhìn đuổi theo ngón tay, không phụ thuộc tốc độ khung hình.
	var follow := 1.0 - exp(-(config.look_smoothing if controls_enabled else config.turn_smoothing) * delta)
	_shown_yaw = lerpf(_shown_yaw, _yaw, follow)
	rotation.y = _shown_yaw
	if _is_gliding:
		return
	camera.rotation.x = lerpf(camera.rotation.x, _pitch, follow)
	_update_head_bob(delta)


func _physics_process(delta: float) -> void:
	var direction := Vector2.ZERO
	if controls_enabled:
		var keys := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
		direction = (move_input + keys).limit_length(1.0)
	var target := basis * Vector3(direction.x, 0.0, direction.y) * config.walk_speed
	var ground := Vector2(velocity.x, velocity.z).move_toward(Vector2(target.x, target.z), config.acceleration * delta)
	velocity.x = ground.x
	velocity.z = ground.y
	if not is_on_floor():
		velocity += get_gravity() * delta
	move_and_slide()


## Quay góc nhìn theo quãng vuốt (pixel).
func look(drag: Vector2) -> void:
	if not controls_enabled:
		return
	var limit := deg_to_rad(config.max_pitch_degrees)
	var speed := deg_to_rad(config.look_degrees_per_pixel) * (options.look_speed if options else 1.0)
	_yaw -= drag.x * speed
	_pitch = clampf(_pitch - drag.y * speed, -limit, limit)


## Đặt Poirot vào một chỗ, quay mặt theo góc cho trước, không chuyển động.
func place(at: Vector3, yaw_degrees: float) -> void:
	global_position = at
	velocity = Vector3.ZERO
	_yaw = deg_to_rad(yaw_degrees)
	_shown_yaw = _yaw
	rotation.y = _yaw
	_pitch = 0.0
	camera.rotation.x = 0.0
	reset_physics_interpolation()


## Quay người từ từ để nhìn vào một điểm.
func face(point: Vector3) -> void:
	var from := global_position + Vector3.UP * _eye_height
	var to := point - from
	_yaw = _shown_yaw + angle_difference(_shown_yaw, atan2(-to.x, -to.z))
	_pitch = atan2(to.y, Vector2(to.x, to.z).length())


## Cho máy quay rời Poirot, lướt tới một góc nhìn cận cảnh.
func glide_to(eye: Vector3, target: Vector3, fov: float) -> void:
	_is_gliding = true
	var from := camera.global_transform
	camera.top_level = true
	camera.global_transform = from
	await _run_glide(from, Transform3D(Basis.IDENTITY, eye).looking_at(target), fov)


## Đưa máy quay về lại mắt Poirot.
func glide_back() -> void:
	if not _is_gliding:
		return
	var rest := Transform3D(Basis(Vector3.UP, _yaw), global_position)
	rest *= Transform3D(Basis(Vector3.RIGHT, _pitch), Vector3.UP * _eye_height)
	await _run_glide(camera.global_transform, rest, _rest_fov)
	camera.top_level = false
	camera.transform = Transform3D(Basis(Vector3.RIGHT, _pitch), Vector3.UP * _eye_height)
	_bob_weight = 0.0
	_is_gliding = false


## Thứ chạm được tại một điểm trên màn hình, hoặc null nếu quá xa hay bị che.
func find_interactable_at(screen_position: Vector2) -> Interactable:
	var from := camera.project_ray_origin(screen_position)
	var hit := _cast(from, from + camera.project_ray_normal(screen_position) * config.sight_distance)
	var item := hit.get("collider") as Interactable
	return item if item and from.distance_to(hit.position) <= item.reach else null


## True khi vòng sáng của vật nằm trong khung hình, trong tầm với và không bị che.
func can_reach(item: Interactable) -> bool:
	var from := camera.global_position
	var to := item.marker_position()
	if not item.is_visible_in_tree() or from.distance_to(to) > item.reach or not camera.is_position_in_frustum(to):
		return false
	var hit := _cast(from, to)
	return hit.is_empty() or hit.collider == item


func _run_glide(from: Transform3D, to: Transform3D, fov: float) -> void:
	if _glide:
		_glide.kill()
	var from_fov := camera.fov
	var seconds := 0.0 if options and options.reduce_motion else config.glide_seconds
	_glide = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	_glide.tween_method(func(weight: float) -> void:
		camera.global_transform = from.interpolate_with(to, weight)
		camera.fov = lerpf(from_fov, fov, weight), 0.0, 1.0, maxf(seconds, 0.01))
	await _glide.finished


func _cast(from: Vector3, to: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(from, to, WORLD_LAYER | Interactable.LAYER, [get_rid()])
	query.collide_with_areas = true
	query.hit_from_inside = true
	return get_world_3d().direct_space_state.intersect_ray(query)


func _update_head_bob(delta: float) -> void:
	var speed := Vector2(velocity.x, velocity.z).length()
	var is_walking := is_on_floor()
	var can_bob := config.head_bob_enabled and not (options and options.reduce_motion)
	_bob_weight = lerpf(_bob_weight, clampf(speed / config.walk_speed, 0.0, 1.0) if is_walking else 0.0, 1.0 - exp(-6.0 * delta))
	var phase := _bob_phase + speed * delta / config.step_length * PI
	if is_walking and floorf(phase / PI) > floorf(_bob_phase / PI):
		stepped.emit()
	_bob_phase = fmod(phase, TAU)
	var height := config.head_bob_height * _bob_weight if can_bob else 0.0
	camera.position.y = _eye_height - absf(sin(_bob_phase)) * height
	camera.position.x = cos(_bob_phase) * height * 0.5
