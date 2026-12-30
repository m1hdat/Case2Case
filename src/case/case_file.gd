## Hồ sơ vụ án đọc từ JSON trong src/data: nhân vật, vật chứng, câu hỏi, chương, lời thoại.
## Chỉ chứa dữ liệu, không biết người chơi đã tìm ra gì. Nội dung theo CASE-01.md.
class_name CaseFile
extends RefCounted

const TALK_PREFIX := "talk_"
## Đầu mã ghi nhớ các bước của cảnh vạch mặt đã qua.
const FINALE_FLAG := "fin_"

## Luật chơi và tên vụ án.
var rules: Dictionary = {}
var people: Dictionary = {}
var evidence: Dictionary = {}
var questions: Dictionary = {}
var clues: Dictionary = {}
var acts: Array = []
var timeline: Array = []
var finale: Dictionary = {}
## Đồ vật cầm lên xem được: mô hình, góc đặt, chi tiết giấu.
var items: Dictionary = {}
## Mã khu nhà -> tên phòng.
var rooms: Dictionary = {}
## Mã phim -> các cảnh, xem FilmPlayer.
var films: Dictionary = {}
## Mã chương -> mã nhân vật -> lời thoại.
var talks: Dictionary = {}


## Đọc cả thư mục của một vụ án. Trả về null và báo lỗi nếu thiếu hay hỏng tệp nào.
static func load_from(folder: String) -> CaseFile:
	var file := CaseFile.new()
	for part in ["rules", "people", "evidence", "questions", "clues", "acts", "timeline", "finale", "items", "rooms", "films"]:
		var data: Variant = _read(folder.path_join(part + ".json"))
		if data == null:
			return null
		file.set(part, data)
	for act: Dictionary in file.acts:
		var path: String = folder.path_join(TALK_PREFIX + act.id + ".json")
		file.talks[act.id] = _read(path) if ResourceLoader.exists(path) or FileAccess.file_exists(path) else {}
	return file


static func _read(path: String) -> Variant:
	var text := FileAccess.get_file_as_string(path)
	if text.is_empty():
		push_error("Không đọc được " + path)
		return null
	var json := JSON.new()
	if json.parse(text) != OK:
		push_error("%s dòng %d: %s" % [path, json.get_error_line(), json.get_error_message()])
		return null
	return json.data


## Tên của một mảnh trong sổ tay (vật chứng, lời khai hoặc kết luận của câu hỏi đã giải).
func piece_name(id: String) -> String:
	return piece(id).get("name", id)


## Dữ liệu của một mảnh trong sổ tay; rỗng nếu id chỉ là cờ nội bộ.
func piece(id: String) -> Dictionary:
	if evidence.has(id):
		return evidence[id]
	if questions.has(id):
		var question: Dictionary = questions[id]
		return {"kind": "solved", "name": question.name, "text": question.solved}
	return {}


## Tên phòng của một khu nhà; rỗng nếu khu ấy không có tên.
func room_name(zone: StringName) -> String:
	return rooms.get(String(zone), "")


## Tên hiển thị của một nhân vật.
func person_name(id: String) -> String:
	return people.get(id, {}).get("name", id)


## Tên viết dưới ảnh, nơi không đủ chỗ cho cả chức danh.
func short_name(id: String) -> String:
	return people.get(id, {}).get("short_name", person_name(id))


## Vị trí của chương trong danh sách, -1 nếu không có.
func act_index(id: String) -> int:
	for i in acts.size():
		if acts[i].id == id:
			return i
	return -1


## Mọi mã mà vụ án có thể ghi nhận, để kiểm tra dữ liệu không trỏ tới mã không có thật.
func all_ids() -> Dictionary:
	var ids := {}
	for id: String in evidence:
		ids[id] = true
	for id: String in questions:
		ids[id] = true
	for act: Dictionary in acts:
		ids[act.id] = true
		_add_all(ids, act.get("visits", {}).values() + act.get("end", []))
		for part: Dictionary in act.get("pictures", []) + act.get("events", []):
			_add_all(ids, part.get("gives", []))
	for source: Dictionary in clues.values() + items.values():
		_add_all(ids, source.get("gives", []))
	for talk: Dictionary in talks.values():
		for person: Dictionary in talk.values():
			_add_all(ids, person.get("greeting_gives", []))
			for entry: Dictionary in person.get("topics", []) + person.get("press", []):
				_add_all(ids, entry.get("gives", []))
	for step: Dictionary in finale.get("steps", []):
		ids[FINALE_FLAG + step.id] = true
	return ids


static func _add_all(ids: Dictionary, more: Array) -> void:
	for id: String in more:
		ids[id] = true


