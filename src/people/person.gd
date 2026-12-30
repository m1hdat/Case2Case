## Một người đứng trong nhà, chạm vào để nói chuyện. Hình 3D nằm trong src/characters/figures/<mã>.glb.
class_name Person
extends Interactable

const REACH := 3.2
const HEAD_HEIGHT := 1.58
const BODY_RADIUS := 0.3
const BODY_HEIGHT := 1.75

var person_id := ""
var figure: Figure


## Tạo một người từ mã và tên.
static func create(id: String, title: String) -> Person:
	var person := Person.new()
	person.person_id = id
	person.display_name = title
	person.icon_name = "talk"
	person.reach = REACH
	person.marker_offset = Vector3(0.0, 1.22, 0.16)
	var capsule := CapsuleShape3D.new()
	capsule.radius = BODY_RADIUS
	capsule.height = BODY_HEIGHT
	person.add_child(_new_shape(capsule))
	# Phần thân đặc để không đi xuyên qua người.
	var body := StaticBody3D.new()
	body.collision_layer = Player.WORLD_LAYER
	body.collision_mask = 0
	body.name = "Body"
	var solid := CapsuleShape3D.new()
	solid.radius = BODY_RADIUS * 0.8
	solid.height = BODY_HEIGHT
	body.add_child(_new_shape(solid))
	person.add_child(body)
	if Figure.exists(id):
		person.figure = Figure.create(id)
		person.add_child(person.figure)
	return person


## Điểm giữa khuôn mặt, để Poirot nhìn vào khi nói chuyện.
func face_position() -> Vector3:
	return figure.face_position() if figure else to_global(Vector3.UP * HEAD_HEIGHT)


func set_available(available: bool) -> void:
	super(available)
	($Body as StaticBody3D).collision_layer = Player.WORLD_LAYER if available else 0


static func _new_shape(shape: Shape3D) -> CollisionShape3D:
	var node := CollisionShape3D.new()
	node.shape = shape
	node.position.y = BODY_HEIGHT * 0.5
	return node
