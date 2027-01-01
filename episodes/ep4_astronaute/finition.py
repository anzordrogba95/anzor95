"""episode 4 finishing : helmet visor (rim, breath, cracks), sun glare, bloom, grain, and the faint that hides the cut"""
import numpy as np,sys,glob,os,math
_H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,_H)
import scene_ep4 as E
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as G,zoom,map_coordinates
from multiprocessing import Pool
W,H=1080,1920;CR=(39.2,40.9)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);nx=xx/W*2-1;ny=yy/H*2-1;S5=lambda t,a,b:(lambda x:x*x*x*(x*(x*6-15)+10))(min(max((t-a)/(b-a),0),1))
rim=(np.abs(nx)/1.06)**4.5+(np.abs(ny+.02)/1.03)**6;VG=(1-.30*np.clip(np.hypot(nx*.8,ny)-.35,0,1)**1.5)*(1-.97*(lambda u:u*u*(3-2*u))(np.clip((rim-.62)/.42,0,1)));ARC=np.exp(-((rim-.70)/.05)**2)*np.clip(-ny*.9+nx*.5,0,1)**2
def crack():
    """arrival time of every crack line, thin and wide version"""
    r=np.random.default_rng(3);a=Image.new('F',(W,H),999.);b=Image.new('F',(W,H),999.);da,db=ImageDraw.Draw(a),ImageDraw.Draw(b);Q=[];c=np.array([.25*W,.30*H])
    def grow(p,an,L,t0,v,w,lv):
        t=t0;d=0
        while d<L:
            st=r.uniform(14,46);an+=r.normal(0,.16);q=p+st*np.array([math.cos(an),math.sin(an)]);t2=t+st/v;Q.append((t2,p,q,w));p=q;t=t2;d+=st;v*=.985
            if lv<2 and r.random()<.13: grow(p,an+r.choice([-1,1])*r.uniform(.4,1.),(L-d)*r.uniform(.25,.7),t,v*.7,max(1,w-1),lv+1)
    for k in range(6): grow(c,k*6.28/6+r.normal(0,.25),r.uniform(60,150),CR[0],r.uniform(900,2000),2,1)
    for k in range(11): grow(c,k*6.28/11+r.normal(0,.2),r.uniform(420,1350),CR[1],r.uniform(1400,3600),2,0)
    for k in range(4): grow(c+r.normal(0,120,2),r.uniform(0,6.28),r.uniform(300,700),CR[1]+r.uniform(1.,4.5),r.uniform(120,260),2,1)
    for R in(38,80,140):
        t=CR[1]+.02
        for k in range(14):
            if r.random()<.6: u=k*6.28/14;v=u+6.28/14;Q.append((t+R/2500,c+R*np.array([math.cos(u),math.sin(u)])*r.uniform(.9,1.1),c+R*np.array([math.cos(v),math.sin(v)])*r.uniform(.9,1.1),1))
    for t,p,q,w in sorted(Q,key=lambda z:-z[0]): da.line([*p,*q],fill=t,width=w);db.line([*p,*q],fill=t,width=9)
    return np.asarray(a),np.asarray(b)
