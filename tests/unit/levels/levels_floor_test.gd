## Biết đang ở khu nào và đang đi trên mặt sàn gì.
extends MiniTest

const ON_FLOOR := Vector3(1.0, 0.0, 1.0)


func _make() -> Mansion:
	var house := Mansion.new()
	house.zone_boxes = {AABB(Vector3.ZERO, Vector3(4, 3, 4)): &"room", AABB(Vector3(4, 0, 0), Vector3(4, 3, 4)): &"yard"}
	house.zone_floors = {&"yard": &"grass", &"room": &"stone"}
	house.floor_patches = {
		AABB(Vector3(1.8, -0.1, 1.8), Vector3(0.4, 0.4, 0.4)): &"gravel",
		AABB(Vector3(1.5, -0.1, 1.5), Vector3(1.0, 0.4, 1.0)): &"carpet",
	}
	return house


func test_zone_at_point_inside_box_returns_that_zone() -> void:
	var house := _make()
	expect_equal(house.zone_at(ON_FLOOR), &"room", "trong phòng")
	expect_equal(house.zone_at(Vector3(6, 0, 1)), &"yard", "ngoài sân")
	house.free()


func test_zone_at_point_outside_all_boxes_returns_nearest() -> void:
	var house := _make()
	expect_equal(house.zone_at(Vector3(-0.3, 0, 1)), &"room", "ngay trong khung cửa")
	house.free()


func test_floor_at_bare_floor_uses_zone_floor() -> void:
	var house := _make()
	expect_equal(house.floor_at(ON_FLOOR), &"stone", "sàn của phòng")
	expect_equal(house.floor_at(Vector3(6, 0, 1)), &"grass", "sàn của sân")
	house.free()


func test_floor_at_rug_wins_over_zone_floor() -> void:
	var house := _make()
	expect_equal(house.floor_at(Vector3(1.6, 0, 1.6)), &"carpet", "đứng trên thảm")
	house.free()


func test_floor_at_overlapping_patches_takes_the_first() -> void:
	var house := _make()
	expect_equal(house.floor_at(Vector3(2, 0, 2)), &"gravel", "hộp đứng trước thắng")
	house.free()


func test_floor_at_rug_does_not_reach_the_floor_above() -> void:
	var house := _make()
	expect_equal(house.floor_at(Vector3(2, 2.5, 2)), &"stone", "cao hơn tấm thảm thì không tính")
	house.free()


func test_floor_at_zone_without_floor_sounds_like_wood() -> void:
	var house := _make()
	house.zone_floors = {}
	expect_equal(house.floor_at(ON_FLOOR), &"wood", "mặc định là gỗ")
	house.free()
