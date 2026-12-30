## Sổ tay của Poirot: manh mối, lời khai, nhân vật, suy luận, giờ giấc.
## Manh mối là thứ nhìn thấy, cầm được. Suy luận gồm câu hỏi còn treo, câu đã giải và những điều Poirot tự ghép lại.
## Chỉ hiển thị; mọi yêu cầu (ghép mảnh, kết luận, gợi ý) được báo ra ngoài bằng tín hiệu.
class_name NotebookView
extends Control

signal closed
## Người chơi muốn chọn mảnh cho một câu hỏi. "chosen" là các mảnh đã chọn lần trước.
signal pieces_requested(question_id: String, chosen: Array[String])
signal conclusion_requested(question_id: String, option: int)
signal hint_requested(question_id: String)
signal inspect_requested(item_id: String)

const CARD := preload("res://src/ui/piece_card.tscn")
const TAB_EVIDENCE := "Evidence"
const TAB_TESTIMONY := "Testimony"
const TAB_PEOPLE := "People"
const TAB_QUESTIONS := "Questions"
const TAB_TIMELINE := "Timeline"
const DERIVED := "derived"
## Ảnh nhỏ hơn cỡ này là biểu tượng, không phải ảnh chụp.
const ICON_PIXELS := 128
const ICON_TINT := Color(0.32, 0.19, 0.10)

@export var stamp_degrees: float = -7.0
## Con dấu nằm nghiêng nên lùi vào bấy nhiêu cho khỏi bị mép trang cắt.
@export var stamp_inset: float = 30.0
## Cạnh tấm ảnh nhỏ ở đầu mỗi dòng.
@export var thumbnail_size: float = 46.0

var _progress: CaseProgress
var _file: CaseFile
var _tab := TAB_EVIDENCE
# Mục đang mở ở mỗi thẻ.
var _selected: Dictionary[String, String] = {}
# Mảnh đang chọn cho từng câu hỏi.
var _drafts: Dictionary[String, Array] = {}
var _seen: Dictionary[String, bool] = {}
var _note := ""
# Chỗ trống đúng bằng tấm ảnh nhỏ, để chữ của nút lùi vào.
var _row_icon: Texture2D

@onready var _book: Control = %Book
@onready var _tabs: HBoxContainer = %Tabs
@onready var _list: VBoxContainer = %List
@onready var _list_scroll: ScrollContainer = %ListScroll
@onready var _detail: VBoxContainer = %Detail
@onready var _detail_scroll: ScrollContainer = %DetailScroll
@onready var _close: Button = %CloseButton


func _ready() -> void:
	hide()
	UiMotion.prepare(_book)
	_row_icon = ImageTexture.create_from_image(Image.create_empty(roundi(thumbnail_size), roundi(thumbnail_size), false, Image.FORMAT_RGBA8))
	_close.pressed.connect(close)
	for button: Button in _tabs.get_children():
		button.pressed.connect(_open_tab.bind(String(button.name)))


## Đánh dấu mọi thứ đang có là đã đọc, dùng khi nạp game cũ.
func mark_all_seen(progress: CaseProgress) -> void:
	_seen.clear()
	_selected.clear()
	_drafts.clear()
	for id in progress.pieces() + progress.open_questions():
		_seen[id] = true


## True khi có ghi chép người chơi chưa đọc.
func has_unread(progress: CaseProgress) -> bool:
	return (progress.pieces() + progress.open_questions()).any(func(id: String) -> bool: return not _seen.has(id))


## Mở sổ. Có câu hỏi mới thì mở ngay trang câu hỏi, không thì mở trang xem lần trước.
func open(progress: CaseProgress) -> void:
	_progress = progress
	_file = progress.file
	_note = ""
	for id in progress.open_questions():
		if not _seen.has(id):
			_tab = TAB_QUESTIONS
			_selected[TAB_QUESTIONS] = id
			break
	Sounds.play(&"book")
	modulate.a = 0.0
	show()
	create_tween().tween_property(self, "modulate:a", 1.0, 0.22)
	UiMotion.enter(_book, Vector2(0.0, 46.0), 0.4)
	_open_tab(_tab)