CA,CB=crack()
_n=np.random.default_rng(5);NZ=sum(zoom(_n.normal(0,1,(k*16//9+3,k+3)),(H/(k*16//9+3)+.02,W/(k+3)+.02),order=3)[:H,:W]*a for k,a in((5,.5),(14,.25),(40,.12)))
LK=[(43.6,0),(45.4,.12),(46.1,.42),(46.8,.18),(47.5,.62),(48.1,.34),(48.85,1.),(49.33,1.),(49.72,.25),(49.98,0),(50,0)]
def lids(t):
    for (a,u),(b,v) in zip(LK,LK[1:]):
        if a<=t<=b: return u+(v-u)*S5(t,a,b)
    return 0.
def fog(t): return (.10+.22*S5(t,20.5,24)+.20*S5(t,34,39)+.30*S5(t,42,47))*(1-S5(t,49,49.4)) if t>0 else .1
def one(f):
    k=int(os.path.basename(f)[2:6]);t=k/24;l=(np.asarray(Image.open(f).convert('RGB').resize((W,H),Image.LANCZOS),np.float32)/255)**2.2;tw=E.wrap(t)
    cr=t>CR[0] and t<49.1
    if cr:
        on=np.clip((t-CB)*30,0,1)*(CB<900);hh=G(on,2.2);gy,gx=np.gradient(hh);m=(np.abs(gx)+np.abs(gy))>.002;q=[yy-gy*95,xx-gx*95];l=np.where(m[...,None],np.stack([map_coordinates(l[...,i],q,order=1,mode='mirror') for i in range(3)],-1),l)
    # glare of the sun through the glass
    sd=E.sundir(tw);M=np.array(E.cam(tw))[:3,:3];d=M.T@sd;el=E.S1(tw,E.SUNEL);vis=E.S(el,-E.HZ-.5,-E.HZ+2);T_=math.tan(math.radians(47))
    if d[2]<-.1 and vis>0:
        sx,sy=d[0]/-d[2]/(T_*9/16),-d[1]/-d[2]/T_
        if abs(sx)<1.25 and abs(sy)<1.2:
            px,py=int((sx+1)/2*W),int((sy+1)/2*H);w_=l[max(py-9,0):py+10,max(px-9,0):px+10];hit=vis*(1. if w_.size==0 else float(np.clip((w_.mean(-1).max()-.55)/.3,0,1)));low=E.S(el,-E.HZ,-5);col=np.array([1.,.55+.38*low,.25+.6*low])
            if hit>0:
                dx=(xx-(sx+1)/2*W)/W;dy=(yy-(sy+1)/2*H)/W;rr=np.hypot(dx,dy)+1e-4;an=np.arctan2(dy,dx);g=.010/(rr+.008)+.9*np.exp(-(rr/.05)**2)+.07*np.exp(-rr/.26)+.05*np.exp(-np.abs(dy)*130)*np.exp(-np.abs(dx)*2.2)+.06*np.abs(np.cos(an*3+.4))**60*np.exp(-rr*3.2)*2
                l=l+(g*hit)[...,None]*col
                for a_,R,c_ in((-.45,.055,(.10,.35,.5)),(-.8,.11,(.35,.18,.5)),(.5,.03,(.5,.4,.1))): gx_,gy_=xx/W-(.5+a_*sx/2),(yy-H/2)/W-a_*sy/2*H/W;l=l+(np.clip((R-np.hypot(gx_,gy_))/.006,0,1)*.045*hit)[...,None]*np.array(c_)
    s=l[::4,::4];b=np.stack([zoom(G(np.clip(s[...,i]-.45,0,None),8)+.5*G(np.clip(s[...,i]-.45,0,None),36),4,order=1) for i in range(3)],-1);l=l+.42*b
    for t0,kq in((E.H1,.55),(E.H2,.85),(E.TAUT,.25)):                      # white of the shock
        if t0<=t<t0+.5: l=l+kq*math.exp(-(t-t0)*13)*np.array([1,.93,.82])
    br=.5+.5*math.sin(6.283*t/(2.4 if t>21 else 3.2));fo=fog(tw);mk=np.clip(fo*(1.25+.5*br)-.55*np.hypot(nx*1.0,(ny-.62)*.95)+.09*NZ,0,1)*min(1,fo*3)
    if mk.max()>.01: s=l[::4,::4];bl=np.stack([zoom(G(s[...,i],9),4,order=1) for i in range(3)],-1);mk=np.clip(mk*1.05,0,.60)[...,None];l=l*(1-mk)+(bl*.85+bl.mean((0,1))*.45+np.array([.010,.012,.015]))*mk
    if cr:
        a=np.clip((t-CA)*30,0,1)*(CA<900);amb=.05+1.5*l.mean();gl=np.clip(G(a,1.1)*1.5,0,1);l=l*(1-.35*G(on,1.5))[...,None]+(gl*(.35+.65*np.clip(.5+NZ,0,1))*min(.75,amb*2.2+.22))[...,None]*np.array([.85,.95,1.]);
    l=(l+ARC[...,None]*np.array([.035,.045,.06])*(.3+l.mean()))*VG[...,None];c=lids(t)
    if c>0:
        s=l[::3,::3];sg=.5+c*9;of=int(c*c*16);d=np.stack([G(s[...,i],sg) for i in range(3)],-1);d=.5*(np.roll(d,of,1)+np.roll(d,-of,1));d=np.stack([zoom(d[...,i],3,order=1) for i in range(3)],-1);u=min(1,c*3.);l=l*(1-u)+d*u
        li=np.clip(((1-c)*1.25-np.abs(ny+.05)-.28*nx*nx)/.30+.5,0,1);li=li*li*(3-2*li);l=l*(li if c>.25 else 1-(1-li)*c/.25)[...,None]*(1-c)**.45
    y=np.clip(l,0,None)**(1/2.2);y=y*(1+.12*(y-.35));y+=np.random.default_rng(k).normal(0,.010,(H,W,1))*(1.1-np.clip(y,0,1).mean(-1,keepdims=True))*(1-c*.8)
    Image.fromarray((np.clip(y,0,1)*255).astype('uint8')).save(sys.argv[2]+'/%04d.png'%k,compress_level=1)
if __name__=='__main__':
    os.makedirs(sys.argv[2],exist_ok=True)
    with Pool(4) as p:p.map(one,sorted(glob.glob(sys.argv[1]+'/f_*.png')))
