## Cài đặt, trên mặt chiếc máy thu thanh: ngôn ngữ, âm lượng, nhạc, cỡ chữ, độ nhạy, giảm chuyển động.
class_name OptionsPanel
extends Control

signal closed

var _options: GameOptions

@onready var _volume: HSlider = %Volume
@onready var _music: HSlider = %Music
@onready var _text_scale: HSlider = %TextScale
@onready var _look_speed: HSlider = %LookSpeed
@onready var _reduce_motion: CheckButton = %ReduceMotion
@onready var _done: Button = %DoneButton
@onready var _languages: Dictionary[String, Button] = {"vi": %Vietnamese, "en": %English}


func _ready() -> void:
	hide()
	_done.pressed.connect(close)
	_volume.value_changed.connect(func(value: float) -> void: _set_option(&"volume", value))
	_music.value_changed.connect(func(value: float) -> void: _set_option(&"music", value))
	_text_scale.value_changed.connect(func(value: float) -> void: _set_option(&"text_scale", value))
	_look_speed.value_changed.connect(func(value: float) -> void: _set_option(&"look_speed", value))
	_reduce_motion.toggled.connect(func(is_on: bool) -> void:
		Sounds.play(&"tap")
		_set_option(&"reduce_motion", is_on))
	for language in _languages:
		_languages[language].pressed.connect(_on_language_pressed.bind(language))


func open(options: GameOptions) -> void:
	_options = null
	_volume.value = options.volume
	_music.value = options.music
	_text_scale.value = options.text_scale
	_look_speed.value = options.look_speed
	_reduce_motion.set_pressed_no_signal(options.reduce_motion)
	_options = options
	_mark_language()
	UiMotion.enter(self, Vector2.ZERO, 0.28)
	_done.grab_focus()


func close() -> void:
	if not visible:
		return
	Sounds.play(&"tap")
	hide()
	closed.emit()


func _on_language_pressed(language: String) -> void:
	Sounds.play(&"tap")
	_set_option(&"language", language)
	_mark_language()


func _mark_language() -> void:
	for language in _languages:
		_languages[language].set_pressed_no_signal(language == _options.language)


func _set_option(option: StringName, value: Variant) -> void:
	if _options:
		_options.set(option, value)
		_options.apply()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
