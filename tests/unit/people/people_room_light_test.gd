## Ánh sáng đo sẵn: nội suy theo chỗ đứng, không lẫn tầng trên với tầng dưới.
extends MiniTest

const DARK := 0.0
const BRIGHT := 1.0
const UPSTAIRS := 4.0


# Mỗi điểm là [vị trí, độ sáng chung cho cả sáu mặt].
func _make(points: Array) -> RoomLight:
	var places := []
	var lights := []
	for point: Array in points:
		places.append_array([point[0].x, point[0].y, point[0].z])
		for i in RoomLight.NUMBERS_PER_POINT:
			lights.append(point[1])
	return RoomLight.new({"hall": {"at": places, "light": lights}})


func test_at_unknown_zone_returns_nothing() -> void:
	expect(_make([[Vector3.ZERO, BRIGHT]]).at(&"attic", Vector3.ZERO).is_empty(), "khu không có số đo")


func test_at_returns_one_colour_for_each_side() -> void:
	expect_equal(_make([[Vector3.ZERO, BRIGHT]]).at(&"hall", Vector3.ONE).size(), RoomLight.FACES, "đủ sáu mặt")


func test_at_between_two_points_is_their_average() -> void:
	var light := _make([[Vector3(-1, 0, 0), DARK], [Vector3(1, 0, 0), BRIGHT]])
	expect(is_equal_approx(light.at(&"hall", Vector3.ZERO)[0].x, 0.5), "đứng chính giữa")


func test_at_near_a_point_takes_mostly_its_light() -> void:
	var light := _make([[Vector3(-1, 0, 0), DARK], [Vector3(1, 0, 0), BRIGHT]])
	expect(light.at(&"hall", Vector3(0.8, 0, 0))[0].x > 0.95, "đứng sát chỗ sáng thì sáng")


func test_at_ignores_points_on_the_other_floor() -> void:
	var light := _make([[Vector3(0, UPSTAIRS, 0), BRIGHT], [Vector3(3, 0, 0), DARK]])
	expect_equal(light.at(&"hall", Vector3.ZERO)[0].x, DARK, "ánh sáng tầng trên không rọi xuống")
	expect(_make([[Vector3(0, UPSTAIRS, 0), BRIGHT]]).at(&"hall", Vector3.ZERO).is_empty(), "cả tầng không có số đo")
