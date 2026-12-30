## Những gì Poirot đã biết và đã suy ra. Thuần logic: không chạm tới màn hình hay cảnh 3D, nên kiểm thử được.
## Luật: CASE-01.md mục 6 và 8.
class_name CaseProgress
extends RefCounted

## Phát khi có thêm một mã mới (vật chứng, lời khai, cờ).
signal learned(id: String)
signal question_opened(id: String)
signal question_solved(id: String)
signal credibility_changed(left: int)
signal act_started(act: Dictionary)

const KIND_DERIVED := "derived"

var file: CaseFile
var credibility: int = 0
var act_index: int = 0

# Giữ thứ tự tìm ra để sổ tay xếp theo dòng thời gian của người chơi.
var _known: Dictionary = {}
var _open: Array[String] = []
# Các câu Poirot đã hỏi ai, để danh sách đề tài đánh dấu lại.
var _asked: Dictionary = {}
var _checkpoint: Dictionary = {}
# Trạng thái lúc bắt đầu từng chương đã tới, để chơi lại từ chương ấy.
var _chapters: Dictionary = {}

## True khi đã đi hết vụ án ít nhất một lần.
var is_finished := false
## Số lần đưa ra bằng chứng không ăn thua, tính từ đầu ván.
var slip_count := 0
## Số lần chỉ nhầm người trong cảnh vạch mặt, tính từ đầu ván.
var wrong_accusation_count := 0


func _init(case_file: CaseFile) -> void:
	file = case_file
	credibility = int(file.rules.credibility)


# ---------------------------------------------------------------- manh mối

## True khi đã biết mã này. "!mã" là chưa biết; "a|b" là biết ít nhất một trong hai.
func knows(condition: String) -> bool:
	if condition.begins_with("!"):
		return not knows(condition.substr(1))
	for id in condition.split("|"):
		if _known.has(id):
			return true
	return false


## True khi mọi điều kiện đều đúng.
func knows_all(conditions: Array) -> bool:
	return conditions.all(knows)


## True khi một mục (đề tài, chỗ khám...) đang dùng được, theo "needs" và "not" của nó.
func allows(entry: Dictionary) -> bool:
	return knows_all(entry.get("needs", [])) and not entry.get("not", []).any(knows)


## Ghi nhận một mã. Trả về false nếu đã biết từ trước.
func learn(id: String) -> bool:
	if _known.has(id):
		return false
	_known[id] = true
	learned.emit(id)
	_join_pieces()
	_open_questions()
	return true


## Ghi nhận nhiều mã, trả về những mã mới.
func learn_all(ids: Array) -> Array[String]:
	var fresh: Array[String] = []
	for id: String in ids:
		if learn(id):
			fresh.append(id)
	return fresh


## Các mảnh ghi trong sổ tay theo thứ tự tìm ra, có thể lọc theo loại.
func pieces(kinds: Array = []) -> Array[String]:
	var result: Array[String] = []
	for id: String in _known:
		var piece := file.piece(id)
		if not piece.is_empty() and (kinds.is_empty() or kinds.has(piece.kind)):
			result.append(id)
	return result


## Các mảnh đã biết có dính tới một người (không kể lời người ấy tự khai), theo thứ tự tìm ra.
func pieces_about(person_id: String) -> Array[String]:
	return pieces().filter(func(id: String) -> bool: return file.piece(id).get("about", []).has(person_id))


## Khu nhà mà một người đang đứng ở chương này; rỗng nếu người ấy không có mặt.
func zone_of(person_id: String) -> StringName:
	for entry: Dictionary in act().get("people", []):
		if entry.person == person_id and allows(entry):
			return StringName(entry.zone)
	return &""


## True khi lời khai này đã bị lật.
func is_broken(id: String) -> bool:
	var piece := file.piece(id)
	return piece.has("broken_by") and knows(piece.broken_by)


