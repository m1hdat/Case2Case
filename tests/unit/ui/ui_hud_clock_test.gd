## Giờ trên màn hình: viết theo lối của từng thứ tiếng.
extends MiniTest

const NINE_FIFTEEN := 21 * 60 + 15
const NOON := 12 * 60
const JUST_AFTER_MIDNIGHT := 5


func test_hour_in_vietnamese_uses_twenty_four_hours() -> void:
	expect_equal(Hud.hour_text(NINE_FIFTEEN, "vi"), "21:15", "tối")
	expect_equal(Hud.hour_text(JUST_AFTER_MIDNIGHT, "vi"), "00:05", "sau nửa đêm")


func test_hour_in_english_uses_the_old_british_form() -> void:
	expect_equal(Hud.hour_text(NINE_FIFTEEN, "en"), "9.15 p.m.", "tối")
	expect_equal(Hud.hour_text(NOON, "en"), "12.00 p.m.", "trưa")
	expect_equal(Hud.hour_text(JUST_AFTER_MIDNIGHT, "en"), "12.05 a.m.", "sau nửa đêm")
