## Cảnh cận khi khám hiện trường: hai dải đen như phim, lời Poirot, có thể kèm một bức tranh hay một người.
class_name ClueView
extends Control

@export var bar_seconds: float = 0.5

@onready var _bar: ColorRect = %BarTop
@onready var _picture: TextureRect = %Picture
@onready var _bust: Bust = %Bust
@onready var _line_box: LineBox = %LineBox


func _ready() -> void:
	hide()
	UiMotion.prepare(_bar)
	gui_input.connect(_on_gui_input)
	_line_box.line_shown.connect(_on_line_shown)


## Cho giao diện biết cách đổi mã người thành tên.
func set_names(names: Callable) -> void:
	_line_box.names = names


## Kéo hai dải đen vào.
func open() -> void:
	_line_box.clear()
	_bust.clear()
	_picture.hide()
	modulate.a = 1.0
	show()
	UiMotion.enter(_bar, Vector2(0.0, -_bar.size.y), bar_seconds)
	await UiMotion.enter(_line_box, Vector2(0.0, 90.0), bar_seconds).finished


## Đọc các câu, có thể kèm một bức tranh đặt giữa màn hình.
func say(lines: Array[CaseLine], picture: Texture2D = null) -> void:
	if picture:
		_picture.texture = picture
		UiMotion.enter(_picture, Vector2(0.0, 24.0), 0.6)
	await _line_box.play(lines)


func close() -> void:
	await UiMotion.leave(self, 0.25).finished
	_bust.clear()


func _on_line_shown(line: CaseLine) -> void:
	if line.who.is_empty() or line.who == CaseLine.POIROT:
		_bust.set_listening(true)
	else:
		_bust.show_face(line.who, line.face)
		_bust.set_listening(false)


func _on_gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and event.pressed:
		_line_box.advance()


func _unhandled_input(event: InputEvent) -> void:
	if visible and (event.is_action_pressed("ui_accept") or event.is_action_pressed("ui_cancel")):
		get_viewport().set_input_as_handled()
		_line_box.advance()
