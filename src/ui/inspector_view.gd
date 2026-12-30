## Màn hình xem đồ vật: vuốt để xoay (có đà), bấm nút hoặc Esc để đặt lại.
## Vật có chi tiết giấu thì phải xoay cho chi tiết ấy quay về phía mình mới thấy.
class_name InspectorView
extends Control

signal closed
## Phát một lần khi người chơi xoay tới chi tiết giấu trên vật.
signal detail_found(item_id: String)

const NO_FINGER := -1
const RESTING_SIZE := Vector2i(2, 2)
const MODELS := "res://src/interaction/items/%s.glb"

@export var config: ControlConfig
## Góc đặt vật lúc mới cầm lên (độ), khi dữ liệu của vật không nói gì.
@export var start_rotation_degrees := Vector3(12.0, -28.0, 14.0)
## Chi tiết phải hướng về người xem trong bao lâu thì tính là đã thấy (giây).
@export var notice_seconds: float = 0.3
## Máy quay tiến lại gần tới khoảng này khi thấy chi tiết.
@export var close_distance: float = 1.25

var _item_id := ""
var _item: Dictionary = {}
var _finger := NO_FINGER
# Tốc độ xoay (rad/s) quanh trục đứng (x) và trục ngang (y) của màn hình.
var _spin := Vector2.ZERO
var _pending_drag := Vector2.ZERO
var _tween: Tween
var _is_closing := false
var _is_detail_known := false
var _noticing := 0.0
# 0 là nhìn cả vật, 1 là nhìn sát chi tiết.
var _focus := 0.0

@onready var _pivot: Node3D = %Pivot
@onready var _camera: Camera3D = %Camera
@onready var _title: Label = %Title
@onready var _hint: Label = %Hint
@onready var _note: Label = %Note
@onready var _put_back_button: Button = %PutBackButton
@onready var _frame: SubViewportContainer = %ModelView
@onready var _far_distance := _camera.position.z


func _ready() -> void:
	_put_back_button.pressed.connect(close)
	_put_back_button.gui_input.connect(_on_button_input)
	gui_input.connect(_on_gui_input)
	_give_back_memory()
	hide()
	set_process(false)
	set_process_unhandled_input(false)


## Cầm một vật lên. "item" là mục của vật trong items.json; "is_detail_known" khi đã tìm ra chi tiết từ trước.
func open(item_id: String, item: Dictionary, title: String, is_detail_known: bool = false) -> void:
	_clear_model()
	_item_id = item_id
	_item = item
	_is_detail_known = is_detail_known
	var model := (load(MODELS % item.model) as PackedScene).instantiate() as Node3D
	model.scale = Vector3.ONE * float(item.get("scale", 1.0))
	_pivot.add_child(model)
	_title.text = title
	_hint.text = tr(item.get("hint", "Vuốt để xoay"))
	_note.text = tr(item.detail.text) if is_detail_known and item.has("detail") else ""
	_finger = NO_FINGER
	_spin = Vector2.ZERO
	_pending_drag = Vector2.ZERO
	_noticing = 0.0
	_focus = 0.0
	_is_closing = false
	modulate.a = 0.0
	var start := start_rotation_degrees
	if item.has("rotation"):
		start = ClueSpot.to_vector(item.rotation)
	_pivot.position = Vector3(0.0, -0.35, -0.8)
	_pivot.rotation_degrees = start + Vector3(20.0, -70.0, 0.0)
	Sounds.play(&"pick_up")
	_frame.stretch = true
	show()
	set_process(true)
	set_process_unhandled_input(true)
	_start_tween(Tween.EASE_OUT)
	_tween.tween_property(self, "modulate:a", 1.0, config.inspect_transition_seconds)
	_tween.tween_property(_pivot, "position", Vector3.ZERO, config.inspect_transition_seconds * 1.6)
	_tween.tween_property(_pivot, "rotation_degrees", start, config.inspect_transition_seconds * 1.8)


