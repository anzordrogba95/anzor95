import numpy as np,subprocess,os
from scipy.io import wavfile;from scipy.ndimage import uniform_filter1d as uf;from scipy.signal import butter,sosfiltfilt,resample
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sr=48000;T=48;n=sr*T;t=np.arange(n)/sr
F=lambda x,f,k:sosfiltfilt(butter(2,f,k,fs=sr,output='sos'),x,axis=0)
def rd(f):
    x=wavfile.read(f)[1].astype(float);x=x/32768 if abs(x).max()>4 else x;return x if x.ndim==2 else np.stack([x,x],1)
S='../sfx/';E2='../e2/'
x=rd('v1.wav')[:,0]
K=[(.28,4.26),(7.42,11.26),(12.48,14.58),(15.74,17.42),(18.46,21.42),(22.22,23.08),(24.02,26.74),(27.62,29.48),(30.46,32.30),(33.02,34.86),(35.74,36.46),(37.04,41.28),(42.22,44.16),(45.2,45.7),(46.86,49.72)]
H=[.05,5.0,9.8,12.5,15.1,18.38,22.6,26.3,29.0,31.8,34.35,35.45,40.3,42.85,43.95]
o=np.zeros(n);SH=5
for i,((a,b),h) in enumerate(zip(K,H)):
    p,q=max(0,int((a-.05)*sr)),int((b+.1)*sr);s=x[p:q].copy();r=np.sqrt((s[np.abs(s)>.008]**2).mean());s*=(.075/r)**.8*(1.7 if i==SH else 1.25 if i>=13 else 1)
    k=int(.03*sr);s[:k]*=np.linspace(0,1,k);s[-k:]*=np.linspace(1,0,k);j=max(0,int((h-.05)*sr));o[j:j+len(s)]+=s[:n-j]
    print(i+1,h,round(h+b-a,2),'silence',round((H[i+1] if i<len(K)-1 else T+.05)-(h+b-a),2))
o*=.9/np.abs(o).max();wavfile.write('vo.wav',sr,(o*32767).astype('int16'))
subprocess.check_call('ffmpeg -v error -y -i vo.wav -af acompressor=threshold=-30dB:ratio=5:attack=4:release=140:makeup=2,highpass=f=70,equalizer=f=2800:t=q:w=1:g=3 -ar 48000 voc.wav',shell=True)
v=np.zeros(n);y=rd('voc.wav')[:,0][:n];v[:len(y)]=y;v=v/np.sqrt((v[np.abs(v)>.01]**2).mean())*10**(-9.5/20)
env=uf(np.clip(uf(np.abs(v),int(.18*sr))/.028,0,1),int(.15*sr))
db=lambda x:round(20*np.log10(np.sqrt((x**2).mean())+1e-9),1);nm=lambda x,d:x/np.sqrt((x**2).mean())*10**(d/20)
R=lambda a,b:np.clip((t-a)/(b-a),0,1)
def loop(f,L,X=2):                                  # tiled, then its end is cross-faded into its own beginning
    x=rd(f);m=min(len(x),L*sr);k=X*sr;c=x[:m];w=np.linspace(0,1,k)[:,None]**.5;out=np.zeros((n+k,2));p=0
    while p<n+k:
        s=c.copy();s[:k]*=w if p else 1;s[-k:]*=w[::-1];e=min(len(s),n+k-p);out[p:p+e]+=s[:e];p+=m-k
    out[:k]=out[:k]*w+out[n:n+k]*w[::-1];return out[:n]
