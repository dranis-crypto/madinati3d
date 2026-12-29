// Tree cards (rendered from CC0 Poly Haven models). Per-instance LOD: instances outside [lod_begin, lod_end] (distance from the
// camera to the tree origin) collapse to a point in the vertex shader, so a MultiMesh can hold all trees of an area.
// billboard = true: Y-axis impostor that always faces the camera (skip_vertex_transform path).
shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx, skip_vertex_transform;

uniform sampler2D card : source_color, filter_linear_mipmap, repeat_disable;
uniform float lod_begin = 0.0;
uniform float lod_end = 50.0;
uniform bool billboard = false;
uniform float alpha_cut = 0.42;
uniform vec3 tint = vec3(1.0);
varying float vrnd;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float d = distance(o, CAMERA_POSITION_WORLD);
	vrnd = fract(sin(dot(o.xz, vec2(12.9898, 78.233))) * 43758.5453);
	vec3 w; vec3 n;
	if (billboard) {
		vec3 f = CAMERA_POSITION_WORLD - o; f.y = 0.0; f = normalize(f + vec3(1e-4, 0.0, 0.0));
		vec3 r = vec3(f.z, 0.0, -f.x);
		float sx = length(MODEL_MATRIX[0].xyz); float sy = length(MODEL_MATRIX[1].xyz);
		w = o + r * VERTEX.x * sx + vec3(0.0, 1.0, 0.0) * VERTEX.y * sy;
		n = normalize(f + vec3(0.0, 0.7, 0.0));
	} else {
		w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		n = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	}
	if (d < lod_begin || d > lod_end) w = o + vec3(0.0, -2000.0, 0.0);      // collapsed: no pixels
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}

void fragment() {
	vec4 c = texture(card, UV);
	if (c.a < alpha_cut) discard;
	if (!FRONT_FACING) NORMAL = -NORMAL;          // keep the rounded crown normal on both sides of the card
	ALBEDO = c.rgb * tint * mix(0.86, 1.1, vrnd);
	ROUGHNESS = 0.85;
	SPECULAR = 0.2;
}
