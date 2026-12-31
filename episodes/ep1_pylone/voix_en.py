import numpy as np;from scipy.io import wavfile
sr,x=wavfile.read('en/d1.wav');x=x/32768;o=np.zeros(sr*40)
K=[(.2,4.88,.05),(6.02,9.68,6.05),(10.78,12.6,10.6),(13.84,16.88,13.95),(18.04,20.0,17.9),(21.28,22.3,22.42),(23.92,26.62,23.6),(27.7,29.48,26.65),(30.74,32.36,29.1),(33.44,35.02,31.3),(36.14,39.02,33.6),(40.0,40.56,36.72),(41.12,42.02,37.72),(42.54,42.96,39.02)]
r=lambda s:np.sqrt((s[np.abs(s)>.008]**2).mean())
for i,(a,b,h) in enumerate(K):
    p,q=max(0,int((a-.05)*sr)),int((b+.1)*sr);s=x[p:q].copy();g=(.075/r(s))**(1. if i==13 else .8)*(1.7 if i==5 else 1);s*=g
    n=int(.03*sr);s[:n]*=np.linspace(0,1,n);s[-n:]*=np.linspace(1,0,n);j=max(0,int((h-.05)*sr));o[j:j+len(s)]+=s
o*=.9/np.abs(o).max();wavfile.write('sfx/vo_en.wav',sr,(o*32767).astype('int16'))
