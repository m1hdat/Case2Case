shader_type spatial;
// Gương trong nhà: soi lại ảnh căn phòng đã chụp sẵn (source/capture_mirror.gd), không phải vẽ cả phòng lần nữa nên nhẹ trên điện thoại.
// Tia phản chiếu được kéo tới đúng bức tường nó chạm, nên hình trong gương dịch theo chỗ đứng.
render_mode unshaded, fog_disabled, shadows_disabled;

uniform sampler2D room_tex : source_color, filter_linear, repeat_enable, hint_default_black;
// Hộp bao căn phòng và chỗ đặt máy lúc chụp.
uniform vec3 room_min;
uniform vec3 room_max;
uniform vec3 eye;
// Mặt gương quay về hướng nào; hướng đó nằm giữa ảnh chụp.
uniform vec3 facing = vec3(0.0, 0.0, -1.0);
// Kính tráng bạc cũ: hơi ngả màu và sẫm dần ở mép.
uniform vec3 glass : source_color = vec3(0.90, 0.92, 0.88);
// Nghịch đảo của EXPOSURE lúc chụp.
uniform float brightness = 2.0;
varying vec3 world_position;
varying vec3 world_normal;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 ray = reflect(normalize(world_position - CAMERA_POSITION_WORLD), normalize(world_normal));
	vec3 reach = (mix(room_min, room_max, step(vec3(0.0), ray)) - world_position) / ray;
	vec3 seen = normalize(world_position + ray * min(reach.x, min(reach.y, reach.z)) - eye);
	vec2 at = vec2(atan(dot(seen, cross(facing, vec3(0.0, 1.0, 0.0))), dot(seen, facing)) / TAU + 0.5, acos(clamp(seen.y, -1.0, 1.0)) / PI);
	// Ảnh lặp theo chiều ngang, nên giữ chiều dọc cách mép nửa điểm ảnh để đỉnh đầu và chân không dính vào nhau.
	float half_texel = 0.5 / float(textureSize(room_tex, 0).y);
	at.y = clamp(at.y, half_texel, 1.0 - half_texel);
	float rim = smoothstep(0.62, 1.0, length((UV - 0.5) * vec2(3.4, 2.75)));
	ALBEDO = textureLod(room_tex, at, 0.0).rgb * brightness * glass * mix(1.0, 0.45, rim);
}
