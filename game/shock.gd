extends Node3D
## Two palm fissure origins for GroundSlam and a single boot crater for Stomp.
const RADIUS = 10.0
const CENTER = Vector3.ZERO
var rng = RandomNumberGenerator.new()
var stamp = false
var age = 2.
var impact = OmniLight3D.new()
var wave: Node3D
var cracks: Node3D
var glow: StandardMaterial3D
var crest: StandardMaterial3D
var fragments: Array[Dictionary] = []
var clouds: Array[Dictionary] = []
var dust_texture: Texture2D
func surface(color: Color, metal := 0.0, rough := .65) -> StandardMaterial3D:
    var m = StandardMaterial3D.new()
    m.albedo_color = color
    m.metallic = metal
    m.roughness = rough
    return m

func neon(color: Color) -> StandardMaterial3D:
    var m = surface(color)
    m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    m.cull_mode = BaseMaterial3D.CULL_DISABLED
    return m

func piece(mesh: Mesh, mat: Material, pos: Vector3, parent: Node3D = self) -> MeshInstance3D:
    var ob = MeshInstance3D.new()
    ob.mesh = mesh
    ob.material_override = mat
    parent.add_child(ob)
    ob.position = pos
    return ob


func _ready():
    rng.seed = 491
    add_child(impact)
    impact.position = Vector3.UP*1.65
    impact.omni_range = 18
    impact.light_color = Color("ff7921")
    build_effects()
    hide()

func trigger(point: Vector3, angle: float, radius: float):
    position = point
    rotation.y = angle
    scale = Vector3.ONE * (radius/RADIUS)
    age = 0
    show()
    update_wave(0)

func ribbon(st: SurfaceTool, a: Vector3, b: Vector3, w: float, tip: float):
    var across = (b-a).normalized().cross(Vector3.UP)
    for v in [a+across*w, a-across*w, b+across*tip, b+across*tip, a-across*w, b-across*tip]:
        st.add_vertex(v)

func fissure(black: SurfaceTool, lava: SurfaceTool, at: Vector3, theta: float, count: int, width: float):
    for j in count:
        var angle = theta+rng.randf_range(-.63,.63)
        var target = at+Vector3(sin(angle),0,cos(angle))*rng.randf_range(.41,.86)
        if target.length()>RADIUS:
            return
        var w: float = width*(1.0-float(j)/count)
        ribbon(black,at,target,w*1.8,w*1.42)
        ribbon(lava,at,target,w*.8,w*.52)
        at = target
        if count>7 and j in [2,6]:
            fissure(black,lava,at,theta+rng.randf_range(.64,1.38),5,w*.61)

func build_effects():
    cracks = Node3D.new()
    add_child(cracks)
    cracks.position = CENTER
    var black = SurfaceTool.new()
    var lava = SurfaceTool.new()
    black.begin(Mesh.PRIMITIVE_TRIANGLES)
    lava.begin(Mesh.PRIMITIVE_TRIANGLES)
    for side in ([0] if stamp else [-1,1]):
        for j in 16:
            fissure(black,lava,Vector3(side*5.96,0,0),j*TAU/16,rng.randi_range(8,16),rng.randf_range(.14,.29))
    glow = neon(Color("ffb232"))
    piece(black.commit(),neon(Color("150e12")),Vector3.UP*.026,cracks)
    piece(lava.commit(),glow,Vector3.UP*.037,cracks)
    wave = Node3D.new()
    add_child(wave)
    wave.position = CENTER
    crest = neon(Color("ffdf91"))
    var ring = SurfaceTool.new()
    ring.begin(Mesh.PRIMITIVE_TRIANGLES)
    for j in 165:
        var a = TAU*j/165
        var b = TAU*(j+1)/165
        for r in [1.0,.948,.856]:
            if r<1 and rng.randf()<.52:
                continue
            var p = Vector3(sin(a),0,cos(a))
            var q = Vector3(sin(b),0,cos(b))
            var size = .013 if r==1 else .004
            ribbon(ring,p*r,q*r,size,size)
            if r==1:
                var peak = p*.962+Vector3.UP*rng.randf_range(.11,.71)
                for v in [p,q,peak]:
                    ring.add_vertex(v)
    piece(ring.commit(),crest,Vector3.UP*.091,wave)
    var stone = surface(Color("392f2a"),.13)
    var sparks = neon(Color("ffbf53"))
    var rock = BoxMesh.new()
    for j in 76:
        var axis = Vector3.FORWARD.rotated(Vector3.UP,rng.randf()*TAU)
        var spark = j%3==0
        var ob = piece(rock,sparks if spark else stone,CENTER)
        var size = rng.randf_range(.08,.53)
        ob.scale = Vector3(.033,.17,.032) if spark else Vector3(size,size*.6,size*.7)
        fragments.append({"node":ob,"v":axis*rng.randf_range(1.5,7.0)+Vector3.UP*rng.randf_range(3.3,12.1),
            "p":CENTER+Vector3(0. if stamp else (5.92 if j%2 else -5.92),.04,0)+axis*rng.randf_range(.12,1.1),"delay":rng.randf()*.1})
    var img = Image.create(64,64,false,Image.FORMAT_RGBA8)
    for x in 64:
        for y in 64:
            var radius = Vector2(x-32,y-32).length()/32
            img.set_pixel(x,y,Color(1,1,1,pow(maxf(0,1-radius*radius),3)))
    dust_texture = ImageTexture.create_from_image(img)
    for j in 46:
        var cloud = Sprite3D.new()
        add_child(cloud)
        cloud.billboard = BaseMaterial3D.BILLBOARD_ENABLED
        cloud.texture = dust_texture
        var v = Vector3.FORWARD.rotated(Vector3.UP,rng.randf()*TAU)
        clouds.append({"node":cloud,"dir":v,"speed":rng.randf_range(2.1,6.3),"delay":rng.randf()*.17,"side":1 if j%2 else -1})

func update_wave(dt: float):
    if not visible: return
    age += dt
    var t = age
    if t>1.85:
        hide()
        return
    cracks.visible = t>=0 and t<1.84
    wave.visible = t>=0 and t<.55
    if cracks.visible:
        glow.albedo_color = Color("ffdf66").lerp(Color("dc3913"),smoothstep(.06,.85,t))
        glow.albedo_color.a = 1-smoothstep(.92,1.68,t)
        cracks.position.y = -.12*smoothstep(1.59,1.83,t)
    if wave.visible:
        var radius = 1.4+(RADIUS-1.4)*(1-pow(1-clampf(t/.54,0,1),2))
        wave.scale = Vector3(maxf(.01,radius),1,maxf(.01,radius))
        crest.albedo_color.a = 1-smoothstep(.16,.55,t)
    impact.light_energy = 0 if t<0 else 43*exp(-t*7)
    for bit in fragments:
        var life: float = t-bit.delay
        var ob: Node3D = bit.node
        ob.visible = life>=0 and life<bit.v.y/12.0
        if ob.visible:
            ob.position = bit.p+bit.v*life+Vector3.DOWN*12*life*life
            ob.rotation = Vector3(8,12,6)*life
    for puff in clouds:
        var ob: Sprite3D = puff.node
        var u: float = (t-puff.delay)/1.17
        ob.visible = u>=0 and u<1
        if ob.visible:
            var start = Vector3.ZERO if stamp else Vector3.RIGHT*5.92*puff.side
            ob.position = start+puff.dir*puff.speed*sqrt(u)+Vector3.UP*(.17+u*1.68)
            ob.pixel_size = .027+.084*u
            ob.modulate = Color(.82,.65,.45,.39*(1-u))
