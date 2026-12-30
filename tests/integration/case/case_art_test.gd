## Tranh ảnh của CASE-01: mọi thứ dữ liệu nhắc tới đều có tranh thật, không rơi về hình thay thế.
extends MiniTest

const FOLDER := "res://src/data/case_01"
## Loại mảnh phải có ảnh riêng; suy nghĩ và lời khai được dùng biểu tượng hoặc chân dung.
const PICTURED_KINDS: PackedStringArray = ["place", "object", "document"]
## Chữ trên phim phải nằm gọn trong hai dòng của dải đen.
const LONGEST_CAPTION := 150
const LONGEST_NOTE := 90


# Mọi câu thoại của vụ án, đã đọc từ dạng viết tắt.
func _lines(file: CaseFile) -> Array[CaseLine]:
	var lines: Array[CaseLine] = []
	for act_id: String in file.talks:
		for person_id: String in file.talks[act_id]:
			var talk: Dictionary = file.talks[act_id][person_id]
			lines += CaseLine.read_all(talk.get("greeting", []) + talk.get("again", []), person_id)
			for entry: Dictionary in talk.get("topics", []) + talk.get("press", []):
				lines += CaseLine.read_all(entry.lines + entry.get("wrong", []), person_id)
	for id: String in file.clues:
		lines += CaseLine.read_all(file.clues[id].get("lines", []))
	for act: Dictionary in file.acts:
		for event: Dictionary in act.get("events", []):
			lines += CaseLine.read_all(event.get("lines", []))
	lines += CaseLine.read_all(file.finale_lines())
	return lines


func test_every_story_picture_exists() -> void:
	for act: Dictionary in CaseFile.load_from(FOLDER).acts:
		for picture: Dictionary in act.get("pictures", []):
			expect(CaseArt.story(picture.image) != null, "%s thiếu tranh \"%s\"" % [act.id, picture.image])


func test_every_film_shot_has_what_it_shows() -> void:
	var file := CaseFile.load_from(FOLDER)
	expect(not file.films.is_empty(), "có phim mở đầu")
	for film: String in file.films:
		for shot: Dictionary in file.films[film]:
			var where := "%s/%s" % [film, shot.id]
			if shot.has("picture"):
				expect(CaseArt.story(shot.picture) != null, "%s thiếu tranh \"%s\"" % [where, shot.picture])
			if shot.has("eye"):
				expect(shot.has("look") and shot.has("stand"), where + " thiếu hướng nhìn hoặc chỗ đứng")
			var people := {}
			for entry: Dictionary in shot.get("people", []):
				people[entry.id] = true
				expect(Figure.exists(entry.id), "%s: %s chưa có hình 3D" % [where, entry.id])
			for part: Dictionary in [shot] + shot.get("cues", []):
				expect((part.get("caption", "") as String).length() <= LONGEST_CAPTION, where + ": lời dẫn quá dài")
				for id: String in part.get("turn", {}):
					expect(people.has(id), "%s: %s không có mặt mà lại quay đầu" % [where, id])
			expect((shot.get("card", {}).get("note", "") as String).length() <= LONGEST_NOTE, where + ": thẻ giới thiệu quá dài")


func test_every_physical_piece_has_its_own_picture() -> void:
	var file := CaseFile.load_from(FOLDER)
	for id: String in file.evidence:
		if PICTURED_KINDS.has(file.evidence[id].kind):
			expect(ResourceLoader.exists(CaseArt.PIECES % id), "thiếu ảnh của " + id)


func test_every_close_up_named_in_data_exists() -> void:
	var file := CaseFile.load_from(FOLDER)
	for id: String in file.clues:
		if file.clues[id].has("picture"):
			expect(CaseArt.piece(file, file.clues[id].picture) != null, id + " thiếu ảnh " + file.clues[id].picture)
	for act_id: String in file.talks:
		for person_id: String in file.talks[act_id]:
			for topic: Dictionary in file.talks[act_id][person_id].get("topics", []):
				if topic.has("picture"):
					expect(CaseArt.piece(file, topic.picture) != null, "%s/%s thiếu ảnh %s" % [act_id, person_id, topic.picture])


func test_every_face_in_the_dialogue_is_painted() -> void:
	var lines := _lines(CaseFile.load_from(FOLDER))
	expect(lines.size() > 300, "chỉ đọc được %d câu, cách dò đã hỏng" % lines.size())
	for line in lines:
		if line.face:
			expect(ResourceLoader.exists(CaseArt.PORTRAITS % [line.who, line.face]), "%s không có nét mặt \"%s\": %s" % [line.who, line.face, line.text.left(40)])


func test_every_suspect_has_a_portrait() -> void:
	for id: String in CaseFile.load_from(FOLDER).finale.suspects:
		expect(CaseArt.portrait(id) != null, "thiếu chân dung " + id)


func test_every_inspected_item_has_a_model() -> void:
	var file := CaseFile.load_from(FOLDER)
	for id: String in file.items:
		expect(ResourceLoader.exists(InspectorView.MODELS % file.items[id].model), "thiếu mô hình của " + id)
