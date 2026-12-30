## Chân dung bán thân của người đang nói: đổi nét mặt bằng cách hoà dần, thở nhẹ cho có hồn.
class_name Bust
extends Control

@export var face_seconds: float = 0.24
@export var enter_seconds: float = 0.42
## Khi vào cảnh thì trượt từ phải sang bao nhiêu pixel.
@export var enter_slide: float = 70.0
@export var breath_seconds: float = 4.4
@export var breath_amount: float = 0.006
## Màu phủ khi người này đang nghe chứ không nói.
@export var listening_tint := Color(0.60, 0.57, 0.58)

var _person := ""
var _face := ""
var _time := 0.0
var _tween: Tween
var _tint_tween: Tween

@onready var _back: TextureRect = %Back
@onready var _front: TextureRect = %Front


func _ready() -> void:
	# Thở ra từ chân khung, nên phóng quanh mép dưới.
	for layer: TextureRect in [_back, _front]:
		UiMotion.prepare(layer, Vector2(0.5, 1.0))
	clear()


## Mã người đang hiện; rỗng là không có ai.
func person() -> String:
	return _person


## Hiện một người với một nét mặt. Cùng người thì hoà nét mặt, khác người thì đổi chỗ.
func show_face(person_id: String, face: String) -> void:
	var picture := CaseArt.portrait(person_id, face)
	if picture == null or (person_id == _person and face == _face):
		return
	var is_same_person := person_id == _person
	_person = person_id
	_face = face
	if _tween:
		_tween.kill()
	_tween = create_tween().set_trans(Tween.TRANS_SINE)
	if is_same_person:
		_back.texture = _front.texture
		_back.modulate.a = 1.0
		_front.texture = picture
		_front.modulate.a = 0.0
		_tween.tween_property(_front, "modulate:a", 1.0, face_seconds)
		_tween.tween_callback(func() -> void: _back.texture = null)
		return
	_back.texture = null
	if _front.texture:
		_tween.tween_property(_front, "modulate:a", 0.0, face_seconds * 0.6)
	_tween.tween_callback(func() -> void:
		_front.texture = picture
		_front.offset_transform_position.x = 0.0 if UiMotion.is_calm else enter_slide)
	_tween.tween_property(_front, "modulate:a", 1.0, enter_seconds)
	_tween.parallel().tween_property(_front, "offset_transform_position:x", 0.0, enter_seconds).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)


## Làm tối chân dung khi người này chỉ đang nghe.
func set_listening(listening: bool) -> void:
	if _tint_tween:
		_tint_tween.kill()
	_tint_tween = create_tween()
	_tint_tween.tween_property(self, "modulate", listening_tint if listening else Color.WHITE, 0.25)


## Cho mọi người rời khung.
func clear() -> void:
	if _tween:
		_tween.kill()
	_person = ""
	_face = ""
	_back.texture = null
	_front.texture = null
	_front.modulate.a = 0.0
	modulate = Color.WHITE


func _process(delta: float) -> void:
	if UiMotion.is_calm:
		return
	_time += delta
	var breath := 1.0 + breath_amount * (0.5 + 0.5 * sin(_time * TAU / breath_seconds))
	for layer: TextureRect in [_back, _front]:
		layer.offset_transform_scale = Vector2(1.0, breath)
