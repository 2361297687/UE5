"""Blender 4.3 player modeling and rig build."""
from mathutils import Matrix as M
from math import radians
import numpy as np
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

scene.render.fps=30
bpy.context.preferences.filepaths.save_version=0
hero=actor('FX')
skin_tone=pigment('Honey','c58659',.52)
warm=pigment('Umber','8b4d39')
shadow=pigment('Contour','421f25')
night=pigment('Obsidian','100e18',.36)
ink=pigment('Onyx','211d29',.37)
coal=pigment('Steel blue','344357',.34,.52)
metal=pigment('Titanium','8196ac',.29,.78)
brass=pigment('Antique gold','d89a49',.31,.73)
lightgold=pigment('Gilt edges','ffdc89',.26,.64)
linen=pigment('Porcelain','f2ebe1',.66)
fold=pigment('Ash','aaa5b4',.58)
boot=pigment('Leather','261d29',.51)
suit=pigment('Canvas','242536',.66)
brown=pigment('Belt','593238',.48)
red=pigment('Crimson enamel','c0182c',.29,.37)
ember=pigment('Core','ff5b21',.24,.24,2.8)
aqua=pigment('Pilot','1adaeb',.29,.25,2.25)
white=pigment('Catchlight','fffced',.28,0,.29)
blue=pigment('Sapphire','175fb2',.23)
deep=pigment('Iris','142b62',.26)
butter=pigment('Pale gold','ffdf88',.38)
ochre=pigment('Sunset','de8740',.43)
highlight=pigment('Sunlit','fff3b9',.36)
tan=pigment('Champagne','ffc864',.4)
# Recover tangent normals from the same packed surface maps as the game.
def grain(source,mats,strength):
    src=bpy.data.images.load(str(root.parents[1]/'game'/(source+'.png')))
    src.colorspace_settings.name='Non-Color'
    w,h=src.size
    pixels=np.array(src.pixels[:],dtype=np.float32).reshape(-1,4)
    pixels[:,2]=.5+.5*np.sqrt(np.maximum(0,1-((pixels[:,:2]*2-1)**2).sum(1)))
    pixels[:,3]=1
    normal=bpy.data.images.new(source+' relief',width=w,height=h,alpha=False)
    normal.colorspace_settings.name='Non-Color'
    normal.pixels.foreach_set(pixels.ravel())
    normal.pack()
    bpy.data.images.remove(src)
    for m in mats:
        nodes=m.node_tree.nodes
        wire=m.node_tree.links.new
        tex=nodes.new('ShaderNodeTexImage')
        tex.image=normal
        tex.location=(-610,0)
        bump=nodes.new('ShaderNodeNormalMap')
        bump.location=(-280,0)
        bump.inputs['Strength'].default_value=strength
        wire(tex.outputs[0],bump.inputs['Color'])
        wire(bump.outputs[0],nodes['Principled BSDF'].inputs['Normal'])
grain('linen',[linen,fold,suit],.46)
grain('leather',[brown,boot],.54)
grain('alloy',[coal,metal,brass,red],.63)
def plate(mat,poly,d=.006):
    # Extrusion toward the back, points ordered counterclockwise on the front.
    coords=[V(p) for p in poly]
    if sum(a.x*b.z-a.z*b.x for a,b in zip(coords,coords[1:]+coords[:1]))<0:
        coords.reverse()
    n=len(poly)
    sides=[(j,n+j,n+(j+1)%n,(j+1)%n) for j in range(n)]
    add(coords+[v+V((0,d,0)) for v in coords],[tuple(range(n)),tuple(reversed(range(n,n*2)))]+sides,mat)
def faceplate(mat,y,outline,d=.006):
    plate(mat,[(x,y,z) for x,z in outline],d)
def box(mat,x,y,z,w,h,d=.01):
    faceplate(mat,y,[(x-w,z-h),(x+w,z-h),(x+w,z+h),(x-w,z+h)],d)
def stud(mat,p,r):
    oval(mat,p,(r,r*.65,r),n=12)
def band(mat,x,y,z,w,h,r):
    hoop(mat,(x,y,z),w,h,r,pi/2)
def finish(flat=False):
    return build(flat=flat)

part('Head')
loft(skin_tone,[(0,-.014,1.049,.024,.045),(0,-.033,1.074,.126,.148),
    (0,-.015,1.125,.216,.198),(0,0,1.219,.278,.238),(0,.005,1.361,.289,.25),
    (0,.012,1.49,.263,.226),(0,.03,1.585,.158,.145),(0,.04,1.622,.025,.026)],52,4)
