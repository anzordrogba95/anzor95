import numpy as np
from nz import fbmv
from skimage.measure import marching_cubes
rng=np.random.default_rng(4)
WIND=np.array([.83,-.5,.12]);WIND/=np.linalg.norm(WIND)  # direction rime grows (into the wind)
nrm=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
class MB:
    def __init__(s): s.v=[];s.f=[];s.a=[];s.n=0
    def add(s,v,f,ice,paint):
        s.v.append(v);s.f.append(f+s.n);s.n+=len(v)
        s.a.append(np.stack([np.broadcast_to(ice,len(v)),np.broadcast_to(paint,len(v))],1))
    def get(s): return np.concatenate(s.v),np.concatenate(s.f),np.concatenate(s.a)
def frame(d):
    u=np.cross(d,[0,0,1.] if abs(d[2])<.9 else [0,1.,0]);u/=np.linalg.norm(u);return u,np.cross(d,u)
def tube(mb,p0,p1,r,paint,ice=.012,fe=0,fl=.03,seg=20,step=.009,top=False,ic=0,clear=None):
    p0=np.array(p0,float);p1=np.array(p1,float);L=np.linalg.norm(p1-p0);d=(p1-p0)/L;u,w=frame(d)
    n=max(3,int(L/step));t=np.linspace(0,1,n);a=np.arange(seg)/seg*2*np.pi
    N=np.cos(a)[:,None]*u+np.sin(a)[:,None]*w
    C=p0+(p1-p0)*t[:,None]
    P=C[:,None]+N[None]*r
    g=(np.array([0,-.25,1.]) if top else WIND);wf=np.clip(N@g,0,1)**.8
    q=P.reshape(-1,3)
    xf=np.clip((q[:,2]-3.2)/.4,0,1)*(L>3.5);xf=xf*xf*(3-2*xf);q2=q-np.array([0,0,3.6])
    pn=lambda k,o,c:(fbmv(q*k+c,o)*(1-xf)+fbmv(q2*k+c,o)*xf).reshape(n,seg)
    n1=pn(9,3,1.7);n2=pn(38,3,0.);n3=pn(120,2,4.)
    amt=np.clip(.10+wf*.95+1.9*n1+.7*n2,0,None)
    if clear is not None: amt=amt*(.12+.88*np.clip((np.abs(t*L-L/2)-clear)/.05,0,1))[:,None]
    th=ice*amt*(1+.55*n2+.35*n3)
    P=P+N[None]*th[...,None]
    i,j=np.meshgrid(np.arange(n-1),np.arange(seg),indexing='ij');j2=(j+1)%seg
    F=np.stack([i*seg+j,i*seg+j2,(i+1)*seg+j2,(i+1)*seg+j],-1).reshape(-1,4)
    pv=paint(C)[:,None]*np.ones(seg) if callable(paint) else np.full((n,seg),float(paint))
    mb.add(P.reshape(-1,3),F,np.clip(amt.ravel(),0,1.5),pv.ravel())
    if fe:
        k=int(L*fe);tt=rng.random(k);c=p0+(p1-p0)*tt[:,None]
        cl=np.clip(.35+2.1*fbmv(c*7+9,2),0.0,1.5)
        base=np.arctan2(WIND@w,WIND@u);an=base+rng.normal(0,.55,k)
        nn=np.cos(an)[:,None]*u+np.sin(an)[:,None]*w
        ln=fl*cl*rng.uniform(.35,1.25,k)**1.5
        dr=nrm(nn*.55+WIND*.8+rng.normal(0,.22,(k,3)));dr=dr-0*d
        ax=nrm(d+rng.normal(0,.35,(k,3)));ax=nrm(ax-(ax*dr).sum(1,keepdims=True)*dr);th_=np.cross(dr,ax)
        wd=(ln*.20+.0025)[:,None];b=c+nn*(r+ice*.35)
        V=[]
        for s,h in((1.,0),(1.15,.45),):
            m=b+dr*(ln*h)[:,None]
            V+=[m+ax*wd*s,m+th_*wd*s*.45,m-ax*wd*s,m-th_*wd*s*.45]
        V.append(b+dr*ln[:,None]+ax*wd*rng.uniform(-.8,.8,(k,1)))
        V=np.stack(V,1);o=np.arange(k)[:,None,None]*9
        f=np.array([[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,8,8],[5,6,8,8],[6,7,8,8],[7,4,8,8]])
        mb.add(V.reshape(-1,3),(f[None]+o).reshape(-1,4),1.5,0.)
    if ic:
        k=rng.poisson(L*ic)
        for q in range(k):
            tt=rng.random()
            if clear is not None and abs(tt*L-L/2)<clear*.9: continue
            c=p0+(p1-p0)*tt+[0,0,-r*.9];ln=rng.uniform(.012,.075)*rng.uniform(.5,1);r0=.0022+ln*.055
            cone(mb,c,[rng.normal(0,.05)-.10,.03,-1],ln,r0)
