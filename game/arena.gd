extends Node3D

const UP=Vector3.UP
const VIOLET=Color("bf76ff")
const CYAN=Color("5cecff")
const SHEETS=[preload("res://fx0.png"),preload("res://fx1.png"),preload("res://fx2.png"),preload("res://fx3.png"),preload("res://fx4.png"),preload("res://fx5.png")]
const SOUNDS=[preload("res://s0.wav"),preload("res://s1.wav"),preload("res://s2.wav"),preload("res://s3.wav"),preload("res://s4.wav"),preload("res://s5.wav"),preload("res://s6.wav")]
var hero=preload("res://fox.glb").instantiate()
var boss=preload("res://brute.glb").instantiate()
var cam=Camera3D.new()
var hud=preload("res://hud.gd").new()
var state=0
var hp=1800
var life=100
var cd=[0.,0.,0.,0.]
var dash_cd=0.
var dash=0.
var dash_dir=Vector3.ZERO
var buff=0.
var hurt=0.
var velocity=Vector3.ZERO
var jump=0.
var clock=0.
var walk=0.
var stride=0.
var cast=0.
var fire=0.
var charge=0.
var portal
var shake=0.
var attack=0.
var facing=Vector3.BACK
var warn
var shots=[]
var pulses=[]
var shadow
var shade
var focus=Vector3.ZERO
var aura
var sparks=BoxMesh.new()
var flash=StandardMaterial3D.new()
var flash_time=0.
var mats={}
var ghost_materials={}
var occluded=false

func mesh(geo,col,pos):
	var m=MeshInstance3D.new()
	m.mesh=geo
	if not mats.has(col):
		var mat=StandardMaterial3D.new()
		mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.cull_mode=BaseMaterial3D.CULL_DISABLED
		mat.albedo_color=col
		if col.a<1:mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
		mats[col]=mat
	m.material_override=mats[col]
	add_child(m)
	m.position=pos
	return m

func disc(radius,col,angle=PI):
	var geo=ImmediateMesh.new()
	geo.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 48:
		geo.surface_add_vertex(Vector3.ZERO)
		for j in 2:geo.surface_add_vertex(Vector3.BACK.rotated(UP,angle*((i+j)/24.-1))*radius)
	geo.surface_end()
	return mesh(geo,col,UP*.035)

func halo(pos,r,col):
	var torus=TorusMesh.new()
	torus.outer_radius=r
	torus.inner_radius=r*.94
	torus.ring_segments=6
	return mesh(torus,col,pos)

const SURFACE = preload("res://surface.gdshader")
const FINISHES = {
	"basalt":[preload("res://basalt.png"),.29,.89],
	"shale":[preload("res://shale.png"),.18,.81],
	"skin":[preload("res://hide.png"),6.,.13],
	"hide":[preload("res://hide.png"),1.28,.56],
	"linen":[preload("res://linen.png"),2.5,.32],
	"leather":[preload("res://leather.png"),2.,.41],
	"alloy":[preload("res://alloy.png"),2.,.19],
	"quartz":[preload("res://basalt.png"),.5,.19],
	"hair":[preload("res://alloy.png"),2.,.11]
}
var finishes = {}

func dress(model):
	for part in model.get_children():
		if not part is MeshInstance3D:continue
		for j in part.mesh.get_surface_count():
			var original=part.mesh.surface_get_material(j)
			if original is ShaderMaterial:continue
			var tag=original.resource_name
			var kind=tag.get_slice("_",0)
			if kind=="glow":
				original.emission_energy_multiplier=.85
				original.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
				original.albedo_color=Color("ff410b") if tag.ends_with("ff4d0c") else Color("ffaf45")
				original.emission=Color("e62003")
			if not FINISHES.has(kind):continue
			if not finishes.has(tag):
				var shader=ShaderMaterial.new()
				shader.shader=SURFACE
				shader.set_shader_parameter("base",original.albedo_color)
				shader.set_shader_parameter("relief",FINISHES[kind][0])
				shader.set_shader_parameter("frequency",FINISHES[kind][1])
				shader.set_shader_parameter("strength",FINISHES[kind][2])
				shader.set_shader_parameter("metal",.78 if kind=="alloy" else 0.)
				shader.set_shader_parameter("floor_map",kind=="shale")
				shader.set_shader_parameter("crystal",kind=="quartz")
				finishes[tag]=shader
			part.set_surface_override_material(j,finishes[tag])

