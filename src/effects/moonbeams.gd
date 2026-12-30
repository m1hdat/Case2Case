## Dựng các vệt trăng xuyên qua cửa sổ phía nam của sảnh. Hướng khớp với trăng lúc nướng ánh sáng.
extends MeshInstance3D

@export var direction := Vector3(0.28, -0.62, -0.85)
@export var beam_length: float = 8.0
@export var sheets_per_window: int = 5
## Mỗi cửa sổ: tâm x, mép dưới, mép trên, nửa bề ngang.
@export var windows: Array[Vector4] = [Vector4(-4.1, 1.0, 5.4, 1.0), Vector4(4.1, 1.0, 5.4, 1.0), Vector4(0.0, 4.3, 6.6, 0.8)]
@export var wall_z: float = 8.0


func _ready() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var along := direction.normalized() * beam_length
	var normal := along.cross(Vector3.RIGHT).normalized()
	for window in windows:
		for sheet in sheets_per_window:
			var y := lerpf(window.y, window.z, (sheet + 0.5) / sheets_per_window)
			var left := Vector3(window.x - window.w, y, wall_z)
			var right := Vector3(window.x + window.w, y, wall_z)
			var corners := [left, right, right + along, left, right + along, left + along]
			var uvs := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]
			for i in corners.size():
				tool.set_normal(normal)
				tool.set_uv(uvs[i])
				tool.add_vertex(corners[i])
	mesh = tool.commit()