for s in (-1,1):
    oval(skin_tone,(s*.277,-.016,1.219),(.054,.061,.082),s*.19)
    oval(warm,(s*.293,-.064,1.221),(.029,.019,.049),s*.21)
    linked(skin_tone,[(s*.297,-.082,1.192),(s*.28,-.085,1.217),(s*.297,-.084,1.239)],.008)
    stud(lightgold,(s*.296,-.063,1.166),.014)
    hoop(brass,(s*.312,-.047,1.165),.023,.032,.006)
    for j in range(3):
        stud(lightgold,(s*.324,-.047,1.214-j*.016),.006)
eye_begin=len(points)
# Tapered upper lid, iridescent iris and lower rim.
oval(shadow,(-.127,-.216,1.254),(.107,.026,.074),-.17)
oval(white,(-.125,-.22,1.251),(.1,.027,.067),-.17)
for c,x,y,z,w,h in [(deep,-.118,-.243,1.253,.06,.065),(blue,-.117,-.249,1.25,.052,.057),
                      (night,-.116,-.257,1.264,.034,.041),(aqua,-.119,-.257,1.212,.029,.011),
                      (white,-.141,-.266,1.277,.014,.016),(white,-.096,-.267,1.235,.007,.007)]:
    oval(c,(x,y,z),(w,.009,h),-.13,n=24)
sweep(night,[(-.24,-.208,1.333,.001),(-.203,-.241,1.319,.015),(-.117,-.267,1.307,.018),(-.028,-.254,1.271,.006)],16)
eye_end=len(points)
sweep(ink,[(-.226,-.172,1.376,0),(-.161,-.228,1.359,.018),(-.064,-.254,1.329,.016),(-.027,-.25,1.303,.001)])
sweep(shadow,[(-.067,-.212,1.131,.001),(-.042,-.22,1.127,.005),(.02,-.222,1.13,.005),(.083,-.204,1.147,.001)])
oval(skin_tone,(-.001,-.232,1.193),(.017,.012,.013),n=16)
# Eyepatch, gunmetal piping, white diamond and leather straps.
for s in (-1,1):
    linked(boot,[(.043,-.254,1.29),(s*.14,-.218,1.316),(s*.254,-.137,1.325),(s*.292,-.032,1.306)],.015)
patch=[(.027,-.257,1.303),(.066,-.257,1.32),(.229,-.192,1.34),(.232,-.191,1.233),
       (.169,-.234,1.166),(.094,-.262,1.161),(.036,-.267,1.19)]
plate(boot,patch,.028)
linked(metal,patch+patch[:1],.009)
for x,y,z in patch[:3]:
    stud(brass,(x,y-.007,z),.012)
for x,z,r in [(.124,1.245,.037),(.087,1.265,.011),(.162,1.221,.009)]:
    shape=[(x,z+r*1.2),(x+.32*r,z+.32*r),(x+r,z),(x+.32*r,z-.32*r),(x,z-1.2*r),(x-.32*r,z-.32*r),(x-r,z),(x-.32*r,z+.32*r)]
    plate(white,[(u,-.288+(u-.07)*.33,v) for u,v in shape],.004)
stud(aqua,(.124,-.277,1.245),.009)
finish()

part('Hair')
oval(night,(0,.074,1.433),(.321,.28,.268))
for s in (-1,1):
    sweep(ink,[(s*.245,0,1.498,.079),(s*.265,-.073,1.384,.048),(s*.256,-.115,1.209,.002)])
    for j in range(6):
        x=s*(.032+j*.045)
        sweep(ink if j%2 else night,[(x,.03,1.483,.066),(x,.223,1.426,.08),
            (x*1.08,.276,1.326,.05),(x*1.13,.227,1.146+.041*(j%3),.001)],16,5,.026)
for j in range(8):
    y=-.125+.049*j
    z=1.395+.035*j
    sweep([night,ink,night][j%3],[(.155,y,z+.025,.067),(-.064,y,z,.113),
          (-.232,y+.042,z-.014,.089),(-.413+.015*j,y+.143,z+.053,.001)],20,5,.025)
for j in range(6):
    x=-.213+j*.092
    sweep(ink if j%2 else night,[(x,0,1.535,.083),(x+.037,.075,1.633,.071),
          (x-.066,.171,1.735-.013*abs(j-2),0)],20,5,.025)
# Layered, broad, side-swept fringe. Each lock has its own raised highlight.
locks=[
    [( .16,-.183,1.551,.041),(.032,-.243,1.438,.082),(-.108,-.248,1.369,.041),(-.272,-.193,1.377,0)],
    [(.154,-.167,1.562,.062),(.014,-.263,1.485,.091),(-.191,-.239,1.419,.06),(-.354,-.116,1.459,0)],
    [(.127,-.166,1.58,.069),(-.006,-.244,1.557,.087),(-.181,-.222,1.518,.078),(-.359,-.109,1.555,0)],
    [(.131,-.143,1.585,.046),(.012,-.182,1.626,.06),(-.115,-.16,1.631,.052),(-.277,-.115,1.679,0)],
    [(.143,-.194,1.576,.017),(.121,-.258,1.474,.048),(.076,-.285,1.376,.026),(.01,-.299,1.321,0)],
    [(.116,-.161,1.605,.029),(.187,-.185,1.545,.048),(.224,-.201,1.421,.037),(.207,-.215,1.324,0)],
    [(.132,-.151,1.579,.035),(.22,-.11,1.565,.049),(.283,-.097,1.499,.036),(.306,-.076,1.38,0)],
    [(.147,-.127,1.57,.035),(.173,-.105,1.634,.031),(.144,-.061,1.731,0)]]
