## Diễn biến một cuộc nói chuyện: chào, hỏi từng đề tài, chất vấn bằng cách chìa vật chứng.
class_name TalkFlow
extends RefCounted

const LEAVE_TEXT := "Tạm biệt."

var _progress: CaseProgress
var _view: DialogueView
var _picker: PiecePicker
## Cho xem một vật ngay trong lúc nói chuyện: nhận mã vật, đợi xem xong.
var _inspect: Callable


func _init(progress: CaseProgress, view: DialogueView, picker: PiecePicker, inspect: Callable) -> void:
	_progress = progress
	_view = view
	_picker = picker
	_inspect = inspect


## Nói chuyện với một người tới khi người chơi chào tạm biệt.
func run(person_id: String) -> void:
	# Mất hết uy tín thì chỉ phải làm lại cuộc nói chuyện này.
	_progress.save_checkpoint()
	var talk := _progress.talk_of(person_id)
	_view.show_credibility(_progress.credibility)
	await _greet(person_id, talk)
	while true:
		_view.show_credibility(_progress.credibility)
		var entries := _entries(person_id)
		var options: Array[Dictionary] = []
		for entry in entries:
			options.append(_option(person_id, entry))
		options.append({"text": tr(LEAVE_TEXT), "style": &"AskedButton", "icon": CaseArt.icon("close")})
		var picked: int = await _view.choose(options)
		if picked == DialogueView.LEAVE or picked >= entries.size():
			return
		if entries[picked].has("claim"):
			if not await _press(person_id, entries[picked]):
				return
		else:
			await _ask(person_id, entries[picked])


func _greet(person_id: String, talk: Dictionary) -> void:
	var key := _key(person_id, "greeting")
	var is_first := not _progress.was_asked(key)
	await _view.say(CaseLine.read_all(talk.get("greeting" if is_first else "again", []), person_id))
	if is_first:
		_progress.mark_asked(key)
		_progress.learn_all(talk.get("greeting_gives", []))


# Lời khai chất vấn được đứng trước, rồi đề tài chưa hỏi, rồi đề tài đã hỏi.
func _entries(person_id: String) -> Array[Dictionary]:
	var fresh: Array[Dictionary] = []
	var asked: Array[Dictionary] = []
	for topic in _progress.topics_of(person_id):
		if _progress.was_asked(_key(person_id, topic.id)):
			asked.append(topic)
		else:
			fresh.append(topic)
	return _progress.open_presses(person_id) + fresh + asked


func _option(person_id: String, entry: Dictionary) -> Dictionary:
	if entry.has("claim"):
		var claim := tr(_progress.file.piece_name(entry.claim))
		return {"text": tr("Chất vấn: %s") % claim.substr(claim.find(": ") + 2 if ": " in claim else 0), "style": &"PressButton", "icon": CaseArt.icon("testimony")}
	if _progress.was_asked(_key(person_id, entry.id)):
		return {"text": tr(entry.ask), "style": &"AskedButton", "icon": CaseArt.icon("check")}
	return {"text": tr(entry.ask), "style": &"TopicButton", "icon": CaseArt.icon("talk")}


func _ask(person_id: String, topic: Dictionary) -> void:
	var picture := CaseArt.piece(_progress.file, topic.picture) if topic.has("picture") else null
	await _view.say(CaseLine.read_all(topic.lines, person_id), picture)
	_progress.mark_asked(_key(person_id, topic.id))
	_progress.learn_all(topic.get("gives", []))
	if topic.has("inspect"):
		await _inspect.call(topic.inspect)


# Trả về false khi Poirot mất hết uy tín và phải dừng cuộc nói chuyện.
func _press(person_id: String, press: Dictionary) -> bool:
	var claim := _progress.file.piece(press.claim)
	var picked: Array[String] = await _picker.pick(_progress, tr("Tôi có bằng chứng ngược lại"), "“%s”" % tr(claim.text), tr("Chìa ra"), 1, [], [press.claim] as Array[String])
	if picked.is_empty():
		return true
	if _progress.present(press, picked[0]):
		Sounds.play(&"right")
		await _view.say(CaseLine.read_all(press.lines, person_id))
		return true
	_view.show_credibility(_progress.credibility, true)
	await _view.say(CaseLine.read_all(press.wrong, person_id))
	if not _progress.is_discredited():
		return true
	await _view.say(CaseLine.read_all(_progress.file.rules.broken, person_id))
	_progress.restore_checkpoint()
	return false


func _key(person_id: String, entry_id: String) -> String:
	return "%s/%s/%s" % [_progress.act().id, person_id, entry_id]
