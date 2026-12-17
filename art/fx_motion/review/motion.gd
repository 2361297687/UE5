extends Node3D

const CLIPS = ["Idle","Walk","Run","Jump","Dodge","Attack","Haste","Dart","Converge","Nova"]
const LABELS = ["待机","行走","奔跑","跳跃","闪避","普通攻击","Q   疾风","E   飞镖","R   双轨三爆","T   蓄力手里剑"]
const KEYS = [KEY_1,KEY_2,KEY_3,KEY_4,KEY_5,KEY_6,KEY_Q,KEY_E,KEY_R,KEY_T]
const LENGTHS = [108,64,60,36,26,31,42,43,69,93]
const RANGE_END = Vector3(0,.96,3.36)
const CYAN = Color("7bfafa")
const VIOLET = Color("cf97ff")
const TINT = Color("ffb355")
const FX_COUNT = [11,8,7,10,8,7]
var runner: Node3D
var anim: AnimationPlayer
var camera = Camera3D.new()
var barok: Node3D
var mode = -1
var playhead = 0.0
var total = 0
var paused = false
var slow = false
var orbit = 0.0
var angle = 0.0
var zoom = 1.0
var label = Label.new()
var help = Label.new()
var line = ColorRect.new()
var current = -1
var previous = -1.0
var capture = OS.get_environment("FX_RECORD")
var folder = OS.get_environment("FX_OUTPUT")
var audio = {}
var sheets = []
var projectile: Node3D
var sparks = []
var rings = []
var arcs = []
var lamp = OmniLight3D.new()
var hits = []
var flare = Sprite3D.new()
var cues = {
    1:[[0,"Foot"],[16,"Foot"],[32,"Foot"],[48,"Foot"]],
    2:[[0,"Foot"],[10,"Foot"],[20,"Foot"],[30,"Foot"],[40,"Foot"],[50,"Foot"]],
    3:[[27,"Foot"]],4:[[5,"s0"]],5:[[9,"s0"]],6:[[13,"s4"]],
    7:[[14,"s0"],[26,"s1"]],8:[[25,"s0"],[39,"s1"],[46,"s1"],[53,"s1"]],
    9:[[6,"s2"],[51,"s0"],[66,"s3"]]
}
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
    env.tonemap_exposure = .7
    env.fog_enabled = true
    env.fog_light_color = Color("244253")
    env.fog_density = .003
    env.fog_sky_affect = .25
    camera.environment = env
    camera.fov = 33
    add_child(camera)
    sun(Vector3(-5,9,6),Color("ffd3a2"),1.3,true)
    sun(Vector3(6,4,-6),Color("2ae4ff"),1.19)
    sun(Vector3(-8,2,-5),Color("ff8231"),.96)
    sun(Vector3(4,3,4),Color("9accff"),.47)
    var metal = surface(Color("233243"),.17,.88)
    var slab = BoxMesh.new()
    slab.size = Vector3(.991,.08,.991)
    var floor_grid = MultiMesh.new()
    floor_grid.transform_format = MultiMesh.TRANSFORM_3D
    floor_grid.mesh = slab
    floor_grid.instance_count = 40*40
    for i in floor_grid.instance_count:
        floor_grid.set_instance_transform(i, Transform3D(Basis.IDENTITY,
            Vector3(i%40-19.5,-.041,floori(i/40.0)-19.5)))
    var grid = MultiMeshInstance3D.new()
    grid.multimesh = floor_grid
    grid.material_override = metal
    add_child(grid)
    var plane = PlaneMesh.new()
    plane.size = Vector2(200,200)
    piece(plane,surface(Color("0c1722")),Vector3.DOWN*.015)
    var border = BoxMesh.new()
    var seam = neon(Color("3398aa"))
    var gold = neon(Color("c8874d"))
    for s in [-1,1]:
        var guide = piece(border,seam,Vector3(s*2.97,0,0))
        guide.scale = Vector3(.014,.004,23)
        for j in range(-10,11):
            var tick = piece(border,gold,Vector3(s*2.87,.001,j))
            tick.scale = Vector3(.072,.004,.016)
    lamp.omni_range = 2.5
    add_child(lamp)

