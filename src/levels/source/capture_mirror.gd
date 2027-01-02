extends SceneTree
## Chụp cả căn phòng quanh một điểm cho mỗi khu có gương, để materials/mirror.gdshader phản chiếu lại.
## Chạy lại khi đổi đồ đạc hoặc nướng lại nhà: godot --path . -s res://src/levels/source/capture_mirror.gd, rồi mở Godot để nhập ảnh.
## Ảnh trải theo góc: ngang là phương vị từ -180 đến 180 độ, giữa ảnh là hướng gương quay ra, dọc là từ đỉnh đầu xuống chân.

const OUT := "res://src/levels/textures/mirror_%s.png"
const POINTS := "res://src/levels/source/points.json"
const SIZE := 1024
## Lưu nửa độ sáng để ngọn đèn không bị cắt mất; shader nhân ngược lại.
const EXPOSURE := 0.5


func _init() -> void:
	_run()


func _run() -> void:
	await process_frame
	var facings := {"pilar": [0.0, 0.0, -1.0]}
	facings.merge(JSON.parse_string(FileAccess.get_file_as_string(POINTS)).mirrors)
	var house: Mansion = load("res://src/levels/gorston_hall.tscn").instantiate()
	var stand := Node3D.new()
	root.add_child(stand)
	house.observer = stand
	root.add_child(house)
	for door in house.doors():
		door.locked = true
	var air := WorldEnvironment.new()
	air.environment = Environment.new()
	air.environment.background_mode = Environment.BG_COLOR
	air.environment.background_color = Color.BLACK
	air.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	air.environment.tonemap_exposure = EXPOSURE
	root.add_child(air)
	var view := SubViewport.new()
	view.size = Vector2i(SIZE, SIZE)
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	view.world_3d = root.world_3d
	var camera := Camera3D.new()
	camera.fov = 90.0
	camera.near = 0.05
	view.add_child(camera)
	camera.make_current()
	for zone: String in facings:
		var room := house.bounds_of(zone)
		var eye := room.get_center()
		stand.global_position = Vector3(eye.x, room.position.y, eye.z)
		await create_timer(1.0).timeout
		var forward := Vector3(facings[zone][0], facings[zone][1], facings[zone][2])
		var side := forward.cross(Vector3.UP)
		var faces: Array[Image] = []
		var turns: Array[Basis] = []
		for look: Vector3 in [forward, -forward, -side, side, Vector3.UP, Vector3.DOWN]:
			camera.look_at_from_position(eye, eye + look, forward if absf(look.y) > 0.5 else Vector3.UP)
			for i in 3:
				await RenderingServer.frame_post_draw
			faces.append(view.get_texture().get_image())
			turns.append(camera.global_basis.inverse())
		_unroll(faces, turns, forward, side).save_png(ProjectSettings.globalize_path(OUT % zone))
		print("đã chụp ", OUT % zone, ", tâm ", eye)
	quit()


func _unroll(faces: Array[Image], turns: Array[Basis], forward: Vector3, right: Vector3) -> Image:
	var sheet := Image.create_empty(SIZE * 2, SIZE, false, Image.FORMAT_RGB8)
	for y in SIZE:
		var down := (y + 0.5) / SIZE * PI
		for x in SIZE * 2:
			var turn := ((x + 0.5) / (SIZE * 2) - 0.5) * TAU
			var ray := (right * sin(turn) + forward * cos(turn)) * sin(down) + Vector3.UP * cos(down)
			var best := 0
			var local := Vector3.ZERO
			for i in faces.size():
				var seen := turns[i] * ray
				if seen.z < local.z:
					local = seen
					best = i
			var u := (local.x / -local.z * 0.5 + 0.5) * SIZE
			var v := (0.5 - local.y / -local.z * 0.5) * SIZE
			sheet.set_pixel(x, y, faces[best].get_pixel(clampi(int(u), 0, SIZE - 1), clampi(int(v), 0, SIZE - 1)))
	return sheet