def cone(mb,c,d,ln,r0,seg=7):
    d=nrm(np.array(d,float));u,w=frame(d);a=np.arange(seg)/seg*2*np.pi;N=np.cos(a)[:,None]*u+np.sin(a)[:,None]*w
    hs=[0,.25,.5,.75,1];V=np.concatenate([c+d*h*ln+N*r0*((1-h)**.8+.04)*(1+.18*np.sin(h*31)) for h in hs])
    i,j=np.meshgrid(range(4),range(seg),indexing='ij');j2=(j+1)%seg
    F=np.stack([i*seg+j,i*seg+j2,(i+1)*seg+j2,(i+1)*seg+j],-1).reshape(-1,4);mb.add(V,F,2.,0.)
def tower():
    """one 3.6 m module, z in [0,3.6]"""
    mb=MB();H=3.6
    band=lambda o,s=.9:(lambda C:((np.floor((C[:,2]+o)/s)%2)==0).astype(float))
    xl,xr,y0,y1=-.50,.56,.10,1.22
    for x,y,f in((xl,y0,900),(xr,y0,1500),(xl,y1,400),(xr,y1,500)): tube(mb,[x,y,0],[x,y,H],.042,band(.3),.016,f,.055,seg=28)
    for x,f in((-.23,260),(.23,1300)): tube(mb,[x,0,0],[x,0,H],.021,2.,.015,f,.036,seg=22,step=.007)
    for k in range(12): tube(mb,[-.23,0,k*.3+.15],[.23,0,k*.3+.15],.0135,2.,.010,60,.012,seg=18,step=.005,top=True,ic=26,clear=.13)
    for b in range(3):
        z=b*1.2;pt=band(.3+b*.45,.45)
        for a,c in(((xl,y0),(xr,y0)),((xl,y1),(xr,y1)),((xl,y0),(xl,y1)),((xr,y0),(xr,y1))):
            tube(mb,[*a,z],[*c,z],.021,(lambda C:((np.floor((C[:,0]+C[:,1])/.28)%2)==0).astype(float)),.011,260,.028,seg=16,ic=14)
        s=b%2
        for a,c in(((xl,y1),(xr,y1)),((xl,y0),(xl,y1)),((xr,y0),(xr,y1))):
            m=[(a[0]+c[0])/2,(a[1]+c[1])/2,z+1.2]
            tube(mb,[*a,z],m,.016,pt,.010,260,.026,seg=14);tube(mb,[*c,z],m,.016,pt,.010,260,.026,seg=14)
        a,c=((xl,y0),(xr,y0)) if s else ((xr,y0),(xl,y0))
        tube(mb,[a[0],.13,z],[c[0],.13,z+1.2],.018,pt,.012,420,.034,seg=16)
        for x in(-.23,.23): tube(mb,[x,0,z+.6],[x*2.2,y0,z+.6],.012,2.,.008,150,.02,seg=12)
    for q in range(6):   # feeder cables
        tube(mb,[.16+.052*q,.80+.02*(q%2),0],[.16+.052*q,.80+.02*(q%2),H],[.018,.012,.022,.016,.012,.02][q],3.,.007,240,.022,seg=12,step=.012)
    for z in(.5,1.7,2.9): tube(mb,[.12,.77,z],[.47,.77,z],.016,2.,.012,300,.02,seg=10)
    return mb.get()
