import bpy, os, math, random
from math import sin,cos,pi,tau
from mathutils import Vector
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(81)
mats={}
parts=[]
ink='171528'
white='fff7df'
gold='f6b954'
def mat(c):
    if c not in mats:
        m=bpy.data.materials.new(c)
        m.use_nodes=True
        p=m.node_tree.nodes['Principled BSDF']
        rgba=tuple((int(c[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
        p.inputs['Base Color'].default_value=rgba
        p.inputs['Roughness'].default_value=.67
        if c.endswith('+'):
            p.inputs['Emission Color'].default_value=rgba
            p.inputs['Emission Strength'].default_value=1.5
        mats[c]=m
    return mats[c]
def add(c,smooth=False):
    o=bpy.context.object
    o.data.materials.append(mat(c))
    for p in o.data.polygons:p.use_smooth=smooth
    parts.append(o)
    return o
def ball(p,s,c):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=p)
    o=add(c,True)
    o.scale=s
    return o
def rod(a,b,r,t,c,n=10,smooth=True):
    d=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=t,depth=d.length,location=Vector(a)+d/2)
    o=add(c,smooth)
    o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    return o
def path(c,*pts):
    for a,b in zip(pts,pts[1:]):rod(a[:3],b[:3],a[3],b[3],c)
def ring(p,r,w,c):
    bpy.ops.mesh.primitive_torus_add(location=p,major_radius=r,minor_radius=w,major_segments=64,minor_segments=6)
    return add(c,True)
def face(verts,c):
    mesh=bpy.data.meshes.new('facet')
    mesh.from_pydata(verts,[],[list(range(len(verts)))])
    o=bpy.data.objects.new('facet',mesh)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o
    add(c)
    mat(c).use_backface_culling=False
def finish(name,p=(0,0,0)):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    bpy.context.scene.cursor.location=p
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    bpy.context.object.name=name
    parts.clear()
def export(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(name+'.blend'),compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath('../game/'+name+'.glb'),export_format='GLB')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
# Local front points toward negative Y
skin='c4875b'
for i,side in [(-1,'L'),(1,'R')]:
    x=i*.145
    rod((x,0,.65),(x*1.36,0,.17),.145,.091,'383249')
    ball((x*1.36,-.057,.126),(.127,.19,.125),ink)
    for z in (.26,.32):rod((x*1.3,0,z),(x*1.3,0,z+.034),.116,.116,'685566')
    finish('Leg'+side,(x,0,.63))
    path('504563',(i*.26,0,1.01,.146),(i*.41,0,.82,.121),(i*.46,-.19,.69,.09))
    ball((i*.29,0,1),(.15,.18,.147),white)
    for j in range(3):rod((i*.42,-.02-j*.04,.82-j*.03),(i*.43,-.06-j*.04,.79-j*.03),.123,.124,'ded6ed')
    ball((i*.46,-.21,.69),(.115,.117,.124),ink)
    ring((i*.46,-.192,.77),.107,.018,gold)
    if i==1:
        x,y,z=.49,-.33,.69
        for j in range(4):
            a=j*pi/2+.36
            v=Vector((sin(a),0,cos(a)))
            q=Vector((x,y,z))
            sidevec=Vector((cos(a),0,-sin(a)))
            for d in [-1,1]:
                face([q,q+v*.344,q+v*.158+sidevec*d*.088],'ce2331' if d==1 else 'ebe5de')
        ring((x,y-.02,z),.072,.019,gold).rotation_euler.x=pi/2
    finish('Arm'+side,(i*.26,0,1.02))
    path('eee5ff',(i*.14,.15,1.17,.065),(i*.42,.56,1.04,.051),(i*.46,.95,.81,.039),(i*.73,1.28,.94,0))
    finish('Silk'+side,(i*.14,.15,1.17))
rod((0,0,.53),(0,0,1.12),.235,.307,ink)
for z in (.65,.88):
    rod((0,0,z),(0,0,z+.086),.292,.292,'62382e')
    for h in (0,.081):ring((0,0,z+h),.293,.01,gold)
    ball((0,-.299,z+.04),(.061,.023,.061),gold)
ring((0,0,1.136),.249,.095,white)
ball((0,0,1.63),(.613,.516,.57),skin)
ball((0,.08,1.795),(.665,.562,.596),ink)
for i in [-1,1]:
    ball((i*.586,-.09,1.55),(.103,.095,.166),skin)
    ring((i*.633,-.125,1.45),.069,.014,gold).rotation_euler.x=pi/2
    for j in range(4):
        rod((i*.35,.14,1.68+j*.136),(i*(.71-j*.04),.56,1.89+j*.16),.24,0,ink)
ball((-.238,-.454,1.59),(.178,.052,.135),white)
ball((-.231,-.507,1.59),(.094,.021,.117),'1373c9')
ball((-.23,-.527,1.611),(.055,.014,.083),'12214c')
ball((-.268,-.54,1.644),(.026,.012,.028),white)
rod((-.415,-.417,1.758),(-.041,-.537,1.672),.038,.026,ink)
ball((.227,-.484,1.59),(.199,.075,.188),ink)
rod((-.12,-.525,1.744),(.568,-.28,1.73),.034,.04,ink)
for i in [-1,1]:
    rod((.227+i*.071,-.56,1.66),(.227-i*.071,-.56,1.52),.015,.015,white)
rod((-.083,-.47,1.344),(.106,-.464,1.36),.014,.007,'592b28')
for j in range(6):
    z=1.895+j*.068
    path(['c87e52','ffbf63','ffe389','ffdc78','fff2b1','ffcd63'][j],
         (.44,-.24,1.92,.132),(.075,-.462+j*.057,z+.06,.181),(-.35,-.419+j*.066,z-.06,.137),(-.61,-.34+j*.066,z-.05,.078),(-.84+.035*j,-.23+j*.072,z+.066+j*.015,0))
for j in range(3):
    rod((.33+j*.066,-.19,1.97),(.27+j*.217,-.1,2.58-j*.17),.157,0,'ffe284')
finish('Body')
export('fox')
hide='693e40'
light='995e50'
for i,side in [(-1,'L'),(1,'R')]:
    path(hide,(i*.44,0,1.42,.43),(i*.85,-.31,.78,.318),(i*.67,.04,.283,.21))
    ball((i*.86,-.3,.8),(.32,.34,.32),hide)
    for j in [-1,1]:rod((i*.68+j*.141,-.123,.045),(i*.68+j*.103,0,.39),.222,.13,ink,7,False)
    finish('Leg'+side,(i*.44,0,1.42))
    ball((i*1.09,0,2.64),(.65,.616,.689),hide)
    ball((i*1.39,-.19,2.21),(.493,.52,.62),light)
    rod((i*1.48,-.21,1.96),(i*1.59,-.91,1.65),.507,.338,hide)
    ball((i*1.61,-1,1.62),(.476,.40,.383),hide)
    for j in range(4):
        x=i*(1.24+j*.234)
        ball((x,-1.29,1.54),(.157,.204,.21),light)
        rod((x,-1.4,1.55),(x,-1.68,1.388),.127,0,'ebccab')
    rod((i*1.32,-.14,2.91),(i*1.93,-.088,3.21),.189,0,ink)
    finish('Arm'+side,(i*1.08,0,2.66))
    a=(i*.64,.39,2.52)
    b=(i*1.93,.455,4.86)
    c=(i*2.58,.52,3.28)
    d=(i*2.92,.55,1.27)
    path('3d2329',(*a,.25),(*b,.066),(*c,.152),(*d,.013))
    for j,end in enumerate([a,(i*1.57,.67,2.01),(i*2.21,.72,1.72),d]):
        rod(b,end,.089,.034,'321e27')
        if j:
            mid=Vector(last).lerp(Vector(end),.5)+Vector((0,.12,.364))
            face([b,last,mid],'562838')
            face([b,mid,end],'432030')
        last=end
    finish('Wing'+side,a)
    ball((i*.532,-.4,2.59),(.71,.48,.525),light)
    for j in range(3):ball((i*.256,-.43,1.48+.303*j),(.29,.194,.266),'845047')
    path(ink,(i*.48,-.71,3.44,.22),(i*1,-.76,3.65,.165),(i*1.09,-.68,4,.103),(i*.74,-.57,4.295,0))
ball((0,0,2.36),(1.146,.743,.913),hide)
ball((0,0,1.65),(.753,.608,.81),hide)
ball((0,-.675,3.062),(.786,.725,.745),hide)
ball((0,-1.19,2.84),(.64,.429,.454),'b4795f')
ball((0,-1.566,2.78),(.473,.093,.225),'200f1c')
ball((0,-1.551,3.097),(.298,.14,.146),'48262a')
for i in [-1,1]:
    ball((i*.279,-1.337,3.35),(.168,.085,.09),'ff2509+')
    rod((i*.08,-1.433,3.354),(i*.598,-1.165,3.57),.093,.168,'422328')
    rod((i*.415,-1.58,2.69),(i*.47,-1.684,3.062),.105,0,white)
    ball((i*.127,-1.673,3.109),(.06,.038,.038),ink)
    for j in range(3):
        x=i*(.063+j*.117)
        rod((x,-1.646,2.936),(x,-1.683,2.77),.073,.017,white,6)
        rod((x,-1.636,2.626),(x,-1.678,2.74),.067,.016,white,6)
finish('Body')
export('brute')
rand=random.uniform
def at(a,r,h):return (r*cos(a),r*sin(a),h)
rod((0,0,-.6),(0,0,-.05),18,18,'17182b',96,False)
for j in range(11):
    count=6*(j+1)
    for k in range(count):
        a=(k+j*.37)*tau/count
        b=a+tau/count-.004
        r=j*1.31+.018
        s=r+1.288
        h=rand(-.026,0)
        face([at(a,r,h),at(a,s,h),at(b,s,h),at(b,r,h)],random.choice(['384055','323b52','343e54','30394b','333a50']))
for r in (2.3,2.43,6.56,10.94,11.15,12.1):
    ring((0,0,.006),r,.016,'52939c' if r<10 else '288995+')
for k in range(32):
    a=tau*k/32
    for r,w in [(11.55,.32),(6.56,.18)]:
        face([at(a,r-w,.013),at(a-.017,r,.013),at(a,r+w,.013),at(a+.017,r,.013)],'7ec6ce+')
    if k%4==0:
        for i in [1,-1]:
            face([at(a,5.85,.014),at(a+i*.126,3.41,.014),at(a,4.23,.014)],'506d82')
finish('Seal')
for j in range(56):
    a=tau*j/56
    front=sin(a)<-.17
    for k in range(3):
        r=rand(14,16)+k
        h=rand(5,12) if not front else rand(.18,1.1)
        rod(at(a,r,-1),at(a+.035,r+.89,h),rand(1.3,2.27),rand(.18,1.53),random.choice(['202037','272a46','161932','343455']),6,False)
        if not front:
            rod(at(a,r,10),at(a,r-1,rand(4,9)),1.3,0,'1c1e34',5,False)
    for k in range(4):
        x,y,z=at(a+rand(-.05,.05),rand(12.25,14),0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,location=(x,y,z))
        add(random.choice(['2c334a','434561','1e223d'])).scale=(rand(.39,1),rand(.4,1),rand(.24,.9))
    if j%3==0:
        for k in range(6):
            p=Vector(at(a+rand(-.062,.062),rand(12.6,13.4),-.3))
            h=rand(1,4.6) if not front else rand(.58,1.4)
            tip=p+Vector((rand(-.9,.9),rand(-.66,.66),h))
            mid=p.lerp(tip,.76)
            c=random.choice(['2660ae+','26b6cc+','6d50cc+'])
            rod(p,mid,h*.092,h*.113,c,5,False)
            rod(mid,tip,h*.113,0,'92faff+' if c[0]=='2' else 'b5a3ff+',5,False)
    if j%7==0:finish('Cliff'+str(j))
finish('Crags')
export('cave')
