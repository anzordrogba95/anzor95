"""episode 3 finishing : rain on the lens, bloom, grain, and the faint (eyelids) that hides the cut of the loop"""
import numpy as np,sys,glob,os
from PIL import Image
from scipy.ndimage import gaussian_filter as G,zoom,map_coordinates
from multiprocessing import Pool
W,H=1080,1920;S=3;w,h=W//S,H//S;T=48.
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);nx=xx/W*2-1;ny=yy/H*2-1;RR=np.hypot(nx*.8,ny);VG=1-.38*np.clip(RR-.35,0,1)**1.5
r=np.random.default_rng(7);D=[(r.uniform(0,T),r.uniform(1.5,5),r.uniform(0,w),r.uniform(0,h),r.uniform(1.5,5.5)*(1+(r.random()<.10)),r.uniform(0,1)) for q in range(130)]
ly,lx=np.mgrid[0:h,0:w].astype(np.float32);S5=lambda t,a,b:(lambda x:x*x*x*(x*(x*6-15)+10))(min(max((t-a)/(b-a),0),1))
def lens(t):
    Q=np.zeros((h,w),np.float32)
    for t0,L,x,y,R,s in D:
        d=(t-t0)%T
        if d>L: continue
        k=min(d/.05,1)*min((L-d)/.7,1);sl=s*max(0,d-.5)**1.6*9*(R/5);x_=x+1.5*np.sin(sl*.12+x);y_=y+sl;a,b=int(max(y_-R*3,0)),int(min(y_+R*3+1,h));c,e=int(max(x_-R*2,0)),int(min(x_+R*2+1,w))
        if a>=b or c>=e: continue
        X=(lx[a:b,c:e]-x_)/R;Y=(ly[a:b,c:e]-y_)/(R*(1.1+min(sl/40,.7)));Q[a:b,c:e]=np.maximum(Q[a:b,c:e],np.sqrt(np.clip(1-X*X-Y*Y*(1+.35*np.sign(-Y)),0,1))*R*.9*k)
    return G(Q,1.0)
def lids(t):
    """0 eyes open .. 1 shut"""
    k=[(40.5,0),(43.4,.10),(44.2,.42),(44.9,.16),(45.55,.66),(46.15,.34),(46.95,1.),(47.33,1.),(47.72,.25),(47.98,0),(48,0)]
    for (a,u),(b,v) in zip(k,k[1:]):
        if a<=t<=b: return u+(v-u)*S5(t,a,b)
    return 0.
def one(f):
    k=int(os.path.basename(f)[2:6]);t=k/24;a=np.asarray(Image.open(f).convert('RGB').resize((W,H),Image.LANCZOS),np.float32)/255;l=a**2.2
    hh=lens(t);gx=zoom(np.gradient(hh,axis=1),S,order=1);gy=zoom(np.gradient(hh,axis=0),S,order=1);m=np.clip(np.hypot(gx,gy),0,2.)
    if m.max()>.01: q=[yy-gy*36,xx-gx*36];l=np.stack([map_coordinates(l[...,i],q,order=1,mode='mirror') for i in range(3)],-1);hl=np.clip(-(gx*.45+gy*.9)-.55,0,1)**2;l=l*(1-.28*np.clip(m-.5,0,1))[...,None]+(hl*.30)[...,None]*(l.mean((0,1))*3+.03)
    s=l[::4,::4];b=np.stack([zoom(G(np.clip(s[...,i]-.35,0,None),9)+.5*G(np.clip(s[...,i]-.35,0,None),40),4,order=1) for i in range(3)],-1);l=(l+.5*b)*VG[...,None]
    c=lids(t)
    if c>0:
        s=l[::3,::3];sg=.5+c*9;of=int(c*c*16);d=np.stack([G(s[...,i],sg) for i in range(3)],-1);d=.5*(np.roll(d,of,1)+np.roll(d,-of,1));d=np.stack([zoom(d[...,i],3,order=1) for i in range(3)],-1);u=min(1,c*3.);l=l*(1-u)+d*u
        ed=(1-c)*1.25-.0;ly_=np.abs(ny+.05)+.28*nx*nx;li=np.clip((ed-ly_)/.30+.5,0,1);li=li*li*(3-2*li);l=l*(li if c>.02 else 1)[...,None] if c>.25 else l*(1-(1-li)*c/.25)[...,None];l=l*(1-c)**.45
    y=l**(1/2.2);y=y*(1+.14*(y-.35));y+=np.random.default_rng(k).normal(0,.011,(H,W,1))*(1.1-y.mean(-1,keepdims=True))*(1-c*.8)
    Image.fromarray((np.clip(y,0,1)*255).astype('uint8')).save(sys.argv[2]+'/%04d.png'%k,compress_level=1)
if __name__=='__main__':
    os.makedirs(sys.argv[2],exist_ok=True)
    with Pool(4) as p:p.map(one,sorted(glob.glob(sys.argv[1]+'/f_*.png')))