## Gấp sổ lại.
func close() -> void:
	if not visible:
		return
	Sounds.play(&"paper")
	await UiMotion.leave(self, 0.2).finished
	closed.emit()


## Cập nhật sau khi người chơi chọn mảnh cho một câu hỏi; "note" là nhận xét của Poirot.
func set_draft(question_id: String, chosen: Array[String], note: String) -> void:
	_drafts[question_id] = chosen
	_note = note
	_refresh()


## Hiện một dòng Poirot tự nhủ ở trang đang mở (gợi ý, nhận xét về kết luận).
func show_note(note: String) -> void:
	_note = note
	_refresh()
	await get_tree().process_frame
	_detail_scroll.ensure_control_visible(_detail.get_child(-1) as Control)


func _open_tab(tab: String) -> void:
	if tab != _tab:
		Sounds.play(&"page")
		_note = ""
	_tab = tab
	for button: Button in _tabs.get_children():
		button.set_pressed_no_signal(String(button.name) == tab)
	_list_scroll.scroll_vertical = 0
	_refresh()


func _select(id: String) -> void:
	if _selected.get(_tab, "") == id:
		return
	Sounds.play(&"page")
	_selected[_tab] = id
	_note = ""
	_detail_scroll.scroll_vertical = 0
	_refresh()


func _refresh() -> void:
	var scroll := _list_scroll.scroll_vertical
	_clear(_list)
	_clear(_detail)
	match _tab:
		TAB_EVIDENCE:
			_fill_evidence()
		TAB_TESTIMONY:
			_fill_testimony()
		TAB_PEOPLE:
			_fill_people()
		TAB_QUESTIONS:
			_fill_questions()
		TAB_TIMELINE:
			_fill_timeline()
	_list_scroll.set_deferred(&"scroll_vertical", scroll)


# ---------------------------------------------------------------- từng trang

func _fill_evidence() -> void:
	var things := _progress.pieces(["place", "object", "document"])
	var noticed := _progress.pieces(["observation"])
	var id := _pick_selected(things + noticed)
	if not things.is_empty():
		_add_label(_list, tr("Hiện trường và đồ vật"), &"InkHeading")
		_add_piece_rows(things)
	if not noticed.is_empty():
		_add_label(_list, tr("Điều tôi nhận thấy"), &"InkHeading")
		_add_piece_rows(noticed)
	if id.is_empty():
		_add_label(_detail, tr("Chưa có gì. Hãy đi quanh nhà, chạm vào những chỗ có vòng sáng."), &"HandLabel")
	else:
		_show_piece(id)


func _fill_testimony() -> void:
	var words := _progress.pieces(["testimony"])
	var id := _pick_selected(words)
	for person: String in _file.people:
		var of_person: Array[String] = words.filter(func(piece: String) -> bool: return _file.piece(piece).who == person)
		if not of_person.is_empty():
			_add_label(_list, tr(_file.person_name(person)), &"InkHeading")
			_add_piece_rows(of_person)
	if id.is_empty():
		_add_label(_detail, tr("Chưa ai khai gì. Tôi phải nói chuyện với họ."), &"HandLabel")
	else:
		_show_piece(id)


# Mỗi người một trang: đang ở đâu, tôi nghĩ gì, đã khai gì, và những manh mối có dính tới người ấy.
func _fill_people() -> void:
	var known: Array[String] = []
	for person: String in _file.people:
		if person != CaseLine.POIROT:
			known.append(person)
	var id := _pick_selected(known)
	for person in known:
		_add_row(tr(_file.person_name(person)), CaseArt.portrait(person), person, false)
	var data: Dictionary = _file.people[id]
	var place := tr(_file.room_name(_progress.zone_of(id)))
	_add_portrait_header(id, tr(data.name), tr(data.role), tr("Lúc này ở: %s") % place if place else "")
	for note: Dictionary in data.get("notes", []):
		if _progress.allows(note):
			_add_label(_detail, tr(note.text), &"HandLabel")
	var words := _progress.pieces(["testimony"]).filter(func(piece: String) -> bool: return _file.piece(piece).who == id)
	if not words.is_empty():
		_add_label(_detail, tr("Đã khai"), &"InkHeading")
		for piece: String in words:
			var text := "•  " + _short_name(piece)
			if _progress.is_broken(piece):
				text += "  (%s)" % tr("đã bị lật")
			_add_label(_detail, text, &"InkSmall", _progress.is_broken(piece))
	var links := _progress.pieces_about(id)
	if not links.is_empty():
		_add_label(_detail, tr("Có dính tới người này"), &"InkHeading")
		_add_cards(links, true)


