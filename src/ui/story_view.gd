## Phần kể chuyện bằng tranh: thẻ tên chương, rồi từng bức tranh chậm rãi phóng gần, lời chạy bên dưới.
class_name StoryView
extends Control

signal _tapped
signal _retry

@export var picture_seconds: float = 0.9
## Tranh phóng to dần tới mức này trong lúc đọc.
@export var slow_zoom: float = 1.09
@export var zoom_seconds: float = 13.0
@export var card_seconds: float = 2.4
@export var letters_per_second: float = 46.0
## Màn thua đẩy lời lên bấy nhiêu để nhường chỗ cho nút làm lại.
@export var lost_lift: float = 96.0

## Lựa chọn của người chơi: bật "Giảm chuyển động" thì tranh đứng yên, lịch không bóc.
var options: GameOptions

var _is_skipped := false
var _typing: Tween
var _zoom: Tween
var _caption_home := Vector2.ZERO

@onready var _back: TextureRect = %PictureBack
@onready var _front: TextureRect = %PictureFront
@onready var _shade: TextureRect = %Shade
@onready var _caption: Label = %Caption
@onready var _card: Control = %Card
@onready var _chapter: Label = %Chapter
@onready var _title: Label = %Title
@onready var _rule: TextureRect = %Rule
@onready var _calendar: CalendarCard = %Calendar
@onready var _skip: Button = %SkipButton
@onready var _retry_button: Button = %RetryButton


func _ready() -> void:
	hide()
	for picture: TextureRect in [_back, _front]:
		UiMotion.prepare(picture, Vector2(0.5, 0.42))
	_caption_home = Vector2(_caption.offset_top, _caption.offset_bottom)
	gui_input.connect(_on_gui_input)
	_skip.pressed.connect(_on_skip)
	_retry_button.pressed.connect(func() -> void: _retry.emit())


## Phủ màn đen và hiện thẻ tên chương: tờ lịch bóc sang ngày mới, tên chương bên cạnh.
func show_title(chapter: String, title: String, day: int, previous_day: int) -> void:
	_reset()
	_is_skipped = false
	_write_card(chapter, title, true)
	_calendar.show_day(day, previous_day, _is_still())
	Sounds.play(&"chapter")
	show()
	var tween := UiMotion.enter(_card, Vector2(0.0, 14.0), 0.9)
	await tween.finished
	await _wait_or_tap(card_seconds)
	await UiMotion.leave(_card, 0.45).finished


## Kể lần lượt các bức tranh: [{"image", "text", "sound", "music"}]. Người chơi chạm để sang bức sau.
func play(pictures: Array) -> void:
	_skip.show()
	for entry: Dictionary in pictures:
		if _is_skipped:
			break
		await _show_picture(entry)
	_skip.hide()
	Sounds.cue(&"")


## Màn thua: chỉ hiện khi buộc tội sai. Đợi người chơi bấm làm lại.
func show_lost(title: String, text: String, picture: Texture2D) -> void:
	_reset()
	show()
	modulate.a = 1.0
	_front.texture = picture
	_front.modulate = Color(0.5, 0.45, 0.45, 0.0)
	create_tween().tween_property(_front, "modulate:a", 1.0, 1.2)
	_shade.show()
	_write_card("", title, false)
	_place_caption(lost_lift)
	UiMotion.enter(_card, Vector2(0.0, 14.0), 0.9)
	_type(text)
	UiMotion.enter(_retry_button, Vector2(0.0, 18.0), 0.5, 1.6)
	await _retry
	Sounds.play(&"tap")
	_retry_button.hide()


## Rút màn, để lộ cảnh phía sau.
func close() -> void:
	await UiMotion.leave(self, 0.7).finished
	modulate.a = 1.0


func _show_picture(entry: Dictionary) -> void:
	Sounds.cue(StringName(entry.get("sound", "")))
	if entry.has("music"):
		Sounds.play_music(StringName(entry.music))
	var picture := CaseArt.story(entry.image)
	if picture != _front.texture:
		_back.texture = _front.texture
		_back.offset_transform_scale = _front.offset_transform_scale
		_front.texture = picture
		_front.modulate = Color(1.0, 1.0, 1.0, 0.0)
		_front.offset_transform_scale = Vector2.ONE
		create_tween().tween_property(_front, "modulate:a", 1.0, picture_seconds)
		if _zoom:
			_zoom.kill()
		if not _is_still():
			_zoom = create_tween()
			_zoom.tween_property(_front, "offset_transform_scale", Vector2.ONE * slow_zoom, zoom_seconds)
	if not _shade.visible:
		UiMotion.enter(_shade, Vector2.ZERO, picture_seconds)
	_type(tr(entry.text))
	await _tapped
	if _typing.is_running() and not _is_skipped:
		_typing.kill()
		_caption.visible_ratio = 1.0
		await _tapped


# Thẻ chữ: có lịch thì chữ nằm bên phải lịch, không thì đứng giữa màn hình.
func _write_card(chapter: String, title: String, has_calendar: bool) -> void:
	_calendar.visible = has_calendar
	_chapter.text = chapter
	_chapter.visible = not chapter.is_empty()
	_title.text = title
	var side := HORIZONTAL_ALIGNMENT_LEFT if has_calendar else HORIZONTAL_ALIGNMENT_CENTER
	for label: Label in [_chapter, _title]:
		label.horizontal_alignment = side
	_rule.stretch_mode = TextureRect.STRETCH_KEEP if has_calendar else TextureRect.STRETCH_KEEP_CENTERED


func _is_still() -> bool:
	return options != null and options.reduce_motion


func _type(text: String) -> void:
	_caption.text = text
	_caption.visible_ratio = 0.0
	_caption.show()
	if _typing:
		_typing.kill()
	_typing = create_tween()
	_typing.tween_property(_caption, "visible_ratio", 1.0, text.length() / letters_per_second).set_delay(0.35)


func _reset() -> void:
	for node: CanvasItem in [_card, _skip, _retry_button, _caption, _shade]:
		node.hide()
	_back.texture = null
	_front.texture = null
	modulate.a = 1.0
	_place_caption(0.0)


func _place_caption(lift: float) -> void:
	_caption.offset_top = _caption_home.x - lift
	_caption.offset_bottom = _caption_home.y - lift


func _wait_or_tap(seconds: float) -> void:
	var timer := create_tween()
	timer.tween_interval(seconds)
	timer.tween_callback(func() -> void: _tapped.emit())
	await _tapped
	timer.kill()


func _on_skip() -> void:
	Sounds.play(&"tap")
	_is_skipped = true
	_tapped.emit()


func _on_gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and event.pressed:
		_tapped.emit()


func _unhandled_input(event: InputEvent) -> void:
	if not visible or _retry_button.visible:
		return
	if event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		_tapped.emit()
	elif event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_on_skip()
