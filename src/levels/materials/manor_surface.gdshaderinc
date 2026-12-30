// Vật liệu biệt thự: ánh sáng tĩnh đã nướng sẵn (lightmap hoặc màu đỉnh) nên nhẹ trên điện thoại.
// Đèn động (lửa bập bùng) cộng thêm phía trên. Định nghĩa OUTDOOR trước khi include để dùng ngoài trời.
#ifdef OUTDOOR
#include "outdoor.gdshaderinc"
varying vec3 world_position;
#endif

uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic, hint_default_white;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D light_tex : repeat_disable, filter_linear, hint_default_black;
uniform vec3 tint : source_color = vec3(1.0);
uniform bool use_light_tex = false;
uniform float roughness : hint_range(0.0, 1.0) = 0.7;
uniform float metallic : hint_range(0.0, 1.0) = 0.0;
uniform float normal_depth : hint_range(0.0, 2.0) = 1.0;
// Độ nổi của vân dưới ánh sáng nướng.
uniform float relief : hint_range(0.0, 2.0) = 0.5;
// Ánh bóng ở góc nhìn xiên.
uniform float sheen : hint_range(0.0, 2.0) = 0.3;
uniform float baked_energy = 1.0;
// Độ loáng của ánh trăng trên bề mặt có sương giá (chỉ ngoài trời).
uniform float moon_gloss : hint_range(0.0, 1.0) = 0.1;
// Khớp light_range lúc nướng: 4.0 trong nhà, 1.6 ngoài trời.
uniform float bake_range = 4.0;

#ifdef CUTOUT
uniform float alpha_edge : hint_range(0.0, 1.0) = 0.36;
#endif

#ifdef OUTDOOR
void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
#endif

void fragment() {
	vec4 picture = texture(albedo_tex, UV);
	vec3 albedo = picture.rgb * tint;
#ifdef CUTOUT
	ALPHA = clamp((picture.a - alpha_edge) / max(fwidth(picture.a), 0.02) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(albedo_tex, 0));
#endif
	vec3 map = texture(normal_tex, UV).rgb;
	vec2 slope = map.xy * 2.0 - 1.0;
	// Ở mép vật, khử răng cưa nội suy màu đỉnh ra ngoài tam giác, gây chấm sáng li ti: chặn lại khi màu đổi quá gắt.
	vec3 spread = fwidth(COLOR.rgb);
	float ceiling = mix(1.0, 0.25, smoothstep(0.2, 0.8, max(spread.r, max(spread.g, spread.b))));
	vec3 baked = use_light_tex ? texture(light_tex, UV2).rgb : clamp(COLOR.rgb, 0.0, ceiling);
	baked = baked * baked * bake_range * baked_energy;
	baked *= clamp(1.0 + relief * dot(slope, vec2(0.6, 0.8)), 0.2, 2.0);
	float grazing = pow(1.0 - clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0), 4.0);
	ALBEDO = albedo;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	NORMAL_MAP = map;
	NORMAL_MAP_DEPTH = normal_depth;
	EMISSION = baked * (albedo + (albedo * 2.0 + 0.03) * sheen * grazing + vec3(metallic * 0.04));
#ifdef OUTDOOR
	// Ánh trăng loáng trên đá và ngói có sương giá.
	vec3 halfway = normalize(VIEW + (VIEW_MATRIX * vec4(TO_MOON, 0.0)).xyz);
	EMISSION += baked * moon_gloss * pow(max(dot(normalize(NORMAL), halfway), 0.0), 24.0) * (0.6 + 0.8 * map.x);
	FOG = night_fog(world_position, CAMERA_POSITION_WORLD);
#endif
}
