"""episode 2 finishing : water drops and sheets on the lens, bloom, contrast, grain"""
import numpy as np,sys,glob,os
from PIL import Image
from scipy.ndimage import gaussian_filter as G,zoom,map_coordinates
from multiprocessing import Pool
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ep1_pylone'))
from nz import fbmv
W,H=1080,1920;S=3;w,h=W//S,H//S;T=40.;OUT=21.95;IMP=20.42
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);VG=1-.40*np.clip(np.hypot((xx/W*2-1)*.8,yy/H*2-1)-.35,0,1)**1.5
r=np.random.default_rng(5);D=[]
for q in range(150):                                   # rain drops : land, cling, slide down, dry ; periodic
    D.append((r.uniform(0,T),r.uniform(1.5,5.5),r.uniform(0,w),r.uniform(0,h),r.uniform(1.6,6.5)*(1+(r.random()<.12)),r.uniform(0,1)))
for q in range(120): D.append((OUT+r.exponential(.5),r.uniform(1.2,6),r.uniform(0,w),r.uniform(0,h),r.uniform(2.5,11),r.uniform(.2,1)))
ly,lx=np.mgrid[0:h,0:w].astype(np.float32)
def lens(t):
    H_=np.zeros((h,w),np.float32)
    for t0,L,x,y,R,s in D:
        d=(t-t0)%T
        if d>L or IMP<t<OUT: continue
        k=min(d/.05,1)*min((L-d)/.7,1);sl=s*max(0,d-.5)**1.6*9*(R/5);x_=x+1.5*np.sin(sl*.12+x);y_=y+sl
        a,b=int(max(y_-R*3,0)),int(min(y_+R*3+1,h));c,e=int(max(x_-R*2,0)),int(min(x_+R*2+1,w))
        if a>=b or c>=e: continue
        X=(lx[a:b,c:e]-x_)/R;Y=(ly[a:b,c:e]-y_)/(R*(1.1+min(sl/40,.7)));H_[a:b,c:e]=np.maximum(H_[a:b,c:e],np.sqrt(np.clip(1-X*X-Y*Y*(1+.35*np.sign(-Y)),0,1))*R*.9*k)
    d=t-OUT
    if -.05<d<2.6:                                     # the sheet of water running off
        n=fbmv(np.stack([lx/38,(ly/120-d*3.2),0*lx+d*.9],-1).reshape(-1,3).astype(float),4).reshape(h,w);H_+=np.clip(n+.55-d*.42,0,1)*17*max(0,1-d/2.6)**.7
    if IMP-.5<t<IMP: H_+=r0(t)
    return G(H_,1.0)
def r0(t): u=(t-IMP+.5)/.5;n=fbmv(np.stack([lx/9,ly/9,0*lx+int(t*24)],-1).reshape(-1,3).astype(float),3).reshape(h,w);return np.clip(n-.42+.35*u,0,1)*14*u
def one(f):
    k=int(os.path.basename(f)[2:6]);t=k/24;a=np.asarray(Image.open(f).convert('RGB').resize((W,H),Image.LANCZOS),np.float32)/255;l=a**2.2
    hh=lens(t);gx=zoom(np.gradient(hh,axis=1),S,order=1);gy=zoom(np.gradient(hh,axis=0),S,order=1);m=np.clip(np.hypot(gx,gy),0,2.)
    if m.max()>.01:
        q=[yy-gy*36,xx-gx*36];l=np.stack([map_coordinates(l[...,i],q,order=1,mode='mirror') for i in range(3)],-1)
        hl=np.clip(-(gx*.45+gy*.9)-.55,0,1)**2;l=l*(1-.28*np.clip(m-.5,0,1))[...,None]+(hl*.30)[...,None]*(l.mean((0,1))*3+.03)
    s=l[::4,::4];b=np.stack([zoom(G(np.clip(s[...,i]-.35,0,None),12)+.6*G(np.clip(s[...,i]-.35,0,None),45),4,order=1) for i in range(3)],-1);l=(l+.55*b)*VG[...,None]
    y=l**(1/2.2);y=y*(1+.16*(y-.35));y+=np.random.default_rng(k).normal(0,.013,(H,W,1))*(1.1-y.mean(-1,keepdims=True))
    Image.fromarray((np.clip(y,0,1)*255).astype('uint8')).save(sys.argv[2]+'/%04d.png'%k,compress_level=1)
if __name__=='__main__':
    os.makedirs(sys.argv[2],exist_ok=True)
    with Pool(4) as p:p.map(one,sorted(glob.glob(sys.argv[1]+'/f_*.png')))