for i,keys in enumerate(locks):
    sweep([ochre,tan,butter,tan,butter,tan,ochre,butter][i],keys,24,7,.013,.51)
    line=[(x,y-.507*r,z+.14*r,.072*r) for x,y,z,r in keys]
    sweep(highlight,line,10,7)
finish()

part('Body')
loft(suit,[(0,0,.521,.143,.096),(0,0,.615,.153,.112),(0,0,.706,.128,.089),
           (0,0,.87,.163,.112),(0,0,.949,.191,.103),(0,0,.995,.081,.076)])
for s in [-1,1]:
    sweep(ink,[(s*.123,0,.938,.065),(s*.117,0,.75,.046),(s*.159,.008,.565,.06),(s*.215,.11,.442,.009)],16,4,0,1.65)
    linked(brass,[(s*.123,-.068,.961),(s*.09,-.1,.805),(s*.135,-.079,.621),(s*.202,.074,.474)],.007)
    for j in range(3):
        linked(coal,[(s*.013,-.113,.816+j*.048),(s*.087,-.115,.84+j*.048),(s*.146,-.074,.859+j*.048)],.016)
    linked(aqua,[(s*.032,-.129,.866),(s*.081,-.128,.89)],.004)
    oval(coal,(s*.119,.088,.801),(.038,.028,.142),-s*.17)
for z,w in [(.61,.176),(.688,.158),(.846,.152)]:
    band(brown,0,0,z,w,.119,.027)
    for v in [-1,1]:
        band(brass,0,0,z+v*.024,w,.12,.005)
    box(brass,0,-.15,z,.048,.031,.019)
    box(boot,0,-.153,z,.036,.021)
    box(lightgold,.012,-.158,z,.016,.005)
    for i in (-1,1):
        for j in (1,2,3):
            stud(lightgold,(i*(.044+.027*j),-.151+.007*j,z),.007)
for s in (-1,1):
    box(boot,s*.162,-.084,.657,.037,.062,.121)
    box(metal,s*.162,-.089,.68,.034,.012)
    stud(brass,(s*.162,-.096,.654),.01)
    sweep(metal,[(s*.143,-.048,.608,.027),(s*.186,-.077,.565,.021),(s*.232,-.04,.486,0)],8)
finish()
part('Cowl')
for j in range(3):
    band(linen if j!=1 else fold,0,0,.974+.038*j,.173-.012*j,.125,.046)
for i in range(32):
    t=i*tau/32
    x,y=.193*sin(t),.147*cos(t)
    sweep(linen,[(x*.9,y*.9,1.012,.036),(x,y,.981,.026),(x*1.06,y*1.09,.94+.012*sin(5*t),0)],12,3,.035)
