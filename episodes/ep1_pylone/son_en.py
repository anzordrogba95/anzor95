import numpy as np,math
from scipy.io import wavfile;from scipy.ndimage import uniform_filter1d as uf;from scipy.signal import butter,sosfiltfilt
sr=48000;T=40;n=sr*T;t=np.arange(n)/sr
def rd(f):
    x=wavfile.read('sfx/%s.wav'%f)[1].astype(float)/32768;return x if x.ndim==2 else np.stack([x,x],1)
def loop(f,L):
    x=rd(f);m=sr*L
    if len(x)<m: x=np.concatenate([x,x[:m-len(x)]])
    x=x[:m];return np.tile(x,(T//L,1))
nm=lambda x,db:x/np.sqrt((x**2).mean())*10**(db/20)
g=1+.42*np.cos(2*np.pi*.3*t+1)+.32*np.cos(2*np.pi*.85*t)          # same gusts as the picture
hp=lambda x,f:sosfiltfilt(butter(2,f,'high',fs=sr,output='sos'),x,axis=0)
w=nm(loop('wind',20),-19)*(.70+.30*g)[:,None]
w+=nm(hp(np.roll(w,int(7.3*sr),0),900),-27)*(.4+.6*g)[:,None]     # extra whistle layer
c=nm(hp(loop('cloth',10),250),-27)*(g**1.3)[:,None]
b=nm(hp(loop('breath',20),120),-19);pan=1+.9*np.exp(-((t-24.3)/2.2)**2);pan=pan*0+1;b*=pan[:,None]*(1-np.clip((t-20.4)/.1,0,1)*(1-np.clip((t-27.3)/1.2,0,1)))[:,None]
v=np.zeros(n);x=rd('voc_en')[:,0];v[:min(n,len(x))]=x[:n];v=v/np.sqrt((v[np.abs(v)>.01]**2).mean())*10**(-9.5/20)
env=np.clip(uf(np.abs(v),int(.18*sr))/.028,0,1);env=uf(env,int(.15*sr))
o=(w+c)*((1-.72*env)*(1+.7*np.clip((t-20.3)/.3,0,1)*(1-np.clip((t-22.4)/2.5,0,1))))[:,None]+b*(1-.78*env)[:,None]+v[:,None]
def add(f,at,db,p=0,duck=None):
    x=rd(f);x=x/np.abs(x).max()*10**(db/20)*np.array([1-max(p,0),1+min(p,0)]);i=int(at*sr);idx=(i+np.arange(len(x)))%n;o[idx]+=x if duck is None else x*(1-duck*env[idx])[:,None]
for at,p in((2.25,-.4),(4.0,.4),(5.8,-.4),(11.6,.4),(14.0,-.4),(15.9,.4),(18.0,-.4),(20.35,.4),(31.25,.4),(32.9,-.4),(34.7,.4),(36.6,-.4),(38.7,.4)): add('grab',at-.06,-13,p)
add('crack',20.88,-5,.2)
def seg(f,a,b_,at,db,p=0,fo=.12,duck=0,dr=0):
    x=rd(f)[int(a*sr):int(b_*sr)];x=x/np.abs(x).max()*10**(db/20)*np.array([1-max(p,0),1+min(p,0)]);x=np.tanh(x*dr)/np.tanh(dr*10**(db/20))*10**(db/20) if dr else x;k=int(fo*sr);x[-k:]*=np.linspace(1,0,k)[:,None];j=int(.004*sr);x[:j]*=np.linspace(0,1,j)[:,None]
    i=int(at*sr);x=x[:n-i];o[i:i+len(x)]+=x*(1-duck*env[i:i+len(x)])[:,None]
seg('ice2',.28,.45,19.95,-16,.2);seg('ice2',1.33,1.42,20.45,-4,.2,.05);seg('ice2',1.33,1.62,20.70,-2,.2);seg('ice2',1.33,2.2,20.90,-1.5,.1)
seg('cri_A',.20,.80,20.86,-2.5,0,.06,0,1.2);seg('cri_A',.93,2.02,21.36,-1.5,0,.40,0,1.2)
seg('catch',.5,1.1,21.46,-3);seg('catch',.5,1.1,22.24,-8,.3);seg('cloth',1.,3.2,21.0,-9,0,.8);seg('grab',0,.9,21.47,-5,-.2)
x=rd('panic')[int(3.95*sr):int(8.75*sr)];e=np.sqrt(uf((x**2).mean(1),int(.35*sr)));x=x*(.13/np.maximum(e,.018))[:,None]**.8;i=int(22.55*sr);x=x*np.clip(np.linspace(0,12,len(x)),0,1)[:,None];o[i:i+len(x)]+=np.clip(x,-.6,.6)*(1-.55*env[i:i+len(x)])[:,None]
for at,db in((.9,-15),(5.6,-14),(9.7,-17),(12.6,-16),(18.8,-17),(23.2,-13),(28.8,-18),(33.5,-9),(37.56,-3)): add('thunder',at,db,0,.7)
# ---- the end : everything holds its breath, then "c'est toi" hits
R_=lambda a,b:np.clip((t-a)/(b-a),0,1)
bg=(o-v[:,None])*(1-.72*R_(38.62,38.90)*(1-R_(39.62,39.98)))[:,None]
gv=1+(10**(8.0/20)-1)*R_(38.90,38.96)
v2=v*gv;last=v2*R_(38.90,38.96);dk=sosfiltfilt(butter(2,[70,260],'band',fs=sr,output='sos'),last)*.55      # more chest in the voice
rv=np.random.default_rng(4);L_=int(.75*sr);ir=rv.normal(size=(L_,2))*np.exp(-np.arange(L_)/sr*7.5)[:,None];ir[:int(.018*sr)]=0;ir=sosfiltfilt(butter(2,[140,2600],'band',fs=sr,output='sos'),ir,axis=0);ir/=np.sqrt((ir**2).sum(0))
from scipy.signal import fftconvolve
wet=np.stack([fftconvolve(last,ir[:,k])[:n] for k in(0,1)],1)*.30
z=np.arange(int(1.0*sr))/sr;boom=np.sin(2*np.pi*(36*z+34*.09*(1-np.exp(-z/.09))))*np.exp(-z*4.2)*np.minimum(z/.004,1)*.62;bo=np.zeros(n);i=int(38.93*sr);bo[i:i+len(boom)]+=boom[:n-i]
for k_,g_ in((38.70,.26),(38.82,.18)): q=np.exp(-z*22)*np.sin(2*np.pi*52*z)*np.minimum(z/.004,1)*g_;i=int(k_*sr);bo[i:i+len(q)]+=q[:n-i]       # one heartbeat in the silence
o=bg+(v2+dk)[:,None]+(wet+bo[:,None])*(1-R_(39.80,40.))[:,None]
wavfile.write('ep1_en_raw.wav',sr,(o*.85).astype('float32'))
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
s=v!=0;print('voix',round(db(v[env>.5]),1),'fond pendant voix',round(db((o-v[:,None])[env>.5]),1),'fond hors voix',round(db(o[env<.1]),1))
e=uf(np.abs(b[:sr*20,0]),int(.12*sr))[::sr//10];print('souffle',' '.join('%d'%min(99,x*400) for x in e))
f=uf(np.abs(b[:,0]/pan),int(.1*sr));pk=[];i=0
q=f*400
while i<n:
    if q[i]>28 and q[i:i+int(.4*sr)].max()>45: pk.append(round(i/sr,2));i+=int(1.2*sr)
    else: i+=480
print('BR',pk)
