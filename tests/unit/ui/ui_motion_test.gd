## Giảm chuyển động: các màn chỉ mờ tỏ tại chỗ, không trượt và không rung.
extends MiniTest

const SLIDE := Vector2(40.0, 0.0)


# Cho một mảnh giao diện hiện ra rồi trả về độ lệch lúc bắt đầu.
func _offset_when_entering(is_calm: bool) -> Vector2:
	var control := Control.new()
	(Engine.get_main_loop() as SceneTree).root.add_child(control)
	UiMotion.is_calm = is_calm
	UiMotion.enter(control, SLIDE)
	var offset := control.offset_transform_position
	UiMotion.is_calm = false
	control.free()
	return offset


func test_enter_by_default_slides_in() -> void:
	expect_equal(_offset_when_entering(false), SLIDE, "lúc thường thì trượt từ độ lệch đã cho")


func test_enter_with_reduced_motion_stays_in_place() -> void:
	expect_equal(_offset_when_entering(true), Vector2.ZERO, "giảm chuyển động thì hiện tại chỗ")
