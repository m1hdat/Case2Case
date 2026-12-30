## Phóng cỡ chữ: chữ nhỏ phóng đủ, chữ to phóng ít, đổi đi đổi lại không bị lệch.
extends MiniTest

const SMALL := 20
const HUGE := 60


func _make() -> Theme:
	var theme := Theme.new()
	theme.set_font_size(&"font_size", &"Label", SMALL)
	theme.set_font_size(&"font_size", &"BigTitleLabel", HUGE)
	return theme


func test_scaled_small_text_grows_by_full_ratio() -> void:
	expect_equal(ThemeScale.scaled(SMALL, 1.3), 26, "20 phóng 1.3 lần")


func test_scaled_huge_text_grows_only_a_little() -> void:
	var size := ThemeScale.scaled(HUGE, 1.3)
	expect(size > HUGE and size < HUGE * 1.12, "60 chỉ được nhích lên, đang là %d" % size)


func test_scaled_keeps_order_of_sizes() -> void:
	var last := 0
	for size in range(16, 64):
		var now := ThemeScale.scaled(size, 1.3)
		expect(now >= last, "cỡ %d phóng ra %d, nhỏ hơn cỡ liền trước" % [size, now])
		last = now


func test_scaled_tight_box_gets_smaller_share() -> void:
	expect(ThemeScale.scaled(SMALL, 1.3, 0.5) < ThemeScale.scaled(SMALL, 1.3), "ô hẹp phóng ít hơn")


func test_apply_twice_starts_from_original_size() -> void:
	var theme := _make()
	ThemeScale.apply(theme, 1.3)
	ThemeScale.apply(theme, 1.3)
	expect_equal(theme.get_font_size(&"font_size", &"Label"), 26, "không phóng chồng lên nhau")
	ThemeScale.apply(theme, 1.0)
	expect_equal(theme.get_font_size(&"font_size", &"Label"), SMALL, "về đúng cỡ gốc")
	expect_equal(theme.get_font_size(&"font_size", &"BigTitleLabel"), HUGE, "về đúng cỡ gốc")


func test_fitting_long_line_shrinks_until_it_fits() -> void:
	var font := ThemeDB.fallback_font
	var width := font.get_string_size("Thanh tra Sugden", HORIZONTAL_ALIGNMENT_LEFT, -1, SMALL).x
	var size := ThemeScale.fitting(font, ["Harry Lee", "Thanh tra Sugden"], HUGE, width)
	expect(size < HUGE and size >= SMALL, "phải nhỏ lại vừa đủ, đang là %d" % size)
	expect(font.get_string_size("Thanh tra Sugden", HORIZONTAL_ALIGNMENT_LEFT, -1, size).x <= width, "tên dài nhất vẫn tràn")


func test_fitting_short_lines_keep_their_size() -> void:
	expect_equal(ThemeScale.fitting(ThemeDB.fallback_font, ["Harry Lee"], SMALL, 1000.0), SMALL, "đủ chỗ thì giữ nguyên")
