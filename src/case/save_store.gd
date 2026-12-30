## Đọc và ghi một tệp lưu duy nhất. Ghi ra tệp tạm rồi mới đổi tên, để tắt máy giữa chừng cũng không hỏng.
class_name SaveStore
extends RefCounted

const VERSION := 1

var _path: String


func _init(path: String = "user://case01_save.json") -> void:
	_path = path


func has_save() -> bool:
	return FileAccess.file_exists(_path)


## Ghi dữ liệu. Trả về false nếu máy không ghi được.
func write(data: Dictionary) -> bool:
	var temporary := _path + ".tmp"
	var stream := FileAccess.open(temporary, FileAccess.WRITE)
	if stream == null:
		return false
	var stored := stream.store_string(JSON.stringify({"version": VERSION, "data": data}))
	stream.close()
	return stored and DirAccess.rename_absolute(temporary, _path) == OK


## Đọc dữ liệu đã lưu; rỗng nếu chưa có hoặc tệp hỏng.
func read() -> Dictionary:
	if not has_save():
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(_path)) != OK or not json.data is Dictionary:
		return {}
	var content: Dictionary = json.data
	if int(content.get("version", 0)) != VERSION or not content.get("data") is Dictionary:
		return {}
	return content.data


func erase() -> void:
	if has_save():
		DirAccess.remove_absolute(_path)
