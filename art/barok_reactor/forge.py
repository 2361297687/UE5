"""Build Barok's furnace harness over the packed V2 model with Blender 4.3."""
import os
from pathlib import Path
from math import radians, sin, cos, pi, tau
import bpy
import numpy as np
from mathutils import Vector as V, Matrix

root = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(root.parent/'barok_pbr/Barok.blend'))
scene = bpy.context.scene
boss = bpy.data.objects['Barok']
unit = boss.scale.x
bpy.context.preferences.filepaths.save_version = 0
for ob in list(scene.objects):
    if ob.name.startswith(('Pauldron.', 'Crimson gorget')) or ob.type == 'LIGHT':
        bpy.data.objects.remove(ob, do_unlink=True)

def rgb(code):
    return tuple((n/255)**2.2 for n in bytes.fromhex(code)) + (1,)

def solid(name, code, metal=.65, rough=.33, energy=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = rgb(code)
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = rgb(code)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = rough
    if energy:
        shader.inputs['Emission Color'].default_value = rgb(code)
        shader.inputs['Emission Strength'].default_value = energy
    return mat

def paint(name, color, metal):
    # Reuse the packed abrasion maps. Exposed alloy breaks through the enamel.
    mat = bpy.data.materials['Barok • iron'].copy()
    mat.name = name
    nodes = mat.node_tree.nodes
    slots = {n.label:n for n in nodes if n.type=='TEX_IMAGE'}
    shader = next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    mat.node_tree.links.new(slots['base'].outputs[0],shader.inputs['Base Color'])
    for n in list(nodes):
        if n.type in ('VERTEX_COLOR','MIX_RGB'):
            nodes.remove(n)
    for slot in ('base','mr'):
        img = slots[slot].image.copy()
        img.name = name+'_'+slot+'.png'
        img.filepath_raw = '//'+img.name
        arr = np.array(img.pixels[:],dtype=np.float32).reshape(-1,4)
        if slot=='base':
            value = arr[:,:3].mean(axis=1,keepdims=True)
            scratch = np.clip((value-.617)*6,0,1)
            pigment = np.array(list(bytes.fromhex(color)))/255
            arr[:,:3] = np.clip(pigment*(.75+value*.82)*(1-scratch)+scratch*.76,0,1)
        else:
            arr[:,2] *= metal
        img.pixels.foreach_set(arr.ravel())
        img.update()
        img.pack()
        slots[slot].image = img
    return mat

black = solid('Graphite','162329',.72,.38)
rubber = solid('Seals','0c1216',.12,.64)
alloy = solid('Machined edges','9ca6a4',.87,.25)
copper = solid('Heat pipes','c36d38',.74,.31)
white = solid('Stencil','eee4c8',.23,.45)
teal = paint('Petrol enamel','31747a',.62)
yellow = paint('Safety ochre','ed911b',.55)
gun = paint('Cold rolled steel','415159',.96)
cyan = solid('Coolant','13faff',.14,.21,4)
amber = solid('Plasma','ff780d',.1,.27,7)
hot = solid('Arc','ffd958',.1,.2,14)
# Darken the existing bronze wing membranes and convert the chest ribs to metal.
torso = bpy.data.objects['Torso']
for slot in torso.material_slots:
    if slot.material.name.endswith('enamel'):
        slot.material = gun
for ob in boss.children:
    if ob.name.startswith('Wing'):
        for f in ob.data.polygons:
            if ob.data.materials[f.material_index].name.endswith('membrane'):
                for idx in f.vertices:
                    ob.data.color_attributes['Patina'].data[idx].color = (.21,.43,.56,1)

X,Y,Z = V((1,0,0)),V((0,1,0)),V((0,0,1))
front = Matrix.Rotation(pi/2,3,'X')
def rot(a):
    return Matrix.Rotation(a,3,'Z')

class Assembly:
    def __init__(self,name):
        self.name = name
        self.verts, self.faces, self.index, self.mats = [],[],[],[]

    def shell(self, mat, p, basis, rings):
        if mat not in self.mats:
            self.mats.append(mat)
        start = len(self.verts)
        n = len(rings[0])
        for ring in rings:
            self.verts.extend(V(p)+basis@V(pt) for pt in ring)
        faces = [tuple(reversed(range(start,start+n)))]
        for j in range(len(rings)-1):
            b = start+j*n
            for k in range(n):
                a,c = b+k,b+(k+1)%n
                faces.append((a,c,c+n,a+n))
        end = start+n*(len(rings)-1)
        faces.append(tuple(range(end,end+n)))
        self.faces.extend(faces)
        self.index.extend([self.mats.index(mat)]*len(faces))

    def build(self,stage=False):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts,[],self.faces)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',self.index)
        mesh.update()
        uv = mesh.uv_layers.new(name='Plate')
        for f in mesh.polygons:
            n = f.normal
            u,v = (X,Z) if abs(n.y)>abs(n.x) else (Y,Z)
            if abs(n.z)>.72:
                u,v = X,Y
            for loop in f.loop_indices:
                pt = self.verts[mesh.loops[loop].vertex_index]
                uv.data[loop].uv = (pt.dot(u)*.64,pt.dot(v)*1.28)
        ob = bpy.data.objects.new(self.name,mesh)
        scene.collection.objects.link(ob)
        if stage:
            ob.scale = (unit,)*3
        else:
            ob.parent = boss
        bevel = ob.modifiers.new('Milled edges','BEVEL')
        bevel.segments = 1
        bevel.angle_limit = .37
        bevel.use_clamp_overlap = False
        bevel.width = .007 if not stage else .012
        bevel.harden_normals = True
        weighted = ob.modifiers.new('Plate normals','WEIGHTED_NORMAL')
        weighted.keep_sharp = True
        return ob

