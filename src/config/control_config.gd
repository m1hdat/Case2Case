## Thông số điều khiển, chỉnh trong control_config.tres mà không cần sửa code.
class_name ControlConfig
extends Resource

@export_group("Di chuyển")
## Tốc độ đi bộ (m/s).
@export var walk_speed: float = 2.6
## Độ nhanh khi tăng và giảm tốc (m/s²).
@export var acceleration: float = 14.0

@export_group("Nhìn")
## Góc quay (độ) cho mỗi pixel vuốt, tính theo khung 1280x720.
@export var look_degrees_per_pixel: float = 0.36
## Giới hạn ngẩng và cúi (độ).
@export var max_pitch_degrees: float = 75.0
## Độ bám tay của góc nhìn: nhỏ thì trôi mượt, lớn thì nhạy.
@export var look_smoothing: float = 30.0

@export_group("Nhịp bước")
## Tắt nếu người chơi dễ chóng mặt.
@export var head_bob_enabled: bool = true
## Biên độ nhấp nhô (m).
@export var head_bob_height: float = 0.022
## Quãng đường mỗi bước chân (m).
@export var step_length: float = 0.75

@export_group("Cảm ứng")
## Vùng dành cho cần đi, tính theo tỉ lệ màn hình: x là bề rộng từ mép trái, y là mép trên của vùng. Chỗ còn lại để xoay góc nhìn.
@export var joystick_area := Vector2(0.42, 0.35)
## Bán kính cần ảo (pixel).
@export var joystick_radius: float = 90.0
## Phần giữa cần ảo không có tác dụng (0-1).
@export var joystick_dead_zone: float = 0.15
## Nhấc tay trong khoảng này (giây) mới tính là chạm.
@export var tap_max_seconds: float = 0.3
## Ngón tay xê dịch dưới mức này (pixel) mới tính là chạm.
@export var tap_max_pixels: float = 16.0

@export_group("Tương tác")
## Quãng xa nhất mà cú chạm còn dò tới (m). Mỗi vật có tầm với riêng.
@export var sight_distance: float = 6.0
## Chạm cách vòng sáng trong khoảng này (pixel) thì vẫn tính là trúng.
@export var tap_assist_pixels: float = 70.0
## Thời gian máy quay lướt tới cảnh cận (giây).
@export var glide_seconds: float = 0.95
## Độ nhanh khi Poirot tự quay sang người đối diện: nhỏ thì từ tốn.
@export var turn_smoothing: float = 5.0
## Góc xoay vật (độ) cho mỗi pixel vuốt.
@export var inspect_degrees_per_pixel: float = 0.45
## Vật còn quay theo đà bao lâu sau khi buông tay: lớn thì dừng nhanh.
@export var inspect_friction: float = 3.5
## Thời gian cầm lên và đặt xuống (giây).
@export var inspect_transition_seconds: float = 0.35
