## Mẩu giấy báo tin: một dòng đề nhỏ nói đây là loại gì, bên dưới là tên của nó, kèm ảnh nếu có.
class_name NoteSlip
extends PanelContainer

const ICON_TINT := Color(0.32, 0.19, 0.10)

@onready var _picture: TextureRect = %Picture
@onready var _heading: Label = %Heading
@onready var _text: Label = %Text


## Điền mẩu giấy. "heading" rỗng thì chỉ có một dòng lời; "is_question" thì dùng giấy vàng.
func setup(heading: String, text: String, picture: Texture2D, is_icon: bool, is_question: bool) -> void:
	if is_question:
		theme_type_variation = &"SlipGoldPanel"
	_heading.text = heading
	_heading.visible = not heading.is_empty()
	_text.text = text
	_picture.texture = picture
	if is_icon:
		_picture.custom_minimum_size = Vector2(36.0, 36.0)
		_picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		_picture.self_modulate = ICON_TINT
