extends Node3D
## Cavern, contact shadows, rim lights and the outer movement marker.
const UP = Vector3.UP
var mats = {}
var grade = ColorRect.new()
var sun = DirectionalLight3D.new()
var cam = Camera3D.new()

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

const SURFACE = preload("res://surface.gdshader")
const FINISHES = {
	"basalt":[preload("res://basalt.png"),.29,.89],
	"shale":[preload("res://shale.png"),.54,.81],
	"quartz":[preload("res://basalt.png"),.5,.19]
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
			if not FINISHES.has(kind):continue
			if not finishes.has(tag):
				var shader=ShaderMaterial.new()
				shader.shader=SURFACE
				shader.set_shader_parameter("base",original.albedo_color)
				shader.set_shader_parameter("relief",FINISHES[kind][0])
				shader.set_shader_parameter("frequency",FINISHES[kind][1])
				shader.set_shader_parameter("strength",FINISHES[kind][2])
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
	var cave=preload("res://cave.glb").instantiate()
	add_child(cave)
	cave.scale=Vector3(3.93,3.35,3.93)
	dress(cave)
	# Close the original fixed-camera cutaway with the opposite wall.
	for label in ["Cavern7","Cavern15","Cavern23","Cavern31"]:
		var wall=cave.get_node(label).duplicate()
		cave.add_child(wall)
		wall.rotation.y=PI
		wall.scale=Vector3(1.065,1.03,1.065)
		wall.position.y=-.05
	if "llvmpipe" in RenderingServer.get_video_adapter_name():
		get_viewport().msaa_3d=Viewport.MSAA_DISABLED
	var env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("122134")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("8298ad")
	env.ambient_light_energy=.70
	env.fog_enabled=true
	env.fog_density=.013
	env.fog_sky_affect=.18
	env.fog_light_color=Color("344966")
	env.fog_light_energy=.51
	env.tonemap_mode=Environment.TONE_MAPPER_ACES
	cam.environment=env
	add_child(cam)
	cam.fov=45
	add_child(sun)
	sun.rotation=Vector3(-1.04,-.75,0)
	sun.light_color=Color("ffe0c2")
	sun.light_energy=1.62
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=64
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.shadow_normal_bias=.85
	sun.shadow_bias=.035
	sun.shadow_blur=1.8
	var rim=DirectionalLight3D.new()
	add_child(rim)
	rim.rotation=Vector3(-.38,2.52,0)
	rim.light_color=Color("60d6ff")
	rim.light_energy=1.67

	var ember = DirectionalLight3D.new()
	add_child(ember)
	ember.rotation=Vector3(-.32,-2.13,0)
	ember.light_color=Color("ff8f4d")
	ember.light_energy=.83
	for k in 14:
		var p=Vector3(0,4,-43).rotated(UP,k*TAU/14)
		pool(p,"40dfff" if k%3 else "ff7434",16.,19.)
		haze(p+UP*1.1,"68bfee48" if k%3 else "ff843933",19.)
	var dust=CPUParticles3D.new()
	dust.mesh=BoxMesh.new()
	dust.mesh.material=StandardMaterial3D.new()
	dust.mesh.material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	dust.mesh.material.albedo_color=Color("ffc18a")
	dust.amount=460
	dust.lifetime=6
	dust.preprocess=5
	dust.emission_shape=CPUParticles3D.EMISSION_SHAPE_BOX
	dust.emission_box_extents=Vector3(32,2,32)
	dust.gravity=UP*.33
	dust.scale_amount_min=.006
	dust.scale_amount_max=.022
	add_child(dust)
	grade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	grade.material=ShaderMaterial.new()
	grade.material.shader=preload("res://edge.gdshader")
	grade.mouse_filter=Control.MOUSE_FILTER_IGNORE
	add_child(grade)

func boundary(radius: float):
	var geo=ImmediateMesh.new()
	geo.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 144:
		var a=Vector3.BACK.rotated(UP,k*TAU/144)
		var b=a.rotated(UP,.040)
		for p in [a*radius,b*radius,b*(radius-.072),b*(radius-.072),a*(radius-.072),a*radius]:
			geo.surface_add_vertex(p)
		if k%3==0:
			for p in [a*radius,b*radius,(a+b)*.5*(radius-.43)]:
				geo.surface_add_vertex(p)
	geo.surface_end()
	var ring=mesh(geo,Color("53f3ecbe"),UP*.028)
	ring.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
