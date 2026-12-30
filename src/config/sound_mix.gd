## Bảng trộn âm: độ to của từng sự kiện và tiếng nào lặp vòng, chỉnh trong sound_mix.tres mà không cần sửa code.
class_name SoundMix
extends Resource

## Sự kiện -> độ to (dB). Tiếng có nhiều bản đánh số (step_wood_1, step_wood_2...) dùng chung dòng step_wood.
@export var levels_db: Dictionary[StringName, float] = {}
## Nhạc và tiếng nền: phát hết thì quay lại từ đầu.
@export var loops: Array[StringName] = []


## Độ to của một sự kiện; không có trong bảng thì giữ nguyên độ to của tệp.
func level_of(event: StringName) -> float:
	if levels_db.has(event):
		return levels_db[event]
	var name := String(event)
	var cut := name.rfind("_")
	if cut > 0 and name.substr(cut + 1).is_valid_int():
		return levels_db.get(StringName(name.substr(0, cut)), 0.0)
	return 0.0
