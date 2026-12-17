extends Node3D

const Field = preload("res://field.gd")
const NAMES = ["Q    疾风","E    飞镖","R    双轨三爆","T    蓄力手里剑"]
const CLIPS = ["Haste","Dart","Converge","Nova"]
const KEYS = [KEY_Q,KEY_E,KEY_R,KEY_T]
const TIMES = [84,89,121,151]
const EVENTS = [
    [[15,"wind"]],
    [[22,"cut"],[42,"pierce"]],
    [[33,"split"],[56,"punch1"],[68,"punch2"],[80,"punch3"]],
    [[14,"charge"],[61,"launch"],[87,"rupture"]]
]
var runner: Node3D
var anim: AnimationPlayer
var field = Field.new()
var camera = Camera3D.new()
var dummy = Node3D.new()
var plates = []
var core: StandardMaterial3D
var rim: StandardMaterial3D
var label = Label.new()
var help = Label.new()
var line = ColorRect.new()
var audio = {}
var capture = OS.get_environment("SKILL_FRAMES")
var folder = OS.get_environment("SKILL_OUTPUT")
var mode = -1
var total = 0
var playhead = 0.0
var current = -1
var previous = -1.0
var paused = false
var slow = false
var orbit = 0.0
var angle = 0.0
var zoom = 1.0
var fixed_view = false
var shake = true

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
    light.directional_shadow_max_distance = 15
    light.shadow_bias = .045
    light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL

func stage():
    var env = Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("0b1221")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("9bb3cd")
    env.ambient_light_energy = .67
    env.tonemap_mode = Environment.TONE_MAPPER_ACES
    env.tonemap_exposure = .7
    env.fog_enabled = true
    env.fog_light_color = Color("244253")
    env.fog_density = .017
    env.fog_sky_affect = .25
    camera.environment = env
    camera.fov = 33
    add_child(camera)
    sun(Vector3(-5,9,6),Color("ffd3a2"),1.3,true)
    sun(Vector3(6,4,-6),Color("2ae4ff"),.82)
    sun(Vector3(-8,2,-5),Color("ff8231"),.66)
    sun(Vector3(4,3,4),Color("9accff"),.47)
    var metal = surface(Color("162133"),.23,.7)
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
    var seam = neon(Color("265964"))
    var gold = neon(Color("885639"))
    for s in [-1,1]:
        var guide = piece(border,seam,Vector3(s*2.97,0,0))
        guide.scale = Vector3(.014,.004,23)
        for j in range(-10,11):
            var tick = piece(border,gold,Vector3(s*2.87,.001,j))
            tick.scale = Vector3(.072,.004,.016)

func disk(radius: float, depth: float, mat: Material, parent: Node3D, pos: Vector3, vertical := false):
    var cylinder = CylinderMesh.new()
    cylinder.radial_segments = 32
    cylinder.top_radius = radius
    cylinder.bottom_radius = radius
    cylinder.height = depth
    var ob = piece(cylinder,mat,pos,parent)
    if vertical: ob.rotation.x = PI/2
    return ob

func make_target():
    var graphite = surface(Color("172532"),.72,.31)
    var brass = surface(Color("bc7841"),.58,.38)
    var iron = surface(Color("486379"),.67,.32)
    var glass = surface(Color("061019"),.4,.32)
    core = neon(Color("ff8954"))
    rim = neon(Color("ffcf74"))
    var base = Vector3(0,0,Field.TARGET.z+.17)
    disk(.53,.046,graphite,self,base)
    disk(.422,.058,brass,self,base)
    disk(.398,.064,graphite,self,base)
    disk(.209,.078,core,self,base)
    disk(.179,.095,iron,self,base)
    add_child(dummy)
    disk(.37,.194,graphite,dummy,Vector3.ZERO,true)
    for s in [-1,1]:
        for entry in [[.333,.103,iron],[.282,.133,core],[.257,.145,graphite],[.194,.156,brass],[.157,.166,glass],[.112,.175,rim],[.068,.184,core]]:
            disk(entry[0],.036,entry[2],dummy,Vector3(0,0,s*entry[1]),true)
    for i in 8:
        var segment = Node3D.new()
        dummy.add_child(segment)
        plates.append(segment)
        var block = BoxMesh.new()
        var plate = piece(block,iron if i%2 else brass,Vector3.ZERO,segment)
        plate.scale = Vector3(.222,.119,.239)
        var inlay = piece(block,graphite,Vector3(0,.027,0),segment)
        inlay.scale = Vector3(.154,.083,.248)
        var pulse = piece(block,core,Vector3(0,.042,0),segment)
        pulse.scale = Vector3(.085,.027,.254)
        for s in [-1,1]:
            disk(.019,.022,brass,segment,Vector3(0,-.012,.129*s),true)

