extends Node3D
## Deterministic 3D geometry. All coordinates are relative to the caster.
## Ribbons are swept tubes. Particle diamonds use one instanced draw per material.
const CYAN = Color("09cfe7")
const ICE = Color("baffff")
const VIOLET = Color("8235ff")
const ROSE = Color("ec32b6")
const BLUE = Color("326aff")
const SUN = Color("ffad54")
const WHITE = Color("fff6fe")
var target = Vector3.ZERO
const MAX_PARTICLES = 800
const CONTACTS = [[], [42], [56,68,80], [87]]

# Share each four-vertex section across adjacent segments. The same indices
# are reused for every open tube that starts at the same vertex offset.
var tubes = ArrayMesh.new()
var vertices = PackedVector3Array()
var colors = PackedColorArray()
var indices = PackedInt32Array()
var sections: Array[PackedInt32Array] = []
var path_material = StandardMaterial3D.new()
var batches: Array[MultiMesh] = []
var counts = [0,0]
var orbs: Array[MeshInstance3D] = []
var orb_count = 0
var lamps: Array[OmniLight3D] = []
var lamp_count = 0
var star: Node3D


func _ready():
    path_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    path_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    path_material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
    path_material.vertex_color_use_as_albedo = true
    path_material.cull_mode = BaseMaterial3D.CULL_DISABLED
    var paths = MeshInstance3D.new()
    paths.mesh = tubes
    paths.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(paths)
    var diamond = ImmediateMesh.new()
    diamond.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in 4:
        var a = Vector3.RIGHT.rotated(Vector3.UP,i*PI/2)
        var b = Vector3.RIGHT.rotated(Vector3.UP,(i+1)*PI/2)
        for v in [Vector3.UP,a,b,Vector3.DOWN,b,a]:
            diamond.surface_add_vertex(v)
    diamond.surface_end()
    for kind in 2:
        var mesh = MultiMesh.new()
        mesh.transform_format = MultiMesh.TRANSFORM_3D
        mesh.use_colors = true
        mesh.mesh = diamond
        mesh.instance_count = MAX_PARTICLES
        mesh.visible_instance_count = 0
        mesh.custom_aabb = AABB(Vector3(-16,-12,-12),Vector3(32,28,66))
        batches.append(mesh)
        var cloud = MultiMeshInstance3D.new()
        cloud.multimesh = mesh
        var material = path_material.duplicate()
        if kind==1:
            material.blend_mode = BaseMaterial3D.BLEND_MODE_MIX
        cloud.material_override = material
        cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        add_child(cloud)
    var shell = SphereMesh.new()
    shell.radial_segments = 32
    shell.rings = 16
    shell.radius = 1
    shell.height = 2
    var shader = preload("res://energy.gdshader")
    for i in 22:
        var orb = MeshInstance3D.new()
        orb.mesh = shell
        orb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        var material = ShaderMaterial.new()
        material.shader = shader
        orb.material_override = material
        orbs.append(orb)
        add_child(orb)
    for i in 3:
        var light = OmniLight3D.new()
        lamps.append(light)
        add_child(light)
    star = preload("res://Star.glb").instantiate()
    add_child(star)

func shine(p: Vector3, tint: Color, power: float, reach: float):
    var light = lamps[lamp_count]
    lamp_count += 1
    light.visible = true
    light.position = p
    light.light_color = tint
    light.light_energy = maxf(power,0)
    light.omni_range = reach

func orb(p: Vector3,r: float,c: Color,opacity: float,rim := 0.0,phase := 0.0):
    if r<.001 or opacity<.002: return
    var obj = orbs[orb_count]
    orb_count += 1
    obj.visible = true
    obj.position = p
    obj.scale = Vector3.ONE*r
    obj.material_override.set_shader_parameter("light",Color(c,clampf(opacity,0,1)))
    obj.material_override.set_shader_parameter("rim",rim)
    obj.material_override.set_shader_parameter("phase",phase)

func shard(p: Vector3,direction: Vector3,width: float,length: float,tint: Color,alpha := 1.0,kind := 0):
    if alpha<=0 or width<.0001 or length<.0001: return
    var axis = direction.normalized()
    if axis.is_zero_approx(): axis = Vector3.UP
    var x = axis.cross(Vector3.RIGHT if absf(axis.x)<.8 else Vector3.UP).normalized()
    var z = x.cross(axis)
    var transform_3d = Transform3D(Basis(x*width,axis*length,z*width),p)
    var id: int = counts[kind]
    counts[kind] += 1
    batches[kind].set_instance_transform(id,transform_3d)
    batches[kind].set_instance_color(id,Color(tint,clampf(alpha,0,1)))

