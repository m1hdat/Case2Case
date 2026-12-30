## Các dạng viết tắt của một câu thoại trong JSON.
extends MiniTest


func test_read_plain_text_is_poirot_thinking() -> void:
	var line := CaseLine.read("Lạ thật.")
	expect_equal(line.who, CaseLine.POIROT, "người")
	expect(line.is_thought, "nghĩ thầm")
	expect_equal(line.text, "Lạ thật.", "chữ")


func test_read_poirot_line_is_spoken_unless_marked() -> void:
	expect(not CaseLine.read(["P", "Xin chào."]).is_thought, "nói ra")
	expect(CaseLine.read(["P", "Xin chào.", "thought"]).is_thought, "nghĩ thầm")


func test_read_face_only_belongs_to_the_person_facing_poirot() -> void:
	var line := CaseLine.read(["angry", "Vô lý!"], "george")
	expect_equal([line.who, line.face, line.is_thought], ["george", "angry", false], "người và nét mặt")


func test_read_named_face_belongs_to_that_person() -> void:
	var line := CaseLine.read(["sugden:calm", "Thưa đại tá."], "george")
	expect_equal([line.who, line.face], ["sugden", "calm"], "người chen vào")


func test_read_narration_has_no_speaker_but_may_have_sound() -> void:
	var line := CaseLine.read(["N", "Có thứ gì rơi xuống.", "thud"])
	expect_equal([line.who, line.sound], ["", &"thud"], "lời dẫn")
	expect_equal(CaseLine.read(["N", "Im lặng."]).sound, &"", "không có tiếng")


func test_read_dictionary_without_speaker_is_a_thought_with_sound() -> void:
	var thought := CaseLine.read({"sound": "poirot_scream", "text": "Và hét."})
	expect_equal([thought.who, thought.is_thought, thought.sound], ["poirot", true, &"poirot_scream"], "suy nghĩ kèm tiếng")
	var spoken := CaseLine.read({"who": "sugden", "face": "calm", "text": "Ông đã hét chưa?"})
	expect_equal([spoken.who, spoken.face, spoken.is_thought], ["sugden", "calm", false], "người khác nói")


func test_read_fills_blanks_with_values() -> void:
	expect_equal(CaseLine.read(["N", "{name} đứng sững."], "", {"name": "Harry"}).text, "Harry đứng sững.", "thay tên")


func test_read_all_keeps_order() -> void:
	var lines := CaseLine.read_all([["P", "Một."], ["calm", "Hai."], "Ba."], "lydia")
	expect_equal(lines.map(func(line: CaseLine) -> String: return line.text), ["Một.", "Hai.", "Ba."], "đúng thứ tự")
