extends Node3D

const UP = Vector3.UP
const MAX_HP = 6000
const LIMIT = 32.
const BOSS_LIMIT = 25.
const BODY = 3.35
const SEPARATION = 5.25
const SKILLS = [KEY_Q,KEY_E,KEY_R,KEY_T]
const COST = [12.,2.4,5.5,9.]
const DAMAGE = [19,100,70,360]
const DAZE = .13
const DASH_CD = .78
const SLAM = 0
const STOMP = 1
const CONTACT = [1.6,.9]
const RADIUS = [10.,6.85]
const STANCE = ["GroundSlam","Stomp"]
const FX = preload("res://skill.gd")
const SHOCK = preload("res://shock.gd")
const STAR = preload("res://Star.glb")
const CLIPS = ["Haste","Dart","Converge","Nova","Attack"]
const LENGTHS = [.39,.44,.61,1.14,.35]

var hero = preload("res://Runner.glb").instantiate()
var boss = preload("res://Barok.glb").instantiate()
var stage = preload("res://stage.gd").new()
var cam = stage.cam
var hud = preload("res://hud.gd").new()
var runner: AnimationPlayer
var monster: AnimationPlayer
var rig: Skeleton3D
var legs = {}
var gait = 0.
var shadow
var shade
var warning = MeshInstance3D.new()
var waves = []
var skills = []
var shots = []
var sounds = {}
var sparks = []
var spark_id = 0
var armor = []
var flash = StandardMaterial3D.new()
var flash_time = 0.
var flash_length = .1
var shake = 0.
var hit_power = 0.
var clock = 0.
var state = 0 # title, combat, victory, defeat, paused
var hp = MAX_HP
var life = 100
var cd = [0.,0.,0.,0.]
var taps = {}
var buffered = -1
var buffer_time = 0.
var dash = 0.
var dash_cd = 0.
var dash_dir = Vector3.ZERO
var dodge_anim = 0.
var buff = 0.
var hurt = 0.
var stun = 0.
var velocity = Vector3.ZERO
var recoil = Vector3.ZERO
var jump = 0.
var cast = -1
var cast_time = 0.
var cast_length = 0.
var arms = preload("res://gauntlets.gd").new()
var has_fired = false
var attack = -1
var next_attack = SLAM
var attack_time = 0.
var recover = 0.
var stride = 0.
var chasing = false
var second_person = true
var bearing = 0.
var zoom = 1.
var lightweight = false
var damage_numbers = []

func ground(p: Vector3) -> Vector3:
	return Vector3(p.x,0,p.z)

func aim() -> Vector3:
	return (boss.position-ground(hero.position)).normalized()

func aim_angle() -> float:
	var d = aim()
	return atan2(d.x,d.z)

func weak_point(from: Vector3) -> Vector3:
	var side = (ground(from)-boss.position).normalized()
	var height = 4.15
	if attack==SLAM:
		height -= 1.43*smoothstep(1.36,1.66,attack_time)*(1.-smoothstep(2.1,2.83,attack_time))
	return boss.position+side*(BODY-.15)+UP*height

func setup_anim(body: Node3D) -> AnimationPlayer:
	var player: AnimationPlayer = body.find_child("AnimationPlayer",true,false)
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	for clip in ["Idle","Walk","Run"]:
		if player.has_animation(clip):
			player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	player.play("Idle")
	player.advance(0)
	return player

