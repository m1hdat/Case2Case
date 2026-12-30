## Chiếu một đoạn phim dựng ngay trong ngôi nhà: máy quay riêng, người đứng sẵn, tiếng và chữ chạy theo giờ của từng cảnh.
## Kịch bản nằm trong films.json của vụ án; cách ghi một cảnh xem ở hàm pose và length_of.
class_name FilmPlayer
extends Node3D

## Khung hình vật lý phải đợi sau khi đổi chỗ đứng, để ngôi nhà kịp hiện đúng các khu.
const SETTLE_FRAMES := 4
const MAX_DELTA := 0.1

@export var dip_seconds: float = 0.5
@export var skip_seconds: float = 0.35
@export var letters_per_second: float = 17.0
## Đọc xong còn được nhìn cảnh thêm chừng này.
@export var linger_seconds: float = 1.7
## Chạm sớm hơn thế này thì chưa sang cảnh kế, để khỏi lỡ tay.
@export var least_seconds: float = 0.7
## Máy quay cầm tay: lắc rất nhẹ quanh hướng nhìn.
@export var sway_degrees: float = 0.22
@export var shake_degrees: float = 1.5
## Cánh cửa bị húc thì giật chừng này.
@export var ram_degrees: float = 1.6
@export var shake_fade: float = 3.2
@export var dim_speed: float = 5.0

var options: GameOptions

var _house: Mansion
var _view: FilmView
var _environment: Environment
var _light := RoomLight.of_manor()
var _stand := Node3D.new()
var _camera := Camera3D.new()
var _figures: Dictionary[String, Figure] = {}
var _targets: Dictionary[String, Node3D] = {}
var _door: Node3D
var _door_yaw := 0.0
var _shot: Dictionary = {}
var _cues: Array = []
var _time := 0.0
var _length := 0.0
var _shake := 0.0
var _dim := 1.0
var _wanted_dim := 1.0
var _wants_next := false
var _is_skipped := false
var _rest_exposure := 1.0
var _rest_saturation := 1.0


## Nối với ngôi nhà, lớp chữ và môi trường ánh sáng. Gọi một lần.
func setup(house: Mansion, view: FilmView, environment: Environment) -> void:
	_house = house
	_view = view
	_environment = environment
	_rest_exposure = environment.tonemap_exposure
	_rest_saturation = environment.adjustment_saturation
	add_child(_stand)
	add_child(_camera)
	_camera.near = 0.06
	_view.tapped.connect(func() -> void: _wants_next = _time >= least_seconds)
	_view.skipped.connect(func() -> void: _is_skipped = true)
	set_process(false)


## Nạp trước người và tranh của phim trong lúc màn khác đang hiện, để phim chạy không khựng.
static func preload_film(shots: Array) -> void:
	for shot: Dictionary in shots:
		for entry: Dictionary in shot.get("people", []):
			for extension in [".glb", ".webp"]:
				ResourceLoader.load_threaded_request(Figure.FOLDER + entry.id + extension)


## Chiếu cả đoạn phim. Lúc trả về thì màn hình đang đen, máy quay đã về lại chỗ cũ.
func play(shots: Array) -> void:
	var observer := _house.observer
	var camera := get_viewport().get_camera_3d()
	_is_skipped = false
	_house.observer = _stand
	_house.set_props(PackedStringArray())
	_build_figures(shots)
	_camera.make_current()
	set_process(true)
	for shot: Dictionary in shots:
		await _run(shot)
		if _is_skipped:
			break
	set_process(false)
	_set_door({})
	Sounds.cue(&"")
	_view.clear_words()
	for id in _figures:
		_figures[id].queue_free()
	_figures.clear()
	_targets.clear()
	_environment.tonemap_exposure = _rest_exposure
	_environment.adjustment_saturation = _rest_saturation
	_house.observer = observer
	camera.make_current()


