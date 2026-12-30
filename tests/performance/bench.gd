## Đo độ nặng của game ở các góc nhìn cố định (views.json), để so trước và sau mỗi đợt trên cùng một máy.
##   Máy tính:         godot --path . res://tests/performance/bench.tscn -- size=2400x1080
##   Tìm góc nặng nhất: godot --path . res://tests/performance/bench.tscn -- size=2400x1080 scan (thêm "scan=act_3 step=4.5" để quét một chương, thưa hơn)
##   Thử một bậc nét:  thêm "scale=0.6". Không ghi thì luôn vẽ đủ nét, không cho game tự hạ, để các lần đo so được với nhau.
##   Chỉ vài góc nhìn: thêm "only=hall_front_door,music_room".
##   Android:          bản xuất "Android bench" mở thẳng cảnh này, đọc kết quả bằng: adb logcat -s godot
## Dùng tệp lưu riêng, không đụng tới ván đang chơi.
extends Node

const VIEWS := "res://tests/performance/views.json"
const MAIN := "res://src/main.tscn"
const SAVE := "user://bench_save.json"
const OPTIONS := "user://bench_options.cfg"
const EYE := 1.6
const SCAN_ACTS := ["act_2", "act_3", "act_5"]
const SCAN_STEP := 3.2
const SCAN_TURNS := 8

var _main: Node
var _player: Player
var _file: Dictionary
var _act := ""


func _ready() -> void:
	_file = JSON.parse_string(FileAccess.get_file_as_string(VIEWS))
	await _load_game()
	var scanned := _word("scan")
	if scanned or OS.get_cmdline_user_args().has("scan"):
		await _scan(PackedStringArray([scanned]) if scanned else PackedStringArray(SCAN_ACTS), float(_word("step")) if _word("step") else SCAN_STEP)
	else:
		var only := _word("only").split(",", false)
		for view: Dictionary in _file.views:
			if only.is_empty() or only.has(view.name):
				await _measure(view)
	for path in [SAVE, OPTIONS]:
		if FileAccess.file_exists(path):
			DirAccess.remove_absolute(path)
	_say("done", {})
	get_tree().quit()


func _load_game() -> void:
	_set_window()
	await get_tree().process_frame
	var engine_ms := Time.get_ticks_msec()
	var scene := load(MAIN) as PackedScene
	var loaded_ms := Time.get_ticks_msec()
	_main = scene.instantiate()
	_main._store = SaveStore.new(SAVE)
	_main._options = GameOptions.new(OPTIONS)
	get_tree().root.add_child(_main)
	_player = _main._player
	await RenderingServer.frame_post_draw
	var drawn_ms := Time.get_ticks_msec()
	_hold_sharpness(float(_word("scale")) if _word("scale") else 1.0)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	_say("env", {
		"renderer": RenderingServer.get_current_rendering_method(),
		"driver": RenderingServer.get_current_rendering_driver_name(),
		"gpu": RenderingServer.get_video_adapter_name(),
		"api": RenderingServer.get_video_adapter_api_version(),
		"screen": "%dx%d" % [get_window().size.x, get_window().size.y],
		"scale": "%.2f" % get_viewport().scaling_3d_scale,
		"debug": OS.is_debug_build(),
	})
	_say("load", {"engine_ms": engine_ms, "main_scene_ms": loaded_ms - engine_ms, "title_ms": drawn_ms - loaded_ms})


# Trên máy tính, "size=2400x1080" mở cửa sổ không viền đúng cỡ màn hình điện thoại (Windows cắt bớt cửa sổ có viền).
func _set_window() -> void:
	var size := _word("size").split_floats("x", false)
	if size.size() == 2:
		get_window().borderless = true
		get_window().size = Vector2i(int(size[0]), int(size[1]))


# Giữ một độ nét suốt lần đo. Bản game cũ chưa có bộ tự hạ độ nét thì bỏ qua.
func _hold_sharpness(sharpness: float) -> void:
	get_viewport().disable_3d = false
	get_viewport().scaling_3d_scale = sharpness
	var scaler := _main.get_node_or_null("RenderScaler")
	if scaler:
		scaler.set_process(false)
		scaler.steps = PackedFloat32Array([sharpness])
		scaler.limits_ms = PackedFloat32Array()


# Giá trị của một tham số dòng lệnh dạng "tên=giá trị"; rỗng khi không có.
func _word(key: String) -> String:
	for word in OS.get_cmdline_user_args():
		if word.begins_with(key + "="):
			return word.trim_prefix(key + "=")
	return ""