func _fill_questions() -> void:
	var open_now := _progress.open_questions()
	var solved := _progress.pieces(["solved"])
	var joined := _progress.pieces([DERIVED])
	var id := _pick_selected(open_now + solved + joined)
	if not open_now.is_empty():
		_add_label(_list, tr("Câu hỏi còn treo"), &"InkHeading")
		for question in open_now:
			_add_row(tr(_file.questions[question].text), CaseArt.icon("question"), question, not _seen.has(question))
	if not solved.is_empty():
		_add_label(_list, tr("Đã suy ra"), &"InkHeading")
		for question in solved:
			_add_row(tr(_file.questions[question].name), CaseArt.icon("check"), question, false)
	if not joined.is_empty():
		_add_label(_list, tr("Tôi ghép lại được"), &"InkHeading")
		_add_piece_rows(joined)
	if id.is_empty():
		_add_label(_detail, tr("Chưa có câu hỏi nào đáng ghi lại."), &"HandLabel")
		return
	if solved.has(id):
		_show_solved(id)
	elif joined.has(id):
		_show_piece(id)
	else:
		_show_open_question(id)
	_seen[id] = true


func _fill_timeline() -> void:
	var known := _file.timeline.filter(_progress.allows)
	var half := ceili(known.size() * 0.5)
	for i in known.size():
		var page := _list if i < half else _detail
		_add_label(page, tr(known[i].time), &"InkHeading")
		_add_label(page, tr(known[i].text), &"InkLabel")
	if known.is_empty():
		_add_label(_list, tr("Chưa biết được giờ giấc nào chắc chắn."), &"HandLabel")


# ---------------------------------------------------------------- trang bên phải

func _show_piece(id: String) -> void:
	_seen[id] = true
	var data := _file.piece(id)
	var is_broken := _progress.is_broken(id)
	if data.has("who"):
		_add_portrait_header(data.who, _short_name(id), tr(_file.person_name(data.who)))
	else:
		_add_label(_detail, tr(data.name), &"InkTitle")
		if data.has("where"):
			_add_label(_detail, tr(data.where), &"InkSmall")
		var picture := CaseArt.piece(_file, id)
		if picture:
			_add_picture(picture)
	_add_label(_detail, tr(data.text), &"InkLabel", is_broken)
	if is_broken:
		_add_stamp(tr("ĐÃ BỊ LẬT"))
	if _file.items.has(id):
		_add_button(_detail, tr("Cầm lên xem"), &"InkButton", func() -> void: inspect_requested.emit(id))
	if data.has("from"):
		_add_label(_detail, tr("Ghép từ"), &"InkHeading")
		_add_cards(data.from, true)
	if data.has("about"):
		_add_label(_detail, tr("Có dính tới"), &"InkHeading")
		_add_people_links(data.about)


func _show_solved(id: String) -> void:
	var question: Dictionary = _file.questions[id]
	_add_label(_detail, tr(question.name), &"InkTitle")
	_add_label(_detail, tr(question.text), &"InkSmall")
	_add_label(_detail, tr(question.solved), &"InkLabel")
	_add_stamp(tr("ĐÃ GIẢI"))
	_add_label(_detail, tr("Dựa vào"), &"InkHeading")
	_add_cards(question.needs, true)
	if _note:
		_add_label(_detail, _note, &"HandLabel")


