## Poirot đi được khắp nhà: mọi khu đều tới được bằng chính va chạm của game, và ở mỗi chương thì người nào,
## chỗ khám nào cũng có chỗ đứng với tới, kể cả khi chương đó khoá vài cánh cửa.
extends MiniTest

const HOUSE := "res://src/levels/gorston_hall.tscn"
const CASE_FOLDER := "res://src/data/case_01"
const EYE_HEIGHT := 1.62
## Đứng cách người khác chừng này là nói chuyện được.
const TALK_DISTANCE := 1.8

static var _map: WalkableMap
static var _zone_names: Array[StringName] = []
static var _reached_zones: Dictionary[StringName, bool] = {}


# Dò một lần, dùng cho cả hai bài.
func _survey() -> void:
	if _map:
		return
	var tree := Engine.get_main_loop() as SceneTree
	var house := (load(HOUSE) as PackedScene).instantiate() as Mansion
	tree.root.add_child(house)
	await tree.physics_frame
	await tree.physics_frame
	var start: Array = CaseFile.load_from(CASE_FOLDER).acts[1].start
	_map = WalkableMap.new(house, Vector3(start[0], 0.0, start[2]))
	_zone_names = house.zones()
	for feet in _map.reached():
		_reached_zones[house.zone_at(feet)] = true
	house.free()


func _is_near(places: Array[Vector3], point: Vector3, distance: float, lift: float) -> bool:
	for feet in places:
		if (feet + Vector3.UP * lift).distance_squared_to(point) <= distance * distance:
			return true
	return false


# Mọi cửa có lúc bị khoá trong chương; chỉ tính cửa khoá ngay từ đầu chương, vì cửa khoá muộn hơn là do người chơi vừa làm xong một việc.
func _locked_at_start(act: Dictionary) -> Array[StringName]:
	var names: Array[StringName] = []
	for lock: Dictionary in act.get("locked", []):
		if not lock.has("needs"):
			names.append(StringName(lock.door))
	return names


func test_walk_every_zone_can_be_reached_from_the_front_door() -> void:
	await _survey()
	for zone in _zone_names:
		expect(_reached_zones.has(zone), "không đi tới được khu \"%s\"" % zone)


func test_walk_every_person_and_clue_is_within_reach() -> void:
	await _survey()
	var file := CaseFile.load_from(CASE_FOLDER)
	for act: Dictionary in file.acts:
		if not act.has("start"):
			continue
		var places := _map.reached(_locked_at_start(act))
		for entry: Dictionary in act.get("people", []):
			var at := ClueSpot.to_vector(entry.at)
			expect(_is_near(places, at, TALK_DISTANCE, 0.0), "%s: không tới gần được %s ở %s" % [act.id, entry.person, entry.zone])
		for id: String in file.clues:
			var clue: Dictionary = file.clues[id]
			if clue.acts.has(act.id):
				var reach: float = clue.get("reach", ClueSpot.DEFAULT_REACH)
				expect(_is_near(places, ClueSpot.to_vector(clue.at), reach, EYE_HEIGHT), "%s: không với tới được \"%s\"" % [act.id, id])


# Bản đồ ở trên dò từng ô nên không thấy gờ thấp vài phân; cầu thang phải thử bằng chính thân Poirot.
func test_walk_back_stairs_can_be_climbed_and_descended() -> void:
	var tree := Engine.get_main_loop() as SceneTree
	var house := (load(HOUSE) as PackedScene).instantiate() as Mansion
	var player := (load("res://src/player/player.tscn") as PackedScene).instantiate() as Player
	tree.root.add_child(house)
	tree.root.add_child(player)
	await tree.physics_frame
	await tree.physics_frame
	await _walk(player, Vector3(20.7, 0.05, -2.5), 90.0)
	expect(player.global_position.x < 14.2 and player.global_position.y > 3.9, "không lên hết cầu thang phụ: %s" % player.global_position)
	await _walk(player, Vector3(13.2, 4.05, -2.5), -90.0)
	expect(player.global_position.x > 20.2 and player.global_position.y < 0.1, "không xuống hết cầu thang phụ: %s" % player.global_position)
	player.free()
	house.free()


# Đi thẳng theo một hướng đủ lâu để qua hết cầu thang.
func _walk(player: Player, from: Vector3, yaw: float) -> void:
	player.place(from, yaw)
	player.move_input = Vector2.UP
	for i in 300:
		await (Engine.get_main_loop() as SceneTree).physics_frame
	player.move_input = Vector2.ZERO
