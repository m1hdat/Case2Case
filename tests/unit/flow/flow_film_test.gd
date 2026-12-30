## Máy chiếu phim: thời lượng đủ để đọc chữ, máy quay đi đúng đường.
extends MiniTest

const READ_SPEED := 10.0
const LINGER := 1.0


func test_length_keeps_the_written_seconds_when_text_is_short() -> void:
	expect_equal(FilmPlayer.length_of({"seconds": 6.0, "caption": "Ngắn"}, READ_SPEED, LINGER), 6.0)


func test_length_grows_until_the_caption_can_be_read() -> void:
	var shot := {"seconds": 2.0, "caption": "x".repeat(50)}
	expect_equal(FilmPlayer.length_of(shot, READ_SPEED, LINGER), 6.0)


func test_length_counts_the_card_note() -> void:
	var shot := {"seconds": 2.0, "card": {"name": "Ai đó", "note": "x".repeat(40)}}
	expect_equal(FilmPlayer.length_of(shot, READ_SPEED, LINGER), 5.0)


func test_length_counts_text_that_appears_later() -> void:
	var shot := {"seconds": 2.0, "cues": [{"at": 3.0, "caption": "x".repeat(20)}, {"at": 1.0, "sound": "thud"}]}
	expect_equal(FilmPlayer.length_of(shot, READ_SPEED, LINGER), 6.0)


func test_pose_moves_from_first_point_to_last_point() -> void:
	var shot := {"eye": [[0.0, 1.0, 0.0], [2.0, 1.0, 0.0]], "look": [[0.0, 1.0, -5.0], [2.0, 1.0, -5.0]]}
	expect(FilmPlayer.pose(shot, 0.0).origin.is_equal_approx(Vector3(0.0, 1.0, 0.0)), "bắt đầu ở điểm đầu")
	expect(FilmPlayer.pose(shot, 0.5).origin.is_equal_approx(Vector3(1.0, 1.0, 0.0)), "giữa cảnh ở giữa đường")
	expect(FilmPlayer.pose(shot, 1.0).origin.is_equal_approx(Vector3(2.0, 1.0, 0.0)), "kết thúc ở điểm cuối")


func test_pose_looks_at_the_target() -> void:
	var at := FilmPlayer.pose({"eye": [0.0, 1.0, 0.0], "look": [4.0, 1.0, 0.0]}, 0.3)
	expect((-at.basis.z).is_equal_approx(Vector3.RIGHT), "máy quay nhìn thẳng vào điểm đã ghi")


func test_pose_roll_tilts_without_turning_away() -> void:
	var at := FilmPlayer.pose({"eye": [0.0, 1.0, 0.0], "look": [0.0, 1.0, -4.0], "roll": 90.0}, 0.0)
	expect((-at.basis.z).is_equal_approx(Vector3.FORWARD), "nghiêng máy không đổi hướng nhìn")
	expect(not at.basis.y.is_equal_approx(Vector3.UP), "máy có nghiêng")
