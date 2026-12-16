shader_type canvas_item;
render_mode unshaded;
void fragment(){
	vec2 uv = UV * 2.0 - 1.0;
	float falloff = dot(uv,uv);
	COLOR = vec4(.012,.019,.023,.31*smoothstep(.34,1.84,falloff));
}