PO=3.4;SNAP=18.25;CATCH=20.4;g=1+.42*np.cos(2*np.pi*.3*t+1)+.32*np.cos(2*np.pi*.85*t);edge=1-R(46.2,47.2)*(1-R(47.25,47.9))
w=nm(loop('vent.wav',20),-20)*(.75+.25*g)[:,None];w+=nm(F(loop(S+'wind.wav',20),500,'high'),-25)*(.5+.5*g)[:,None]
c=nm(F(loop(S+'cloth.wav',10),250,'high'),-28)*(g**1.3)[:,None]*(1+.9*R(19.5,20)*(1-R(20.4,21)))[:,None]
b=nm(F(loop(S+'breath.wav',20),120,'high'),-19)*(1-R(18.2,18.4)*(1-R(25.,27.)))[:,None]*(1+.35*R(33,38))[:,None]
fx=np.zeros((n,2))
def add(x,a,b_,at,d,fo=.12,p=0,lp=0,rate=1.,buf=None):
    x=x[int(a*sr):int(b_*sr)].copy();x=resample(x,int(len(x)/rate)) if rate!=1 else x;x=F(x,lp,'low') if lp else x;x=x/np.abs(x).max()*10**(d/20)*np.array([1-max(p,0),1+min(p,0)]);k=int(fo*sr);x[-k:]*=np.linspace(1,0,k)[:,None];j=int(.003*sr);x[:j]*=np.linspace(0,1,j)[:,None]
    i=int(at*sr);x=x[:n-i];(fx if buf is None else buf)[i:i+len(x)]+=x
cb=rd('cable.wav');na=rd('nacelle.wav');rc=rd('racl.wav');tt=np.arange(int(3*sr))/sr
# wiping the glass, locked on the strokes of the picture
for a in(.5,1.5,2.5,3.45): add(rc,1.2+.6*(a%2),2.2+.6*(a%2),a-.35,-16,.25)
add(rc,1.2,2.2,47.35,-20,.3)
# steel under tension : a groan that rises, one strand after the other
rng=np.random.default_rng(4);ten=(R(10,18.2)**1.7*(1-R(18.24,18.3)))
ph=2*np.pi*np.cumsum(62+26*R(10,18.2)+4*np.sin(2*np.pi*.7*t))/sr;gro=F((np.sign(np.sin(ph))*.5+rng.normal(size=n)*.6)*(.55+.45*np.sin(2*np.pi*5.3*t+2*np.sin(2*np.pi*.9*t))),[90,900],'band');fx+=nm(gro,-21)[:,None]*ten[:,None]
for at,d,ra in((14.3,-8,1.45),(14.38,-15,1.9),(16.3,-6.5,1.3),(16.42,-13,1.7),(17.6,-5,1.2),(17.74,-11,1.55),(18.0,-12,1.8)):
    add(cb,5.42,6.1,at,d,.3,rng.uniform(-.4,.4),rate=ra);pg=np.sin(2*np.pi*rng.uniform(900,1500)*ra*tt[:int(.5*sr)]*(1-.05*tt[:int(.5*sr)]))*np.exp(-tt[:int(.5*sr)]*11);add(np.stack([pg,pg],1),0,.5,at,d-13,.1)
add(cb,5.42,7.0,SNAP,-.5,.5);add(cb,5.42,6.6,SNAP+.03,-5,.5,rate=.7)
bo=np.sin(2*np.pi*(40*tt+30*.12*(1-np.exp(-tt/.12))))*np.exp(-tt*3.4);bo=np.stack([bo,bo],1);add(bo,0,1.1,SNAP,-3);add(bo,0,1.1,CATCH,-2)
add(na,.5,2.4,SNAP+.32,-4.5,.5);add(na,1.35,2.4,19.35,-3.5,.5,rate=.9);add(rd(S+'catch.wav'),.5,1.6,CATCH-.04,-3,.3);add(na,2.7,3.1,21.3,-13);add(na,1.4,2.0,26.9,-15,.3,lp=1800,rate=.8)
wh=F(rng.normal(size=(n,2)),[300,4200],'band');fx+=nm(wh,-15)*((R(19.5,20.3)**1.5)*(1-R(20.4,20.55)))[:,None]
def cri(f,a,L,at,d,fo,ra=1.):
    y=F(rd(f),120,'high')[int(a*sr):int((a+L)*sr)].copy();y=resample(y,int(len(y)/ra));y/=np.sqrt((y**2).mean());y=np.tanh(y*.55)/.55*10**(d/20);k=int(fo*sr);y[-k:]*=np.linspace(1,0,k)[:,None];j=int(.006*sr);y[:j]*=np.linspace(0,1,j)[:,None];i=int(at*sr);fx[i:i+len(y)]+=y
