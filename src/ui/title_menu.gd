## Màn hình chính: ngôi nhà trong đêm, tên truyện và ba việc: chơi tiếp, chọn vụ án, cài đặt.
class_name TitleMenu
extends Control

## Chơi tiếp ván đã lưu.
signal continue_pressed
signal cases_pressed

const LOGO := "res://src/ui/art/logo_%s.webp"

@export var drift_seconds: float = 26.0
@export var drift_scale: float = 1.08

var _options: GameOptions
var _drift: Tween

@onready var _picture: TextureRect = %Picture
@onready var _logo: TextureRect = %Logo
@onready var _column: Control = %Column
@onready var _continue: Button = %ContinueButton
@onready var _note: Label = %ContinueNote
@onready var _cases: Button = %CasesButton
@onready var _options_button: Button = %OptionsButton
@onready var _panel: OptionsPanel = %Options


func _ready() -> void:
	hide()
	UiMotion.prepare(_picture)
	_continue.pressed.connect(func() -> void: _choose(continue_pressed))
	_cases.pressed.connect(func() -> void: _choose(cases_pressed))
	_options_button.pressed.connect(func() -> void:
		Sounds.play(&"tap")
		_panel.open(_options))
	_panel.closed.connect(_options_button.grab_focus)


## Mở màn hình chính. "saved_place" là chỗ đang chơi dở ("Chương 3, 25/12"); rỗng nếu chưa có ván nào.
func open(options: GameOptions, saved_place: String) -> void:
	_options = options
	set_saved_place(saved_place)
	_refresh_logo()
	_column.show()
	UiMotion.enter(self, Vector2.ZERO, 0.9)
	(_continue if _continue.visible else _cases).grab_focus()
	if _drift:
		_drift.kill()
	if not options.reduce_motion:
		_drift = create_tween().set_loops().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		_drift.tween_property(_picture, "offset_transform_scale", Vector2.ONE * drift_scale, drift_seconds)
		_drift.tween_property(_picture, "offset_transform_scale", Vector2.ONE, drift_seconds)


## Ghi chỗ đang chơi dở dưới dòng "Tiếp tục"; rỗng thì ẩn cả hai.
func set_saved_place(saved_place: String) -> void:
	_continue.visible = not saved_place.is_empty()
	_note.visible = _continue.visible
	_note.text = saved_place


func close() -> void:
	if _drift:
		_drift.kill()
	await UiMotion.leave(self, 0.35).finished


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh_logo()


# Tên truyện là tranh vẽ chữ, nên mỗi thứ tiếng một bức.
func _refresh_logo() -> void:
	var language := TranslationServer.get_locale().left(2)
	_logo.texture = load(LOGO % (language if ResourceLoader.exists(LOGO % language) else "vi"))


func _choose(choice: Signal) -> void:
	Sounds.play(&"tap")
	choice.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		get_tree().quit()