func recoil(idx: int,f: float) -> float:
    var push = 0.0
    var flash = 0.0
    var spin = 0.0
    var kick = 0.0
    var j = 0
    for stamp in Field.CONTACTS[idx]:
        var age = f-stamp
        j+=1
        if age<0: continue
        var energy = 1.85 if idx==3 else (.55+j*.174 if idx==2 else .73)
        var t = maxf(0,age-[0,2,1,4][idx])
        push += energy*sin(t*.36)*exp(-t*.126)
        spin += energy*(1-exp(-t*.28))
        flash += energy*exp(-t*.235)
        kick += energy*cos(t*1.73)*exp(-t*.249)
    var fade = 1-smoothstep(TIMES[idx]-11,TIMES[idx],f)
    dummy.visible = idx!=0
    dummy.position = Field.TARGET+Vector3(.074*push,.057*sin(f*.113)+.055*push,.19+.46*push)
    dummy.rotation = Vector3(.36*push,-.64-.44*push,.18*push)
    core.albedo_color = Color("ff7440").lerp(Color.WHITE,minf(flash,1))
    rim.albedo_color = Color("ffdb78").lerp(Color("ffeafb"),minf(flash,1))
    for i in plates.size():
        var a = i*TAU/8+sin(f*.064)*.2+spin*fade*.52
        plates[i].rotation.z = a
        plates[i].position = Vector3(-sin(a),cos(a),0)*(.388+.097*flash)
    return kick

func _ready():
    stage()
    make_target()
    runner = preload("res://Runner.glb").instantiate()
    add_child(runner)
    anim = runner.find_child("AnimationPlayer",true,false)
    anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    add_child(field)
    for n in TIMES: total += n
    var layer = CanvasLayer.new()
    add_child(layer)
    var font = preload("res://type.otf")
    for text_control in [label,help]:
        layer.add_child(text_control)
        text_control.add_theme_font_override("font",font)
        text_control.add_theme_constant_override("outline_size",6)
        text_control.add_theme_color_override("font_outline_color",Color("09101dcc"))
    label.position = Vector2(38,26)
    label.add_theme_font_size_override("font_size",28)
    label.add_theme_color_override("font_color",Color("ffe0ab"))
    help.position = Vector2(38,663)
    help.add_theme_font_size_override("font_size",17)
    help.text = "Q E R T  单招重播      0  连播      空格  暂停      ← →  逐帧      S  慢放      C  固定镜头      V  震动      拖动旋转      滚轮缩放"
    help.visible = capture.is_empty()
    layer.add_child(line)
    line.position.y = 716
    line.size.y = 4
    if not capture.is_empty():
        set_process(false)
        record.call_deferred()
    else:
        for cues in EVENTS:
            for event in cues:
                var sound = AudioStreamPlayer.new()
                sound.stream = load("res://"+event[1]+".wav")
                add_child(sound)
                audio[event[1]] = sound
        display_frame()

func _process(delta):
    if not paused:
        playhead = fmod(playhead+minf(.1,delta)*(15 if slow else 30),total if mode<0 else TIMES[mode])
    display_frame()

