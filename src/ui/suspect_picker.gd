## Bàn buộc tội trong cảnh vạch mặt: ảnh các nghi phạm bày trên nỉ xanh. Khoanh một người rồi buộc tội.
class_name SuspectPicker
extends Control

signal _confirmed

const PHOTO := preload("res://src/ui/suspect_photo.tscn")
const COLUMNS := 6
## Góc nằm của từng tấm ảnh (độ): cố định, để bàn trông tự nhiên mà lần nào cũng như nhau.
const TURNS: Array[float] = [-2.4, 1.5, -0.8, 2.1, -1.5, 0.9, 1.8, -1.9, 0.7, -1.1, 2.3, -1.6]
## Khoảng trống tối thiểu giữa tên dài nhất và mỗi mép ảnh.
const NAME_MARGIN := 4.0

@export var max_column_width: float = 212.0
@export var deal_seconds: float = 0.32
@export var deal_stagger: float = 0.035

var _photos: Array[SuspectPhoto] = []
var _chosen := ""

@onready var _ask: Label = %Ask
@onready var _table: Control = %Table
@onready var _confirm: Button = %ConfirmButton


func _ready() -> void:
	hide()
	_confirm.pressed.connect(func() -> void: _confirmed.emit())
	resized.connect(_lay_out)


## Bày ảnh các nghi phạm và đợi người chơi buộc tội một người. Trả về mã người đó.
func pick(file: CaseFile, question: String, suspects: Array[String]) -> String:
	_chosen = ""
	_ask.text = question
	_confirm.text = tr("Buộc tội")
	_confirm.disabled = true
	for photo in _photos:
		photo.queue_free()
	_photos.clear()
	for id in suspects:
		_add_photo(id, tr(file.person_name(id)), tr(file.short_name(id)))
	modulate.a = 0.0
	show()
	_lay_out()
	_fit_names()
	Sounds.play(&"paper")
	for i in _photos.size():
		UiMotion.enter(_photos[i], Vector2(0.0, 60.0), deal_seconds, deal_stagger * i)
	create_tween().tween_property(self, "modulate:a", 1.0, 0.35)
	await _confirmed
	Sounds.play(&"accuse")
	await UiMotion.leave(self, 0.3).finished
	modulate.a = 1.0
	return _chosen


func _add_photo(id: String, person_name: String, caption: String) -> void:
	var photo: SuspectPhoto = PHOTO.instantiate()
	_table.add_child(photo)
	photo.setup(id, caption, CaseArt.portrait(id), TURNS[_photos.size() % TURNS.size()])
	photo.pressed.connect(_on_photo_pressed.bind(photo, person_name))
	_photos.append(photo)


func _on_photo_pressed(photo: SuspectPhoto, person_name: String) -> void:
	Sounds.play(&"tap")
	_chosen = photo.person_id
	for other in _photos:
		other.set_picked(other == photo)
	_confirm.disabled = false
	_confirm.text = tr("Buộc tội %s") % person_name


# Hai hàng ảnh chia đều quanh giữa bàn.
func _lay_out() -> void:
	if _photos.is_empty():
		return
	var rows := ceili(_photos.size() / float(COLUMNS))
	var cell := Vector2(minf(_table.size.x / COLUMNS, max_column_width), _table.size.y / rows)
	var left := (_table.size.x - cell.x * COLUMNS) * 0.5
	for i in _photos.size():
		var photo := _photos[i]
		photo.size = Vector2(photo.custom_minimum_size.x, minf(photo.custom_minimum_size.y, cell.y - 6.0))
		photo.position = Vector2(left, 0.0) + cell * Vector2(i % COLUMNS + 0.5, floori(i / float(COLUMNS)) + 0.5) - photo.size * 0.5


# Hạ cỡ chữ vừa đủ để tên dài nhất không bị cắt; mọi tên cùng một cỡ.
func _fit_names() -> void:
	var names := PackedStringArray()
	for photo in _photos:
		names.append(photo.name_label().text)
	var label := _photos[0].name_label()
	var width := _photos[0].custom_minimum_size.x - 44.0 - 2.0 * NAME_MARGIN
	var fit := ThemeScale.fitting(label.get_theme_font("font"), names, label.get_theme_font_size("font_size"), width)
	for photo in _photos:
		photo.set_name_size(fit)