func _ready():
    stage()
    for n in LENGTHS: total += n
    runner = preload("res://Runner.glb").instantiate()
    add_child(runner)
    anim = runner.find_child("AnimationPlayer",true,false)
    anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    print(anim.get_animation_list())
    for clip in CLIPS:
        assert(anim.has_animation(clip))
    setup_fx()
    interface()
    for cue in ["Foot","s0","s1","s2","s3","s4"]:
        var sound = AudioStreamPlayer.new()
        add_child(sound)
        sound.stream = load("res://"+cue+".wav")
        sound.max_polyphony = 4
        sound.volume_db = -8 if cue=="Foot" else -4
        audio[cue] = sound
    if not capture.is_empty() and not folder.is_empty():
        set_process(false)
        record.call_deferred()
    else:
        display_frame(0)

func interface():
    var layer = CanvasLayer.new()
    add_child(layer)
    var font = load("res://type.otf")
    for control in [label,help]:
        layer.add_child(control)
        control.add_theme_font_override("font",font)
        control.add_theme_constant_override("outline_size",6)
        control.add_theme_color_override("font_outline_color",Color("09101dcc"))
    label.position = Vector2(36,26)
    label.add_theme_font_size_override("font_size",27)
    label.add_theme_color_override("font_color",Color("ffe0ab"))
    help.position = Vector2(35,665)
    help.add_theme_font_size_override("font_size",17)
    help.text = "0 连播   1 待机   2 走   3 跑   4 跳   5 闪避   6 普攻   Q E R T 技能    空格 暂停    S 慢放    ← → 逐帧    B 同框    拖动旋转    滚轮缩放"
    help.visible = capture.is_empty()
    layer.add_child(line)
    line.position.y = 716
    line.size.y = 4
    line.color = Color("3cd3db")

func _process(dt):
    if not paused:
        var duration = total if mode<0 else LENGTHS[mode]
        playhead = fmod(playhead+minf(dt,.08)*(15 if slow else 30),duration)
    display_frame(dt)

func select(index):
    mode = index
    current = -1
    playhead = 0
    paused = false
    for player in audio.values(): player.stop()

func _unhandled_input(event):
    if event is InputEventMouseMotion and event.button_mask&MOUSE_BUTTON_MASK_LEFT:
        orbit -= event.relative.x*.006
        angle = clampf(angle+event.relative.y*.005,-.22,1.1)
    if event is InputEventMouseButton and event.pressed:
        if event.button_index==MOUSE_BUTTON_WHEEL_UP: zoom = maxf(.34,zoom*.89)
        if event.button_index==MOUSE_BUTTON_WHEEL_DOWN: zoom = minf(2.8,zoom*1.12)
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode in KEYS:
            select(KEYS.find(event.keycode))
        match event.keycode:
            KEY_0: select(-1)
            KEY_S: slow = not slow
            KEY_SPACE: paused = not paused
            KEY_LEFT,KEY_RIGHT:
                var limit = total if mode<0 else LENGTHS[mode]
                playhead = fposmod(roundf(playhead)+(1 if event.keycode==KEY_RIGHT else -1),limit)
                paused = true
            KEY_B:
                if not barok:
                    barok = load("res://Barok.glb").instantiate()
                    add_child(barok)
                    barok.position = Vector3(-7,0,0)
                    barok.visible = false
                barok.visible = not barok.visible
                zoom = 1.0
                orbit = 0.0
                angle = 0.0
            KEY_HOME:
                orbit = 0
                angle = 0
                zoom = 1
            KEY_ESCAPE: get_tree().quit()

