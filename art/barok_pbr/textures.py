"""Generate the embedded, tileable PBR maps for the Barok material study."""
import sys
from pathlib import Path
from math import pi
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw

output=Path(sys.argv[1])
output.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(8758)

def grid(width,height):
    global w,h,u,v,fine,cloud,medium
    w,h=width,height
    y,x=np.mgrid[:h,:w].astype(np.float32)
    u,v=x/w,1-y/h
    fine=rng.normal(size=(h,w)).astype(np.float32)
    cloud=noise(5)*.52+noise(11)*.32+noise(22)*.21
    medium=noise(41)*.43+noise(85)*.28+noise(154)*.23+fine*.12

def noise(x,y=None):
    if y is None:y=max(3,int(x*h/w))
    data=rng.normal(size=(y,x)).astype(np.float32)
    return map_coordinates(data,[v*y,u*x],order=3,mode='grid-wrap')

def voronoi(count,warp):
    tree=cKDTree(rng.random((count,2)),boxsize=1)
    d,_=tree.query(np.stack(((u+warp)%1,(v+warp*.63)%1),axis=-1),k=2)
    return ((d[:,:,1]-d[:,:,0])*count**.5).astype(np.float32)

def clip(a):
    return np.clip(a,0,1)

def shade(hex_color):
    return np.array(list(bytes.fromhex(hex_color)),dtype=np.float32)/255

def blend(a,b,x):
    if isinstance(a,str):a=shade(a)
    if isinstance(b,str):b=shade(b)
    return a+(b-a)*clip(x)[:,:,None]

def tint(rgb,value):
    return rgb*value[:,:,None]

def band(x,width):
    return clip(1.45-abs(x)/width)

def save(name,rgb,height,rough,metal=0):
    # OpenGL tangent normals. PNG stores G roughness and B metalness.
    dx=(np.roll(height,1,axis=1)-np.roll(height,-1,axis=1))*.5
    dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*.5
    norm=np.sqrt(1+dx*dx+dy*dy)
    normal=np.stack([dx/norm,dy/norm,1/norm],axis=2)*.5+.5
    mr=np.zeros_like(normal)
    mr[:,:,1]=rough
    mr[:,:,2]=metal
    for suffix,field in [('base',rgb),('normal',normal),('mr',mr)]:
        data=np.uint8(255*clip(field)+.5)
        if suffix=='mr':
            data=data//3*3
        Image.fromarray(data).save(output/(name+'_'+suffix+'.png'),compress_level=5)
    print(name,flush=True)

def scratches(count):
    img=Image.new('L',(w,h))
    draw=ImageDraw.Draw(img)
    for j in range(count):
        x,y=rng.random(2)*[w,h]
        angle=rng.normal()*1.14
        size=h*rng.uniform(.007,.25)
        dx,dy=size*np.cos(angle),size*np.sin(angle)
        draw.line([(x,y),(x+dx,y+dy)],int(rng.uniform(46,251)),width=1)
    return gaussian_filter(np.asarray(img,dtype=np.float32)/255,.46)

grid(1024,1024)
wrinkle=noise(16)*.004+medium*.002
pores=np.exp(-voronoi(4400,wrinkle)*6)
fold=np.exp(-voronoi(87,noise(8)*.009+wrinkle)*24)
fibers=noise(359,34)*.27+noise(186,21)*.48+noise(94,11)*.32
slope=noise(6)*.014+noise(21)*.003
fibers=map_coordinates(fibers,[np.arange(h)[:,None]+np.zeros_like(u),(u+slope)*w],mode='grid-wrap')
# Broken, overlapping guard hairs with irregular direction and lighter tips.
coat=Image.new('L',(w,h),128)
brush=ImageDraw.Draw(coat)
for j in range(62000):
    x,y=rng.integers(0,w,2)
    length=rng.uniform(5,39)
    wind=np.sin(x*2*pi/w*3+y*2*pi/h)*.29+np.sin(y*2*pi/h*4)*.23
    skew=length*(wind+rng.normal()*.13)
    tone=int(rng.uniform(25,228))
    for offset in ([0,-h] if y+length>=h else [0]):
        y0=y+offset
        brush.line([(x,y0),(x+skew*.53,y0+length*.64),(x+skew,y0+length)],fill=tone,width=1)
