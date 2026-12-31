import numpy as np,subprocess
from scipy.io import wavfile;from scipy.ndimage import uniform_filter1d as uf;from scipy.signal import butter,sosfiltfilt
sr=48000;T=40;n=sr*T;t=np.arange(n)/sr
F=lambda x,f,k:sosfiltfilt(butter(2,f,k,fs=sr,output='sos'),x,axis=0)
def rd(f):
    x=wavfile.read(f)[1].astype(float);x=x/32768 if abs(x).max()>4 else x;return x if x.ndim==2 else np.stack([x,x],1)
S='../sfx/'
# --- voice : placed phrase by phrase, a little lower and darker than recorded
x=rd('v2.wav')[:,0]
K=[(.09,4.40),(5.78,9.6),(10.15,12.1),(12.55,14.3),(14.72,16.9),(17.23,18.0),(18.31,20.35),(20.6,22.5),(22.83,27.75),(28.86,30.75),(31.05,33.5)]
H=[.05,5.15,9.75,12.35,15.4,19.15,22.95,25.85,28.5,34.3,36.95]
o=np.zeros(n)
for i,((a,b),h) in enumerate(zip(K,H)):
    p,q=max(0,int((a-.05)*sr)),int((b+.1)*sr);s=x[p:q].copy();r=np.sqrt((s[np.abs(s)>.008]**2).mean());s*=(.075/r)**.75*(1.5 if i==5 else 1)
    k=int(.03*sr);s[:k]*=np.linspace(0,1,k);s[-k:]*=np.linspace(1,0,k);j=max(0,int((h-.05)*sr));o[j:j+len(s)]+=s[:n-j]
    print(i+1,h,round(h+b-a,2),'silence',round((H[i+1] if i<10 else 40.05)-(h+b-a),2))
