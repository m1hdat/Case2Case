## Đọc cảm ứng: kéo góc dưới bên trái để đi, vuốt mọi chỗ khác để xoay góc nhìn theo ngón tay, chạm nhanh để tương tác.
## Chuột trên PC đi qua cùng đường này nhờ "emulate_touch_from_mouse".
## Không dùng node VirtualJoystick có sẵn vì chạm nhanh ở nửa trái cũng phải cầm được đồ.
class_name TouchControls
extends Control

signal move_changed(direction: Vector2)
signal look_dragged(drag: Vector2)
signal tapped(screen_position: Vector2)

const NO_FINGER := -1

@export var config: ControlConfig
@export var ring_color := Color(1.0, 0.95, 0.85, 0.25)
@export var knob_color := Color(1.0, 0.95, 0.85, 0.5)

var _move_finger := NO_FINGER
var _look_finger := NO_FINGER
var _move_origin := Vector2.ZERO
var _knob_offset := Vector2.ZERO
# Mỗi ngón đang chạm: {position, time, moved}
var _touches: Dictionary[int, Dictionary] = {}


## Bật hoặc tắt nhận cảm ứng. Khi tắt thì thả mọi ngón đang giữ.
func set_active(active: bool) -> void:
	set_process_unhandled_input(active)
	visible = active
	_touches.clear()
	_look_finger = NO_FINGER
	_release_joystick()


func _notification(what: int) -> void:
	# Có cuộc gọi hay chuyển app thì sự kiện nhấc tay có thể bị mất.
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_APPLICATION_PAUSED:
		_touches.clear()
		_look_finger = NO_FINGER
		_release_joystick()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			_on_pressed(event.index, event.position)
		else:
			_on_released(event.index, event.position, event.canceled)
	elif event is InputEventScreenDrag:
		_on_dragged(event)


func _on_pressed(finger: int, at: Vector2) -> void:
	_touches[finger] = {"position": at, "time": Time.get_ticks_msec(), "moved": false}
	if at.x < size.x * config.joystick_area.x and at.y > size.y * config.joystick_area.y:
		if _move_finger == NO_FINGER:
			_move_finger = finger
			_move_origin = at
			queue_redraw()
	elif _look_finger == NO_FINGER:
		_look_finger = finger


func _on_dragged(event: InputEventScreenDrag) -> void:
	if not _touches.has(event.index):
		return
	var touch := _touches[event.index]
	if event.position.distance_to(touch.position) > config.tap_max_pixels:
		touch.moved = true
	if event.index == _move_finger:
		_knob_offset = (event.position - _move_origin).limit_length(config.joystick_radius)
		var direction := _knob_offset / config.joystick_radius
		move_changed.emit(direction if direction.length() > config.joystick_dead_zone else Vector2.ZERO)
		queue_redraw()
	elif event.index == _look_finger:
		look_dragged.emit(event.relative)


func _on_released(finger: int, at: Vector2, canceled: bool) -> void:
	if not _touches.has(finger):
		return
	var touch := _touches[finger]
	_touches.erase(finger)
	if finger == _move_finger:
		_release_joystick()
	elif finger == _look_finger:
		_look_finger = NO_FINGER
	var held_seconds: float = (Time.get_ticks_msec() - touch.time) / 1000.0
	if not canceled and not touch.moved and held_seconds <= config.tap_max_seconds:
		tapped.emit(at)


func _release_joystick() -> void:
	_move_finger = NO_FINGER
	_knob_offset = Vector2.ZERO
	move_changed.emit(Vector2.ZERO)
	queue_redraw()


func _draw() -> void:
	if _move_finger == NO_FINGER:
		return
	draw_arc(_move_origin, config.joystick_radius, 0.0, TAU, 48, ring_color, 4.0)
	draw_circle(_move_origin + _knob_offset, config.joystick_radius * 0.4, knob_color)