hairs=gaussian_filter((np.asarray(coat,dtype=np.float32)-128)/116,.43,mode='wrap')
strands=hairs*.88+fibers*.52
fur=blend('371e1c','b46a3d',.51+.25*cloud+.18*strands+.09*medium)
fur=blend(fur,'e2b786',clip(strands-.58)*.47)
save('coat',tint(fur,1-.17*fold+.18*hairs),.65*strands+.35*medium+.54*cloud-.36*fold,.63+.08*strands+.055*medium)
dermis=blend('673127','be764e',.45+.21*cloud+.17*medium-.21*pores)
save('hide',tint(dermis,1-.28*fold+.041*fine),.81*medium+.52*cloud-.79*pores-.99*fold+.14*fine,.52+.12*medium+.055*fold)
# Wing membrane radiates from the wing knuckle. Keep the margins dark.
warp=.011*noise(6)+.0025*noise(29)
veins=np.exp(-voronoi(88,warp)*28)
capillary=np.exp(-voronoi(1130,warp)*26)
ribs=np.sin(2*pi*(u*12+.5*noise(4,3)+.05*noise(15,7)))
thin=np.power(np.maximum(0,np.sin(pi*u)*np.sin(pi*v)),.48)
wing=blend('240f19','963737',.75*thin+.21*cloud+.12*medium+.046*ribs)
save('membrane',tint(wing,1-.31*veins-.14*capillary),.48*medium+2.1*veins+.67*capillary+1.8*ribs,.5+.07*medium+.055*cloud)
grid(1024,512)
def keratin(name,dark,bright,bias,rough):
    long=noise(220,9)*.4+noise(120,8)*.34+noise(56,6)*.32
    rings=.5+.5*np.cos(2*pi*(v*16+.16*noise(6)+.067*medium))
    rings=rings**5
    age=clip(bias+.14*cloud+.136*long+.04*medium-.12*rings)
    rgb=tint(blend(dark,bright,age),1+.067*medium+.032*fine)
    save(name,rgb,.76*long-.63*rings+.19*medium+.09*fine,rough+.071*medium+.043*long)
keratin('growth','412419','e5bb87',.64-.16*v,.48)
keratin('enamel','9b6741','fff4d9',.2+.8*clip(v*2.65),.29)
keratin('onyx','1e1620','867066',.17+.24*v,.32)
grid(512,512)
furrows=.6*noise(145,5)+.33*noise(204,11)+.18*noise(66,6)
mane=blend('857468','fffdf2',.67+.28*v+.22*furrows+.065*cloud)
save('mane',mane,.57*furrows,.54+.045*furrows)
pores=np.exp(-voronoi(1400,medium*.0035)*7)
skin=blend('754433','dea179',.68+.18*cloud+.11*medium-.15*pores)
save('nose',skin,.53*medium-.64*pores+.085*fine,.51+.065*medium)
save('tongue',blend('8d1722','ee464d',.52+.21*cloud+.17*medium),.31*medium+.16*fine,.26+.03*medium)
grid(2048,256)
# A meander of paired lozenges, engraved between two worn gilt borders.
wear=noise(252)*.2+medium*.7
cuts=scratches(1780)
pits=clip((-medium-.49)*3)
hammer=.72*noise(125)+.36*noise(285)+.17*fine
x=np.abs((u*24)%1-.5)*2
z=(v-.412)/.159
diamond=x+abs(z)
border=band(abs(z)-1.06,.064)+band(abs(z)-1.23,.026)
scroll=band(diamond-.97,.067)+band(diamond-.68,.036)+band(diamond,.225)
etch=clip(scroll+border)
gouge=clip(gaussian_filter(etch,(1.65,1.65))*2-etch)
damage=clip(.29+wear+.19*cloud)
steel=blend('13243a','537186',.38+.29*cloud+.22*medium+.11*hammer)
steel=blend(steel,'8796a2',clip(cuts*.72+pits*.24))
inlay=blend('ac6524','ffe099',.56+wear*.32+.19*cloud)
rgb=blend(steel,inlay,etch*(1-.34*damage))
rgb=tint(rgb,1-.57*gouge+.05*fine)
save('etch',rgb,.25*hammer+.34*wear-.95*cuts-1.23*pits+1.45*etch-1.36*gouge,
     .43+.105*wear+.056*cloud-.14*etch-.18*cuts,.8-.32*pits+.1*etch)
grid(768,384)
cuts=scratches(940)
wear=medium*.78+.23*cloud+.14*noise(190)
pits=clip((-medium-.46)*2)
for name,a,b in [('trim','86501f','ffdf99'),('iron','273242','96acbc')]:
    metal=blend(a,b,.54+.28*cloud+.33*wear)
    metal=blend(metal,'e6dbbb',cuts*.66)
    patina=clip(-.36-.61*cloud-.48*medium)
    metal=blend(metal,'273d3b',patina*.68)
    save(name,tint(metal,1-.27*pits),.32*medium-.81*cuts-.99*pits+.16*noise(77),
         .33+.11*wear+.2*patina+.09*pits-.18*cuts,.82-.42*patina)
