## Màn chơi chính: nối ngôi nhà, Poirot, giao diện và diễn biến vụ án. Trình tự chương theo CASE-01.md mục 7.
extends Node3D

const CASE_LIST := "res://src/data/cases.json"
const KIND_STORY := "story"
const KIND_FINALE := "finale"
## Loại mảnh -> dòng đề trên mẩu giấy báo tin.
const NOTE_HEADINGS: Dictionary[String, String] = {
	"place": "Manh mối mới",
	"object": "Manh mối mới",
	"document": "Manh mối mới",
	"testimony": "Lời khai mới",
	"observation": "Tôi để ý thấy",
	"derived": "Tôi ghép lại được",
}

@export var theme: Theme
@export var config: ControlConfig
@export var fade_seconds: float = 0.9
## Bề ngang tấm ảnh chụp cảnh đang chơi, dùng cho màn tạm dừng.
@export var pause_photo_width: int = 960

# Danh sách vụ án trong cases.json. Vụ nào chưa có thư mục là chưa mở.
var _cases: Array = []
var _file: CaseFile
var _progress: CaseProgress
var _store := SaveStore.new()
var _options := GameOptions.new()
var _talk: TalkFlow
var _look: LookFlow
var _notebook_flow: NotebookFlow
var _finale: FinaleFlow
# True khi đang có một cảnh chạy (nói chuyện, khám, chuyển chương): không nhận chạm vào nhà.
var _is_busy := true

@onready var _player: Player = $Player
@onready var _house: Mansion = $GorstonHall
@onready var _director: CaseDirector = $CaseDirector
@onready var _ambience: Ambience = $Ambience
@onready var _film: FilmPlayer = $FilmPlayer
@onready var _environment: WorldEnvironment = $WorldEnvironment
@onready var _scaler: RenderScaler = $RenderScaler
@onready var _controls: TouchControls = %TouchControls
@onready var _marker: HotspotMarker = %HotspotMarker
@onready var _hud: Hud = %Hud
@onready var _clue_view: ClueView = %ClueView
@onready var _dialogue: DialogueView = %DialogueView
@onready var _notebook: NotebookView = %NotebookView
@onready var _inspector: InspectorView = %InspectorView
@onready var _picker: PiecePicker = %PiecePicker
@onready var _suspects: SuspectPicker = %SuspectPicker
@onready var _story: StoryView = %StoryView
@onready var _film_view: FilmView = %FilmView
@onready var _toasts: NoteToasts = %Toasts
@onready var _title: TitleMenu = %TitleMenu
@onready var _case_select: CaseSelect = %CaseSelect
@onready var _pause_view: PauseView = %PauseView
@onready var _ending: EndingView = %EndingView
@onready var _fade: ColorRect = %Fade


func _ready() -> void:
	_options.read()
	_options.changed.connect(_apply_options)
	_apply_options()
	_cases = (load(CASE_LIST) as JSON).data.cases
	_file = CaseFile.load_from(_cases[0].folder)
	_house.observer = _player
	_player.options = _options
	_story.options = _options
	_director.setup(_house, _player)
	_ambience.setup(_house, _player)
	_film.options = _options
	_film.setup(_house, _film_view, _environment.environment)
	_controls.move_changed.connect(func(direction: Vector2) -> void: _player.move_input = direction)
	_controls.look_dragged.connect(_player.look)
	_controls.tapped.connect(_on_tapped)
	_hud.notebook_pressed.connect(_on_notebook_pressed)
	_hud.menu_pressed.connect(_pause)
	_director.door_refused.connect(func(message: String) -> void: _toasts.add_remark(message, CaseArt.icon("close")))
	_inspector.detail_found.connect(_on_detail_found)
	_title.continue_pressed.connect(_on_play_pressed)
	_title.cases_pressed.connect(_on_cases_pressed)
	_case_select.back_pressed.connect(func() -> void:
		_open_title()
		_case_select.close())
	_case_select.play_pressed.connect(_on_play_pressed)
	_case_select.restart_pressed.connect(_on_restart_pressed)
	_case_select.chapter_pressed.connect(_on_chapter_pressed)
	_pause_view.continue_pressed.connect(_on_resume_pressed)
	_pause_view.home_pressed.connect(_on_home_pressed)
	_dialogue.line_shown.connect(_on_dialogue_line_shown)
	_dialogue.closing.connect(func() -> void: _director.hide_figure(null))
	var names := func(id: String) -> String: return tr(_file.person_name(id))
	_dialogue.set_names(names)
	_clue_view.set_names(names)
	_set_walking(false)
	_hud.hide()
	_open_title()


