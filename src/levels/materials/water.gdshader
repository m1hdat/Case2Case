shader_type spatial;
// Mặt hồ: gợn nhẹ, soi trời và nhà (nhờ ReflectionProbe), nhìn thẳng xuống thì thấy đáy.
render_mode blend_mix, depth_draw_opaque, cull_back, specular_schlick_ggx, specular_occlusion_disabled;
#include "outdoor.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform float ripple = 0.045;
// Điểm chụp của ReflectionProbe, và khoảng cách từ đó tới nhà và bìa rừng.
uniform vec3 probe_origin = vec3(0.7, -0.28, -37.5);
uniform float probe_reach = 21.8;
varying vec3 world_position;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float height(vec2 p) {
	return texture(noise_tex, p * 0.16 + vec2(TIME * 0.011, TIME * 0.007)).g + 0.5 * texture(noise_tex, p * 0.43 - vec2(TIME * 0.016, -TIME * 0.012)).r;
}

void fragment() {
	vec2 p = world_position.xz;
	const float STEP = 0.10;
	float h = height(p);
	vec3 normal = normalize(vec3((h - height(p + vec2(STEP, 0.0))) * ripple / STEP, 1.0, (h - height(p + vec2(0.0, STEP))) * ripple / STEP));
	vec3 to_camera = normalize(CAMERA_POSITION_WORLD - world_position);
	float fresnel = 0.03 + 0.97 * pow(1.0 - max(dot(normal, to_camera), 0.0), 5.0);
	vec3 bounce = reflect(-to_camera, normal);
	// Chỉnh hướng soi theo vị trí trên hồ để bóng nhà nằm đúng chỗ.
	vec3 from = world_position - probe_origin;
	float a = max(dot(bounce.xz, bounce.xz), 1e-3);
	float b = dot(from.xz, bounce.xz);
	float t = (-b + sqrt(max(b * b - a * (dot(from.xz, from.xz) - probe_reach * probe_reach), 0.0))) / a;
	vec3 seen = normalize(from + bounce * t);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(to_camera + seen), 0.0)).xyz);
	ALBEDO = vec3(0.004, 0.010, 0.012);
	ROUGHNESS = 0.04;
	SPECULAR = 0.75;
	EMISSION = vec3(0.0012, 0.0028, 0.0034) + vec3(1.0, 0.95, 0.85) * (pow(max(dot(bounce, TO_MOON), 0.0), 900.0) * 2.2 + pow(max(dot(bounce, TO_MOON), 0.0), 60.0) * 0.035);
	ALPHA = clamp(0.46 + fresnel, 0.0, 1.0);
	FOG = night_fog(world_position, CAMERA_POSITION_WORLD);
}