func tube(points: PackedVector3Array,radius: float,tint: Color,alpha := 1.0,taper := true):
    if alpha<.005 or radius<.0001 or points.size()<2: return
    var last = points.size()-1
    var edge = Vector3.UP
    var first = true
    var tint_a = Color(tint,alpha*.79)
    for i in points.size():
        var tangent = (points[mini(i+1,last)]-points[maxi(0,i-1)]).normalized()
        if tangent.is_zero_approx(): continue
        if absf(tangent.dot(edge))>.98:
            edge = Vector3.RIGHT if absf(tangent.x)<.8 else Vector3.UP
        var side = tangent.cross(edge).normalized()
        edge = side.cross(tangent)
        var u = float(i)/last
        var w = radius*(pow(maxf(0,sin(PI*u)),.76) if taper else 1.0)
        var k = vertices.size()
        var center = points[i]
        vertices.append(center+edge*w)
        vertices.append(center+side*w)
        vertices.append(center-edge*w)
        vertices.append(center-side*w)
        for j in 4: colors.append(tint_a)
        if not first:
            var section = (k>>2)-1
            while sections.size()<=section:
                var a = sections.size()*4
                sections.append(PackedInt32Array([
                    a,a+1,a+4, a+4,a+1,a+5, a+1,a+2,a+5, a+5,a+2,a+6,
                    a+2,a+3,a+6, a+6,a+3,a+7, a+3,a,a+7, a+7,a,a+4]))
            indices.append_array(sections[section])
        first = false

func arc(p: Vector3,axis: Vector3,r: float,start: float,span: float,width: float,tint: Color,alpha := 1.0):
    if r<.001 or alpha<.01: return
    var n = axis.normalized()
    var x = n.cross(Vector3.RIGHT if absf(n.x)<.83 else Vector3.UP).normalized()
    var y = n.cross(x)
    var path = PackedVector3Array()
    var count = maxi(10,ceili(absf(span)*9))
    for i in count+1:
        var a = start+span*i/count
        path.append(p+r*(x*cos(a)+y*sin(a)))
    tube(path,width,tint,alpha,absf(span)<TAU-.01)

func radial(a: float) -> Vector3:
    return Vector3(cos(a),0,sin(a))

func random_unit(index: int) -> Vector3:
    var h = 2*fposmod(index*.61803399+.015,1)-1
    return radial(index*2.1467)*sqrt(1-h*h)+Vector3.UP*h

func redraw(index: int,frame: float):
    tubes.clear_surfaces()
    vertices.clear()
    colors.clear()
    indices.clear()
    lamp_count = 0
    orb_count = 0
    counts.fill(0)
    star.visible = false
    match index:
        0: haste(frame)
        1: blade(frame,false)
        2: converge(frame)
        3:
            charge(frame)
            blade(frame,true)
    if not indices.is_empty():
        var arrays = []
        arrays.resize(Mesh.ARRAY_MAX)
        arrays[Mesh.ARRAY_VERTEX] = vertices
        arrays[Mesh.ARRAY_COLOR] = colors
        arrays[Mesh.ARRAY_INDEX] = indices
        tubes.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
        tubes.surface_set_material(0,path_material)
    for i in range(orb_count,orbs.size()): orbs[i].visible = false
    for i in range(lamp_count,lamps.size()): lamps[i].visible = false
    for i in 2: batches[i].visible_instance_count = counts[i]

