## Bảng trộn âm: tra độ to theo tên sự kiện.
extends MiniTest


func _make() -> SoundMix:
	var mix := SoundMix.new()
	mix.levels_db = {&"tap": -9.0, &"step_wood": -12.0, &"step_wood_3": -15.0}
	return mix


func test_level_of_listed_event_returns_its_row() -> void:
	expect_equal(_make().level_of(&"tap"), -9.0, "đúng dòng của nó")


func test_level_of_numbered_clip_shares_the_family_row() -> void:
	expect_equal(_make().level_of(&"step_wood_1"), -12.0, "bản đánh số dùng chung dòng step_wood")


func test_level_of_numbered_clip_prefers_its_own_row() -> void:
	expect_equal(_make().level_of(&"step_wood_3"), -15.0, "có dòng riêng thì dùng dòng riêng")


func test_level_of_unknown_event_keeps_clip_level() -> void:
	expect_equal(_make().level_of(&"bell"), 0.0, "không có trong bảng")
	expect_equal(_make().level_of(&"bell_2"), 0.0, "bản đánh số của tên lạ")


func test_level_of_longer_name_is_not_a_variant() -> void:
	expect_equal(_make().level_of(&"tap_soft"), 0.0, "đuôi không phải số thì là tiếng khác")