identity = Matrix.Identity(3)
def box(mat,p,size,basis=identity,cut=0):
    w,d,h = V(size)*.5
    corners = [(-w,-d),(w,-d),(w,d),(-w,d)]
    if cut:
        c = min(w*.8,d*.8,cut)
        corners = [(-w+c,-d),(w-c,-d),(w,-d+c),(w,d-c),(w-c,d),(-w+c,d),(-w,d-c),(-w,-d+c)]
    part.shell(mat,p,basis,[[(x,y,z) for x,y in corners] for z in (-h,h)])

def drum(mat,p,r,d,basis=identity,n=32,top=None):
    part.shell(mat,p,basis,[[(radius*cos(tau*k/n),radius*sin(tau*k/n),z)
                               for k in range(n)] for z,radius in [(-d/2,r),(d/2,top or r)]])

def rod(mat,a,b,r,n=12):
    axis = V(b)-V(a)
    drum(mat,(V(a)+V(b))*.5,r,axis.length,Z.rotation_difference(axis.normalized()).to_matrix(),n)

def arc(mat,p,inner,outer,depth,a,b,basis=identity):
    steps = max(2,int((b-a)*10))
    rings = []
    for k in range(steps+1):
        t = a+(b-a)*k/steps
        rings.append([(r*cos(t),r*sin(t),z) for r,z in
                      [(inner,-depth/2),(inner,depth/2),(outer,depth/2),(outer,-depth/2)]])
    part.shell(mat,p,basis,rings)

