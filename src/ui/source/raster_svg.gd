## Đổi mọi tệp SVG trong một thư mục sang PNG đúng cỡ ghi trong tệp:
##   godot --headless -s res://src/ui/source/raster_svg.gd -- <thư mục svg> <thư mục png>
extends SceneTree


func _init() -> void:
	var folders := OS.get_cmdline_user_args()
	for file in DirAccess.get_files_at(folders[0]):
		if file.ends_with(".svg"):
			var picture := Image.new()
			var result := picture.load_svg_from_string(FileAccess.get_file_as_string(folders[0].path_join(file)))
			picture.save_png(folders[1].path_join(file.replace(".svg", ".png")))
			print(file, " ", picture.get_size(), " ", error_string(result))
	quit()