func _ready():
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(stage)
	stage.boundary(LIMIT)
	add_child(hero)
	add_child(boss)
	runner = setup_anim(hero)
	monster = setup_anim(boss)
	rig = hero.find_child("Skeleton3D",true,false)
	for clip in ["Walk","Run","Jump"]:
		var anim = runner.get_animation(clip)
		legs[clip] = {}
		for i in anim.get_track_count():
			if anim.track_get_type(i)!=Animation.TYPE_ROTATION_3D: continue
			var bone = str(anim.track_get_path(i).get_subname(0))
			if bone.get_slice(".",0) in ["Thigh","Knee","Ankle"]:
				legs[clip][rig.find_bone(bone)] = i
	for part in boss.find_children("*","MeshInstance3D",true,false):
		# Keep boots in view. Mask the torso and use the eye-camera arm rig.
		if not str(part.name).begins_with("Leg_"):
			part.layers = 2
		if not str(part.name).begins_with("Wing"):
			armor.append(part)
	cam.add_child(arms)
	arms.bind_arms(boss.find_child("Skeleton3D",true,false))
	arms.hide()
	flash.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flash.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	flash.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	shadow = stage.contact(.78)
	shade = stage.contact(5.1)
	for i in 4:
		var obj = FX.new()
		obj.hide()
		obj.kind = i
		add_child(obj)
		skills.append(obj)
	for i in 2:
		var wave = SHOCK.new()
		wave.stamp = i==STOMP
		add_child(wave)
		waves.append(wave)
	warning.mesh = PlaneMesh.new()
	warning.mesh.size = Vector2.ONE*2.
	warning.material_override = ShaderMaterial.new()
	warning.material_override.shader = preload("res://warning.gdshader")
	warning.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(warning)
	warning.hide()
	for cue in ["s0","s1","s4","s5","s6","Fall","Foot","Quake","cut","pierce","split","punch1","punch2","punch3","wind","charge","launch","rupture"]:
		var audio = AudioStreamPlayer.new()
		audio.stream = load("res://"+cue+".wav")
		audio.max_polyphony = 3
		audio.process_mode = Node.PROCESS_MODE_PAUSABLE
		sounds[cue] = audio
		add_child(audio)
	for i in 8:
		var blade = STAR.instantiate()
		add_child(blade)
		blade.hide()
		shots.append({"obj":blade,"range":0.})
		make_sparks()
	hud.g = self
	add_child(hud)
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	boss.position = Vector3(3,0,-5)
	boss.rotation.y = -.35
	hero.position = Vector3(-4.83,0,2.1)
	hero.rotation.y = 1.57
	render(0.)

func sound(cue: String,pitch := 1.,volume := -7.):
	if DisplayServer.get_name()=="headless": return
	var audio = sounds[cue]
	audio.pitch_scale = pitch
	audio.volume_db = volume
	audio.play()

func make_sparks():
	var p = CPUParticles3D.new()
	p.emitting = false
	p.one_shot = true
	p.explosiveness = .96
	p.lifetime = .28
	p.amount = 25
	p.direction = UP
	p.spread = 135.
	p.initial_velocity_min = 2.
	p.initial_velocity_max = 10.
	p.gravity = UP*-12.
	p.mesh = BoxMesh.new()
	p.mesh.size = Vector3(.041,.063,.18)
	p.mesh.material = StandardMaterial3D.new()
	p.mesh.material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	p.mesh.material.vertex_color_use_as_albedo = true
	p.mesh.material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.color_ramp = Gradient.new()
	p.color_ramp.colors = PackedColorArray([Color.WHITE,Color("ffa12900")])
	p.process_mode = Node.PROCESS_MODE_PAUSABLE
	sparks.append(p)
	add_child(p)

func burst(at: Vector3,tint: Color):
	var p = sparks[spark_id]
	spark_id = (spark_id+1)%sparks.size()
	p.position = at
	p.color = tint
	p.restart()
	p.emitting = true

func begin():
	state = 1
	boss.position = Vector3(0,0,-10)
	boss.rotation.y = 0.
	hero.position = Vector3(0,0,11)
	hero.rotation.y = PI
	bearing = 0.
	camera(1.)

func _exit_tree():
	for audio in sounds.values(): audio.stop()