func haste(f: float):
    var t = f-14
    if t<0: return
    if t>66:
        arc(Vector3.UP*.052,Vector3.UP,.6,t*.12,TAU,.011,CYAN,.85)
        for i in 30:
            var u = fposmod(i*.6327+t*.025,1)
            var ray = radial(i*2.4+u*3+t*.085)
            shard(ray*.55+Vector3.UP*(.07+u*.86),Vector3.UP+ray.cross(Vector3.UP),.011,.092,ICE,.65*sin(PI*u))
        return
    var strength = smoothstep(0,12,t)*(1-smoothstep(43,66,t))
    var lift = smoothstep(5,21,t)
    var center = Vector3(0,.022,0)
    shine(Vector3(.32,.48,.27),CYAN,1.35*strength,1.7)
    for j in 3:
        var r = (.48+.108*j)*(.48+.52*lift)
        arc(center,Vector3.UP,r,t*.12,TAU,.007,CYAN,strength)
        for k in 6:
            arc(center,Vector3.UP,r+.026,k*TAU/6+t*.06*(1 if j%2 else -1),.68,.016,ICE,strength*.8)
    for j in 4:
        var path = PackedVector3Array()
        for k in 42:
            var u = k/41.0
            var a = t*.226+j*TAU/4+u*4.4
            var r = (.64-.20*u+.11*sin(u*TAU))*(.44+.56*lift)
            path.append(radial(a)*r+Vector3.UP*(.045+u*lift*(1.15+.26*(j%2))))
        tube(path,.055 if j%2 else .034,CYAN,.34*strength)
        tube(path,.011,ICE,strength)
    for i in 230:
        var u = fposmod(i*.6327+t*(.018+.002*(i%6)),1)
        var a = i*2.399+u*2.3+t*.061
        var r = (.46+.26*sin(i*1.651)+.12*u)*(.6+.4*lift)
        var p = radial(a)*r+Vector3.UP*(.04+u*(1.22+lift*.93))
        var direction = Vector3.UP+radial(a+PI*.5)*.47
        shard(p,direction,.004+.004*(i%3),.019+.029*(i%4),ICE if i%4 else SUN,strength*sin(u*PI))
    if t>=12 and t<31:
        var u = (t-12)/19
        arc(center,Vector3.UP,.39+u*.99,0,TAU,.023*(1-u),ICE,1-u)
        for i in 44:
            var ray = radial(i*2.4)
            shard(center+ray*(.32+u*(1.05+.32*sin(i))),ray,.014,.107,ICE,1-u)

func flying_point(u: float,large: bool) -> Vector3:
    var origin = Vector3(0,1.28,1.01) if large else Vector3(.25,.917,.612)
    return origin.lerp(target,u)+Vector3(.15,.12,0)*sin(PI*u)

func blade(f: float,large: bool):
    var index = 3 if large else 1
    var start = 63.0 if large else 25.0
    var hit: float = CONTACTS[index][0]
    if f>=hit:
        detonate(f-hit,1.0 if large else .54,BLUE if large else ROSE,0,large)
        return
    if f<start: return
    var u = (f-start)/(hit-start)
    var p = flying_point(u,large)
    var size = (.56+.52*smoothstep(0,.25,u)) if large else .37
    var normal = Vector3(.68,.29+.34*cos(u*PI),.72).normalized()
    var tilt = Quaternion(Vector3.BACK,normal)
    var angle = u*TAU*(3.77 if large else 2.48)
    star.visible = true
    star.position = p
    star.basis = Basis(tilt)*Basis(Vector3.BACK,angle)
    star.scale = Vector3.ONE*(size/.178)
    var color = BLUE if large else ROSE
    shine(p,color,2.6 if large else 1.4,2.25)
    orb(p,size*1.44,color,.36,.18,f)
    orb(p,size*.36,WHITE,.97)
    for i in 4:
        var a = angle+i*PI/2
        var path = PackedVector3Array()
        for j in 28:
            var v = j/27.0
            var b = a-2.15*v
            var local_tip = Vector3(cos(b),sin(b),0)*size*(.92+.2*v)
            path.append(flying_point(maxf(0,u-.126*v),large)+tilt*local_tip)
        tube(path,size*.117,color,.45)
        tube(path,size*.026,WHITE,.98)
        arc(p,normal,size*(1.11+.044*(i%2)),a,1.29,.013 if large else .006,ICE if large else VIOLET)
    for i in 5:
        var line = PackedVector3Array()
        for j in 25:
            var v = j/24.0
            var b = angle*.51+i*TAU/5-v*3
            line.append(flying_point(maxf(0,u-.54*v),large)+Vector3(cos(b),sin(b),0)*size*(1.0-v)*.69)
        tube(line,size*.061,CYAN if large and i%2 else VIOLET,.83)
    for i in 144:
        var age = fposmod(i*.391+u*1.79,1)
        var point = flying_point(maxf(0,u-.6*age),large)+random_unit(i)*size*(.46+.74*age)
        shard(point,Vector3.BACK+random_unit(i)*.3,.012,.012+.074*(i%3),ICE if i%2 else color,(1-age)*u*2)


func twin_point(side: int,u: float) -> Vector3:
    var origin = Vector3(side*.23,.932,.58)
    var swing = Vector3(.96*cos(u*PI),1.20,.017)*side*clampf(target.z/8,1,1.75)
    return origin.lerp(target,u)+swing*sin(PI*u)