# ---------- sdf bodies
def cap(p,a,b,r0,r1):
    a=np.asarray(a,float);b=np.asarray(b,float);ba=b-a;h=np.clip(((p-a)@ba)/(ba@ba),0,1)
    return np.linalg.norm(p-a-h[...,None]*ba,axis=-1)-(r0+(r1-r0)*h)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def mc(fn,lo,hi,vx):
    ax=[np.arange(l,h,vx) for l,h in zip(lo,hi)];g=np.stack(np.meshgrid(*ax,indexing='ij'),-1).astype(np.float32)
    v,f,_,_=marching_cubes(fn(g),0,spacing=(vx,)*3);return v+np.array(lo),f[:,::-1]
def hand(c,side):
    """gloved hand gripping a bar along X; c=1 closed 0 open; side=+1 right hand (thumb at -x)"""
    D=lambda a:np.array([0,np.cos(np.radians(a)),np.sin(np.radians(a))]);X=np.array([1.,0,0])
    mix=lambda a,b:a*c+b*(1-c)
    R=.040;K0=np.array([0,R*np.cos(np.radians(142)),R*np.sin(np.radians(142))+.004])
    wd=mix(66,72);W=K0-D(wd)*.088
    fin=[]
    for i,(l,r) in enumerate(((.88,.0135),(1,.0145),(.96,.014),(.78,.0125))):   # index..pinky
        x=(i-1.5)*.0245*side
        k=K0+X*x*1.0+np.array([0,0,-.006*abs(i-1.2)]);sp=(i-1.4)*side*.16*(1-c)
        pts=[k]
        for ln,(ac,ao) in zip((.046,.031,.026),((10,84),(-66,66),(-140,46))):
            dd=D(mix(ac,ao+rng_f[i]))+X*sp;pts.append(pts[-1]+dd/np.linalg.norm(dd)*ln*l)
        fin.append((k,pts,r,x))
    tb=W+D(wd)*.030-X*side*.036+D(wd-90)*.012
    t1=tb+mix(np.array([-side*.010,.020,.026]),np.array([-side*.034,.012,.030]))
    t2=t1+mix(np.array([side*.014,.030,-.006]),np.array([-side*.014,.012,.034]))
    t3=t2+mix(np.array([side*.022,.016,.0]),np.array([-side*.002,.010,.028]))
    B=W-D(wd)*.085
    def thumb(p): return np.minimum(smin(cap(p,tb,t1,.021,.0165),cap(p,t1,t2,.0165,.015),.008),cap(p,t2,t3,.015,.0128))
    def fingers(p):
        d=None
        for k,pts,r,x in fin:
            f=smin(cap(p,pts[0],pts[1],r*1.12,r),cap(p,pts[1],pts[2],r*1.06,r*.95),.004);f=smin(f,cap(p,pts[2],pts[3],r*.98,r*.86),.004)
            d=f if d is None else smin(d,f,.0035)
        return d
    def fn(p):
        d=None
        for k,pts,r,x in fin:
            m=cap(p,W+X*x*.72,k,.0215,.0165);d=m if d is None else smin(d,m,.012)
        d=smin(d,fingers(p),.007);d=smin(d,thumb(p),.012)
        # cuff
        s=(p-W)@(-D(wd));rad=p-W+s[...,None]*D(wd);rr=np.sqrt((rad[...,0]/1.12)**2+(rad@D(wd-90)/.9)**2)
        prof=.036+.012*np.clip(s/.08,0,1)+.0045*(np.abs(s-.022)<.011)+.003*(np.abs(s-.079)<.006)
        cu=np.maximum(rr-prof,np.abs(s-.036)-.049);d=smin(d,cu,.010)
        return d
    v,f=mc(fn,(-.105,-.14,-.215),(.105,.125,.185),.0023)
    v=v.astype(float);n=vnorm(v,f)
    v+=n*(.0011*fbmv(v*np.array([90,90,55.])+c*0,3)*2.0+.0016*np.sin(((v-W)@D(wd))*520)*(((v-W)@D(wd))<-.03))[:,None]
    fd=np.min([cap(v,q[2],q[3],r,r) for k,q,r,x in fin],0)
    tan=np.clip((.004-thumb(v))/.004,0,1)*(np.linalg.norm(v-tb,axis=1)>.026)
    tan=np.maximum(tan,np.clip((.004-fd)/.004,0,1))
    s=-(v-W)@D(wd);strap=(np.abs(s-.022)<.0115).astype(float)
    return v,f,np.stack([tan,strap],1),(W,B)
