shader_type spatial;
// Vũng máu còn ướt và đỏ tươi (CASE-01.md mục 5): mặt chất lỏng phẳng, soi lại ngọn lửa trong lò sưởi gần nó.
// Hình phản chiếu tính thẳng từ vị trí miệng lò nên không cần chụp ảnh phòng, nhẹ trên điện thoại.
render_mode unshaded, fog_disabled, shadows_disabled;

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
// Miệng lò sưởi (mặt vuông góc với trục x): tâm, rồi nửa bề ngang và nửa chiều cao.
uniform vec3 hearth;
uniform vec2 hearth_half = vec2(0.85, 0.55);
uniform vec3 deep : source_color = vec3(0.37, 0.010, 0.014);
// Mép vũng máu mỏng nên tươi màu hơn.
uniform vec3 thin : source_color = vec3(0.60, 0.030, 0.030);
uniform float fire_energy = 2.6;
uniform float bake_range = 4.0;
// Cao độ trần của phòng.
uniform float ceiling_height = 7.8;
varying vec3 world_position;
varying vec3 world_normal;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

// Lửa nhìn thấy trong lòng lò; at chạy từ -1 tới 1 theo hai chiều của miệng lò.
vec3 flame(vec2 at) {
	float rise = at.y * 0.5 + 0.5;
	float drift = TIME * 0.62;
	// Mức mờ 3-4 của ảnh nhiễu: ngọn lửa soi trên chất lỏng phải mềm, không lấm tấm.
	float turbulence = textureLod(noise_tex, vec2(at.x * 0.31, rise * 0.22 - drift * 0.6), 4.0).r * 0.65 + textureLod(noise_tex, vec2(at.x * 0.7 + 0.4, rise * 0.45 - drift), 3.0).r * 0.35;
	float body = smoothstep(0.22, 0.66, 1.05 - at.x * at.x * 1.5 - rise * 1.35 + (turbulence - 0.4) * 1.3);
	return mix(vec3(0.70, 0.05, 0.004), vec3(1.0, 0.33, 0.05), body) * body;
}

void fragment() {
	// UV.x chạy từ tâm (0) ra mép (1): chỉ dải ngoài cùng mới cong xuống sàn.
	float rim = smoothstep(0.93, 1.0, UV.x);
	// Mặt nước không phẳng tuyệt đối: gợn nhẹ để ánh lửa vỡ ra, nhìn mới thấy còn ướt.
	vec2 ripple = textureLod(noise_tex, world_position.xz * 0.45, 3.0).rg - 0.5;
	vec3 normal = normalize(mix(vec3(ripple.x * 0.06, 1.0, ripple.y * 0.06), world_normal, rim));
	vec3 sight = normalize(world_position - CAMERA_POSITION_WORLD);
	vec3 ray = reflect(sight, normal);
	// Phần còn lại của phòng: tường gỗ sẫm, trần có dầm được lửa hắt sáng. Các vệt ấy làm mặt máu trông bóng.
	vec2 above = (world_position + ray * (ceiling_height - world_position.y) / max(ray.y, 0.05)).xz;
	float beams = smoothstep(0.08, 0.20, abs(fract(above.y * 0.9) - 0.5));
	float lit = 1.0 / (1.0 + 0.30 * dot(above - hearth.xz, above - hearth.xz));
	vec3 room = mix(vec3(0.030, 0.014, 0.007), vec3(1.0, 0.56, 0.27) * lit * (0.25 + 0.75 * beams), smoothstep(0.30, 0.80, ray.y));
	float reach = (hearth.x - world_position.x) / ray.x;
	vec2 at = (world_position + ray * reach).zy;
	at = (at - hearth.zy) / hearth_half;
	float opening = step(0.0, reach) * (1.0 - smoothstep(0.85, 1.15, max(abs(at.x), abs(at.y))));
	room = mix(room, vec3(0.05, 0.016, 0.006) + flame(at) * fire_energy, opening);
	float mirror = 0.07 + 0.93 * pow(1.0 - clamp(dot(-sight, normal), 0.0, 1.0), 5.0);
	vec3 baked = clamp(COLOR.rgb * COLOR.rgb * bake_range, vec3(0.42, 0.30, 0.26), vec3(0.85, 0.65, 0.55));
	ALBEDO = mix(deep, thin, max(rim, UV.x * UV.x * UV.x * 0.8)) * baked + room * mirror;
}
