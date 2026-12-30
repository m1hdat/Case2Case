## Lời bênh trong cảnh vạch mặt: người vô tội thì không bằng chứng nào thắng được, hung thủ thì có.
extends MiniTest

const INNOCENT := {
	"lines": [["harry:angry", "Anh ấy ngồi trước mặt tôi."]],
	"replies": {"st_a|st_b": [["harry:calm", "Đấy, khớp cả."]]},
	"otherwise": [["harry:calm", "Cái đó thì dính gì?"]],
}
const GUILTY := {
	"lines": [],
	"ask": "Khi nào?",
	"accept": ["ev_right"],
	"reply": [["P", "Trước bữa tối."]],
	"wrong": ["sugden:smile", "Thì sao?"],
}


func test_innocent_no_piece_answers() -> void:
	var objection := Objection.new(INNOCENT)
	expect(not objection.can_be_answered(), "lời bênh người vô tội phải đứng vững")
	for piece in ["st_a", "st_b", "ev_right", ""]:
		expect(not objection.is_answered_by(piece), "mảnh %s không được thắng" % piece)


func test_innocent_known_piece_gets_its_own_reply() -> void:
	var objection := Objection.new(INNOCENT)
	expect(objection.reply_to("st_b")[0][1] == "Đấy, khớp cả.", "mảnh nằm trong nhóm phải có lời đáp riêng")
	expect(objection.reply_to("st_c")[0][1] == "Cái đó thì dính gì?", "mảnh khác thì đáp chung")


func test_guilty_right_piece_wins_and_others_fail() -> void:
	var objection := Objection.new(GUILTY)
	expect(objection.can_be_answered() and objection.is_answered_by("ev_right"), "đúng mảnh thì thắng")
	expect(objection.reply_to("ev_right") == GUILTY.reply, "đúng mảnh thì đọc lời kết")
	expect(objection.reply_to("ev_wrong") == [GUILTY.wrong], "sai mảnh thì bị cười lại")
