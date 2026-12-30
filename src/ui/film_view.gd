## Lớp chữ và tranh của đoạn phim mở đầu: hai dải đen của màn ảnh rộng, lời dẫn, thẻ giới thiệu người, màn đen chuyển cảnh.
## Chỉ hiện những gì FilmPlayer đưa sang.
class_name FilmView
extends Control

## Người xem chạm để sang cảnh kế.
signal tapped
## Người xem muốn bỏ qua cả đoạn phim.
signal skipped

## Tỉ lệ khung hình của phần phim giữa hai dải đen.
@export var film_ratio: float = 2.39
## Dải đen dưới luôn đủ cao cho từng này dòng lời dẫn.
@export var caption_lines: int = 2
@export var caption_padding: float = 26.0
@export var word_seconds: float = 0.7
@export var word_delay: float = 0.45
@export var card_gap: float = 26.0
@export var picture_drop: float = 0.07

var _dip: Tween
var _words: Tween
var _middle_words: Tween

@onready var _picture: TextureRect = %Picture
@onready var _top: ColorRect = %Top
@onready var _bottom: ColorRect = %Bottom
@onready var _shade: TextureRect = %Shade
@onready var _caption: Label = %Caption
@onready var _card: Control = %Card
@onready var _name: Label = %Name
@onready var _note: Label = %Note
@onready var _black: ColorRect = %Black
@onready var _middle: Control = %Middle
@onready var _big: Label = %Big
@onready var _under: Label = %Under
@onready var _skip: Button = %SkipButton


func _ready() -> void:
	hide()
	UiMotion.prepare(_picture, Vector2(0.5, 0.42))
	resized.connect(_fit_bars)
	gui_input.connect(_on_gui_input)
	_skip.pressed.connect(_on_skip)


## Mở màn, đang đen hoàn toàn.
func open() -> void:
	clear_words()
	set_picture(null)
	set_black(1.0)
	_fit_bars()
	show()


## Tranh tĩnh thay cho cảnh trong nhà; null để nhìn vào nhà.
func set_picture(picture: Texture2D) -> void:
	_picture.texture = picture
	_picture.visible = picture != null


## Phóng gần dần bức tranh đang hiện. Tranh cao hơn khung phim nên hạ xuống một chút để không cắt mất đầu người.
func zoom_picture(zoom: float) -> void:
	_picture.offset_transform_scale = Vector2.ONE * zoom
	_picture.offset_transform_position.y = size.y * picture_drop


## Đặt ngay độ đen của màn, 0 là nhìn thấy cảnh.
func set_black(amount: float) -> void:
	if _dip:
		_dip.kill()
	_black.color.a = amount


## Đen dần hoặc sáng dần.
func dip(amount: float, seconds: float) -> Tween:
	if _dip:
		_dip.kill()
	_dip = create_tween().set_trans(Tween.TRANS_SINE)
	_dip.tween_property(_black, "color:a", amount, seconds)
	return _dip


## Lời dẫn ở dải đen dưới, và thẻ giới thiệu {"name", "note"} ở góc trái. Chữ rỗng thì không hiện.
func show_words(caption: String, card: Dictionary) -> void:
	_caption.text = caption
	_name.text = tr(card.get("name", ""))
	_name.visible = not _name.text.is_empty()
	_note.text = tr(card.get("note", ""))
	var has_card := not _note.text.is_empty()
	if _words:
		_words.kill()
	_words = create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	for item: CanvasItem in [_caption, _shade, _card]:
		item.modulate.a = 0.0
		if item == _caption or has_card:
			_words.tween_property(item, "modulate:a", 1.0, word_seconds).set_delay(word_delay)


## Dòng chữ lớn giữa màn (giờ xảy ra án mạng, một câu nói), kèm dòng nhỏ bên dưới. Chữ rỗng để cất đi.
func show_middle(text: String, under: String) -> void:
	if _middle_words:
		_middle_words.kill()
	_middle_words = create_tween().set_trans(Tween.TRANS_SINE)
	if text.is_empty():
		_middle_words.tween_property(_middle, "modulate:a", 0.0, word_seconds)
		return
	_big.text = text
	_big.theme_type_variation = &"FilmTime" if under.is_empty() else &"FilmQuote"
	_under.text = under
	_under.visible = not under.is_empty()
	_middle_words.tween_property(_middle, "modulate:a", 1.0, word_seconds)


## Cất mọi chữ.
func clear_words() -> void:
	for tween in [_words, _middle_words]:
		if tween:
			tween.kill()
	for item: CanvasItem in [_caption, _shade, _card, _middle]:
		item.modulate.a = 0.0


func _fit_bars() -> void:
	var line := _caption.get_theme_font("font").get_height(_caption.get_theme_font_size("font_size"))
	var bar := maxf((size.y - size.x / film_ratio) * 0.5, line * caption_lines + caption_padding)
	_top.offset_bottom = maxf((size.y - size.x / film_ratio) * 0.5, bar * 0.5)
	_bottom.offset_top = -bar
	_caption.offset_top = -bar
	_card.offset_bottom = -bar - card_gap
	_card.offset_top = _card.offset_bottom


func _on_skip() -> void:
	Sounds.play(&"tap")
	skipped.emit()


func _on_gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and event.pressed:
		tapped.emit()


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		tapped.emit()
	elif event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_on_skip()