func pool(pos,color,energy,radius):
	var source=OmniLight3D.new()
	add_child(source)
	source.position=pos
	source.light_color=Color(color)
	source.light_energy=energy*.34
	source.omni_range=radius
	return source

func contact(radius):
	var quad=PlaneMesh.new()
	quad.size=Vector2.ONE*radius*2
	var body=mesh(quad,Color("000000b0"),UP*.009)
	var material=body.material_override.duplicate()
	var grad=GradientTexture2D.new()
	grad.gradient=Gradient.new()
	grad.gradient.colors=PackedColorArray([Color.WHITE,Color.TRANSPARENT])
	grad.fill=GradientTexture2D.FILL_RADIAL
	grad.fill_from=Vector2(.5,.5)
	grad.fill_to=Vector2(.5,1.)
	material.albedo_texture=grad
	body.material_override=material
	body.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return body

var spell_light
var afterglow=0.

func illuminate(dt):
	if state!=1:return
	if charge>0:
		spell_light.position=portal.position
		spell_light.light_color=VIOLET
		spell_light.light_energy=1.3+1.1*(1.-charge/.72)
	elif afterglow>0:
		afterglow-=dt
		spell_light.light_energy=move_toward(spell_light.light_energy,0.,dt*21.)
	elif not shots.is_empty():
		var shot=shots.back()
		spell_light.position=shot.node.position
		spell_light.light_color=CYAN if shot.kind==3 else VIOLET
		spell_light.light_energy=.45+shot.kind*.48
	else:
		spell_light.light_energy=0.

func haze(center, tint, width):
	var fog=Sprite3D.new()
	var grad=GradientTexture2D.new()
	grad.gradient=Gradient.new()
	grad.gradient.colors=PackedColorArray([Color.WHITE,Color(1,1,1,.21),Color(1,1,1,0)])
	grad.gradient.offsets=PackedFloat32Array([0.,.46,1.])
	grad.fill=GradientTexture2D.FILL_RADIAL
	grad.fill_from=Vector2(.5,.5)
	grad.fill_to=Vector2(.5,1.)
	fog.texture=grad
	fog.pixel_size=width/64.
	fog.billboard=BaseMaterial3D.BILLBOARD_ENABLED
	fog.position=center
	fog.modulate=Color(tint)
	add_child(fog)