func display_frame(delta):
    var idx = mode
    var f: float = playhead
    if idx<0:
        idx = 0
        while idx<9 and f>=LENGTHS[idx]:
            f -= LENGTHS[idx]
            idx+=1
    var compare = barok and barok.visible
    var amount = float(LENGTHS[idx])
    if current!=idx or f<previous:
        var blend = .12 if mode<0 and current>=0 and idx in [1,2,3] and capture in ["","all"] else 0.0
        anim.play(CLIPS[idx],blend)
        current = idx
        previous = -1
    if not paused and capture.is_empty():
        for cue in cues.get(idx,[]):
            if previous<cue[0] and f>=cue[0]:
                audio[cue[1]].play()
    previous = f
    var stamp = f/30.0
    var length = anim.get_animation(CLIPS[idx]).length
    if idx in [1,2]:
        stamp = fmod(stamp,length)
    stamp = minf(stamp,length-.0001)
    var dt = minf(delta,stamp) if not paused else 0.0
    anim.seek(stamp-dt,false)
    anim.advance(dt)
    var offset = Vector3.ZERO
    if idx==1: offset.z = .87*(f/32-2)-4.29
    if idx==2: offset.z = 1.43*(f/20-3)
    if idx==4: offset.x = 1.6*(smoothstep(4,17,f)-.5)
    if compare: offset += Vector3(2,0,1.86)
    runner.position = offset
    show_fx(idx,f)
    var focus = offset+Vector3(0,.856,0)
    var spin = .38
    var pitch = .157
    var distance = 3.62
    if idx==0:
        spin = lerpf(-.42,.51,smoothstep(0,amount,f)) if mode<0 else .32
    if idx in [1,2]:
        spin = .51+.54*smoothstep(0,1,(idx-1+f/amount)/2)
        distance = 3.82
    if idx==3:
        focus.y += .26*sin(PI*f/amount)
        distance = 4.05
        spin = .8
    if idx==4:
        spin = .22
        focus.x *= .55
        distance = 4.1
    if idx in [5,6]: spin = .5
    if idx==6: focus.y += .12
    if idx>=7:
        var windup = [8,17,32][idx-7]
        var release = [17,29,55][idx-7]
        var widen = smoothstep(windup,release+4,f)
        focus.z += 2.03*widen
        spin = .68+.62*widen
        distance = 4.04+1.57*widen
        pitch = .21
        if idx==9 and f>=66:
            focus.y += .075*exp(-(f-66)*.28)*cos((f-66)*2.8)
    if compare:
        focus = Vector3(-5,6.25,0)
        distance = 29.5
        pitch = .16
        spin = .23
    spin += orbit
    pitch = clampf(pitch+angle,.018,1.39)
    camera.position = focus+Vector3(sin(spin)*cos(pitch),sin(pitch),cos(spin)*cos(pitch))*distance*zoom
    camera.look_at(focus)
    label.text = "飞侠    /    "+LABELS[idx]+("    ×0.5" if slow else "")+("    ‖" if paused else "")
    if compare: label.text += "     7.87 ∶ 1"
    line.size.x = 1280*playhead/(total if mode<0 else amount)

func record():
    var frames = capture.split(",")
    if capture=="all":
        frames.clear()
        for i in total: frames.append(str(i))
    for item in frames:
        playhead = float(item)
        display_frame(1.0/30)
        await RenderingServer.frame_post_draw
        get_viewport().get_texture().get_image().save_jpg(folder.path_join("%04d.jpg"%int(item)),.95)
    get_tree().quit()

func setup_fx():
    projectile = preload("res://Star.glb").instantiate()
    add_child(projectile)
    for i in 6:
        sheets.append(load("res://fx%d.png"%i))
    for i in 7:
        var sprite = Sprite3D.new()
        add_child(sprite)
        sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
        sprite.render_priority = 2
        hits.append(sprite)
    # A soft central flash sits behind the transparent core of the impact sheet.
    var image = Image.create(96,96,false,Image.FORMAT_RGBA8)
    for x in 96:
        for y in 96:
            var radius = Vector2(x-48,y-48).length()/48
            image.set_pixel(x,y,Color(1,1,1,1-smoothstep(.54,1.0,radius)))
    flare.texture = ImageTexture.create_from_image(image)
    flare.billboard = BaseMaterial3D.BILLBOARD_ENABLED
    flare.pixel_size = .007
    flare.render_priority = 1
    add_child(flare)
    var bead = SphereMesh.new()
    bead.radial_segments = 8
    bead.rings = 4
    for i in 90:
        sparks.append(piece(bead,neon(CYAN),Vector3.ZERO))
    for i in 4:
        var hoop = TorusMesh.new()
        hoop.inner_radius = .985
        hoop.outer_radius = 1
        hoop.rings = 60
        hoop.ring_segments = 6
        rings.append(piece(hoop,neon(CYAN),Vector3.ZERO))
    for i in 4:
        var mesh = ImmediateMesh.new()
        arcs.append(piece(mesh,neon(CYAN),Vector3.ZERO))

