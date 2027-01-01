import numpy as np,subprocess,os
from scipy.io import wavfile;from scipy.ndimage import uniform_filter1d as uf;from scipy.signal import butter,sosfiltfilt,resample
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sr=48000;T=50;n=sr*T;t=np.arange(n)/sr
F=lambda x,f,k:sosfiltfilt(butter(2,f,k,fs=sr,output='sos'),x,axis=0)
def rd(f):
    x=wavfile.read(f)[1].astype(float);x=x/32768 if abs(x).max()>4 else x;return x if x.ndim==2 else np.stack([x,x],1)
S='../sfx/';E3='../e3/'
x=rd('v1.wav')[:,0]
K=[(.23,4.34),(7.06,11.11),(12.25,14.72),(16.02,17.59),(18.85,22.61),(23.30,23.91),(25.06,26.44),(27.54,29.84),(30.99,32.86),(33.43,35.54),(36.60,38.42),(39.61,40.86),(41.51,43.55),(44.83,46.85),(48.18,48.73),(49.76,52.22)]
H=[.05,5.0,9.7,12.8,15.1,19.25,23.6,26.1,29.5,31.8,35.1,37.55,39.3,42.1,44.75,45.95]
o=np.zeros(n);SH=5
for i,((a,b),h) in enumerate(zip(K,H)):
    p,q=max(0,int((a-.05)*sr)),int((b+.1)*sr);s=x[p:q].copy();r=np.sqrt((s[np.abs(s)>.008]**2).mean());s*=(.075/r)**.8*(1.7 if i==SH else 1.3 if i>=13 else 1)
    k=int(.03*sr);s[:k]*=np.linspace(0,1,k);s[-k:]*=np.linspace(1,0,k);j=max(0,int((h-.05)*sr));o[j:j+len(s)]+=s[:n-j];print(i+1,h,round(h+b-a,2),'silence',round((H[i+1] if i<len(K)-1 else T+.05)-(h+b-a),2))
o*=.9/np.abs(o).max();wavfile.write('vo.wav',sr,(o*32767).astype('int16'))
subprocess.check_call('ffmpeg -v error -y -i vo.wav -af acompressor=threshold=-30dB:ratio=5:attack=4:release=140:makeup=2,highpass=f=70,equalizer=f=2800:t=q:w=1:g=3 -ar 48000 voc.wav',shell=True)
v=np.zeros(n);y=rd('voc.wav')[:,0][:n];v[:len(y)]=y;v=v/np.sqrt((v[np.abs(v)>.01]**2).mean())*10**(-9.5/20)
env=uf(np.clip(uf(np.abs(v),int(.18*sr))/.028,0,1),int(.15*sr))
db=lambda x:round(float(20*np.log10(np.sqrt((x**2).mean())+1e-9)),1);nm=lambda x,d:x/np.sqrt((x**2).mean())*10**(d/20)
R=lambda a,b:np.clip((t-a)/(b-a),0,1)
def loop(f,L,X=2):
    x=rd(f);m=min(len(x),L*sr);k=X*sr;c=x[:m];w=np.linspace(0,1,k)[:,None]**.5;out=np.zeros((n+k,2));p=0
    while p<n+k:
        s=c.copy();s[:k]*=w if p else 1;s[-k:]*=w[::-1];e=min(len(s),n+k-p);out[p:p+e]+=s[:e];p+=m-k
    out[:k]=out[:k]*w+out[n:n+k]*w[::-1];return out[:n]
rng=np.random.default_rng(4);fx=np.zeros((n,2));tt=np.arange(3*sr)/sr
def add(x,a,b_,at,d,fo=.12,p=0,lp=0,rate=1.,buf=None):
    x=x[int(a*sr):int(b_*sr)].copy();x=resample(x,int(len(x)/rate)) if rate!=1 else x;x=F(x,lp,'low') if lp else x;x=x/np.abs(x).max()*10**(d/20)*np.array([1-max(p,0),1+min(p,0)]);k=int(fo*sr);x[-k:]*=np.linspace(1,0,k)[:,None];j=int(.003*sr);x[:j]*=np.linspace(0,1,j)[:,None]
    i=int(at*sr);x=x[:n-i];(fx if buf is None else buf)[i:i+len(x)]+=x
