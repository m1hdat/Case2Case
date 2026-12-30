## Tệp âm thanh thật: mọi tiếng được gọi tên đều có tệp, và bảng trộn không trỏ vào chỗ trống.
extends MiniTest

const MIX := "res://src/config/sound_mix.tres"
const CLIPS := "res://src/audio/clips"
const CODE := "res://src"
const SURFACES: PackedStringArray = ["wood", "carpet", "stone", "grass", "gravel"]
const STEP_VARIANTS := 4
## Tiếng có độ to đổi theo chỗ đứng, chỉnh ở Ambience chứ không ở bảng trộn.
const LEVELLED_ELSEWHERE: PackedStringArray = ["wind"]


func _has_clip(event: String) -> bool:
	return Array(Sounds.CLIP_PATHS).any(func(pattern: String) -> bool: return ResourceLoader.exists(pattern % event))


# Mọi tệp có đuôi này dưới một thư mục.
func _files(folder: String, extension: String) -> PackedStringArray:
	var found := PackedStringArray()
	for entry in DirAccess.get_files_at(folder):
		if entry.get_extension() == extension:
			found.append(folder.path_join(entry))
	for inner in DirAccess.get_directories_at(folder):
		found.append_array(_files(folder.path_join(inner), extension))
	return found


# Gom giá trị của các khoá này ở mọi tầng của một tệp JSON.
func _collect(value: Variant, keys: PackedStringArray, into: Dictionary) -> void:
	if value is Dictionary:
		for key: String in value:
			if keys.has(key) and value[key] is String and value[key]:
				into[value[key]] = true
			_collect(value[key], keys, into)
	elif value is Array:
		# Lời dẫn: ["N", chữ, tên tiếng].
		if value.size() > 2 and value[0] is String and value[0] == "N" and value[2]:
			into[value[2]] = true
		for item: Variant in value:
			_collect(item, keys, into)


func test_every_sound_named_in_code_has_a_clip() -> void:
	var pattern := RegEx.create_from_string("Sounds\\.\\w+\\(&\"(\\w+)\"")
	var count := 0
	for path in _files(CODE, "gd"):
		for hit in pattern.search_all(FileAccess.get_file_as_string(path)):
			count += 1
			expect(_has_clip(hit.get_string(1)), "%s gọi tiếng \"%s\" mà không có tệp" % [path.get_file(), hit.get_string(1)])
	expect(count > 20, "chỉ tìm thấy %d lời gọi, cách dò đã hỏng" % count)


func test_every_sound_named_in_scenes_has_a_clip() -> void:
	var pattern := RegEx.create_from_string("event = &\"(\\w+)\"")
	var count := 0
	for path in _files(CODE, "tscn"):
		for hit in pattern.search_all(FileAccess.get_file_as_string(path)):
			count += 1
			expect(_has_clip(hit.get_string(1)), "%s đặt tiếng \"%s\" mà không có tệp" % [path.get_file(), hit.get_string(1)])
	expect(count >= 3, "chỉ tìm thấy %d chỗ, cách dò đã hỏng" % count)


func test_every_sound_named_in_case_data_has_a_clip() -> void:
	var events := {}
	for path in _files("res://src/data", "json"):
		# rooms.json chỉ có tên phòng; phòng nhạc trong nhà có mã là "music".
		if path.get_file() == "rooms.json":
			continue
		_collect(JSON.parse_string(FileAccess.get_file_as_string(path)), ["sound", "music", "picture_music"], events)
	expect(events.size() > 5, "chỉ tìm thấy %d tiếng, cách dò đã hỏng" % events.size())
	for event: String in events:
		expect(_has_clip(event), "dữ liệu gọi tiếng \"%s\" mà không có tệp" % event)


func test_every_floor_has_all_step_clips() -> void:
	for surface in SURFACES:
		for i in STEP_VARIANTS:
			expect(_has_clip("step_%s_%d" % [surface, i + 1]), "thiếu tiếng bước chân %s %d" % [surface, i + 1])


func test_mix_rows_all_point_to_clips() -> void:
	var mix := load(MIX) as SoundMix
	expect(mix != null and not mix.levels_db.is_empty(), "đọc được bảng trộn")
	for event in mix.levels_db:
		expect(_has_clip(event) or _has_clip(event + "_1"), "bảng trộn có \"%s\" mà không có tệp" % event)
		expect(mix.levels_db[event] <= 0.0, "\"%s\" bị đẩy to hơn tệp gốc, dễ vỡ tiếng" % event)
	for event in mix.loops:
		expect(ResourceLoader.exists(Sounds.CLIP_PATHS[0] % event), "tiếng lặp \"%s\" phải là tệp ogg" % event)


func test_every_clip_is_in_the_mix() -> void:
	var mix := load(MIX) as SoundMix
	for entry in ResourceLoader.list_directory(CLIPS):
		var event := entry.get_basename()
		if LEVELLED_ELSEWHERE.has(event):
			continue
		var family := event.substr(0, event.rfind("_")) if event.substr(event.rfind("_") + 1).is_valid_int() else event
		expect(mix.levels_db.has(StringName(event)) or mix.levels_db.has(StringName(family)), "\"%s\" chưa có độ to trong bảng trộn" % event)
