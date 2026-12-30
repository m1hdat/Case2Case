shader_type spatial;
// Lá thông trong nhà (cây thông Giáng sinh): như manor.gdshader nhưng cắt nét theo hình lá trong ảnh.
render_mode cull_disabled, specular_schlick_ggx, specular_occlusion_disabled, alpha_to_coverage;
#define CUTOUT
#include "manor_surface.gdshaderinc"
