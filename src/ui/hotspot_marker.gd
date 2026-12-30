## Vòng sáng đánh dấu những thứ chạm được trong tầm với. Thứ gần giữa màn hình nhất thì hiện cả tên.
class_name HotspotMarker
extends Control

@export var ring_color := Color(0.98, 0.82, 0.5)
@export var ring_radius: float = 21.0
@export var fade_speed: float = 6.0
@export var label_offset: float = 52.0
@export var font_size: int = 23
@export var icon_size: float = 25.0

class Mark:
	var at := Vector2.ZERO
	var alpha := 0.0
	var focus := 0.0
	var is_wanted := false
	var is_focused := false
	var text := ""
	var icon: Texture2D

var _marks: Dictionary[int, Mark] = {}
var _time := 0.0


## Cập nhật các thứ đang chạm được: mảng {"id", "at", "text", "icon"}. "focused" là id được hiện tên.
func show_marks(targets: Array[Dictionary], focused: int) -> void:
	for mark: Mark in _marks.values():
		mark.is_wanted = false
		mark.is_focused = false
	for target in targets:
		var mark: Mark = _marks.get_or_add(target.id, Mark.new())
		mark.at = target.at
		mark.text = target.text
		mark.icon = target.icon
		mark.is_wanted = true
		mark.is_focused = target.id == focused


## Tắt dần mọi vòng sáng.
func dismiss() -> void:
	show_marks([], 0)


## Số vòng sáng đang bật.
func count() -> int:
	return _marks.values().filter(func(mark: Mark) -> bool: return mark.is_wanted).size()


func _process(delta: float) -> void:
	_time += delta
	for id: int in _marks.keys():
		var mark := _marks[id]
		mark.alpha = move_toward(mark.alpha, 1.0 if mark.is_wanted else 0.0, fade_speed * delta)
		mark.focus = move_toward(mark.focus, 1.0 if mark.is_focused else 0.0, fade_speed * delta)
		if mark.alpha <= 0.0 and not mark.is_wanted:
			_marks.erase(id)
	queue_redraw()


func _draw() -> void:
	for mark: Mark in _marks.values():
		_draw_mark(mark)


func _draw_mark(mark: Mark) -> void:
	var pulse := 0.5 + 0.5 * sin(_time * 2.6)
	var size_now := lerpf(0.72, 1.0, mark.focus)
	var radius := ring_radius * size_now + 1.5 * pulse * mark.focus
	draw_circle(mark.at, radius, Color(0.05, 0.03, 0.02, 0.55 * mark.alpha), true, -1.0, true)
	var color := ring_color
	color.a = mark.alpha * lerpf(0.55, 0.95, mark.focus)
	draw_arc(mark.at, radius, 0.0, TAU, 48, color, 1.8, true)
	if mark.icon:
		var box := Vector2.ONE * icon_size * size_now
		draw_texture_rect(mark.icon, Rect2(mark.at - box * 0.5, box), false, color)
	if mark.focus <= 0.0:
		return
	var font := get_theme_default_font()
	var alpha := mark.alpha * mark.focus
	var width := font.get_string_size(mark.text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var from := mark.at + Vector2(-width * 0.5, label_offset)
	from.x = clampf(from.x, 12.0, maxf(size.x - width - 12.0, 12.0))
	draw_string_outline(font, from, mark.text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 8, Color(0.03, 0.015, 0.01, 0.8 * alpha))
	draw_string(font, from, mark.text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, Color(0.98, 0.92, 0.8, alpha))
