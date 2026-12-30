## Nơi duy nhất phát âm thanh. Chỗ khác chỉ gọi tên sự kiện: Sounds.play(&"note").
## Tệp trong src/audio/clips đặt theo tên sự kiện; độ to và tiếng lặp vòng khai báo trong sound_mix.tres.
class_name Sounds
extends Node

const CLIP_PATHS: PackedStringArray = ["res://src/audio/clips/%s.ogg", "res://src/audio/clips/%s.wav"]
const MUSIC_BUS := &"Music"
const EFFECT_BUS := &"Effects"
## Tiếng của ngôi nhà: bước chân, cửa, lửa, gió. Ambience hạ cả nhóm khi không ở trong nhà.
const HOUSE_BUS := &"House"
const SILENT_DB := -60.0

static var _current: Sounds

@export var mix: SoundMix
## Số tiếng động có thể chồng lên nhau.
@export var voices: int = 8
@export var music_fade_seconds: float = 1.6
## Tiếng của cảnh đang kể tắt dần trong chừng này khi sang cảnh khác.
@export var cue_fade_seconds: float = 0.35

var _players: Array[AudioStreamPlayer] = []
var _streams: Dictionary[StringName, AudioStream] = {}
var _music: AudioStreamPlayer
var _music_name := &""
var _music_offset_db := 0.0
var _music_tween: Tween
var _cue: AudioStreamPlayer
var _cue_tween: Tween


func _enter_tree() -> void:
	_current = self


func _exit_tree() -> void:
	if _current == self:
		_current = null


func _ready() -> void:
	for i in voices:
		_players.append(_new_player(EFFECT_BUS))
	_music = _new_player(MUSIC_BUS)
	_cue = _new_player(EFFECT_BUS)


## Phát một tiếng động ngắn. Không có tệp thì im lặng. volume_db cộng thêm vào độ to trong bảng trộn.
static func play(event: StringName, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	if _current and event != &"":
		_current._play(event, volume_db, pitch, EFFECT_BUS)


## Như play, cho tiếng của ngôi nhà (bước chân, cửa).
static func play_in_house(event: StringName, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	if _current and event != &"":
		_current._play(event, volume_db, pitch, HOUSE_BUS)


## Tiếng gắn với một cảnh đang kể (tiếng thét, chuông điện thoại). Tiếng của cảnh trước tắt dần; tên rỗng là chỉ tắt.
static func cue(event: StringName) -> void:
	if _current:
		_current._change_cue(event)


## Đổi nhạc nền, hoà dần; tên rỗng là tắt nhạc. offset_db cộng thêm vào độ to trong bảng trộn;
## gọi lại cùng một bản với offset khác thì bản ấy chỉ to hoặc nhỏ dần.
static func play_music(event: StringName, offset_db: float = 0.0) -> void:
	if _current:
		_current._change_music(event, offset_db)


## Nhạc đứt ngang, không hoà dần.
static func cut_music() -> void:
	if _current:
		_current._cut_music()


## Âm thanh của một sự kiện, hoặc null. Dùng cho tiếng phát từ một chỗ trong phòng.
static func stream(event: StringName) -> AudioStream:
	return _current._find(event) if _current else null


## Độ to của một sự kiện trong bảng trộn.
static func level(event: StringName) -> float:
	return _current.mix.level_of(event) if _current else 0.0


func _play(event: StringName, volume_db: float, pitch: float, bus: StringName) -> void:
	var found := _find(event)
	if found == null:
		return
	var player := _free_player()
	player.stream = found
	player.bus = bus
	player.volume_db = mix.level_of(event) + volume_db
	player.pitch_scale = pitch
	player.play()


# Loa đang rảnh; hết chỗ thì lấy loa đã phát lâu nhất.
func _free_player() -> AudioStreamPlayer:
	var oldest := _players[0]
	for player in _players:
		if not player.playing:
			return player
		if player.get_playback_position() > oldest.get_playback_position():
			oldest = player
	return oldest


func _change_cue(event: StringName) -> void:
	if _cue_tween:
		_cue_tween.kill()
	if not _cue.playing:
		_begin(_cue, event)
		return
	_cue_tween = create_tween()
	_cue_tween.tween_property(_cue, "volume_db", SILENT_DB, cue_fade_seconds)
	_cue_tween.tween_callback(_begin.bind(_cue, event))


func _change_music(event: StringName, offset_db: float) -> void:
	if event == _music_name and offset_db == _music_offset_db:
		return
	var is_same := event == _music_name
	_music_name = event
	_music_offset_db = offset_db
	if _music_tween:
		_music_tween.kill()
	_music_tween = create_tween()
	if not is_same:
		if _music.playing:
			_music_tween.tween_property(_music, "volume_db", SILENT_DB, music_fade_seconds)
		_music_tween.tween_callback(_begin.bind(_music, event, SILENT_DB * 0.5))
	if _find(event):
		_music_tween.tween_property(_music, "volume_db", mix.level_of(event) + offset_db, music_fade_seconds)


func _cut_music() -> void:
	if _music_tween:
		_music_tween.kill()
	_music_name = &""
	_music_offset_db = 0.0
	_music.stop()


func _begin(player: AudioStreamPlayer, event: StringName, offset_db: float = 0.0) -> void:
	player.stop()
	player.stream = _find(event)
	if player.stream:
		player.volume_db = mix.level_of(event) + offset_db
		player.play()


func _find(event: StringName) -> AudioStream:
	if not _streams.has(event):
		_streams[event] = _load(event)
	return _streams[event]


func _load(event: StringName) -> AudioStream:
	if event == &"":
		return null
	for pattern in CLIP_PATHS:
		if ResourceLoader.exists(pattern % event):
			var found := load(pattern % event) as AudioStream
			if found is AudioStreamOggVorbis:
				found.loop = mix.loops.has(event)
			return found
	return null


func _new_player(bus: StringName) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.bus = bus
	add_child(player)
	return player
