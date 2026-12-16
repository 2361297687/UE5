from PIL import Image,ImageSequence,ImageFilter
import numpy as np,glob,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
for i,path in enumerate(sorted(glob.glob('*.gif'))):
    src=Image.open(path)
    w,h=src.size
    sheet=Image.new('RGBA',(w*src.n_frames,h))
    for k,frame in enumerate(ImageSequence.Iterator(src)):
        rgb=np.asarray(frame.convert('RGB')).astype(float)
        mask=(255-rgb.min(2))
        alpha=np.clip(mask*5,0,255)
        # retain bright cores enclosed by dark contours
        near=Image.fromarray(alpha.astype('uint8')).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
        alpha=np.maximum(np.asarray(near),alpha)
        fg=255+(rgb-255)*255/np.maximum(1,alpha[:,:,None])
        sheet.paste(Image.fromarray(np.dstack((fg.clip(0,255),alpha)).astype('uint8')),(k*w,0))
    sheet.save('../game/fx%d.png'%i)
