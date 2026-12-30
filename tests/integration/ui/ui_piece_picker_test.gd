## Bảng chọn mảnh trong sổ tay: bấm Thôi thì trả về danh sách rỗng, bấm xác nhận thì trả về đúng mảnh đã chọn.
extends MiniTest

const PICKER := "res://src/ui/piece_picker.tscn"
const CASE_FOLDER := "res://src/data/case_01"
const PIECE := "ev_blood"


# Mở bảng chọn thật, đợi một khung hình rồi để "act" bấm nút. Trả về thứ bảng chọn đưa lại.
func _pick(act: Callable) -> Variant:
	var tree := Engine.get_main_loop() as SceneTree
	var picker := (load(PICKER) as PackedScene).instantiate() as PiecePicker
	tree.root.add_child(picker)
	await tree.process_frame
	var progress := CaseProgress.new(CaseFile.load_from(CASE_FOLDER))
	progress.learn(PIECE)
	tree.process_frame.connect(func() -> void: act.call(picker), CONNECT_ONE_SHOT)
	# Biến có kiểu, giống hệt cách các màn chơi nhận kết quả: danh sách sai kiểu là hỏng ở đây.
	var picked: Array[String] = await picker.pick(progress, "Hỏi", "Gợi ý", "Đưa ra")
	picker.queue_free()
	return picked


func test_picker_back_button_returns_an_empty_list() -> void:
	var picked: Variant = await _pick(func(picker: PiecePicker) -> void: (picker.get_node("%BackButton") as Button).pressed.emit())
	expect(picked is Array, "bấm Thôi vẫn trả về một danh sách")
	expect_equal(picked, [] as Array[String], "không mảnh nào được chọn")


func test_picker_confirm_button_returns_the_chosen_piece() -> void:
	var picked: Variant = await _pick(func(picker: PiecePicker) -> void:
		for card: PieceCard in picker.get_node("%Grid").get_children():
			if card.piece_id == PIECE:
				card.button_pressed = true
				card.pressed.emit()
		(picker.get_node("%ConfirmButton") as Button).pressed.emit())
	expect_equal(picked, [PIECE] as Array[String], "đúng mảnh vừa chạm")
