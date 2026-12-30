// Ảnh chụp đen trắng nhuộm nâu: dùng cho tấm ảnh "cảnh đang chơi dở" ở màn tạm dừng.
shader_type canvas_item;

uniform vec3 shadow_tint : source_color = vec3(0.105, 0.075, 0.055);
uniform vec3 light_tint : source_color = vec3(0.955, 0.895, 0.770);
uniform float contrast = 1.25;
uniform float lift = 0.10;
uniform float vignette = 0.42;
uniform float grain = 0.045;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	float grey = dot(texture(TEXTURE, UV).rgb, vec3(0.30, 0.59, 0.11));
	grey = pow(clamp((grey + lift - 0.5) * contrast + 0.5, 0.0, 1.0), 0.82);
	grey *= 1.0 - vignette * smoothstep(0.45, 0.95, distance(UV, vec2(0.5)) * 1.25);
	grey += (hash(floor(FRAGCOORD.xy * 0.8)) - 0.5) * grain;
	COLOR = vec4(mix(shadow_tint, light_tint, clamp(grey, 0.0, 1.0)), 1.0);
}
