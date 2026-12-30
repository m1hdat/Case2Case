shader_type spatial;
// Rừng ở xa: ảnh chụp từ cây 3D. Kênh ảnh: r = trăng rọi từ phía người nhìn, g = trăng sau lưng cây, b = trời tối.
render_mode unshaded, cull_disabled, alpha_to_coverage;
#include "outdoor.gdshaderinc"

uniform sampler2D forest_tex : filter_linear_mipmap;
uniform vec3 needles : source_color = vec3(0.42, 0.53, 0.42);
varying vec3 world_position;
varying float backlit;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec2 away = normalize(world_position.xz - CAMERA_POSITION_WORLD.xz);
	backlit = smoothstep(-0.7, 0.7, dot(away, normalize(TO_MOON.xz)));
}

void fragment() {
	vec4 tex = texture(forest_tex, UV);
	ALPHA = clamp((tex.a - 0.33) / max(fwidth(tex.a), 0.02) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(forest_tex, 0));
	vec3 lit = tex.rgb * tex.rgb;
	vec3 light = MOON_LIGHT * COLOR.g * COLOR.r * mix(lit.r * 0.63, lit.g * 0.75, backlit) + SKY_LIGHT * COLOR.r * lit.b * 0.8;
	ALBEDO = needles * mix(vec3(0.82, 0.95, 1.0), vec3(1.15, 1.08, 0.88), COLOR.b) * light;
	FOG = night_fog(world_position, CAMERA_POSITION_WORLD);
}
