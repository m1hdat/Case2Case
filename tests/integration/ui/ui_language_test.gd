## Bản tiếng Anh: mọi chữ hiện trong game đều có câu dịch, giữ đúng chỗ điền, không sót chữ Việt. Bản tiếng Việt thì giữ nguyên câu gốc.
## Thêm chữ mới thì chạy "python src/data/source/collect_text.py en" rồi dịch các câu còn trống.
extends MiniTest

const TABLES: PackedStringArray = ["res://src/ui/en.po", "res://src/data/en.po"]
const DATA_FOLDER := "res://src/data"
const CODE_FOLDER := "res://src"
const HOUSE := "res://src/levels/gorston_hall.tscn"
## Tên thứ tiếng thì viết bằng chính thứ tiếng ấy.
const OWN_NAMES: PackedStringArray = ["Tiếng Việt", "English"]
## Thoại phải nằm gọn trong khung thoại.
const LONGEST_LINE := 150
const VIETNAMESE := "[ăâđêôơưĂÂĐÊÔƠƯàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵÀÁẢÃẠẰẮẲẴẶẦẤẨẪẬÈÉẺẼẸỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌỒỐỔỖỘỜỚỞỠỢÙÚỦŨỤỪỨỬỮỰỲÝỶỸỴ]"


func _table() -> Dictionary[String, String]:
	var table: Dictionary[String, String] = {}
	for path in TABLES:
		var translation := load(path) as Translation
		for message in translation.get_message_list():
			table[message] = translation.get_message(message)
	return table


func _files(folder: String, extension: String) -> PackedStringArray:
	var found := PackedStringArray()
	for entry in ResourceLoader.list_directory(folder) if extension != "json" else DirAccess.get_files_at(folder) + PackedStringArray(Array(DirAccess.get_directories_at(folder)).map(func(name: String) -> String: return name + "/")):
		if entry.ends_with("/"):
			found.append_array(_files(folder.path_join(entry.trim_suffix("/")), extension))
		elif entry.get_extension() == extension:
			found.append(folder.path_join(entry))
	return found


func _strings_in(value: Variant) -> PackedStringArray:
	var found := PackedStringArray()
	if value is Dictionary:
		for key: Variant in value:
			found.append_array(_strings_in(value[key]))
	elif value is Array:
		for part: Variant in value:
			found.append_array(_strings_in(part))
	elif value is String:
		found.append(value)
	return found


func _matches(text: String, pattern: String) -> PackedStringArray:
	var found := PackedStringArray()
	for hit in RegEx.create_from_string(pattern).search_all(text):
		found.append(hit.get_string(hit.get_group_count()))
	return found


func test_every_line_of_the_cases_has_an_english_version() -> void:
	var table := _table()
	var count := 0
	for path in _files(DATA_FOLDER, "json"):
		for text in _strings_in(JSON.parse_string(FileAccess.get_file_as_string(path))):
			if not _matches(text, VIETNAMESE).is_empty():
				count += 1
				expect(table.has(text), "%s: chưa dịch \"%s\"" % [path.get_file(), text.left(60)])
	expect(count > 900, "chỉ dò được %d câu, cách dò đã hỏng" % count)


func test_every_word_of_the_interface_has_an_english_version() -> void:
	var table := _table()
	var count := 0
	for path in _files(CODE_FOLDER, "tscn"):
		for text in _matches(FileAccess.get_file_as_string(path), "(?m)^text = \"(.*)\"$"):
			if text.strip_edges() and not OWN_NAMES.has(text):
				count += 1
				expect(table.has(text), "%s: chưa dịch \"%s\"" % [path.get_file(), text])
	for path in _files(CODE_FOLDER, "gd"):
		for text in _matches(FileAccess.get_file_as_string(path), "\\btr\\(\"([^\"]*)\"\\)"):
			count += 1
			expect(table.has(text), "%s: chưa dịch \"%s\"" % [path.get_file(), text])
	expect(count > 80, "chỉ dò được %d chữ, cách dò đã hỏng" % count)


func test_every_english_line_is_complete() -> void:
	var table := _table()
	for text in table:
		var english := table[text]
		expect(not english.is_empty(), "câu trống: " + text.left(60))
		expect(_matches(english, VIETNAMESE.replace("é", "").replace("É", "")).is_empty(), "còn chữ Việt: " + english.left(60))
		var gaps := "\\{\\w+\\}|%[ds]"
		expect_equal(_matches(english, gaps), _matches(text, gaps), "lệch chỗ điền: " + english.left(60))


func test_every_spoken_line_fits_the_dialogue_box_in_english() -> void:
	var table := _table()
	for act: Dictionary in CaseFile.load_from("res://src/data/case_01").talks.values():
		for talk: Dictionary in act.values():
			for entry: Dictionary in talk.get("topics", []) + talk.get("press", []):
				for line in CaseLine.read_all(entry.lines, ""):
					var english: String = table.get(line.text, line.text)
					expect(english.length() <= LONGEST_LINE, "%d ký tự: %s" % [english.length(), english])


func test_switching_language_changes_the_words_and_back_again() -> void:
	var before := TranslationServer.get_locale()
	TranslationServer.set_locale("en")
	var english := TranslationServer.translate(&"Manh mối")
	TranslationServer.set_locale("vi")
	var vietnamese := TranslationServer.translate(&"Manh mối")
	TranslationServer.set_locale(before)
	expect_equal(String(english), "Clues", "tiếng Anh")
	expect_equal(String(vietnamese), "Manh mối", "tiếng Việt giữ câu gốc, không rơi về tiếng Anh")


func test_papers_with_words_have_an_english_copy() -> void:
	var file := CaseFile.load_from("res://src/data/case_01")
	var before := TranslationServer.get_locale()
	for language: String in ["vi", "en"]:
		TranslationServer.set_locale(language)
		for id: String in ["ev_telegram", "ev_exchange", "ev_station_call"]:
			expect_equal(CaseArt.piece(file, id).resource_path.contains("_en."), language == "en", "%s bằng tiếng %s" % [id, language])
		expect_equal(CaseArt.story("telegram").resource_path.contains("_en."), language == "en", "tranh bức điện bằng tiếng " + language)
	TranslationServer.set_locale(before)
