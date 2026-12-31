import numpy as np,subprocess
from scipy.io import wavfile;from scipy.ndimage import uniform_filter1d as uf;from scipy.signal import butter,sosfiltfilt
sr=48000;T=40;n=sr*T;t=np.arange(n)/sr
F=lambda x,f,k:sosfiltfilt(butter(2,f,k,fs=sr,output='sos'),x,axis=0)
def rd(f):
    x=wavfile.read(f)[1].astype(float);x=x/32768 if abs(x).max()>4 else x;return x if x.ndim==2 else np.stack([x,x],1)
S='../sfx/'
# --- voice : placed phrase by phrase, a little lower and darker than recorded
x=rd('v_en.wav')[:,0]
K=[(.26,4.62),(7.66,12.16),(13.36,15.52),(16.94,17.82),(18.58,19.22),(20.3,21.16),(21.54,22.56),(22.78,24.08),(24.84,25.54),(26.56,28.94),(29.98,32.12),(33.22,37.92),(40.96,42.84),(43.88,46.96)]
H=[.05,5.15,9.95,12.4,13.6,14.6,15.7,16.9,18.24,22.95,25.85,28.5,34.1,36.6]
o=np.zeros(n)
for i,((a,b),h) in enumerate(zip(K,H)):
    p,q=max(0,int((a-.05)*sr)),int((b+.1)*sr);s=x[p:q].copy();r=np.sqrt((s[np.abs(s)>.008]**2).mean());s*=(.075/r)**.8*(1.5 if i==8 else 1)
    k=int(.03*sr);s[:k]*=np.linspace(0,1,k);s[-k:]*=np.linspace(1,0,k);j=max(0,int((h-.05)*sr));o[j:j+len(s)]+=s[:n-j]
    print(i+1,h,round(h+b-a,2),'silence',round((H[i+1] if i<13 else 40.05)-(h+b-a),2))
o*=.9/np.abs(o).max();wavfile.write('vo_en.wav',sr,(o*32767).astype('int16'))
subprocess.check_call('ffmpeg -v error -y -i vo_en.wav -af acompressor=threshold=-30dB:ratio=5:attack=4:release=140:makeup=2,highpass=f=70,equalizer=f=2800:t=q:w=1:g=3 -ar 48000 voc_en.wav',shell=True)
v=np.zeros(n);y=rd('voc_en.wav')[:,0][:n];v[:len(y)]=y;v=v/np.sqrt((v[np.abs(v)>.01]**2).mean())*10**(-9.5/20)
env=uf(np.clip(uf(np.abs(v),int(.18*sr))/.028,0,1),int(.15*sr))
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
bed=((w+c+mer)+gr+hi)*(1-.58*R(18.9,19.0)*(1-R(20.36,20.44)))[:,None]
def add(buf,x,a,b_,at,db,fo=.12,p=0,lp=0):
    x=x[int(a*sr):int(b_*sr)].copy();x=F(x,lp,'low') if lp else x;x=x/np.abs(x).max()*10**(db/20)*np.array([1-max(p,0),1+min(p,0)]);k=int(fo*sr);x[-k:]*=np.linspace(1,0,k)[:,None];j=int(.004*sr);x[:j]*=np.linspace(0,1,j)[:,None]
    i=int(at*sr);x=x[:n-i];buf[i:i+len(x)]+=x
fx=np.zeros((n,2));vg=rd('vague.wav')
add(fx,vg,5.0,8.2,IMP-.05,-.5,.6);add(fx,vg,1.9,3.0,IMP-.02,-2,.2,.2);add(fx,vg,5.0,7.5,IMP+.10,-6,.6,-.4)
add(fx,rd(S+'catch.wav'),.5,1.1,IMP+.35,-4);add(fx,rd(S+'grab.wav'),0,.9,19.55,-8,.1,-.3)
kb=int(.09*sr);tt=np.arange(int(1.1*sr))/sr;boom=np.sin(2*np.pi*(38*tt+30*.12*(1-np.exp(-tt/.12))))*np.exp(-tt*3.6);add(fx,np.stack([boom,boom],1),0,1.1,IMP,-1.5)
CR=rd('cri2.wav');
def cri(a,L,at,db,fo):
    y=F(CR,120,'high')[int(a*sr):int((a+L)*sr)].copy();y/=np.sqrt((y**2).mean());y=np.tanh(y*.55)/.55*10**(db/20);k=int(fo*sr);y[-k:]*=np.linspace(1,0,k)[:,None];j=int(.006*sr);y[:j]*=np.linspace(0,1,j)[:,None];i=int(at*sr);fx[i:i+len(y)]+=y
cri(.08,.78,18.96,-9.5,.05);cri(.88,2.0,19.72,-6.5,.5)      # panic in two beats : startled shout, then the long scream cut by the water
o=(bed*(1-.72*env*(1-.4*R(18.,20.)*(1-R(21.9,23.))))[:,None])+b*(1-.75*env)[:,None]+fx
# under water : everything is muffled, bubbles only
u=(R(IMP+.18,IMP+.42)*(1-R(OUT-.05,OUT+.10)))[:,None];mu=F(o,420,'low')*.9
def under(x,a,at,L,db,lp):
    y=F(x,lp,'low')[int(a*sr):int((a+L)*sr)].copy();y=nm(y,db);k=int(.12*sr);y[:k]*=np.linspace(0,1,k)[:,None];y[-k:]*=np.linspace(1,0,k)[:,None];z=np.zeros((n,2));i=int(at*sr);z[i:i+len(y)]=y;return z
L=OUT-IMP-.10
bub=under(rd('sous1.wav'),3.25,IMP+.15,L,-15,2600)+under(rd('sous2.wav'),4.05,IMP+.15,L,-18,1800)      # real water rushing round the ears, no synthetic bubbles
bub+=under(rd('eau_cri1.wav'),.32,IMP+.33,OUT-IMP-.36,-11.5,1500)                                        # his own scream, smothered by the water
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
wavfile.write('raw_en.wav',sr,(o*.85).astype('float32'))
subprocess.check_call('ffmpeg -v error -y -i raw_en.wav -af alimiter=limit=0.92:attack=4:release=60:level=false -c:a pcm_s16le ep2_en.wav',shell=True)
db=lambda x:round(20*np.log10(np.sqrt((x**2).mean())+1e-9),1)
print('voix',db(v[env>.5]),'fond pendant',db((o-v[:,None])[env>.5]),'fond hors',db(o[env<.1]))
m=o.mean(1);print('par seconde',[db(m[i*sr:(i+1)*sr]) for i in range(40)])

for a,b in((0,4.5),(5.1,9.6),(9.9,12.1),(12.4,14.3),(14.6,18.2),(18.24,18.94),(22.95,25.3),(25.85,28),(28.5,33.2),(34.1,36),(36.6,39.7)):
    q=(t>a)&(t<b)&(env>.5);print(a,'ecart voix/fond',round(db(v[q])-db((o-v[:,None])[q]),1))
y=wavfile.read('ep2_en.wav')[1]/32768;k=int(.012*sr);w_=np.linspace(0,1,k)[:,None];m_=(y[0]+y[-1])/2;y[:k]=m_*(1-w_)+y[:k]*w_;y[-k:]=y[-k:]*(1-w_)+m_*w_;wavfile.write('ep2_en.wav',sr,(np.clip(y,-1,1)*32767).astype('int16'));print(len(y)/sr,abs(y).max(),abs(y[0]-y[-1]).max())
