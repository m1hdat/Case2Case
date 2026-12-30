## Khung khi đi lại trong nhà: ngày giờ, việc cần làm, nút sổ tay và nút tạm dừng.
class_name Hud
extends Control

signal notebook_pressed
signal menu_pressed

@export var margin: float = 0.0

var _objective_text := ""

@onready var _clock: Label = %Clock
@onready var _objective: Label = %Objective
@onready var _notebook: Button = %NotebookButton
@onready var _badge: Control = %Badge
@onready var _menu: Button = %MenuButton


func _ready() -> void:
	_badge.hide()
	_notebook.pressed.connect(func() -> void: notebook_pressed.emit())
	_menu.pressed.connect(func() -> void: menu_pressed.emit())
	get_viewport().size_changed.connect(_avoid_notch)
	_avoid_notch()


## Ngày và giờ trong truyện. "minutes" tính từ nửa đêm, -1 nếu chương không có đồng hồ.
func set_clock(date: String, minutes: int) -> void:
	_clock.text = "%s   %s" % [date, hour_text(minutes, TranslationServer.get_locale())] if minutes >= 0 else date


## Viết giờ theo lối của từng thứ tiếng: "21:15", hoặc "9.15 p.m." kiểu Anh.
static func hour_text(minutes: int, language: String) -> String:
	var hour := floori(minutes / 60.0) % 24
	if not language.begins_with("en"):
		return "%02d:%02d" % [hour, minutes % 60]
	return "%d.%02d %s" % [12 if hour % 12 == 0 else hour % 12, minutes % 60, "a.m." if hour < 12 else "p.m."]


## Việc cần làm; "total" lớn hơn 1 thì kèm số đã xong.
func set_objective(text: String, done: int = 0, total: int = 0) -> void:
	var full := tr(text)
	if total > 1:
		full += "  (%d/%d)" % [done, total]
	if full == _objective_text:
		return
	_objective_text = full
	var tween := create_tween().set_trans(Tween.TRANS_SINE)
	tween.tween_property(_objective, "modulate:a", 0.0, 0.18)
	tween.tween_callback(func() -> void: _objective.text = full)
	tween.tween_property(_objective, "modulate:a", 1.0, 0.35)


## Chấm đỏ trên nút sổ tay khi có ghi chép chưa đọc.
func set_badge(is_on: bool) -> void:
	_badge.visible = is_on


## Hiện hoặc ẩn cả khung.
func set_shown(is_shown: bool) -> void:
	if is_shown:
		UiMotion.enter(self, Vector2(0.0, -10.0), 0.35)
	elif visible:
		UiMotion.leave(self, 0.18)


# Màn hình điện thoại có thể khoét lỗ camera ở mép trái hoặc phải.
func _avoid_notch() -> void:
	var window := Vector2(DisplayServer.window_get_size())
	var safe := Rect2(DisplayServer.get_display_safe_area())
	var scale_to_canvas := get_viewport_rect().size.x / maxf(window.x, 1.0)
	if not DisplayServer.has_feature(DisplayServer.FEATURE_TOUCHSCREEN) or OS.has_feature("pc"):
		return
	offset_left = maxf(safe.position.x, 0.0) * scale_to_canvas
	offset_right = -maxf(window.x - safe.end.x, 0.0) * scale_to_canvas