cri(E2+'cri2.wav',.08,.62,19.0,-9.5,.05);cri('cri2.wav',.10,.95,19.52,-6.5,.05,.93)          # startled shout, then the fall : cut by the rope
pn=F(rd(S+'panic.wav'),120,'high')[int(PO*sr):];e=np.sqrt(uf((pn**2).mean(1),int(.3*sr)));pn=pn*(.11/np.maximum(e,.02))[:,None]**.8;L=min(len(pn),int(7*sr));seg=np.clip(pn[:L],-.6,.6)*1.25;k=int(1.2*sr);seg[-k:]*=np.linspace(1,0,k)[:,None];i=int((CATCH+.12)*sr)
bed=(w+c)*(1-.5*R(18.1,18.2)*(1-R(18.3,18.9)))[:,None]
o=bed*(1-.72*env)[:,None]+b*(1-.75*env)[:,None]+fx*(1-np.where((t>18.34)&(t<19.0),.66,.45)*env)[:,None]
o[i:i+L]+=seg*(1-.72*env[i:i+L])[:,None]
# the heart : hurried after the fall, then slower and slower until the black-out
hb=[];a=33.5;st=.62
while a<47.1: hb.append(a);a+=st;st*=1.035
hs=np.sin(2*np.pi*(46*tt+20*.05*(1-np.exp(-tt/.05))))*np.exp(-tt*13);hs=np.stack([hs,hs],1)
HB=np.zeros((n,2))
for a in hb:
    d=-17+10*min(1,max(0,(a-34)/10));add(hs,0,.4,a,d,buf=HB);add(hs,0,.4,a+.20,d-4,buf=HB) if a<46.8 else 0
# fainting : the world goes dull
u=(R(44.8,46.9)*(1-R(47.3,47.85)))[:,None];o=o*(1-u)+F(o,420,'low')*.75*u;o*=(1-.55*R(46.6,47.1)*(1-R(47.25,47.8)))[:,None];o+=HB*(1-.35*env)[:,None]
ga=rd(S+'breath.wav')
th=rd(S+'thunder.wav')
for at,d in((6.5,-15),(13.4,-15),(30.6,-14),(37.8,-16)): add(th,0,min(len(th)/sr,6),at,d,1.,buf=o)
bg=o.copy();o=o+v[:,None]*(1-.0*u)
wavfile.write('raw.wav',sr,(o*.85).astype('float32'));subprocess.check_call('ffmpeg -v error -y -i raw.wav -af alimiter=limit=0.92:attack=4:release=60:level=false -c:a pcm_s16le ep3_en.wav',shell=True)
print('voix',db(v[env>.5]),'par seconde',[db(o.mean(1)[i*sr:(i+1)*sr]) for i in range(T)])
for (a,b_),h in zip(K,H): q=(t>h)&(t<h+b_-a)&(env>.5);print(h,'ecart voix/fond',round(db(v[q])-db(bg[q]),1))
y=wavfile.read('ep3_en.wav')[1]/32768;k=int(.012*sr);w_=np.linspace(0,1,k)[:,None];m_=(y[0]+y[-1])/2;y[:k]=m_*(1-w_)+y[:k]*w_;y[-k:]=y[-k:]*(1-w_)+m_*w_;wavfile.write('ep3_en.wav',sr,(np.clip(y,-1,1)*32767).astype('int16'));print(len(y)/sr,abs(y).max(),abs(y[0]-y[-1]).max())