func _process(_delta: float) -> void:
	if _is_busy:
		_marker.dismiss()
		return
	_mark_reachable()
	var flag := _director.visit_flag()
	if flag:
		_progress.learn(flag)
		await _after_action()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		# Nút quay lại của Android đi cùng đường với phím Esc.
		for is_pressed in [true, false]:
			var event := InputEventAction.new()
			event.action = &"ui_cancel"
			event.pressed = is_pressed
			Input.parse_input_event(event)
	elif what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST:
		_save()


func _unhandled_input(event: InputEvent) -> void:
	if _is_busy:
		return
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_pause()
	elif event.is_action_pressed("open_notebook"):
		get_viewport().set_input_as_handled()
		_on_notebook_pressed()
	elif event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		_on_tapped(get_viewport().get_visible_rect().size * 0.5)


# ---------------------------------------------------------------- màn hình chính, chọn vụ án

func _open_title() -> void:
	# Nền đen đứng sau màn chính đang hiện dần, để cảnh trong nhà không loé lên lúc mở game.
	_fade.color.a = 1.0
	_fade.show()
	_ambience.is_heard = false
	Sounds.play_music(&"title_theme")
	_title.open(_options, _saved_place(_read_progress()))


# Ván đã lưu; null nếu chưa có hoặc tệp hỏng.
func _read_progress() -> CaseProgress:
	var progress := CaseProgress.new(_file)
	return progress if progress.from_dict(_store.read().get("case", {})) else null


# Chỗ đang chơi dở, ví dụ "Chương 3, 25/12". Rỗng nếu không có gì để chơi tiếp.
func _saved_place(progress: CaseProgress) -> String:
	if progress == null or not progress.has_more():
		return ""
	return "%s, %s" % [_act_label(progress.act()), tr(progress.act().date)]


func _act_label(act: Dictionary) -> String:
	return tr(act.label) if act.has("label") else tr("Chương %d") % act.chapter


func _on_cases_pressed() -> void:
	var progress := _read_progress()
	var folders: Array[Dictionary] = []
	for data: Dictionary in _cases:
		folders.append({
			"name": tr(data.name),
			"note": tr(data.note),
			"locked": not data.has("folder"),
			"solved": data.has("folder") and progress != null and progress.is_finished,
		})
	_case_select.open(folders, _case_sheet(progress), _options.reduce_motion)
	_title.close()


# Tờ mục lục các chương của vụ đang mở.
func _case_sheet(progress: CaseProgress) -> Dictionary:
	var chapters: Array[Dictionary] = []
	for i in _file.acts.size():
		var act: Dictionary = _file.acts[i]
		var can_replay := progress != null and progress.can_rewind_to(i)
		var is_now := progress != null and progress.has_more() and progress.act_index == i
		chapters.append({
			"label": _act_label(act),
			"title": tr(act.title),
			"date": tr(act.date),
			"state": "now" if is_now else "done" if can_replay else "locked",
			"index": i if can_replay else -1,
		})
	return {
		"name": tr(_cases[0].name),
		"place": tr(_cases[0].place),
		"play": tr("Bắt đầu") if progress == null else tr("Tiếp tục") if progress.has_more() else tr("Điều tra lại"),
		"can_restart": progress != null and progress.has_more(),
		"chapters": chapters,
	}


func _on_play_pressed() -> void:
	var progress := _read_progress()
	if progress == null or not progress.has_more():
		await _on_restart_pressed()
		return
	var place: Array = _store.read().get("player", [])
	_start_case(progress)
	await _leave_menus()
	if _progress.act().kind == KIND_STORY:
		await _run_act(_progress.act_index)
		return
	_enter_house()
	if place.size() == 4 and _progress.act().kind != KIND_FINALE:
		_player.place(ClueSpot.to_vector(place), place[3])
	await _play_in_house()