func gif(slot: int, kind: int, point: Vector3, age: float, frames: int, width: float, looping := false):
    if age<0 or (not looping and age>=frames): return
    var sprite: Sprite3D = hits[slot]
    sprite.visible = true
    sprite.hframes = FX_COUNT[kind]
    sprite.texture = sheets[kind]
    sprite.pixel_size = width*float(sprite.hframes)/sprite.texture.get_width()
    sprite.frame = mini(sprite.hframes-1,floori(fmod(age,frames)*sprite.hframes/frames))
    sprite.position = point

func ring(index, p, radius, opacity, tint, tilt=0.0):
    var ob: MeshInstance3D = rings[index]
    ob.visible = true
    ob.position = p
    ob.scale = Vector3.ONE*maxf(.001,radius)
    ob.rotation = Vector3(tilt,0,0)
    ob.material_override.albedo_color = Color(tint,clampf(opacity,0,1))

func ribbon(index, path: Array, width: float, color: Color):
    var ob: MeshInstance3D = arcs[index]
    ob.visible = true
    ob.material_override.albedo_color = color
    var mesh: ImmediateMesh = ob.mesh
    mesh.clear_surfaces()
    mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
    for i in path.size():
        var size = width*sin(PI*i/(path.size()-1))
        mesh.surface_add_vertex(path[i]+Vector3.UP*size)
        mesh.surface_add_vertex(path[i]-Vector3.UP*size)
    mesh.surface_end()

func particle(i, point, size, color):
    var ob: MeshInstance3D = sparks[i]
    ob.visible = true
    ob.position = point
    ob.scale = Vector3.ONE*maxf(size,.0001)
    ob.material_override.albedo_color = color

func blast(t, size, tint):
    if t<0 or t>20: return
    var u: float = t/20.0
    var radius = sqrt(u)*size
    lamp.position = RANGE_END
    lamp.light_color = tint
    lamp.light_energy = 5.0*(1-u)*(1-u)
    ring(0,RANGE_END,radius,1-u,tint,PI/2)
    ring(1,RANGE_END,radius*.79,1-u,Color.WHITE,PI/2)
    ring(2,Vector3(0,.017,RANGE_END.z),radius*1.15,1-u,tint)
    for i in 66:
        var a = 2.4*i
        var axis = Vector3(cos(a),sin(a),sin(15*a)).normalized()
        particle(i,RANGE_END+axis*radius*(.45+.09*(i%9))-Vector3.UP*u*u*.61,
            (.016+.009*(i%5))*(1-u),tint if i%3 else Color.WHITE)

func dart(f, large):
    var start: float = 55 if large else 17
    var duration: float = 11 if large else 9
    var origin = Vector3(0,1.25,.84) if large else Vector3(.251,.917,.612)
    if f>=start and f<start+duration:
        var u: float = (f-start)/duration
        projectile.visible = true
        projectile.position = origin.lerp(RANGE_END,u)
        projectile.rotation = Vector3(.3,.81,u*TAU*2.57)
        projectile.scale = Vector3.ONE*(3.95 if large else 1.42)
        for i in 2:
            var path = []
            for j in 16:
                var v = maxf(0,u-j*.024)
                path.append(origin.lerp(RANGE_END,v)+Vector3.UP*(.16 if large else .053)*sin(v*9+i*PI))
            ribbon(i,path,.051 if large else .025,VIOLET if i==0 else CYAN)
        if large: gif(0,4,projectile.position,f-start,9,1.91,true)
    var age: float = f-start-duration
    gif(1,5 if large else 0,RANGE_END,age,21 if large else 14,2.54 if large else 1.65)
    if large and age>=0 and age<20:
        flare.visible = true
        flare.position = RANGE_END
        flare.modulate = Color(1,1,1,1-smoothstep(12,20,age))
    blast(age,1.71 if large else .79,CYAN if large else VIOLET)

