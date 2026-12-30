## Màn tạm dừng: cảnh đang chơi dở thành tấm ảnh nâu đặt trên bàn da, cạnh chiếc đồng hồ quả quýt chỉ giờ trong truyện.
class_name PauseView
extends Control

signal continue_pressed
signal home_pressed

@export var photo_turn_degrees: float = -3.2
@export var watch_turn_degrees: float = 9.0
@export var watch_seconds: float = 1.6

var _options: GameOptions

@onready var _photo: Control = %Photo
@onready var _print: TextureRect = %Print
@onready var _caption: Label = %Caption
@onready var _watch: Control = %Watch
@onready var _face: WatchFace = %Face
@onready var _column: Control = %Column
@onready var _chapter: Label = %Chapter
@onready var _heading: Label = %Title
@onready var _objective: Label = %Objective
@onready var _continue: Button = %ContinueButton
@onready var _panel: OptionsPanel = %Options


func _ready() -> void:
	hide()
	for piece: Control in [_photo, _watch]:
		UiMotion.prepare(piece)
	_continue.pressed.connect(func() -> void: _choose(continue_pressed))
	(%HomeButton as Button).pressed.connect(func() -> void: _choose(home_pressed))
	(%OptionsButton as Button).pressed.connect(func() -> void:
		Sounds.play(&"tap")
		_panel.open(_options))
	_panel.closed.connect(_continue.grab_focus)


## Mở màn. "view" là ảnh chụp màn hình lúc dừng; "words": {"chapter", "title", "caption", "objective", "minutes"}.
func open(options: GameOptions, view: Texture2D, words: Dictionary) -> void:
	_options = options
	_print.texture = view
	set_words(words)
	Sounds.play(&"paper")
	modulate.a = 0.0
	show()
	create_tween().tween_property(self, "modulate:a", 1.0, 0.22)
	_drop(_photo, photo_turn_degrees, 0.0)
	_drop(_watch, watch_turn_degrees, 0.08)
	UiMotion.enter(_column, Vector2(26.0, 0.0), 0.4, 0.12)
	var minutes: float = words.minutes
	if options.reduce_motion:
		_face.minutes = minutes
	else:
		_face.turn_to(minutes, watch_seconds)
	_continue.grab_focus()


## Viết lại chữ trên màn, dùng khi đổi thứ tiếng lúc đang dừng.
func set_words(words: Dictionary) -> void:
	_chapter.text = words.chapter
	_heading.text = words.title
	_caption.text = words.caption
	_objective.text = words.objective
	_objective.visible = not _objective.text.is_empty()


func close() -> void:
	await UiMotion.leave(self, 0.22).finished
	_print.texture = null


# Đặt một món xuống bàn: rơi nhẹ từ trên, xoay về góc nằm.
func _drop(piece: Control, turn: float, delay: float) -> void:
	piece.offset_transform_rotation = deg_to_rad(turn)
	if UiMotion.is_calm:
		return
	piece.offset_transform_rotation = deg_to_rad(turn * 2.2)
	piece.offset_transform_scale = Vector2.ONE * 1.06
	var tween := piece.create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(piece, "offset_transform_rotation", deg_to_rad(turn), 0.5).set_delay(delay)
	tween.tween_property(piece, "offset_transform_scale", Vector2.ONE, 0.45).set_delay(delay)


func _choose(choice: Signal) -> void:
	Sounds.play(&"tap")
	choice.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_choose(continue_pressed)
