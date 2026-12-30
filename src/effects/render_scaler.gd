## Giữ game mượt trên máy yếu: vẽ không kịp thì hạ dần độ nét của hình 3D, và thôi vẽ ngôi nhà lúc một màn khác che kín nó. Chữ và giao diện luôn nét.
class_name RenderScaler
extends Node

## Các bậc nét, từ cao xuống thấp. 1 là đúng số điểm ảnh của màn hình.
@export var steps: PackedFloat32Array = [1.0, 0.85, 0.72, 0.6, 0.5]
## Ở mỗi bậc (trừ bậc cuối), một khung hình lâu hơn từng này mili giây thì xuống bậc kế. Càng xuống thấp càng phải chậm hơn mới xuống tiếp.
@export var limits_ms: PackedFloat32Array = [22.0, 24.0, 34.0, 42.0]
## Số khung hình gom lại cho mỗi lần xét.
@export var frames_per_check: int = 60
## Khung hình lâu hơn mức này là lúc tải cảnh, không tính.
@export var hitch_ms: float = 250.0
## Số hàng điểm ảnh nhiều nhất của hình 3D. Màn hình nhỏ mà dày điểm hơn thì mắt không thấy khác.
@export var most_lines: int = 1080
## Những màn che kín ngôi nhà khi đã hiện hẳn.
@export var covers: Array[Control] = []

var _step := 0
var _times := PackedFloat32Array()
var _last_usec := 0


func _ready() -> void:
	get_viewport().size_changed.connect(_apply)
	_apply()


func _process(_delta: float) -> void:
	var now := Time.get_ticks_usec()
	var frame_ms := (now - _last_usec) / 1000.0
	_last_usec = now
	var is_covered := covers.any(is_opaque)
	if get_viewport().disable_3d != is_covered:
		get_viewport().disable_3d = is_covered
		_times.clear()
	elif not is_covered:
		add_frame(frame_ms)


## Ghi nhận một khung hình có vẽ ngôi nhà; đủ số khung thì xét xem có phải hạ độ nét không.
func add_frame(frame_ms: float) -> void:
	if frame_ms > hitch_ms:
		return
	_times.append(frame_ms)
	if _times.size() < frames_per_check:
		return
	if _step < limits_ms.size() and typical_ms(_times) > limits_ms[_step]:
		_step += 1
		_apply()
	_times.clear()


## Sang chương mới thì thử nét hơn một bậc, phòng khi lần trước máy chỉ chậm nhất thời.
func try_sharper() -> void:
	_step = maxi(_step - 1, 0)
	_times.clear()
	_apply()


## Phần điểm ảnh theo mỗi chiều của hình 3D trên một màn hình cao `lines` hàng.
func scale_for(lines: int) -> float:
	return minf(1.0, float(most_lines) / maxi(lines, 1)) * steps[_step]


## Thời gian thường gặp của một khung hình: trung bình, bỏ một phần mười chậm nhất vì đó là những lần khựng lẻ tẻ.
static func typical_ms(times: PackedFloat32Array) -> float:
	var sorted := times.duplicate()
	sorted.sort()
	var kept := maxi(1, floori(sorted.size() * 0.9))
	var sum := 0.0
	for i in kept:
		sum += sorted[i]
	return sum / kept


## True khi control đã hiện hẳn, không còn mờ, nên không thấy gì phía sau.
static func is_opaque(control: Control) -> bool:
	var solid := control as ColorRect
	return control.is_visible_in_tree() and control.modulate.a >= 1.0 and (solid == null or solid.color.a >= 1.0)


func _apply() -> void:
	if is_inside_tree():
		get_viewport().scaling_3d_scale = scale_for(get_window().size.y)