func _on_restart_pressed() -> void:
	var progress := _read_progress()
	if progress == null:
		progress = CaseProgress.new(_file)
	progress.restart()
	_start_case(progress)
	await _leave_menus()
	await _run_act(0)


func _on_chapter_pressed(act_index: int) -> void:
	var progress := _read_progress()
	progress.rewind_to(act_index)
	_start_case(progress)
	await _leave_menus()
	await _run_act(act_index)


func _leave_menus() -> void:
	Sounds.play_music(&"")
	_fade.color.a = 1.0
	_fade.show()
	for menu: Control in [_title, _case_select]:
		if menu.visible:
			await menu.close()


# ---------------------------------------------------------------- tạm dừng, lưu

func _pause() -> void:
	if _is_busy:
		return
	_is_busy = true
	_set_walking(false)
	_save()
	# Chụp cảnh đang chơi, không kèm khung giao diện, làm tấm ảnh trên bàn.
	_hud.hide()
	_marker.dismiss()
	_toasts.clear()
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	_pause_view.open(_options, _photo_of_view(), _pause_words())


func _photo_of_view() -> Texture2D:
	var image := get_viewport().get_texture().get_image()
	if image == null or image.is_empty():
		return null
	image.resize(pause_photo_width, roundi(pause_photo_width * image.get_height() / float(image.get_width())), Image.INTERPOLATE_BILINEAR)
	return ImageTexture.create_from_image(image)


func _pause_words() -> Dictionary:
	var act := _progress.act()
	var objective := _progress.objective()
	return {
		"chapter": "%s, %s" % [_act_label(act), tr(act.date)],
		"title": tr(act.title),
		"caption": tr(_file.room_name(_house.zone_at(_player.global_position))),
		"objective": tr(objective.text) if objective else "",
		"minutes": float(_progress.clock_minutes()),
	}


func _on_resume_pressed() -> void:
	_pause_view.close()
	_resume_walking()


func _on_home_pressed() -> void:
	_save()
	_progress = null
	_director.clear()
	_open_title()
	_pause_view.close()


func _start_case(progress: CaseProgress) -> void:
	_progress = progress
	_progress.learned.connect(_on_learned)
	_progress.question_opened.connect(_on_question_opened)
	if _notebook_flow:
		_notebook_flow.detach()
	_talk = TalkFlow.new(progress, _dialogue, _picker, _inspect)
	_look = LookFlow.new(progress, _player, _clue_view, _inspect)
	_notebook_flow = NotebookFlow.new(progress, _notebook, _picker, _inspect)
	_finale = FinaleFlow.new(progress, _dialogue, _picker, _suspects, _story)
	_notebook.mark_all_seen(progress)


func _save() -> void:
	if _progress == null:
		return
	var at := _player.global_position
	_store.write({"case": _progress.to_dict(), "player": [at.x, at.y, at.z, _player.rotation_degrees.y]})


func _apply_options() -> void:
	AudioServer.set_bus_volume_linear(0, _options.volume)
	AudioServer.set_bus_volume_linear(AudioServer.get_bus_index(Sounds.MUSIC_BUS), _options.music)
	ThemeScale.apply(theme, _options.text_scale)
	UiMotion.is_calm = _options.reduce_motion
	if TranslationServer.get_locale() == _options.language:
		return
	TranslationServer.set_locale(_options.language)
	# Những chữ đã ghép sẵn thì phải viết lại bằng thứ tiếng mới.
	if _pause_view.visible:
		_pause_view.set_words(_pause_words())
		_update_hud()
	elif _title.visible:
		_title.set_saved_place(_saved_place(_read_progress()))


# ---------------------------------------------------------------- chương