def reactor(p,r,basis):
    def pos(x,y,z):
        return V(p)+basis@V((x*r,y*r,z*r))
    for mat,radius,z,d,n in [(black,1,0,.45,12),(gun,.93,.23,.16,32),
                             (copper,.82,.32,.11,48),(rubber,.74,.4,.1,48),
                             (amber,.65,.45,.08,48),(black,.56,.49,.07,32),
                             (amber,.48,.54,.09,32),(hot,.365,.59,.06,32)]:
        drum(mat,pos(0,0,z),radius*r,d*r,basis,n)
    for j in range(12):
        t = j*tau/12
        frame = basis@rot(t)
        box(yellow if j%3==0 else gun,pos(.85*cos(t),.85*sin(t),.42),
            (.27*r,.21*r,.22*r),frame)
        drum(alloy,pos(.85*cos(t),.85*sin(t),.55),.053*r,.05*r,basis,6)
        if j%3==0:
            box(black,pos(.58*cos(t),.58*sin(t),.54),(.28*r,.1*r,.12*r),frame)

part = Assembly('Furnace • heart')
reactor((0,-1.4,1.922),.493,front)
for side in (-1,1):
    box(gun,(side*1.26,-.419,1.867),(.492,.298,.559),identity,.083)
    box(yellow,(side*1.482,-.412,1.867),(.097,.265,.378),identity,.041)
    for j in range(2):
        a = (side*.32,-1.47,1.86+j*.21)
        b = (side*.85,-1.28,1.69+j*.18)
        c = (side*1.39,-.47,1.76+j*.22)
        rod(copper,a,b,.079)
        rod(copper,b,c,.079)
        rod(black,V(b).lerp(V(c),.76),c,.105)
        rod(black,V(b).lerp(V(c),.17),V(b).lerp(V(c),.4),.103)
part.build()

