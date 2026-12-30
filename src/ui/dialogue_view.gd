## Màn hình nói chuyện: chân dung bên phải, lời ở dưới, các câu có thể hỏi bên trái.
## Chỉ hiển thị và báo lựa chọn; TalkFlow và FinaleFlow quyết định chuyện gì xảy ra.
class_name DialogueView
extends Control

## Phát khi một câu bắt đầu hiện, để máy quay nhìn sang người nói.
signal line_shown(line: CaseLine)
## Phát khi màn hình bắt đầu khép, để người vừa nói hiện lại trong phòng trước khi cảnh sáng lên.
signal closing
signal _chosen(index: int)

const LEAVE := -1

@export var fade_seconds: float = 0.3
@export var choice_stagger: float = 0.045
## Khoá các lựa chọn một thoáng sau khi hiện, để cú chạm đang dở từ câu trước không chọn nhầm (giây).
@export var choice_guard: float = 0.22

var _is_choosing := false
var _guard := 0.0

@onready var _bust: Bust = %Bust
@onready var _line_box: LineBox = %LineBox
@onready var _header: Control = %Header
@onready var _name: Label = %PersonName
@onready var _role: Label = %PersonRole
@onready var _scroll: ScrollContainer = %Scroll
@onready var _choices: VBoxContainer = %Choices
@onready var _picture: TextureRect = %Picture
@onready var _credibility: CredibilityRow = %Credibility


func _ready() -> void:
	hide()
	_header.hide()
	_scroll.hide()
	_picture.hide()
	UiMotion.prepare(_picture)
	gui_input.connect(_on_gui_input)
	_line_box.line_shown.connect(_on_line_shown)


## Cho giao diện biết cách đổi mã người thành tên.
func set_names(names: Callable) -> void:
	_line_box.names = names


## Mở màn hình với một người; để trống thì chưa hiện ai.
func open(person_id: String = "", person_name: String = "", role: String = "") -> void:
	_name.text = person_name
	_role.text = role
	_header.reset_size()
	_bust.clear()
	_line_box.clear()
	modulate.a = 0.0
	show()
	if person_id:
		_bust.show_face(person_id, CaseArt.CALM)
	await _fade_to(1.0)


## Đọc các câu, có thể kèm một bức ảnh (giấy tờ, bức tranh) đặt giữa màn hình.
func say(lines: Array[CaseLine], picture: Texture2D = null) -> void:
	if picture:
		_show_picture(picture)
	_line_box.show()
	await _line_box.play(lines)
	_line_box.hide()
	if picture:
		_hide_picture()


## Hiện các câu có thể hỏi và đợi người chơi chọn. Trả về thứ tự, hoặc LEAVE khi bấm quay lại.
## Mỗi lựa chọn: {"text", "style" (kiểu nút trong chủ đề), "icon"}.
func choose(options: Array[Dictionary]) -> int:
	_bust.set_listening(false)
	for child in _choices.get_children():
		child.queue_free()
	for i in options.size():
		_choices.add_child(_choice_button(options[i], i))
	_header.show()
	_scroll.scroll_vertical = 0
	_scroll.show()
	_is_choosing = true
	_guard = choice_guard
	var picked: int = await _chosen
	_is_choosing = false
	_scroll.hide()
	_header.hide()
	return picked


## Số điểm uy tín còn lại; mất điểm thì hàng ria rung lên.
func show_credibility(left: int, is_loss: bool = false) -> void:
	_credibility.set_points(left, is_loss)


## Đóng màn hình.
func close() -> void:
	closing.emit()
	await _fade_to(0.0)
	hide()
	_bust.clear()


func _choice_button(option: Dictionary, index: int) -> Button:
	var button := Button.new()
	button.text = option.text
	button.theme_type_variation = option.get("style", &"TopicButton")
	button.icon = option.get("icon")
	button.expand_icon = true
	button.add_theme_constant_override(&"icon_max_width", 30)
	button.add_theme_constant_override(&"h_separation", 14)
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	button.custom_minimum_size.y = 62.0
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	# PASS để vuốt trên nút vẫn cuộn được danh sách.
	button.mouse_filter = Control.MOUSE_FILTER_PASS
	button.pressed.connect(_pick.bind(index))
	button.ready.connect(func() -> void: UiMotion.enter(button, Vector2(-26.0, 0.0), 0.3, index * choice_stagger))
	return button


func _process(delta: float) -> void:
	_guard = maxf(0.0, _guard - delta)


func _pick(index: int) -> void:
	if _guard > 0.0 or not _is_choosing:
		return
	Sounds.play(&"tap")
	_chosen.emit(index)


func _on_gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and event.pressed and not _is_choosing:
		_line_box.advance()


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("ui_cancel") and _is_choosing:
		get_viewport().set_input_as_handled()
		_chosen.emit(LEAVE)
	elif event.is_action_pressed("ui_accept") and not _is_choosing:
		get_viewport().set_input_as_handled()
		_line_box.advance()
	elif event.is_action_pressed("ui_down") and _is_choosing and get_viewport().gui_get_focus_owner() == null:
		get_viewport().set_input_as_handled()
		(_choices.get_child(-1) as Control).grab_focus()


func _on_line_shown(line: CaseLine) -> void:
	var is_other := not line.who.is_empty() and line.who != CaseLine.POIROT
	if is_other:
		_bust.show_face(line.who, line.face if line.face else CaseArt.CALM)
	_bust.set_listening(not is_other)
	line_shown.emit(line)


func _show_picture(picture: Texture2D) -> void:
	_picture.texture = picture
	_picture.modulate.a = 0.0
	_picture.offset_transform_scale = Vector2(0.94, 0.94)
	_picture.offset_transform_rotation = deg_to_rad(-3.5)
	_picture.show()
	var tween := create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(_picture, "modulate:a", 1.0, 0.35)
	tween.tween_property(_picture, "offset_transform_scale", Vector2.ONE, 0.5)
	tween.tween_property(_picture, "offset_transform_rotation", deg_to_rad(-1.2), 0.5)


func _hide_picture() -> void:
	var tween := create_tween()
	tween.tween_property(_picture, "modulate:a", 0.0, 0.25)
	tween.tween_callback(_picture.hide)


func _fade_to(alpha: float) -> void:
	var tween := create_tween().set_trans(Tween.TRANS_SINE)
	tween.tween_property(self, "modulate:a", alpha, fade_seconds)
	await tween.finished