## Thời lượng của một cảnh: đủ lâu để đọc hết mọi dòng chữ trong đó.
static func length_of(shot: Dictionary, read_speed: float, linger: float) -> float:
	var longest: float = shot.seconds
	for cue: Dictionary in [{"at": 0.0, "caption": shot.get("caption", ""), "note": shot.get("card", {}).get("note", "")}] + shot.get("cues", []):
		for key in ["caption", "note"]:
			var text: String = TranslationServer.translate(cue.get(key, "")) if cue.get(key, "") else ""
			if text:
				longest = maxf(longest, cue.at + text.length() / read_speed + linger)
	return longest


## Chỗ đặt máy tại một thời điểm, "weight" từ 0 tới 1. eye, look: một điểm, hoặc cặp điểm đầu và cuối.
static func pose(shot: Dictionary, weight: float) -> Transform3D:
	var eye := _between(shot.eye, weight)
	var at := Transform3D(Basis.IDENTITY, eye).looking_at(_between(shot.look, weight))
	at.basis = at.basis.rotated(at.basis.z, deg_to_rad(shot.get("roll", 0.0)))
	return at


static func _between(points: Array, weight: float) -> Vector3:
	if points[0] is Array:
		return ClueSpot.to_vector(points[0]).lerp(ClueSpot.to_vector(points[1]), weight)
	return ClueSpot.to_vector(points)


func _process(delta: float) -> void:
	delta = minf(delta, MAX_DELTA)
	_time += delta
	while not _cues.is_empty() and _cues[0].at <= _time:
		_fire(_cues.pop_front())
	var is_calm := options != null and options.reduce_motion
	# Giảm chuyển động: máy đứng yên ở khuôn hình cuối của cảnh.
	var weight := 1.0 if is_calm else pow(clampf(_time / _length, 0.0, 1.0), _shot.get("pace", 1.0))
	if _shot.has("picture"):
		_view.zoom_picture(1.0 if is_calm else lerpf(1.0, _shot.get("zoom", 1.1), weight))
	elif _shot.has("eye"):
		_place_camera(weight, is_calm, delta)
	_dim = lerpf(_dim, _wanted_dim, 1.0 - exp(-dim_speed * delta))
	_environment.tonemap_exposure = _rest_exposure * _shot.get("light", 1.0) * _dim


func _place_camera(weight: float, is_calm: bool, delta: float) -> void:
	var at := pose(_shot, weight)
	if not is_calm:
		var sway: float = sway_degrees * _shot.get("sway", 1.0)
		var turn := Vector2(sin(_time * 0.83) + 0.6 * sin(_time * 1.71 + 1.0), sin(_time * 1.07 + 2.0) + 0.5 * sin(_time * 2.03)) * sway
		_shake *= exp(-shake_fade * delta)
		turn += Vector2(sin(_time * 47.0), sin(_time * 39.0 + 1.0)) * _shake * shake_degrees
		if _door:
			_door.rotation.y = _door_yaw + deg_to_rad(ram_degrees) * _shake * sin(_time * 61.0)
		at.basis = at.basis * Basis.from_euler(Vector3(deg_to_rad(turn.y), deg_to_rad(turn.x), 0.0))
	_camera.global_transform = at
	var fov: Variant = _shot.get("fov", 46.0)
	_camera.fov = lerpf(fov[0], fov[1], weight) if fov is Array else fov