## Mọi câu thoại của cảnh vạch mặt, dạng viết tắt, để kiểm tra dữ liệu.
func finale_lines() -> Array:
	var lines: Array = finale.opening + finale.again + finale.broken + finale.wrong_end + finale.answer.silent
	for step: Dictionary in finale.steps:
		lines += step.get("before", []) + step.get("lead", []) + step.lines + ([step.wrong] if step.has("wrong") else [])
	for trial: Dictionary in finale.trials.values():
		lines += trial.reaction + trial.get("collapse", [])
		for objection: Dictionary in trial.objections:
			lines += objection.lines + objection.get("reply", []) + objection.get("otherwise", []) + ([objection.wrong] if objection.has("wrong") else [])
			for reply: Array in objection.get("replies", {}).values():
				lines += reply
	return lines


## Danh sách lỗi trong dữ liệu; rỗng là hồ sơ dùng được.
func problems() -> PackedStringArray:
	var found := PackedStringArray()
	var ids := all_ids()
	var check := func(where: String, list: Array) -> void:
		for raw: String in list:
			for id in raw.trim_prefix("!").split("|"):
				if not ids.has(id):
					found.append("%s: không có mã \"%s\"" % [where, id])
	for id: String in evidence:
		var item: Dictionary = evidence[id]
		check.call(id, item.get("from", []))
		check.call(id, [item.broken_by] if item.has("broken_by") else [])
		if item.has("who") and not people.has(item.who):
			found.append("%s: không có nhân vật \"%s\"" % [id, item.who])
		for person: String in item.get("about", []):
			if not people.has(person):
				found.append("%s: không có nhân vật \"%s\"" % [id, person])
	for id: String in people:
		for note: Dictionary in people[id].get("notes", []):
			check.call(id, note.get("needs", []))
	for id: String in questions:
		var question: Dictionary = questions[id]
		check.call(id, question.opens + question.needs)
		if question.options.filter(func(option: Dictionary) -> bool: return option.get("right", false)).size() != 1:
			found.append(id + ": phải có đúng một kết luận đúng")
	for act: Dictionary in acts:
		check.call(act.id, act.get("end", []) + act.get("props_after", {}).keys() + act.get("props_gone", {}).keys())
		if act.has("film") and not films.has(act.film):
			found.append("%s: không có phim \"%s\"" % [act.id, act.film])
		for part: Dictionary in act.get("people", []) + act.get("locked", []) + act.get("events", []):
			check.call(act.id, part.get("needs", []) + part.get("not", []))
			if part.has("person") and not people.has(part.person):
				found.append("%s: không có nhân vật \"%s\"" % [act.id, part.person])
			if part.has("zone") and not rooms.has(part.zone):
				found.append("%s: khu \"%s\" chưa có tên phòng" % [act.id, part.zone])
		for objective: Dictionary in act.get("objectives", []):
			check.call(act.id, objective.done)
	for id: String in clues:
		check.call(id, clues[id].get("needs", []) + clues[id].get("not", []) + clues[id].acts)
		if clues[id].has("inspect") and not items.has(clues[id].inspect):
			found.append("%s: không có vật \"%s\"" % [id, clues[id].inspect])
	for entry: Dictionary in timeline:
		check.call(entry.time, entry.needs)
	# Câu bỏ sót được mang sang chương sau, nên mã đề tài của một người không được trùng giữa các chương.
	var topic_ids := {}
	for act_id: String in talks:
		for person_id: String in talks[act_id]:
			var where := "%s/%s" % [act_id, person_id]
			var person: Dictionary = talks[act_id][person_id]
			for topic: Dictionary in person.get("topics", []):
				var key := "%s/%s" % [person_id, topic.id]
				if topic_ids.has(key) and not topic.get("gives", []).is_empty():
					found.append("%s: đề tài \"%s\" trùng mã với %s" % [where, topic.id, topic_ids[key]])
				topic_ids[key] = act_id
				check.call(where, topic.get("needs", []) + topic.get("not", []))
				if topic.has("inspect") and not items.has(topic.inspect):
					found.append("%s: không có vật \"%s\"" % [where, topic.inspect])
			for press: Dictionary in person.get("press", []):
				check.call(where, press.accept + press.get("needs", []) + [press.claim])
	for step: Dictionary in finale.get("steps", []):
		check.call("finale/" + step.id, step.get("accept", []))
	for id: String in finale.get("suspects", []):
		if not finale.trials.has(id):
			found.append("finale: chưa có phần xét \"%s\"" % id)
			continue
		for objection: Dictionary in finale.trials[id].objections:
			check.call("finale/" + id, objection.get("accept", []) + objection.get("replies", {}).keys())
			if objection.has("accept") != (id == rules.culprit):
				found.append("finale/%s: chỉ lời bênh hung thủ mới có bằng chứng thắng được" % id)
	return found