rng_f=[4,-2,1,6]
def vnorm(v,f):
    n=np.zeros_like(v);t=v[f];fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    for i in range(3): np.add.at(n,f[:,i],fn)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def sleeve(r0,r1,L,seed,seg=72):
    """along +Z from 0..L, with rounded far end; attr = position in metres"""
    n=int(L/.0045);z=np.linspace(0,L,n);a=np.arange(seg)/seg*2*np.pi;A,Z=np.meshgrid(a,z)
    q=np.stack([np.cos(A)*1.3,np.sin(A)*1.3,Z*17+.6*np.sin(A*2+seed)],-1).reshape(-1,3)+seed
    w=fbmv(q,3).reshape(n,seg);w2=fbmv(q*np.array([2.5,2.5,2.2]),3).reshape(n,seg)
    r=r0+(r1-r0)*(z/L)[:,None]+.017*w+.005*w2
    r-= .005*np.exp(-((Z-.012)/.008)**2)
    r*=np.sqrt(np.clip(1-np.clip((Z-(L-r1))/r1,0,1)**2,.0005,1))
    r=r*np.where(Z<.002,.75,1)
    P=np.stack([r*np.cos(A),r*np.sin(A),Z],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(n-1),np.arange(seg),indexing='ij');j2=(j+1)%seg
    F=np.stack([i*seg+j,i*seg+j2,(i+1)*seg+j2,(i+1)*seg+j],-1).reshape(-1,4)
    return P,F,np.stack([Z.ravel()/1.,A.ravel()/6.2832],1)
def boot():
    def fn(p):
        d=smin(cap(p,(0,-.07,.045),(0,.11,.035),.047,.043),cap(p,(0,-.07,.05),(0,-.075,.24),.052,.058),.03)
        d=np.maximum(d,-p[...,2]+.012)
        sole=np.maximum(cap(p*np.array([1,1,.0001]),(0,-.08,0),(0,.115,0),.05,.05),np.abs(p[...,2]-.004)-.014)
        return np.minimum(d,sole)
    v,f=mc(fn,(-.08,-.17,-.03),(.08,.2,.31),.004);v=v.astype(float)
    v+=vnorm(v,f)*(.003*fbmv(v*40,3))[:,None];return v,f,np.zeros((len(v),2))
def flakes(L=3.2,dens=42):
    n=int(L**3*dens*1.5);c=rng.random((n,3))*L;s=rng.uniform(.0009,.0026,n)*rng.choice([1,1,1,1.6],n)
    o=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1.]]);f=np.array([[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]])
    return (c[:,None]+o*s[:,None,None]).reshape(-1,3),(f[None]+np.arange(n)[:,None,None]*6).reshape(-1,3),None
