## Hộp lời dưới màn hình: chữ hiện dần. Chạm một lần để hiện hết câu, chạm lần nữa sang câu sau.
class_name LineBox
extends Control

## Phát khi một câu bắt đầu hiện.
signal line_shown(line: CaseLine)
signal _moved_on

@export var letters_per_second: float = 54.0
## Nghỉ thêm sau dấu chấm câu (giây).
@export var sentence_pause: float = 0.24
## Nghỉ thêm sau dấu phẩy (giây).
@export var comma_pause: float = 0.09
@export var speech_color := Color(0.97, 0.92, 0.82)
@export var thought_color := Color(0.86, 0.80, 0.68)

## Mã người -> tên hiển thị; giao diện không tự biết tên ai.
var names: Callable = func(id: String) -> String: return id

var _is_typing := false
var _is_waiting := false
var _wait := 0.0
var _plain := ""

@onready var _name: Label = %SpeakerName
@onready var _plate: PanelContainer = %Plate
@onready var _text: RichTextLabel = %Text
@onready var _more: TextureRect = %More


func _ready() -> void:
	UiMotion.prepare(_more)
	clear()


## Đọc lần lượt các câu; mỗi câu đợi người chơi chạm.
func play(lines: Array[CaseLine]) -> void:
	for line in lines:
		_show(line)
		await _moved_on
	_more.hide()


## Người chơi chạm: hiện hết câu đang gõ, hoặc sang câu sau.
func advance() -> void:
	if _is_typing:
		_finish_typing()
	elif _is_waiting:
		_is_waiting = false
		_more.hide()
		_moved_on.emit()


## Xoá trắng hộp lời.
func clear() -> void:
	_is_typing = false
	_text.text = ""
	_name.text = ""
	_plate.hide()
	_more.hide()


func _process(delta: float) -> void:
	if _more.visible and not UiMotion.is_calm:
		_more.offset_transform_position.y = 4.0 * sin(Time.get_ticks_msec() * 0.005)
	if not _is_typing:
		return
	_wait -= delta
	while _wait <= 0.0 and _is_typing:
		_text.visible_characters += 1
		if _text.visible_characters >= _plain.length():
			_finish_typing()
			return
		_wait += 1.0 / letters_per_second + _pause_after(_text.visible_characters - 1)


func _show(line: CaseLine) -> void:
	var is_narration := line.who.is_empty()
	_name.text = "" if is_narration else String(names.call(line.who))
	_plate.visible = not is_narration
	_plate.reset_size()
	_plain = line.text
	_text.clear()
	_text.push_color(thought_color if is_narration or line.is_thought else speech_color)
	if is_narration:
		_text.push_paragraph(HORIZONTAL_ALIGNMENT_CENTER)
	if is_narration or line.is_thought:
		_text.push_italics()
	_text.add_text(line.text)
	_text.pop_all()
	_text.visible_characters = 0
	_wait = 0.0
	_is_typing = true
	_is_waiting = true
	_more.hide()
	if line.sound:
		Sounds.cue(line.sound)
	line_shown.emit(line)


func _finish_typing() -> void:
	_is_typing = false
	_text.visible_characters = -1
	_more.show()


func _pause_after(index: int) -> float:
	# Chỉ nghỉ khi sau dấu câu là khoảng trắng, để "21:15" hay "..." không bị ngắt.
	if index < 0 or index + 1 >= _plain.length() or _plain[index + 1] != " ":
		return 0.0
	if _plain[index] in ".?!…":
		return sentence_pause
	return comma_pause if _plain[index] in ",;:" else 0.0
