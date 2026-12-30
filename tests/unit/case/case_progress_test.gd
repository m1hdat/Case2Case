## Luật của vụ án (CASE-01.md mục 6 và 8), thử trên một hồ sơ giả thật nhỏ.
extends MiniTest


func _make(max_open: int = 2, credibility: int = 3) -> CaseProgress:
	var file := CaseFile.new()
	file.rules = {"max_open_questions": max_open, "credibility": credibility, "culprit": "b"}
	file.people = {"a": {"name": "A"}, "b": {"name": "B"}}
	file.evidence = {
		"e1": {"kind": "object", "name": "E1", "text": ""},
		"e2": {"kind": "object", "name": "E2", "text": ""},
		"lie": {"kind": "testimony", "name": "Lời dối", "text": "", "who": "a", "broken_by": "truth"},
		"truth": {"kind": "testimony", "name": "Sự thật", "text": "", "who": "a"},
		"both": {"kind": "derived", "name": "Ghép", "from": ["e1", "e2"], "text": ""},
	}
	var options := [{"text": "sai"}, {"text": "đúng", "right": true}]
	file.questions = {
		"Q1": {"name": "Q1", "solved": "", "opens": ["e1"], "needs": ["e1", "e2"], "options": options, "hints": [{"text": "tìm e2", "until": "e2"}, {"text": "chung"}]},
		"Q2": {"name": "Q2", "solved": "", "opens": ["e1"], "needs": ["e2"], "options": options, "hints": [{"text": "x"}]},
		"Q3": {"name": "Q3", "solved": "", "opens": ["e1"], "needs": ["Q1"], "options": options, "hints": [{"text": "y"}]},
	}
	file.acts = [
		{"id": "one", "clock": ["22:00", "23:00"], "objectives": [{"text": "đầu", "done": ["e1", "e2"]}, {"text": "sau", "done": ["truth", "Q1"]}], "end": ["Q1"]},
		{"id": "two"},
	]
	file.talks = {"one": {"a": {"press": [{"id": "p", "claim": "lie", "accept": ["e2"], "gives": ["truth"]}]}}, "two": {}}
	var progress := CaseProgress.new(file)
	progress.start_act(0)
	return progress


func test_learn_same_id_twice_reports_only_first() -> void:
	var progress := _make()
	expect(progress.learn("e1"), "lần đầu phải là tin mới")
	expect(not progress.learn("e1"), "lần sau không còn mới")


func test_conditions_support_not_and_or() -> void:
	var progress := _make()
	progress.learn("e1")
	expect(progress.knows("e1|e2"), "a|b: biết một là đủ")
	expect(progress.knows("!e2"), "!mã: chưa biết")
	expect(not progress.knows_all(["e1", "e2"]), "thiếu e2 thì không đủ")


func test_derived_piece_appears_when_all_sources_known() -> void:
	var progress := _make()
	progress.learn("e1")
	expect(not progress.knows("both"), "mới có một nửa")
	progress.learn("e2")
	expect(progress.knows("both"), "đủ hai nửa thì tự ghép")


func test_open_questions_never_exceed_limit() -> void:
	var progress := _make(2)
	progress.learn("e1")
	expect_equal(progress.open_questions(), ["Q1", "Q2"] as Array[String], "tối đa hai câu mở")


func test_solving_question_frees_a_slot_for_the_next() -> void:
	var progress := _make(2)
	progress.learn_all(["e1", "e2"])
	expect(progress.conclude("Q1", 1), "kết luận đúng")
	expect_equal(progress.open_questions(), ["Q2", "Q3"] as Array[String], "câu thứ ba được mở")
	expect(progress.knows("Q1"), "câu đã giải thành một mảnh")


func test_wrong_conclusion_keeps_question_open() -> void:
	var progress := _make()
	progress.learn("e1")
	expect(not progress.conclude("Q1", 0), "kết luận sai")
	expect(progress.open_questions().has("Q1"), "câu hỏi vẫn mở")
	expect_equal(progress.credibility, 3, "suy luận sai không mất uy tín")