for s,side in [(-1,'L'),(1,'R')]:
    part = Assembly('Mantle • '+side)
    p = V((2.15*s,-.04,3.72))
    def mount(z):
        return p+Z*z
    # Floating layers on a circular bearing, with independent access panels.
    for mat,z,r,depth,top in [(rubber,-.34,1.22,.6,1.16),(black,-.47,1.29,.17,1.29),
                              (gun,-.32,1.32,.13,1.32),(black,-.1,1.29,.38,1.22),
                              (cyan,-.205,1.304,.048,1.304),(gun,.22,1.19,.46,.939),
                              (black,.48,.94,.12,.87),(yellow,.593,.83,.147,.701),
                              (gun,.682,.64,.065,.58)]:
        drum(mat,mount(z),r,depth,identity,32,top)
    for j in range(10):
        a = j*tau/10
        frame = rot(a)
        radial = frame@X
        arc(yellow if j in (2,5,9) else teal,mount(.035),1.1,1.343,.389,a-.298,a+.298)
        arc(black,mount(.255),1.06,1.282,.057,a-.296,a+.296)
        arc(gun,mount(-.475),1.15,1.348,.153,a-.29,a+.29)
        for sign in [-1,1]:
            offset = frame@V((1.295,.285*sign,.035))
            rod(alloy,p+offset,p+offset+radial*.064,.043,6)
        if j in (0,5,7,8,2):
            box(black,mount(.037)+radial*1.345,(.081,.47,.24),frame,.04)
            for i in range(5):
                offset = frame@V((1.396,.081*(i-2),0))
                box(cyan if i==0 else alloy,mount(.037)+offset,(.034,.033,.152),frame@Matrix.Rotation(-.3,3,'X'))
        if j in (4,6,9,1):
            for i in range(-2,3):
                t = a+i*.089
                box(black,mount(.045)+rot(t)@X*1.348,(.03,.052,.298),rot(t)@Matrix.Rotation(.41,3,'X'))
    # Twin raised runners and a caged exhaust at the top.
    for h in [-1,1]:
        box(black,mount(.718)+X*h*.345,(.19,1.11,.109),identity,.072)
        box(yellow,mount(.791)+X*h*.345,(.132,.96,.056),identity,.055)
    for j in range(-3,4):
        box(gun,mount(.739)+Y*j*.124,(.49,.064,.07))
    # Outer round service port.
    basis = rot(.84*s)@front
    axis = basis@Z
    for mat,r,offset,depth in [(black,.39,1.29,.16),(yellow,.332,1.391,.1),
                                 (gun,.275,1.456,.071),(rubber,.207,1.507,.046),
                                 (cyan,.162,1.536,.038),(gun,.1,1.57,.068)]:
        drum(mat,mount(-.14)+axis*offset,r,depth,basis,12)
    part.build()
    part = Assembly('Horn coupler • '+side)
    basis = Z.rotation_difference(V((s,-.04,-.19)).normalized()).to_matrix()
    base = V((s*1.32,-1.16,4.243))
    for mat,r,z,d in [(rubber,.433,0,.373),(yellow,.46,-.132,.089),
                      (gun,.449,.11,.097),(cyan,.443,.018,.048)]:
        drum(mat,base+basis@Z*z,r,d,basis,16)
    for j in range(8):
        axis = basis@rot(tau*j/8)
        box(black,base+axis@X*.461,(.051,.103,.284),axis)
    part.build()
    part = Assembly('Gauntlet • '+side)
    base = V((s*2.625,-.819,2.061))
    basis = Matrix.Rotation(2.055,3,'X')
    def point(x,y,z):
        return base+basis@V((x,y,z))
    for mat,r,z,depth in [(black,.762,-.14,.79),(gun,.825,-.395,.169),
                          (yellow,.851,-.314,.079),(teal,.819,-.049,.426),
                          (rubber,.844,.216,.14),(cyan,.852,.233,.047),
                          (gun,.86,.348,.133),(yellow,.842,.454,.071)]:
        drum(mat,point(0,0,z),r,depth,basis,24)
    for j in range(8):
        t = tau*j/8
        frame = basis@rot(t)
        arc(teal if j%2 else gun,point(0,0,-.046),.795,.875,.393,t-.366,t+.366,basis)
        for dz in [-.153,.081]:
            drum(alloy,point(0,0,dz)+frame@X*.884,.042,.039,frame@Matrix.Rotation(pi/2,3,'Y'),6)
    # Hydraulic ram runs to the elbow along the outer forearm.
    a = (s*2.927,-.446,3.261)
    b = (s*3.232,-.763,2.229)
    rod(alloy,a,b,.097)
    rod(black,a,V(a).lerp(V(b),.49),.149)
    rod(yellow,V(a).lerp(V(b),.45),V(a).lerp(V(b),.53),.175)
    contact = basis@rot(-s*.70)@Y
    reactor(base+contact*.837,.379,Z.rotation_difference(contact).to_matrix())
    for j in range(-1,2):
        anchor = (s*(2.699+j*.427),-1.867,2.076-abs(j)*.163)
        box(gun,anchor,(.351,.284,.204),front,.07)
        box(yellow,V(anchor)-Y*.112,(.246,.102,.04),front,.028)
    part.build()
    part = Assembly('Knee lock • '+side)
    knee = V((s*1.196,-.86,.936))
    frame = rot(.24*s)@front
    for mat,w,h,offset in [(black,.942,.803,.013),(teal,.812,.691,.121),(gun,.723,.326,.235)]:
        box(mat,knee+frame@Z*offset,(w,h,.163),frame,.135)
    for j in range(3):
        box(cyan if j==0 else yellow,knee+frame@V((s*(j-1)*.167,0,.33)),(.081,.195,.037),frame@rot(-.4))
    part.build()
    part = Assembly('Wing conduit • '+side)
    tip = V((s*1.377,1.136,5.827))
    for a,b in [(tip,V((s*2.469,1.151,5.157))),(V((s*2.469,1.151,5.157)),V((s*3.133,.915,4.421))),
                (V((s*3.133,.915,4.421)),V((s*3.715,.545,1.736)))]:
        offset = -Y*.123+Z*.064
        rod(black,a+offset,b+offset,.092)
        rod(cyan,a+offset-Y*.069,b+offset-Y*.069,.033)
        for t in [.13,.76]:
            rod(gun,a.lerp(b,t)+offset,a.lerp(b,t+.111)+offset,.123)
            rod(yellow,a.lerp(b,t)+offset,a.lerp(b,t+.033)+offset,.129)
    foot = V((s*3.715,.545,1.736))
    rod(gun,foot+V((-.043*s,-.122,.259)),foot+V((0,-.122,.026)),.119)
    rod(yellow,foot+V((-.013*s,-.122,.116)),foot+V((0,-.122,.057)),.125)
    rod(black,foot+V((0,-.122,.04)),foot+V((0,-.122,-.05)),.096)
    for mat,r,y,depth in [(black,.305,0,.53),(gun,.278,-.27,.204),
                             (yellow,.223,-.385,.08),(rubber,.15,-.434,.053),(cyan,.1,-.477,.05)]:
        drum(mat,tip+Y*y,r,depth,front,12)
    for mat,r,y,d in [(gun,.253,.31,.112),(yellow,.195,.384,.061),
                      (black,.144,.429,.05),(cyan,.078,.465,.031)]:
        drum(mat,tip+Y*y,r,d,front,12)
    part.build()

