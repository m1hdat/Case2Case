shader_type spatial;
// Kính cửa sổ cũ: gần như trong suốt, nhìn xiên thì bắt chút ánh trời.
render_mode blend_mix, unshaded, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
uniform vec3 reflection : source_color = vec3(0.30, 0.38, 0.50);

void fragment() {
	float grazing = pow(1.0 - clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0), 3.0);
	float streak = 0.5 + 0.5 * sin((UV.x + UV.y * 0.6) * 9.0);
	ALBEDO = reflection * 0.35;
	ALPHA = 0.03 + 0.30 * grazing + 0.02 * streak;
}
