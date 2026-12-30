shader_type spatial;
// Vòm trời đêm: trăng, sao, mây trôi chậm. Vòm đi theo camera nên luôn ở xa.
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
#include "outdoor.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform float moon_radius = 0.021;
varying vec3 direction;

void vertex() {
	direction = VERTEX;
	VERTEX += CAMERA_POSITION_WORLD;
}

vec3 hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yxz + 33.33);
	return fract((q.xxy + q.yzz) * q.zyx);
}

void fragment() {
	vec3 dir = normalize(direction);
	float up = max(dir.y, 0.0);
	vec3 color = sky_color(dir) * mix(0.3, 1.0, smoothstep(-0.10, 0.0, dir.y));
	float toward = max(dot(dir, TO_MOON), 0.0);
	color += vec3(0.30, 0.38, 0.52) * (pow(toward, 9.0) * 0.045 + pow(toward, 90.0) * 0.10 + pow(toward, 1400.0) * 0.45);

	vec2 plane = dir.xz / (1.0 + up) * 74.0;
	vec3 random = hash(floor(plane) + 200.0);
	float spot = length(fract(plane) - 0.15 - 0.7 * random.xy);
	float magnitude = pow(random.z, 14.0) * 1.6 + 0.035 * step(0.62, random.z);
	float twinkle = 0.85 + 0.15 * sin(TIME * (1.0 + 3.0 * random.x) + random.y * 40.0);
	vec3 stars = mix(vec3(0.75, 0.85, 1.0), vec3(1.0, 0.9, 0.75), random.x) * smoothstep(0.085, 0.0, spot) * magnitude * twinkle * smoothstep(0.02, 0.3, up);

	vec2 drift = dir.xz / (up + 0.22);
	float layer = texture(noise_tex, drift * 0.13 + vec2(TIME * 0.0011, 0.0)).r * 0.62 + texture(noise_tex, drift * 0.41 + vec2(TIME * 0.0019, 0.3)).g * 0.38;
	float cloud = smoothstep(0.50, 0.80, layer) * smoothstep(0.0, 0.16, up);
	vec3 cloud_color = vec3(0.020, 0.030, 0.052) + vec3(0.42, 0.50, 0.62) * (pow(toward, 5.0) * 0.10 + pow(toward, 40.0) * 0.40) * (1.15 - cloud * 0.8);

	vec3 offset = (dir - TO_MOON) / moon_radius;
	float radius = length(offset);
	float disc = smoothstep(1.03, 0.97, radius);
	vec2 face = vec2(dot(offset, vec3(0.95, 0.0, 0.31)), offset.y);
	float maria = texture(noise_tex, face * 0.16 + 0.37).r * 0.7 + texture(noise_tex, face * 0.5).g * 0.3;
	vec3 moon = vec3(1.0, 0.96, 0.86) * mix(0.75, 1.9, smoothstep(0.25, 0.7, maria)) * (1.0 - 0.25 * radius * radius);

	color = mix(color + stars * (1.0 - disc), moon, disc);
	ALBEDO = mix(color, cloud_color, cloud * mix(0.85, 0.55, disc));
}