part = Assembly('Heat exchanger')
box(gun,(0,1.128,3.013),(1.968,2.49,.592),front,.251)
rear = Matrix.Rotation(-pi/2,3,'X')
reactor((0,1.491,3.23),.811,rear)
for s in (-1,1):
    axis = X*s*.884+Y*1.424
    for mat,r,z,d in [(black,.246,3,2.265),(teal,.272,3,1.836),
                      (yellow,.295,3.887,.188),(yellow,.295,2.132,.188),
                      (cyan,.286,3.721,.068),(gun,.24,4.16,.224)]:
        drum(mat,axis+Z*z,r,d,identity,16)
    for z in (2.42,2.67,2.92,3.17,3.42):
        box(black,axis+Z*z+Y*.269,(.265,.042,.103))
    rod(copper,axis+Z*4.191,(s*1.38,1.145,4.416),.107)
    rod(copper,(s*1.38,1.145,4.416),(s*2.14,.793,3.987),.107)
part.build()

# Low-profile inspection turntable belongs to the studio only.
part = Assembly('Dock • inspection stage')
drum(black,(0,0,-.112),4.56,.2,identity,96)
drum(black,(0,0,-.047),3.41,.09,identity,96)
for j in range(32):
    a = tau*j/32
    arc(black,(0,0,-.043),3.45,4.284,.083,a-.092,a+.092)
    arc(yellow if j%8<2 else black,(0,0,-.051),4.303,4.49,.087,a-.091,a+.091)
    if j%4==0:
        arc(cyan,(0,0,-.018),3.711,4.134,.038,a-.013,a+.013)
    for delta in (-.052,0,.052):
        arc(rubber,(0,0,-.013),3.489,3.654,.026,a+delta-.011,a+delta+.011)
    arc(amber if j%8<2 else alloy,(0,0,-.02),3.313,3.357,.042,a-.09,a+.09)
part.build(stage=True)
bpy.data.objects['Slate'].location.z = -.24*unit
def light(name,p,color,power,size,aim=None):
    data = bpy.data.lights.new(name,'AREA' if aim else 'POINT')
    data.energy = power*unit**2
    data.color = color
    ob = bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.location = V(p)*unit
    if aim:
        data.shape = 'DISK'
        data.size = size*unit
        ob.rotation_euler = (V(aim)-V(p)).to_track_quat('-Z','Y').to_euler()
    else:
        data.shadow_soft_size = size*unit