func _run_act(index: int) -> void:
	_is_busy = true
	_set_walking(false)
	_ambience.is_heard = false
	_toasts.clear()
	_progress.start_act(index)
	_save()
	var act := _progress.act()
	Sounds.play_music(&"")
	if act.has("film"):
		FilmPlayer.preload_film(_file.films[act.film])
	var before: Dictionary = _file.acts[index - 1] if index > 0 else {}
	await _story.show_title(_act_label(act), tr(act.title), _day_of(act), _day_of(before) if before else _day_of(act) - 1)
	_fade.hide()
	if act.has("film"):
		await _play_film(_file.films[act.film])
	if act.has("pictures"):
		Sounds.play_music(StringName(act.get("picture_music", "")))
		await _story.play(act.pictures)
		Sounds.play_music(&"")
		for picture: Dictionary in act.pictures:
			_progress.learn_all(picture.get("gives", []))
	if act.kind == KIND_STORY:
		await _next_act()
		return
	_fade.color.a = 1.0
	_fade.show()
	_story.close()
	_enter_house()
	await _play_in_house()


# Phim chạy ngay trong nhà nên thẻ chương phải nhường chỗ; xong thì màn hình đen, chờ chương sau.
func _play_film(shots: Array) -> void:
	_film_view.open()
	_story.hide()
	_ambience.is_heard = true
	await _film.play(shots)
	_ambience.is_heard = false
	_fade.color.a = 1.0
	_fade.show()
	_film_view.hide()


func _next_act() -> void:
	if _progress.act_index + 1 < _file.acts.size():
		await _run_act(_progress.act_index + 1)
		return
	# Hết truyện: đóng dấu hồ sơ, giữ lại để chơi lại từng chương.
	_progress.is_finished = true
	_save()
	_ending.open(tr(_file.rules.title), _ending_lines(), _options.reduce_motion)
	await _ending.closed
	_progress = null
	_director.clear()
	_story.hide()
	_open_title()
	_ending.close()


# Vài con số về cách người chơi phá án.
func _ending_lines() -> PackedStringArray:
	var found := _progress.pieces_found()
	var slips := _progress.slip_count
	var wrong := _progress.wrong_accusation_count
	return PackedStringArray([
		tr("Manh mối và lời khai đã ghi: %d trên %d.") % [found.x, found.y],
		tr("Chưa lần nào chìa nhầm bằng chứng.") if slips == 0 else tr("Chìa nhầm bằng chứng: %d lần.") % slips,
		tr("Chỉ đúng hung thủ ngay lần đầu.") if wrong == 0 else tr("Buộc tội nhầm người: %d lần.") % wrong,
	])


# Ngày trong tháng của một chương, lấy từ dạng "24/12".
func _day_of(act: Dictionary) -> int:
	return int((act.date as String).get_slice("/", 0))


func _enter_house() -> void:
	var start: Array = _progress.act().start
	# Trong hồ sơ, góc 0 là nhìn về phía cửa trước (+z), giống cách ghi của mọi người trong nhà.
	_player.place(ClueSpot.to_vector(start), start[3] + 180.0)
	_director.enter_act(_progress)
	_scaler.try_sharper()
	_ambience.is_heard = true
	Sounds.play_music(StringName(_progress.act().get("music", "")))
	_update_hud()


func _play_in_house() -> void:
	await get_tree().create_timer(0.35).timeout
	await _fade_to(0.0)
	if _progress.act().kind == KIND_FINALE:
		await _finale.run()
		_save()
		await _fade_to(1.0)
		await _next_act()
		return
	# Ván lưu có thể dừng ngay trước một sự kiện, hoặc lúc chương vừa xong: làm nốt việc ấy.
	await _after_action()


func _resume_walking() -> void:
	_update_hud()
	_set_walking(true)
	_is_busy = false


# Sau mỗi việc Poirot làm: người đi người đến, sự kiện tự xảy ra, lưu, và hết chương nếu đủ.
func _after_action() -> void:
	_is_busy = true
	_director.refresh()
	var event := _director.due_event()
	if event:
		await _play_event(event)
	_save()
	if not _progress.is_act_done():
		_resume_walking()
		return
	_set_walking(false)
	await _fade_to(1.0)
	await _next_act()


func _play_event(event: Dictionary) -> void:
	_set_walking(false)
	if event.get("fade", false):
		await _fade_to(1.0)
	_progress.learn_all(event.gives)
	_director.refresh()
	await _clue_view.open()
	await _clue_view.say(CaseLine.read_all(event.lines))
	_clue_view.close()
	if event.get("fade", false):
		await _fade_to(0.0)


# ---------------------------------------------------------------- chạm vào nhà

