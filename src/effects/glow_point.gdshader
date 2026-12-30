shader_type spatial;
// Lửa nến (stretch lớn) hoặc đốm đèn cây thông (stretch = 1), vẽ cả nhóm bằng MultiMesh.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform vec3 core_color : source_color = vec3(1.0, 0.86, 0.55);
uniform vec3 halo_color : source_color = vec3(1.0, 0.42, 0.12);
uniform float stretch = 2.2;
uniform float halo_energy = 0.16;
uniform float sway = 0.06;
varying float phase;
void vertex() {
	phase = float(INSTANCE_ID) * 2.399;
	mat4 b = mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = VIEW_MATRIX * b;
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	p.y = -p.y;
	float flick = 0.9 + 0.1 * sin(TIME * 9.0 + phase * 5.0) * sin(TIME * 5.3 + phase);
	float halo = pow(max(0.0, 1.0 - length(p)), 2.6) * halo_energy * flick;
	vec2 q = p * 5.5;
	q.x += sway * (q.y + 1.0) * sin(TIME * 3.1 + phase);
	float taper = mix(1.0, 2.1, smoothstep(-0.6, stretch, q.y) * step(1.01, stretch));
	float d = length(vec2(q.x * taper, q.y / (q.y > 0.0 ? stretch : 1.0)));
	float core = smoothstep(0.62, 0.12, d);
	ALBEDO = core_color * core * 2.4 * flick + halo_color * halo;
}
