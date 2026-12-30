## Mỗi chỗ khám phải thuộc đúng căn phòng chứa nó: nhầm sang phòng khác (chẳng hạn phòng ở tầng dưới)
## thì nó không bao giờ hiện, và chương ấy kẹt.
extends MiniTest

const HOUSE := "res://src/levels/gorston_hall.tscn"
const CASE_FOLDER := "res://src/data/case_01"


func test_clue_spots_belong_to_the_room_they_are_in() -> void:
	var tree := Engine.get_main_loop() as SceneTree
	var house := (load(HOUSE) as PackedScene).instantiate() as Mansion
	var player := Player.new()
	var director := CaseDirector.new()
	tree.root.add_child(house)
	tree.root.add_child(director)
	await tree.physics_frame
	director.setup(house, player)
	var file := CaseFile.load_from(CASE_FOLDER)
	var checked := 0
	for index in file.acts.size():
		if not file.acts[index].has("start"):
			continue
		var progress := CaseProgress.new(file)
		progress.start_act(index)
		director.enter_act(progress)
		for spot: ClueSpot in director.find_children("*", "ClueSpot", false, false):
			if spot.is_queued_for_deletion():
				continue
			checked += 1
			expect_equal(spot.zone, house.zone_of_point(spot.position), "%s: khu của \"%s\"" % [file.acts[index].id, spot.clue_id])
	expect(checked >= file.clues.size(), "đã xét đủ mọi chỗ khám (%d)" % checked)
	director.free()
	player.free()
	house.free()
