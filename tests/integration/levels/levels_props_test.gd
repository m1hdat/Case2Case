## Đồ vật chỉ có mặt ở một số chương: có thật trong nhà, và món nằm trên sàn mang theo bóng của chính nó.
extends MiniTest

const HOUSE := "res://src/levels/gorston_hall.tscn"
const CASE_FOLDER := "res://src/data/case_01"
const SHADOW_SHADER := "res://src/levels/materials/contact.gdshader"
## Quả cầu trên trụ che kín chỗ nó tì lên, tấm bảng tên thì áp trên cánh cửa: không cần bóng riêng.
const NOT_ON_THE_FLOOR: PackedStringArray = ["prop_ball_left", "prop_ball_right", "prop_name_card"]
## Chỗ tối nhất của bóng phải đậm ít nhất chừng này, 1 là đen hẳn.
const DARKEST_AT_LEAST := 0.5


func _house() -> Mansion:
	return (load(HOUSE) as PackedScene).instantiate() as Mansion


# Độ đậm nhất trong các tấm hứng bóng của một món, 0 khi món đó không có tấm nào.
func _darkest_shadow(prop: Node) -> float:
	var darkest := 0.0
	for node: MeshInstance3D in prop.find_children("*", "MeshInstance3D", true, false):
		for surface in node.mesh.get_surface_count():
			var material := node.mesh.surface_get_material(surface) as ShaderMaterial
			if material and material.shader.resource_path == SHADOW_SHADER:
				for color: Color in node.mesh.surface_get_arrays(surface)[Mesh.ARRAY_COLOR]:
					darkest = maxf(darkest, color.r)
	return darkest


func test_every_prop_of_every_act_is_in_the_house() -> void:
	var house := _house()
	for act: Dictionary in CaseFile.load_from(CASE_FOLDER).acts:
		var names: Array = act.get("props", [])
		for change: Array in act.get("props_after", {}).values() + act.get("props_gone", {}).values():
			names = names + change
		for prop: String in names:
			expect(house.prop_zones.has(prop), "%s nhắc tới \"%s\" nhưng nhà không khai báo" % [act.id, prop])
			expect(house.has_node("Manor/" + prop), "%s nhắc tới \"%s\" nhưng nhà không có món đó" % [act.id, prop])
	house.free()


func test_props_on_the_floor_bring_their_own_shadow() -> void:
	var house := _house()
	for prop in house.prop_zones:
		if not NOT_ON_THE_FLOOR.has(prop):
			var darkest := _darkest_shadow(house.get_node("Manor/" + prop))
			expect(darkest >= DARKEST_AT_LEAST, "%s không mang theo bóng (đậm nhất %.2f)" % [prop, darkest])
	house.free()