func converge(f: float):
    if f>=24 and f<56:
        var u = clampf((f-37)/19,0,1)
        var power = smoothstep(24,37,f)
        for side in [-1,1]:
            var p = twin_point(side,u)
            if f<37:
                p += Vector3(side*.47,.09,-.26)*(1-power)
            var tint = VIOLET if side==-1 else ROSE
            orb(p,.44*power,tint,.51)
            orb(p,.148*power,WHITE,.97)
            shine(p,tint,power*2.1,1.8)
            for j in 3:
                var path = PackedVector3Array()
                for k in 34:
                    var v = k/33.0
                    var b = f*.29+side*(TAU*j/3-v*3)
                    var tail = Vector3(cos(b),sin(b),0)*(.105+.084*v)*(1-v)
                    path.append(twin_point(side,maxf(0,u-.66*v))+tail)
                if u>0:
                    tube(path,.052,tint,.43)
                    tube(path,.014,WHITE,.93)
                var axis = Vector3(sin(j*2+f*.1),cos(j*2),.82)
                arc(p,axis,.218*power,f*.38,4.8,.023,tint)
            for j in 90:
                var v = fposmod(j*.618+f*.064,1)
                var q = twin_point(side,maxf(0,u-.69*v)) if u>0 else p
                var offset = random_unit(j)*(.13+.2*v)
                shard(q+offset,Vector3.BACK+offset,.01,.048,WHITE if j%2 else VIOLET,power*(1-v))
    for j in 3:
        var age: float = f-CONTACTS[2][j]
        if age>=0 and age<26:
            detonate(age,.47+.1*j,ROSE if j==1 else VIOLET,j+1,false)

func charge(f: float):
    if f<13 or f>=63: return
    var u = smoothstep(13,57,f)
    var focus = Vector3(0,.917+.363*smoothstep(40,59,f),1.01)
    var r = (.088+.327*u)*(.98+.046*cos(f*.86))*(1-.61*smoothstep(58,63,f))
    shine(focus,VIOLET,1.05+u*1.98,2.2)
    orb(focus,r*2.21,VIOLET,.28)
    orb(focus,r,BLUE,.87,.81,f)
    orb(focus,r*.69,ICE,.95,.63,f)
    orb(focus,r*.41,WHITE,1)
    for i in 4:
        var axis = Vector3(sin(f*.15+i*PI/2),cos(f*.12+i*PI/2),.52)
        arc(focus,axis,r*1.31,f*.127+i,5.23,.017,VIOLET,.62)
        arc(focus,axis,r*1.27,f*.127+i,4.79,.007,WHITE,.99)
    for i in 8:
        var path = PackedVector3Array()
        for j in 24:
            var v = j/23.0
            var a = i*TAU/8+v*2.02+f*.114
            var b = r*(.32+1.52*v)+.21*v
            path.append(focus+b*Vector3(cos(a),sin(a),.41*sin(3*a)))
        tube(path,.014,ICE if i%3 else ROSE,u*.51)
    for i in 214:
        var v = fposmod(i*.553-f*.041,1)
        var axis = random_unit(i)
        var p = focus+axis*(v*.89+r*.48)
        shard(p,axis,.007+.003*(i%3),.02+.023*(i%4),WHITE if i%3 else VIOLET,(1-v)*u)
    arc(Vector3(0,.016,.81),Vector3.UP,.87-.41*u,0,TAU,.009,BLUE,u)
    if f>47:
        var a = smoothstep(47,60,f)
        for j in 4:
            var ray = Vector3(cos(j*PI/2),sin(j*PI/2),.14)
            shard(focus+ray*.32*a,ray,.03,.53*a,ICE,a)

