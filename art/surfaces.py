"""Build seamless surface maps. RG = normal XY, B = relief tint, A = roughness."""
import os
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import cKDTree
from PIL import Image

os.chdir(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(58)
def init(size):
    global n,x,y
    n=size
    y,x=np.mgrid[0:n,0:n]/n

def noise(freq, aspect=1):
    h=int(freq*aspect)
    lattice=rng.normal(size=(h,freq))
    return map_coordinates(lattice,[h*y,freq*x],mode='grid-wrap',order=3)

def veins(count, warp, aspect=1):
    uv=np.stack([x+warp,y/aspect+warp*.41],axis=-1)
    tree=cKDTree(rng.random((count,2))*[1,1/aspect],boxsize=[1.,1./aspect])
    d,_=tree.query(uv.reshape(-1,2)%[1,1/aspect],k=2)
    return ((d[:,1]-d[:,0])*np.sqrt(count*aspect)).reshape(n,n)

def write(name,h,tint,rough):
    dx,dy=[(np.roll(h,1,k)-np.roll(h,-1,k))*.5 for k in [1,0]]
    norm=np.sqrt(dx**2+dy**2+1)
    a=np.stack([.5+dx/norm*.5,.5-dy/norm*.5,tint,rough],axis=2)
    Image.fromarray(np.uint8(np.clip(a*255,0,255))).save('../game/'+name+'.png')

init(1024)
grain=noise(410)*.43+noise(228)*.52+noise(109)*.6+rng.normal(size=x.shape)*.33
silt=noise(9)*.57+noise(21)*.43+noise(39)*.29+noise(78)*.22
mass=noise(4)+silt*.42
warp=.013*noise(5)+.003*noise(20)+.0018*noise(53)+.00072*grain
fracture=veins(32,warp,1.33)
chips=veins(390,warp*.37)
crack=np.exp(-fracture*23)+.39*np.exp(-chips*12)
height=mass*4+silt*3.6+grain*.54-4.8*crack
write('basalt',height,.61+.09*mass+.12*silt+.094*grain-.4*crack,.64+.14*silt+.1*grain)
wet=np.clip(.34-mass*1.06-.31*silt,0,1)
write('shale',height*(1-wet*.98),(.6+.11*silt+.137*grain-.48*crack)*(1-.42*wet),.65+.12*grain-.5*wet)
init(512)
grain=noise(195)*.38+rng.normal(size=x.shape)*.25
blotch=noise(7)*.4+noise(13)*.34+noise(35)*.35+noise(83)*.25
scales=veins(1700,noise(15)*.002+noise(48)*.0006)
fold=np.exp(-scales*6)
pits=np.exp(-veins(86,noise(8)*.012+noise(32)*.002,1.6)*15)
write('hide',1.7*blotch+.4*grain-fold-1.5*pits,.61+.14*blotch+.07*grain-.21*fold-.25*pits,.46+.08*grain+.09*fold+.09*blotch)
write('leather',.37*blotch+.32*grain-.7*fold,.58+.1*blotch-.13*fold+.066*grain,.52+.1*blotch+.1*fold)
threads=np.sin(2*np.pi*132*x)*np.cos(2*np.pi*132*y)+.4*np.cos(2*np.pi*61*(x+y))
write('linen',threads*.28+.27*grain,.63+threads*.113+grain*.1+.075*blotch,.79+.05*threads)
scuff=np.clip(abs(noise(160,.043))-.9,0,1)+.3*grain
write('alloy',.15*grain+.28*scuff+.12*blotch,.68+.13*scuff+.1*blotch,.36+.18*scuff+.13*blotch)
