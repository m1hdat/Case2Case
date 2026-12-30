shader_type spatial;
// Chùm cành khô ở đầu nhánh cây rụng lá.
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#define SOFT
#include "foliage_surface.gdshaderinc"
