extends Node3D

const BOSS = preload("res://Barok.glb")
const HERO = preload("res://Starlight.glb")
const CLIPS = ["Idle", "Walk", "GroundSlam"]
const TITLES = ["待机", "行走", "拍地重击"]
const DURATION = [11.6,4.8,3.2,3.6]
const SPEED = 4.05 / 1.6
const RADIUS = 10.0
const CENTER = Vector3(0,0,6.65)
var actor: Node3D
var player: Node3D
var anim: AnimationPlayer
var camera = Camera3D.new()
var mode = 0
var elapsed = 0.0
var paused = false
var slow = false
var azimuth = .49
var elevation = .32
var distance = 37.0
var rng = RandomNumberGenerator.new()
var title = Label.new()
var help = Label.new()
var line = ColorRect.new()
var impact = OmniLight3D.new()
var wave: Node3D
var cracks: Node3D
var glow: StandardMaterial3D
var crest: StandardMaterial3D
var fragments: Array[Dictionary] = []
var clouds: Array[Dictionary] = []
var dust_texture: Texture2D
var current = -1
var sound_players = {}
var last_t = -1.0
var capture = OS.get_environment("MOTION_CAPTURE")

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

func sun(from: Vector3, color: Color, power: float, shadows := false):
    var light = DirectionalLight3D.new()
    add_child(light)
    light.position = from
    light.look_at(Vector3.ZERO)
    light.light_color = color
    light.light_energy = power
    light.shadow_enabled = shadows
    light.directional_shadow_max_distance = 72
    light.shadow_bias = .045
    light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL

func stage():
    var env = Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("101f2c")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("9bb3cd")
    env.ambient_light_energy = .67
    env.tonemap_mode = Environment.TONE_MAPPER_ACES
    env.tonemap_exposure = .83
    env.fog_enabled = true
    env.fog_light_color = Color("244253")
    env.fog_density = .003
    env.fog_sky_affect = .25
    camera.environment = env
    camera.fov = 33
    add_child(camera)
    sun(Vector3(-5,9,6),Color("ffd3a2"),1.58,true)
    sun(Vector3(6,4,-6),Color("2ae4ff"),2.18)
    sun(Vector3(-8,2,-5),Color("ff8231"),1.43)
    sun(Vector3(4,3,4),Color("9accff"),.47)
    var floor_mat = surface(Color("192732"),.29,.7)
    var slab = BoxMesh.new()
    slab.size = Vector3(3.96,.35,3.96)
    var tiles = MultiMesh.new()
    tiles.transform_format = MultiMesh.TRANSFORM_3D
    tiles.use_colors = true
    tiles.mesh = slab
    tiles.instance_count = 28*28
    for i in tiles.instance_count:
        var p = Vector3((i%28-13.5)*4,-.18,(floori(i/28.0)-13.5)*4)
        tiles.set_instance_transform(i,Transform3D(Basis.IDENTITY,p))
        tiles.set_instance_color(i,Color.WHITE.darkened(rng.randf_range(0,.17)))
    var floor_node = MultiMeshInstance3D.new()
    floor_node.multimesh = tiles
    floor_mat.vertex_color_use_as_albedo = true
    floor_node.material_override = floor_mat
    add_child(floor_node)
    var floor_plane = PlaneMesh.new()
    floor_plane.size = Vector2(150,150)
    piece(floor_plane,surface(Color("101620")),Vector3.DOWN*.03)
    var rail = BoxMesh.new()
    var edge = surface(Color("556776"),.63)
    var strip = neon(Color("43b8cc"))
    for i in 64:
        var angle = i*TAU/64
        var out = Vector3(sin(angle),0,cos(angle))
        var beam = piece(rail,edge,out*22+Vector3.UP*.21)
        beam.scale = Vector3(2.13,.42,.53)
        beam.rotation.y = angle
        var lamp = piece(rail,strip,out*21.72+Vector3.UP*.39)
        lamp.scale = Vector3(1.46,.047,.04)
        lamp.rotation.y = angle
    add_child(impact)
    impact.position = CENTER+Vector3.UP*1.65
    impact.omni_range = 18
    impact.light_color = Color("ff7921")

