## Dữ liệu thật của CASE-01: không trỏ sai mã, và chơi được từ đầu tới cuối dù hỏi kỹ hay hỏi vội.
extends MiniTest

const FOLDER := "res://src/data/case_01"
## Ván lưu của bản milestone-02, ở đầu mỗi chương, của một người chơi kỹ và một người chơi vội.
const OLD_SAVES := "res://tests/integration/case/saves_milestone_02.json"


func test_case_data_has_no_dangling_ids() -> void:
	var file := CaseFile.load_from(FOLDER)
	expect(file != null, "đọc được hồ sơ")
	for line in file.problems():
		expect(false, line)


func test_every_question_matches_case_document() -> void:
	# Chép từ bảng ở CASE-01.md mục 6.
	var wanted := {"Q1": 3, "Q2": 3, "Q4": 1, "Q3": 4, "Q5": 6, "Q6": 4, "Q7": 4}
	var file := CaseFile.load_from(FOLDER)
	expect_equal(file.questions.size(), wanted.size(), "bảy câu hỏi")
	for id: String in wanted:
		expect_equal(file.questions[id].needs.size(), wanted[id], id)


func test_whole_case_can_be_solved_in_order() -> void:
	var file := CaseFile.load_from(FOLDER)
	var progress := CaseProgress.new(file)
	for index in file.acts.size():
		_begin(progress, index)
		if progress.act().kind != "play":
			continue
		_play(progress)
		expect(progress.is_act_done(), "chương %s kẹt ở mục tiêu: %s" % [progress.act().id, progress.objective().get("text", "")])
		expect(progress.objective().is_empty(), "chương %s còn mục tiêu chưa xong: %s" % [progress.act().id, progress.objective().get("text", "")])
	_expect_solved(progress, "người chơi kỹ")


func test_hurried_player_can_still_solve_everything() -> void:
	# Chỉ làm đúng những việc mà phần kết của mỗi chương đòi hỏi, bỏ qua mọi thứ khác.
	var file := CaseFile.load_from(FOLDER)
	var progress := CaseProgress.new(file)
	for index in file.acts.size():
		_begin(progress, index)
		if progress.act().kind != "play":
			continue
		_play(progress, _needed_by(file, progress.act().end))
		expect(progress.is_act_done(), "người chơi vội kẹt ở %s: %s" % [progress.act().id, progress.objective().get("text", "")])
	_expect_solved(progress, "người chơi vội")


func test_saves_of_the_older_build_can_be_finished() -> void:
	var saves: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OLD_SAVES))
	expect(saves.size() >= 8, "đọc được ván cũ")
	for label: String in saves:
		var file := CaseFile.load_from(FOLDER)
		var progress := CaseProgress.new(file)
		expect(progress.from_dict(saves[label]), "nạp được ván cũ: " + label)
		for index in range(progress.act_index, file.acts.size()):
			if index > progress.act_index:
				_begin(progress, index)
			if progress.act().kind == "play":
				_play(progress)
				expect(progress.is_act_done(), "ván cũ (%s) kẹt ở %s: %s" % [label, progress.act().id, progress.objective().get("text", "")])
		_expect_solved(progress, "ván cũ (%s)" % label)


func test_everyone_who_speaks_or_can_be_accused_is_in_the_last_room() -> void:
	var file := CaseFile.load_from(FOLDER)
	var act: Dictionary = file.acts[file.acts.find_custom(func(each: Dictionary) -> bool: return each.kind == "finale")]
	var present: Array = act.people.map(func(place: Dictionary) -> String: return place.person)
	var lines := file.finale_lines()
	for line in CaseLine.read_all(lines):
		expect(line.who in ["", CaseLine.POIROT] or present.has(line.who), "%s nói mà không có mặt: %s" % [line.who, line.text])
	for id: String in file.finale.suspects:
		expect(present.has(id), "%s có thể bị buộc tội mà không có mặt" % id)


func test_lines_fit_the_dialogue_box() -> void:
	var file := CaseFile.load_from(FOLDER)
	var lines := file.finale_lines()
	for clue: Dictionary in file.clues.values():
		lines += clue.lines
	for act: Dictionary in file.acts:
		for event: Dictionary in act.get("events", []):
			lines += event.lines
	for act_id: String in file.talks:
		for person: Dictionary in file.talks[act_id].values():
			lines += person.get("greeting", []) + person.get("again", [])
			for entry: Dictionary in person.get("topics", []) + person.get("press", []):
				lines += entry.lines + entry.get("wrong", [])
	for line in CaseLine.read_all(lines):
		expect(line.text.length() <= 150, "quá dài (%d): %s" % [line.text.length(), line.text])


# Vào một chương: nhận những gì tranh mở chương cho biết.
func _begin(progress: CaseProgress, index: int) -> void:
	progress.start_act(index)
	for picture: Dictionary in progress.act().get("pictures", []):
		progress.learn_all(picture.get("gives", []))


