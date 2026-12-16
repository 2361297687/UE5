shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform vec4 base : source_color;
uniform sampler2D relief : repeat_enable, filter_linear_mipmap_anisotropic;
uniform float frequency = 1.0;
uniform float strength = 0.5;
uniform float metal = 0.0;
uniform bool floor_map = false;
uniform bool crystal = false;

varying vec3 local;
varying vec3 orientation;

void vertex(){
	local = VERTEX * frequency;
	orientation = NORMAL;
}

void fragment(){
	vec3 n = normalize(orientation);
	vec3 blend = pow(abs(n),vec3(5.0));
	blend /= max(dot(blend,vec3(1.0)),0.0001);
	vec4 y = texture(relief,local.xz);
	vec4 field = y;
	vec3 delta = vec3(y.r-.5,0.,y.g-.5);
	if(!floor_map){
		vec4 x = texture(relief,local.zy);
		vec4 z = texture(relief,local.xy);
		field = x*blend.x + y*blend.y + z*blend.z;
		delta = vec3(0.,x.g-.5,x.r-.5)*blend.x + delta*blend.y + vec3(z.r-.5,z.g-.5,0.)*blend.z;
	}
	vec3 bump = normalize(n + 2.*strength*(delta-n*dot(n,delta)));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(bump,0.)).xyz);
	if (!FRONT_FACING) NORMAL *= -1.;
	float cavity = clamp(COLOR.r,.12,1.);
	ALBEDO = base.rgb * (.27 + field.b*1.12) * cavity;
	ROUGHNESS = clamp(field.a,.19,.98);
	METALLIC = metal;
	if(floor_map){
		float wet = 1.-smoothstep(.18,.52,field.a);
		SPECULAR = .16+wet*.23;
		ROUGHNESS = max(.31, ROUGHNESS);
		ALBEDO *= vec3(.43,.45,.46);
		ALBEDO = mix(ALBEDO,ALBEDO*vec3(.54,.74,.82),wet);
	}
	if(crystal){
		ROUGHNESS=.21;
		EMISSION=base.rgb*(.16+.84*pow(1.-abs(dot(NORMAL,VIEW)),2.))*field.b;
	}
}
