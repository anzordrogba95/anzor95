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
# ---------- deforming parts (rebuilt every frame, fixed topology)
def grid_faces(n,seg):
    i,j=np.meshgrid(np.arange(n-1),np.arange(seg),indexing='ij');j2=(j+1)%seg
    return np.stack([i*seg+j,i*seg+j2,(i+1)*seg+j2,(i+1)*seg+j],-1).reshape(-1,4)
def sweep(C,R,ref):
    """C (n,3) centre line, R (n,seg) radii -> verts, normals. ref: reference side vector"""
    n,seg=R.shape;T=nrm(np.gradient(C,axis=0));u=np.empty_like(C);x=np.asarray(ref,float)
    for i in range(n):
        x=x-T[i]*(x@T[i]);x=x/np.linalg.norm(x);u[i]=x
    w=np.cross(T,u);a=np.arange(seg)/seg*2*np.pi
    N=np.cos(a)[None,:,None]*u[:,None]+np.sin(a)[None,:,None]*w[:,None]
    return C[:,None]+N*R[...,None],N
def bend(a,b,c,n,rc=.11):
    """smooth a-b-c path with n uniform samples"""
    a,b,c=(np.asarray(q,float) for q in(a,b,c));l1=np.linalg.norm(b-a);l2=np.linalg.norm(c-b);r=min(rc,l1*.45,l2*.45)
    p=b+(a-b)/l1*r;q=b+(c-b)/l2*r;u=np.linspace(0,1,24)[:,None]
    P=np.concatenate([np.linspace(a,p,30)[:-1],(1-u)**2*p+2*u*(1-u)*b+u*u*q,np.linspace(q,c,30)[1:]])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t=np.linspace(0,s[-1],n);return np.stack([np.interp(t,s,P[:,k]) for k in range(3)],1)
class Limb:
    def __init__(s,L,radii,seed,seg=64,step=.0065,baggy=1.,cap0=False):
        s.n=int(L/step);s.seg=seg;s.L=L;z=np.linspace(0,L,s.n);a=np.arange(seg)/seg*2*np.pi;s.A,s.Z=np.meshgrid(a,z)
        q=np.stack([np.cos(s.A)*1.3,np.sin(s.A)*1.3,s.Z*17+.6*np.sin(s.A*2+seed)],-1).reshape(-1,3)+seed
        w=fbmv(q,3).reshape(s.n,seg);w2=fbmv(q*np.array([2.5,2.5,2.2]),3).reshape(s.n,seg)
        k=np.array(radii,float);s.R=np.interp(z/L,k[:,0],k[:,1])[:,None]+(.017*w+.005*w2)*baggy
        s.R-=.005*np.exp(-((s.Z-.012)/.008)**2)
        if cap0: s.R*=np.sqrt(np.clip(1-np.clip(1-s.Z/.10,0,1)**2,.002,1))
        s.f=grid_faces(s.n,seg);s.seed=seed;s.baggy=baggy
        s.a=np.stack([s.Z.ravel(),s.A.ravel()/6.2832],1);s.rest=np.stack([s.R*np.cos(s.A),s.R*np.sin(s.A),s.Z],-1).reshape(-1,3)
    def at(s,a,b,c,t,G,W,ref,amp=.0085):
        C=bend(a,b,c,s.n);V,N=sweep(C,s.R,ref);lee=np.clip(N@W,-1,1);k=.30+.70*np.clip(lee,0,1);z=s.Z;sd=s.seed
        fr=2*np.pi*t;env=np.clip(z/.05,0,1)
        fl=np.sin(2*np.pi*z*7.5-fr*5.6+2*s.A+sd)*.55+np.sin(2*np.pi*z*13-fr*8.3+3*s.A+2*sd)*.33+np.sin(2*np.pi*z*4-fr*3.1-s.A+sd)*.5
        d=(amp*G**1.3*k*fl+.011*G*np.clip(lee,0,1)-.006*G*np.clip(-lee,0,1))*env*s.baggy
        return (V+N*d[...,None]).reshape(-1,3)
