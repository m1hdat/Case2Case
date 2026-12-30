shader_type spatial;
// Bề mặt trong nhà.
// Cảnh không có ánh sáng nền nên phải tắt specular occlusion, nếu không phản chiếu bị triệt tiêu.
render_mode cull_disabled, specular_schlick_ggx, specular_occlusion_disabled;
#include "manor_surface.gdshaderinc"