func _ready():
	process_mode=Node.PROCESS_MODE_ALWAYS
	var cave=preload("res://cave.glb").instantiate()
	add_child(cave)
	dress(cave)
	dress(hero)
	dress(boss)
	if "llvmpipe" in RenderingServer.get_video_adapter_name():
		get_viewport().msaa_3d=Viewport.MSAA_DISABLED
	add_child(hero)
	add_child(boss)
	for part in boss.get_children():
		if not part is MeshInstance3D:continue
		ghost_materials[part]=[]
		for j in part.mesh.get_surface_count():
			var ghost=part.mesh.surface_get_material(j).duplicate()
			ghost.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
			ghost.albedo_color.a=.23
			ghost_materials[part].append(ghost)
	hero.position=Vector3(-1.26,.0,5.05)
	boss.position=Vector3(1.44,0,-.85)
	hero.rotation.y=.41
	boss.rotation.y=-.42
	shadow=contact(.74)
	shade=contact(2.23)
	warn=disc(4.45,Color("fb361e60"),1.13)
	warn.hide()
	aura=halo(UP,.82,CYAN)
	aura.hide()
	flash.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	flash.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	flash.albedo_color=Color(1,.72,.91,.6)
	var env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("122134")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("8298ad")
	env.ambient_light_energy=.39
	env.fog_enabled=true
	env.fog_density=.035
	env.fog_sky_affect=.18
	env.fog_light_color=Color("536e80")
	env.fog_light_energy=.51
	env.tonemap_mode=Environment.TONE_MAPPER_ACES
	cam.environment=env
	add_child(cam)
	cam.fov=45
	var sun=DirectionalLight3D.new()
	add_child(sun)
	sun.rotation=Vector3(-1.04,-.75,0)
	sun.light_color=Color("ffe0c2")
	sun.light_energy=1.38
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=37
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.shadow_normal_bias=.85
	sun.shadow_bias=.035
	sun.shadow_blur=1.8
	var rim=DirectionalLight3D.new()
	add_child(rim)
	rim.rotation=Vector3(-.38,2.52,0)
	rim.light_color=Color("7cbfff")
	rim.light_energy=1.32
	pool(Vector3(-4,3,-4),"74d7ff",5.,10.)
	pool(Vector3(4,2,-3),"ff7126",6.,8.)
	for k in 6:
		var p=Vector3(0,1.8,-11.8).rotated(UP,k*PI/3)
		pool(p,"5ccbec" if k%2==0 else "ff8534",7.,6.)
		haze(p+UP*.62,"90c5ed45" if k%2==0 else "ff994f30",9.5)
	haze(Vector3(-3.25,4,-8.5),"a3daff58",12.)
	haze(Vector3(5,1.68,-8.5),"ff97442c",8.)
	spell_light=pool(Vector3.ZERO,"bf76ff",0.,5.4)
	var dust=CPUParticles3D.new()
	dust.mesh=BoxMesh.new()
	dust.mesh.material=StandardMaterial3D.new()
	dust.mesh.material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	dust.mesh.material.albedo_color=Color("ffc18a")
	dust.amount=155
	dust.lifetime=6
	dust.preprocess=5
	dust.emission_shape=CPUParticles3D.EMISSION_SHAPE_BOX
	dust.emission_box_extents=Vector3(13,1,13)
	dust.gravity=UP*.33
	dust.scale_amount_min=.006
	dust.scale_amount_max=.022
	add_child(dust)
	var grade=ColorRect.new()
	grade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	grade.material=ShaderMaterial.new()
	grade.material.shader=preload("res://edge.gdshader")
	grade.mouse_filter=Control.MOUSE_FILTER_IGNORE
	add_child(grade)
	hud.g=self
	add_child(hud)
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	camera(1.)

func sound(i,pitch=1.):
	if DisplayServer.get_name()=="headless":return
	var player=AudioStreamPlayer.new()
	add_child(player)
	player.stream=SOUNDS[i]
	player.pitch_scale=pitch
	player.volume_db=-9
	player.finished.connect(player.queue_free)
	player.play()

func sprite(kind,pos,size,duration,loop=false):
	var fx=Sprite3D.new()
	fx.texture=SHEETS[kind]
	fx.hframes=[11,8,7,10,8,7][kind]
	fx.pixel_size=size/fx.texture.get_width()*fx.hframes
	fx.billboard=BaseMaterial3D.BILLBOARD_ENABLED
	fx.no_depth_test=true
	fx.render_priority=3
	add_child(fx)
	fx.position=pos
	var t=fx.create_tween()
	if loop:t.set_loops()
	t.tween_method(func(v):fx.frame=int(v),0.,fx.hframes-.001,duration)
	if not loop:t.tween_callback(fx.queue_free)
	return fx

func burst(pos,col,count,r):
	for i in count:
		var v=Vector3(randf_range(-1,1),randf_range(-.45,1),randf_range(-1,1)).normalized()
		var s=mesh(sparks,col,pos)
		s.look_at(pos+v)
		s.scale=Vector3(.047,.047,.34)*r
		var t=s.create_tween().set_parallel()
		t.tween_property(s,"position",pos+v*randf_range(.6,2.)*r,.32).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		t.tween_property(s,"scale",Vector3.ONE*.001,.34)
		t.chain().tween_callback(s.queue_free)

