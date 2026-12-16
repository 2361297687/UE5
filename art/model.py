"""Rebuild the actors and the cutaway grotto in Blender. Units are metres."""
import bpy, os, math, random
from math import sin, cos, pi, tau
from mathutils import Vector as V, noise
from mathutils.bvhtree import BVHTree
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(37)
rand=random.uniform
materials={}
verts,faces,colors=[],[],[]
def material(tag):
    if tag in materials:return materials[tag]
    kind,hexcode=tag.split('_')
    m=bpy.data.materials.new(tag)
    m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF']
    rgb=tuple((int(hexcode[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
    p.inputs['Base Color'].default_value=rgb
    p.inputs['Roughness'].default_value=.37 if kind in ('alloy','eye') else .61
    if kind=='alloy':p.inputs['Metallic'].default_value=.79
    if kind=='glow':
        p.inputs['Emission Color'].default_value=rgb
        p.inputs['Emission Strength'].default_value=3.5
    materials[tag]=m
    return m

def surface(v,f,c):
    offset=len(verts)
    verts.extend(v)
    faces.extend([tuple(i+offset for i in face) for face in f])
    colors.extend([c]*len(f))

def strips(rows,c,closed=True,caps=True):
    n=len(rows[0])
    last=(len(rows)-1)*n
    f=[]
    for k in range(0,last,n):
        for j in range(n if closed else n-1):
            a=k+j
            b=k+(j+1)%n
            f.append((a,b,b+n,a+n))
    if caps:
        f.extend([tuple(reversed(range(n))),tuple(range(last,last+n))])
    surface([p for row in rows for p in row],f,c)

def tube(c,pts,n=12,ridges=0):
    rows=[]
    tangent=None
    for j,pt in enumerate(pts):
        axis=(V(pts[min(len(pts)-1,j+1)][:3])-V(pts[max(0,j-1)][:3])).normalized()
        if tangent is None:tangent=axis.orthogonal()
        tangent=(tangent-axis*tangent.dot(axis)).normalized()
        bitan=axis.cross(tangent)
        row=[]
        for i in range(n):
            a=tau*i/n
            radius=max(.0001,pt[3])*(1+ridges*sin(7*a))
            row.append(V(pt[:3])+radius*(cos(a)*tangent+sin(a)*bitan))
        rows.append(row)
    strips(rows,c)

def form(c,levels,n=24,folds=0):
    rows=[]
    for k,(x,y,z,w,d) in enumerate(levels):
        row=[]
        for j in range(n):
            a=j*tau/n
            f=1+folds*(sin(a*7+k*.83)+.5*cos(13*a-k))
            row.append((x+w*cos(a)*f,y+d*sin(a)*f,z))
        rows.append(row)
    strips(rows,c)

def ball(c,p,s,angle=0,n=18):
    rows=[]
    for j in range(n//2+1):
        b=(j/(n//2)-.5)*3.14
        row=[]
        for i in range(n):
            a=i*tau/n
            x,y,z=cos(a)*cos(b)*s[0],sin(a)*cos(b)*s[1],sin(b)*s[2]
            row.append((p[0]+x*cos(angle)+z*sin(angle),p[1]+y,p[2]+z*cos(angle)-x*sin(angle)))
        rows.append(row)
    strips(rows,c)

def finish(name,p=(0,0,0),sculpt=0,rough=0):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([V(v)-V(p) for v in verts],[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location=p
    keys=list(dict.fromkeys(colors))
    for c in keys:mesh.materials.append(material(c))
    for poly,c in zip(mesh.polygons,colors):poly.material_index=keys.index(c)
    verts.clear()
    faces.clear()
    colors.clear()
    bpy.context.view_layer.objects.active=obj
    if sculpt:
        mesh.remesh_voxel_size=sculpt
        bpy.ops.object.voxel_remesh()
        sm=obj.modifiers.new('Blend','SMOOTH')
        sm.factor=.78
        sm.iterations=6
        bpy.ops.object.modifier_apply(modifier=sm.name)
        normals=[v.normal.copy() for v in mesh.vertices]
        for v in mesh.vertices:
            v.co+=normals[v.index]*(.018*noise.fractal(v.co*4.8,1,2,3))
        dec=obj.modifiers.new('LOD','DECIMATE')
        dec.ratio=.45
        bpy.ops.object.modifier_apply(modifier=dec.name)
    for poly in mesh.polygons:poly.use_smooth=not rough
    mesh.update()
    return obj

def export(name):
    # Local self-occlusion stays attached to the mesh while the limbs move.
    objects=list(bpy.context.scene.objects)
    points=[]
    polys=[]
    for obj in objects:
        start=len(points)
        points.extend([v.co+obj.location for v in obj.data.vertices])
        polys.extend([tuple(start+i for i in p.vertices) for p in obj.data.polygons])
    bvh=BVHTree.FromPolygons(points,polys)
    reach={'brute':.56,'fox':.17,'cave':2.4}[name]
    for obj in objects:
        mesh=obj.data
        layer=mesh.color_attributes.new(name='Cavity',type='FLOAT_COLOR',domain='POINT')
        mesh.color_attributes.active_color=layer
        for v in mesh.vertices:
            pos=v.co+obj.location
            normal=v.normal
            tangent=normal.orthogonal().normalized()
            bitan=normal.cross(tangent)
            value=1.
            for ray in (normal,tangent,-tangent,bitan,-bitan):
                hit=bvh.ray_cast(pos+normal*.003,normal*.62+ray,reach)[3]
                if hit is not None:value-=.158*(1-hit/reach)
            layer.data[v.index].color=(value,value,value,1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(name+'.blend'),compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath('../game/'+name+'.glb'),export_format='GLB',export_vertex_color='ACTIVE')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

steel='alloy_8a949e'
brass='alloy_d5a862'
black='leather_221d1c'
belt='leather_603629'
cloth='linen_252b34'
scarf='linen_a8987f'
skin='skin_b57a58'
# Retain head and neck from the CC0 MakeHuman hm08 topology.
points=[]
head_indices={}
with open('hm08.obj') as source:
    for line in source:
        if line.startswith('v '):
            x,z,y=map(float,line.split()[1:])
            points.append((x*.153,-(y-.46)*.153,1.971+(z-7.28)*.153))
        elif line.startswith('g '):group=line.split()[1]
        elif line.startswith('f ') and group=='body':
            vs=[points[int(index.split('/')[0])-1] for index in line.split()[1:]]
            if min(v[2] for v in vs)>1.758:
                for v in vs:
                    if v not in head_indices:
                        head_indices[v]=len(verts)
                        verts.append(v)
                faces.append([head_indices[v] for v in vs])
                colors.append(skin)
ball('eye_d6cbbb',(-.047,-.123,1.971),(.023,.024,.021))
ball('eye_20425d',(-.047,-.146,1.971),(.009,.004,.009))
ball('eye_080a12',(-.047,-.15,1.971),(.004,.002,.005))
tube(black,[(-.097,-.121,2.001,.002),(-.068,-.154,2.002,.007),(-.021,-.166,1.989,.006)])
ball(black,(.047,-.15,1.971),(.043,.021,.043))
for i in [-1,1]:
    tube(brass,[(.047-i*.013,-.171,1.957,.002),(.047+i*.014,-.171,1.984,.002)])
    tube(black,[(.05,-.166,1.99,.009),(i*.096,-.122,2.021,.008),(i*.125,-.054,2.015,.009),(i*.12,.049,1.98,.009)])
    ball(brass,(i*.124,-.055,1.926),(.009,.009,.019))
# A pleated mask and layered collar.
for j in range(6):
    z=1.842+j*.016
    tube(cloth,[(-.11,-.045,z+.018,.014),(-.082,-.124,z,.013),(0,-.16-j*.004,z+.007,.015),(.082,-.124,z,.013),(.11,-.045,z+.018,.014)])
ball('hair_241b18',(0,.028,2.026),(.14,.169,.15))
for j in range(475):
    t=rand(-1,1)
    x=t*.12
    base=2.063-.046*t*t+rand(-.022,.022)
    h=.129-.046*abs(t)+rand(-.026,.018)
    w=rand(.002,.009)
    c=random.choice(['hair_cc9c5a','hair_f4d599','hair_8b603b','hair_eabc78']) if j<346 else 'hair_281d18'
    y=-.157 if j<346 else -.095
    rows=[]
    for k in range(9):
        f=k/8
        rows.append((x-.039*f-.017*sin(f*4),y+.064*t*t+.32*f**1.34,base+h*sin(f*2.6)+.025*f*t,w*(.86+.2*sin(f*pi))*(1-f**5)))
    tube(c,rows,5)
for j in range(66):
    t=j/65
    x=.065+.05*t
    y=-.144+.047*t
    c=random.choice(['hair_221b16','hair_624527','hair_d4ad63'])
    tube(c,[(x,y,2.065-t*.024,.007),(x+.018,y+.024,2.123-t*.044,.01),
            (x+.014,y+.116,2.18-t*.07,.009),(x-.027,y+.23,2.19-t*.073,.002)],6)
for i in [-1,1]:
    for j in range(40):
        z=rand(1.97,2.1)
        tube('hair_241a15',[(i*.105,-.068,z,.012),(i*.129,.023,z+.02,.018),(i*rand(.06,.135),.183,z-.10,0)],6)
form(cloth,[(0,0,.91,.197,.14),(0,0,1.25,.186,.129),(0,0,1.52,.267,.163),(0,0,1.65,.281,.168),(0,0,1.75,.113,.113)],36,.039)
for j in range(5):
    z=1.21+j*.067
    w=.217+j*.015
    form('leather_352d2a',[(0,0,z,w,.157+j*.009),(0,0,z+.011,w+.01,.17+j*.009),(0,0,z+.079,w,.16+j*.009)])
    for i in [-1,1]:ball(brass,(i*w*.56,-(.144+j*.007),z+.032),(.012,.009,.012),n=10)
for j in range(5):
    rows=[]
    for k in range(9):
        a=tau*k/8
        row=[]
        for q in range(57):
            t=tau*q/56
            r=.186+.034*cos(a)+.009*cos(t*4+j*.8)+.006*sin(t*7)-.006*j
            z=1.682+.031*j+.037*sin(a)-.068*max(0,-sin(t+.38*j))**3+.041*sin(2*t+j*.71)
            row.append((cos(t)*r,sin(t)*r*1.07,z))
        rows.append(row)
    strips(rows,scarf,False,False)
for j in range(8):
    f=j/7
    tube(belt,[(-.261,-.072,1.696-.079*f,.016),(-.18,-.184,1.626-.079*f,.017),(0,-.212,1.47-.081*f,.016),(.212,-.104,1.275-.084*f,.016)])
for z in (1.065,1.174):
    form(belt,[(0,0,z,.235,.173),(0,0,z+.078,.23,.174)])
    for h in (z,z+.074):form(brass,[(0,0,h,.237,.175),(0,0,h+.005,.237,.176)])
    ball(brass,(0,-.173,z+.036),(.064,.018,.044))
    ball(black,(0,-.187,z+.036),(.044,.01,.031))
for i in [-1,1]:
    ball(belt,(i*.228,.045,1.042),(.072,.106,.099))
    ball(brass,(i*.295,.043,1.054),(.01,.018,.016))
finish('Body')
for i,side in [(-1,'L'),(1,'R')]:
    form(cloth,[(i*.201,0,.36,.081,.08),(i*.185,-.037,.52,.105,.123),(i*.165,-.055,.64,.124,.121),(i*.135,.007,.88,.146,.154),(i*.121,0,1.092,.134,.155)],24,.043)
    form(black,[(i*.201,0,.034,.092,.128),(i*.203,0,.197,.085,.101),(i*.19,0,.36,.117,.121),(i*.183,0,.497,.112,.119)])
    ball(black,(i*.203,-.061,.095),(.111,.207,.09))
    ball('leather_161419',(i*.203,-.059,.042),(.113,.217,.041))
    ball(steel,(i*.18,-.134,.547),(.098,.047,.124))
    for z in (.167,.383,.453):
        form(belt,[(i*.198,0,z,.121,.13),(i*.198,0,z+.027,.121,.13)])
        ball(brass,(i*.302,-.061,z+.013),(.018,.017,.016))
    finish('Leg'+side,(i*.13,0,1.016))
    tube(cloth,[(i*.247,0,1.64,.107),(i*.331,0,1.49,.107),(i*.36,.018,1.288,.075),(i*.4,-.139,1.07,.06)])
    for j in range(3):
        ball(steel,(i*(.273+j*.029),0,1.63-j*.07),(.137-j*.01,.151-j*.009,.116),i*.37)
        ball(brass,(i*(.318+j*.022),-.137+j*.008,1.608-j*.07),(.016,.014,.014))
    tube(belt,[(i*.362,.02,1.312,.094),(i*.392,-.074,1.192,.094),(i*.41,-.157,1.072,.063)])
    for j in range(4):
        z=1.25-.051*j
        y=-.017-.039*j
        tube(steel if j%3 else brass,[(i*.392,y,z,.102-j*.008),(i*.395,y-.014,z-.021,.1-j*.008)])
    ball(black,(i*.42,-.181,1.009),(.072,.072,.094))
    for j in range(4):
        ball(belt,(i*.442,-.215+j*.026,.962),(.042,.017,.046))
    if i==1:
        center=V((.451,-.25,1.02))
        for j in range(4):
            a=j*pi/2+.39
            v=V((sin(a),0,cos(a)))
            for d in [-1,1]:
                surface([center,center+v*.243,center+v*.105+V((cos(a),0,-sin(a)))*d*.062],[(0,1,2)],'alloy_ae3024' if d>0 else steel)
        ball(brass,center,(.043,.022,.043))
    finish('Arm'+side,(i*.27,0,1.61))
    rows=[]
    for j in range(23):
        t=j/22
        rows.append([(i*(.086+t*.44+.096*sin(t*6)+.12*k),.109+t*.83,1.76-.67*t+.11*sin(t*8+i+k)) for k in (0,.32,.67,1)])
    strips(rows,scarf,False,False)
    finish('Silk'+side,(i*.12,.14,1.75))
export('fox')
hide='hide_874f41'
horn='leather_37241e'
bone='leather_c5ab82'
def merge(obj):
    extra=finish('Detail')
    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj,extra):o.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.join()

def tusk(c,keys,rib=.06):
    samples=[]
    for j in range(len(keys)-1):
        a,b=V(keys[j]),V(keys[j+1])
        p=V(keys[max(0,j-1)])
        q=V(keys[min(len(keys)-1,j+2)])
        for k in range(8):
            t=k/8
            v=.5*((2*a)+(-p+b)*t+(2*p-5*a+4*b-q)*t*t+(-p+3*a-3*b+q)*t**3)
            v.w*=1+rib*sin((k+j*8)*2.32)
            samples.append(tuple(v))
    tube(c,samples+[keys[-1]],16,.046)
# Fused anatomical masses and a forward-set neck.
form(hide,[(0,0,1.09,.43,.36),(0,0,1.44,.675,.484),(0,0,1.84,.58,.46),(0,0,2.38,1.08,.67),(0,0,2.76,1.19,.63),(0,.1,3.03,.79,.5),(0,.1,3.25,.48,.39)])
ball(hide,(0,-.36,3.1),(.65,.814,.666))
ball(hide,(0,-.871,3.284),(.6,.563,.559))
ball(hide,(0,-1.191,3.045),(.49,.356,.263))
ball(hide,(0,-1.184,2.693),(.442,.319,.241))
for i in [-1,1]:
    ball(hide,(i*.506,-.52,2.626),(.57,.342,.351),-i*.11)
    ball(hide,(i*.443,.049,3.08),(.48,.46,.542),-i*.9)
    for j in range(3):
        ball(hide,(i*(.203+.033*j),-.417-j*.084,1.74+j*.272),(.221+.027*j,.171,.2),-.21*i)
        ball(hide,(i*(.51+.09*j),-.294-j*.054,1.87+j*.216),(.14,.16,.312),.65*i)
    ball(hide,(i*.46,-1.04,3.083),(.184,.35,.223),i*.37)
    ball(hide,(i*.294,-1.317,3.472),(.347,.18,.138),-i*.42)
    ball(hide,(i*.33,-1.04,2.797),(.219,.317,.286))
    for j in range(3):ball(hide,(i*(.5-.096*j),-.971+.091*j,3.534+j*.089),(.12,.35,.184))
main=finish('Body',sculpt=.036)
ball('eye_250b0b',(0,-1.411,2.886),(.403,.138,.159))
ball('leather_321c18',(0,-1.503,3.151),(.242,.14,.119))
for i in [-1,1]:
    ball('eye_120c0b',(i*.115,-1.626,3.139),(.061,.026,.042),i*.52)
    ball('eye_180d0b',(i*.282,-1.399,3.34),(.171,.075,.094),-i*.39)
    ball('glow_ff4d0c',(i*.269,-1.454,3.337),(.108,.043,.04),-i*.38)
    ball('glow_ffe899',(i*.255,-1.492,3.34),(.019,.009,.031))
    for j in range(5):
        x=i*(.036+j*.069)
        y=-1.557+(x*x)*.73
        tube(bone,[(x,y,2.978,.049),(x,y-.012,2.917,.036),(x+i*.007,y-.02,2.858+rand(-.024,.02),0)])
        tube(bone,[(x,y,2.776,.04),(x,y-.021,2.875+rand(-.018,.012),0)])
    tusk(bone,[(i*.363,-1.384,2.706,.097),(i*.436,-1.513,2.837,.078),(i*.467,-1.562,3.074,.034),(i*.447,-1.56,3.146,0)],.01)
    tusk(horn,[(i*.4,-.942,3.522,.247),(i*.799,-.828,3.701,.193),(i*1.002,-.632,3.992,.121),(i*.925,-.617,4.246,.069),(i*.761,-.763,4.415,0)],.113)
    tusk(horn,[(i*.55,-.93,3.266,.12),(i*.831,-.724,3.343,.071),(i*1.036,-.573,3.495,0)])
    for j in range(6):
        x=i*(.065+.089*j)
        tusk(horn,[(x,-.72,3.58,.09),(x,-.55,3.817,.08),(x,-.383,3.938-j*.044,0)])
    for j in range(4):
        x=i*(.17+j*.16)
        tube('hide_623832',[(x,-.819,2.68,.011),(x+i*.071,-.795,2.785,.018),(x+i*.163,-.59,2.91,.004)])
for i in (-1,1):
    for j in range(4):
        x=i*(.04+.111*j)
        tusk('hide_603d32',[(x,-1.465+.069*j,3.426+.038*j,.017),(x+i*.038,-1.397+.057*j,3.55+.055*j,.039),(x+i*.101,-1.207+.056*j,3.715,.013)])
    for j in range(7):
        x=i*(.57+.015*j)
        tusk('leather_42241d',[(x,-.86+j*.114,3.208,.09),(x+i*.12,-.787+j*.114,3.245,.083),(x+i*.241,-.577+j*.114,3.219,0)])
for j in range(3):
    z=3.566+.091*j
    tusk(horn,[(0,-1.373+.142*j,z,.067),(0,-1.302+.151*j,z+.083,.055),(0,-1.171+.135*j,z+.142,0)])
merge(main)
for i,side in [(-1,'L'),(1,'R')]:
    tube(hide,[(i*.39,0,1.359,.367),(i*.721,-.256,.793,.29),(i*.662,.164,.463,.149),(i*.702,-.011,.236,.139)])
    ball(hide,(i*.569,-.123,1.127),(.346,.398,.532),-i*.55)
    ball(hide,(i*.731,-.269,.807),(.264,.319,.244))
    ball(hide,(i*.706,.036,.63),(.216,.298,.206))
    leg=finish('Leg'+side,(i*.426,0,1.344),.035)
    for d in [-1,1]:
        form(horn,[(i*.695+d*.135,-.126,.01,.136,.342),(i*.695+d*.128,-.112,.076,.141,.323),(i*.699+d*.09,-.019,.241,.12,.221),(i*.702+d*.066,0,.324,.092,.138)],16,.026)
    for j in range(3):
        z=.335+.084*j
        form(black,[(i*.687,.09,z,.203,.217),(i*.687,.09,z+.046,.216,.24)])
    for j in range(5):
        x=i*(.64+.045*j)
        tusk('hide_54332d',[(x,-.512,.782,.023),(x,-.536,.901,.041),(x,-.41,1.17,.001)])
    merge(leg)
    ball(hide,(i*1.064,-.016,2.744),(.543,.571,.539))
    ball(hide,(i*1.336,-.143,2.299),(.429,.481,.58),-i*.44)
    ball(hide,(i*1.305,-.344,2.332),(.357,.359,.433),-i*.37)
    tube(hide,[(i*1.455,.006,2.046,.29),(i*1.595,-.411,1.813,.413),(i*1.636,-.945,1.625,.252)])
    ball(hide,(i*1.612,-.39,1.882),(.396,.476,.361))
    ball(hide,(i*1.633,-1.04,1.571),(.392,.361,.288))
    for j in range(4):
        x=i*(1.37+j*.181)
        tube(hide,[(x,-1.115,1.62,.124),(x,-1.369,1.598,.13),(x,-1.493,1.46,.104),(x,-1.503,1.35,.079)])
    tube(hide,[(i*1.399,-.986,1.536,.173),(i*1.197,-1.191,1.387,.129),(i*1.24,-1.35,1.294,.082)])
    arm=finish('Arm'+side,(i*1.08,0,2.705),.029)
    for j in range(4):
        x=i*(1.37+j*.181)
        tusk(bone,[(x,-1.492,1.428,.089),(x,-1.568,1.301,.061),(x,-1.539,1.144,0)],.02)
        for k in range(2):
            z=2.891-.184*k
            x=i*(1.01+.15*j)
            tusk(horn,[(x,-.157+.25*k,z,.143),(x+i*.149,-.098+.25*k,z+.254,.084),(x+i*.301,.063+.25*k,z+.542-j*.082,0)])
    for j in range(3):
        tube(brass if j==1 else black,[(i*1.629,-.67-j*.085,1.73-j*.031,.366-j*.027),(i*1.632,-.738-j*.085,1.701-j*.031,.354-j*.025)])
    for j in range(4):
        x=i*(1.485+j*.096)
        tube('hide_663d37',[(x,-.884,1.892,.02),(x+i*.04,-.631,2.123,.028),(x-i*.05,-.293,2.254,.008)])
    for j in range(3):
        x=i*(1.64+.021*j)
        tusk(horn,[(x,-.012,2.065+j*.28,.123),(x+i*.159,.066,2.253+j*.28,.09),(x+i*.307,.262,2.37+j*.28,0)])
    merge(arm)
    origin=(i*.554,.349,2.619)
    apex=(i*1.969,.734,4.6)
    tusk(hide,[(*origin,.206),(i*1.228,.659,3.53,.155),(*apex,.113),(i*2.616,.819,3.81,.119),(i*3.342,.535,1.455,.012)])
    tusk(horn,[(*apex,.127),(i*2.008,.729,4.799,.069),(i*2.006,.648,5.102,0)])
    ends=[origin,(i*1.587,1.081,1.951),(i*2.365,.991,1.579),(i*3.342,.535,1.455),(i*2.616,.819,3.81)]
    for k,end in enumerate(ends):
        tube(hide,[(*apex,.106),(*end,.025)])
        if not k:continue
        rows=[]
        for j in range(19):
            t=.002+j*.998/18
            row=[]
            for index in range(15):
                u=index/14
                p=V(apex).lerp(V(ends[k-1]).lerp(V(end),u),t)
                p.z+=.323*sin(u*pi)*t**5
                p.y+=.282*sin(u*pi)*sin(t*2.6)+.023*sin(u*22)*t
                row.append(p)
            rows.append(row)
        strips(rows,'hide_542126',False,False)
        for col in (3,6,10):
            tube('hide_632923',[(*r[col],.019*(1-j/19)) for j,r in enumerate(rows)],6)
    finish('Wing'+side,origin)
export('brute')

def polar(a,r,z):
    return (r*cos(a),r*sin(a),z)

def rock(pos,w,d,h,detail=8):
    rows=[]
    phase=rand(0,tau)
    col=random.choice(['basalt_635e55','basalt_4a4946','basalt_4e5154','basalt_645d53'])
    for k in range(detail):
        t=k/(detail-1)
        radius=min(1.,.25+t*4, .16+(1-t)*4)
        row=[]
        for j in range(detail+2):
            a=phase+j*tau/(detail+2)
            point=V((cos(a)*radius,sin(a)*radius,t))
            r=1+noise.fractal(point*1.34+V(pos),.83,2,4)*.27
            row.append((pos[0]+w*(point.x*r+t*.27*cos(phase)),pos[1]+d*(point.y*r+t*.27*sin(phase)),pos[2]+h*(t+.08*(r-1)+.044*noise.noise(point*4))))
        rows.append(row)
    strips(rows,col)

surface([(-26,-26,-.012),(26,-26,-.012),(26,26,-.012),(-26,26,-.012)],[(0,1,2,3)],'shale_78726b')
finish('Basin')
for j in range(58):
    a=j*tau/58
    front=sin(a)<-.16
    if not front:
        h=rand(7,13)
        rock(polar(a,16.45,-1),rand(1.33,2.86),rand(1.56,2.8),h,17)
        for k in range(3):
            p=polar(a+rand(-.083,.083),rand(13.9,15.57),-.52)
            rock(p,rand(.6,1.48),rand(.85,1.56),rand(1.76,7.13),12)
            x,y,z=p
            tube('basalt_534a3e',[(x,y,rand(4,7),.024),(x,y,8,.36),(x,y,10,1.16)],8,.18)
    for k in range(7):
        r=rand(.25,1.09)
        rock(polar(a+rand(-.069,.069),rand(12.78,14.12),-.29),r,r*.88,r*rand(.56,1.02 if front else 2.26),7)
    if j%4==0:
        x,y,z=polar(a,12.85,0)
        for k in range(10):
            length=rand(.4,.95 if front else 2.05)
            dx,dy=rand(-.63,.63),rand(-.59,.59)
            c=random.choice(['quartz_48bcb8','quartz_408691','quartz_52abb3'])
            tube(c,[(x+dx,y+dy,-.2,.139),(x+dx*1.6,y+dy*1.6,length*.81,.124),(x+dx*1.8,y+dy*1.8,length,.003)],6)
    if j%8==7:finish('Cavern'+str(j),rough=1)
finish('Stone',rough=1)
for j in range(135):
    x,y,_=polar(rand(0,tau),rand(5.67,12.09),0)
    for k in range(9):
        r=rand(.021,.155)*(1 if x*x+y*y>94 else .56)
        rock((x+rand(-.64,.64),y+rand(-.64,.64),-.033),r,r*.74,r*.85,4)
finish('Gravel',rough=1)
export('cave')
