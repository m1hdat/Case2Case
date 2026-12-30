## Chơi lại từ một chương, bắt đầu lại, và những con số cuối vụ; thử trên một hồ sơ giả thật nhỏ.
extends MiniTest


func _make() -> CaseProgress:
	var file := CaseFile.new()
	file.rules = {"max_open_questions": 3, "credibility": 3, "culprit": "b"}
	file.people = {"a": {"name": "A"}, "b": {"name": "B"}}
	file.evidence = {
		"e1": {"kind": "object", "name": "E1", "text": "", "about": ["a"]},
		"e2": {"kind": "place", "name": "E2", "text": "", "about": ["a", "b"]},
		"word": {"kind": "testimony", "name": "Lời", "text": "", "who": "a"},
		"both": {"kind": "derived", "name": "Ghép", "from": ["e1", "e2"], "text": ""},
	}
	file.acts = [
		{"id": "one"},
		{"id": "two", "people": [{"person": "a", "zone": "hall", "not": ["word"]}, {"person": "a", "zone": "study", "needs": ["word"]}]},
		{"id": "three"},
	]
	file.finale = {"steps": []}
	return CaseProgress.new(file)


# Đi hết chương một và hai, đang ở chương ba.
func _played() -> CaseProgress:
	var progress := _make()
	progress.start_act(0)
	progress.learn("e1")
	progress.start_act(1)
	progress.learn("e2")
	progress.start_act(2)
	progress.learn("word")
	return progress


func test_rewind_restores_what_was_known_when_the_chapter_began() -> void:
	var progress := _played()
	progress.rewind_to(1)
	expect_equal(progress.act_index, 1, "về đúng chương hai")
	expect(progress.knows("e1"), "điều tìm ra trước chương hai vẫn còn")
	expect(not progress.knows("e2") and not progress.knows("word"), "điều tìm ra từ chương hai trở đi thì quên")


func test_rewind_keeps_later_chapters_open() -> void:
	var progress := _played()
	progress.rewind_to(0)
	expect(progress.can_rewind_to(2), "đã tới chương ba một lần thì vẫn mở được")


func test_chapter_never_reached_cannot_be_opened() -> void:
	var progress := _make()
	progress.start_act(0)
	expect(progress.can_rewind_to(0), "chương đang chơi thì được")
	expect(not progress.can_rewind_to(1), "chương chưa tới thì không")


func test_rewind_refills_credibility() -> void:
	var progress := _played()
	progress.lose_credibility()
	progress.rewind_to(1)
	expect_equal(progress.credibility, 3, "uy tín đầy lại")


func test_restart_forgets_everything_but_keeps_reached_chapters() -> void:
	var progress := _played()
	progress.lose_credibility()
	progress.fail_accusation()
	progress.is_finished = true
	progress.restart()
	expect(not progress.knows("e1"), "sổ tay trống")
	expect_equal(progress.act_index, 0, "về chương đầu")
	expect_equal([progress.slip_count, progress.wrong_accusation_count], [0, 0], "đếm lại từ đầu")
	expect(progress.can_rewind_to(2) and progress.is_finished, "chương đã mở và dấu đã phá án thì giữ")


func test_finished_case_at_the_last_chapter_has_nothing_left_to_continue() -> void:
	var progress := _played()
	expect(progress.has_more(), "chưa phá án thì còn chơi tiếp")
	progress.is_finished = true
	expect(not progress.has_more(), "đã xong và đang ở chương cuối")
	progress.rewind_to(1)
	expect(progress.has_more(), "chơi lại chương hai thì lại có chỗ dở dang")


func test_saved_game_keeps_chapters_and_counts() -> void:
	var progress := _played()
	progress.lose_credibility()
	progress.fail_accusation()
	progress.is_finished = true
	var copy := CaseProgress.new(progress.file)
	# Qua JSON như lúc ghi ra tệp thật: số thành số thực, khoá thành chữ.
	expect(copy.from_dict(JSON.parse_string(JSON.stringify(progress.to_dict()))), "đọc lại được")
	expect_equal([copy.slip_count, copy.wrong_accusation_count, copy.is_finished], [1, 1, true], "số lần sai và dấu đã phá án")
	copy.rewind_to(1)
	expect(copy.knows("e1") and not copy.knows("e2"), "chương hai mở lại đúng như lúc bắt đầu")


func test_save_without_chapters_still_loads() -> void:
	var data := _played().to_dict()
	for key: String in ["chapters", "finished", "slips", "accusations"]:
		data.erase(key)
	var copy := _make()
	expect(copy.from_dict(data), "bản lưu cũ vẫn đọc được")
	expect(not copy.can_rewind_to(0) and not copy.is_finished, "chỉ là chưa chơi lại từng chương được")


func test_damaged_chapter_in_a_save_is_dropped() -> void:
	var data := _played().to_dict()
	data.chapters = {"one": {"act": "one"}, "two": "hỏng", "nowhere": {"act": "nowhere", "known": []}, "three": data.chapters.three}
	var copy := _make()
	expect(copy.from_dict(data), "ván vẫn đọc được")
	expect_equal([copy.can_rewind_to(0), copy.can_rewind_to(1), copy.can_rewind_to(2)], [false, false, true], "chỉ giữ chương còn nguyên")


func test_pieces_found_leaves_out_what_poirot_joined_himself() -> void:
	var progress := _make()
	progress.start_act(0)
	progress.learn_all(["e1", "e2"])
	expect(progress.knows("both"), "đủ hai nửa thì tự ghép")
	expect_equal(progress.pieces_found(), Vector2i(2, 3), "chỉ đếm manh mối và lời khai")


func test_pieces_about_a_person_lists_only_what_is_known() -> void:
	var progress := _make()
	progress.start_act(0)
	progress.learn("e2")
	expect_equal(progress.pieces_about("a"), ["e2"] as Array[String], "e1 chưa tìm ra thì chưa hiện")
	expect_equal(progress.pieces_about("b"), ["e2"] as Array[String], "một mảnh có thể dính tới hai người")


func test_zone_of_a_person_follows_what_has_happened() -> void:
	var progress := _make()
	progress.start_act(1)
	expect_equal(progress.zone_of("a"), &"hall", "chỗ đầu tiên")
	progress.learn("word")
	expect_equal(progress.zone_of("a"), &"study", "khai xong thì sang phòng khác")
	expect_equal(progress.zone_of("b"), &"", "không có mặt thì để trống")
