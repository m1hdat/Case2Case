shader_type spatial;
// Lá thông và cỏ.
render_mode unshaded, cull_disabled, alpha_to_coverage;
#define CUTOUT
#include "foliage_surface.gdshaderinc"
