## Bày vụ án ra trong nhà theo từng chương: ai đứng đâu, khám được chỗ nào, cửa nào khoá, đồ vật nào có mặt.
## Đọc luật từ CaseProgress, không tự quyết định diễn biến.
class_name CaseDirector
extends Node3D

## Phát khi Poirot chạm cửa đang khoá.
signal door_refused(message: String)

var _progress: CaseProgress
var _house: Mansion
var _player: Player
# Mỗi chỗ đứng: {"entry": dữ liệu trong acts.json, "node": Person}
var _places: Array[Dictionary] = []
var _spots: Array[ClueSpot] = []
var _hidden_person: Person
var _light := RoomLight.of_manor()


## Nối với ngôi nhà và Poirot. Gọi một lần.
func setup(house: Mansion, player: Player) -> void:
	_house = house
	_player = player
	_house.zone_shown.connect(_on_zone_shown)
	for door in _house.doors():
		door.refused.connect(_on_door_refused)


## Dọn cảnh cũ và bày chương hiện tại.
func enter_act(progress: CaseProgress) -> void:
	clear()
	_progress = progress
	var act := progress.act()
	for entry: Dictionary in act.get("people", []):
		var person := Person.create(entry.person, tr(progress.file.person_name(entry.person)))
		person.zone = StringName(entry.zone)
		person.position = ClueSpot.to_vector(entry.at)
		person.rotation.y = deg_to_rad(entry.yaw)
		add_child(person)
		if person.figure:
			person.figure.watched = _player
			person.figure.options = _player.options
			person.figure.settle(_house.layer_of(person.zone), _light.at(person.zone, person.global_position))
		_places.append({"entry": entry, "node": person})
	for id: String in progress.file.clues:
		var data: Dictionary = progress.file.clues[id]
		if data.acts.has(act.id):
			var spot := ClueSpot.create(id, data)
			spot.zone = _house.zone_of_point(ClueSpot.to_vector(data.view.at))
			add_child(spot)
			_spots.append(spot)
	refresh()


## Cập nhật theo điều Poirot vừa biết: người tới hoặc đi, chỗ khám mở ra, cửa khoá hay mở.
func refresh() -> void:
	var placed := {}
	for place in _places:
		var entry: Dictionary = place.entry
		var person: Person = place.node
		var is_here: bool = _progress.allows(entry) and not placed.has(entry.person)
		if is_here:
			placed[entry.person] = true
		person.set_meta(&"is_here", is_here)
		_show(person, is_here)
	for spot in _spots:
		_show(spot, _progress.allows(spot.data))
	for door in _house.doors():
		door.locked = _lock_of(String(door.name)) != ""
	_house.set_props(_progress.props())


## Gỡ mọi người và mọi chỗ khám.
func clear() -> void:
	for place in _places:
		(place.node as Person).queue_free()
	for spot in _spots:
		spot.queue_free()
	_places.clear()
	_spots.clear()
	_hidden_person = null


## Người đang có mặt với mã này, hoặc null.
func person(id: String) -> Person:
	for place in _places:
		var node: Person = place.node
		if node.person_id == id and node.get_meta(&"is_here"):
			return node
	return null


## Tạm giấu hình 3D của một người trong lúc chân dung của họ đang hiện; null để hiện lại.
func hide_figure(who: Person) -> void:
	if _hidden_person:
		# Người ấy có thể đã rời phòng trong lúc nói chuyện.
		_hidden_person.visible = _house.is_shown(_hidden_person.zone) and _hidden_person.get_meta(&"is_here", false)
	_hidden_person = who
	if who:
		who.visible = false


## Sự kiện tự xảy ra đang chờ (khi đủ điều kiện), hoặc rỗng.
func due_event() -> Dictionary:
	for event: Dictionary in _progress.act().get("events", []):
		if _progress.allows(event) and not _progress.knows_all(event.gives):
			return event
	return {}


## Cờ ghi nhận khi Poirot bước vào khu đang đứng, rỗng nếu không có gì mới.
func visit_flag() -> String:
	var flag: String = _progress.act().get("visits", {}).get(String(_house.current_zone()), "")
	return "" if flag.is_empty() or _progress.knows(flag) else flag


func _show(item: Interactable, is_here: bool) -> void:
	item.set_available(is_here)
	item.visible = is_here and _house.is_shown(item.zone)


func _on_zone_shown(zone: StringName, is_shown: bool) -> void:
	for place in _places:
		var node: Person = place.node
		if node.zone == zone and node != _hidden_person:
			node.visible = is_shown and node.get_meta(&"is_here", false)
	for spot in _spots:
		if spot.zone == zone:
			spot.visible = is_shown and _progress.allows(spot.data)


func _lock_of(door_name: String) -> String:
	for lock: Dictionary in _progress.act().get("locked", []):
		if lock.door == door_name and _progress.allows(lock):
			return lock.text
	return ""


func _on_door_refused(door: SwingDoor) -> void:
	var message := _lock_of(String(door.name)) if _progress else ""
	if message:
		door_refused.emit(tr(message))
