shader_type canvas_item;
// Tối góc và hạt phim nhẹ, gom mắt người chơi vào giữa khung hình.
uniform float vignette : hint_range(0.0, 1.0) = 0.36;
uniform float grain : hint_range(0.0, 0.2) = 0.01;
void fragment() {
	vec2 p = (UV - 0.5) * vec2(1.05, 0.95);
	float edge = smoothstep(0.32, 0.8, length(p)) * vignette;
	float n = fract(sin(dot(floor(FRAGCOORD.xy) + floor(TIME * 18.0) * 7.13, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
	COLOR = vec4(vec3(max(n, 0.0) * 0.6, max(n, 0.0) * 0.5, max(n, 0.0) * 0.4), edge + abs(n) * grain);
}