class Ribbon:
    def __init__(s,L,w,seed): s.L,s.w,s.seed=L,w,seed;s.n=26;s.f=np.array([[2*i,2*i+1,2*i+3,2*i+2] for i in range(25)]);z=np.linspace(0,L,26);s.a=np.stack([np.repeat(z,2)+.2,np.tile([0,1.],26)],1);s.rest=np.stack([np.tile([0,w],26),0*np.repeat(z,2),np.repeat(z,2)],1)
    def at(s,o,t,G,W,side=(0,.25,1)):
        W=np.asarray(W);S=nrm(np.asarray(side,float)-W*(np.asarray(side)@W));B=np.cross(W,S);u=np.linspace(0,1,s.n)[:,None];fr=2*np.pi*t;q=s.seed
        ph=2*np.pi*u*1.35
        off=B*(np.sin(ph-fr*6.4+q)*.16+np.sin(ph*2.1-fr*9.7+2*q)*.07)*u**.7*s.L+S*(np.sin(ph*.8-fr*3.9+q)*.12-.10/G)*u*s.L
        C=np.asarray(o)+W*u*s.L*.93+off;tw=(np.sin(ph*.9-fr*5.2+q)*.9)*u;D=S*np.cos(tw)+B*np.sin(tw)
        return np.stack([C-D*s.w/2,C+D*s.w/2],1).reshape(-1,3)
class Rope:
    def __init__(s,r=.0065,n=60,seg=10): s.n,s.seg=n,seg;s.R=np.full((n,seg),r)*(1+.10*np.sin(np.arange(n)[:,None]*2.4+np.arange(seg)/seg*6.283*2));s.f=grid_faces(n,seg);z=np.repeat(np.arange(n)*.012,seg);s.a=np.stack([z,0*z],1);s.rest=np.stack([0*z,0*z,z],1)
    def at(s,a,b,t,G,W,sag=.10,seed=0.):
        a=np.asarray(a,float);b=np.asarray(b,float);u=np.linspace(0,1,s.n)[:,None];h=4*u*(1-u);fr=2*np.pi*t
        C=a+(b-a)*u+h*(np.array([0,-.35,-1.])*sag+np.asarray(W)*(.085*G+.022*np.sin(fr*2.3+seed)+.013*np.sin(fr*5.1+u*7+seed)))
        return sweep(C,s.R,(0,1,.2))[0].reshape(-1,3)
def hook():
    """scaffold hook; bar centre at origin (bar along X), eye pointing down/back"""
    a=np.radians(np.linspace(-60,215,46));p=np.stack([0*a,np.cos(a)*.034,np.sin(a)*.036],1)
    p=np.concatenate([p,[[0,-.031,-.045],[0,-.028,-.075],[0,-.026,-.105]]]);V,_=sweep(p,np.full((len(p),12),.0062),(1,0,0))
    e=np.linspace(0,2*np.pi,30);q=np.stack([0*e,-.026+.017*np.cos(e),-.122+.017*np.sin(e)],1);V2,_=sweep(q,np.full((30,10),.0055),(1,0,0))
    g=np.array([[0,.017,-.031],[0,-.004,-.040],[0,-.030,-.046]]);V3,_=sweep(np.stack([np.interp(np.linspace(0,1,8),[0,.5,1],g[:,k]) for k in range(3)],1),np.full((8,10),.0048),(1,0,0))
    vs=[V.reshape(-1,3),V2.reshape(-1,3),V3.reshape(-1,3)];o=np.cumsum([0]+[len(v) for v in vs]);f=[grid_faces(len(p),12),grid_faces(30,10)+o[1],grid_faces(8,10)+o[2]]
    v=np.concatenate(vs);return v,np.concatenate(f),np.zeros((len(v),2))