H1,H2,TAUT=19.0,19.95,20.45;st=lambda m:np.stack([m,m],1)
# inside the helmet : air flow, fan, low drone. After the cut the structure is gone, only the suit is left
amb=nm(loop('casque.wav',20),-24);dr=np.sin(2*np.pi*48*t+1.5*np.sin(2*np.pi*.08*t))*(.6+.4*np.sin(2*np.pi*.12*t))+.5*np.sin(2*np.pi*72.3*t);dr=nm(st(dr),-25)*(.35+.9*R(14.5,18.8)*(1-R(20.6,22))+.75*R(33,42))[:,None]
wd=nm(F(loop(S+'wind.wav',20),[140,620],'band'),-27)*(.35+.65*R(21,24))[:,None]
b=nm(F(loop(S+'breath.wav',20),[130,5200],'band'),-16.5)*(1-R(18.9,19.1)*(1-R(25.6,27.6)))[:,None]*(1+.30*R(33,38))[:,None]
deb=rd('debris.wav');vi=rd('visiere.wav');cb=rd(E3+'cable.wav');na=rd(E3+'nacelle.wav');gr=rd(S+'grab.wav')
# ratchet : clicks carried by the glove
def clic(at,d): m=int(.05*sr);add(st((rng.normal(size=m)*.5+np.sin(2*np.pi*1900*tt[:m])+.8*np.sin(2*np.pi*760*tt[:m]))*np.exp(-tt[:m]*120)),0,.05,at,d,.01,lp=3600)
for a in np.arange(.2,4.6,1.25):
    for q in range(6): clic(a+.07*q,-25)
for a in(5.3,6.45,7.6,8.75):
    for q in range(4): clic(a+.05*q,-22)
    add(na,1.4,1.9,a+.33,-21,.2,lp=900,rate=.7)
