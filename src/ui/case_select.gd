## Chọn vụ án: các tập hồ sơ nằm trên bàn; mở một tập thì tờ mục lục các chương trượt ra.
## Chỉ hiện những gì được giao và báo lại người chơi muốn gì; không tự đụng tới ván lưu.
class_name CaseSelect
extends Control

signal back_pressed
## Chơi tiếp chỗ đang dở, hoặc bắt đầu nếu chưa có ván nào.
signal play_pressed
signal restart_pressed
signal chapter_pressed(act_index: int)

const FOLDER_SCENE := preload("res://src/ui/case_folder.tscn")
const TURNS: Array[float] = [-3.5, 1.5, 4.0]

@export var slide_seconds: float = 0.42
## Khoảng cách từ mép trái tới tập hồ sơ đang mở.
@export var open_left: float = 44.0
@export var folder_top: float = 128.0

var _folders: Array[CaseFolder] = []
var _sheet_words: Dictionary = {}
var _on_yes := Callable()

@onready var _dim: ColorRect = %Dim
@onready var _heading: Control = %Heading
@onready var _table: Control = %Folders
@onready var _sheet: Control = %Sheet
@onready var _case_name: Label = %CaseName
@onready var _case_place: Label = %CasePlace
@onready var _chapters: VBoxContainer = %Chapters
@onready var _restart: Button = %RestartButton
@onready var _play: Button = %PlayButton
@onready var _back: Button = %BackButton
@onready var _confirm: Control = %Confirm
@onready var _question: Label = %Question
@onready var _no: Button = %NoButton
@onready var _yes: Button = %YesButton


func _ready() -> void:
	hide()
	_back.pressed.connect(_go_back)
	_play.pressed.connect(_choose.bind(play_pressed.emit))
	_restart.pressed.connect(func() -> void: _ask(tr("Bỏ ván đang chơi và điều tra lại từ đầu?"), restart_pressed.emit))
	_no.pressed.connect(_close_question)
	_yes.pressed.connect(func() -> void:
		_confirm.hide()
		_choose(_on_yes))
	resized.connect(_lay_out)


## Mở màn. Mỗi vụ: {"name", "note", "locked", "solved"}. "sheet" là mục lục của vụ đầu:
## {"name", "place", "play", "can_restart", "chapters": [{"label", "title", "date", "state", "index"}]},
## state là "done", "now" hoặc "locked"; index là -1 nếu chưa chơi lại được từ chương ấy.
func open(cases: Array, sheet: Dictionary, reduce_motion: bool) -> void:
	_sheet_words = sheet
	for folder in _folders:
		folder.queue_free()
	_folders.clear()
	for i in cases.size():
		_add_folder(cases[i], TURNS[i % TURNS.size()])
	_sheet.hide()
	_confirm.hide()
	_dim.color.a = 0.0
	_heading.modulate.a = 1.0
	_lay_out()
	UiMotion.enter(self, Vector2.ZERO, 0.4)
	if not reduce_motion:
		for i in _folders.size():
			UiMotion.enter(_folders[i], Vector2(0.0, 46.0), 0.45, 0.08 * i)
	_folders[0].grab_focus()


func close() -> void:
	await UiMotion.leave(self, 0.3).finished


func _add_folder(data: Dictionary, turn: float) -> void:
	var folder: CaseFolder = FOLDER_SCENE.instantiate()
	_table.add_child(folder)
	folder.setup(data.name, data.note, data.locked, data.solved, turn)
	folder.pressed.connect(_on_folder_pressed.bind(folder))
	_folders.append(folder)


# Chia đều các tập hồ sơ theo bề ngang màn hình.
func _lay_out() -> void:
	if _folders.is_empty() or _sheet.visible:
		return
	for i in _folders.size():
		_folders[i].position = Vector2(size.x * (i + 0.5) / _folders.size() - _folders[i].size.x * 0.5, folder_top)