func _input(e):
	if state==1 and e is InputEventMouseButton and e.pressed:
		match e.button_index:
			MOUSE_BUTTON_LEFT: taps[KEY_J] = true
			MOUSE_BUTTON_WHEEL_UP: zoom = maxf(.8,zoom-.08)
			MOUSE_BUTTON_WHEEL_DOWN: zoom = minf(1.2,zoom+.08)
	if not e is InputEventKey or not e.pressed or e.echo: return
	match e.keycode:
		KEY_ENTER:
			if state==0: begin()
			elif state in [2,3]: get_tree().reload_current_scene()
		KEY_ESCAPE:
			if state in [1,4]:
				taps.clear()
				state = 5-state
				get_tree().paused = state==4
				hud.queue_redraw()
			else: get_tree().quit()
		KEY_F2:
			lightweight = not lightweight
			get_viewport().scaling_3d_scale = .72 if lightweight else 1.
			get_viewport().msaa_3d = Viewport.MSAA_DISABLED if lightweight else Viewport.MSAA_2X
			stage.sun.shadow_enabled = not lightweight
			hud.queue_redraw()
		KEY_TAB:
			if state==1:
				second_person = not second_person
				camera(1.)
		_:
			if state==1: taps[e.keycode] = true

func held(key):
	return int(Input.is_key_pressed(key) or taps.has(key))

func controls(dt: float):
	for key in SKILLS:
		var k = SKILLS.find(key)
		if taps.has(key) and cd[k]<.18:
			buffered = k
			buffer_time = .24
	var move = Vector3(held(KEY_D)-held(KEY_A),0,held(KEY_S)-held(KEY_W)).normalized()
	# Facing +Z from the boss reverses both screen axes.
	move = move.rotated(UP,bearing+(PI if second_person else 0.))
	if stun>0:
		move = Vector3.ZERO
	elif hero.position.y<=0 and taps.has(KEY_SPACE):
		jump = 9.4
		sound("s4",1.6)
	jump -= dt*25.
	hero.position.y = maxf(0.,hero.position.y+jump*dt)
	if hero.position.y<=0: jump = 0.
	if move!=Vector3.ZERO and dash_cd<=0 and (taps.has(KEY_SHIFT) or (held(KEY_SHIFT) and velocity.length()<.2)):
		dash = .21
		dash_dir = move
		dash_cd = DASH_CD
		dodge_anim = .32
		sound("s4")
		burst(hero.position+UP*.68,Color("73edff"))
	var speed = 4.1 if held(KEY_CTRL) else 8.
	if buff>0: speed *= 1.5
	velocity = velocity.move_toward(move*speed,dt*88.)
	var pos = ground(hero.position)
	pos += ((dash_dir*29. if dash>0 else velocity)+recoil)*dt
	recoil = recoil.move_toward(Vector3.ZERO,dt*72.)
	var offset = pos-boss.position
	if offset.length()<SEPARATION:
		pos = boss.position+offset.normalized()*SEPARATION
	hero.position = pos.limit_length(LIMIT)+UP*hero.position.y
	if stun<=0:
		actions(dt)
	var angle = aim_angle()
	if cast<0 and move!=Vector3.ZERO and dash<=0:
		angle = atan2(move.x,move.z)
	hero.rotation.y = lerp_angle(hero.rotation.y,angle,1-exp(-dt*26.))
	taps.clear()

func actions(dt: float):
	if cast>=0:
		cast_time += dt
		if cast==4 and not has_fired and cast_time>=cast_length*.32:
			launch_basic()
			has_fired = true
		if cast_time>=cast_length: cast = -1
	# Input queue and recovery cancel. A skill never discards another projectile.
	var can_chain = cast<0 or (cast==4 and has_fired) or (cast in [1,2,3] and skills[cast].released and cast_time>=cast_length-.14)
	if buffer_time>0 and cd[buffered]<=0 and can_chain:
		cast = buffered
		buffer_time = 0.
		cast_time = 0.
		cast_length = LENGTHS[cast]
		cd[cast] = COST[cast]
		if cast==0: buff = 6.
		skills[cast].start(self)
	elif cast<0 and dash<=0 and (held(KEY_J) or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)):
		cast = 4
		cast_time = 0.
		cast_length = .175 if buff>0 else .35
		has_fired = false
		runner.stop(true)

