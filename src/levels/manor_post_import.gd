## Gom lưới của manor.glb và grounds.glb theo khu (tên dạng "khu__vật liệu") và gắn vật liệu trong src/levels/materials.
@tool
extends EditorScenePostImport

const MATERIAL_DIR := "res://src/levels/materials/"
const SEPARATOR := "__"
## Vật liệu của grounds.glb có thêm chữ này ở đầu tên tệp vì dùng shader ngoài trời.
const OUTDOOR_PREFIX := "g"


func _post_import(scene: Node) -> Object:
	var prefix := OUTDOOR_PREFIX if "grounds" in get_source_file() else ""
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for surface in node.mesh.get_surface_count():
			var material_name: String = node.mesh.surface_get_material(surface).resource_name
			var path := MATERIAL_DIR + prefix + material_name.to_lower() + ".tres"
			if ResourceLoader.exists(path):
				node.mesh.surface_set_material(surface, load(path))
			else:
				push_error("Thiếu vật liệu " + path)
		if SEPARATOR in node.name:
			_move_to_zone(scene, node)
	return scene


func _move_to_zone(scene: Node, node: Node3D) -> void:
	var zone_name := String(node.name).get_slice(SEPARATOR, 0)
	var zone := scene.get_node_or_null(NodePath(zone_name))
	if zone == null:
		zone = Node3D.new()
		zone.name = zone_name
		scene.add_child(zone)
		zone.owner = scene
	node.owner = null
	node.reparent(zone, false)
	node.owner = scene
