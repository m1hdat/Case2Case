shader_type spatial;
// Bề mặt ngoài trời: như trong nhà, thêm sương đêm và trăng loáng.
render_mode cull_disabled, specular_schlick_ggx;
#define OUTDOOR
#include "manor_surface.gdshaderinc"
