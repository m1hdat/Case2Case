shader_type spatial;
// Da, mắt, quần áo, giày. Vẽ hai mặt vì váy và vạt áo hở.
render_mode cull_disabled, specular_schlick_ggx, specular_occlusion_disabled;
#include "figure_surface.gdshaderinc"
