// Madinati3D countryside terrain (Mobile renderer).
// 5 layers: grass = base, splat RGBA = forest floor, rock, dirt/gravel, special (farmland or sand, per material).
// Detail UVs come from world x/z (meshes are in world space). Rock uses triplanar mapping so cliffs do not stretch.
// Layers with ~0 weight are skipped (branches are coherent: the splat changes slowly), normal maps fade out by 140 m.
// Vertex colour: R = aridity (warm/dry tint), G = wetness (darker, smoother near water).
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D splat : filter_linear, repeat_disable;
uniform sampler2D grass_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D forest_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D forest_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D special_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D special_nrm : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;

uniform float grass_size = 3.0;      // metres per texture repeat
uniform float forest_size = 3.0;
uniform float rock_size = 8.0;
uniform float dirt_size = 3.0;
uniform float special_size = 4.0;
uniform vec4 roughness_layers = vec4(0.95, 0.82, 0.92, 0.95);   // forest, rock, dirt, special
uniform float grass_roughness = 0.96;
uniform float normal_strength = 0.9;
uniform float normal_fade_end = 140.0;
uniform vec3 grass_tint = vec3(0.80, 0.88, 0.72);
uniform vec3 special_tint = vec3(1.0, 1.0, 1.0);   // farmland: slightly desaturated brown (set by the loader)
uniform float special_sat = 1.0;                   // farmland: 0.6 (the soil scan is very red)
uniform float special_tone = 0.0;                  // farmland: 1 = per-field soil tone from vertex colour B
uniform vec3 forest_tint = vec3(0.66, 0.70, 0.58);  // needle litter, darker and less red
uniform vec3 desert_rock_tint = vec3(1.42, 1.08, 0.74);
uniform float desert_rock_mix = 0.0;               // desert tiles: 0.55 (rock picks up the sand colour; 0 at the tile borders via aridity)
uniform vec3 dry_tint = vec3(1.18, 1.02, 0.72);

varying vec3 wpos;
varying vec3 wnrm;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
vec3 unpack_n(vec4 t) { vec2 xy = t.xy * 2.0 - 1.0; return vec3(xy, sqrt(max(0.0, 1.0 - dot(xy, xy)))); }
// tangent-space normal of a top-projected layer -> world perturbation (u = +x, GL green = -z)
vec3 top_pert(vec3 tn) { return vec3(tn.x, 0.0, -tn.y); }

void vertex() {
	wpos = VERTEX;            // tiles are authored in world space with an identity transform
	wnrm = NORMAL;
}

void fragment() {
	vec4 sp = texture(splat, UV);
	float wg = clamp(1.0 - sp.r - sp.g - sp.b - sp.a, 0.0, 1.0);
	vec2 xz = wpos.xz;
	float dist = length(VERTEX);
	float nfade = 1.0 - smoothstep(normal_fade_end * 0.6, normal_fade_end, dist);
	bool do_n = nfade > 0.001;
	float arid = COLOR.r; float wet = COLOR.g;

	// macro variation (ALU only) breaks tiling from the air
	float m1 = vnoise(xz / 23.0); float m2 = vnoise(xz / 97.0 + 7.3);
	float macro = mix(0.86, 1.1, m1 * 0.45 + m2 * 0.55);

	vec3 alb = vec3(0.0); vec3 pert = vec3(0.0); float rough = 0.0;
	vec3 N = normalize(wnrm);

	vec4 w = sp; float wb = wg;

	if (wb > 0.004) {
		vec2 uv = xz / grass_size;
		vec3 a = texture(grass_alb, uv).rgb;
		float far_mix = smoothstep(25.0, 90.0, dist);
		if (far_mix > 0.0) a = mix(a, texture(grass_alb, uv * 0.173 + 0.31).rgb, far_mix * 0.5);   // second scale hides repeats
		a *= grass_tint; a = mix(a, a * dry_tint * vec3(1.0, 0.97, 0.8), arid * 0.8);
		alb += a * wb; rough += grass_roughness * wb;
		if (do_n) pert += top_pert(unpack_n(texture(grass_nrm, uv))) * wb;
	}
	if (w.r > 0.004) {
		vec2 uv = xz / forest_size;
		alb += texture(forest_alb, uv).rgb * forest_tint * w.r; rough += roughness_layers.x * w.r;
		if (do_n) pert += top_pert(unpack_n(texture(forest_nrm, uv))) * w.r;
	}
	if (w.g > 0.004) {
		vec3 bw = pow(abs(N), vec3(4.0)); bw /= (bw.x + bw.y + bw.z);
		vec2 ux = vec2(wpos.z, -wpos.y) / rock_size; vec2 uy = xz / rock_size; vec2 uz = vec2(wpos.x, -wpos.y) / rock_size;
		vec3 a = texture(rock_alb, ux).rgb * bw.x + texture(rock_alb, uy).rgb * bw.y + texture(rock_alb, uz).rgb * bw.z;
		a = mix(a, vec3(dot(a, vec3(0.3, 0.59, 0.11))), smoothstep(0.5, 0.9, arid) * 0.75);   // Rock030 has green lichen: remove it in the desert
		a = mix(a, a * desert_rock_tint, arid);
		if (desert_rock_mix > 0.0) a = mix(a, texture(special_alb, uy * 1.7).rgb * vec3(0.92, 0.78, 0.62), desert_rock_mix * smoothstep(0.6, 0.9, arid));   // sandstone look
		alb += a * w.g; rough += roughness_layers.y * w.g;
		if (do_n) {
			vec3 nx = unpack_n(texture(rock_nrm, ux)); vec3 ny = unpack_n(texture(rock_nrm, uy)); vec3 nz = unpack_n(texture(rock_nrm, uz));
			pert += (vec3(0.0, nx.y, nx.x) * bw.x + top_pert(ny) * bw.y + vec3(nz.x, nz.y, 0.0) * bw.z) * w.g * 1.3;
		}
	}
	if (w.b > 0.004) {
		vec2 uv = xz / dirt_size;
		vec3 a = texture(dirt_alb, uv).rgb; a = mix(a, a * dry_tint, arid * 0.6);
		alb += a * w.b; rough += roughness_layers.z * w.b;
		if (do_n) pert += top_pert(unpack_n(texture(dirt_nrm, uv))) * w.b;
	}
	if (w.a > 0.004) {
		vec2 uv = xz / special_size;
		vec3 a = texture(special_alb, uv).rgb * special_tint;
		a = mix(vec3(dot(a, vec3(0.299, 0.587, 0.114))), a, special_sat);
		a *= mix(1.0, mix(0.78, 1.18, COLOR.b), special_tone);
		alb += a * w.a; rough += roughness_layers.w * w.a;
		if (do_n) pert += top_pert(unpack_n(texture(special_nrm, uv))) * w.a;
	}
	alb *= macro;
	alb = mix(alb, alb * 0.62, wet * 0.8);
	rough = mix(rough, 0.45, wet * 0.6);

	vec3 n = normalize(N + pert * normal_strength * nfade);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = alb;
	ROUGHNESS = rough;
	SPECULAR = 0.3;
	METALLIC = 0.0;
}
