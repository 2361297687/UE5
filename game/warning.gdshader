shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform float progress;
uniform vec3 tint : source_color;
void fragment() {
    vec2 p = (UV - .5) * 2.;
    float r = length(p);
    if (r > 1.) discard;
    float sweep = 1. - smoothstep(.0,.017,abs(r-progress));
    float edge = smoothstep(.979,.986,r);
    float ticks = step(.83,fract(atan(p.y,p.x)*7.63944+.5))*smoothstep(.927,.93,r);
    float core = 1.-smoothstep(.02,.028,abs(r-.078));
    float wave = max(sweep,max(edge,max(ticks,core)));
    ALBEDO = mix(tint,vec3(1.,.78,.41),.61*sweep+progress*.16);
    ALPHA = .16+.16*progress+.12*step(r,progress)+wave*.75;
}