# Một cảnh: đổi chỗ trong màn đen, sáng lên, chạy hết giờ hoặc tới khi người xem chạm, rồi tối lại.
func _run(shot: Dictionary) -> void:
	_view.clear_words()
	_view.set_picture(CaseArt.story(shot.picture) if shot.has("picture") else null)
	_shot = shot
	_time = 0.0
	_shake = 0.0
	_dim = shot.get("dim", 1.0)
	_wanted_dim = _dim
	_wants_next = false
	_cues = []
	_length = length_of(shot, letters_per_second, linger_seconds)
	_environment.adjustment_saturation = _rest_saturation * shot.get("saturation", 1.0)
	if shot.has("music"):
		Sounds.play_music(StringName(shot.music), shot.get("music_db", 0.0))
	# Cảnh không có tiếng riêng thì để tiếng của cảnh trước vang nốt.
	if shot.has("sound"):
		Sounds.cue(StringName(shot.sound))
	if shot.has("eye"):
		_stand.global_position = ClueSpot.to_vector(shot.stand)
		_show_people(shot.get("people", []))
		_set_door(shot.get("door", {}))
		for i in SETTLE_FRAMES:
			await get_tree().physics_frame
		await get_tree().create_timer(shot.get("settle", 0.0)).timeout
	_time = 0.0
	_cues = shot.get("cues", []).duplicate()
	_view.show_words(tr(shot.get("caption", "")), shot.get("card", {}))
	# Cảnh không có hình (không máy quay, không tranh) thì chỉ có chữ trên nền đen.
	if shot.has("eye") or shot.has("picture"):
		if shot.get("cut", false):
			_view.set_black(0.0)
		else:
			_view.dip(0.0, dip_seconds)
	while _time < _length and not _wants_next and not _is_skipped:
		await get_tree().process_frame
	if _wants_next or _is_skipped:
		Sounds.cue(&"")
	if shot.get("cut_out", false) and not _is_skipped:
		_view.set_black(1.0)
	else:
		await _view.dip(1.0, skip_seconds if _is_skipped or _wants_next else dip_seconds).finished


func _fire(cue: Dictionary) -> void:
	if cue.has("sound"):
		Sounds.cue(StringName(cue.sound))
	if cue.get("cut_music", false):
		Sounds.cut_music()
	if cue.has("caption") or cue.has("note"):
		_view.show_words(tr(cue.get("caption", "")), cue)
	if cue.has("middle"):
		_view.show_middle(tr(cue.middle), tr(cue.get("under", "")))
	_shake = maxf(_shake, cue.get("shake", 0.0))
	_wanted_dim = cue.get("dim", _wanted_dim)
	for id: String in cue.get("turn", {}):
		_targets[id].global_position = ClueSpot.to_vector(cue.turn[id])


# Dựng tạm một cánh cửa khép, mượn cánh của một cửa khác trong nhà: lúc chơi thì cửa phòng Simeon đã bị phá.
func _set_door(data: Dictionary) -> void:
	if _door:
		_door.queue_free()
		_door = null
	if data.is_empty():
		return
	var model := _house.leaf_of(StringName(data.like))
	if model == null:
		return
	_door = Node3D.new()
	add_child(_door)
	_door.position = ClueSpot.to_vector(data.at)
	_door_yaw = deg_to_rad(data.yaw)
	_door.rotation.y = _door_yaw
	_door.scale = ClueSpot.to_vector(data.scale)
	var copy := model.duplicate() as Node3D
	_door.add_child(copy)
	copy.transform = model.transform
	for mesh: MeshInstance3D in copy.find_children("*", "MeshInstance3D", true, false):
		mesh.layers = _house.layer_of(_house.zone_at(_stand.global_position))


func _build_figures(shots: Array) -> void:
	for shot: Dictionary in shots:
		for entry: Dictionary in shot.get("people", []):
			if _figures.has(entry.id):
				continue
			var figure := Figure.create(entry.id)
			var target := Node3D.new()
			figure.options = options
			figure.watched = target
			figure.hide()
			add_child(figure)
			add_child(target)
			figure.tree_exited.connect(target.queue_free)
			_figures[entry.id] = figure
			_targets[entry.id] = target


func _show_people(people: Array) -> void:
	for id in _figures:
		_figures[id].hide()
	for entry: Dictionary in people:
		var figure := _figures[entry.id as String]
		figure.position = ClueSpot.to_vector(entry.at)
		figure.rotation.y = deg_to_rad(entry.yaw)
		var zone := _house.zone_at(figure.position)
		figure.settle(_house.layer_of(zone), _light.at(zone, figure.position))
		_targets[entry.id as String].global_position = ClueSpot.to_vector(entry.see)
		figure.face_target_now()
		figure.show()