light('Key',(-4,-6,8),(1,.63,.33),771,4,(0,0,3))
light('Ice',(5,-3,5),(.16,.78,1),522,3,(0,0,3))
light('Furnace',(-5,2,5),(1,.286,.023),2490,3,(0,0,2))
light('Rim',(3,3,8),(.018,.89,1),2360,3,(0,0,4))
light('Glow',(0,-2,1.8),(1,.24,.012),48,.31)
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.024,.06,.078,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.47
scene.render.resolution_percentage = int(os.getenv('SIZE',100))
scene.cycles.samples = int(os.getenv('SAMPLES',16))
scene.cycles.sample_clamp_indirect = 3
scene.use_nodes = True
tree = scene.node_tree
tree.nodes.clear()
layers = tree.nodes.new('CompositorNodeRLayers')
glow = tree.nodes.new('CompositorNodeGlare')
glow.glare_type = 'FOG_GLOW'
glow.quality = 'HIGH'
glow.threshold = 1.65
glow.size = 8
output = tree.nodes.new('CompositorNodeComposite')
tree.links.new(layers.outputs['Image'],glow.inputs['Image'])
tree.links.new(glow.outputs[0],output.inputs['Image'])
layers.location.x = -300
output.location.x = 300
def view(center,offset,width):
    camera = scene.camera
    camera.location = (V(center)+V(offset))*unit
    camera.data.ortho_scale = width*unit
    camera.rotation_euler = (-V(offset)).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1240

view((0,0,2.62),(5.6,-19,3.8),10.27)
scene.render.filepath='//Barok.png'
if os.getenv('EXPORT'):
    bpy.ops.object.select_all(action='DESELECT')
    boss.select_set(True)
    for ob in boss.children:
        ob.select_set(True)
        if not ob.modifiers:
            cap = ob.modifiers.new('CapTriangles','TRIANGULATE')
            cap.min_vertices = 5
            cap.ngon_method = 'CLIP'
        else:
            ob.modifiers.new('CapTriangles','TRIANGULATE')
    bpy.context.view_layer.objects.active=boss
    bpy.ops.export_scene.gltf(filepath=str(root/'Barok.glb'),export_format='GLB',
        use_selection=True,export_apply=True,export_vertex_color='ACTIVE',export_tangents=True)
    for ob in boss.children:
        ob.modifiers.remove(ob.modifiers['CapTriangles'])
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Barok.blend'),compress=True)
def render_filtered(oidn,name):
    """Run the same Intel RT filter on systems with no built-in Cycles denoiser."""
    import subprocess, tempfile
    import numpy as np
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp)
        scene.render.image_settings.file_format='OPEN_EXR'
        scene.render.filepath=str(work/'pass.exr')
        bpy.ops.render.render(write_still=True)
        image=bpy.data.images.load(scene.render.filepath)
        w,h=image.size
        rgba=np.empty((h,w,4),dtype=np.float32)
        image.pixels.foreach_get(rgba.ravel())
        with (work/'pass.pfm').open('wb') as out:
            print_header='PF'+chr(10)+f'{w} {h}'+chr(10)+'-1.0'+chr(10)
            out.write(print_header.encode())
            rgba[:,:,:3].copy().tofile(out)
        subprocess.run([oidn,'-d','cpu','--threads','4','--hdr','pass.pfm','-o','clean.pfm'],cwd=work,check=True)
        with (work/'clean.pfm').open('rb') as data:
            assert data.readline().strip()==b'PF'
            assert list(map(int,data.readline().split()))==[w,h]
            assert float(data.readline())<0
            rgba[:,:,:3]=np.fromfile(data,dtype=np.float32).reshape(h,w,3)
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_depth='8'
        scene.render.filepath=str(root/(name+'.png'))
        image.save_render(scene.render.filepath,scene=scene)
        bpy.data.images.remove(image)


def shot(name):
    if os.getenv('OIDN'):
        render_filtered(os.getenv('OIDN'),name)
    else:
        scene.render.filepath=str(root/(name+'.png'))
        bpy.ops.render.render(write_still=True)
if os.getenv('PROOF'):
    shot('Barok')
    if os.getenv('EXTRA'):
        view((0,0,2.52),(-9,19,5),10.48)
        shot('Back')
        view((.71,-1,3.085),(8,-20,5),6.25)
        shot('Detail')
