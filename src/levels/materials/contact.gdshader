shader_type spatial;
// Bóng của món đồ chỉ có mặt ở một số chương, đổ lên sàn, tường, mặt tủ. Phần ánh sáng bị món đồ che nằm trong màu đỉnh, do manor_bake.py đo.
// Phủ đen trong suốt chứ không nhân màu, cùng lý do như bóng dưới chân người (people/contact_shadow.gdshader).
render_mode unshaded, blend_mix, depth_draw_never, fog_disabled, shadows_disabled;

// Lớn hơn 1 thì bóng đậm hơn số đo, để món đồ nhìn ra là nằm hẳn trên sàn.
uniform float depth : hint_range(1.0, 3.0) = 1.8;

void fragment() {
	ALBEDO = vec3(0.0);
	ALPHA = 1.0 - pow(1.0 - COLOR.r, depth);
}
