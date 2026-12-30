## Lớp nền gọn cho bài kiểm thử khi máy chưa cài gdUnit4. Mỗi hàm test_* là một bài.
class_name MiniTest
extends RefCounted

var failures := PackedStringArray()


func expect(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)


func expect_equal(actual: Variant, wanted: Variant, message: String = "") -> void:
	if actual != wanted:
		failures.append("%s: được %s, đáng ra là %s" % [message, actual, wanted])
