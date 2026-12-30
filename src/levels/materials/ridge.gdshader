shader_type spatial;
// Sườn núi phủ rừng ở xa.
render_mode unshaded, cull_disabled;
#include "outdoor.gdshaderinc"

uniform sampler2D canopy_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
varying vec3 world_position;
varying vec3 world_normal;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = NORMAL;
}

void fragment() {
	vec3 canopy = texture(canopy_tex, UV * 1.6).rgb;
	float patches = texture(noise_tex, UV * 0.13).g;
	float light = max(dot(normalize(world_normal), TO_MOON), 0.0);
	ALBEDO = canopy * mix(0.7, 1.7, patches) * (MOON_LIGHT * 1.6 * light + SKY_LIGHT);
	FOG = night_fog(world_position, CAMERA_POSITION_WORLD);
}