func _ready():
    rng.seed = 491
    stage()
    actor = BOSS.instantiate()
    player = HERO.instantiate()
    add_child(actor)
    add_child(player)
    player.position = Vector3(-1.9,0,9.87)
    player.rotation.y = PI-.24
    anim = actor.find_child("AnimationPlayer",true,false)
    anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    print(anim.get_animation_list())
    build_effects()
    overlay()
    for cue in ["Quake","Fall","Foot"]:
        var audio = AudioStreamPlayer.new()
        add_child(audio)
        audio.stream = load("res://"+cue+".wav")
        sound_players[cue] = audio
    if not capture.is_empty():
        set_process(false)
        record.call_deferred()
    else:
        update_pose(0)

func _process(delta):
    if not paused:
        elapsed = fmod(elapsed+minf(.08,delta)*(.5 if slow else 1.0),DURATION[mode])
    update_pose(delta)

func _unhandled_input(event):
    if event is InputEventMouseMotion and event.button_mask&MOUSE_BUTTON_MASK_LEFT:
        azimuth -= event.relative.x*.006
        elevation = clampf(elevation+event.relative.y*.005,.04,1.36)
    if event is InputEventMouseButton and event.pressed:
        if event.button_index==MOUSE_BUTTON_WHEEL_UP:
            distance = maxf(10,distance-2)
        if event.button_index==MOUSE_BUTTON_WHEEL_DOWN:
            distance = minf(65,distance+2)
    if event is InputEventKey and event.pressed and not event.echo:
        match event.keycode:
            KEY_1,KEY_2,KEY_3,KEY_4:
                mode = event.keycode-KEY_1
                elapsed = 0
                current = -1
                paused = false
            KEY_SPACE: paused = not paused
            KEY_S: slow = not slow
            KEY_R:
                azimuth = .49
                elevation = .32
                distance = 37
            KEY_LEFT,KEY_RIGHT:
                paused = true
                elapsed = fposmod(elapsed+(1.0 if event.keycode==KEY_RIGHT else -1.0)/30,DURATION[mode])
            KEY_ESCAPE: get_tree().quit()

func update_pose(delta):
    var index = mode-1
    var t = elapsed
    if mode==0:
        index = 0 if t<4.8 else (1 if t<8 else 2)
        t -= [0.0,4.8,8.0][index]
    var z = -8.1 if index==0 and mode==0 else 0.0
    if index==1:
        z = (t-3.2)*SPEED
    actor.position.z = z
    if current!=index or t<last_t:
        last_t = -1.0
    if not paused and capture.is_empty():
        if index==1 and floori(last_t/.8)<floori(t/.8):
            sound_players.Foot.play()
        if index==2:
            if last_t<1.11 and t>=1.11: sound_players.Fall.play()
            if last_t<1.6 and t>=1.6: sound_players.Quake.play()
    last_t = t
    if current!=index:
        anim.play(CLIPS[index],.19 if current>=0 and index>0 and capture in ["","all"] else 0.0)
        current = index
    var stamp = fmod(t,1.6) if index==1 else t
    var dt = minf(stamp,delta) if capture in ["","all"] else 0.0
    anim.seek(stamp-dt,false)
    anim.advance(dt)
    var hit_time = t-1.6 if index==2 else -5.0
    if absf(hit_time)<.0001: hit_time = 0.0
    effects(hit_time,index,t)
    var focus = Vector3(0,5.2,z+4.75)
    var spin = azimuth
    var pitch = elevation
    var length = distance
    var wide = 1.0-smoothstep(-8.1,-3.2,z)
    focus.y -= .83*wide
    length += 3.3*wide
    if not capture.is_empty() and mode==0:
        spin = .25+.64*smoothstep(2.3,6.9,elapsed)-.52*smoothstep(7.1,9.64,elapsed)
        pitch = .23+.09*smoothstep(3.2,6.5,elapsed)+.125*smoothstep(9.26,9.91,elapsed)
    if index==2:
        focus.y += 1.03*sin(PI*clampf(t/1.6,0,1))
        var follow = smoothstep(1.27,1.76,t)*(1-smoothstep(2.36,3.43,t))
        focus.y -= 1.66*follow
        focus.z += 2.8*follow
        length += 2.4*smoothstep(.5,1.26,t)
        length -= 2.4*smoothstep(2.5,3.6,t)
    if hit_time>=0:
        var shake = exp(-hit_time*8)
        focus += Vector3(sin(76*hit_time),-cos(55*hit_time),0)*shake*.46
    camera.position = focus+Vector3(sin(spin)*cos(pitch),sin(pitch),cos(spin)*cos(pitch))*length
    camera.look_at(focus)
    title.text = "巴洛克   /   "+TITLES[index]+("    ×0.5" if slow else "")+("    ‖" if paused else "")
    line.size.x = 1280*elapsed/DURATION[mode]

