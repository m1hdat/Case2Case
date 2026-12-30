## Tệp lưu thật trên đĩa: ghi rồi đọc lại, và không chết vì tệp hỏng.
extends MiniTest

const PATH := "user://kiem_thu_luu.json"


func _make() -> SaveStore:
	var store := SaveStore.new(PATH)
	store.erase()
	return store


func _put(text: String, path: String = PATH) -> void:
	var stream := FileAccess.open(path, FileAccess.WRITE)
	stream.store_string(text)
	stream.close()


func test_write_then_read_returns_the_same_case() -> void:
	var store := _make()
	expect(not store.has_save(), "bắt đầu chưa có ván nào")
	expect(store.write({"known": ["e1", "e2"], "note": "tiếng Việt"}), "ghi được")
	expect_equal(SaveStore.new(PATH).read(), {"known": ["e1", "e2"], "note": "tiếng Việt"}, "đọc lại y nguyên")
	store.erase()
	expect(not store.has_save(), "xoá xong thì không còn")


func test_write_replaces_the_older_save() -> void:
	var store := _make()
	store.write({"act": "one"})
	store.write({"act": "two"})
	expect_equal(store.read(), {"act": "two"}, "ván mới đè ván cũ")
	expect(not FileAccess.file_exists(PATH + ".tmp"), "không để lại tệp tạm")
	store.erase()


func test_read_damaged_or_foreign_file_returns_empty() -> void:
	var store := _make()
	for text: String in ["", "{hỏng", "[1, 2]", "{\"version\": 99, \"data\": {\"act\": \"one\"}}", "{\"version\": 1, \"data\": 5}"]:
		_put(text)
		expect_equal(store.read(), {}, "nội dung <%s>" % text)
	store.erase()


func test_half_written_temporary_file_does_not_hurt_the_save() -> void:
	var store := _make()
	store.write({"act": "one"})
	_put("{\"version\": 1, \"da", PATH + ".tmp")
	expect_equal(store.read(), {"act": "one"}, "ván cũ còn nguyên")
	expect(store.write({"act": "two"}), "lần ghi sau vẫn được")
	expect_equal(store.read(), {"act": "two"}, "ván mới")
	store.erase()
