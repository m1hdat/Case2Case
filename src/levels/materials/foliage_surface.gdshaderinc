// Cây cối ngoài trời. Màu đỉnh: r = độ thoáng, g = trăng chiếu tới, b = sắc riêng từng cây.
// CUTOUT: lá cắt nét; SOFT: chùm cành khô mảnh, vẽ trong suốt mềm; không định nghĩa gì: vỏ cây.
#include "outdoor.gdshaderinc"

uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform float alpha_edge : hint_range(0.0, 1.0) = 0.36;
uniform float sway = 0.02;
varying vec3 world_position;
varying vec3 world_normal;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize(NORMAL);
	// Gió nhẹ: đầu cành thoáng lay nhiều hơn.
	float wind = sin(TIME * 0.9 + world_position.x * 0.5 + world_position.z * 0.3) + 0.5 * sin(TIME * 2.3 + world_position.y * 1.7);
	VERTEX.xz += vec2(0.8, 0.4) * wind * sway * COLOR.r;
}

void fragment() {
	vec4 tex = texture(albedo_tex, UV);
#ifdef CUTOUT
	ALPHA = clamp((tex.a - alpha_edge) / max(fwidth(tex.a), 0.02) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(albedo_tex, 0));
#endif
#ifdef SOFT
	ALPHA = clamp(tex.a * 1.15, 0.0, 1.0);
#endif
	vec3 to_camera = normalize(CAMERA_POSITION_WORLD - world_position);
	float front = max(dot(world_normal, TO_MOON) * 0.75 + 0.25, 0.0);
	// Trăng xuyên qua lá khi nhìn ngược sáng.
	float through = pow(max(dot(-to_camera, TO_MOON), 0.0), 5.0) * 0.6;
	vec3 light = MOON_LIGHT * COLOR.g * COLOR.r * (front + through) + SKY_LIGHT * COLOR.r * (0.7 + 0.5 * world_normal.y);
	vec3 albedo = tex.rgb * tint * mix(vec3(0.82, 0.92, 0.95), vec3(1.2, 1.12, 0.9), COLOR.b);
	ALBEDO = albedo * light;
	FOG = night_fog(world_position, CAMERA_POSITION_WORLD);
}