func _on_tapped(screen_position: Vector2) -> void:
	if _is_busy:
		return
	var target := _target_at(screen_position)
	if target == null:
		return
	_is_busy = true
	_set_walking(false)
	if target is Person:
		await _talk_to(target)
	elif target is ClueSpot:
		await _look.run(target)
	elif target is Inspectable:
		target.set_held(true)
		await _inspect(target.item_id)
		target.set_held(false)
	await _after_action()


func _talk_to(person: Person) -> void:
	var data: Dictionary = _file.people[person.person_id]
	_player.face(person.face_position())
	await _dialogue.open(person.person_id, tr(data.name), tr(data.role))
	_director.hide_figure(person)
	await _talk.run(person.person_id)
	# Ai phải đi thì đi trước khi màn hình nói chuyện khép lại.
	_director.refresh()
	await _dialogue.close()


func _inspect(item_id: String) -> void:
	_inspector.open(item_id, _file.items[item_id], tr(_file.piece_name(item_id)), _progress.knows(item_id))
	await _inspector.closed


func _on_detail_found(item_id: String) -> void:
	_progress.learn_all(_file.items[item_id].get("gives", []))


# Vòng sáng của mọi thứ trong tầm với; thứ gần giữa màn hình nhất hiện tên.
func _mark_reachable() -> void:
	var marks: Array[Dictionary] = []
	var focused := 0
	var best := INF
	var middle := get_viewport().get_visible_rect().size * 0.5
	for item: Interactable in _reachable():
		var at := _player.camera.unproject_position(item.marker_position())
		marks.append({"id": item.get_instance_id(), "at": at, "text": item.display_name, "icon": CaseArt.icon(item.icon_name)})
		if at.distance_to(middle) < best:
			best = at.distance_to(middle)
			focused = item.get_instance_id()
	_marker.show_marks(marks, focused)


func _target_at(screen_position: Vector2) -> Interactable:
	var nearest: Interactable = null
	var best := config.tap_assist_pixels
	for item in _reachable():
		var distance := screen_position.distance_to(_player.camera.unproject_position(item.marker_position()))
		if distance < best:
			best = distance
			nearest = item
	return nearest if nearest else _player.find_interactable_at(screen_position)


func _reachable() -> Array[Interactable]:
	var found: Array[Interactable] = []
	for item: Interactable in get_tree().get_nodes_in_group(Interactable.GROUP):
		if item.collision_layer != 0 and _player.can_reach(item):
			found.append(item)
	return found


# ---------------------------------------------------------------- sổ tay và báo tin

func _on_notebook_pressed() -> void:
	if _is_busy:
		return
	_is_busy = true
	_toasts.clear()
	_set_walking(false)
	await _notebook_flow.run()
	await _after_action()


func _on_learned(id: String) -> void:
	var piece := _file.piece(id)
	if not piece.is_empty() and piece.kind != "solved":
		_toasts.add_piece(tr(NOTE_HEADINGS[piece.kind]), tr(piece.name), CaseArt.piece(_file, id), CaseArt.kind_icon(piece.kind))


func _on_question_opened(id: String) -> void:
	_toasts.add_question(tr("Câu hỏi mới"), tr(_file.questions[id].text))


func _on_dialogue_line_shown(line: CaseLine) -> void:
	if _progress.act().kind != KIND_FINALE:
		return
	var speaker := _director.person(line.who)
	if speaker:
		_player.face(speaker.face_position())
		_director.hide_figure(speaker)


func _update_hud() -> void:
	var act := _progress.act()
	_hud.set_clock(tr(act.date), _progress.clock_minutes())
	var objective := _progress.objective()
	if objective:
		_hud.set_objective(objective.text, _progress.objective_count(objective), objective.done.size())
	else:
		_hud.set_objective("")
	_hud.set_badge(_notebook.has_unread(_progress))


func _set_walking(is_walking: bool) -> void:
	_player.controls_enabled = is_walking
	_controls.set_active(is_walking)
	_hud.set_shown(is_walking)


func _fade_to(alpha: float) -> void:
	_fade.show()
	var tween := create_tween().set_trans(Tween.TRANS_SINE)
	tween.tween_property(_fade, "color:a", alpha, fade_seconds)
	await tween.finished
	_fade.visible = alpha > 0.0