func detonate(age: float,scale_factor: float,color: Color,burst: int,heavy: bool):
    var hold = 4.0 if heavy else (2.0 if burst==0 else 1.0)
    var t = maxf(0,age-hold)+minf(age,hold)*.18
    var duration = 42.0 if heavy else (27.0 if burst==0 else 22.0)
    if t>=duration: return
    var u = t/duration
    var opacity = 1-smoothstep(.22,1,u)
    var expansion = 1-pow(1-clampf(u*1.32,0,1),3)
    var radius: float = (.26+1.61*expansion)*scale_factor
    scale_factor *= 1.72 if heavy else 1.48
    var p = target+Vector3(.066,0,-.056)
    if burst>0:
        p += Vector3(sin(burst*3.6)*.21,cos(4.0*burst)*.21,-.093)
    shine(p,color,scale_factor*(14*exp(-t*.19)+2*opacity),3.9)
    orb(p,radius*1.45,color,.39*opacity)
    orb(p,radius*.67,WHITE,1-smoothstep(.04,.42,u))
    orb(p,radius*.78,color,opacity*.86,.95,t)
    if heavy:
        orb(p,radius*.42,CYAN,opacity,.84,t)
        for i in 12:
            var offset = random_unit(i+61)
            orb(p+offset*radius*.68,radius*(.18+.092*sin(5*i)),VIOLET,opacity*.72,.93,t)
    var normal = Vector3(.54,.3,1).normalized()
    var axis = Vector3(.67,1,-.22).normalized()
    arc(p,normal,radius,0,TAU,.023*scale_factor,ICE if heavy else color,opacity)
    arc(p,axis,radius*1.16,0,TAU,.011,color,opacity*.88)
    var ground = Vector3(p.x,.022,p.z)
    arc(ground,Vector3.UP,radius*1.45,0,TAU,.022,color,opacity)
    if heavy or burst==3:
        arc(ground,Vector3.UP,radius*1.33,0,TAU,.013,ICE,opacity*.8)
    if burst>0:
        lightning(p,radius,t,burst,opacity)
    if heavy:
        vortex(p,radius,t,opacity)
    # Rotating pentagonal paths echo the fractured stars of the reference.
    for i in (1 if heavy or burst>0 else 3):
        var path = PackedVector3Array()
        var a = .18*t+i*1.47
        for j in 6:
            var b = a+TAU*2*j/5
            var q = Vector3(sin(b),cos(b),.15*sin(b*2))
            path.append(p+q.rotated(Vector3.UP,i*1.12+.34)*radius*(1.04-i*.178))
        tube(path,.014*scale_factor,WHITE,opacity*.76,false)
    for i in 13:
        var dir = random_unit(i+burst*13)
        var flash = (1-smoothstep(.0,.29,u))
        var reach = scale_factor*(.48+.34*sin(i*27.7)+radius*.26)
        shard(p+dir*reach*.63,dir,.048*flash,reach*.68,WHITE,flash)
        shard(p+dir*reach*.63,dir,.102*flash,reach*.79,color,flash*.51)
    var count = 413 if heavy else 179
    for i in count:
        var ray = random_unit(i+41*burst)
        var speed = .32+fposmod(i*.76543,1)*1.33
        var flight = u*1.26
        var point = p+ray*scale_factor*(.13+speed*2.81*flight)
        point.y -= 2.93*flight*flight*scale_factor
        if point.y<0: continue
        var direction = ray-Vector3.UP*flight*1.68
        var size = (.005+.004*(i%5))*scale_factor
        var length = (.018+.053*(i%4))*scale_factor*(1-u)
        shard(point,direction,size,length,WHITE if i%4 else color,opacity)
        if i%5==0:
            var edge = Vector3(cos(i+t*.34),sin(i-t*.23),.26)
            shard(point,edge,size*2.1,length*.72,Color("250f42"),opacity,1)
            shard(point+edge.normalized()*length*.6,edge,size*.83,length*.23,color,opacity)


func lightning(p: Vector3,r: float,t: float,burst: int,opacity: float):
    # Branching discharges jump between successive points on the shock front.
    for j in 7:
        var ray = random_unit(20*burst+j)
        var tip = p+ray*r*1.43
        var path = PackedVector3Array([p])
        var flicker = floori(t*.51)
        for i in range(1,9):
            var point = p.lerp(tip,i/9.0)
            point += random_unit(j*761+i*43+flicker)*r*.15
            path.append(point)
        path.append(tip)
        tube(path,.031,VIOLET,opacity*.44)
        tube(path,.008,ICE,opacity)
        var fork = PackedVector3Array([path[4],path[5]+random_unit(j+8)*r*.19,tip+random_unit(j+3)*r*.42])
        tube(fork,.008,ROSE,opacity)
        var tangent = ray.cross(Vector3.UP).normalized()
        shard(tip,tangent,.025,.157,WHITE,opacity)
        shard(tip,ray,.022,.109,ROSE,opacity)

func vortex(p: Vector3,r: float,t: float,opacity: float):
    var n = Vector3(.814,.177,.44).normalized()
    var x = n.cross(Vector3.UP).normalized()
    var y = x.cross(n)
    for j in 9:
        var path = PackedVector3Array()
        var theta = j*TAU/9+t*.051
        for i in 25:
            var f = i/24.0
            var a = theta+1.34*f
            var reach = r*(.24+.91*f)
            var point = p+(x*sin(a)+y*cos(a))*reach+n*r*sin(f*PI*2+j)*.29
            path.append(point)
        tube(path,.054,BLUE,opacity*.57)
        tube(path,.012,ICE,opacity*.93)
        var edge = path[21]
        var outward = (edge-p).normalized()
        var tangent = n.cross(outward).normalized()
        for i in 5:
            var at = edge+tangent*(i-2)*r*.073
            shard(at,tangent,r*.059,r*.156,Color("160e35"),opacity*.91,1)
            shard(at+outward*r*.058,tangent,r*.011,r*.139,VIOLET,opacity)