func launch_basic():
	for s in shots:
		if s.obj.visible: continue
		s.obj.position = hero.position+UP*1.08+aim()*.64
		s.obj.rotation = Vector3(.53,aim_angle()+.68,0.)
		s.range = 32.
		s.obj.show()
		sound("s0",1.16,-17.)
		break

func projectiles(dt: float):
	for skill in skills:
		skill.step(dt,self)
		if state!=1: return
	for s in shots:
		if not s.obj.visible: continue
		var point = weak_point(s.obj.position)
		var step = minf(s.range,47.*dt)
		s.obj.position = s.obj.position.move_toward(point,step)
		s.obj.rotation.z += dt*24.
		s.range -= step
		if s.obj.position.distance_to(point)<.04:
			s.obj.hide()
			deal_damage(0,point)
			if state!=1: return
		elif s.range<=0: s.obj.hide()

func deal_damage(kind: int,at: Vector3):
	var value = DAMAGE[kind]
	hp = maxi(0,hp-value)
	var power = [.15,.56,.69,1.][kind]
	if power>=hit_power:
		stage.grade.material.set_shader_parameter("energy",[Color("ffa646"),FX.ROSE,FX.VIOLET,FX.BLUE][kind])
	hit_power = maxf(hit_power,power)
	shake = maxf(shake,power*power*.21)
	flash_length = [.052,.101,.12,.18][kind]
	flash_time = flash_length
	for part in armor: part.material_overlay = flash
	if kind==0:
		sound("s1",1.41,-16.)
		burst(at,Color("ffda85"))
	damage_numbers.append({"value":value,"power":power,"age":0.,"at":at,"side":1 if damage_numbers.size()%2 else -1})
	if hp==0: finish(2)

func wind_up(kind: int):
	attack = kind
	attack_time = 0.
	chasing = false
	monster.play(STANCE[kind],.14)
	var local = Vector3(0,0,6.65) if kind==SLAM else Vector3(2.5,0,3.14)
	warning.position = boss.position+local.rotated(UP,boss.rotation.y)+UP*.042
	warning.scale = Vector3.ONE*RADIUS[kind]
	warning.material_override.set_shader_parameter("tint",Color("ff3928") if kind==SLAM else Color("ff920d"))
	warning.show()
	next_attack = STOMP if kind==SLAM else SLAM
	sound("s6",.83 if kind==SLAM else 1.42,-10.)

func strike():
	warning.hide()
	var center = ground(warning.position)
	waves[attack].trigger(center,boss.rotation.y,RADIUS[attack])
	sound("Quake",1. if attack==SLAM else 1.38,-3.)
	var distance = ground(hero.position).distance_to(center)
	shake = maxf(shake,(.31 if attack==SLAM else .19)*clampf(1.-distance/23.,0,1))
	if distance>RADIUS[attack] or dash>0 or hero.position.y>1.06: return
	life = maxi(0,life-(22 if attack==SLAM else 14))
	stun = DAZE
	hurt = .36
	velocity = Vector3.ZERO
	recoil = -aim()*14.
	dodge_anim = 0.
	shake = .39
	burst(hero.position+UP*.8,Color("ff6542"))
	sound("s1",.73,-4.)
	# Released missiles keep flying. Refund an interrupted wind-up.
	if cast in [1,2,3] and not skills[cast].released:
		skills[cast].active = false
		skills[cast].hide()
		cd[cast] = 0.
		if cast==3: sounds.charge.stop()
	cast = -1
	if life<=0: finish(3)