# Mảnh ghép tự có khi đủ các lời khai lẻ (ví dụ năm cách tả tiếng thét).
func _join_pieces() -> void:
	for id: String in file.evidence:
		var from: Array = file.evidence[id].get("from", [])
		if not from.is_empty() and not _known.has(id) and knows_all(from):
			learn(id)


# ---------------------------------------------------------------- câu hỏi

## Các câu hỏi đang mở, tối đa bằng luật chơi.
func open_questions() -> Array[String]:
	return _open.duplicate()


## Số mảnh chọn đúng cho một câu hỏi.
func count_right(question_id: String, chosen: Array) -> int:
	var needs: Array = file.questions[question_id].needs
	return needs.filter(func(id: String) -> bool: return chosen.has(id)).size()


## True khi bộ mảnh vừa đủ và đúng hết.
func fits(question_id: String, chosen: Array) -> bool:
	var needs: Array = file.questions[question_id].needs
	return chosen.size() == needs.size() and count_right(question_id, chosen) == needs.size()


## Chọn kết luận thứ option cho câu hỏi. Đúng thì ghi vào sổ như một mảnh mới.
func conclude(question_id: String, option: int) -> bool:
	if not _open.has(question_id) or not file.questions[question_id].options[option].get("right", false):
		return false
	_open.erase(question_id)
	question_solved.emit(question_id)
	learn(question_id)
	_open_questions()
	return true


## Gợi ý cho một câu hỏi. Nhắc tới mảnh còn thiếu trước; đủ mảnh rồi thì xoay vòng các gợi ý theo số lần đã hỏi.
func hint_for(question_id: String, times_asked: int) -> String:
	var hints: Array = file.questions[question_id].hints
	var useful := hints.filter(func(hint: Dictionary) -> bool: return hint.has("until") and not knows(hint.until))
	if useful.is_empty():
		useful = hints
	return useful[times_asked % useful.size()].text


## Các mảnh còn thiếu để trả lời một câu hỏi.
func missing_for(question_id: String) -> Array[String]:
	var missing: Array[String] = []
	for id: String in file.questions[question_id].needs:
		if not knows(id):
			missing.append(id)
	return missing


func _open_questions() -> void:
	for id: String in file.questions:
		if _open.size() >= int(file.rules.max_open_questions):
			return
		if not _known.has(id) and not _open.has(id) and knows_all(file.questions[id].opens):
			_open.append(id)
			question_opened.emit(id)


# ---------------------------------------------------------------- chất vấn

## Các lời khai của một người đang có thể chất vấn: đã nghe, chưa bị lật, và Poirot đã có thứ để chìa ra.
## Kể cả lời khai ở chương trước mà người chơi chưa kịp lật.
func open_presses(person_id: String) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for index in range(act_index, -1, -1):
		for press: Dictionary in _talk_in(index, person_id).get("press", []):
			if knows(press.claim) and not is_broken(press.claim) and not knows_all(press.gives) and allows(press) and press.accept.any(knows):
				result.append(press)
	return result


## Chìa một mảnh ra để lật lời khai. Sai thì mất một điểm uy tín. Trả về true nếu trúng.
func present(press: Dictionary, piece_id: String) -> bool:
	if press.accept.has(piece_id):
		learn_all(press.get("gives", []))
		save_checkpoint()
		return true
	lose_credibility()
	return false


## Mất một điểm uy tín.
func lose_credibility() -> void:
	credibility = maxi(credibility - 1, 0)
	slip_count += 1
	credibility_changed.emit(credibility)


## True khi không còn ai tin Poirot: phải chơi lại từ chặng vừa ghi.
func is_discredited() -> bool:
	return credibility <= 0


# ---------------------------------------------------------------- vạch mặt

## Chỉ nhầm người: mất sạch uy tín ngay.
func fail_accusation() -> void:
	wrong_accusation_count += 1
	credibility = 0
	credibility_changed.emit(credibility)


## Qua một bước của cảnh vạch mặt. Ghi chặng luôn, để chỉ nhầm người thì nối lại từ đây chứ không phải từ đầu cảnh.
func pass_finale_step(step_id: String) -> void:
	learn(CaseFile.FINALE_FLAG + step_id)
	save_checkpoint()