## Đóng màn hình, rồi báo để vật được đặt lại chỗ cũ.
func close() -> void:
	if not visible or _is_closing:
		return
	_is_closing = true
	set_process_unhandled_input(false)
	Sounds.play(&"put_back")
	_start_tween(Tween.EASE_IN)
	_tween.tween_property(self, "modulate:a", 0.0, config.inspect_transition_seconds * 0.7)
	_tween.tween_property(_pivot, "position", Vector3(0.0, -0.3, -0.6), config.inspect_transition_seconds * 0.7)
	_tween.chain().tween_callback(_finish_closing)


func _process(delta: float) -> void:
	if _finger != NO_FINGER:
		var drag_speed := _pending_drag * deg_to_rad(config.inspect_degrees_per_pixel) / maxf(delta, 0.001)
		_spin = _spin.lerp(drag_speed, 1.0 - exp(-22.0 * delta))
		_pending_drag = Vector2.ZERO
	else:
		_spin *= exp(-config.inspect_friction * delta)
	if _spin.length_squared() > 0.0001:
		# Xoay theo trục màn hình để vật luôn đi theo ngón tay.
		var turn := Basis(Vector3.UP, _spin.x * delta) * Basis(Vector3.RIGHT, _spin.y * delta)
		_pivot.basis = (turn * _pivot.basis).orthonormalized()
	if _item.has("detail") and not _is_closing and not (_tween and _tween.is_running()):
		_look_for_detail(delta)


func _look_for_detail(delta: float) -> void:
	var detail: Dictionary = _item.detail
	var is_facing := (_pivot.basis * ClueSpot.to_vector(detail.toward).normalized()).z > float(detail.get("dot", 0.6))
	_noticing = _noticing + delta if is_facing else 0.0
	if not _is_detail_known and _noticing >= notice_seconds:
		_is_detail_known = true
		_note.text = tr(detail.text)
		UiMotion.enter(_note, Vector2(0.0, 16.0), 0.4)
		Sounds.play(&"discover")
		detail_found.emit(_item_id)
	# Tiến lại gần khi chi tiết quay về phía mình, lùi ra khi xoay đi.
	_focus = lerpf(_focus, 1.0 if is_facing and _is_detail_known else 0.0, 1.0 - exp(-4.0 * delta))
	_pivot.position = -(_pivot.basis * ClueSpot.to_vector(detail.at)) * _focus
	_camera.position.z = lerpf(_far_distance, close_distance, _focus)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()


func _on_gui_input(event: InputEvent) -> void:
	if _is_closing:
		return
	if event is InputEventScreenTouch:
		if event.pressed and _finger == NO_FINGER:
			_finger = event.index
			_pending_drag = Vector2.ZERO
			if _tween and _tween.is_running():
				_tween.kill()
				modulate.a = 1.0
				_pivot.position = Vector3.ZERO
		elif not event.pressed and event.index == _finger:
			_finger = NO_FINGER
	elif event is InputEventScreenDrag and event.index == _finger:
		_pending_drag += event.relative


# Nút chỉ tự nhận ngón đầu tiên; ngón thứ hai (khi ngón kia đang xoay vật) xử lý ở đây.
func _on_button_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and event.pressed and event.index > 0:
		close()


func _start_tween(ease_type: Tween.EaseType) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(ease_type)


func _finish_closing() -> void:
	_clear_model()
	_give_back_memory()
	hide()
	set_process(false)
	_camera.position.z = _far_distance
	closed.emit()


# Khung vẽ to bằng màn hình tốn gần 50 MB bộ nhớ hình, nên thu nhỏ lại khi không cầm vật nào.
func _give_back_memory() -> void:
	_frame.stretch = false
	(_frame.get_child(0) as SubViewport).size = RESTING_SIZE


func _clear_model() -> void:
	for child in _pivot.get_children():
		child.queue_free()
