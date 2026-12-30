## Một lời bênh trong cảnh vạch mặt: ai nói gì, và mỗi bằng chứng Poirot chìa ra thì được đáp lại thế nào.
## Người vô tội thì không bằng chứng nào thắng được lời bênh; chỉ hung thủ mới bị dồn tới cùng.
class_name Objection
extends RefCounted

var _data: Dictionary


func _init(data: Dictionary) -> void:
	_data = data


## Lời người ta nói, dạng viết tắt như trong hồ sơ. Rỗng nếu câu ấy đã được nói ngay trước đó.
func lines() -> Array:
	return _data.get("lines", [])


## True khi có bằng chứng thắng được lời bênh này.
func can_be_answered() -> bool:
	return not _data.get("accept", []).is_empty()


## True khi mảnh này thắng được lời bênh.
func is_answered_by(piece_id: String) -> bool:
	return _data.get("accept", []).has(piece_id)


## Lời trong phòng đáp lại khi Poirot chìa mảnh này ra.
func reply_to(piece_id: String) -> Array:
	if is_answered_by(piece_id):
		return _data.reply
	if can_be_answered():
		return [_data.wrong]
	for pieces: String in _data.get("replies", {}):
		if piece_id in pieces.split("|"):
			return _data.replies[pieces]
	return _data.otherwise


## Câu hỏi và lời gợi ý riêng khi chọn bằng chứng; rỗng thì dùng câu chung của hồ sơ.
func ask() -> String:
	return _data.get("ask", "")


func hint() -> String:
	return _data.get("hint", "")
