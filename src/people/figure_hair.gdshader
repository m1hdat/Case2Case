shader_type spatial;
// Tóc và ria: mép ngoài cắt theo từng sợi vẽ trong ảnh.
render_mode cull_disabled, specular_schlick_ggx, specular_occlusion_disabled, alpha_to_coverage;
#define STRANDS
#include "figure_surface.gdshaderinc"