func impact(pos,kind):
	afterglow=.24
	spell_light.position=pos
	spell_light.light_color=CYAN if kind==3 else VIOLET
	spell_light.light_energy=1.2+1.24*kind
	var r=[1.,1.,1.36,1.84][kind]
	sprite([0,0,2,5][kind],pos,3.15*r,.42 if kind<3 else .6)
	var col=CYAN if kind==3 else VIOLET
	burst(pos,col,10+kind*6,r)
	var wave=halo(Vector3(pos.x,.09,pos.z),.64,col)
	var t=wave.create_tween()
	t.tween_property(wave,"scale",Vector3(r*2,.06,r*2),.23)
	t.tween_callback(wave.queue_free)
	shake=max(shake,r*.062)
	sound(3 if kind>=2 else 1,1.35 if kind==0 else 1.)
	if pos.distance_to(boss.position+UP*1.7) > [1.57,1.8,3.85,4.6][kind]:return
	var dmg=[19,100,70,360][kind]
	hp-=dmg
	flash_time=.095
	for child in boss.get_children():
		if child is MeshInstance3D:child.material_overlay=flash
	var popup=Label.new()
	hud.add_child(popup)
	popup.text=str(dmg)
	popup.add_theme_font_size_override("font_size",26+kind*5)
	popup.add_theme_constant_override("outline_size",6)
	popup.modulate=Color("fff7db") if kind<2 else Color("ffc665")
	popup.position=cam.unproject_position(boss.position+UP*3)+Vector2(randf_range(-60,60),0)
	var anim=popup.create_tween().set_parallel()
	anim.tween_property(popup,"position:y",popup.position.y-83,.59)
	anim.tween_property(popup,"modulate:a",0.,.32).set_delay(.27)
	anim.chain().tween_callback(popup.queue_free)
	if hp<=0:finish(2)

func finish(result):
	state=result
	spell_light.light_energy=0.
	for child in boss.get_children():
		if child is MeshInstance3D:child.material_overlay=null
	warn.hide()
	aura.hide()
	if is_instance_valid(portal):portal.queue_free()
	for s in shots:s.node.queue_free()
	var loser=boss if result==2 else hero
	var t=loser.create_tween()
	t.tween_property(loser,"rotation:x",-PI*.5,.49).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	sound(5 if result==2 else 6)
	hud.queue_redraw()

func aim():
	return (boss.position-hero.position*Vector3(1,0,1)).normalized()

func launch(kind):
	cast=.23
	sound(0,1.4-kind*.23)
	var dir=aim()
	var start=hero.position+UP*1.21+dir*.67
	var target=boss.position+UP*1.7
	var object=Node3D.new()
	add_child(object)
	object.position=start
	if kind==2:
		for side in [-1,1]:
			var arc=sprite(1,start,3.4,.35,true)
			arc.reparent(object)
			arc.flip_v=side<0
			arc.flip_h=dir.x>0
	else:
		var radius=[.24,.59,0.,1.29][kind]
		for i in 4:
			var blade=CylinderMesh.new()
			blade.radial_segments=4
			blade.top_radius=0
			blade.bottom_radius=radius*.32
			blade.height=radius
			var part=mesh(blade,CYAN if kind==3 else VIOLET,start)
			part.material_override=finishes["alloy_8a949e"] if i%2 else finishes["alloy_ae3024"]
			part.scale=Vector3(1.0,1.0,.35)
			part.reparent(object)
			part.rotation=Vector3(PI/2,PI*i/2,0)
			part.position=Vector3.BACK.rotated(UP,PI*i/2)*radius*.5
		var hub=halo(start,radius*.29,CYAN if kind==3 else VIOLET)
		hub.reparent(object)
		if kind==3:
			var fx=sprite(4,start,4.,.36,true)
			fx.flip_h=dir.x>0
			fx.reparent(object)
	shots.append({"node":object,"kind":kind,"origin":start,"target":target,"dir":start.direction_to(target),"time":0.})

func projectiles(dt):
	for s in shots.duplicate():
		var obj=s.node
		var k=s.kind
		s.time+=dt
		var done=false
		if k==2:
			var a=minf(1,s.time/.42)
			obj.position=s.origin.lerp(s.target,a)
			var side=s.dir.cross(UP).normalized()
			for j in 2:
				obj.get_child(j).position=(side*1.54+UP*.68)*(2*j-1)*sin(PI*a)
			done=a>=1
		else:
			var speed=[29.,24.,0.,20.][k]
			var dist=minf(18,s.time*speed)
			obj.position=s.origin+s.dir*dist
			obj.rotation.y+=dt*23
			done=obj.position.distance_to(boss.position+UP*1.7)<1.18 or dist>=18 or Vector2(obj.position.x,obj.position.z).length()>=12.2
		if done:
			shots.erase(s)
			obj.queue_free()
			if k==2:
				for j in 3:pulses.append({"pos":s.target+Vector3((j-1)*.51,0,0),"delay":j*.23})
			elif k==3 or obj.position.distance_to(boss.position+UP*1.7)<1.4:
				impact(obj.position,k)
				if state!=1:return
	for event in pulses.duplicate():
		event.delay-=dt
		if event.delay<=0:
			pulses.erase(event)
			impact(event.pos,2)
			if state!=1:return

