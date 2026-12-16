"""Two static character maquettes, in one scale. Blender 4.3+."""
import os, sys, math, random
from pathlib import Path
import bpy
from mathutils import Vector as V
from math import sin, cos, pi, tau

root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
rng=random.Random(12)
swatches={}
groups={}
def pigment(name,hexcode,rough=.55,metal=0,shine=0,texture=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    bs=nodes.get('Principled BSDF')
    color=tuple((int(hexcode[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
    m.diffuse_color=color
    bs.inputs['Base Color'].default_value=color
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if shine:
        bs.inputs['Emission Color'].default_value=color
        bs.inputs['Emission Strength'].default_value=shine
    if texture:
        noise=nodes.new('ShaderNodeTexNoise')
        noise.location=(-490,-240)
        noise.inputs['Scale'].default_value=texture
        noise.inputs['Detail'].default_value=3.5
        bump=nodes.new('ShaderNodeBump')
        bump.location=(-220,-120)
        bump.inputs['Strength'].default_value=.23
        bump.inputs['Distance'].default_value=.024
        m.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        m.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    swatches[name]=m
    return m

hide=pigment('Chestnut','6e392a',.64,texture=92)
chest=pigment('Sienna','8c5140',.6,texture=80)
shadow=pigment('Umber','422227',.69,texture=80)
muzzle=pigment('Suede','b47759',.62,texture=100)
lip=pigment('Lip','91513b',.55)
crease=pigment('Crease','371b1b',.63)
mouth=pigment('Throat','200c15',.74)
gum=pigment('Gum','61202a',.5)
red=pigment('Tongue','b62636',.37)
ivory=pigment('Ivory','f9e6c9',.32)
horn=pigment('Antler','9b6d4e',.56,texture=65)
hornend=pigment('Dark keratin','61402e',.49,texture=47)
talon=pigment('Claw','292432',.32)
beard=pigment('Silver mane','ddd9cf',.56)
snow=pigment('Snow','fffbef',.49)
tuft=pigment('Grey tips','afa69e')
eye=pigment('Ember','fc4409',.29,shine=2)
iris=pigment('Fire','ffdf72',.28,shine=4)
iron=pigment('Iron','444352',.39,.54,texture=128)
metal=pigment('Pauldron','687687',.34,.52,texture=100)
edge=pigment('Rim','b9c5c9',.3,.59)
chain=pigment('Burnished pewter','87898b',.42,.43)
wing=pigment('Wine','481822',.65,texture=48)
spar=pigment('Wing bone','572a24',.55)
gold=pigment('Gilt','eaa74a',.31,.64)
pale=pigment('Gilt highlights','ffdd80',.27,.46)
gem=pigment('Garnet','b40421',.19,.24)
glint=pigment('Flash','ffedc1',.22,shine=.46)

def actor(name):
    global collection,master
    collection=bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    master=bpy.data.objects.new(name,None)
    collection.objects.link(master)
    groups[name]=master
    master.empty_display_size=.1
    return master

def part(label):
    global points,faces,indices,materials,title
    title=label
    points,faces,indices,materials=[],[],[],[]

def add(v,f,c):
    offset=len(points)
    points.extend(v)
    faces.extend([tuple(offset+j for j in face) for face in f])
    if c not in materials:materials.append(c)
    indices.extend([materials.index(c)]*len(f))

def build(origin=(0,0,0),flat=False):
    mesh=bpy.data.meshes.new(title)
    mesh.from_pydata([V(v)-V(origin) for v in points],[],faces)
    mesh.update()
    obj=bpy.data.objects.new(title,mesh)
    collection.objects.link(obj)
    obj.parent=master
    obj.location=origin
    for m in materials:mesh.materials.append(m)
    for tri,k in zip(mesh.polygons,indices):
        tri.material_index=k
        tri.use_smooth=not flat
    return obj

def skin(rows,c,caps=True,closed=True):
    w=len(rows[0])
    f=[]
    for j in range(len(rows)-1):
        for i in range(w if closed else w-1):
            a=j*w+i
            b=j*w+(i+1)%w
            f.append((a,b,b+w,a+w))
    if caps:
        f.extend([tuple(reversed(range(w))),tuple(range(w*(len(rows)-1),w*len(rows)))])
    add([v for r in rows for v in r],f,c)

def smooth(keys,steps):
    ans=[]
    for j in range(len(keys)-1):
        p,a,b,q=[keys[min(len(keys)-1,max(0,k))] for k in [j-1,j,j+1,j+2]]
        for k in range(steps):
            t=k/steps
            ans.append([.5*(2*x+(y-m)*t+(2*m-5*x+4*y-n)*t*t+(-m+3*x-3*y+n)*t*t*t) for m,x,y,n in zip(p,a,b,q)])
    return ans+[list(keys[-1])]

def loft(c,levels,n=32,steps=3):
    rows=[]
    for x,y,z,w,d in smooth(levels,steps):
        rows.append([(x+max(.0001,w)*cos(i*tau/n),y+max(.0001,d)*sin(i*tau/n),z) for i in range(n)])
    skin(rows,c)

def oval(c,p,s,tilt=0,n=28):
    rows=[]
    for j in range(n//2+1):
        b=(2*j/n-.5)*3.1414
        row=[]
        for k in range(n):
            a=k*tau/n
            x,y,z=s[0]*cos(a)*cos(b),s[1]*sin(a)*cos(b),s[2]*sin(b)
            row.append((p[0]+x*cos(tilt)-z*sin(tilt),p[1]+y,p[2]+x*sin(tilt)+z*cos(tilt)))
        rows.append(row)
    skin(rows,c)

def sweep(c,keys,n=14,steps=5,flute=0,aspect=1):
    rings=[]
    curve=smooth(keys,steps)
    xaxis=None
    for j,k in enumerate(curve):
        axis=(V(curve[min(j+1,len(curve)-1)][:3])-V(curve[max(0,j-1)][:3])).normalized()
        if xaxis is None:
            xaxis=V((0,1,0)) if abs(axis.y)<.93 else V((0,0,1))
        xaxis=(xaxis-axis*axis.dot(xaxis)).normalized()
        yaxis=axis.cross(xaxis)
        r=max(.00008,k[3])
        ring=[]
        for i in range(n):
            a=i*tau/n
            rad=r*(1+flute*(cos(9*a+.07*j)+.57*sin(15*a-.08*j)))
            ring.append(V(k[:3])+rad*(xaxis*(cos(a)*aspect)+yaxis*sin(a)))
        rings.append(ring)
    skin(rings,c)

def hoop(c,p,w,h,r,tilt=0):
    keys=[]
    for j in range(49):
        a=j*tau/48
        keys.append((p[0]+w*cos(a),p[1]+h*sin(a)*sin(tilt),p[2]+h*sin(a)*cos(tilt),r))
    sweep(c,keys,10,1)

def linked(c,pts,r):
    sweep(c,[(*p,r) for p in pts],10,3)

def crystal(c,p,w,d,h,sides=8):
    loft(c,[(p[0],p[1],p[2]+t*h,w*r,d*r) for t,r in [(-1,.003),(-.36,.83),(.22,1),(.7,.64),(1,.003)]],sides,1)

boss=actor('Barok')
part('Torso')
loft(hide,[(0,0,.97,.56,.54),(0,.1,1.23,1.27,.82),(0,.13,1.91,1.31,.87),
           (0,.05,2.77,1.72,.99),(0,0,3.58,2.22,1.25),(0,.01,4.03,1.91,1.08),(0,0,4.31,.57,.64)])
for i in [-1,1]:
    oval(chest,(i*.87,-.542,3.12),(1.07,.669,.861),i*.16)
    oval(hide,(i*.6,-.507,2.14),(.674,.473,.81),i*.19)
    for j in range(4):
        z=2.97-j*.32
        x=1.41-j*.077
        sweep(crease,[(i*x,-.74,z+.191,.015),(i*(x-.23),-1.069,z+.032,.135),(i*.72,-1.15,z,.128),(i*.432,-1.12,z+.057,.015)])
        sweep(ivory,[(i*x,-.923,z+.26,.006),(i*(x-.23),-1.237,z+.054,.112),(i*.72,-1.281,z+.01,.107),(i*.432,-1.243,z+.07,.002)],20,6,.012,.65)
loft(crease,[(0,0,1.15,1.24,.86),(0,0,1.54,1.39,.941),(0,0,1.679,1.37,.925)])
for z in [1.219,1.632]:hoop(chain,(0,0,z),1.375,.955,.034,pi/2)
for j in range(9):
    a=(j-4)*.349
    oval(chain,(1.382*sin(a),-.959*cos(a),1.421),(.069,.049,.067),n=14)
oval(iron,(0,-.97,1.42),(.356,.101,.287))
hoop(edge,(0,-1.052,1.42),.27,.198,.037)
oval(iron,(0,-1.073,1.42),(.212,.056,.143))
build()

for i,side in [(-1,'L'),(1,'R')]:
    part('Leg.'+side)
    sweep(hide,[(i*.765,.086,1.543,.521),(i*1.118,-.153,1.093,.631),(i*1.221,-.38,.833,.479),(i*1.091,-.06,.473,.324),(i*1.127,-.206,.299,.31)],24)
    oval(chest,(i*1.204,-.53,.948),(.463,.412,.415))
    for j in range(3):
        z=.36+.087*j
        hoop(iron if j==1 else chain,(i*1.099,-.147,z),.35+j*.022,.402+j*.026,.052,pi/2)
    for j in [-1,1]:
        x=i*1.144+j*.237
        loft(talon,[(x,-.385,.002,.221,.56),(x,-.393,.093,.261,.591),(x,-.298,.256,.232,.496),(x-j*.091,-.172,.411,.179,.347)],22)
    build((i*.832,0,1.43))
    part('Arm.'+side)
    sweep(hide,[(i*1.76,0,3.618,.577),(i*2.195,-.11,3.22,.748),(i*2.445,-.216,2.44,.62),(i*2.66,-.758,2.099,.714),(i*2.641,-1.298,1.766,.52)],28)
    oval(hide,(i*2.395,-.342,2.871),(.664,.646,.863),i*.241)
    oval(chest,(i*2.51,-.594,2.935),(.472,.44,.655),i*.21)
    for j in range(7):
        x=2.114+j*.119
        z=2.618+.18*abs(j-3)/3
        sweep(hide,[(i*x,-.888,z+.19,.123),(i*(x+.05),-.949,z,.115),(i*(x+.13),-.946,z-.205-rng.random()*.12,0)],12,3,.05,.61)
    oval(hide,(i*2.689,-.803,2.067),(.69,.823,.601))
    oval(chest,(i*2.703,-1.361,1.746),(.696,.54,.513))
    for j in range(3):
        x=2.282+.446*j
        z=1.714-.191*abs(j-1)
        oval(hide,(i*x,-1.654,z),(.302,.401,.371),-.27*i)
        oval(chest,(i*x,-1.904,z-.052),(.275,.241,.267))
        sweep(talon,[(i*x,-2.036,z-.059,.176),(i*(x-.029),-2.24,z-.155,.16),(i*(x-.064),-2.335,z-.361,.096),(i*(x-.152),-2.311,z-.539,0)],20,5,.024)
    oval(chest,(i*2.055,-1.521,1.882),(.32,.359,.31))
    sweep(talon,[(i*2.086,-1.73,1.857,.178),(i*1.892,-1.87,1.76,.143),(i*1.843,-1.909,1.54,0)])
    build((i*1.846,0,3.651))
    part('Pauldron.'+side)
    # Flared lamellar shell and raised silver rolled edges.
    for j in range(2):
        x=i*(1.858+j*.045)
        z=3.198+j*.386
        w=1.132-j*.105
        loft(iron if j else metal,[(x,-.092,z,w,1.29-j*.247),(x,-.056,z+.14,w+.008,1.308-j*.247),(x,.002,z+.581,w*.76,1.013-j*.161),(x,0,z+.717,.359,.531)],16,2)
        hoop(edge if not j else chain,(x,-.083,z+.032),w,1.306-j*.247,.096 if not j else .055,pi/2)
        for k in [-1,0,1]:
            a=k*.615
            linked(iron,[(x+i*sin(a)*w,-.108-cos(a)*(1.308-j*.247),z+.086),(x+i*sin(a)*w*.943,-.106-cos(a)*(1.229-j*.227),z+.284),(x+i*sin(a)*w*.774,-.066-cos(a)*(1.09-j*.215),z+.477)],.019)
    oval(metal,(i*1.882,.035,4.012),(.848,.846,.435))
    for j in range(5):
        a=(j-2)*.485
        oval(edge,(i*(1.9+sin(a)*.961),-.117-cos(a)*1.04,3.791),(.058,.058,.057),n=16)
    oval(iron,(i*2.203,-.305,4.263),(.399,.433,.208),-.28*i)
    sweep(edge,[(i*2.25,-.33,4.285,.227),(i*2.318,-.362,4.481,.191),(i*2.63,-.392,4.876,.002)],16)
    build((i*1.846,0,3.651))
    part('Wing.'+side)
    root_bone=(i*.678,.792,3.66)
    tip=(i*1.377,1.136,5.827)
    sweep(spar,[(*root_bone,.255),(i*.989,1.065,4.801,.183),(*tip,.193),(i*2.469,1.151,5.157,.149),(i*3.133,.915,4.421,.13),(i*3.715,.545,1.736,.016)],18)
    sweep(hornend,[(i*1.581,1.14,5.687,.198),(*tip,.215),(i*1.291,1.104,5.898,.165)],18)
    sweep(chain,[(i*1.361,1.088,5.846,.124),(i*1.076,1.042,5.969,.149),(i*.826,.998,5.94,.113),(i*.661,.908,5.768,0)],20,6,.034)
    ends=[root_bone,(i*1.852,1.32,2.537),(i*2.82,1.251,2.274),(i*3.715,.545,1.736),(i*3.133,.915,4.421),(i*2.469,1.151,5.157)]
    for k,end in enumerate(ends):
        sweep(spar,[(*tip,.118),(*end,.034)],14)
        if k==0:continue
        rows=[]
        for j in range(17):
            t=.004+.996*j/16
            row=[]
            for u in [n/16 for n in range(17)]:
                v=V(tip).lerp(V(ends[k-1]).lerp(V(end),u),t)
                v.z+=.332*sin(pi*u)*t**4 if k<4 else 0
                v.y+=.199*sin(pi*u)*sin(t*2.3)
                row.append(v)
            rows.append(row)
        skin(rows,wing,False,False)
    build(root_bone)

part('Crimson gorget')
oval(crease,(0,-1.216,2.254),(.422,.19,.427))
hoop(ivory,(0,-1.343,2.231),.339,.354,.074)
oval(gem,(0,-1.391,2.223),(.295,.142,.317))
oval(glint,(-.11,-1.517,2.314),(.053,.019,.062))
build()
part('Face')
loft(hide,[(0,-1.031,2.55,.321,.466),(0,-1.23,2.791,.77,.677),(0,-1.276,3.301,.959,.813),
           (0,-1.255,4.25,1.007,.858),(0,-1.132,4.733,.847,.729),(0,-1.08,5.008,.566,.58),(0,-1.07,5.142,.04,.09)],44)
oval(chest,(0,-1.753,4.656),(.336,.271,.456))
for i in [-1,1]:
    oval(hide,(i*.717,-1.672,3.735),(.342,.438,.683),i*.128)
    oval(shadow,(i*.404,-1.982,4.427),(.331,.157,.136),i*.31)
    oval(eye,(i*.434,-2.111,4.454),(.181,.045,.061),i*.36)
    oval(iris,(i*.441,-2.147,4.459),(.115,.021,.032),i*.36)
    sweep(lip,[(i*.117,-2.032,4.413,.026),(i*.173,-1.991,4.798,.079),(i*.35,-1.693,5.052,.003)])
    for j in range(7):
        a=-1.126+2.11*j/6
        sweep(tuft if j%2==0 else beard,[(i*.832,-1.645,3.834,.126),(i*(.982+.12*cos(a)),-1.709,3.865+.216*sin(a),.119),(i*(.988+.346*cos(a)),-1.775,3.853+.527*sin(a),0)],12,4,.049,.69)
    # Layered split ends on the swept eyebrows.
    for j in range(5):
        sweep(snow if j%2==0 else beard,[(i*.08,-2.199,4.411,.008),(i*.291,-2.159,4.55+j*.029,.072),
            (i*(.603+.036*j),-2.097,4.659+j*.038,.089-j*.006),(i*(1.001-.044*j),-1.992,4.794+j*.061,0)],16,6,.075,.62)
    sweep(snow,[(i*.074,-2.206,4.423,.003),(i*.274,-2.188,4.579,.06),(i*.468,-2.112,4.837,.063),(i*.464,-2.057,5.035,0)],14,5,.036)
    sweep(beard,[(i*.508,-2.093,4.689,.059),(i*.766,-2.035,4.856,.071),(i*.862,-1.978,5.122,0)],14,5,.048)
build((0,-1.14,3.774))
for i,side in [(-1,'L'),(1,'R')]:
    part('Horn.'+side)
    key=[(i*.79,-1.089,4.378,.451),(i*1.177,-1.178,4.271,.401),
         (i*1.736,-1.128,4.171,.312),(i*2.136,-1.071,4.27,.233),
         (i*2.219,-1.162,4.559,.18),(i*2.126,-1.301,4.873,.134),
         (i*1.879,-1.49,5.084,.087),(i*1.69,-1.642,5.063,.002)]
    profile=smooth(key,10)
    for j,line in enumerate(profile):
        line[3]*=1+.035*sin(j*1.35)
    sweep(horn,profile[:26],32,1,.026)
    sweep(hornend,profile[25:],32,1,.031)
    for j in range(3,61,4):
        r=profile[j][3]
        sweep(hornend if j<25 else shadow,[(*profile[j-1][:3],r*.985),(*profile[j][:3],r*1.042),(*profile[j+1][:3],r*.955)],24,2,.013)
    oval(shadow,(i*.883,-1.058,4.345),(.173,.51,.49),-i*.17)
    build((i*.851,-1.058,4.345))

part('Muzzle')
oval(mouth,(0,-1.963,3.115),(.813,.373,.698))
oval(gum,(0,-2.041,2.766),(.701,.326,.315))
oval(red,(0,-2.192,2.938),(.578,.177,.201),.12)
oval(hide,(0,-1.874,2.628),(.789,.57,.316))
oval(lip,(0,-2.273,2.598),(.73,.308,.185))
for i in [-1,1]:
    sweep(lip,[(i*.548,-2.429,2.598,.099),(i*.803,-2.233,2.716,.089),(i*.917,-1.929,3.144,.077),(i*.797,-2.018,3.588,.126)])
    oval(muzzle,(i*.266,-2.162,3.991),(.398,.379,.417),i*.151)
    oval(chest,(i*.188,-2.363,4.256),(.189,.18,.118),i*.127)
    oval(crease,(i*.191,-2.51,4.265),(.105,.044,.06),i*.171)
    for j in range(4):
        x=i*(.093+j*.185)
        y=-2.414+.474*x*x
        z=3.518+.202*x*x
        length=[.261,.308,.328,.401][j]
        r=.1 if j<3 else .127
        sweep(ivory,[(x,y,z+.086,r*.8),(x,y,z,r),(x-i*.011,y-.023,z-.152,r*.87),(x-i*.032,y+.004,z-length,.004)],18,5,.009)
        x=i*(.079+j*.164)
        y=-2.419+.356*x*x
        z=2.655+.211*x*x
        sweep(ivory,[(x,y,z-.051,.07),(x,y,z+.053,.093),(x-i*.014,y-.023,z+.176,.065),(x-i*.038,y-.031,z+.22+.037*j,.003)],16)
sweep(lip,[(-.843,-2.073,3.684,.065),(-.696,-2.367,3.759,.114),(-.429,-2.538,3.643,.102),(0,-2.582,3.575,.107),(.429,-2.538,3.643,.102),(.696,-2.367,3.759,.114),(.843,-2.073,3.684,.065)],22,7)
for j in range(-5,6):
    t=j/5
    sweep(beard if j%2==0 else snow,[(t*.112,-2.452,2.534,.047),(t*.214,-2.508,2.409,.089),(t*.321,-2.565,2.029+.246*abs(t)+.061*(j%2),0)],14,4,.056,.67)
build((0,-1.47,3.43))

# PLAYER
magus=actor('Starlight')
violet=pigment('Violet enamel','663ca4',.36,.23)
purple=pigment('Royal velvet','44205e',.61)
amethyst=pigment('Amethyst','ac64e6',.23,.33)
indigo=pigment('Indigo','26183f',.43)
midnight=pigment('Ink','181425',.47)
flame=pigment('Marigold','fb7a14',.47)
tangerine=pigment('Amber shade','c8410a',.57)
hair=pigment('Slate hair','514b61',.5)
silver=pigment('Moonstone','c8c4e1',.32,.14)
starlight=pigment('Stardust','fff4af',.22,shine=1.05)
skin_tone=pigment('Peach','f8bc94')
cheek=pigment('Blush','ec8e73')
blue=pigment('Iris','5141ac',.28)
def star(x,y,z,r):
    v=[(x,y-r*.31,z)]
    for k in range(8):
        a=k*pi/4
        s=r*(.31 if k%2 else 1)
        v.append((x+cos(a)*s,y,z+1.23*sin(a)*s))
    add(v,[(0,1+j,1+(j+1)%8) for j in range(8)],starlight)
part('Boots and tunic')
for i in [-1,1]:
    x=i*.046
    oval(midnight,(x,-.004,.087),(.042,.041,.078),-i*.09)
    oval(indigo,(x*1.14,-.017,.033),(.049,.067,.033))
    hoop(gold,(x*1.12,-.016,.026),.047,.065,.003,pi/2)
    hoop(amethyst,(x*1.06,0,.068),.045,.043,.008,pi/2)
    star(x,-.064,.041,.01)
loft(purple,[(0,0,.096,.124,.103),(0,0,.132,.118,.093),(0,0,.196,.082,.068),(0,0,.256,.114,.087),(0,0,.282,.061,.058)])
hoop(gold,(0,0,.102),.124,.102,.006,pi/2)
hoop(pale,(0,0,.115),.12,.1,.002,pi/2)
loft(midnight,[(0,0,.155,.106,.087),(0,0,.186,.098,.077)])
oval(gold,(0,-.084,.167),(.028,.011,.022))
crystal(amethyst,(0,-.094,.167),.018,.01,.022)
for i in [-1,1]:
    linked(gold,[(i*.042,-.082,.244),(i*.006,-.086,.214),(i*.018,-.08,.189)],.004)
    oval(silver,(i*.06,-.058,.261),(.063,.042,.037))
    sweep(violet,[(i*.087,0,.244,.042),(i*.129,-.031,.213,.042),(i*.156,-.057,.18,.056)])
    sweep(gold,[(i*.148,-.052,.19,.056),(i*.156,-.059,.179,.055)],16,2)
    oval(skin_tone,(i*.168,-.076,.164),(.033,.031,.036))
    oval(skin_tone,(i*.155,-.097,.173),(.016,.015,.018))
star(0,-.112,.238,.024)
build()
part('Face and bangs')
oval(hair,(0,.018,.373),(.18,.151,.168),n=46)
oval(skin_tone,(0,-.046,.369),(.159,.137,.137),n=50)
for i in [-1,1]:
    x=i*.061
    oval(skin_tone,(i*.152,-.033,.355),(.026,.026,.041))
    hoop(gold,(i*.159,-.078,.323),.014,.019,.004)
    crystal(amethyst,(i*.16,-.083,.29),.011,.009,.019)
    oval(midnight,(x,-.172,.36),(.028,.009,.041))
    oval(blue,(x,-.179,.354),(.022,.005,.032))
    oval(midnight,(x,-.183,.365),(.014,.004,.024))
    oval(snow,(x-.008,-.187,.378),(.008,.003,.009),n=16)
    oval(starlight,(x+.006,-.185,.34),(.004,.002,.004),n=12)
    oval(cheek,(i*.095,-.156,.322),(.021,.004,.008))
    sweep(midnight,[(i*.027,-.177,.389,.002),(i*.061,-.179,.402,.006),(i*.097,-.162,.401,.002)])
    for j in range(4):
        x=.101+.021*j
        sweep(hair if j%2==0 else iron,[(i*(x-.01),-.036,.47,.044),(i*x,-.10+j*.027,.396,.044),
              (i*(x+.014),-.119+j*.03,.343,.034),(i*(x+.045),-.109+j*.037,.308-.012*j,0)],14,5,0,.75)
    for j in range(4):
        x=i*(.081+.025*j)
        sweep(hair,[(x,.059,.421,.046),(x,.099,.314,.038),(x*1.27,.106,.248-.01*(j%2),0)])
linked(crease,[(-.017,-.175,.316),(.001,-.177,.311),(.019,-.175,.317)],.002)
for j in range(6):
    x=-.132+.042*j
    sweep([hair,iron,hair,iron,hair,hair][j],[(x+.062,-.112,.465,.033),(x+.041,-.153,.45,.038),(x,-.178,.394+.006*abs(j-2),0)],18,6,0,.58)
    sweep(silver,[(x+.058,-.158,.467,.001),(x+.035,-.18,.438,.003),(x+.017,-.184,.417,0)],10)
build((0,0,.372))

part('Crooked hat')
# Turned-up brim, velvet band, bent cone and a bell.
loft(flame,[(0,0,.448,.235,.198),(0,0,.471,.196,.171),(0,0,.521,.15,.133),(-.019,0,.563,.115,.097),(-.051,.01,.654,.073,.069),(-.105,.012,.699,.038,.044),(-.15,.009,.716,.018,.019),(-.19,.004,.693,.0001,.002)],42)
for h,r,c in [(0,.012,tangerine),(.008,.005,pale)]:
    pts=[]
    for j in range(65):
        a=j*tau/64
        pts.append((.251*cos(a),.204*sin(a),.443+.023*cos(a*2)+h,.0+r))
    sweep(c,pts,12,1)
rows=[]
for k in range(6):
    t=k/5
    rows.append([((.128+.122*t)*cos(a*tau/48),(.116+.089*t)*sin(a*tau/48),.467-.024*t+.023*cos(2*a*tau/48)*t) for a in range(48)])
skin(rows,flame,False)
loft(midnight,[(0,0,.466,.212,.182),(-.004,0,.484,.19,.164),(-.007,0,.532,.147,.138)])
hoop(gold,(0,0,.47),.212,.181,.004,pi/2)
hoop(gold,(-.007,0,.535),.146,.134,.004,pi/2)
oval(gold,(-.031,-.171,.495),(.039,.012,.039))
oval(amethyst,(-.031,-.184,.495),(.028,.008,.028))
star(-.031,-.194,.495,.019)
for j in [-2,-1,1,2]:
    star(j*.063-.027,-.168+.008*j*j,.497,.008)
sweep(gold,[(-.18,0,.699,.003),(-.188,0,.654,.003)])
oval(pale,(-.188,0,.646),(.016,.016,.016))
star(-.066,-.073,.63,.019)
build((0,0,.45)).location.z+=.062
for i,side in [(-1,'L'),(1,'R')]:
    part('Constellation.'+side)
    # A scalloped fan with a gilded leading edge and constellations.
    contour=[(.066,.228),(.17,.462),(.316,.538),(.465,.595),(.428,.426),(.473,.36),(.36,.298),(.339,.189),(.225,.21),(.126,.124)]
    border=[(i*x,.129+.108*x,z) for x,z in contour]
    hub=(i*.274,.083,.348)
    for j in range(len(border)):
        add([hub,border[j],border[(j+1)%len(border)]],[(0,1,2)],violet if j%2 else purple)
    linked(gold,border+border[:2],.009)
    linked(pale,[(i*.109,.089,.202),(i*.27,.077,.351),(i*.409,.128,.527)],.004)
    for j in [2,3,5,7,9]:
        x,y,z=border[j]
        oval(gold,(x,y,z),(.019,.016,.019))
        oval(amethyst,(x,y-.013,z),(.012,.007,.012))
    for x,z,r in [(.371,.466,.031),(.305,.304,.027),(.229,.32,.011),(.283,.437,.016),(.389,.37,.009),(.348,.416,.007),(.366,.305,.007),(.299,.395,.012)]:
        star(i*x,.067,z,r)
    build((i*.083,.11,.25))
def prepare():
    scene.render.engine='CYCLES'
    bpy.context.preferences.filepaths.save_version=0
    scene.cycles.samples=int(os.getenv('SAMPLES',12))
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=2
    scene.render.resolution_percentage=int(os.getenv('SIZE',100))
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world=bpy.data.worlds.new('Sky')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.13,.163,.23,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.57
    bpy.ops.mesh.primitive_plane_add(size=400,location=(0,0,-.006))
    floor=bpy.context.object
    floor.name='Slate'
    floor.data.materials.append(pigment('Studio','374455',.83))
    bpy.ops.object.camera_add()
    scene.camera=bpy.context.object
    scene.camera.data.type='ORTHO'
    for name,position,power,size,color in [
        ('Window',(-5,-6,9),1270,5.2,(1,.83,.69)),('Bounce',(5,-6,5),670,4,(.63,.79,1.0)),
        ('Frost',(2.5,4,8),1750,3.8,(.55,.77,1)),('Edge',(-6,2,5),820,3,(1,.55,.3))]:
        data=bpy.data.lights.new(name,'AREA')
        data.energy=power
        data.shape='DISK'
        data.size=size
        data.color=color
        obj=bpy.data.objects.new(name,data)
        scene.collection.objects.link(obj)
        obj.location=position
        obj.rotation_euler=(V((0,0,2.6))-V(position)).to_track_quat('-Z','Y').to_euler()

def frame(name,p,axis,w,width,height):
    cam=scene.camera
    cam.location=V(p)+V(axis)
    cam.rotation_euler=(-V(axis)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=w
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.filepath=str(root/(name+'.png'))
    oidn=os.getenv('OIDN')
    if oidn:
        render_filtered(oidn,name)
    else:
        bpy.ops.render.render(write_still=True)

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


def solo(target):
    for ob in (boss,magus):
        for mesh in ob.children:mesh.hide_render=ob!=target
        ob.location=(0,0,0)
        ob.rotation_euler.z=0

def export_selection(actor,filename):
    bpy.ops.object.select_all(action='DESELECT')
    for mesh in [actor,*actor.children]:
        mesh.select_set(True)
    bpy.context.view_layer.objects.active=actor
    bpy.ops.export_scene.gltf(filepath=str(root/filename),export_format='GLB',use_selection=True)

# Keep the two files in the same physical units, with their origins at the floor.
units=2.25
for actor in (boss,magus):
    actor.scale=(units,)*3
    export_selection(actor,actor.name+'.glb')
    actor.scale=(1,1,1)
prepare()
solo(magus)
magus.scale=(5,5,5)
frame('Player',(0,0,1.96),(3,-19,3.4),5.65,1200,1050)
solo(boss)
magus.scale=(1,1,1)
frame('Barok',(0,0,2.99),(8.3,-19,4.37),9.65,1440,1120)
for obj in magus.children:obj.hide_render=False
magus.location=(3.98,-1.48,0)
magus.rotation_euler.z=-.31
boss.rotation_euler.z=-.19
frame('Scale',(.46,0,3.00),(0,-21,3.7),9.92,1760,1320)

# Save the inspection scene in metres, with an orthographic comparison camera.
for obj in scene.objects:
    if obj.parent:continue
    obj.location*=units
    if obj.type=='LIGHT':
        obj.data.energy*=units**2
        obj.data.size*=units
    elif obj.type=='CAMERA':
        obj.data.ortho_scale*=units
    elif obj.type=='EMPTY':
        obj.scale=(units,)*3
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT')
scene.render.filepath='//Scale.png'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Guardians.blend'),compress=True)