func test_fits_requires_exact_set_of_pieces() -> void:
	var progress := _make()
	expect(progress.fits("Q1", ["e2", "e1"]), "đủ và đúng, không kể thứ tự")
	expect(not progress.fits("Q1", ["e1"]), "thiếu một mảnh")
	expect(not progress.fits("Q1", ["e1", "e2", "lie"]), "thừa một mảnh")
	expect_equal(progress.count_right("Q1", ["e1", "lie"]), 1, "đếm mảnh đúng")


func test_present_wrong_piece_costs_one_credibility() -> void:
	var progress := _make()
	progress.learn_all(["lie", "e1", "e2"])
	var press: Dictionary = progress.open_presses("a")[0]
	expect(not progress.present(press, "e1"), "chìa sai")
	expect_equal(progress.credibility, 2, "mất một điểm")


func test_present_right_piece_breaks_the_claim() -> void:
	var progress := _make()
	progress.learn_all(["lie", "e2"])
	expect(progress.present(progress.open_presses("a")[0], "e2"), "chìa đúng")
	expect(progress.is_broken("lie"), "lời khai bị lật")
	expect(progress.open_presses("a").is_empty(), "không chất vấn lại nữa")
	expect_equal(progress.credibility, 3, "không mất uy tín")


func test_press_stays_hidden_until_poirot_holds_the_proof() -> void:
	var progress := _make()
	progress.learn("lie")
	expect(progress.open_presses("a").is_empty(), "chưa có bằng chứng thì chưa chất vấn")


func test_unasked_topic_of_an_earlier_act_stays_while_it_tells_something_new() -> void:
	var progress := _make()
	progress.file.talks = {
		"one": {"a": {"topics": [{"id": "old", "gives": ["e2"]}, {"id": "locked", "needs": ["lie"], "gives": ["e1"]}, {"id": "chat"}]}},
		"two": {"a": {"topics": [{"id": "now"}]}},
	}
	progress.start_act(1)
	var ids := func() -> Array: return progress.topics_of("a").map(func(topic: Dictionary) -> String: return topic.id)
	expect_equal(ids.call(), ["now", "old"], "câu bỏ sót còn hỏi được, câu tán gẫu và câu chưa đủ điều kiện thì không")
	progress.learn("e2")
	expect_equal(ids.call(), ["now"], "hết điều mới thì thôi")


func test_unfinished_press_of_an_earlier_act_can_still_be_made() -> void:
	var progress := _make()
	progress.learn_all(["lie", "e2"])
	progress.start_act(1)
	expect_equal(progress.open_presses("a").size(), 1, "lời khai dối ở chương trước vẫn chất vấn được")


func test_props_come_and_go_with_what_happened() -> void:
	var progress := _make()
	progress.file.acts[0].merge({"props": ["ball", "tree"], "props_after": {"e1": ["fallen"]}, "props_gone": {"e1": ["ball"]}})
	expect_equal(Array(progress.props()), ["ball", "tree"], "trước khi xảy ra chuyện")
	progress.learn("e1")
	expect_equal(Array(progress.props()), ["tree", "fallen"], "quả cầu rời chỗ cũ, nằm ở chỗ mới")


func test_losing_all_credibility_replays_from_checkpoint() -> void:
	var progress := _make(2, 2)
	progress.learn_all(["lie", "e2"])
	progress.save_checkpoint()
	progress.learn("e1")
	progress.lose_credibility()
	progress.lose_credibility()
	expect(progress.is_discredited(), "hết uy tín")
	progress.restore_checkpoint()
	expect(progress.knows("e2") and not progress.knows("e1"), "quay về đúng chặng")
	expect_equal(progress.credibility, 2, "uy tín đầy lại")


func test_clock_moves_with_progress_only() -> void:
	var progress := _make()
	expect_equal(progress.clock_minutes(), 22 * 60, "đầu chương")
	progress.learn_all(["e1", "e2"])
	expect_equal(progress.clock_minutes(), 22 * 60 + 30, "xong một nửa")