func enemy(dt: float):
	if attack>=0:
		var prev = attack_time
		attack_time += dt
		var contact = CONTACT[attack]
		if prev<contact-.44 and attack_time>=contact-.44:
			sound("Fall",1. if attack==SLAM else 1.41)
		if prev<contact-.00001 and attack_time>=contact-.00001: strike()
		monster.advance(dt)
		if attack_time>=monster.get_animation(STANCE[attack]).length:
			attack = -1
			recover = .38 if hp>MAX_HP*.4 else .18
			monster.play("Idle",.12)
		return
	var gap = ground(hero.position)-boss.position
	var desired = atan2(gap.x,gap.z)
	boss.rotation.y = rotate_toward(boss.rotation.y,desired,dt*3.8)
	var threshold = 13.2 if next_attack==SLAM else 8.25
	chasing = gap.length()>threshold
	if chasing:
		var speed = 5.65 if hp<MAX_HP*.4 else 4.55
		var step = minf(gap.length()-SEPARATION,speed*dt)
		var old = boss.position
		boss.position = (old+gap.normalized()*step).limit_length(BOSS_LIMIT)
		var moved = old.distance_to(boss.position)
		if monster.current_animation!="Walk": monster.play("Walk",.16)
		var prev = stride
		stride += moved
		monster.advance(moved*1.6/4.05)
		if floori(prev/2.025)!=floori(stride/2.025):
			sound("Foot",1.,-11.)
			shake = maxf(shake,.039*clampf(1.-gap.length()/26.,0,1))
	elif recover<=0 and absf(angle_difference(boss.rotation.y,desired))<.06:
		wind_up(next_attack)
	else:
		if monster.current_animation!="Idle": monster.play("Idle",.12)
		monster.advance(dt)

func finish(result: int):
	state = result
	warning.hide()
	for part in armor: part.material_overlay = null
	for skill in skills: skill.hide()
	for shot in shots: shot.obj.hide()
	for wave in waves: wave.hide()
	stage.grade.material.set_shader_parameter("impulse",0.)
	for audio in sounds.values(): audio.stop()
	sound("s5" if result==2 else "s6")
	cam.h_offset = 0
	cam.v_offset = 0
	if result==2:
		second_person = false
		camera(1.)
		boss.create_tween().tween_property(boss,"rotation:x",1.14,.84).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	else:
		hero.create_tween().tween_property(hero,"rotation:x",-1.45,.42)
	hud.queue_redraw()

func pose(dt: float):
	var speed = velocity.length()
	var moving = speed>.4
	var pace = "Run" if speed>4.2 else "Walk"
	var clip = pace if moving else "Idle"
	var rate = clampf(speed*.32,.8,2.35) if moving else 1.
	var airborne = hero.position.y>0
	if stun>0:
		clip = "Idle"
		rate = .22
	elif dodge_anim>0:
		clip = "Dodge"
		rate = 2.68
	elif cast>=0:
		clip = CLIPS[cast]
		rate = runner.get_animation(clip).length/cast_length
		if cast in [1,2,3]:
			var release: float = [0.,17.,29.,55.][cast]/30.
			var wind: float = FX.WINDUP[cast]
			rate = release/wind if cast_time<wind else (runner.get_animation(clip).length-release)/(cast_length-wind)
	elif airborne:
		clip = "Jump"
		rate = 1.6
	if runner.current_animation!=clip:
		runner.play(clip,.055 if cast>=0 or dodge_anim>0 else .105)
	runner.advance(dt*rate)
	# Keep a separate gait on the lower body while the arms are throwing.
	if (moving or airborne) and cast>=0 and dodge_anim<=0:
		if airborne: pace = "Jump"
		var action = runner.get_animation(pace)
		gait = fposmod(gait+dt*clampf(speed*.32,.8,2.35),action.length)
		var stamp = clampf((9.4-jump)/18.8,0.,1.)*action.length if airborne else gait
		for bone in legs[pace]:
			var q = action.rotation_track_interpolate(legs[pace][bone],stamp)
			rig.set_bone_pose_rotation(bone,q)
	hero.rotation.x = -.37*sin(PI*maxf(0,stun)/DAZE)
	boss.rotation.x = -.027*hit_power*sin(PI*maxf(0,flash_time)/flash_length)
	shadow.position = ground(hero.position)+UP*.018
	shadow.scale = Vector3.ONE*maxf(.42,1.-.25*hero.position.y)
	shade.position = boss.position+UP*.018