def boot2():
    def fn(p):
        d=smin(cap(p,(0,-.065,.052),(0,.095,.040),.046,.040),cap(p,(0,-.07,.06),(0,-.078,.25),.049,.057),.035)
        d=smin(d,cap(p,(0,.105,.036),(0,.125,.034),.042,.038),.02)
        for i in range(6):
            u=i/5;y=.045-.075*u-.012*(u>.7);z=.090+.120*u**1.3
            d=smin(d,cap(p,(-.030,y,z),(.030,y+.004,z+.008),.0055,.0055),.004)
        d=np.minimum(d,cap(p,(-.05,-.075,.205),(.05,-.075,.205),.022,.022)) if 0 else d
        d=np.maximum(d,-p[...,2]+.012)
        e=np.maximum(cap(p*np.array([1,1,.0001]),(0,-.075,0),(0,.120,0),.050,.050),np.abs(p[...,2]-.004)-.013)
        lug=(np.sin(p[...,1]*230)>.1)*.006;e=np.maximum(e,-(p[...,2]+.004-lug)) 
        return np.minimum(d,e)
    v,f=mc(fn,(-.08,-.16,-.02),(.08,.19,.30),.0034);v=v.astype(float);v+=vnorm(v,f)*(.0025*fbmv(v*40,3))[:,None]
    lace=((v[:,1]>-.05)&(v[:,2]>.075)&(np.abs(v[:,0])<.036)&(np.sin((v[:,2]-.09)*260)>.35)).astype(float)*.0
    return v,f,np.stack([lace,(v[:,2]<.018).astype(float)],1)
def bolt(p0,p1,seed,r0):
    rg=np.random.default_rng(seed);mb=MB()
    def rec(a,b,r,lv):
        P=[np.array(a,float),np.array(b,float)];d=np.linalg.norm(P[1]-P[0])*.17
        for q in range(6):
            Q=[P[0]]
            for x,y in zip(P,P[1:]): Q+=[(x+y)/2+rg.normal(0,1,3)*d,y]
            P=Q;d*=.52
        P=np.array(P);V,_=sweep(P,np.repeat(np.linspace(r,r*.35,len(P))[:,None],5,1),(.3,.9,.1));mb.add(V.reshape(-1,3),grid_faces(len(P),5),0.,0.)
        if lv<2:
            for k in rg.choice(np.arange(8,len(P)-8),5 if lv==0 else 2,False):
                e=P[k]+(np.array(b)-np.array(a))*rg.uniform(.12,.34)+rg.normal(0,1,3)*np.linalg.norm(np.array(b)-np.array(a))*.12;rec(P[k],e,r*.45,lv+1)
    rec(p0,p1,r0,0);return mb.get()
# ---------- thick ice sheath on the rung that breaks (bar along X through the origin)
def ice8(n=38):
    r=np.random.default_rng(12);vx=.0030;lo=np.array([-.215,-.066,-.150]);hi=np.array([.216,.060,.064])
    ax=[np.arange(l,h,vx) for l,h in zip(lo,hi)];g=np.stack(np.meshgrid(*ax,indexing='ij'),-1);q=g.reshape(-1,3);x,y,z=g[...,0],g[...,1],g[...,2]
    nn=lambda k,o,c:fbmv(q*k+c,o).reshape(x.shape)
    st=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
    grip=1-st((np.abs(x-.085)-.050)/.022)
    th=.024+.020*nn(17,2,3.)+.007*nn(60,2,1.);th=np.maximum(th,.010)*(1-grip)+.0095*grip
    d=np.sqrt((y+.004*(1-grip))**2+((z+.004*(1-grip))*.92)**2)-(.0135+th)
    for xc in np.r_[r.uniform(-.205,.02,11),r.uniform(.150,.205,4)]:
        d=smin(d,cap(g,(xc,-.006,-.022),(xc-.012,-.004,-.022-r.uniform(.03,.105)),.0105,.0012),.012)
    d=np.maximum(d,np.abs(x)-.206)
    def mesh(f):
        v,t,_,_=marching_cubes(f.astype(np.float32),0,spacing=(vx,)*3);return v+lo,t[:,::-1]
    whole=mesh(d);S=[]
    c=np.stack([r.uniform(-.205,.205,n),r.normal(-.002,.022,n),r.normal(-.012,.030,n)],1)
    D=np.stack([np.linalg.norm(g-k,axis=-1) for k in c]);so=np.sort(D,0);inner=.0128-np.hypot(y,z)
    for i in range(n):
        oth=np.where(D[i]<=so[0]+1e-9,so[1],so[0]);f=np.maximum(np.maximum(d,(D[i]-oth)*.6+.0005),inner)
        if f.min()>-.001: continue
        v,t=mesh(f);m=v.mean(0);S.append((v-m,t,m))
    return whole,S