oval(red,(0,-.175,.974),(.034,.023,.043))
hoop(brass,(0,-.19,.974),.034,.04,.005)
finish()
sides=[(-1,'.L'),(1,'.R')]
for s,k in sides:
    x=.096*s
    part('Leg'+k)
    loft(suit,[(x,0,.121,.052,.052),(x,.007,.223,.065,.065),
        (x,-.029,.323,.062,.061),(x,-.008,.45,.078,.083),(x*.83,0,.566,.09,.092),
        (x*.8,0,.6,.079,.072)],24)
    for z,r in [(.416,.086),(.47,.091)]:
        band(brown,x,-.013,z,r,r,.013)
        band(brass,x,-.013,z+.009,r,r,.004)
    finish()
    part('Shin'+k)
    loft(boot,[(x,0,.106,.063,.068),(x,.003,.193,.066,.067),(x,-.02,.288,.071,.074)])
    oval(coal,(x,-.081,.317),(.068,.027,.081))
    oval(ink,(x,-.103,.32),(.049,.016,.062))
    faceplate(brass,-.123,[(x-.037,.339),(x,.324),(x+.037,.339),(x,.307)])
    for z in [.151,.207,.267]:
        band(coal,x,-.009,z,.068,.075,.011)
    for i in [-1,1]:
        linked(metal,[(x+i*.05,-.064,.267),(x-i*.046,-.073,.154)],.006)
    finish()
    part('Boot'+k)
    loft(boot,[(x,-.039,.007,.075,.13),(x,-.039,.051,.079,.139),(x,-.052,.092,.075,.115),
               (x,-.012,.143,.062,.074),(x,0,.16,.057,.061)],28)
    loft(night,[(x,-.04,.001,.073,.128),(x,-.04,.021,.081,.14),(x,-.04,.033,.079,.139)],26,1)
    band(coal,x,-.039,.037,.077,.137,.005)
    oval(coal,(x,-.128,.065),(.072,.058,.04))
    finish()
    x=.198*s
    part('Sleeve'+k)
    loft(suit,[(x,0,.727,.062,.062),(x,0,.809,.064,.067),(x,0,.92,.075,.075),
               (x,0,.959,.077,.072),(x,0,.998,.036,.039)])
    oval(coal,(x,0,.936),(.091,.084,.08))
    for z in [.909,.947]:
        band(brass,x,0,z,.089,.084,.007)
    linked(aqua,[(x-.03,-.082,.931),(x+.03,-.082,.931)],.005)
    for j in range(3):
        band(linen,x,0,.789+.024*j,.066,.066,.014)
    finish()
    part('Bracer'+k)
    loft(boot,[(x,0,.562,.051,.052),(x,0,.618,.056,.058),(x,0,.715,.071,.071),(x,0,.768,.062,.062)])
    for z,r in [(.593,.06),(.629,.061),(.719,.076)]:
        band(metal,x,0,z,r,r,.01)
    oval(coal,(x,-.059,.676),(.058,.025,.071))
    hoop(brass,(x,-.087,.675),.033,.034,.007)
    stud(ember,(x,-.089,.675),.021)
    band(linen,x,0,.574,.06,.062,.014)
    finish()
    part('Glove'+k)
    oval(boot,(x,0,.531),(.057,.049,.071))
    for j in range(4):
        z=.551-j*.02
        oval(ink,(x,-.035,z),(.052,.027,.014),-.12*s,n=16)
        oval(skin_tone,(x-.028*s,-.053,z),(.019,.012,.012),n=12)
    oval(skin_tone,(x-.039*s,-.037,.554),(.021,.024,.032),-.48*s,n=16)
    finish()
    part('Silk'+k)
    for strip in range(3):
        rows=[]
        for j in range(41):
            t=j/40
            w=.045*(1-.2*t) if strip==0 else .003
            center=.072+.38*t+.066*sin(pi*t)+(strip-1.5)*.078*(1-.2*t)*(strip>0)
            rows.append([(s*center+u*w,.086+.768*t+.009*cos(8*t)-u*.016,
                 1.018-.35*t+.062*sin(t*tau+.38*s)+u*.55*w) for u in [-1,-.45,0,.45,1]])
        skin(rows,linen if strip==0 else brass,False,False)
    finish()

def star():
    part('Blade')
    for j in range(4):
        theta=tau*j/4+.27
        for mat,size,depth in [(night,1.02,0),(metal,1,-.003),(red,.87,-.006)]:
            for side in [1,-1]:
                pts=[]
                for x,z in [(-.023,.02),(-.044,.088),(.017,.178),(.04,.083),(.018,.024)]:
                    x,z=x*size,z*size
                    pts.append((x*cos(theta)+z*sin(theta),side*(depth-.007),z*cos(theta)-x*sin(theta)))
                plate(mat,pts,.004)
    for s in [-1,1]:
        oval(coal,(0,.011*s,0),(.054,.016,.054),n=24)
        hoop(metal,(0,.023*s,0),.041,.041,.007)
        oval(red,(0,.026*s,0),(.033,.01,.033))
        stud(ember,(0,.037*s,0),.013)
    return finish(True)
blade=star()
blade.parent=None
bpy.ops.object.select_all(action='DESELECT')
blade.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(root/'review'/'Star.glb'),export_format='GLB',use_selection=True)
blade.data.transform(M.Translation((.298,-.09,.514)))
blade.parent=hero
meshes=list(hero.children)
factor=(13.78/7.87)/max(v.co.z for obj in meshes for v in obj.data.vertices)
for obj in meshes:
    obj.parent=None
    mesh=obj.data
    uv=mesh.uv_layers.new(name='Surface')
    for face in mesh.polygons:
        axis=max(range(3),key=lambda i:abs(face.normal[i]))
        for loop in face.loop_indices:
            p=mesh.vertices[mesh.loops[loop].vertex_index].co
            uv.data[loop].uv=(p[(axis+1)%3]*3,p[(axis+2)%3]*3)
    mesh.transform(M.Scale(factor,4))
