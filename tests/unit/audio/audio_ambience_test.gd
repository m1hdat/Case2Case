## Tiếng của ngôi nhà theo từng khu: gió to nhỏ khác nhau, tiếng lẻ trong nhà khác ngoài vườn.
extends MiniTest

const INDOOR_DB := -26.0
const GARDEN_DB := -10.0


func _make() -> Ambience:
	var ambience := Ambience.new()
	ambience.outdoor_zones = ["garden"]
	ambience.wind_indoor_db = INDOOR_DB
	ambience.wind_levels_db = {&"garden": GARDEN_DB}
	ambience.indoor_strays = ["creak_1"]
	ambience.outdoor_strays = ["owl_1"]
	return ambience


func test_wind_level_of_listed_zone_uses_its_own_level() -> void:
	var ambience := _make()
	expect_equal(ambience.wind_level(&"garden"), GARDEN_DB, "ngoài vườn nghe gió rõ")
	ambience.free()


func test_wind_level_of_other_zones_uses_indoor_level() -> void:
	var ambience := _make()
	expect_equal(ambience.wind_level(&"study"), INDOOR_DB, "phòng thường thì gió nghe xa")
	ambience.free()


func test_strays_outdoors_differ_from_indoors() -> void:
	var ambience := _make()
	expect_equal(ambience.strays_of(&"garden"), PackedStringArray(["owl_1"]), "ngoài vườn có tiếng cú")
	expect_equal(ambience.strays_of(&"study"), PackedStringArray(["creak_1"]), "trong nhà có tiếng gỗ")
	ambience.free()
