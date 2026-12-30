## Hình 3D của một người: đứng thở, chớp mắt, quay đầu nhìn theo Poirot. Sáng theo ánh đèn đo sẵn của căn phòng.
## Mô hình do src/characters/source/make_figures.py dựng: <mã>.glb (lưới), <mã>.webp (màu), <mã>.json (các điểm xoay).
class_name Figure
extends Node3D

const FOLDER := "res://src/characters/figures/"
const BODY_SHADER := preload("res://src/people/figure_body.gdshader")
const HAIR_SHADER := preload("res://src/people/figure_hair.gdshader")
const SHADOW_SHADER := preload("res://src/people/contact_shadow.gdshader")

const SHADOW_SIZE := 1.2
## Bóng nằm trên thảm một chút để không bị thảm che.
const SHADOW_HEIGHT := 0.022

## Người khác chú ý tới Poirot trong khoảng này (m).
const NOTICE_DISTANCE := 5.5
const MAX_YAW := deg_to_rad(58.0)
const MAX_PITCH := deg_to_rad(20.0)
## Đứng lệch ra sau lưng quá góc này thì thôi không ngoái theo.
const GIVE_UP_YAW := deg_to_rad(115.0)
const MAX_GAZE := Vector2(deg_to_rad(24.0), deg_to_rad(12.0))
const HEAD_SPEED := 2.6
const EYE_SPEED := 14.0
const BREATH_SECONDS := 4.2
const BLINK_SECONDS := 0.17

## Người mà hình này nhìn theo.
var watched: Node3D
## Lựa chọn của người chơi; null thì dùng mặc định.
var options: GameOptions

var _materials: Array[ShaderMaterial] = []
var _meshes: Array[MeshInstance3D] = []
var _face := Vector3(0.0, 1.6, 0.1)
var _neck := Vector3(0.0, 1.45, 0.0)
var _random := RandomNumberGenerator.new()
var _time := 0.0
var _head := Vector2.ZERO
var _gaze := Vector2.ZERO
var _glance := Vector2.ZERO
var _next_glance := 0.0
var _next_blink := 0.0
var _blink_time := -1.0


## True khi người này đã có mô hình 3D.
static func exists(id: String) -> bool:
	return ResourceLoader.exists(FOLDER + id + ".glb")


## Dựng hình của một người.
static func create(id: String) -> Figure:
	var figure := Figure.new()
	figure._build(id)
	return figure


## Điểm giữa khuôn mặt.
func face_position() -> Vector3:
	return to_global(_neck + Basis(Vector3.UP, _head.x) * (_face - _neck))


## Đặt hình vào một phòng: chỉ đèn của phòng ấy rọi tới, và sáng theo sáu màu đo tại chỗ đứng.
func settle(layer: int, light: PackedVector3Array) -> void:
	for mesh in _meshes:
		mesh.layers = layer
	if light.is_empty():
		return
	# Số đo theo trục của nhà, mà bộ đổ bóng cũng tính theo trục của nhà nên không cần xoay.
	for material in _materials:
		material.set_shader_parameter("room_light", light)


## Quay ngay đầu và mắt về phía người đang nhìn theo, không đợi xoay dần. Dùng khi cảnh vừa mở ra.
func face_target_now() -> void:
	_next_glance = _random.randf_range(0.8, 3.4)
	_glance = Vector2.ZERO
	_look(10.0)
	_look(0.0)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	var is_calm := options != null and options.reduce_motion
	_look(delta)
	_update_blink(delta)
	var breath := 0.0 if is_calm else sin(_time * TAU / BREATH_SECONDS)
	var sway := Vector2.ZERO if is_calm else 0.004 * Vector2(sin(_time * 0.53) + 0.5 * sin(_time * 1.13), sin(_time * 0.41 + 1.0))
	for material in _materials:
		material.set_shader_parameter("breath", breath)
		material.set_shader_parameter("sway", sway)


