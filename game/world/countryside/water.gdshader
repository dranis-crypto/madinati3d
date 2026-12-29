// Madinati3D countryside water (lake, pond, stream). Mobile-friendly: no screen/depth textures, ALU waves only.
// Vertex colour R = 1 on the stream ribbon (faster, choppier ripples).
shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_disabled, specular_schlick_ggx;

uniform vec3 deep_color : source_color = vec3(0.05, 0.16, 0.17);
uniform vec3 shallow_color : source_color = vec3(0.16, 0.30, 0.27);
uniform float alpha = 0.86;
varying vec3 wpos;

void vertex() { wpos = VERTEX; }

void fragment() {
	float t = TIME; float flow = COLOR.r;
	vec2 p = wpos.xz;
	float sc = mix(1.0, 2.2, flow);
	vec2 g = vec2(0.0);
	// sum of a few directional waves; analytic slope
	vec2 d1 = normalize(vec2(1.0, 0.3)); vec2 d2 = normalize(vec2(-0.4, 1.0)); vec2 d3 = normalize(vec2(0.7, -0.8)); vec2 d4 = normalize(vec2(-1.0, -0.2));
	g += d1 * cos(dot(p, d1) * 0.9 * sc + t * 1.3) * 0.9 * 0.05;
	g += d2 * cos(dot(p, d2) * 1.7 * sc + t * 1.9) * 1.7 * 0.025;
	g += d3 * cos(dot(p, d3) * 3.1 * sc + t * 2.6) * 3.1 * 0.010;
	g += d4 * cos(dot(p, d4) * 5.3 * sc + t * 3.4) * 5.3 * 0.005;
	g *= 1.0 - 0.85 * smoothstep(30.0, 220.0, length(VERTEX));      // calm the far field (avoids sparkle aliasing)
	vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float fres = pow(1.0 - clamp(dot(normalize(-VERTEX), NORMAL), 0.0, 1.0), 4.0);
	ALBEDO = mix(deep_color, shallow_color, flow * 0.6);
	ROUGHNESS = 0.04;
	METALLIC = 0.0;
	SPECULAR = 0.6;
	ALPHA = clamp(alpha + fres * 0.12, 0.0, 1.0);
}
