// Người đứng trong nhà. Không có xương: quay đầu, đảo mắt, chớp mắt, thở đều tính ở đỉnh, theo số liệu make_figures.py ghi sẵn:
//   COLOR = (phần đi theo đầu, phần đi theo ngực, độ thoáng sáng, chất liệu / 8)
//   UV2   = độ khép mi (xuống, ra trước) tính bằng mét; với nhãn cầu, UV2.x là bên trái (+) hay phải (-)
// Ánh sáng tĩnh lấy từ sáu hướng đo sẵn của căn phòng (light_probes.json), cùng thang với ánh sáng nướng của tường.
// Đèn động (lửa bập bùng) cộng thêm phía trên.

uniform sampler2D skin_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
// +x, -x, +y, -y, +z, -z
uniform vec3 room_light[6];
uniform float light_gain = 1.15;

uniform vec3 neck = vec3(0.0, 1.45, 0.0);
uniform vec3 eye_left = vec3(0.03, 1.6, 0.1);
uniform vec3 eye_right = vec3(-0.03, 1.6, 0.1);
// quay, cúi, nghiêng (radian)
uniform vec3 head_turn = vec3(0.0);
uniform vec2 gaze = vec2(0.0);
uniform float blink : hint_range(0.0, 1.0) = 0.0;
uniform float breath : hint_range(-1.0, 1.0) = 0.0;
// độ đưa người ở ngang đầu (mét)
uniform vec2 sway = vec2(0.0);

const float SKIN = 1.0;
const float EYE = 2.0;
const float HAIR_KIND = 3.0;
const float LEATHER = 4.0;
const float METAL = 5.0;

varying float openness;
varying flat float kind;

mat3 turned(vec3 a) {
	vec3 s = sin(a);
	vec3 c = cos(a);
	mat3 yaw = mat3(vec3(c.x, 0.0, -s.x), vec3(0.0, 1.0, 0.0), vec3(s.x, 0.0, c.x));
	mat3 pitch = mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, c.y, s.y), vec3(0.0, -s.y, c.y));
	mat3 roll = mat3(vec3(c.z, s.z, 0.0), vec3(-s.z, c.z, 0.0), vec3(0.0, 0.0, 1.0));
	return yaw * pitch * roll;
}

void vertex() {
	kind = floor(COLOR.a * 8.0 + 0.5);
	openness = COLOR.b;
	vec3 p = VERTEX;
	vec3 n = NORMAL;
	if (kind == EYE) {
		vec3 centre = UV2.x > 0.0 ? eye_left : eye_right;
		mat3 look = turned(vec3(gaze, 0.0));
		p = centre + look * (p - centre);
		n = look * n;
	} else {
		p += vec3(0.0, -UV2.x, UV2.y) * blink;
	}
	mat3 head = turned(head_turn * COLOR.r);
	p = neck + head * (p - neck);
	n = head * n;
	p += (n * 0.0035 + vec3(0.0, 0.0022, 0.0)) * COLOR.g * breath;
	float high = p.y / 1.7;
	p.xz += sway * high * high;
	VERTEX = p;
	NORMAL = n;
}

// Ánh sáng tới một hướng, nội suy từ sáu mặt.
vec3 light_from(vec3 d) {
	vec3 w = d * d;
	return w.x * (d.x > 0.0 ? room_light[0] : room_light[1]) + w.y * (d.y > 0.0 ? room_light[2] : room_light[3]) + w.z * (d.z > 0.0 ? room_light[4] : room_light[5]);
}

void fragment() {
	vec4 paint = texture(skin_tex, UV);
	vec3 n = normalize(NORMAL);
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 mirror = normalize((INV_VIEW_MATRIX * vec4(reflect(-VIEW, n), 0.0)).xyz);
	float edge = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 4.0);
	vec3 light = light_from(up);
	vec3 around = (room_light[0] + room_light[1] + room_light[2] + room_light[3] + room_light[4] + room_light[5]) / 6.0;
	float shade = mix(0.25, 1.0, openness);
	float gloss = 0.012;
	float sheen = 0.13;
	ROUGHNESS = 0.9;
	SPECULAR = 0.2;
	if (kind == SKIN) {
		// Da để ánh sáng loang qua mép tối, và ấm lên ở đó.
		light = mix(light, around * vec3(1.12, 0.96, 0.90), 0.22);
		gloss = 0.035;
		sheen = 0.09;
		ROUGHNESS = 0.55;
		SPECULAR = 0.35;
	} else if (kind == EYE) {
		light = mix(light, around, 0.35);
		gloss = 0.022;
		sheen = 0.05;
		ROUGHNESS = 0.15;
		SPECULAR = 0.5;
	} else if (kind == HAIR_KIND) {
		gloss = 0.010;
		sheen = 0.07;
		ROUGHNESS = 0.6;
		SPECULAR = 0.3;
	} else if (kind == LEATHER) {
		gloss = 0.055;
		sheen = 0.30;
		ROUGHNESS = 0.35;
		SPECULAR = 0.5;
	} else if (kind == METAL) {
		gloss = 0.35;
		ROUGHNESS = 0.3;
		SPECULAR = 0.6;
	}
	vec3 seen = light_from(mirror) * shade;
	vec3 color = paint.rgb;
	if (!FRONT_FACING) {
		// Mặt trong của váy, áo và tóc.
		color *= 0.35;
		sheen = 0.0;
	}
	ALBEDO = color * shade;
	EMISSION = (color * light * shade + seen * (gloss + sheen * edge * (0.25 + color))) * light_gain;
	if (kind == EYE) {
		// Đốm sáng ướt luôn nằm phía trên tròng mắt, cho mắt có hồn dù phòng tối.
		float spark = pow(max(dot(reflect(-VIEW, n), normalize(vec3(0.34, 0.62, 0.71))), 0.0), 160.0);
		EMISSION += spark * (around * 2.4 + 0.05) * light_gain;
	}
#ifdef STRANDS
	ALPHA = paint.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(skin_tex, 0));
#endif
}
