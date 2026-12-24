// Tree trunks (LOD0 only, near the camera).
shader_type spatial;
render_mode cull_disabled, diffuse_burley;
uniform sampler2D bark : source_color, filter_linear_mipmap, repeat_enable;
void fragment() {
	if (!FRONT_FACING) NORMAL = -NORMAL;          // outward normal whatever the winding
	ALBEDO = texture(bark, UV).rgb * 1.1;
	ROUGHNESS = 0.92;
}
