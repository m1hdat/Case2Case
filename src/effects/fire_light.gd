## Ánh lửa bập bùng, cộng thêm lên ánh sáng đã nướng.
extends OmniLight3D

@export var flicker_amount: float = 0.35
@export var flicker_speed: float = 2.4

var _noise := FastNoiseLite.new()
var _time := 0.0

@onready var _base_energy := light_energy
@onready var _base_position := position


func _ready() -> void:
	_noise.seed = get_index()
	_noise.frequency = 0.6


func _process(delta: float) -> void:
	_time += delta * flicker_speed
	light_energy = _base_energy * (1.0 + flicker_amount * _noise.get_noise_1d(_time * 3.0))
	position = _base_position + 0.05 * Vector3(_noise.get_noise_1d(_time + 50.0), _noise.get_noise_1d(_time + 90.0), 0.0)
