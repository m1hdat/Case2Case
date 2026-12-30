shader_type spatial;
// Vệt trăng xuyên qua cửa sổ, mờ dần theo chiều dài.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform vec3 color : source_color = vec3(0.42, 0.6, 1.0);
uniform float energy = 0.03;
void fragment() {
	float side = smoothstep(0.0, 0.4, UV.x) * smoothstep(1.0, 0.6, UV.x);
	float bars = 0.85 + 0.15 * cos(UV.x * 18.85);
	float along = pow(1.0 - UV.y, 1.5) * smoothstep(0.0, 0.04, UV.y);
	float facing = smoothstep(0.02, 0.35, abs(dot(NORMAL, VIEW)));
	// Tan dần khi camera bước vào trong vệt sáng.
	float near_fade = smoothstep(0.6, 4.5, -VERTEX.z);
	ALBEDO = color * energy * side * bars * along * facing * near_fade;
}
