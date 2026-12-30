## Tấm ảnh một nghi phạm đặt trên bàn. Bấm vào thì nhấc lên và khoanh bút chì đỏ.
class_name SuspectPhoto
extends Button

@export var ring_seconds: float = 0.4
@export var picked_scale: float = 1.07

var person_id := ""

var _turn := 0.0
var _tween: Tween

@onready var _portrait: TextureRect = %Portrait
@onready var _name: Label = %Name
@onready var _mark: PencilRing = %Mark


func _ready() -> void:
	UiMotion.prepare(self)


## Điền ảnh và tên. "turn" là góc nằm trên bàn, tính bằng độ.
func setup(id: String, person_name: String, portrait: Texture2D, turn: float) -> void:
	person_id = id
	_portrait.texture = portrait
	_name.text = person_name
	_turn = turn
	offset_transform_rotation = deg_to_rad(turn)


## Khoanh hoặc bỏ khoanh tấm ảnh này.
func set_picked(is_picked: bool) -> void:
	set_pressed_no_signal(is_picked)
	z_index = 1 if is_picked else 0
	if is_picked and not _mark.visible:
		_mark.trace(ring_seconds)
	_mark.visible = is_picked
	if _tween:
		_tween.kill()
	_tween = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_tween.tween_property(self, "offset_transform_scale", Vector2.ONE * (picked_scale if is_picked else 1.0), 0.22)
	_tween.tween_property(self, "offset_transform_rotation", deg_to_rad(0.0 if is_picked else _turn), 0.22)


## Cỡ chữ của tên, để mọi tấm ảnh cùng một cỡ.
func set_name_size(font_size: int) -> void:
	_name.add_theme_font_size_override(&"font_size", font_size)


## Nhãn tên, để đo xem chữ có vừa ảnh không.
func name_label() -> Label:
	return _name
