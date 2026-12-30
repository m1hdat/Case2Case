## Diễn biến khi khám một chỗ ở hiện trường: máy quay lướt lại gần, Poirot nói, rồi có thể cầm vật lên xem.
class_name LookFlow
extends RefCounted

var _progress: CaseProgress
var _player: Player
var _view: ClueView
## Cho xem một vật: nhận mã vật, đợi xem xong.
var _inspect: Callable


func _init(progress: CaseProgress, player: Player, view: ClueView, inspect: Callable) -> void:
	_progress = progress
	_player = player
	_view = view
	_inspect = inspect


## Khám một chỗ.
func run(spot: ClueSpot) -> void:
	var data := spot.data
	var picture := CaseArt.piece(_progress.file, data.picture) if data.has("picture") else null
	_view.open()
	await _player.glide_to(ClueSpot.to_vector(data.view.at), ClueSpot.to_vector(data.view.look), data.view.fov)
	await _view.say(CaseLine.read_all(data.lines), picture)
	_progress.learn_all(data.get("gives", []))
	if data.has("inspect"):
		await _inspect.call(data.inspect)
	_view.close()
	await _player.glide_back()
