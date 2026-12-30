## Phóng cỡ chữ của cả chủ đề theo lựa chọn của người chơi.
## Chữ để đọc phóng đủ tỉ lệ; chữ vốn đã to (tên người, tên chương) chỉ phóng một phần, để không tràn khung.
class_name ThemeScale
extends RefCounted

const BASE_SIZES := &"base_sizes"
## Từ cỡ này trở xuống thì phóng đủ tỉ lệ.
const FULL_UP_TO := 24.0
## Từ cỡ này trở lên thì chỉ phóng một phần nhỏ.
const LEAST_FROM := 44.0
const LEAST_SHARE := 0.25
## Loại chữ nằm trong ô hẹp: phần được phóng, tính trên tỉ lệ đã chọn.
const TIGHT: Dictionary[String, float] = {"TabButton": 0.2, "FilterButton": 0.6, "FolderLabel": 0.2, "FolderNote": 0.2, "PhotoLabel": 0.4}


## Đặt lại mọi cỡ chữ theo tỉ lệ so với cỡ gốc.
static func apply(theme: Theme, scale: float) -> void:
	if not theme.has_meta(BASE_SIZES):
		theme.set_meta(BASE_SIZES, _read_sizes(theme))
	var sizes: Dictionary = theme.get_meta(BASE_SIZES)
	for type: String in sizes:
		for item: String in sizes[type]:
			theme.set_font_size(item, type, scaled(sizes[type][item], scale, TIGHT.get(type, 1.0)))


## Cỡ chữ sau khi phóng. "share" là phần được phóng của loại chữ ấy, 0 tới 1.
static func scaled(size: int, scale: float, share: float = 1.0) -> int:
	var weight := remap(clampf(size, FULL_UP_TO, LEAST_FROM), FULL_UP_TO, LEAST_FROM, 1.0, LEAST_SHARE)
	return roundi(size * (1.0 + (scale - 1.0) * weight * share))


## Cỡ chữ lớn nhất, không quá "size", để mọi dòng đều nằm gọn trong bề ngang "width".
static func fitting(font: Font, lines: PackedStringArray, size: int, width: float) -> int:
	var fit := size
	for line in lines:
		while fit > 1 and font.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, fit).x > width:
			fit -= 1
	return fit


static func _read_sizes(theme: Theme) -> Dictionary:
	var sizes := {}
	for type in theme.get_font_size_type_list():
		sizes[type] = {}
		for item in theme.get_font_size_list(type):
			sizes[type][item] = theme.get_font_size(item, type)
	return sizes
