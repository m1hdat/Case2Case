## Cảnh vạch mặt: Poirot dựng lại vụ án từng bước, mỗi bước một bằng chứng, chỉ ra hung thủ, rồi đáp lời những người bênh.
## Luật: CASE-01.md mục 7 (chương 5) và mục 8.
class_name FinaleFlow
extends RefCounted

const SUSPECT_STEP := "suspect"

var _progress: CaseProgress
var _view: DialogueView
var _picker: PiecePicker
var _suspects: SuspectPicker
var _story: StoryView


func _init(progress: CaseProgress, view: DialogueView, picker: PiecePicker, suspects: SuspectPicker, story: StoryView) -> void:
	_progress = progress
	_view = view
	_picker = picker
	_suspects = suspects
	_story = story


## Chạy tới khi hung thủ nhận tội. Buộc tội sai hoặc mất hết uy tín thì nối lại từ bước vừa rồi.
func run() -> void:
	_progress.save_checkpoint()
	while not await _attempt():
		_progress.restore_checkpoint()
	_progress.learn_all(_progress.act().end)


func _attempt() -> bool:
	var finale := _progress.file.finale
	_view.show_credibility(_progress.credibility)
	Sounds.play_music(StringName(_progress.act().get("music", "")))
	await _view.open()
	await _say(finale.opening if _progress.is_finale_fresh() else finale.again)
	for step: Dictionary in finale.steps:
		if _progress.has_passed_finale_step(step.id):
			continue
		await _say(step.get("before", []))
		var is_passed: bool = await _accuse(step) if step.get("kind", "") == SUSPECT_STEP else await _prove(step)
		if not is_passed:
			return false
		_progress.pass_finale_step(step.id)
	await _view.close()
	return true


# Chìa bằng chứng cho một bước. Trả về false khi mất hết uy tín.
func _prove(step: Dictionary) -> bool:
	await _say(step.get("lead", []))
	while true:
		var picked: Array[String] = await _picker.pick(_progress, tr(step.ask), tr(step.hint), tr("Đưa ra"))
		if picked.is_empty():
			continue
		if step.accept.has(picked[0]):
			Sounds.play(&"right")
			await _say(step.lines)
			return true
		await _lose_ground()
		await _say([step.wrong])
		if _progress.is_discredited():
			return await _break_off()
	return false


# Chỉ ra hung thủ, rồi đáp lời từng người bênh. Trả về false khi chỉ nhầm người, hoặc đáp không nổi.
func _accuse(step: Dictionary) -> bool:
	var file := _progress.file
	var suspects: Array[String] = []
	suspects.assign(file.finale.suspects)
	var accused: String = await _suspects.pick(file, tr(step.ask), suspects)
	# Nhạc ngừng: từ đây chỉ còn lời người.
	Sounds.play_music(&"")
	var trial: Dictionary = file.finale.trials[accused]
	await _say(step.lines, {"name": tr(file.person_name(accused))})
	await _say(trial.reaction)
	var speaker: String = accused
	for data: Dictionary in trial.objections:
		var objection := Objection.new(data)
		var words := CaseLine.read_all(objection.lines())
		if not words.is_empty():
			speaker = words[-1].who
			await _view.say(words)
		if not await _answer(objection, speaker, words[-1].text if not words.is_empty() else ""):
			return await _break_off()
	if accused == file.rules.culprit:
		return true
	_progress.fail_accusation()
	_view.show_credibility(_progress.credibility, true)
	await _say(trial.collapse + file.finale.wrong_end)
	await _view.close()
	await _story.show_lost(tr(file.finale.lost_title), tr(file.finale.lost_text), CaseArt.story("lost"))
	_story.close()
	return false


# Đáp một lời bênh. Người vô tội: chỉ được đáp một lần, và lần nào cũng hụt. Hung thủ: đáp tới khi trúng hoặc hết uy tín.
func _answer(objection: Objection, speaker: String, said: String) -> bool:
	var common: Dictionary = _progress.file.finale.answer
	while true:
		var title: String = tr(objection.ask()) if objection.ask() else tr(common.ask).format({"name": tr(_progress.file.person_name(speaker))})
		var detail: String = tr(objection.hint()) if objection.hint() else "“%s”  %s" % [said, tr(common.hint)]
		var picked: Array[String] = await _picker.pick(_progress, title, detail, tr("Đưa ra"))
		if picked.is_empty() and objection.can_be_answered():
			continue
		if not picked.is_empty() and objection.is_answered_by(picked[0]):
			Sounds.play(&"right")
			await _say(objection.reply_to(picked[0]))
			return true
		await _lose_ground()
		await _say(objection.reply_to(picked[0]) if not picked.is_empty() else common.silent)
		if not objection.can_be_answered():
			return true
		if _progress.is_discredited():
			return false
	return false


func _break_off() -> bool:
	await _say(_progress.file.finale.broken)
	await _view.close()
	return false


# Mất một điểm uy tín trước cả phòng.
func _lose_ground() -> void:
	_progress.lose_credibility()
	_view.show_credibility(_progress.credibility, true)


func _say(raw: Array, values: Dictionary = {}) -> void:
	if not raw.is_empty():
		await _view.say(CaseLine.read_all(raw, "", values))
