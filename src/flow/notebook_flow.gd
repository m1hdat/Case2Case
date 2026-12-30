## Diễn biến khi mở sổ tay: ghép mảnh để trả lời câu hỏi, chọn kết luận, xin gợi ý.
class_name NotebookFlow
extends RefCounted

var _progress: CaseProgress
var _view: NotebookView
var _picker: PiecePicker
var _inspect: Callable
var _hints_asked: Dictionary[String, int] = {}


func _init(progress: CaseProgress, view: NotebookView, picker: PiecePicker, inspect: Callable) -> void:
	_progress = progress
	_view = view
	_picker = picker
	_inspect = inspect
	_view.pieces_requested.connect(_on_pieces_requested)
	_view.conclusion_requested.connect(_on_conclusion_requested)
	_view.hint_requested.connect(_on_hint_requested)
	_view.inspect_requested.connect(func(item_id: String) -> void: _inspect.call(item_id))


## Mở sổ và đợi người chơi gấp lại.
func run() -> void:
	_view.open(_progress)
	await _view.closed


## Ngắt khỏi sổ tay khi bắt đầu ván khác.
func detach() -> void:
	for source: Signal in [_view.pieces_requested, _view.conclusion_requested, _view.hint_requested, _view.inspect_requested]:
		for connection in source.get_connections():
			if (connection.callable as Callable).get_object() == self:
				source.disconnect(connection.callable)


func _on_pieces_requested(question_id: String, chosen: Array[String]) -> void:
	var question: Dictionary = _progress.file.questions[question_id]
	var count: int = question.needs.size()
	var detail := tr("Chọn %d mảnh trong sổ tay giúp tôi trả lời câu này.") % count
	var picked: Array[String] = await _picker.pick(_progress, tr(question.text), detail, tr("Ghép lại"), count, chosen)
	if picked.is_empty():
		return
	if _progress.fits(question_id, picked):
		Sounds.play(&"right")
		_view.set_draft(question_id, picked, "")
		return
	Sounds.play(&"wrong")
	_view.set_draft(question_id, picked, _match_note(_progress.count_right(question_id, picked), count))


func _match_note(right: int, count: int) -> String:
	if right == 0:
		return tr("Không mảnh nào giúp được tôi ở đây.")
	return tr("%d trong %d mảnh là đúng chỗ. Còn lại thì chưa.") % [right, count]


func _on_conclusion_requested(question_id: String, option: int) -> void:
	var reply: String = _progress.file.questions[question_id].options[option].reply
	if _progress.conclude(question_id, option):
		Sounds.play(&"solved")
	else:
		Sounds.play(&"wrong")
	_view.show_note(tr(reply))


func _on_hint_requested(question_id: String) -> void:
	var times: int = _hints_asked.get(question_id, 0)
	_hints_asked[question_id] = times + 1
	_view.show_note(tr(_progress.hint_for(question_id, times)))
