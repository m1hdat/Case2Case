## Thẻ giấy cho một mảnh manh mối: ảnh nhỏ và tên. Dùng khi chọn bằng chứng và trong sổ tay.
class_name PieceCard
extends Button

## Khoảng trống giữa tên và mép trên, mép dưới của thẻ.
@export var text_margin: float = 9.0

var piece_id := ""

var _lowest := 0.0

@onready var _picture: TextureRect = %Picture
@onready var _title: Label = %Title


func _ready() -> void:
	_lowest = custom_minimum_size.y
	_title.minimum_size_changed.connect(_fit_title)


# Tên dài hoặc cỡ chữ lớn thì thẻ cao lên, không để chữ chạm viền.
func _fit_title() -> void:
	custom_minimum_size.y = maxf(_lowest, _title.get_minimum_size().y + text_margin * 2.0)


## Điền nội dung cho thẻ. Gọi sau khi thẻ đã vào cảnh.
func fill(file: CaseFile, id: String, is_broken: bool = false) -> void:
	piece_id = id
	var data := file.piece(id)
	_title.text = tr(data.get("name", id))
	var picture := CaseArt.piece(file, id)
	if picture:
		_picture.texture = picture
	else:
		_picture.texture = CaseArt.kind_icon(data.get("kind", ""))
		_picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		_picture.self_modulate = Color(0.32, 0.19, 0.10, 0.85)
	if is_broken:
		_title.modulate.a = 0.5
