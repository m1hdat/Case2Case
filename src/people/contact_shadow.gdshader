shader_type spatial;
// Bóng mờ dưới chân, để người đứng hẳn trên sàn. Sàn đã nướng sáng nên không tự có bóng của người.
// Dùng màu đen trong suốt chứ không nhân màu: bộ dựng Mobile thu hẹp dải sáng nên phép nhân làm tối cả tấm.
render_mode unshaded, blend_mix, depth_draw_never, fog_disabled, shadows_disabled;

uniform vec2 foot_left = vec2(0.1, 0.05);
uniform vec2 foot_right = vec2(-0.1, 0.05);
uniform float strength : hint_range(0.0, 1.0) = 0.62;
uniform float half_size = 0.6;

varying vec2 place;

void vertex() {
	place = VERTEX.xz;
}

float blob(vec2 at, vec2 size) {
	vec2 d = (place - at) / size;
	return exp(-dot(d, d));
}

void fragment() {
	float under = max(blob(foot_left, vec2(0.085, 0.17)), blob(foot_right, vec2(0.085, 0.17)));
	float around = blob((foot_left + foot_right) * 0.5, vec2(0.30, 0.26));
	float dark = strength * clamp(under * 0.75 + around * 0.55, 0.0, 1.0);
	dark *= smoothstep(1.0, 0.7, length(place) / half_size);
	ALBEDO = vec3(0.0);
	ALPHA = dark;
}