func has_passed_finale_step(step_id: String) -> bool:
	return _known.has(CaseFile.FINALE_FLAG + step_id)


## True khi chưa qua bước nào của cảnh vạch mặt.
func is_finale_fresh() -> bool:
	return not file.finale.steps.any(func(step: Dictionary) -> bool: return has_passed_finale_step(step.id))


# ---------------------------------------------------------------- đã hỏi

## Nhớ rằng một đề tài đã được hỏi.
func mark_asked(key: String) -> void:
	_asked[key] = true


func was_asked(key: String) -> bool:
	return _asked.has(key)


# ---------------------------------------------------------------- chương

func act() -> Dictionary:
	return file.acts[act_index]


## Lời thoại của một người trong chương này.
func talk_of(person_id: String) -> Dictionary:
	return _talk_in(act_index, person_id)


## Các đề tài hỏi được người này lúc này: của chương đang chơi, rồi tới những câu bỏ sót ở các chương trước
## mà vẫn còn cho biết điều mới. Nhờ vậy ai chơi vội cũng không bị kẹt.
func topics_of(person_id: String) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for index in range(act_index, -1, -1):
		for topic: Dictionary in _talk_in(index, person_id).get("topics", []):
			if allows(topic) and (index == act_index or not knows_all(topic.get("gives", []))):
				result.append(topic)
	return result


## Đồ vật có mặt trong nhà lúc này: của chương, thêm ("props_after") hoặc bớt ("props_gone") theo điều đã xảy ra.
func props() -> PackedStringArray:
	var present := PackedStringArray(act().get("props", []))
	for flag: String in act().get("props_gone", {}):
		if knows(flag):
			for prop: String in act().props_gone[flag]:
				present.erase(prop)
	for flag: String in act().get("props_after", {}):
		if knows(flag):
			present.append_array(PackedStringArray(act().props_after[flag]))
	return present


func _talk_in(index: int, person_id: String) -> Dictionary:
	return file.talks.get(file.acts[index].id, {}).get(person_id, {})


## Bắt đầu một chương. Uy tín đầy lại.
func start_act(index: int) -> void:
	act_index = index
	credibility = int(file.rules.credibility)
	learn(act().id)
	save_checkpoint()
	_chapters[act().id] = _state()
	act_started.emit(act())


## True khi chơi lại được từ chương này: đã từng tới đó.
func can_rewind_to(index: int) -> bool:
	return _chapters.has(file.acts[index].id)


## Quay về đúng lúc bắt đầu một chương đã tới. Những gì tìm ra từ đó trở đi thì quên; các chương sau vẫn mở.
func rewind_to(index: int) -> void:
	_load_state(_chapters[file.acts[index].id])
	act_index = index
	credibility = int(file.rules.credibility)
	save_checkpoint()


## Bắt đầu lại cả vụ. Các chương đã tới vẫn mở, dấu đã phá án vẫn còn.
func restart() -> void:
	_load_state({"act": file.acts[0].id, "known": []})
	slip_count = 0
	wrong_accusation_count = 0
	credibility = int(file.rules.credibility)
	save_checkpoint()


## True khi còn chỗ chơi dở. Đã phá án và đang đứng ở chương cuối thì không còn gì để chơi tiếp.
func has_more() -> bool:
	return not is_finished or act_index < file.acts.size() - 1


## Số manh mối và lời khai đã ghi, trên tổng số của cả vụ. Không kể những điều Poirot tự suy ra.
func pieces_found() -> Vector2i:
	var total := 0
	var found := 0
	for id: String in file.evidence:
		if file.evidence[id].kind != KIND_DERIVED:
			total += 1
			found += 1 if _known.has(id) else 0
	return Vector2i(found, total)


## True khi chương đang chơi đã đủ điều kiện kết thúc.
func is_act_done() -> bool:
	return act().has("end") and knows_all(act().end)