bpy.data.objects.remove(hero,do_unlink=True)
def stage():
    scene.render.engine='CYCLES'
    scene.cycles.samples=int(os.getenv('SAMPLES','16'))
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=3
    scene.render.resolution_x=1280
    scene.render.resolution_y=1400
    scene.render.resolution_percentage=int(os.getenv('SIZE','100'))
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world=bpy.data.worlds.new('Softbox')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.049,.084,.128,1)
    bpy.ops.mesh.primitive_plane_add(size=300,location=(0,0,-.002))
    bpy.context.object.data.materials.append(pigment('Stage','253449',.72))
    bpy.ops.object.camera_add()
    scene.camera=bpy.context.object
    scene.camera.data.type='ORTHO'
    scene.camera.data.ortho_scale=2.1
    scene.camera.location=(1.53,-6,1.96)
    scene.camera.rotation_euler=(V((0,0,.88))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    for name,pos,power,size,color in [('Key',(-2,-3.5,4),267,2.4,(1,.78,.51)),('Soft',(2,-3,2),112,2,(.52,.75,1)),
          ('Edge',(1.6,1,2.2),243,1.3,(.11,.83,1)),('Heat',(-2,1,1.9),215,1.22,(1,.36,.087))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        lamp=bpy.context.object
        lamp.rotation_euler=(V((0,0,1))-V(pos)).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy=power
        lamp.data.size=size
        lamp.data.color=color
        lamp.name=name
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


if os.getenv('DRAFT'):
    stage()
    render_filtered(os.getenv('OIDN'),'Draft')
    sys.exit(0)

# Bone heads are in model space. A common rest orientation makes the local
# elbow and wrist rotations independent of the direction of the throw.
rig=bpy.data.objects.new('Runner',bpy.data.armatures.new('Runner'))
scene.collection.objects.link(rig)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
joints={}
parents={}
def bone(name,parent,point):
    joints[name]=V(point)
    parents[name]=parent
    b=rig.data.edit_bones.new(name)
    b.head=joints[name]*factor
    b.tail=b.head+V((0,.085,0))
    if parent:
        b.parent=rig.data.edit_bones[parent]
bone('Hips',None,(0,0,.565))
bone('Spine','Hips',(0,0,.676))
bone('Chest','Spine',(0,0,.846))
bone('Head','Chest',(0,0,1.047))
bone('Eye','Head',(-.125,-.223,1.265))
for s,k in sides:
    bone('Clavicle'+k,'Chest',(s*.086,0,.936))
    bone('Shoulder'+k,'Clavicle'+k,(s*.198,0,.94))
    bone('Elbow'+k,'Shoulder'+k,(s*.198,0,.759))
    bone('Wrist'+k,'Elbow'+k,(s*.198,0,.57))
    bone('Thigh'+k,'Hips',(s*.096,0,.565))
    bone('Knee'+k,'Thigh'+k,(s*.096,-.03,.327))
    bone('Ankle'+k,'Knee'+k,(s*.096,0,.098))
    for i in range(5):
        t=i/5
        bone('Tail'+str(i)+k,'Chest' if i==0 else 'Tail'+str(i-1)+k,
             (s*(.072+.38*t+.066*sin(pi*t)),.086+.768*t,1.018-.35*t+.062*sin(t*tau+.38*s)))
bone('Grip','Wrist.R',(.298,-.09,.514))
bpy.ops.object.mode_set(mode='OBJECT')

def sat(t):
    return min(1,max(0,t))
def ease(t):
    t=sat(t)
    return t*t*(3-2*t)
def ramp(a,b,t):
    return ease((t-a)/(b-a))
def influences(obj,idx,p):
    name=obj.name
    k=name[-2:]
    def blend(a,b,w):
        return [(a,1-w),(b,w)]
    if name=='Body':
        if p.z<.8:
            return blend('Hips','Spine',ramp(.61,.765,p.z))
        return blend('Spine','Chest',ramp(.78,.93,p.z))
    if name.startswith('Leg.'):
        return blend('Thigh'+k,'Knee'+k,ramp(.382,.27,p.z))
    if name.startswith('Sleeve'):
        return blend('Shoulder'+k,'Elbow'+k,ramp(.793,.721,p.z))
    if name.startswith('Silk'):
        t=(idx%205)//5/8
        left=min(4,int(t))
        return blend('Tail'+str(left)+k,'Tail'+str(min(left+1,4))+k,t-left)
    for prefix,target in [('Boot','Ankle'),('Glove','Wrist'),('Bracer','Elbow'),('Shin','Knee')]:
        if name.startswith(prefix):
            return [(target+k,1)]
    if name=='Head' and eye_begin<=idx<eye_end:
        return [('Eye',1)]
    return [({'Cowl':'Chest','Blade':'Grip'}.get(name,'Head'),1)]

for ob in meshes:
    ob.parent=rig
    groups={}
    for v in ob.data.vertices:
        for label,w in influences(ob,v.index,v.co/factor):
            if w<=0:
                continue
            if label not in groups:
                groups[label]=ob.vertex_groups.new(name=label)
            groups[label].add([v.index],w,'REPLACE')
    ob.modifiers.new('Skin','ARMATURE').object=rig

def rot(x=0,y=0,z=0):
    return M.Rotation(radians(z),3,'Z')@M.Rotation(radians(y),3,'Y')@M.Rotation(radians(x),3,'X')
def transform(p,r):
    return M.Translation(p)@r.to_4x4()
def orient(name,r,offset=(0,0,0)):
    parent=parents[name]
    origin=pose[parent]@(joints[name]-joints[parent])+V(offset)
    pose[name]=transform(origin,r)
def fk(name,angles,offset=(0,0,0)):
    orient(name,pose[parents[name]].to_3x3()@rot(*angles),offset)

def leg(k,delta,roll,yaw):
    thigh,knee,ankle=['Thigh'+k,'Knee'+k,'Ankle'+k]
    h,j,a=[joints[key] for key in (thigh,knee,ankle)]
    hip=pose['Hips']@(h-joints['Hips'])
    foot=a+V(delta)
    line=foot-hip
    direction=line.normalized()
    bend=rot(0,0,yaw)@V((0,-1,0))
    bend=(bend-direction*direction.dot(bend)).normalized()
    upper,lower=(j-h).length,(a-j).length
    along=(upper**2-lower**2+line.length_squared)/(2*line.length)
    mid=hip+direction*along+bend*math.sqrt(max(.0001,upper**2-along**2))
    pose[thigh]=transform(hip,(j-h).rotation_difference(mid-hip).to_matrix())
    pose[knee]=transform(mid,(a-j).rotation_difference(foot-mid).to_matrix())
    pose[ankle]=transform(foot,rot(roll,0,yaw))

def arm(k,angles):
    # Swing, elbow flexion, horizontal aim, abduction, wrist follow-through.
    swing,flex,aim,lift,flick=angles
    sign=1 if k=='.R' else -1
    fk('Clavicle'+k,(0,-sign*lift*.14,aim*.09),(0,0,lift*.00045))
    orient('Shoulder'+k,rot(swing,-sign*lift,aim))
    fk('Elbow'+k,(-flex,0,0))
    fk('Wrist'+k,(flick,0,sign*4))
    if k=='.R':
        fk('Grip',(-.59*(swing-flex+flick),0,-aim*.38))

def sample(keys,t):
    # Shape-preserving cubic interpolation at the anticipation and catch poses.
    i=next((i for i in range(len(keys)-1) if keys[i+1][0]>=t),len(keys)-2)
    a,b=keys[i:i+2]
    prev,nxt=keys[max(0,i-1)],keys[min(len(keys)-1,i+2)]
    dt=b[0]-a[0]
    u=sat((t-a[0])/dt)
    result=[]
    for j in range(1,len(a)):
        def slope(l,m,r):
            if (m[j]-l[j])*(r[j]-m[j])<=0:
                return 0
            return (r[j]-l[j])/(r[0]-l[0])
        result.append(a[j]+(b[j]-a[j])*ease(u)+dt*u*(1-u)*((1-u)*slope(prev,a,b)-u*slope(a,b,nxt)))
    return result

# Frame, pelvis shift/drive/height, forward lean, twist, head pitch, and
# five controls per arm. The release cues are also used by the Godot stage.
rest=(0,0,-.027,3,-9,-2, 8,37,7,14,0, 11,43,8,15,0)
clips={
 'Attack':(31,[
 (5,-.042,-.046,-.106,13,44,2, 26,68,63,49,12, -27,58,19,11,2),
 (9,-.031,.012,-.083,16,34,4, -22,47,61,59,9, -12,49,27,13,3),
 (13,.044,.163,-.126,22,-54,8, -76,13,-26,13,-12, 47,28,-23,32,5),
 (16,.05,.161,-.138,26,-67,10, -61,28,-57,4,-14, 57,36,-34,37,7),
 (23,.018,.069,-.061,9,-29,1, 7,46,-14,15,4, 24,44,12,17,3)]),
 'Haste':(42,[
 (8,0,-.012,-.092,16,4,11, -12,62,-40,9,4, -6,70,41,9,4),
 (14,0,0,-.125,20,3,16, -17,74,-41,7,0, -8,78,39,5,0),
 (22,0,.007,.045,-9,-6,-12, 10,24,22,66,-9, 7,27,-19,67,-9),
 (29,0,0,.015,-4,-7,-8, 18,25,16,48,-3, 14,29,-16,49,-3),
 (35,0,.009,-.059,7,-11,1, 21,30,10,22,6, 23,30,-9,23,6)]),
 'Dart':(39,[
 (8,-.039,-.04,-.08,9,42,1, 49,90,49,49,13, -43,32,11,6,1),
 (13,-.034,-.02,-.051,6,48,-4, 24,114,53,53,11, -54,26,19,5,6),
 (17,.021,.085,-.08,12,-32,4, -69,24,-3,7,-13, 32,48,-18,28,7),
 (20,.045,.129,-.124,24,-61,12, -56,13,-31,5,-15, 46,37,-21,29,4),
 (26,.036,.099,-.103,16,-49,5, -27,20,-34,9,2, 37,34,-20,24,3)]),
 'Converge':(54,[
 (9,-.04,-.016,-.077,5,23,3, -14,67,-32,12,5, -25,79,46,13,3),
 (19,.02,-.034,-.054,-8,-8,-6, -31,32,48,58,12, -22,31,-46,61,12),
 (23,.01,0,-.062,-1,-11,-2, -47,31,48,38,6, -41,39,-51,38,9),
 (29,0,.11,-.137,19,-4,9, -73,17,-25,4,-11, -67,17,28,4,-12),
 (33,0,.122,-.15,22,-2,12, -62,15,-31,2,-8, -58,17,29,3,-7),
 (42,.015,.039,-.08,11,-14,5, -27,35,-14,12,3, -19,43,17,13,3)]),
 'Nova':(78,[
 (10,-.05,-.026,-.099,12,39,3, 40,57,45,36,5, -43,34,21,12,3),
 (23,0,.022,-.148,22,12,13, -25,67,-8,14,12, -27,55,10,17,8),
 (36,.012,.033,-.164,24,7,15, -32,69,-9,12,11, -36,61,15,15,12),
 (44,-.021,-.047,-.046,-5,29,-7, -57,75,20,21,12, -55,55,-14,16,11),
 (50,0,.032,.108,-9,14,-8, -102,42,13,16,11, -97,38,-12,14,9),
 (55,.017,.109,.076,16,-27,13, -81,12,-9,6,-13, -70,13,12,9,-13),
 (60,.04,.142,-.173,31,-43,17, -39,21,-25,11,-9, 28,25,-23,37,-4),
 (65,.03,.133,-.158,28,-46,12, -22,29,-28,12,2, 38,28,-25,29,4)]),
 'Jump':(36,[
 (6,0,.025,-.153,24,5,12, 46,21,19,23,6, 47,26,-18,21,7),
 (11,0,.04,.216,0,-18,-9, -56,40,14,16,-4, 14,39,-18,19,2),
 (17,0,.04,.39,8,-23,-6, -64,55,11,13,-4, 31,31,-13,24,8),
 (23,0,.034,.221,12,-16,4, -12,29,29,46,7, 13,28,-24,39,4),
 (28,0,.047,-.168,26,0,14, 35,13,12,32,9, 36,17,-9,31,6)]),
 'Dodge':(26,[
 (5,-.053,.005,-.138,21,16,7, -4,77,0,17,4, -15,72,21,4,5),
 (10,.061,.056,-.117,29,-41,7, 34,24,29,44,8, -29,68,26,3,-3),
 (14,.095,.058,-.139,24,-46,8, 53,26,28,46,8, -21,72,24,7,-5),
 (19,.053,.027,-.093,14,-25,4, 31,41,15,26,3, 5,53,20,12,2)])
}
loops={'Idle':108,'Walk':32,'Run':20}
def pulse(t,a,b,c,d):
    return ramp(a,b,t)*(1-ramp(c,d,t))

def animate(name,f,end):
    run=name=='Run'
    gait=name in ('Walk','Run')
    phase=tau*f/end
    air=step=0
    wind=.05
    lateral=0
    if name in clips:
        keys=[(0,*rest),*clips[name][1],(end,*rest)]
        dx,dy,dz,lean,yaw,nod,*arms=sample(keys,f)
        wind=min(1,abs(lean)*.022+abs(yaw)*.009)
        if name=='Jump':
            air=pulse(f,6,10,23,28)
        elif name=='Haste':
            air=pulse(f,17,22,27,33)
        elif name=='Nova':
            air=pulse(f,45,50,55,60)
        elif name=='Dodge':
            lateral=pulse(f,5,11,13,20)
        else:
            step=pulse(f,end*.13,end*.37,end*.62,end*.9)
    elif gait:
        wind=1 if run else .53
        dx=(.022 if run else .032)*sin(phase+.11)
        dy=.009*sin(2*phase)
        dz=(-.052 if run else -.043)-(.047 if run else .021)*cos(2*phase-1.42)
        lean=(21 if run else 8)+2.2*sin(2*phase+.57)
        yaw=-(17 if run else 11)*cos(phase-.18)
        nod=lean*.3+1.6*sin(2*phase-.42)
    else:
        dx=.013*sin(phase)
        dy=.003*sin(2*phase)
        dz=-.027+.009*sin(2*phase)
        lean=3-1.8*sin(2*phase)
        yaw=-9+4*sin(phase)
        nod=-2+2.2*sin(2*phase-.63)
        arms=list(rest[6:])
    hip_yaw=(9 if run else 6)*cos(phase) if gait else yaw*.28
    pose['Hips']=transform(joints['Hips']+V((dx,-dy,dz)),rot(0,dx*57,hip_yaw))
    orient('Spine',rot(lean*.48,-dx*35,yaw*.61))
    orient('Chest',rot(lean,-dx*63-12*lateral,yaw))
    orient('Head',rot(nod,-dx*25,yaw*.26+(5*sin(phase-.65) if name=='Idle' else 0)))
    fk('Eye',(0,0,0))
    for s,k in sides:
        stride=.0
        height=.0
        roll=.0
        side=.026
        if gait:
            stride_length=1.43 if run else .87
            contact=.335 if run else .55
            u=(f/end+(0 if s==1 else .5))%1
            v=sat((u-contact)/(1-contact))
            stride=stride_length*(.5*contact-u+ease(v))
            height=(.203 if run else .082)*sin(pi*v)**1.42*(1+.29*sin(tau*v))
            roll=(44 if run else 21)*sin(tau*v)*sin(pi*v)
            side=.004+.009*sin(pi*v)
            arm(k,((14 if run else 7)+s*(48 if run else 27)*cos(phase-.27),
                   (73 if run else 31)-s*(12 if run else 11)*cos(phase-.63),
                   -s*6,14 if run else 10,s*6*sin(phase-.55)))
        else:
            stride=s*(.033+.074*step+.11*air)
            side+=.035*step+.085*lateral
            if air:
                height=max(0,dz)+air*(.154 if s==1 else .047)*(1 if name=="Jump" else .45)
                roll=air*(4 if s==1 else (24 if name=="Jump" else 13))
                height=max(height,.179*sin(radians(roll)))
            elif step:
                height=.038*sin(pi*step)
            a=list(arms[:5] if s==1 else arms[5:])
            if name=='Idle':
                a[0]+=3.3*sin(2*phase-.69)+s*1.8*sin(phase)
                a[1]+=2*sin(2*phase-1.04)
                a[3]+=s*2*sin(phase-.68)
            arm(k,a)
        leg(k,(s*side,-stride,height),roll,s*(6 if gait else 13))
        for i in range(5):
            wave=phase*(2 if gait else 1)-i*.76+s*.45
            pitch=(19*wind if i==0 else 0)+(4+wind*5)*sin(wave)
            fk('Tail'+str(i)+k,(pitch,3*s*sin(wave-.43),3.7*s*cos(wave)))
    blink=1-.95*pulse(f,46,48,49,52) if name=='Idle' else 1
    disappear={'Dart':(16,17,31,38),'Converge':(3,9,43,52),'Nova':(5,15,65,77)}
    grip=1-.999*pulse(f,*disappear[name]) if name in disappear else 1
    return {'Eye':(1,1,blink),'Grip':(grip,grip,grip)}

pose={}
rig.animation_data_create()
actions={}
for name,count in list(loops.items())+[(key,row[0]) for key,row in clips.items()]:
    action=bpy.data.actions.new(name)
    actions[name]=action
    action.use_fake_user=True
    rig.animation_data.action=action
    for f in range(count+1):
        scales=animate(name,f,count)
        for label,mat in pose.items():
            parent=parents[label]
            basis=pose[parent].inverted()@mat if parent else mat.copy()
            basis.translation=(basis.translation-joints[label]+(joints[parent] if parent else V()))*factor
            joint=rig.pose.bones[label]
            q=basis.to_quaternion()
            if q.dot(joint.rotation_quaternion)<0:
                q.negate()
            joint.rotation_quaternion=q
            joint.location=basis.translation
            if label in scales:
                joint.scale=scales[label]
                joint.keyframe_insert(data_path='scale',frame=f,group=label)
            for key in ['location','rotation_quaternion']:
                joint.keyframe_insert(data_path=key,frame=f,group=label)
    for curve in action.fcurves:
        for p in curve.keyframe_points:
            p.interpolation='LINEAR'
rig.animation_data.action=actions['Idle']
scene.frame_start=0
scene.frame_end=108
scene.frame_set(0)
bpy.context.view_layer.update()
for ob in meshes:
    ob.select_set(True)
    mod=ob.modifiers.new('Caps','TRIANGULATE')
    mod.min_vertices=5
    mod.ngon_method='CLIP'
bpy.ops.export_scene.gltf(filepath=str(root/'review'/'Runner.glb'),export_format='GLB',
    use_selection=True,export_apply=True,export_tangents=True,
    export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,
    export_force_sampling=True,export_optimize_animation_size=True)
for ob in meshes:
    ob.modifiers.remove(ob.modifiers['Caps'])
stage()
scene.render.filepath='//Runner.png'
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=0
        space.overlay.show_overlays=False
        space.shading.type='MATERIAL'
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Runner.blend'),compress=True)
if os.getenv('OIDN'):
    render_filtered(os.getenv('OIDN'),'Runner')