add(gr,0,min(.6,len(gr)/sr),9.75,-20,.1,lp=1500)
# radio : bursts of static, then a warning tone when the air goes down
for a,l in((.0,.0),(4.55,.35),(14.4,.5),(22.9,.5),(25.3,.4),(34.1,.7),(36.95,.4),(44.25,.35)):
    if l: m=int(l*sr);z=F(rng.normal(size=m),[700,3200],'band')*(rng.random(m//400+1).repeat(400)[:m]>.25);add(st(z),0,l,a,-20,.05)
for a in np.arange(38.9,46.5,1.25):
    for q in(0,.18): m=int(.11*sr);z=np.sin(2*np.pi*1180*tt[:m])*np.hanning(m)+.3*np.sin(2*np.pi*2360*tt[:m])*np.hanning(m);add(st(z),0,.11,a+q,-23+3*min(1,(a-38.9)/3),.02)
# the cloud arrives : pings felt in the hands, denser and denser
for at in np.sort(14.9+4.1*rng.random(46)**.55): k=rng.uniform(0,2.2);add(deb,k,k+.25,at,-27+11*((at-14.9)/4.1)**1.5,.12,rng.uniform(-.5,.5),rate=rng.uniform(.9,1.5))
bo=lambda f,dec:st(np.sin(2*np.pi*(f*tt+f*.8*.12*(1-np.exp(-tt/.12))))*np.exp(-tt*dec))
for h,d in((16.6,-10),(17.7,-7.5),(18.5,-5.)): add(bo(36,2.6),0,1.6,h,d);add(deb,.3,1.3,h,d-2,.5,lp=1500,rate=.8)
for h,d in((H1,-1.5),(H2,-.5)): add(bo(40,2.4),0,1.8,h,d);add(deb,.25,2.3,h,d-.5,.6,lp=3800);add(na,.5,2.2,h+.03,d-4,.5,lp=2600,rate=.8)
add(cb,5.42,7.0,TAUT,-2.,.5);add(bo(52,5),0,.8,TAUT,-5)
def cri(f,a,L,at,d,fo,ra=1.):
    y=F(rd(f),[170,5200],'band')[int(a*sr):int((a+L)*sr)].copy();y=resample(y,int(len(y)/ra));y/=np.sqrt((y**2).mean());y=np.tanh(y*.55)/.55*10**(d/20);k=int(fo*sr);y[-k:]*=np.linspace(1,0,k)[:,None];j=int(.006*sr);y[:j]*=np.linspace(0,1,j)[:,None];i=int(at*sr)
    for dl,g in((0,1.),(.0031,.35),(.0067,-.22)): q=i+int(dl*sr);fx[q:q+len(y)]+=y*g          # closed helmet
cri('cri1.wav',.02,.72,19.97,-9.,.05);cri('cri1.wav',.98,2.45,20.72,-7.,.9,.96)
pn=F(rd(S+'panic.wav'),[140,5500],'band')[int(3.4*sr):];e=np.sqrt(uf((pn**2).mean(1),int(.3*sr)));pn=pn*(.11/np.maximum(e,.02))[:,None]**.8;L=min(len(pn),int(5*sr));seg=np.clip(pn[:L],-.6,.6)*1.35;k=int(1.4*sr);seg[-k:]*=np.linspace(1,0,k)[:,None];k=int(.3*sr);seg[:k]*=np.linspace(0,1,k)[:,None];i=int(22.75*sr)
# visor
add(vi,.95,1.7,39.2,-9,.3);add(vi,.95,1.7,40.9,-1.5,.3);add(vi,2.55,3.9,40.95,-5,.4);add(vi,1.7,3.9,42.0,-13,.5,.3);add(vi,1.7,3.9,44.3,-14,.5,-.3)
le=F(rng.normal(size=(n,2)),[2600,9000],'band');fx+=nm(le,-27)*(R(40.9,41.3)*(1-R(48.4,49))*(.8+.2*np.sin(2*np.pi*7*t)))[:,None]
bed=(amb+dr+wd)*(1-.5*R(18.95,19)*(1-R(19.4,20)))[:,None]
o=bed*(1-.60*env)[:,None]+b*(1-.75*env)[:,None]+fx*(1-np.where((t>19.1)&(t<19.97),.78,.66)*env)[:,None];o[i:i+L]+=seg*(1-.72*env[i:i+L])[:,None]
hs=st(np.sin(2*np.pi*(46*tt+20*.05*(1-np.exp(-tt/.05))))*np.exp(-tt*13));HB=np.zeros((n,2));a=23.;sp=.50
while a<48.9:
    d=-15+8*min(1,max(0,(a-30)/12));add(hs,0,.4,a,d,buf=HB);add(hs,0,.4,a+.19,d-4,buf=HB) if a<48.6 else 0;a+=sp;sp=min(sp*(1.008 if a<41 else 1.05),1.15)
u=(R(46.4,48.8)*(1-R(49.3,49.85)))[:,None];o=o*(1-u)+F(o,380,'low')*.75*u;o*=(1-.6*R(48.3,48.9)*(1-R(49.25,49.8)))[:,None];o+=HB*(1-.35*env)[:,None]
bg=o.copy();o=o+v[:,None];wavfile.write('raw.wav',sr,(o*.85).astype('float32'));subprocess.check_call('ffmpeg -v error -y -i raw.wav -af alimiter=limit=0.92:attack=4:release=60:level=false -c:a pcm_s16le ep4_en.wav',shell=True)
print('voix',db(v[env>.5]),'par seconde',[db(o.mean(1)[i*sr:(i+1)*sr]) for i in range(T)])
for (a,b_),h in zip(K,H): q=(t>h)&(t<h+b_-a)&(env>.5);print(h,'ecart voix/fond',round(db(v[q])-db(bg[q]),1))
y=wavfile.read('ep4_en.wav')[1]/32768;k=int(.012*sr);w_=np.linspace(0,1,k)[:,None];m_=(y[0]+y[-1])/2;y[:k]=m_*(1-w_)+y[:k]*w_;y[-k:]=y[-k:]*(1-w_)+m_*w_;wavfile.write('ep4_en.wav',sr,(np.clip(y,-1,1)*32767).astype('int16'));print(len(y)/sr,abs(y).max(),abs(y[0]-y[-1]).max())
