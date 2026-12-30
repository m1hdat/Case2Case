// Ánh sáng và sương đêm dùng chung cho mọi vật liệu ngoài trời.
// Hướng trăng khớp với MOON trong source/manor_kit.py; màu khớp với đèn trong source/build_grounds.py.
const vec3 TO_MOON = vec3(-0.2572, 0.5695, 0.7808);
const vec3 MOON_LIGHT = vec3(0.34, 0.44, 0.61);
const vec3 SKY_LIGHT = vec3(0.042, 0.064, 0.112);

// Màu chân trời theo hướng nhìn: phía trăng sáng hơn.
vec3 horizon_color(vec3 dir) {
	float toward = 0.5 + 0.5 * dot(normalize(dir.xz + vec2(1e-4)), normalize(TO_MOON.xz));
	return mix(vec3(0.020, 0.034, 0.066), vec3(0.052, 0.074, 0.115), toward * toward);
}

// Nền trời không mây; sương dùng cùng màu này nên núi xa tan dần vào trời.
vec3 sky_color(vec3 dir) {
	return mix(horizon_color(dir), vec3(0.0055, 0.0105, 0.030), smoothstep(0.0, 0.75, pow(max(dir.y, 0.0), 0.62)));
}

// Sương đêm: mỏng quanh vườn, đọng dày dưới thung lũng.
vec4 night_fog(vec3 world, vec3 camera) {
	vec3 ray = world - camera;
	float dist = length(ray);
	float low = clamp((-5.0 - world.y) / 26.0, 0.0, 1.0);
	return vec4(sky_color(ray / dist) * (0.92 + 0.5 * low), 1.0 - exp(-dist * (0.0034 + 0.0065 * low)));
}