func camera(dt: float):
	if state==0:
		cam.position = Vector3(0,2.33,17.42)
		cam.fov = 52.
		cam.look_at(Vector3(-2.38,4.57,0))
		return
	var gap = ground(hero.position)-boss.position
	var dist = gap.length()
	bearing = lerp_angle(bearing,atan2(gap.x,gap.z),1.-exp(-dt*16.))
	var outward = Vector3.BACK.rotated(UP,bearing)
	var side = outward.cross(UP)
	var target: Vector3
	cam.set_cull_mask_value(2,not second_person)
	arms.visible = second_person
	if second_person:
		# Stabilized eye position. Follow the gaze, not the full slam pitch.
		var close = 1.-smoothstep(6.,18.,dist)
		var lift = 0.
		if attack>=0:
			var remaining = CONTACT[attack]-attack_time
			lift = .46*smoothstep(0.,.4,remaining)*(1.-smoothstep(.4,1.1,remaining))-.91*exp(-absf(remaining)*4.5)
		cam.position = boss.position+UP*(8.64+lift)+outward*(2.93-close*1.53)
		target = ground(hero.position)+UP*(.63+hero.position.y*.52)
		var lens = rad_to_deg(2.*atan(4.43/cam.position.distance_to(target)))
		cam.fov = clampf(lens*zoom,10.,72.)
	else:
		var back = minf(lerpf(10.1,7.42,smoothstep(6.,21.,dist))*zoom,41.35-ground(hero.position).length())
		var close = 1.-smoothstep(7.,25.,dist)
		cam.position = ground(hero.position)+outward*back-side*1.73+UP*(3.24+close*1.2+hero.position.y*.35)
		cam.fov = 55.+close*15.
		var pitch = atan2(cam.position.y,back)-atan(.706*tan(deg_to_rad(cam.fov*.5)))
		target = cam.position-outward*15.+side*1.11-UP*15.*tan(pitch)
	cam.look_at(target)
	var amplitude = shake*minf(1.,cam.fov/46.)
	cam.h_offset = sin(clock*91.)*amplitude*.68
	cam.v_offset = cos(clock*65.)*amplitude

func tick(dt: float):
	clock += dt
	if state==0:
		monster.advance(dt)
		pose(dt)
		return
	for k in 4: cd[k] = maxf(0.,cd[k]-dt)
	for number in damage_numbers: number.age += dt
	while not damage_numbers.is_empty() and damage_numbers.front().age>.64:
		damage_numbers.pop_front()
	hurt -= dt
	stun -= dt
	dash -= dt
	dash_cd -= dt
	dodge_anim -= dt
	buff -= dt
	recover -= dt
	buffer_time -= dt
	shake *= exp(-dt*10.)
	hit_power *= exp(-dt*9.)
	if flash_time>0:
		flash_time -= dt
		if flash_time<=0:
			for part in armor: part.material_overlay = null
	controls(dt)
	enemy(dt)
	if state==1: projectiles(dt)
	if state==1: pose(dt)
	if state==1: camera(dt)

func render(dt: float):
	if state==0:
		camera(dt)
		pose(0.)
	else:
		stage.grade.material.set_shader_parameter("impulse",hit_power*(1. if second_person else .28))
		if second_person: arms.sync(cam.fov)
		for wave in waves: wave.update_wave(dt)
		for skill in skills:
			if skill.active: skill.redraw(skill.kind,skill.frame)
		if warning.visible:
			warning.material_override.set_shader_parameter("progress",minf(1.,attack_time/CONTACT[attack]))
		if flash_time>0:
			flash.albedo_color = Color(1.,.56,.37,(.1+hit_power*.41)*flash_time/flash_length)
	hud.queue_redraw()

func _process(delta: float):
	if state!=0 and state!=1: return
	# Small simulation steps for stable collision and input, one VFX draw per frame.
	var dt = minf(delta,.10)
	var steps = maxi(1,ceili(dt*60.))
	for i in steps:
		tick(dt/steps)
		if state!=0 and state!=1: return
	render(dt)
