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
		SPECULAR = .11+wet*.15;
		ROUGHNESS = max(.39, ROUGHNESS);
		ALBEDO *= vec3(.39,.44,.49);
		ALBEDO = mix(ALBEDO,ALBEDO*vec3(.54,.74,.82),wet);
		// Broken brass and turquoise inlays give the moving eye camera a ground reference.
		vec2 p = local.xz;
		float d = length(p);
		float a = atan(p.y,p.x);
		float r = abs(d-1.72);
		float groove = min(abs(r-.054), abs(r-.125));
		float rim = 1.-smoothstep(.005,.014,groove);
		float dashes = (1.-smoothstep(.002,.022,r))*step(.73,fract(a*30.55775));
		float spokes = (1.-smoothstep(.002,.013,abs(sin(a*8.))*d))*smoothstep(.95,1.38,d)*(1.-smoothstep(1.88,2.35,d));
		float inlay = clamp((rim+spokes)*smoothstep(.15,.65,field.b),0.,1.);
		ALBEDO = mix(ALBEDO,vec3(.42,.23,.095),inlay);
		EMISSION = vec3(.07,.037,.012)*inlay+vec3(.026,.29,.32)*dashes;
	}
	if(crystal){
		ROUGHNESS=.21;
		EMISSION=base.rgb*(.16+.84*pow(1.-abs(dot(NORMAL,VIEW)),2.))*field.b;
	}
}