func _unhandled_input(event):
    if event is InputEventMouseMotion and event.button_mask&MOUSE_BUTTON_MASK_LEFT:
        orbit -= event.relative.x*.006
        angle = clampf(angle+event.relative.y*.005,-.32,1.23)
    if event is InputEventMouseButton and event.pressed:
        if event.button_index==MOUSE_BUTTON_WHEEL_UP: zoom = maxf(.28,zoom*.89)
        if event.button_index==MOUSE_BUTTON_WHEEL_DOWN: zoom = minf(3.2,zoom*1.12)
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode in KEYS or event.keycode==KEY_0:
            mode = KEYS.find(event.keycode)
            current = -1
            playhead = 0
            paused = false
            for sound in audio.values(): sound.stop()
        match event.keycode:
            KEY_SPACE: paused = not paused
            KEY_S: slow = not slow
            KEY_C: fixed_view = not fixed_view
            KEY_V: shake = not shake
            KEY_HOME:
                orbit = 0
                angle = 0
                zoom = 1
            KEY_ESCAPE: get_tree().quit()
            KEY_LEFT,KEY_RIGHT:
                paused = true
                playhead = fposmod(roundf(playhead)+(1 if event.keycode==KEY_RIGHT else -1),total if mode<0 else TIMES[mode])
        for sound in audio.values():
            sound.stream_paused = paused
            sound.pitch_scale = .5 if slow else 1.0

func pose_stamp(idx: int,f: float) -> float:
    # Slow only the release and its follow-through. The wrist clears the projectile first.
    var release: float = [21,17,29,55][idx]
    var raw = maxf(0,f-8)
    if idx>0 and raw>release:
        var travel: float = Field.CONTACTS[idx][0]-release-8
        var ticks = raw-release
        var freeze: float = [0,2,1,4][idx]
        return release+minf(ticks,travel)*(.27 if idx==3 else .52)+maxf(0,ticks-travel-freeze)
    return raw

func display_frame():
    var idx = mode
    var f: float = playhead
    if idx<0:
        idx=0
        while idx<3 and f>=TIMES[idx]:
            f -= TIMES[idx]
            idx+=1
    if idx!=current or f<previous:
        current = idx
        previous = -1
        anim.play(CLIPS[idx])
    if not paused and capture.is_empty():
        for event in EVENTS[idx]:
            if previous<event[0] and f>=event[0]: audio[event[1]].play()
    previous = f
    var duration = anim.get_animation(CLIPS[idx]).length
    anim.seek(minf(duration-.0001,pose_stamp(idx,f)/30.0),true)
    var kick = recoil(idx,f)
    field.redraw(idx,f)
    var focus = Vector3(0,1.0,0)
    var distance = 4.68
    var spin = -.53+.99*smoothstep(0,82,f)
    var pitch = .19
    if idx!=0:
        var release: float = [0,25,37,63][idx]
        var widen = smoothstep(release-17,release+7,f)
        focus.z = lerpf(.43,2.23,widen)
        distance = lerpf(4.67,6.62,widen)
        spin = lerpf(.90,1.26,widen)+.34*smoothstep(release,TIMES[idx],f)
        pitch += .146*smoothstep(release,TIMES[idx],f)
        if idx==3:
            distance += 2.28*smoothstep(73,97,f)
            focus.z += .28*smoothstep(73,97,f)
            focus.y += .22*smoothstep(78,96,f)
            pitch -= .127*smoothstep(75,98,f)
        if fixed_view:
            spin = 1.27
            pitch = .26
            distance = 8.65 if idx==3 else 7.15
            focus.z = 2.5 if idx==3 else 2.16
    elif fixed_view:
        spin = .37
    if shake:
        focus += Vector3(sin(f*2.4),cos(f*2.3),.58)*kick*.061
        distance -= .154*kick
    spin += orbit
    pitch = clampf(pitch+angle,.027,1.4)
    camera.position = focus+Vector3(sin(spin)*cos(pitch),sin(pitch),cos(spin)*cos(pitch))*distance*zoom
    camera.look_at(focus)
    label.text = NAMES[idx]+("     ×0.5" if slow else "")+("     ‖" if paused else "")
    line.color = [Field.CYAN,Field.ROSE,Field.VIOLET,Field.BLUE][idx]
    line.size.x = 1280*f/TIMES[idx]

func record():
    var frames = capture.split(",")
    if capture=="all":
        frames.clear()
        for i in total: frames.append(str(i))
    for item in frames:
        playhead = float(item)
        display_frame()
        await RenderingServer.frame_post_draw
        get_viewport().get_texture().get_image().save_jpg(folder.path_join("%04d.jpg"%int(item)),.96)
    get_tree().quit()
