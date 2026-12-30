## Lựa chọn của người chơi, nhớ giữa các lần mở game.
class_name GameOptions
extends RefCounted

signal changed

const SECTION := "options"

## Các thứ tiếng chơi được.
const LANGUAGES: PackedStringArray = ["vi", "en"]
const KEYS: PackedStringArray = ["volume", "music", "text_scale", "look_speed", "reduce_motion", "language"]

## Âm lượng chung, 0 tới 1.
var volume := 0.85
## Riêng phần nhạc, 0 tới 1, nhân với âm lượng chung.
var music := 1.0
## Cỡ chữ so với mặc định.
var text_scale := 1.0
## Độ nhạy khi xoay góc nhìn.
var look_speed := 1.0
## Bỏ nhấp nhô khi đi và lướt máy quay.
var reduce_motion := false
## Mã thứ tiếng đang dùng.
var language := "vi"

var _path: String


func _init(path: String = "user://options.cfg") -> void:
	_path = path


## Đọc lựa chọn đã lưu; chưa có thì giữ mặc định.
func read() -> void:
	var stored := ConfigFile.new()
	if stored.load(_path) != OK:
		return
	volume = clampf(float(stored.get_value(SECTION, "volume", volume)), 0.0, 1.0)
	music = clampf(float(stored.get_value(SECTION, "music", music)), 0.0, 1.0)
	text_scale = clampf(float(stored.get_value(SECTION, "text_scale", text_scale)), 0.9, 1.3)
	look_speed = clampf(float(stored.get_value(SECTION, "look_speed", look_speed)), 0.5, 2.0)
	reduce_motion = bool(stored.get_value(SECTION, "reduce_motion", reduce_motion))
	var wanted := str(stored.get_value(SECTION, "language", language))
	language = wanted if LANGUAGES.has(wanted) else language


## Báo cho các phần khác và ghi xuống máy.
func apply() -> void:
	changed.emit()
	var stored := ConfigFile.new()
	for key in KEYS:
		stored.set_value(SECTION, key, get(key))
	stored.save(_path)