## Mục tiêu hiện tại: mục đầu tiên chưa xong. Rỗng nếu chương không có hoặc đã xong hết.
func objective() -> Dictionary:
	for entry: Dictionary in act().get("objectives", []):
		if not knows_all(entry.done):
			return entry
	return {}


## Số phần đã xong của một mục tiêu có nhiều phần.
func objective_count(entry: Dictionary) -> int:
	return entry.done.filter(knows).size()


## Phần đã đi qua của chương, từ 0 tới 1, để đồng hồ trôi theo tiến độ.
func act_ratio() -> float:
	var total := 0
	var done := 0
	for entry: Dictionary in act().get("objectives", []):
		total += entry.done.size()
		done += objective_count(entry)
	return float(done) / total if total > 0 else 0.0


## Giờ trong truyện, tính bằng phút từ nửa đêm; -1 nếu chương không có đồng hồ.
func clock_minutes() -> int:
	var clock: Array = act().get("clock", [])
	if clock.is_empty():
		return -1
	return roundi(lerpf(_minutes(clock[0]), _minutes(clock[1]), act_ratio()))


static func _minutes(text: String) -> float:
	var parts := text.split(":")
	return float(parts[0]) * 60.0 + float(parts[1])


# ---------------------------------------------------------------- lưu

## Ghi lại chặng hiện tại để chơi lại khi hết uy tín.
func save_checkpoint() -> void:
	_checkpoint = _state()


## Quay về chặng vừa ghi, uy tín đầy lại.
func restore_checkpoint() -> void:
	_load_state(_checkpoint)
	credibility = int(file.rules.credibility)
	credibility_changed.emit(credibility)


## Toàn bộ tiến độ để ghi ra tệp.
func to_dict() -> Dictionary:
	var data := _state()
	data["credibility"] = credibility
	data["checkpoint"] = _checkpoint.duplicate(true)
	data["chapters"] = _chapters.duplicate(true)
	data["finished"] = is_finished
	data["slips"] = slip_count
	data["accusations"] = wrong_accusation_count
	return data


## Nạp tiến độ đã lưu. Mã không còn trong hồ sơ thì bỏ qua. Trả về false nếu dữ liệu hỏng.
func from_dict(data: Dictionary) -> bool:
	if not data.has_all(["act", "known"]) or file.act_index(str(data.act)) < 0 or not data.known is Array:
		return false
	_load_state(data)
	credibility = clampi(int(data.get("credibility", file.rules.credibility)), 1, int(file.rules.credibility))
	var checkpoint: Variant = data.get("checkpoint")
	_checkpoint = checkpoint if _is_state(checkpoint) else _state()
	_chapters.clear()
	var chapters: Variant = data.get("chapters")
	if chapters is Dictionary:
		for id: String in chapters:
			if file.act_index(id) >= 0 and _is_state(chapters[id]):
				_chapters[id] = chapters[id]
	is_finished = bool(data.get("finished", false))
	slip_count = int(data.get("slips", 0))
	wrong_accusation_count = int(data.get("accusations", 0))
	return true


# Một chặng đọc từ tệp có đủ những mục cần để nạp lại không.
func _is_state(data: Variant) -> bool:
	return data is Dictionary and data.has_all(["act", "known"]) and data.known is Array


func _state() -> Dictionary:
	return {"act": act().id, "known": _known.keys(), "open": _open.duplicate(), "asked": _asked.keys()}


func _load_state(data: Dictionary) -> void:
	act_index = maxi(file.act_index(str(data.act)), 0)
	_known.clear()
	_open.clear()
	_asked.clear()
	for key: Variant in data.get("asked", []):
		_asked[str(key)] = true
	var ids := file.all_ids()
	for id: Variant in data.known:
		if ids.has(str(id)):
			_known[str(id)] = true
	for id: Variant in data.get("open", []):
		if file.questions.has(str(id)) and not _known.has(str(id)):
			_open.append(str(id))
	_join_pieces()
	_open_questions()
