shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back;
uniform vec4 light : source_color;
uniform float rim;
uniform float phase;
varying vec3 pos;
void vertex(){
    pos = VERTEX;
}
void fragment(){
    float facing = clamp(dot(normalize(NORMAL),normalize(VIEW)),0.0,1.0);
    float field = sin(12.0*pos.x+phase*0.48+cos(pos.y*9.0))*cos(pos.z*13.0+pos.y*8.0-phase*.31);
    float shell = pow(1.0-facing,2.6)*2.1+pow(abs(field),5.0)*.9+0.06;
    float glow = pow(facing,5.0);
    ALBEDO = light.rgb;
    ALPHA = light.a*mix(glow,shell,rim);
}
