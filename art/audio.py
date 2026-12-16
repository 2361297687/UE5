import wave,os,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
rng=np.random.default_rng(24)
for i,(start,end,length,noise) in enumerate([(940,130,.18,.35),(146,34,.36,.6),(440,1320,.55,.04),(110,22,.74,.8),(260,68,.22,.52),(523,1050,1.2,.02),(90,48,.66,.19)]):
    t=np.arange(0,length,1/24000)
    pitch=end+(start-end)*np.exp(-4*t/length)
    if i==5:pitch=523.25*2**(np.minimum(3,(t*6).astype(int))*np.array([0])+np.choose(np.minimum(3,(t*6).astype(int)),[0,4,7,12])/12)
    ph=np.cumsum(pitch)*np.pi/12000
    hiss=rng.normal(size=len(t))
    if i in (1,3,4):hiss=np.convolve(hiss,np.ones(8)/3,'same')
    signal=(np.sin(ph)+.35*np.sin(2.01*ph)+hiss*noise)*np.minimum(t*180,1)*np.exp(-4*t/length)
    with wave.open('../game/s%d.wav'%i,'wb') as f:
        f.setparams((1,2,24000,0,'NONE',''))
        f.writeframes((np.tanh(signal)*21000).astype('<i2').tobytes())
