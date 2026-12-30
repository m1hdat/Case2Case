shader_type spatial;
// Mặt đất: cỏ, sỏi (màu đỉnh r), nền rừng (màu đỉnh g). UV tính bằng mét, ánh sáng từ lightmap.
render_mode unshaded, cull_disabled;
#include "outdoor.gdshaderinc"

uniform sampler2D grass_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grass_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D gravel_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D woods_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D light_tex : repeat_disable, filter_linear;
uniform float bake_range = 1.6;
varying vec3 world_position;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 broad = texture(noise_tex, UV * 0.041).rgb;
	float fine = texture(noise_tex, UV * 0.62).b;
	vec3 gravel = texture(gravel_tex, UV / 1.25).rgb;
	float g = smoothstep(0.36, 0.64, COLOR.r + (gravel.g - 0.35) * 0.5 * step(0.02, COLOR.r) * step(COLOR.r, 0.98));
	float w = smoothstep(0.30, 0.70, COLOR.g + (fine - 0.5) * 0.7 * step(0.02, COLOR.g));
	vec3 grass = texture(grass_tex, UV / 1.9).rgb * mix(vec3(0.72, 0.84, 0.66), vec3(1.28, 1.2, 1.1), broad.r);
	// Sương giá phủ từng mảng trên cỏ.
	grass += vec3(0.055, 0.066, 0.075) * smoothstep(0.45, 0.8, broad.g) * (0.4 + 0.6 * fine);
	vec3 albedo = mix(mix(grass, texture(woods_tex, UV / 2.3).rgb * 1.1, w), gravel * 0.72, g);
	vec2 slope = mix(texture(grass_normal, UV / 1.9).xy, texture(gravel_normal, UV / 1.25).xy, g) * 2.0 - 1.0;
	vec3 light = texture(light_tex, UV2).rgb;
	light *= light * bake_range;
	light *= clamp(1.0 + 1.05 * dot(slope, vec2(-0.31, -0.95)), 0.25, 1.9);
	ALBEDO = albedo * light;
	FOG = night_fog(world_position, CAMERA_POSITION_WORLD);
}