func _measure(view: Dictionary) -> void:
	if view.act != _act:
		await _enter(view.act)
	var eye := ClueSpot.to_vector(view.eye)
	_look(eye, ClueSpot.to_vector(view.look))
	await get_tree().create_timer(_file.settle_seconds).timeout
	var screen := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(screen, true)
	var frames := PackedFloat32Array()
	var gpu := 0.0
	var cpu := 0.0
	var last := Time.get_ticks_usec()
	var end: int = last + int(_file.measure_seconds * 1e6)
	while last < end:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		frames.append((now - last) / 1000.0)
		last = now
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(screen)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(screen)
	var total := 0.0
	for each in frames:
		total += each
	frames.sort()
	var result := {
		"name": view.name,
		"fps": "%.1f" % (frames.size() * 1000.0 / total),
		"p95_ms": "%.1f" % frames[int(frames.size() * 0.95)],
		"worst_ms": "%.1f" % frames[-1],
		"gpu_ms": "%.2f" % (gpu / frames.size()),
		"cpu_ms": "%.2f" % (cpu / frames.size()),
	}
	result.merge(_weight())
	result["video_mb"] = roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0)
	result["texture_mb"] = roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0)
	result["buffer_mb"] = roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0)
	_say("view", result)


# Đứng ở nhiều điểm trong mỗi khu, quay đủ một vòng, rồi liệt kê góc nặng nhất của từng khu.
func _scan(acts: PackedStringArray, step: float) -> void:
	var house: Mansion = _main._house
	for act in acts:
		await _enter(act)
		for zone in house.zones():
			var heaviest := {}
			var busiest := {}
			for feet in _standing_points(zone, house.bounds_of(zone), step):
				_look(feet + Vector3.UP * EYE, feet + Vector3(0.0, EYE, 1.0))
				await get_tree().create_timer(0.35).timeout
				for turn in SCAN_TURNS:
					var eye := feet + Vector3.UP * EYE
					var target := eye + Vector3.BACK.rotated(Vector3.UP, TAU * turn / SCAN_TURNS)
					_look(eye, target)
					await RenderingServer.frame_post_draw
					await RenderingServer.frame_post_draw
					var seen := _weight()
					seen["eye"] = "%.1f,%.1f,%.1f" % [eye.x, eye.y, eye.z]
					seen["look"] = "%.1f,%.1f,%.1f" % [target.x, target.y, target.z]
					if heaviest.is_empty() or seen.triangles > heaviest.triangles:
						heaviest = seen
					if busiest.is_empty() or seen.draws > busiest.draws:
						busiest = seen
			if heaviest:
				_say("heaviest", {"act": act, "zone": zone}.merged(heaviest))
				_say("busiest", {"act": act, "zone": zone}.merged(busiest))


func _standing_points(zone: StringName, box: AABB, step: float) -> PackedVector3Array:
	var found := PackedVector3Array()
	var space := _player.get_world_3d().direct_space_state
	var columns := maxi(1, floori(box.size.x / step))
	var rows := maxi(1, floori(box.size.z / step))
	var starts := [box.end.y] if zone == &"garden" else [box.position.y + 1.0, box.position.y + 5.0]
	for column in columns:
		for row in rows:
			var at := box.position + Vector3((column + 0.5) * box.size.x / columns, 0.0, (row + 0.5) * box.size.z / rows)
			for start: float in starts:
				if start > box.end.y:
					continue
				var from := Vector3(at.x, start, at.z)
				var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 9.0, Player.WORLD_LAYER))
				if hit and hit.position.y > box.position.y - 0.5:
					found.append(hit.position)
	return found


func _enter(act: String) -> void:
	_act = act
	var started := Time.get_ticks_msec()
	var progress := CaseProgress.new(_main._file)
	_main._start_case(progress)
	_main._title.hide()
	_main._story.hide()
	progress.start_act(_main._file.act_index(act))
	_main._enter_house()
	_main._fade.hide()
	_main._resume_walking()
	# Giữ khung giờ và các nút như lúc chơi thật, nhưng không để sự kiện nào tự chạy.
	_main._is_busy = true
	_player.controls_enabled = false
	_player.set_physics_process(false)
	await RenderingServer.frame_post_draw
	_say("enter", {"act": act, "ms": Time.get_ticks_msec() - started})
	await get_tree().create_timer(0.6).timeout


func _look(eye: Vector3, target: Vector3) -> void:
	_player.global_position = eye + Vector3.DOWN * EYE
	_player._is_gliding = true
	_player.camera.top_level = true
	_player.camera.global_transform = Transform3D(Basis.IDENTITY, eye).looking_at(target)


func _weight() -> Dictionary:
	return {"draws": _count(RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME), "triangles": _count(RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)}


func _count(what: RenderingServer.ViewportRenderInfo) -> int:
	var sum := 0
	for kind: RenderingServer.ViewportRenderInfoType in [RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_CANVAS]:
		sum += RenderingServer.viewport_get_render_info(get_viewport().get_viewport_rid(), kind, what)
	return sum


func _say(kind: String, values: Dictionary) -> void:
	var parts := PackedStringArray(["BENCH", kind])
	for key in values:
		parts.append("%s=%s" % [key, values[key]])
	print("|".join(parts))
