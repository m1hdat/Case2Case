## Tiếng nền phát ra từ một chỗ trong nhà: lò sưởi, đồng hồ, đài phun nước.
## Đặt trong Effects/<khu>: khu bị ẩn đi thì tiếng cũng lặng dần rồi dừng hẳn.
class_name SoundSpot
extends AudioStreamPlayer3D

## Tên sự kiện âm thanh, xem Sounds.
@export var event: StringName
@export var fade_seconds: float = 0.7

var _presence := 0.0


func _ready() -> void:
	stream = Sounds.stream(event)
	bus = Sounds.HOUSE_BUS
	set_process(stream != null)


func _process(delta: float) -> void:
	var presence := move_toward(_presence, 1.0 if is_visible_in_tree() else 0.0, delta / fade_seconds)
	if presence == _presence:
		return
	_presence = presence
	volume_db = Sounds.level(event) + linear_to_db(maxf(presence, 0.001))
	if presence <= 0.0:
		stop()
	elif not playing:
		# Mỗi lần vào phòng nghe một đoạn khác.
		play(randf() * stream.get_length())