func overlay():
    var layer = CanvasLayer.new()
    add_child(layer)
    var font = load("res://type.otf")
    for l in [title,help]:
        layer.add_child(l)
        l.add_theme_font_override("font",font)
        l.add_theme_constant_override("outline_size",5)
        l.add_theme_color_override("font_outline_color",Color("0c131eab"))
    title.position = Vector2(35,26)
    title.add_theme_font_size_override("font_size",26)
    title.add_theme_color_override("font_color",Color("ffdfaa"))
    help.position = Vector2(35,663)
    help.add_theme_font_size_override("font_size",18)
    help.text = "1 连播    2 待机    3 行走    4 重击      空格 暂停     S 慢放     ← → 逐帧     拖动旋转     滚轮缩放     R 复位"
    help.visible = capture.is_empty()
    layer.add_child(line)
    line.color = Color("f8ad49")
    line.position.y = 716
    line.size.y = 4

func record():
    var frames = capture.split(",")
    if capture=="all":
        frames.clear()
        for i in 348: frames.append(str(i))
    for f in frames:
        elapsed = int(f)/30.0
        update_pose(1.0/30)
        await RenderingServer.frame_post_draw
        get_viewport().get_texture().get_image().save_jpg("/tmp/motion_frames/%04d.jpg"%int(f),.96)
    get_tree().quit()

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
    for side in [-1,1]:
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
    for j in 140:
        var axis = Vector3.FORWARD.rotated(Vector3.UP,rng.randf()*TAU)
        var spark = j%3==0
        var ob = piece(rock,sparks if spark else stone,CENTER)
        var size = rng.randf_range(.08,.53)
        ob.scale = Vector3(.033,.17,.032) if spark else Vector3(size,size*.6,size*.7)
        fragments.append({"node":ob,"v":axis*rng.randf_range(1.5,7.0)+Vector3.UP*rng.randf_range(3.3,12.1),
            "p":CENTER+Vector3(5.92 if j%2 else -5.92,.04,0)+axis*rng.randf_range(.12,1.1),"delay":rng.randf()*.1})
    var img = Image.create(64,64,false,Image.FORMAT_RGBA8)
    for x in 64:
        for y in 64:
            var radius = Vector2(x-32,y-32).length()/32
            img.set_pixel(x,y,Color(1,1,1,pow(maxf(0,1-radius*radius),3)))
    dust_texture = ImageTexture.create_from_image(img)
    for j in 112:
        var cloud = Sprite3D.new()
        add_child(cloud)
        cloud.billboard = BaseMaterial3D.BILLBOARD_ENABLED
        cloud.texture = dust_texture
        var v = Vector3.FORWARD.rotated(Vector3.UP,rng.randf()*TAU)
        clouds.append({"node":cloud,"dir":v,"speed":rng.randf_range(2.1,6.3),"delay":rng.randf()*.17,"side":1 if j%2 else -1})

func effects(t: float,index: int,clip_time: float):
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
        var age: float = t-bit.delay
        var ob: Node3D = bit.node
        ob.visible = age>=0 and age<bit.v.y/12.0
        if ob.visible:
            ob.position = bit.p+bit.v*age+Vector3.DOWN*12*age*age
            ob.rotation = Vector3(8,12,6)*age
    for puff in clouds:
        var ob: Sprite3D = puff.node
        var walk = index==1
        var stamp = floorf(clip_time/.8)*.8
        var age: float = (clip_time-stamp if walk else t)-puff.delay
        var u: float = age/(.61 if walk else 1.17)
        ob.visible = u>=0 and u<1 and (not walk or puff.side==1)
        if ob.visible:
            var start: Vector3 = CENTER+Vector3.RIGHT*5.92*puff.side
            if walk:
                start = Vector3(2.5 if fmod(stamp,1.6)<.1 else -2.5,0,(stamp-3.2)*SPEED+1.68)
            var k = .38 if walk else 1.0
            ob.position = start+puff.dir*puff.speed*sqrt(u)*k+Vector3.UP*(.17+u*1.68*k)
            ob.pixel_size = (.027+.084*u)*k
            ob.modulate = Color(.82,.65,.45,.48*(1-u)*k)