var taps={}
func _input(e):
	if e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT:
		taps[KEY_J]=true
	if not e is InputEventKey or not e.pressed or e.echo:return
	var key=e.keycode
	if key==KEY_ENTER:
		if state==0:
			state=1
			hero.position=Vector3(-2,0,3.5)
			boss.position=Vector3(1,0,-3)
			camera(1.)
		elif state in [2,3]:get_tree().reload_current_scene()
	elif key==KEY_ESCAPE:
		if state in [1,4]:
			state=5-state
			get_tree().paused=state==4
			hud.queue_redraw()
		else:get_tree().quit()
	elif state==1:taps[key]=true

func held(key):
	return int(Input.is_key_pressed(key) or taps.has(key))

func controls(dt):
	var move=Vector3(held(KEY_D)-held(KEY_A),0,held(KEY_S)-held(KEY_W)).normalized()
	if taps.has(KEY_SPACE) and hero.position.y<=0:
		jump=9.
		sound(4,1.6)
	jump-=dt*24
	hero.position.y=max(0.,hero.position.y+jump*dt)
	if hero.position.y<=0:jump=0.
	if move!=Vector3.ZERO and dash_cd<=0 and (taps.has(KEY_SHIFT) or (held(KEY_SHIFT) and velocity.length()<.2)):
		dash=.18
		dash_dir=move
		dash_cd=.85
		sound(4)
		burst(hero.position+UP,CYAN,12,.8)
	velocity=velocity.move_toward(move*(9.6 if buff>0 else 6.4),dt*58)
	var pos=hero.position*Vector3(1,0,1)
	pos+=(dash_dir*23. if dash>0 else velocity)*dt
	if dash<=0 and pos.distance_to(boss.position)<1.61:
		pos=boss.position+(pos-boss.position).normalized()*1.61
	hero.position=pos.limit_length(11.75)+UP*hero.position.y
	hero.rotation.y=lerp_angle(hero.rotation.y,atan2(aim().x,aim().z),1-exp(-23*dt))
	walk+=dt*velocity.length()*2.16
	for k in 4:
		if cd[k]>0 or not taps.has([KEY_Q,KEY_E,KEY_R,KEY_T][k]):continue
		cd[k]=[12.,2.4,5.5,9.][k]
		match k:
			0:
				buff=6.
				burst(hero.position+UP,CYAN,22,1.)
				sound(2)
			1,2:launch(k)
			3:
				charge=.72
				sound(2,.78)
				portal=sprite(3,hero.position+UP,3.5,.72,true)
				portal.modulate.a=.79
	if charge>0:
		portal.position=hero.position+UP*1.27+aim()*1.1
		portal.flip_h=aim().x>0
		charge-=dt
		if charge<=0:
			portal.queue_free()
			launch(3)
	elif fire<=0 and (held(KEY_J) or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)):
		fire=.175 if buff>0 else .35
		launch(0)
	aura.visible=buff>0
	aura.position=hero.position+UP*(.14+.08*sin(clock*9))
	taps.clear()

func enemy(dt):
	var gap=hero.position*Vector3(1,0,1)-boss.position
	if attack<=0:
		facing=gap.normalized()
		boss.rotation.y=atan2(facing.x,facing.z)
		if gap.length()>3.47:
			boss.position=(boss.position+facing*dt*(3.7 if hp<800 else 3.1)).limit_length(10.55)
			stride+=dt*8
		else:
			attack=1.62
			warn.show()
			warn.position=boss.position+UP*.058
			warn.rotation.y=boss.rotation.y
			sound(6)
	else:
		var prev=attack
		attack-=dt
		if prev>.82 and attack<=.82:
			warn.hide()
			sound(4,.7)
			var end=boss.position+facing*2.8
			burst(end+UP*.37,Color.ORANGE,16,.93)
			if gap.length()<=4.45 and gap.normalized().dot(facing)>=cos(1.13) and dash<=0 and hero.position.y<1.16:
				life-=20
				hurt=.36
				shake=.35
				sound(1,.64)
				hero.position=(hero.position+facing*.85).limit_length(11.75)
				if life<=0:finish(3)