func _show_open_question(id: String) -> void:
	var question: Dictionary = _file.questions[id]
	var chosen: Array[String] = []
	chosen.assign(_drafts.get(id, []))
	var is_fitting := _progress.fits(id, chosen)
	_add_label(_detail, tr(question.text), &"InkTitle")
	if is_fitting:
		_add_cards(chosen)
		_add_label(_detail, tr("Vậy tôi kết luận:"), &"InkHeading")
		for i: int in question.options.size():
			_add_button(_detail, tr(question.options[i].text), &"AnswerButton", func() -> void: conclusion_requested.emit(id, i))
	else:
		var count: int = question.needs.size()
		_add_label(_detail, (tr("Tôi cần %d mảnh ghép lại với nhau.") if count > 1 else tr("Tôi cần đúng %d mảnh.")) % count, &"InkSmall")
		_add_cards(chosen)
		var buttons := HBoxContainer.new()
		buttons.add_theme_constant_override(&"separation", 14)
		_detail.add_child(buttons)
		_add_button(buttons, tr("Chọn mảnh ghép"), &"InkButton", func() -> void: pieces_requested.emit(id, chosen))
		_add_button(buttons, tr("Gợi ý"), &"InkButton", func() -> void: hint_requested.emit(id), CaseArt.icon("hint"))
	if _note:
		_add_label(_detail, _note, &"HandLabel")


# ---------------------------------------------------------------- mảnh ghép nhỏ của trang giấy

func _add_piece_rows(ids: Array[String]) -> void:
	for id in ids:
		var data := _file.piece(id)
		var picture := CaseArt.piece(_file, id)
		_add_row(_short_name(id), picture if picture else CaseArt.kind_icon(data.kind), id, not _seen.has(id), _progress.is_broken(id))


func _add_row(text: String, icon: Texture2D, id: String, is_new: bool, is_faded: bool = false) -> void:
	var button := Button.new()
	button.theme_type_variation = &"RowButton"
	button.toggle_mode = true
	button.text = text
	button.icon = _row_icon
	button.add_theme_constant_override(&"h_separation", 12)
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	button.custom_minimum_size.y = 58.0
	button.add_child(_new_thumbnail(icon))
	button.mouse_filter = Control.MOUSE_FILTER_PASS
	button.set_pressed_no_signal(_selected.get(_tab, "") == id)
	button.modulate.a = 0.55 if is_faded else 1.0
	button.pressed.connect(_select.bind(id))
	_list.add_child(button)
	if is_new:
		var dot := Panel.new()
		dot.theme_type_variation = &"NewDot"
		dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(dot)
		dot.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
		dot.offset_left = -26.0
		dot.offset_top = -6.0
		dot.offset_right = -14.0
		dot.offset_bottom = 6.0


# Ảnh nhỏ ở đầu dòng: ảnh vật chứng hay chân dung thì cắt vuông, biểu tượng thì giữ nguyên hình và nhuộm màu mực.
func _new_thumbnail(picture: Texture2D) -> TextureRect:
	var thumbnail := TextureRect.new()
	var is_icon := picture == null or picture.get_width() <= ICON_PIXELS
	thumbnail.texture = picture
	thumbnail.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	thumbnail.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED if is_icon else TextureRect.STRETCH_KEEP_ASPECT_COVERED
	thumbnail.clip_contents = true
	thumbnail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	thumbnail.set_anchors_preset(Control.PRESET_CENTER_LEFT)
	var side := thumbnail_size * (0.62 if is_icon else 1.0)
	thumbnail.offset_left = 10.0 + (thumbnail_size - side) * 0.5
	thumbnail.offset_right = thumbnail.offset_left + side
	thumbnail.offset_top = -side * 0.5
	thumbnail.offset_bottom = side * 0.5
	if is_icon:
		thumbnail.self_modulate = ICON_TINT
	return thumbnail


# Hàng ảnh những người có liên quan; bấm vào thì mở trang của người ấy.
func _add_people_links(people: Array) -> void:
	var row := HFlowContainer.new()
	row.add_theme_constant_override(&"h_separation", 10)
	row.add_theme_constant_override(&"v_separation", 8)
	_detail.add_child(row)
	for person: String in people:
		var button := Button.new()
		button.theme_type_variation = &"RowButton"
		button.icon = _row_icon
		button.text = tr(_file.person_name(person))
		button.add_theme_constant_override(&"h_separation", 12)
		button.custom_minimum_size.y = 58.0
		button.mouse_filter = Control.MOUSE_FILTER_PASS
		button.add_child(_new_thumbnail(CaseArt.portrait(person)))
		button.pressed.connect(_follow.bind(TAB_PEOPLE, person))
		row.add_child(button)


