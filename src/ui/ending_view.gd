## Màn khép hồ sơ sau đoạn kết: tập hồ sơ buộc lại, con dấu đóng xuống, vài con số về cách người chơi phá án.
class_name EndingView
extends Control

signal closed

@export var stamp_seconds: float = 0.22
@export var stamp_delay: float = 0.9
@export var folder_turn_degrees: float = -4.0
@export var stamp_turn_degrees: float = -11.0

@onready var _folder: Control = %Folder
@onready var _case_name: Label = %CaseName
@onready var _stamp: Control = %Stamp
@onready var _card: Control = %Card
@onready var _lines: VBoxContainer = %Lines
@onready var _close: Button = %CloseButton


func _ready() -> void:
	hide()
	for piece: Control in [_folder, _stamp]:
		UiMotion.prepare(piece)
	_folder.offset_transform_rotation = deg_to_rad(folder_turn_degrees)
	_stamp.offset_transform_rotation = deg_to_rad(stamp_turn_degrees)
	_close.pressed.connect(func() -> void:
		Sounds.play(&"tap")
		closed.emit())


## Mở màn với tên vụ án và các dòng tổng kết.
func open(case_name: String, lines: PackedStringArray, reduce_motion: bool) -> void:
	_case_name.text = case_name
	for line in _lines.get_children():
		_lines.remove_child(line)
		line.queue_free()
	for text in lines:
		var label := Label.new()
		label.text = text
		label.theme_type_variation = &"InkLabel"
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_lines.add_child(label)
	UiMotion.enter(self, Vector2.ZERO, 0.8)
	if not reduce_motion:
		UiMotion.enter(_card, Vector2(40.0, 0.0), 0.5, stamp_delay + 0.35)
	_press_stamp()
	_close.grab_focus()


func close() -> void:
	await UiMotion.leave(self, 0.4).finished


# Con dấu rơi từ trên xuống, dừng khựng lại đúng lúc chạm giấy.
func _press_stamp() -> void:
	_stamp.modulate.a = 0.0
	_stamp.offset_transform_scale = Vector2.ONE * 1.9
	var tween := _stamp.create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	tween.tween_interval(stamp_delay)
	tween.tween_property(_stamp, "offset_transform_scale", Vector2.ONE, stamp_seconds)
	tween.parallel().tween_property(_stamp, "modulate:a", 1.0, stamp_seconds)
	tween.tween_callback(Sounds.play.bind(&"stamp"))


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_close.pressed.emit()
