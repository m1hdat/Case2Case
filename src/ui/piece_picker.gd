## Chọn một hay nhiều mảnh trong sổ tay: để chìa ra khi chất vấn, hoặc để ghép câu trả lời.
class_name PiecePicker
extends Control

signal _finished(is_confirmed: bool)

const CARD := preload("res://src/ui/piece_card.tscn")
## Tên nhóm lọc -> các loại mảnh; rỗng là tất cả.
const FILTERS: Dictionary[String, Array] = {
	"All": [],
	"Things": ["place", "object", "document"],
	"Words": ["testimony"],
	"Thoughts": ["observation", "derived", "solved"],
}

var _file: CaseFile
var _progress: CaseProgress
var _pieces: Array[String] = []
var _chosen: Array[String] = []
var _count := 1
var _tween: Tween

@onready var _ask: Label = %Ask
@onready var _claim: Label = %Claim
@onready var _filters: HBoxContainer = %Filters
@onready var _scroll: ScrollContainer = %Scroll
@onready var _grid: GridContainer = %Grid
@onready var _picture: TextureRect = %Picture
@onready var _name: Label = %PieceName
@onready var _text: Label = %PieceText
@onready var _back: Button = %BackButton
@onready var _confirm: Button = %ConfirmButton


func _ready() -> void:
	hide()
	_back.pressed.connect(func() -> void: _finish(false))
	_confirm.pressed.connect(func() -> void: _finish(true))
	for button: Button in _filters.get_children():
		button.pressed.connect(_apply_filter.bind(String(button.name)))


## Mở bảng chọn đúng "count" mảnh. Trả về các mã đã chọn, rỗng nếu bấm Thôi.
func pick(progress: CaseProgress, title: String, detail: String, confirm_text: String, count: int = 1, chosen: Array[String] = [], hidden: Array[String] = []) -> Array[String]:
	_progress = progress
	_file = progress.file
	_count = count
	_ask.text = title
	_claim.text = detail
	_confirm.text = confirm_text
	_pieces = progress.pieces()
	_pieces.reverse()
	_pieces = _pieces.filter(func(id: String) -> bool: return not hidden.has(id))
	_chosen = chosen.duplicate()
	_apply_filter("All")
	_show_piece(_chosen[-1] if not _chosen.is_empty() else "")
	_update_confirm()
	_animate(true)
	var is_confirmed: bool = await _finished
	_animate(false)
	var picked: Array[String] = []
	if is_confirmed:
		picked.assign(_chosen)
	return picked


func _finish(is_confirmed: bool) -> void:
	Sounds.play(&"tap")
	_finished.emit(is_confirmed)


func _apply_filter(filter: String) -> void:
	for button: Button in _filters.get_children():
		button.set_pressed_no_signal(String(button.name) == filter)
	for child in _grid.get_children():
		child.queue_free()
	var kinds: Array = FILTERS[filter]
	for id in _pieces:
		if kinds.is_empty() or kinds.has(_file.piece(id).kind):
			_add_card(id)
	_scroll.scroll_vertical = 0


func _add_card(id: String) -> void:
	var card := CARD.instantiate() as PieceCard
	_grid.add_child(card)
	card.fill(_file, id, _progress.is_broken(id))
	card.mouse_filter = Control.MOUSE_FILTER_PASS
	card.set_pressed_no_signal(_chosen.has(id))
	card.pressed.connect(_on_card_pressed.bind(card))


func _on_card_pressed(card: PieceCard) -> void:
	Sounds.play(&"paper")
	if card.button_pressed:
		_chosen.append(card.piece_id)
		if _chosen.size() > _count:
			_chosen.pop_front()
			for other: PieceCard in _grid.get_children():
				other.set_pressed_no_signal(_chosen.has(other.piece_id))
	else:
		_chosen.erase(card.piece_id)
	_show_piece(card.piece_id)
	_update_confirm()


func _show_piece(id: String) -> void:
	var data := _file.piece(id) if id else {}
	_name.text = tr(data.get("name", ""))
	_text.text = tr(data.get("text", "")) if id else tr("Chạm vào một mảnh để xem.")
	_picture.texture = CaseArt.piece(_file, id) if id else null
	_picture.visible = _picture.texture != null
	_name.visible = not _name.text.is_empty()


func _update_confirm() -> void:
	_confirm.disabled = _chosen.size() != _count
	if _count > 1:
		_confirm.text = "%s (%d/%d)" % [_confirm.text.get_slice(" (", 0), _chosen.size(), _count]


func _animate(is_opening: bool) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_trans(Tween.TRANS_SINE)
	if is_opening:
		modulate.a = 0.0
		show()
	_tween.tween_property(self, "modulate:a", 1.0 if is_opening else 0.0, 0.2)
	if not is_opening:
		_tween.tween_callback(hide)


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_finish(false)