func twin_point(side,u):
    var p = Vector3(.17*side,1.03,.61).lerp(RANGE_END,u)
    return p+Vector3(.61,.62,.02)*side*sin(PI*u)

func converge(f):
    if f>=29 and f<39:
        var u: float = (f-29)/10.0
        for i in 2:
            var side = 2*i-1
            var path = []
            for j in 20:
                path.append(twin_point(side,maxf(0,u-j*.026)))
            ribbon(i,path,.04,VIOLET)
            gif(i,1,path[0],f-29,8,1.12,true)
    for i in 3:
        var age: float = f-39-7*i
        var p = RANGE_END+Vector3((i-1)*.18,.16*(i%2),.19*i)
        gif(i+2,2,p,age,10,1.25+.23*i)
        if age>=0 and age<7: blast(age*2.7,.91+.12*i,VIOLET)

func charge(f):
    if f<6 or f>=55: return
    var u = smoothstep(6,52,f)
    var origin = Vector3(0,.91+.34*smoothstep(32,49,f),.84)
    gif(3,3,origin,f-6,13,1.11+u*.82,true)
    lamp.position = origin
    lamp.light_color = VIOLET
    lamp.light_energy = .6+u*1.72
    for i in 3:
        ring(i,origin,.22+u*.19+.066*i,.79,VIOLET if i==1 else CYAN,PI/2)
        rings[i].rotate_y(.76*sin(f*.17+i))
    for i in 72:
        var v = 1-fposmod((f+i*3.591)/19,1)
        var a = i*2.94+v*4
        var axis = Vector3(cos(a),sin(a),.43*cos(3*a))
        particle(i,origin+axis*.85*v,.038*(1-v),VIOLET if i%2 else CYAN)

func show_fx(index,f):
    for batch in [sparks,rings,hits,arcs]:
        for ob in batch: ob.visible = false
    lamp.light_energy = 0
    projectile.visible = false
    flare.visible = false
    if index==5 and f>=8 and f<21:
        for i in 2:
            var path = []
            for j in 32:
                var u = clampf((f-8-j*.21)/7.0,0,1)
                var a = lerpf(1.35,-1.12,u)
                path.append(Vector3(sin(a)*.91,1.035-.43*u+i*.067,.2+cos(a)*.81))
            ribbon(i,path,.016 if i else .044,Color("fff7bac9") if i else Color("ef482ca9"))
    if index==4 and f>=5 and f<21:
        for i in 4:
            var path = []
            for j in 18:
                path.append(runner.position+Vector3(-j*.072,.45+i*.18+.056*sin(j*.4+i),.14))
            ribbon(i,path,.019,Color(CYAN,sin(PI*(f-5)/16)))
    if index==6 and f>=9:
        var fade = smoothstep(9,19,f)*(1-smoothstep(30,41,f))
        lamp.light_color = CYAN
        lamp.position = Vector3(.12,.62,.34)
        lamp.light_energy = 1.3*fade
        for i in 3:
            var path = []
            for j in 27:
                var a = f*.33+i*TAU/3-j*.127
                path.append(Vector3(cos(a)*.57,.16+.037*j+.2*i,sin(a)*.57))
            ribbon(i,path,.022*fade,CYAN if i!=1 else Color.WHITE)
            ring(i,Vector3.UP*(.02+i*.022),.39+.19*i,fade,CYAN)
        for i in 53:
            var a = i*2.89+.08*f
            var h = fposmod(f*.067+i*.43,1.52)
            particle(i,Vector3(.53*cos(a),h,.53*sin(a)),.031*fade,CYAN)
    if index==7: dart(f,false)
    if index==8: converge(f)
    if index==9:
        charge(f)
        dart(f,true)
