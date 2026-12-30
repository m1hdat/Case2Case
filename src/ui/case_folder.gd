## Một tập hồ sơ trên bàn: vụ đang mở, vụ đã phá, hoặc tập còn buộc dây chưa được mở.
class_name CaseFolder
extends Button

const COVERS: Dictionary[StringName, Texture2D] = {
	&"open": preload("res://src/ui/art/folder_house.webp"),
	&"locked": preload("res://src/ui/art/folder_closed.webp"),
}

## Phần nhấc lên khi chỉ tay vào, so với cỡ gốc.
@export var lift: float = 0.03

var is_locked := false

var _tween: Tween

@onready var _cover: TextureRect = %Cover
@onready var _name: Label = %Name
@onready var _note: Label = %Note
@onready var _solved: Control = %Solved


func _ready() -> void:
	UiMotion.prepare(self)
	UiMotion.prepare(_solved)
	_solved.offset_transform_rotation = deg_to_rad(-9.0)
	for entered: Signal in [mouse_entered, focus_entered]:
		entered.connect(_lift_to.bind(1.0 + lift))
	for left: Signal in [mouse_exited, focus_exited]:
		left.connect(_lift_to.bind(1.0))


## Ghi nhãn tập hồ sơ. "turn" là góc nằm trên bàn, tính bằng độ.
func setup(case_name: String, note: String, locked: bool, solved: bool, turn: float) -> void:
	is_locked = locked
	_cover.texture = COVERS[&"locked" if locked else &"open"]
	_name.text = case_name
	_note.text = note
	_solved.visible = solved
	offset_transform_rotation = deg_to_rad(turn)


func _lift_to(scale_now: float) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_tween.tween_property(self, "offset_transform_scale", Vector2.ONE * scale_now, 0.18)
