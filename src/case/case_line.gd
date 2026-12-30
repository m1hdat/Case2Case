## Một câu trong cảnh đối thoại hoặc cảnh khám, đọc từ dạng viết tắt trong JSON:
## ["P", chữ] Poirot nói, ["P", chữ, "thought"] Poirot nghĩ thầm, [nét mặt, chữ] người đối diện nói,
## ["người:nét mặt", chữ] người khác nói, ["N", chữ, âm thanh] lời dẫn, "chữ" suy nghĩ của Poirot.
class_name CaseLine
extends RefCounted

const POIROT := "poirot"

## Mã người nói; rỗng là lời dẫn.
var who := ""
## Nét mặt của người nói.
var face := ""
var text := ""
## Poirot nghĩ thầm, không nói ra.
var is_thought := false
## Sự kiện âm thanh phát cùng câu; rỗng là không có.
var sound := &""


## Đọc cả đoạn. "speaker" là người đối diện, "values" thay vào các chỗ {trống} trong câu.
static func read_all(raw: Array, speaker: String = "", values: Dictionary = {}) -> Array[CaseLine]:
	var lines: Array[CaseLine] = []
	for entry: Variant in raw:
		lines.append(read(entry, speaker, values))
	return lines


## Đọc một câu.
static func read(raw: Variant, speaker: String = "", values: Dictionary = {}) -> CaseLine:
	var line := CaseLine.new()
	if raw is Dictionary:
		line.who = raw.get("who", POIROT)
		line.face = raw.get("face", "")
		line.text = raw.text
		line.is_thought = not raw.has("who")
		line.sound = StringName(raw.get("sound", ""))
	elif raw is Array:
		line._read_short(raw, speaker)
	else:
		line.who = POIROT
		line.text = str(raw)
		line.is_thought = true
	# Dịch trước rồi mới điền chỗ trống, vì bản dịch tìm theo câu gốc còn nguyên {trống}.
	line.text = line.tr(line.text).format(values)
	return line


func _read_short(raw: Array, speaker: String) -> void:
	var voice: String = raw[0]
	var extra: String = raw[2] if raw.size() > 2 else ""
	text = raw[1]
	match voice:
		"P":
			who = POIROT
			is_thought = extra == "thought"
		"N":
			sound = StringName(extra)
		_:
			var parts := voice.split(":")
			who = parts[0] if parts.size() > 1 else speaker
			face = parts[-1]