o*=.9/np.abs(o).max();wavfile.write('vo.wav',sr,(o*32767).astype('int16'))
subprocess.check_call('ffmpeg -v error -y -i vo.wav -af rubberband=pitch=.930,acompressor=threshold=-24dB:ratio=3.5:attack=5:release=120:makeup=1,highpass=f=70,equalizer=f=2800:t=q:w=1:g=3 -ar 48000 voc.wav',shell=True)
v=np.zeros(n);y=rd('voc.wav')[:,0][:n];v[:len(y)]=y;v=v/np.sqrt((v[np.abs(v)>.01]**2).mean())*10**(-9.5/20)
env=uf(np.clip(uf(np.abs(v),int(.18*sr))/.05,0,1),int(.15*sr))
nm=lambda x,db:x/np.sqrt((x**2).mean())*10**(db/20)
def loop(f,L,X=2):
    x=rd(f);m=sr*L;k=X*sr;y=x[:m].copy()
    if len(x)>=m+k: w=np.linspace(0,1,k)[:,None]**.5;y[:k]=x[:k]*w+x[m:m+k]*np.linspace(1,0,k)[:,None]**.5
    elif len(x)<m: y=np.concatenate([x,x[:m-len(x)]])
    return np.tile(y,(T//L,1))
IMP=20.40;OUT=21.95
R=lambda a,b:np.clip((t-a)/(b-a),0,1)
g=1+.42*np.cos(2*np.pi*.3*t+1)+.32*np.cos(2*np.pi*.85*t)
w=nm(loop(S+'wind.wav',20),-20)*(.70+.30*g)[:,None];w+=nm(F(np.roll(w,int(7.3*sr),0),900,'high'),-27)*(.4+.6*g)[:,None]
c=nm(F(loop(S+'cloth.wav',10),250,'high'),-27)*(g**1.3)[:,None]
calm=1-.75*R(14.6,16.4)*(1-R(16.9,19.6))             # the sea goes quiet while it pulls back
mer=nm(loop('mer.wav',20),-18)*calm[:,None]
rng=np.random.default_rng(3);gr=F(rng.normal(size=(n,2)),[28,130],'band');gr=nm(gr,-9)*((R(16.6,20.35)**2.2)*(1-R(20.4,21.2)))[:,None]
hi=F(rng.normal(size=(n,2)),[500,5000],'band');hi=nm(hi,-14)*((R(17.8,20.4)**3)*(1-R(20.4,20.9)))[:,None]
b=nm(F(loop(S+'breath.wav',20),120,'high'),-19)*(1-R(19.4,19.6)*(1-R(26.5,28.5)))[:,None]
bed=(w+c+mer)+gr+hi
def add(buf,x,a,b_,at,db,fo=.12,p=0,lp=0):
    x=x[int(a*sr):int(b_*sr)].copy();x=F(x,lp,'low') if lp else x;x=x/np.abs(x).max()*10**(db/20)*np.array([1-max(p,0),1+min(p,0)]);k=int(fo*sr);x[-k:]*=np.linspace(1,0,k)[:,None];j=int(.004*sr);x[:j]*=np.linspace(0,1,j)[:,None]
    i=int(at*sr);x=x[:n-i];buf[i:i+len(x)]+=x
fx=np.zeros((n,2));vg=rd('vague.wav')
add(fx,vg,5.0,8.2,IMP-.05,-.5,.6);add(fx,vg,1.9,3.0,IMP-.02,-2,.2,.2);add(fx,vg,5.0,7.5,IMP+.10,-6,.6,-.4)
add(fx,rd(S+'catch.wav'),.5,1.1,IMP+.35,-4);add(fx,rd(S+'grab.wav'),0,.9,19.55,-8,.1,-.3)
kb=int(.09*sr);tt=np.arange(int(1.1*sr))/sr;boom=np.sin(2*np.pi*(38*tt+30*.12*(1-np.exp(-tt/.12))))*np.exp(-tt*3.6);add(fx,np.stack([boom,boom],1),0,1.1,IMP,-1.5)
add(fx,rd('../cri_A.mp3.wav'),.20,.80,18.72,-5,.06);add(fx,rd('../cri_A.mp3.wav'),.93,2.02,19.85,-1.5,.25)
o=(bed*(1-.72*env*(1-.4*R(18.,20.)*(1-R(21.9,23.))))[:,None])+b*(1-.75*env)[:,None]+fx
# under water : everything is muffled, bubbles only
u=(R(IMP+.18,IMP+.42)*(1-R(OUT-.05,OUT+.10)))[:,None];mu=F(o,420,'low')*1.25
bub=np.zeros((n,2))
for q in range(170):
    a=rng.uniform(IMP+.25,OUT);d=rng.uniform(.03,.10);z=np.arange(int(d*sr))/sr;f0=rng.uniform(160,620);s=np.sin(2*np.pi*(f0*z+f0*2.2*z*z/d))*np.sin(np.pi*z/d)**2*rng.uniform(.02,.12);i=int(a*sr);pp=rng.uniform(.3,1,2);bub[i:i+len(s)]+=s[:,None]*pp
o=o*(1-u)+mu*u+bub
# out of the water : coughing, gasping, water pouring off the steel
tx=F(rd('toux.wav'),110,'high');e=np.sqrt(uf((tx**2).mean(1),int(.30*sr)));tx=tx*(.12/np.maximum(e,.02))[:,None]**.8
seg=tx[int(.2*sr):int(7.4*sr)]*np.linspace(1,.75,int(7.4*sr)-int(.2*sr))[:,None];i=int((OUT-.02)*sr);k=int(1.2*sr);seg[-k:]*=np.linspace(1,0,k)[:,None];o[i:i+len(seg)]+=np.clip(seg,-.6,.6)*(1-.68*env[i:i+len(seg)])[:,None]
dr=F(rng.normal(size=(n,2)),[900,7000],'band')*(1+.8*F(rng.normal(size=(n,2)),25,'low')*30);o+=nm(dr,-20)*((R(OUT-.1,OUT+.05)*np.exp(-np.maximum(t-OUT,0)*.75))*(1-.7*env))[:,None]*2.2
# steps on the grating : one per foot plant of the picture
ps=rd('pas.wav')
STEP=[1.2*q for q in range(1,13)]+[30.6,31.8]+[32.8+1.2*q for q in range(1,7)]
for q,a in enumerate(STEP):
    z=rd(S+'grab.wav')[:int(.35*sr)]*rng.uniform(.8,1);z=z/np.abs(z).max()*10**(-15/20);i=int(((a-.05)%T)*sr);z=z[:n-i];o[i:i+len(z)]+=z*(1-.5*env[i:i+len(z)])[:,None]
th=rd(S+'thunder.wav')
for at,db in((3.1,-16),(8.6,-14),(17.9,-10),(33.6,-13)): add(o,th,0,min(len(th)/sr,6),at,db,1.)
o+=v[:,None]
wavfile.write('raw.wav',sr,(o*.85).astype('float32'))
subprocess.check_call('ffmpeg -v error -y -i raw.wav -af alimiter=limit=0.92:attack=4:release=60:level=false -c:a pcm_s16le ep2.wav && ffmpeg -v error -y -i ep2.wav -b:a 192k ep2_son.mp3',shell=True)
db=lambda x:round(20*np.log10(np.sqrt((x**2).mean())+1e-9),1)
print('voix',db(v[env>.5]),'fond pendant',db((o-v[:,None])[env>.5]),'fond hors',db(o[env<.1]))
m=o.mean(1);print('par seconde',[db(m[i*sr:(i+1)*sr]) for i in range(40)])