func _look(delta: float) -> void:
	_next_glance -= delta
	if _next_glance <= 0.0:
		_next_glance = _random.randf_range(0.8, 3.4)
		_glance = Vector2(_random.randfn(0.0, 0.035), _random.randfn(0.0, 0.02))
	var target := Vector2.ZERO
	var is_noticed := false
	if watched:
		var eyes := watched.global_position
		if watched is Player:
			eyes = (watched as Player).camera.global_position
		var toward := to_local(eyes) - _face
		var yaw := atan2(toward.x, toward.z)
		var pitch := -atan2(toward.y, Vector2(toward.x, toward.z).length())
		is_noticed = toward.length() < NOTICE_DISTANCE and absf(yaw) < GIVE_UP_YAW
		if is_noticed:
			target = Vector2(yaw, pitch)
	# Mắt tới trước, đầu theo sau và chỉ quay phần còn lại.
	var head_target := Vector2(clampf(target.x * 0.86, -MAX_YAW, MAX_YAW), clampf(target.y * 0.7, -MAX_PITCH, MAX_PITCH))
	_head = _head.lerp(head_target, 1.0 - exp(-HEAD_SPEED * delta))
	var gaze_target := (target - _head + _glance).clamp(-MAX_GAZE, MAX_GAZE)
	_gaze = _gaze.lerp(gaze_target, 1.0 - exp(-EYE_SPEED * delta))
	for material in _materials:
		material.set_shader_parameter("head_turn", Vector3(_head.x, _head.y, _head.x * -0.08))
		material.set_shader_parameter("gaze", _gaze)


func _update_blink(delta: float) -> void:
	if _blink_time < 0.0:
		_next_blink -= delta
		if _next_blink > 0.0:
			return
		_next_blink = _random.randf_range(2.2, 6.0)
		_blink_time = 0.0
	_blink_time += delta
	var phase := _blink_time / BLINK_SECONDS
	# Khép nhanh, mở chậm hơn.
	var closed := smoothstep(0.0, 0.35, phase) * (1.0 - smoothstep(0.45, 1.0, phase))
	if phase >= 1.0:
		_blink_time = -1.0
		closed = 0.0
	for material in _materials:
		material.set_shader_parameter("blink", closed)


func _build(id: String) -> void:
	_random.seed = hash(id)
	_time = _random.randf_range(0.0, 60.0)
	_next_blink = _random.randf_range(0.5, 5.0)
	var points: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + id + ".json"))
	_neck = _to_vector(points.neck)
	_face = _to_vector(points.face)
	var model := (load(FOLDER + id + ".glb") as PackedScene).instantiate()
	add_child(model)
	var picture: Texture2D = load(FOLDER + id + ".webp")
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		_meshes.append(mesh)
		for i in mesh.mesh.get_surface_count():
			var material := ShaderMaterial.new()
			material.shader = HAIR_SHADER if mesh.mesh.surface_get_material(i).resource_name == "hair" else BODY_SHADER
			material.set_shader_parameter("skin_tex", picture)
			material.set_shader_parameter("neck", _neck)
			material.set_shader_parameter("eye_left", _to_vector(points.eyes[0]))
			material.set_shader_parameter("eye_right", _to_vector(points.eyes[1]))
			mesh.set_surface_override_material(i, material)
			_materials.append(material)
	_add_shadow(_to_vector(points.feet[0]), _to_vector(points.feet[1]))


func _add_shadow(left: Vector3, right: Vector3) -> void:
	var material := ShaderMaterial.new()
	material.shader = SHADOW_SHADER
	material.set_shader_parameter("foot_left", Vector2(left.x, left.z))
	material.set_shader_parameter("foot_right", Vector2(right.x, right.z))
	material.set_shader_parameter("half_size", SHADOW_SIZE * 0.5)
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * SHADOW_SIZE
	plane.material = material
	var shadow := MeshInstance3D.new()
	shadow.name = "ContactShadow"
	shadow.mesh = plane
	shadow.position.y = SHADOW_HEIGHT
	add_child(shadow)
	_meshes.append(shadow)


static func _to_vector(numbers: Array) -> Vector3:
	return Vector3(numbers[0], numbers[1], numbers[2])