# Làm mọi việc đang làm được cho tới khi không còn gì mới. "wanted" khác rỗng thì chỉ làm việc nào cho ra mã trong đó.
func _play(progress: CaseProgress, wanted: Dictionary = {}) -> void:
	var is_wanted := func(ids: Array) -> bool:
		return wanted.is_empty() or ids.any(func(id: String) -> bool: return wanted.has(id))
	var before := -1
	while progress.to_dict().known.size() != before:
		before = progress.to_dict().known.size()
		var act := progress.act()
		progress.learn_all(act.get("visits", {}).values())
		for place: Dictionary in act.people:
			if not progress.allows(place):
				continue
			var talk := progress.talk_of(place.person)
			expect(not talk.is_empty(), "%s có mặt ở %s mà không có lời thoại" % [place.person, act.id])
			if is_wanted.call(talk.get("greeting_gives", [])):
				progress.learn_all(talk.get("greeting_gives", []))
			for topic in progress.topics_of(place.person):
				if not topic.get("gives", []).has(act.end[0]) and is_wanted.call(topic.get("gives", [])):
					progress.learn_all(topic.get("gives", []))
			for press in progress.open_presses(place.person):
				if is_wanted.call(press.gives):
					progress.present(press, press.accept.filter(progress.knows)[0])
		for id: String in progress.file.clues:
			var clue: Dictionary = progress.file.clues[id]
			if clue.acts.has(act.id) and progress.allows(clue) and is_wanted.call(clue.get("gives", [])):
				progress.learn_all(clue.get("gives", []))
		for event: Dictionary in act.get("events", []):
			if progress.allows(event):
				progress.learn_all(event.gives)
		# Đồ vật đặt sẵn trong nhà (chìa khoá), cầm lên là xem được.
		for item: Dictionary in progress.file.items.values():
			if is_wanted.call(item.get("gives", [])):
				progress.learn_all(item.get("gives", []))
		for id in progress.open_questions():
			var question: Dictionary = progress.file.questions[id]
			if progress.knows_all(question.needs) and is_wanted.call([id]):
				progress.conclude(id, question.options.find_custom(func(option: Dictionary) -> bool: return option.get("right", false)))
	# Việc cuối cùng của chương: báo lại với đại tá, chỉ hiện ra khi đã đủ manh mối.
	for topic in progress.topics_of("johnson"):
		if topic.get("gives", []).has(progress.act().end[0]):
			progress.learn_all(topic.gives)


# Mọi mã mà những đích này đòi hỏi, lần ngược qua mọi nguồn của cả vụ án.
func _needed_by(file: CaseFile, goals: Array) -> Dictionary:
	var sources: Array = file.clues.values() + file.items.values()
	for act: Dictionary in file.acts:
		sources += act.get("events", [])
	for talk: Dictionary in file.talks.values():
		for person: Dictionary in talk.values():
			sources += person.get("topics", []) + person.get("press", [])
	var needed := {}
	var waiting: Array = goals.duplicate()
	while not waiting.is_empty():
		var condition: String = waiting.pop_back()
		var id := condition.get_slice("|", 0)
		if condition.begins_with("!") or needed.has(id):
			continue
		needed[id] = true
		var question: Dictionary = file.questions.get(id, {})
		waiting += file.evidence.get(id, {}).get("from", []) + question.get("opens", []) + question.get("needs", [])
		for source: Dictionary in sources:
			if source.get("gives", []).has(id):
				waiting += source.get("needs", []) + source.get("accept", []).slice(0, 1) + ([source.claim] if source.has("claim") else [])
	return needed


func _expect_solved(progress: CaseProgress, label: String) -> void:
	for id: String in progress.file.questions:
		expect(progress.knows(id), "%s: %s chưa giải được" % [label, id])
	for step: Dictionary in progress.file.finale.steps:
		expect(step.get("kind", "") == "suspect" or step.accept.any(progress.knows), "%s: thiếu mảnh cho bước %s" % [label, step.id])
	for objection: Dictionary in progress.file.finale.trials[progress.file.rules.culprit].objections:
		expect(objection.accept.any(progress.knows), "%s: thiếu mảnh để đáp \"%s\"" % [label, objection.ask])


func test_wrong_accusation_resumes_at_the_accusation() -> void:
	var file := CaseFile.load_from(FOLDER)
	var progress := CaseProgress.new(file)
	progress.start_act(file.acts.find_custom(func(each: Dictionary) -> bool: return each.kind == "finale"))
	expect(progress.is_finale_fresh(), "chưa qua bước nào thì phải mở đầu lại")
	progress.pass_finale_step("time")
	progress.pass_finale_step("scream")
	progress.lose_credibility()
	progress.restore_checkpoint()
	expect(progress.has_passed_finale_step("scream") and not progress.has_passed_finale_step("door"), "nối lại đúng bước đang dở")
	expect(progress.credibility == int(file.rules.credibility), "uy tín đầy lại")
	var loaded := CaseProgress.new(file)
	expect(loaded.from_dict(JSON.parse_string(JSON.stringify(progress.to_dict()))), "nạp lại được")
	expect(loaded.has_passed_finale_step("scream") and not loaded.is_finale_fresh(), "thoát ra giữa cảnh vẫn nhớ các bước đã qua")
