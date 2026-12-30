shader_type spatial;
// Ngọn lửa lò sưởi trên tấm phẳng quay về camera theo trục đứng.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform float speed = 0.62;
uniform float energy = 2.0;
uniform float seed = 0.0;
void vertex() {
	mat4 m = INV_VIEW_MATRIX;
	vec3 right = normalize(vec3(m[0].x, 0.0, m[0].z));
	mat4 face = mat4(vec4(right, 0.0), vec4(0.0, 1.0, 0.0, 0.0), vec4(normalize(cross(right, vec3(0.0, 1.0, 0.0))), 0.0), MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = VIEW_MATRIX * face;
}
void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float t = TIME * speed + seed;
	float n = texture(noise_tex, vec2(p.x * 0.38 + seed, p.y * 0.42 - t)).r;
	float n2 = texture(noise_tex, vec2(p.x * 0.9 - seed, p.y * 0.8 - t * 1.7)).r;
	float turb = (n * 0.65 + n2 * 0.35 - 0.5);
	p.x += turb * 0.75 * p.y;
	// Ba lưỡi lửa cao thấp khác nhau
	float tongues = 0.80 + 0.20 * cos(p.x * 7.0 + seed + sin(t * 1.3)) + 0.12 * sin(p.x * 13.0 - t * 2.0);
	float height = tongues * (1.0 - p.x * p.x * 1.15);
	float body = smoothstep(0.0, 0.55, height - p.y * 1.05 + turb * 0.85) * smoothstep(0.0, 0.10, p.y);
	body *= smoothstep(1.0, 0.65, abs(p.x));
	vec3 hot = mix(vec3(0.75, 0.09, 0.01), vec3(1.0, 0.42, 0.06), smoothstep(0.1, 0.6, body));
	hot = mix(hot, vec3(1.0, 0.82, 0.42), smoothstep(0.65, 1.0, body) * (1.0 - p.y * 0.6));
	ALBEDO = hot * body * energy;
}
