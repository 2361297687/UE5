shader_type canvas_item;
render_mode unshaded;
uniform float impulse;
uniform vec3 energy : source_color;
void fragment(){
	vec2 uv = UV * 2.0 - 1.0;
	float falloff = dot(uv,uv);
	float shade = .36*smoothstep(.32,1.8,falloff);
	float light = 0.;
	if(impulse > .012) {
		float angle = atan(uv.y,uv.x);
		float flare = pow(abs(sin(64.*angle)*cos(37.*angle)),4.);
		float v = smoothstep(.2,1.26,falloff);
		light = impulse*v*(.45+.5*flare);
	}
	COLOR = vec4(mix(vec3(.012,.019,.023),energy,clamp(light*2.7,0.,1.)),shade+light*.42);
}