func pose():
	var step=sin(walk)*minf(1.,velocity.length()/6.)
	var swing=sin(clampf((1.07-attack)/.45,0.,1.)*PI)
	var wind=clampf((1.62-attack)/.54,0.,1.)*clampf((attack-.83)/.23,0.,1.)
	if attack<=0:wind=0.
	for i in 2:
		var signum=2*i-1
		var suffix=["L","R"][i]
		hero.get_node("Leg"+suffix).rotation.x=signum*(.79*step if hero.position.y<=0 else .62)
		hero.get_node("Arm"+suffix).rotation.x=-signum*.54*step-minf(1.,cast*6)*1.4-(.97 if charge>0 else 0.)
		hero.get_node("Silk"+suffix).rotation=Vector3(sin(clock*6+i)*.18,.32*sin(clock*4+i),0)
		boss.get_node("Wing"+suffix).rotation.y=signum*(.24*sin(clock*2.9)+.32*wind)
		boss.get_node("Leg"+suffix).rotation.x=signum*.46*sin(stride) if attack<=0 else 0.
		boss.get_node("Arm"+suffix).rotation.x=signum*.21*sin(stride) if attack<=0 else -.35*wind
	hero.get_node("Body").position.y=.035*sin(clock*4)+abs(step)*.064
	hero.rotation.x=.64 if dash>0 else .022*velocity.length()
	var behind=boss.position.z>hero.position.z and abs(boss.position.x-hero.position.x)<2.6 and boss.position.z-hero.position.z<5.1
	if occluded!=behind:
		occluded=behind
		for part in ghost_materials:
			for j in ghost_materials[part].size():
				part.set_surface_override_material(j,ghost_materials[part][j] if behind else finishes.get(part.mesh.surface_get_material(j).resource_name))
	boss.get_node("Body").position.y=.073*sin(clock*3)
	boss.get_node("ArmR").rotation.y=wind*1.28-swing*1.65
	boss.get_node("ArmR").rotation.x-=.7*swing
	boss.rotation.x=.23*swing
	shadow.scale=Vector3.ONE*(1.-.33*hero.position.y)
	shadow.position=hero.position*Vector3(1,0,1)+UP*.044
	shade.position=boss.position+UP*.045

func camera(dt):
	var target=(hero.position*Vector3(1,0,1)+boss.position)*.5+UP*1.38
	var gap=hero.position-boss.position
	var distance=maxf(12.3,maxf(abs(gap.x)*.91+5.,abs(gap.z)*1.06+8.))
	var offset=Vector3(0,.65,.76)*distance
	if state==0:
		target=Vector3(0,1.84,0)
		offset=Vector3(0,.24,8.97)
	focus=focus.lerp(target,minf(1.,dt*10))
	cam.position=cam.position.lerp(focus+offset,minf(1.,dt*11))
	cam.look_at(focus)
	cam.h_offset=randf_range(-shake,shake)
	cam.v_offset=randf_range(-shake,shake)
	shake=move_toward(shake,0.,dt*1.6)

func _physics_process(dt):
	if state in [2,3,4]:return
	clock+=dt
	if state==1:
		for k in 4:cd[k]=maxf(0,cd[k]-dt)
		hurt-=dt
		dash-=dt
		dash_cd-=dt
		buff-=dt
		cast-=dt
		fire-=dt
		flash_time-=dt
		if flash_time<=0 and boss.get_node("Body").material_overlay:
			for child in boss.get_children():
				if child is MeshInstance3D:child.material_overlay=null
		controls(dt)
		enemy(dt)
		if state==1:projectiles(dt)
	illuminate(dt)
	pose()
	camera(dt)
	hud.queue_redraw()
