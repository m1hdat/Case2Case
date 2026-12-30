## Tự hạ độ nét của hình 3D: chỉ hạ khi máy thật sự chậm, và không hạ vì vài lần khựng.
extends MiniTest

const FRAMES := 10
const FAST := 16.0
const SLOW := 30.0
const VERY_SLOW := 50.0
const LINES := 1080


func _make() -> RenderScaler:
	var scaler := RenderScaler.new()
	scaler.steps = [1.0, 0.8, 0.6]
	scaler.limits_ms = [22.0, 40.0]
	scaler.frames_per_check = FRAMES
	return scaler


func _feed(scaler: RenderScaler, frame_ms: float, checks: int = 1) -> void:
	for i in FRAMES * checks:
		scaler.add_frame(frame_ms)


func test_scale_on_fast_phone_stays_full() -> void:
	var scaler := _make()
	_feed(scaler, FAST, 5)
	expect_equal(scaler.scale_for(LINES), 1.0, "máy khoẻ thì giữ nguyên độ nét")
	scaler.free()


func test_scale_on_slow_phone_goes_down_until_limit_of_that_step() -> void:
	var scaler := _make()
	_feed(scaler, SLOW)
	expect(is_equal_approx(scaler.scale_for(LINES), 0.8), "chậm thì xuống một bậc")
	_feed(scaler, SLOW, 3)
	expect(is_equal_approx(scaler.scale_for(LINES), 0.8), "bậc sau đòi chậm hơn mới xuống tiếp")
	_feed(scaler, VERY_SLOW, 4)
	expect(is_equal_approx(scaler.scale_for(LINES), 0.6), "quá chậm thì xuống bậc cuối và dừng ở đó")
	scaler.free()


func test_scale_after_a_few_hitches_stays_full() -> void:
	var scaler := _make()
	for i in FRAMES * 3:
		scaler.add_frame(VERY_SLOW * 3.0 if i % FRAMES == 0 else FAST)
	scaler.add_frame(scaler.hitch_ms * 10.0)
	expect_equal(scaler.scale_for(LINES), 1.0, "khựng lẻ tẻ và lúc tải cảnh không làm mờ hình")
	scaler.free()


func test_try_sharper_goes_up_one_step_only() -> void:
	var scaler := _make()
	_feed(scaler, VERY_SLOW, 2)
	scaler.try_sharper()
	expect(is_equal_approx(scaler.scale_for(LINES), 0.8), "sang chương thì thử nét hơn một bậc")
	scaler.try_sharper()
	scaler.try_sharper()
	expect_equal(scaler.scale_for(LINES), 1.0, "không vượt quá mức đầy đủ")
	scaler.free()


func test_scale_on_very_dense_screen_starts_lower() -> void:
	var scaler := _make()
	expect(is_equal_approx(scaler.scale_for(LINES * 2), 0.5), "màn quá dày điểm chỉ vẽ tới số hàng cần thiết")
	scaler.free()


func test_is_opaque_only_when_fully_shown() -> void:
	var tree := Engine.get_main_loop() as SceneTree
	var sheet := ColorRect.new()
	tree.root.add_child(sheet)
	await tree.process_frame
	sheet.color = Color.BLACK
	expect(RenderScaler.is_opaque(sheet), "tấm đen che kín")
	sheet.color.a = 0.5
	expect(not RenderScaler.is_opaque(sheet), "đang mờ dần thì vẫn thấy nhà")
	sheet.color.a = 1.0
	sheet.modulate.a = 0.9
	expect(not RenderScaler.is_opaque(sheet), "đang hiện dần thì vẫn thấy nhà")
	sheet.modulate.a = 1.0
	sheet.hide()
	expect(not RenderScaler.is_opaque(sheet), "đã ẩn thì không che")
	sheet.free()
