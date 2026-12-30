## Chạy mọi tệp *_test.gd trong tests/unit và tests/integration, từ gốc dự án:
##   godot --headless --path . -s res://tests/run.gd
## Chỉ chạy các tệp có tên chứa một chữ: thêm "-- levels_walk" ở cuối.
## Mã thoát 0 khi tất cả đạt.
extends SceneTree


func _initialize() -> void:
	var failed := 0
	var total := 0
	for path in _find("res://tests/unit") + _find("res://tests/integration"):
		if not _is_wanted(path):
			continue
		var script := load(path) as GDScript
		if script == null or not script.can_instantiate():
			print("LỖI  không nạp được ", path)
			failed += 1
			continue
		for method in script.get_script_method_list():
			if not String(method.name).begins_with("test_"):
				continue
			var test: MiniTest = script.new()
			# Bài cần chờ vài khung hình thì tự await; bài thường trả về ngay.
			await test.call(method.name)
			total += 1
			if test.failures.is_empty():
				print("đạt  ", method.name)
			else:
				failed += 1
				print("HỎNG ", path.get_file(), " ", method.name)
				for line in test.failures:
					print("      ", line)
	print("%d bài, %d hỏng" % [total, failed])
	quit(1 if failed > 0 or total == 0 else 0)


func _is_wanted(path: String) -> bool:
	var words := OS.get_cmdline_user_args()
	return words.is_empty() or Array(words).any(func(word: String) -> bool: return path.contains(word))


func _find(folder: String) -> PackedStringArray:
	var found := PackedStringArray()
	for entry in ResourceLoader.list_directory(folder):
		if entry.ends_with("/"):
			found.append_array(_find(folder.path_join(entry.trim_suffix("/"))))
		elif entry.ends_with("_test.gd"):
			found.append(folder.path_join(entry))
	return found
