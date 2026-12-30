## Tiếng của ngôi nhà: bước chân theo mặt sàn, gió, và những tiếng lẻ thỉnh thoảng vọng tới.
## Lửa, đồng hồ, đài phun nước, vòi nhỏ giọt nằm sẵn trong nhà, xem SoundSpot.
class_name Ambience
extends Node

## Khu ở ngoài trời.
@export var outdoor_zones: PackedStringArray = []
@export var step_variants: int = 4
## Gió nghe ở các khu không có tên trong wind_levels_db.
@export var wind_indoor_db: float = -26.0
## Khu -> gió to chừng nào: ngoài vườn rõ nhất, phòng bỏ trống và cầu thang sau gió lùa nhiều hơn phòng có lò sưởi.
@export var wind_levels_db: Dictionary[StringName, float] = {}
## Độ nhanh khi tiếng gió đổi theo chỗ đứng.
@export var wind_smoothing: float = 1.8
## Ngôi nhà lặng đi hoặc vang lại trong chừng này giây.
@export var fade_seconds: float = 1.2
## Tiếng lẻ trong nhà (gỗ cọt kẹt, gió rít khe cửa) và ngoài trời (cú).
@export var indoor_strays: PackedStringArray = []
@export var outdoor_strays: PackedStringArray = []
## Hai tiếng lẻ cách nhau ít nhất và nhiều nhất bao nhiêu giây.
@export var stray_wait := Vector2(14.0, 34.0)
## Tiếng lẻ vọng tới từ một chỗ cách Poirot chừng này mét, và cao hơn chừng này.
@export var stray_distance: float = 6.0
@export var stray_height: float = 2.4

## Người chơi có đang ở trong nhà không. Ở màn hình chính hay lúc xem tranh thì mọi tiếng của ngôi nhà lặng đi.
var is_heard := false

var _house: Mansion
var _last_step := 0
var _wind: AudioStreamPlayer
var _presence := 0.0
var _stray: AudioStreamPlayer3D
var _stray_timer := 0.0
var _last_stray := ""

@onready var _bus := AudioServer.get_bus_index(Sounds.HOUSE_BUS)


func _ready() -> void:
	AudioServer.set_bus_volume_linear(_bus, 0.0)


## Nối với ngôi nhà và Poirot.
func setup(house: Mansion, player: Player) -> void:
	_house = house
	player.stepped.connect(_on_stepped)
	_wind = AudioStreamPlayer.new()
	_wind.stream = Sounds.stream(&"wind")
	_wind.bus = Sounds.HOUSE_BUS
	_wind.volume_db = wind_indoor_db
	add_child(_wind)
	if _wind.stream:
		_wind.play()
	_stray = AudioStreamPlayer3D.new()
	_stray.bus = Sounds.HOUSE_BUS
	_stray.unit_size = stray_distance
	add_child(_stray)
	_stray_timer = randf_range(stray_wait.x, stray_wait.y)


## Độ to của tiếng gió ở một khu.
func wind_level(zone: StringName) -> float:
	return wind_levels_db.get(zone, wind_indoor_db)


## Những tiếng lẻ có thể nghe thấy khi đứng ở một khu.
func strays_of(zone: StringName) -> PackedStringArray:
	return outdoor_strays if outdoor_zones.has(String(zone)) else indoor_strays


func _process(delta: float) -> void:
	if _house == null:
		return
	var presence := move_toward(_presence, 1.0 if is_heard else 0.0, delta / fade_seconds)
	if presence != _presence:
		_presence = presence
		AudioServer.set_bus_volume_linear(_bus, presence * presence)
	_wind.volume_db = lerpf(_wind.volume_db, wind_level(_house.current_zone()), 1.0 - exp(-wind_smoothing * delta))
	# Trong phim mở đầu, máy quay chứ không phải Poirot đứng trong nhà: tiếng động đã dựng sẵn từng cảnh.
	if _presence >= 1.0 and _house.observer is Player:
		_stray_timer -= delta
		if _stray_timer <= 0.0:
			_stray_timer = randf_range(stray_wait.x, stray_wait.y)
			_play_stray(strays_of(_house.current_zone()))


# Một tiếng lẻ khác tiếng vừa nghe, từ một hướng bất kỳ quanh Poirot.
func _play_stray(names: PackedStringArray) -> void:
	var fresh := Array(names).filter(func(event: String) -> bool: return event != _last_stray)
	if fresh.is_empty():
		return
	_last_stray = fresh.pick_random()
	_stray.stream = Sounds.stream(StringName(_last_stray))
	_stray.volume_db = Sounds.level(StringName(_last_stray))
	_stray.pitch_scale = randf_range(0.94, 1.05)
	_stray.global_position = _house.observer.global_position + Vector3(stray_distance, stray_height, 0.0).rotated(Vector3.UP, randf() * TAU)
	_stray.play()


func _on_stepped() -> void:
	# Không lặp lại đúng tiếng vừa phát, nghe mới tự nhiên.
	_last_step = (_last_step + randi_range(1, step_variants - 1)) % step_variants
	var surface := _house.floor_at(_house.observer.global_position)
	Sounds.play_in_house(StringName("step_%s_%d" % [surface, _last_step + 1]), 0.0, randf_range(0.94, 1.06))
