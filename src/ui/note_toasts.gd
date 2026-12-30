## Những mẩu giấy nhỏ báo Poirot vừa ghi thêm điều gì vào sổ tay. Hiện đè lên mọi màn hình.
## Mỗi lúc chỉ một mẩu, các mẩu khác xếp hàng đợi, để không che câu hỏi và mặt người đang nói.
class_name NoteToasts
extends Control

const SLIP := preload("res://src/ui/note_slip.tscn")

## Thời gian nằm lại khi không còn mẩu nào đợi phía sau (giây).
@export var stay_seconds: float = 2.8
## Thời gian nằm lại khi còn mẩu khác đang đợi (giây).
@export var hurried_seconds: float = 1.35
## Mẩu giấy nằm hơi lệch, lần lượt sang trái rồi sang phải (độ).
@export var turn_degrees: float = 0.9

var _waiting: Array[Dictionary] = []
var _slip: NoteSlip
var _age := 0.0
var _count := 0


## Bỏ hết các mẩu đang hiện và đang đợi, dùng khi sang chương mới hoặc khi mở sổ tay ra xem.
func clear() -> void:
	_waiting.clear()
	if _slip:
		_slip.queue_free()
		_slip = null


## Báo một mảnh mới: dòng đề theo loại, tên, và ảnh của mảnh ấy (hoặc biểu tượng nếu không có ảnh).
func add_piece(heading: String, text: String, picture: Texture2D, icon: Texture2D) -> void:
	_waiting.append({"heading": heading, "text": text, "picture": picture if picture else icon, "is_icon": picture == null, "is_question": false})


## Báo một câu hỏi mới.
func add_question(heading: String, text: String) -> void:
	_waiting.append({"heading": heading, "text": text, "picture": CaseArt.icon("question"), "is_icon": true, "is_question": true})


## Một dòng nhắc không ghi vào sổ, ví dụ cửa khoá. Hiện ngay, không đợi.
func add_remark(text: String, icon: Texture2D) -> void:
	_waiting.push_front({"heading": "", "text": text, "picture": icon, "is_icon": true, "is_question": false})
	_age = maxf(_age, hurried_seconds)


func _process(delta: float) -> void:
	_age += delta
	if _slip and _age >= (stay_seconds if _waiting.is_empty() else hurried_seconds):
		_take_away()
	if _slip == null and not _waiting.is_empty():
		_put_down(_waiting.pop_front())


func _put_down(note: Dictionary) -> void:
	_age = 0.0
	_count += 1
	_slip = SLIP.instantiate()
	add_child(_slip)
	_slip.setup(note.heading, note.text, note.picture, note.is_icon, note.is_question)
	_slip.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_slip.grow_horizontal = Control.GROW_DIRECTION_BOTH
	UiMotion.enter(_slip, Vector2(0.0, -30.0), 0.3)
	_slip.offset_transform_rotation = deg_to_rad(turn_degrees if _count % 2 else -turn_degrees)
	Sounds.play(&"note")


func _take_away() -> void:
	var old := _slip
	_slip = null
	var tween := old.create_tween()
	tween.tween_property(old, "modulate:a", 0.0, 0.25)
	tween.tween_callback(old.queue_free)