func test_objective_moves_to_next_when_done() -> void:
	var progress := _make()
	progress.learn("e1")
	expect_equal(progress.objective().text, "đầu", "còn thiếu e2")
	expect_equal(progress.objective_count(progress.objective()), 1, "được một nửa")
	progress.learn("e2")
	expect_equal(progress.objective().text, "sau", "sang mục tiêu sau")


func test_hint_prefers_missing_piece() -> void:
	var progress := _make()
	progress.learn("e1")
	expect_equal(progress.hint_for("Q1", 1), "tìm e2", "đang thiếu e2")
	progress.learn("e2")
	expect_equal(progress.hint_for("Q1", 1), "chung", "đủ mảnh thì xoay vòng")


func test_save_round_trip_keeps_progress() -> void:
	var progress := _make()
	progress.learn_all(["e1", "lie", "e2"])
	progress.conclude("Q2", 1)
	progress.lose_credibility()
	var data: Dictionary = JSON.parse_string(JSON.stringify(progress.to_dict()))
	var other := _make()
	expect(other.from_dict(data), "đọc lại được")
	expect_equal(other.pieces(), progress.pieces(), "đủ mảnh, đúng thứ tự")
	expect_equal(other.open_questions(), progress.open_questions(), "câu hỏi mở")
	expect_equal(other.credibility, 2, "uy tín")


func test_corrupt_save_is_rejected() -> void:
	var progress := _make()
	expect(not progress.from_dict({}), "rỗng")
	expect(not progress.from_dict({"act": "không có", "known": []}), "chương lạ")
	expect(not progress.from_dict({"act": "one", "known": "hỏng"}), "sai kiểu")


func test_save_with_unknown_ids_ignores_them() -> void:
	var progress := _make()
	expect(progress.from_dict({"act": "one", "known": ["e1", "mã cũ"], "open": ["Q9"]}), "vẫn đọc được")
	expect(not progress.knows("mã cũ"), "bỏ mã không còn trong hồ sơ")


func test_act_ends_only_when_condition_met() -> void:
	var progress := _make()
	progress.learn_all(["e1", "e2"])
	expect(not progress.is_act_done(), "chưa giải Q1")
	progress.conclude("Q1", 1)
	expect(progress.is_act_done(), "giải xong Q1")


func test_asked_topics_survive_a_save() -> void:
	var progress := _make()
	progress.mark_asked("a/hello")
	expect(progress.was_asked("a/hello"), "nhớ câu vừa hỏi")
	expect(not progress.was_asked("a/other"), "câu khác thì chưa hỏi")
	var other := _make()
	other.from_dict(JSON.parse_string(JSON.stringify(progress.to_dict())))
	expect(other.was_asked("a/hello"), "nạp lại vẫn nhớ")


func test_checkpoint_survives_a_save() -> void:
	var progress := _make()
	progress.learn("e1")
	progress.save_checkpoint()
	progress.learn("e2")
	var other := _make()
	other.from_dict(JSON.parse_string(JSON.stringify(progress.to_dict())))
	expect(other.knows("e2"), "đang ở chỗ mới nhất")
	other.restore_checkpoint()
	expect(other.knows("e1") and not other.knows("e2"), "vẫn quay về được chặng đã ghi trước khi lưu")


func test_starting_next_act_refills_credibility_and_keeps_pieces() -> void:
	var progress := _make()
	progress.learn("e1")
	progress.lose_credibility()
	progress.start_act(1)
	expect_equal(progress.credibility, 3, "uy tín đầy lại")
	expect(progress.knows("e1") and progress.knows("two"), "giữ manh mối, ghi nhận chương mới")


func test_allows_respects_needs_and_not() -> void:
	var progress := _make()
	var entry := {"needs": ["e1"], "not": ["e2"]}
	expect(not progress.allows(entry), "thiếu điều kiện")
	progress.learn("e1")
	expect(progress.allows(entry), "đủ điều kiện")
	progress.learn("e2")
	expect(not progress.allows(entry), "điều kiện loại trừ đã xảy ra")