func _on_folder_pressed(folder: CaseFolder) -> void:
	if folder.is_locked:
		Sounds.play(&"wrong")
		UiMotion.shake(folder)
		return
	if _sheet.visible:
		_choose(play_pressed.emit)
		return
	Sounds.play(&"paper")
	_fill_sheet()
	var tween := create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(folder, "position:x", open_left, slide_seconds)
	tween.tween_property(_dim, "color:a", 0.45, slide_seconds)
	tween.tween_property(_heading, "modulate:a", 0.0, slide_seconds * 0.5)
	for other in _folders:
		if other != folder:
			other.focus_mode = Control.FOCUS_NONE
			tween.tween_property(other, "position:x", size.x + 80.0, slide_seconds)
	UiMotion.enter(_sheet, Vector2(160.0, 0.0), slide_seconds, 0.06)
	_play.grab_focus()


func _fill_sheet() -> void:
	_case_name.text = _sheet_words.name
	_case_place.text = _sheet_words.place
	_play.text = _sheet_words.play
	_restart.visible = _sheet_words.can_restart
	for row in _chapters.get_children():
		_chapters.remove_child(row)
		row.queue_free()
	for chapter: Dictionary in _sheet_words.chapters:
		_chapters.add_child(_new_row(chapter))


# Một dòng mục lục: chương, tên, ngày. Bấm được khi đã tới đó rồi.
func _new_row(chapter: Dictionary) -> Button:
	var row := Button.new()
	row.theme_type_variation = &"ChapterRow"
	row.custom_minimum_size = Vector2(0.0, 62.0)
	row.mouse_filter = Control.MOUSE_FILTER_PASS
	row.disabled = chapter.index < 0
	row.focus_mode = Control.FOCUS_NONE if row.disabled else Control.FOCUS_ALL
	var words := HBoxContainer.new()
	words.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 14)
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.add_theme_constant_override("separation", 16)
	row.add_child(words)
	var is_known: bool = chapter.state != "locked"
	_add_word(words, chapter.label, &"InkSmall", 118.0)
	var title := _add_word(words, chapter.title if is_known else "", &"InkLabel", 0.0)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.clip_text = true
	title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_add_word(words, chapter.date if is_known else "", &"InkSmall", 0.0)
	if chapter.state == "now":
		row.theme_type_variation = &"ChapterRowNow"
	words.modulate.a = 1.0 if is_known else 0.45
	row.pressed.connect(func() -> void:
		_ask(tr("Chơi lại từ “%s”? Những gì tìm ra từ đó trở đi sẽ ghi lại từ đầu.") % chapter.title, chapter_pressed.emit.bind(chapter.index)))
	return row


func _add_word(words: Control, text: String, variation: StringName, width: float) -> Label:
	var label := Label.new()
	label.text = text
	label.theme_type_variation = variation
	label.custom_minimum_size.x = width
	label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.add_child(label)
	return label


func _ask(question: String, on_yes: Callable) -> void:
	Sounds.play(&"tap")
	_question.text = question
	_on_yes = on_yes
	UiMotion.enter(_confirm, Vector2.ZERO, 0.2)
	_no.grab_focus()


func _close_question() -> void:
	Sounds.play(&"tap")
	_confirm.hide()
	_play.grab_focus()


func _choose(choice: Callable) -> void:
	Sounds.play(&"tap")
	choice.call()


func _go_back() -> void:
	Sounds.play(&"tap")
	if not _sheet.visible:
		back_pressed.emit()
		return
	# Gập tờ mục lục lại, trả các tập hồ sơ về bàn.
	_sheet.hide()
	var tween := create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(_dim, "color:a", 0.0, slide_seconds)
	tween.tween_property(_heading, "modulate:a", 1.0, slide_seconds)
	for i in _folders.size():
		_folders[i].focus_mode = Control.FOCUS_ALL
		var place := size.x * (i + 0.5) / _folders.size() - _folders[i].size.x * 0.5
		tween.tween_property(_folders[i], "position:x", place, slide_seconds)
	_folders[0].grab_focus()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		if _confirm.visible:
			_close_question()
		else:
			_go_back()
