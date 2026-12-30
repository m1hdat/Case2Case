## Tìm tranh cho giao diện: chân dung, tranh kể chuyện, ảnh vật chứng, biểu tượng.
class_name CaseArt
extends RefCounted

const PORTRAITS := "res://src/characters/portraits/%s_%s.webp"
const STORY := "res://src/ui/pictures/story/%s.webp"
const PIECES := "res://src/ui/pictures/pieces/%s.webp"
const ICONS := "res://src/ui/icons/%s.svg"
const CALM := "calm"

const KIND_ICONS: Dictionary[String, String] = {
	"place": "evidence",
	"object": "evidence",
	"document": "document",
	"testimony": "testimony",
	"observation": "observation",
	"derived": "derived",
	"solved": "solved",
}


## Chân dung một người với một nét mặt; không có thì lấy nét mặt bình thường, không nữa thì null.
static func portrait(person: String, face: String = CALM) -> Texture2D:
	var picture := _load(PORTRAITS % [person, face])
	return picture if picture or face == CALM else _load(PORTRAITS % [person, CALM])


## Tranh toàn cảnh của phần kể chuyện.
static func story(picture: String) -> Texture2D:
	return _load_translated(STORY, picture)


## Ảnh của một mảnh trong sổ tay: ảnh vật chứng, hoặc chân dung người khai.
static func piece(file: CaseFile, id: String) -> Texture2D:
	var picture := _load_translated(PIECES, id)
	if picture:
		return picture
	var data := file.piece(id)
	return portrait(data.who) if data.has("who") else null


static func icon(icon_name: String) -> Texture2D:
	return _load(ICONS % icon_name)


## Biểu tượng theo loại của mảnh.
static func kind_icon(kind: String) -> Texture2D:
	return icon(KIND_ICONS.get(kind, "evidence"))


# Giấy tờ có chữ thì có thêm bản cho từng thứ tiếng, tên tệp kết thúc bằng "_en"; không có thì dùng bản chung.
static func _load_translated(pattern: String, id: String) -> Texture2D:
	var picture := _load(pattern % ("%s_%s" % [id, TranslationServer.get_locale().left(2)]))
	return picture if picture else _load(pattern % id)


static func _load(path: String) -> Texture2D:
	return load(path) as Texture2D if ResourceLoader.exists(path) else null