# Lật sang trang của một mảnh hay một người khác.
func _follow(tab: String, id: String) -> void:
	_selected[tab] = id
	_detail_scroll.scroll_vertical = 0
	_open_tab(tab)


func _tab_of(id: String) -> String:
	match _file.piece(id).get("kind", ""):
		"testimony":
			return TAB_TESTIMONY
		"derived", "solved":
			return TAB_QUESTIONS
	return TAB_EVIDENCE


func _add_label(parent: Control, text: String, variation: StringName, is_struck: bool = false) -> void:
	var label := Label.new()
	label.text = text
	label.theme_type_variation = variation
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if is_struck:
		label.modulate.a = 0.5
	parent.add_child(label)


func _add_button(parent: Control, text: String, variation: StringName, action: Callable, icon: Texture2D = null) -> void:
	var button := Button.new()
	button.text = text
	button.theme_type_variation = variation
	button.icon = icon
	button.expand_icon = icon != null
	button.add_theme_constant_override(&"icon_max_width", 26)
	button.custom_minimum_size.y = 58.0
	button.mouse_filter = Control.MOUSE_FILTER_PASS
	if variation == &"AnswerButton":
		button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	else:
		button.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	button.pressed.connect(func() -> void:
		Sounds.play(&"tap")
		action.call())
	parent.add_child(button)


# Thẻ của các mảnh; "is_link" thì bấm vào để lật sang trang của mảnh ấy.
func _add_cards(ids: Array, is_link: bool = false) -> void:
	if ids.is_empty():
		return
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override(&"h_separation", 10)
	grid.add_theme_constant_override(&"v_separation", 10)
	_detail.add_child(grid)
	for id: String in ids:
		var card := CARD.instantiate() as PieceCard
		grid.add_child(card)
		card.fill(_file, id, _progress.is_broken(id))
		card.toggle_mode = false
		if is_link:
			card.mouse_filter = Control.MOUSE_FILTER_PASS
			card.pressed.connect(_follow.bind(_tab_of(id), id))
		else:
			card.mouse_filter = Control.MOUSE_FILTER_IGNORE
			card.focus_mode = Control.FOCUS_NONE


func _add_picture(picture: Texture2D) -> void:
	var frame := TextureRect.new()
	frame.texture = picture
	frame.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	frame.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	frame.custom_minimum_size.y = 230.0
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail.add_child(frame)


func _add_portrait_header(person: String, title: String, subtitle: String, place: String = "") -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override(&"separation", 20)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail.add_child(row)
	var picture := TextureRect.new()
	picture.texture = CaseArt.portrait(person)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.custom_minimum_size = Vector2(152.0, 190.0)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(picture)
	var words := VBoxContainer.new()
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(words)
	_add_label(words, title, &"InkTitle")
	_add_label(words, subtitle, &"InkSmall")
	if place:
		_add_label(words, place, &"InkSmall")


func _add_stamp(text: String) -> void:
	var stamp := Label.new()
	stamp.text = text
	stamp.theme_type_variation = &"StampLabel"
	stamp.size_flags_horizontal = Control.SIZE_SHRINK_END
	stamp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail.add_child(stamp)
	UiMotion.prepare(stamp)
	stamp.offset_transform_rotation = deg_to_rad(stamp_degrees)
	stamp.offset_transform_position.x = -stamp_inset


# Tên lời khai có dạng "Người: nội dung"; dưới tên người thì chỉ cần phần sau.
func _short_name(id: String) -> String:
	var text := tr(_file.piece_name(id))
	var cut := text.find(": ")
	if cut < 0 or not _file.piece(id).has("who"):
		return text
	return text[cut + 2].to_upper() + text.substr(cut + 3)


func _pick_selected(ids: Array[String]) -> String:
	if ids.is_empty():
		return ""
	if not ids.has(_selected.get(_tab, "")):
		_selected[_tab] = ids[0]
	return _selected[_tab]


func _clear(page: Control) -> void:
	for child in page.get_children():
		page.remove_child(child)
		child.queue_free()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
