shader_type spatial;
// Cá vàng bơi vòng quanh hồ. Màu đỉnh: r = pha, g = bán kính, b = sắc, a = tốc độ; UV = hình cá nhìn từ trên (dài, ngang).
// NORMAL không dùng để tính sáng: x cho biết lệch về hông cá, z cho biết phần mỏng (vây, đuôi).
render_mode unshaded, cull_disabled;

// Tâm hồ (x, z) và hai bán trục.
uniform vec4 pond = vec4(0.7, -37.5, 6.4, 4.4);
uniform float brightness : hint_range(0.0, 1.0) = 0.6;
varying float flank;
varying float thin;

void vertex() {
	float turn = 6.2832 * COLOR.r + TIME * 0.05 * (0.5 + COLOR.a) * (COLOR.b > 0.5 ? 1.0 : -1.0);
	float reach = COLOR.g + 0.06 * sin(turn * 5.0 + COLOR.r * 30.0);
	vec2 centre = pond.xy + pond.zw * reach * vec2(cos(turn), sin(turn));
	vec2 forward = normalize(pond.zw * vec2(-sin(turn), cos(turn))) * (COLOR.b > 0.5 ? 1.0 : -1.0);
	flank = NORMAL.x / NORMAL.y / 0.9;
	thin = NORMAL.z / NORMAL.y;
	// Thân uốn từ giữa về đuôi.
	float wag = sin(TIME * (4.0 + 3.0 * COLOR.a) + UV.x * 16.0 + COLOR.r * 40.0) * 0.035 * smoothstep(0.10, -0.20, UV.x);
	VERTEX.xz = centre + forward * UV.x + vec2(-forward.y, forward.x) * (UV.y + wag);
}

void fragment() {
	float kind = fract(COLOR.b * 7.31 + COLOR.r * 3.7);
	vec2 p = vec2(UV.x * 15.0 + kind * 41.0, UV.y * 15.0 + kind * 17.0);
	float blotch = sin(p.x * 1.4 + 1.7 * sin(p.y * 1.9 + kind * 9.0)) + 0.6 * sin(p.x * 2.9 - p.y * 2.3);
	vec3 orange = vec3(1.0, 0.21, 0.02);
	vec3 pale = vec3(0.92, 0.78, 0.58);
	// Có con cam tuyền, con trắng loang cam, con vàng nhạt.
	vec3 skin = kind < 0.45 ? orange : (kind < 0.85 ? mix(pale, orange, smoothstep(-0.15, 0.25, blotch)) : vec3(1.0, 0.52, 0.10));
	skin *= 1.0 - 0.6 * flank * flank;
	skin = mix(skin, skin * 0.55 + 0.10, clamp(thin, 0.0, 1.0) * 0.8);
	ALBEDO = skin * brightness;
}
