import sys,os,math
_H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[_H,os.path.join(_H,'..','ep1_pylone')]
import scene_ep1 as E1
import bpy,numpy as np
from mathutils import Matrix,Vector,Euler
import geo,mer
from scene_ep1 import mk,ob,NT,C,S,track,ik,gust,tau,noise,buzz
FPS=24;T=40.;RISE=9.6;W2=2*math.pi
IMP=20.42;OUT=21.95          # under water between these two
RX=.37;RZ=1.05               # hand rails
win=lambda t,a,b,c,d:S(t,a,b)*(1-S(t,c,d))
Tr=Matrix.Translation;Rot=Matrix.Rotation
def herm(t,K):
    for (a,p,m),(b,q,n) in zip(K,K[1:]):
        if t<=b:
            h=b-a;u=min(max((t-a)/h,0),1);return (2*u**3-3*u*u+1)*p+(u**3-2*u*u+u)*h*m+(-2*u**3+3*u*u)*q+(u**3-u*u)*h*n
    return K[-1][1]
V0=1/3.
WALK=[(0,0,V0),(13.0,13/3.,V0),(14.8,4.8,0),(20.3,4.8,0),(21.0,5.12,.15),(22.4,4.98,0),(29.6,4.98,0),(30.6,5.5,.75),(31.7,6.55,.75),(32.8,7.2,V0),(40,9.6,V0)]
walk=lambda t:herm(t,WALK)
EZ=[(0,[1.68]),(17.0,[1.68]),(19.6,[1.58]),(20.42,[1.52]),(20.85,[1.95]),(21.4,[1.25]),(22.0,[.90]),(22.5,[1.03]),(23.0,[.95]),(26.,[.98]),(29.3,[.97]),(30.3,[1.20]),(30.8,[1.18]),(31.6,[1.48]),(32.7,[1.68]),(40,[1.68])]
EX=[(0,[0.]),(19.6,[0.]),(20.38,[.03]),(20.75,[-.20]),(21.25,[-.02]),(21.8,[-.13]),(22.6,[.02]),(23.2,[-.03]),(29,[0.]),(30.4,[-.06]),(31.4,[.05]),(32.6,[0.]),(40,[0.])]
LOOK=[(0,(0,-26,0)),(1.6,(-3,-30,2)),(2.6,(2,-62,-3)),(4.2,(5,-60,2)),(5.3,(-4,-18,0)),(6.6,(-12,-7,-2)),(8.4,(-9,-6,2)),(9.6,(2,-24,0)),(10.8,(24,-22,3)),(12.0,(10,-40,0)),(12.8,(3,-58,-2)),(13.9,(40,-26,3)),(15.2,(50,-38,-2)),(16.6,(56,-37,2)),(17.7,(60,-17,-3)),(19.0,(59,-7,-1)),(20.0,(56,5,-4)),(20.40,(52,10,-6)),(20.75,(-15,34,-48)),(21.2,(-62,-12,-30)),(21.6,(-20,-48,34)),(21.95,(12,8,24)),(22.5,(-14,-28,-14)),(23.1,(4,-62,8)),(24.8,(-3,-60,-3)),(25.6,(2,-50,2)),(26.4,(34,-30,4)),(27.8,(40,-26,-2)),(28.7,(-24,-8,3)),(29.6,(-20,-12,0)),(30.4,(0,-42,-3)),(31.4,(2,-40,4)),(32.6,(0,-24,0)),(34.2,(-6,-10,-2)),(36.2,(-4,-12,1)),(36.9,(20,-14,3)),(37.6,(108,-6,5)),(38.5,(113,-4,3)),(39.3,(18,-24,-2)),(40,(0,-26,0))]
SH=((17.3,.0,1),(IMP,8.5,1.7),(OUT,3.0,1.6),(23.42,1.6,4),(30.3,.8,4),(31.5,.8,4))
def shake(t):
    a=sum(k*math.exp(-(t-t0)*d) for t0,k,d in SH if t>=t0)+1.6*S(t,17.2,20.35)*(t<IMP)   # the whole rig trembles as the wall comes in
    return a*(1-S(t,34,36))
jolt=lambda t,s:sum(math.sin((t-IMP)*W2*f+s*2.3+f)*a for f,a in((4.3,.5),(6.7,.4),(9.1,.25)))
hang=lambda t:win(t,20.5,20.8,30.2,31.6)
shiver=lambda t:S(t,22.2,23)*(1-S(t,30,33))
def eye(t):
    G=gust(t);st=math.pi*t/1.2;wk=1-win(t,14.2,15,31.5,32.8);q=shake(t);h=hang(t)
    return np.array([float(track(t,EX)[0])+.030*wk*math.sin(st)-.018*(G-1)+.0020*G*buzz(t,1)+.005*q*jolt(t,1)+.008*noise(t,1)+.05*h*math.sin(t*1.9)+.0016*shiver(t)*math.sin(t*71),
      walk(t)+.012*wk*math.sin(2*st+.8)+.0016*G*buzz(t,2)+.004*q*jolt(t,7)+.04*h*math.sin(t*1.55+1),
      float(track(t,EZ)[0])-.022*wk*abs(math.cos(st))+.011*wk+.0020*G*buzz(t,3)+.006*q*jolt(t,3)+.007*noise(t,3)+.0016*shiver(t)*math.sin(t*63+1)])
def cam(t):
    y,p,r=track(t,LOOK);G=gust(t);b=.36*G**1.4;q=shake(t);h=hang(t);wk=1-win(t,14.2,15,31.5,32.8);st=math.pi*t/1.2
    y+=1.0*noise(t,4)+b*buzz(t,4)+1.3*(G-1)+.85*q*jolt(t,4)+4*h*math.sin(t*1.9+.4);p+=.8*noise(t,5)+b*buzz(t,5)+.75*q*jolt(t,5)+.7*wk*math.sin(2*st)
    r+=.9*noise(t,6)+1.1*b*buzz(t,6)-1.8*(G-1)+1.15*q*jolt(t,6)+1.0*wk*math.sin(st)+5*h*math.sin(t*1.9)
    sh=shiver(t)*(.10+.12*max(0,math.sin(t*2.6)));y+=sh*math.sin(t*68);p+=sh*math.sin(t*74+1)
    return Tr(eye(t))@(Rot(math.radians(-y),4,'Z')@Rot(math.radians(90+p),4,'X')@Rot(math.radians(r),4,'Z'))
HO=.56
MOV={'L':[(None,0+HO)]+[(1.2*k-.42,1.2*k,.4*k+HO) for k in range(1,13)]+[(29.8,30.3,5.95),(31.0,31.5,6.85),(32.2,32.8,7.2+HO)]+[(32.8+1.2*k-.42,32.8+1.2*k,7.2+.4*k+HO) for k in range(1,7)],
     'R':[(None,-.2+HO)]+[(1.2*k+.18,1.2*k+.6,.4*k+.2+HO) for k in range(0,12)]+[(30.4,30.9,6.35),(31.6,32.2,7.0+HO)]+[(32.8+1.2*k+.18,32.8+1.2*k+.6,7.2+.4*k+.2+HO) for k in range(0,6)]}
def handpose(t,s):
    sg=1 if s=='R' else -1;mv=MOV[s];y=mv[0][1];c=1.;off=np.zeros(3)
    for a,b,k in mv[1:]:
        if t<a: break
        u=S(t,a,b);arc=math.sin(math.pi*min(max((t-a)/(b-a),0),1));y+=(k-y)*u;off=np.array([-.035*sg,0,.055])*arc;c=1-(S(t,a-.04,a+.10)-S(t,b-.13,b+.02))*.75
    p=np.array([sg*RX,y,RZ])+off
    if s=='R' and 20.4<t<23.6:               # torn off the rail, flails, slaps back
        e=eye(t);u=S(t,20.46,20.72)*(1-S(t,23.05,23.42));fl=np.array([e[0]+.18+.10*math.sin(t*7.4),e[1]+.42+.10*math.cos(t*5.1),e[2]+.02+.16*math.sin(t*6.3+1)]);p=p+(fl-p)*u;c=1-.8*S(t,20.44,20.56)*(1-S(t,23.30,23.44))
    p=p+.0022*shiver(t)*np.array([math.sin(t*70+sg),0,math.sin(t*77)])
    return p,min(max(c,0),1)
FOOT={'L':[(None,.12)]+[(1.2*k,.4*k+.12) for k in range(2,13,2)]+[(31.8,7.32)]+[(32.8+1.2*k,7.32+.4*k) for k in(2,4,6)],
      'R':[(None,-.28)]+[(1.2*k,.4*k+.12) for k in range(1,12,2)]+[(30.6,6.52)]+[(32.8+1.2*k,7.32+.4*k) for k in(1,3,5)]}
def foot(t,s):
    y=FOOT[s][0][1];z=0.;pt=0.
    for b,k in FOOT[s][1:]:
        a=b-(.66 if b not in(30.6,31.8) else 1.0)
        if t<a: break
        x=min(max((t-a)/(b-a),0),1);y+=(k-y)*S(t,a,b);z=(.11 if b not in(30.6,31.8) else .20)*math.sin(math.pi*x)**1.2;pt=.35*math.sin(math.pi*x)*(1-2*x)
    return y,z,pt
NC=9;HINFO={};LB={}
WV=np.array([-8.96,-2.4,-9.6]);WV2=np.array([-6.4,-1.6,-8.0]);WD=np.array([-.95,-.28,.10]);WD=WD/np.linalg.norm(WD)
def pose(t):
    c=math.floor(t/T+1e-9);t-=c*T;P,m,D=_pose(t);dy=RISE*c
    if c:
        for k in P: P[k]=Tr((0,dy,0))@P[k]
        for k in D: D[k]=D[k]+np.array([0,dy,0])
    return P,m,D
def _pose(t):
    P={};D={};e=eye(t);P['cam']=cam(t);mesh={};G=gust(t)*.85;h=hang(t);uw=win(t,20.45,20.6,21.9,22.2)
    dn=S(-float(track(t,LOOK)[1]),25,58)
    for s,sg in(('R',1),('L',-1)):
        p,c=handpose(t,s);ci=int(round(c*(NC-1)));mesh[s]=ci;W,B=HINFO[s][ci]
        sh=np.array([e[0]*.9+sg*(.205+.02*h),e[1]-.10-.06*dn*(1-h),e[2]-.34+.10*h+.05*dn*(1-h)])
        pl=(sg*(.9+.3*h),-.35,-.55+.2*h);R0=Rot(-sg*math.pi/2,4,'Z')          # model grips a bar along X -> bar along Y
        iv=R0.inverted();el=ik(sh,p+np.array([-sg*.05,-.05,.0]),.33,.33,pl);v=np.array(iv@Vector(el-p))
        ang=math.atan2(v[2],v[1]);b0=math.atan2(B[2],B[1]);ro=(ang-b0+math.pi)%(2*math.pi)-math.pi;ro=max(-1.35,min(.5,ro))
        yw=max(-.75,min(.75,math.atan2(v[0],max(.05,math.hypot(v[1],v[2])))))*.85
        M=Tr(p)@R0@Rot(ro,4,'X')@Rot(yw,4,Vector((0,math.sin(1.15),-math.cos(1.15))));P['hand'+s]=M
        w=np.array(M@Vector((np.array(W)*.25+np.array(B)*.75)));el=ik(sh,w,.33,.31,pl);D['arm'+s]=LB['arm'+s].at(w,el,sh,t,G*(1+.6*uw),WD,(sg*.3,.9,.1))
        d=(el-w)/np.linalg.norm(el-w);D['tail'+s]=LB['tail'+s].at(w+d*.055+WD*.045,t,G,WD)
    hip=np.array([e[0]*.7+.05*h*math.sin(t*2.3),e[1]-.05,e[2]-.84+.05*h])
    kk=.55+.45*math.exp(-max(0,t-21.9)*.35)
    for s,sg in(('R',1),('L',-1)):
        y,z,pt=foot(t,s);ft=np.array([sg*.105,y-.02,z+.017]);hf=win(t,20.5,20.75,*((29.6,30.5) if s=='R' else (30.8,31.7)))
        dg=hip+np.array([sg*(.13+.04*kk)-.05*math.sin(t*2.1)-.45*win(t,20.45,20.8,21.3,22.3),.10+.30*kk*math.sin(t*5.2+sg*1.57),-.96+.20*kk*abs(math.sin((t*5.2+sg*1.57)/2+.8))]);ft=ft*(1-hf)+dg*hf+np.array([0,0,.12*math.sin(math.pi*hf)*(t>28)])
        P['boot'+s]=Tr(ft)@Rot(-.5*hf+pt,4,'X')@Rot(-sg*.10,4,'Z')
        an=ft+np.array([sg*.008,-.077,.19]);hp=hip+np.array([sg*.090,0,0]);kn=ik(hp,an,.45,.42,(sg*.25,1,.1));D['leg'+s]=LB['leg'+s].at(an,kn,hp,t,G,WD,(sg,.2,.1),amp=.0075)
    D['torso']=LB['torso'].at(hip+np.array([0,.01,-.07]),(e[0]*.8,e[1]-.17,e[2]-.52),(e[0]*.9,e[1]-.40,e[2]-.26),t,G,WD,(1,0,0),amp=.010)
    return P,mesh,D
FL=[(3.1,.8,.09),(3.35,.5,.2),(8.6,.8,.1),(8.9,.4,.25),(17.75,1.6,.10),(18.02,1.2,.14),(18.45,.7,.3),(19.45,1.3,.09),(19.75,.9,.25),(24.1,.6,.1),(26.9,.9,.12),(27.2,.5,.25),(33.5,.8,.1),(33.8,.5,.25)]
flash=lambda t:sum(g*math.exp(-((t-c)/w)**2) for c,g,w in FL)
# ------------------------------------------------------------------ static geometry
class Bag:
    def __init__(s): s.v=[];s.f=[];s.a=[];s.n=0
    def put(s,v,f,p): s.v.append(v);s.f.append(np.asarray(f)+s.n);s.a.append(np.stack([np.full(len(v),float(p)),np.zeros(len(v))],1));s.n+=len(v)
    def box(s,c,d,p,M=None):
        v=np.array([[x,y,z] for x in(-.5,.5) for y in(-.5,.5) for z in(-.5,.5)])*np.array(d,float)
        if M is not None: v=v@np.array(M).T
        s.put(v+np.array(c,float),[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]],p)
    def tube(s,a,b,r,p,seg=14,step=.15):
        a=np.array(a,float);b=np.array(b,float);L=np.linalg.norm(b-a);n=max(2,int(L/step)+1);d=(b-a)/L;u,w=geo.frame(d);q=np.arange(seg)/seg*2*np.pi
        N=np.cos(q)[:,None]*u+np.sin(q)[:,None]*w;c=a+(b-a)*np.linspace(0,1,n)[:,None];V=(c[:,None]+N[None]*r).reshape(-1,3)
        k=len(V);V=np.concatenate([V,[a,b]]);F=geo.grid_faces(n,seg);j=np.arange(seg);j2=(j+1)%seg
        cap=np.concatenate([np.stack([0*j+k,j2,j,j],1),np.stack([0*j+k+1,(n-1)*seg+j,(n-1)*seg+j2,(n-1)*seg+j2],1)]);s.put(V,np.concatenate([F,cap]),p)
    def get(s): return np.concatenate(s.v),np.concatenate(s.f),np.concatenate(s.a)
def lattice(b,p0,p1,w0,w1,n,r,p):
    p0=np.array(p0,float);p1=np.array(p1,float);u,v=geo.frame((p1-p0)/np.linalg.norm(p1-p0));cs=[(-1,-1),(1,-1),(1,1),(-1,1)]
    R=lambda k,i:p0+(p1-p0)*k/n+(u*cs[i][0]+v*cs[i][1])*(w0+(w1-w0)*k/n)/2
    for i in range(4):
        b.tube(R(0,i),R(n,i),r,p,8,3.)
        for k in range(n): b.tube(R(k,i),R(k+1,(i+1)%4),r*.55,p,6,9.);b.tube(R(k,i),R(k,(i+1)%4),r*.55,p,6,9.)
def panel():
    """1.2 m of open steel grating, y in 0..1.2"""
    b=Bag();w=.70
    for x in(-w/2,w/2): b.box((x,.6,-.016),(.006,1.196,.034),1)
    for y in(.004,1.196): b.box((0,y,-.016),(w,.006,.034),1)
    for k in range(1,33): b.box((0,k*1.2/33,-.016),(w,.0045,.030),1)
    for k in range(1,8): b.tube((-w/2+k*w/8,0,-.004),(-w/2+k*w/8,1.2,-.004),.0036,1,6,1.2)
    return b.get()
def bridge():
    """4.8 m of walkway structure (without the grating)"""
    b=Bag();L=4.8
    for s in(-1,1):
        b.tube((s*RX,0,RZ),(s*RX,L,RZ),.0215,0,18,.1);b.tube((s*RX,0,.56),(s*RX,L,.56),.016,0,12)
        b.box((s*(RX+.012),L/2,.055),(.006,L,.11),0);b.box((s*(RX+.02),L/2,-.13),(.09,L,.012),3);b.box((s*(RX+.02),L/2,-.27),(.09,L,.012),3);b.box((s*(RX+.02),L/2,-.20),(.010,L,.14),3)
        for k in range(4):
            y=.3+1.2*k;b.tube((s*RX,y,-.1),(s*RX,y,RZ),.019,0,12);b.box((s*RX,y,.012),(.075,.075,.012),0)
    for k in range(4): b.box((0,1.2*k,-.10),(.74,.07,.10),3)
    for x,z,r,p in((-.66,.18,.075,2),(-.68,.40,.05,4),(-.60,-.06,.035,2)): b.tube((x,0,z),(x,L,z),r,p,20,.3)
    for k in range(2):
        y=.9+2.4*k;b.box((-.62,y,.02),(.30,.04,.05),3);b.box((-.80,y,.24),(.04,.04,.50),3)
        for z,r in((.18,.098),(.40,.072)): b.tube((-.67,y+.5,z),(-.67,y+.53,z),r,2,20,1.)
    for k in range(5): b.tube((.47+.022*k,0,-.06+.012*(k%2)),(.47+.022*k,L,-.06+.012*(k%2)),.009,5,8,.6)
    y=2.7;b.tube((-RX-.02,y,.9),(-RX-.02,y,2.12),.017,3,10);b.tube((-RX-.02,y,2.12),(-RX+.16,y,2.16),.015,3,10);b.box((-RX+.20,y,2.165),(.13,.26,.03),3)
    for k in range(3): b.tube((-RX+.15+.05*k,y-.13,2.11),(-RX+.15+.05*k,y+.13,2.11),.0035,3,6)
    return b.get()
def rig():
    """the platform ahead, the living quarters behind ; dark silhouettes covered with lamps"""
    b=Bag();LP=[];q=np.random.default_rng(6)
    def deck(x0,x1,y0,y1,z,h=1.1): b.box(((x0+x1)/2,(y0+y1)/2,z-h/2),(x1-x0,y1-y0,h),3)
    def rail(x0,x1,y,z):
        for h in(.55,1.1): b.tube((x0,y,z+h),(x1,y,z+h),.03,0,6,9.)
        for x in np.arange(x0,x1,1.5): b.tube((x,y,z),(x,y,z+1.1),.03,0,6,9.)
    for z in(0,6.5,13): deck(-15,20,33,62,z);rail(-15,20,33.1,z)
    for x in(-12,-4,8,17):
        for y in(35,48,60): b.tube((x,y,-45),(x,y,13),1.15 if x in(-12,17) else .5,3,20,8.)
    for x0,x1 in((-12,17),(17,-12)): b.tube((x0,35,-16),(x1,35,-2),.4,3,12,9.);b.tube((x0,60,-16),(x1,60,-2),.4,3,12,9.)
    for k in range(46):
        x=q.uniform(-14,18);z=q.choice([0,6.5,13]);w=q.uniform(1,4.5);h=q.uniform(1.2,4.8);d=q.uniform(1,4)
        if z==0 and abs(x)<w/2+1.6: continue
        b.box((x,34+q.uniform(1,7)+d/2,z+h/2),(w,d,h),q.choice([2,3,3,4]))
    for k in range(26): z=q.uniform(.6,5.6)+6.5*q.integers(0,2);b.tube((q.uniform(-14,-2),33.8+q.uniform(0,2),z),(q.uniform(2,19),33.8+q.uniform(0,2),z),q.uniform(.06,.22),q.choice([2,3,4]),8,20.)
    for k in range(18): x=q.uniform(-14,19);b.tube((x,33.6,0),(x,33.6,q.uniform(5,17)),q.uniform(.05,.2),q.choice([2,3]),8,20.)
    lattice(b,(7,50,13),(7,50,52),9,2.2,11,.20,3);lattice(b,(16,40,14),(-9,26,31),1.6,.8,18,.09,0);b.tube((16,40,8),(16,40,16),1.1,0,16,9.)
    lattice(b,(-13,44,8),(-20,40,23),1.8,1.,12,.10,3)
    for k in range(74):
        x=q.uniform(-14.5,19.5);z=q.choice([0,6.5,13])+q.uniform(1.8,4.6);LP.append((x,33.0+q.uniform(-.1,.6),z,.085,0 if q.random()<.62 else 1))
    for k in range(7): LP.append((7+q.uniform(-2,2),50-3.5+k*.4,18+5*k,.10,0))
    LP+=[(-9,26,31.4,.16,2),(7,50,52.5,.22,2),(-20,40,23.4,.13,2)]
    # living quarters behind
    for z in(0,): deck(13,36,-32,-10,z)
    b.box((24,-21,6.2),(12,17,12.4),6);deck(17,31,-30,-12,12.9,.6)
    for h in(.55,1.1): b.tube((13.1,-32,h),(13.1,-10,h),.03,0,6,9.)
    for y in(-30,-12): b.tube((15,y,-45),(15,y,0),1.0,3,18,9.)
    WN=[(17.96,-28.3+2.05*i,1.9+3.05*j) for i in range(8) for j in range(4)]
    for k in range(9): LP.append((14.,q.uniform(-31,-11),q.uniform(2.5,3.2),.075,1))
    return b.get(),LP,WN
FOG={}
def mat(name,build,fog=True,rest=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=NT(m.node_tree);t.rest=rest;t.n.clear();out=t.new('ShaderNodeOutputMaterial');b=t.new('ShaderNodeBsdfPrincipled');sh=build(t,b) or b.outputs[0]
    if fog:
        lp=t.new('ShaderNodeLightPath');v=t.new('ShaderNodeValue');v.outputs[0].default_value=-1/75.;e=t.new('ShaderNodeEmission')
        f=t.m('MULTIPLY',t.m('SUBTRACT',1.,t.m('EXPONENT',t.m('MULTIPLY',lp.outputs['Ray Length'],v.outputs[0]))),lp.outputs['Is Camera Ray'])
        x=t.new('ShaderNodeMixShader');t.l.new(f,x.inputs[0]);t.l.new(sh,x.inputs[1]);t.l.new(e.outputs[0],x.inputs[2]);sh=x.outputs[0];FOG[name]=(v.outputs[0],e.inputs[0])
    t.l.new(sh,out.inputs[0]);return m
def wet(b,w=.55): b.inputs['Coat Weight'].default_value=w;b.inputs['Coat Roughness'].default_value=.07
def m_steel(t,b):
    p=t.attr('a0');n=t.noise(7,6,.65);n2=t.noise(45,5,.65);col=C(.62,.33,.012)
    col=t.mix(n2,C(.42,.20,.006),C(.70,.40,.02))
    for k,(c0,c1) in enumerate(((C(.075,.080,.085),C(.20,.21,.22)),(C(.12,.13,.13),C(.26,.27,.27)),(C(.018,.022,.028),C(.05,.058,.068)),(C(.30,.030,.012),C(.42,.055,.02)),(C(.008,.008,.009),C(.02,.02,.022)),(C(.20,.21,.20),C(.34,.35,.33)))): col=t.mix(t.step(p,k+.4,k+.6),col,t.mix(n2,c0,c1))
    ru=t.step(t.m('ADD',n,t.m('MULTIPLY',t.m('SUBTRACT',n2,.5),.6)),.56,.68);col=t.mix(t.m('MULTIPLY',ru,.85),col,t.mix(n2,C(.045,.014,.005),C(.17,.055,.016)))
    t.l.new(col,b.inputs['Base Color']);t.set(b,'Roughness',t.m('ADD',.30,t.m('MULTIPLY',ru,.4)));wet(b,.7)
    t.l.new(t.bump(t.m('ADD',t.m('MULTIPLY',n2,.6),t.m('MULTIPLY',ru,.8)),.45,.004),b.inputs['Normal'])
def m_cloth(c0,c1,refl):
    def f(t,b):
        z=t.attr('a0');n=t.noise(11,4,.6);col=t.mix(n,C(*c0),C(*c1));band=0.
        for a,c in refl: band=t.m('MAXIMUM',band,t.m('MULTIPLY',t.step(z,a-.0015,a+.0015),t.m('SUBTRACT',1.,t.step(z,c-.0015,c+.0015))))
        col=t.mix(t.m('SUBTRACT',1.,t.step(z,.018,.021)),col,C(.012,.012,.014));col=t.mix(band,col,C(.40,.43,.46));t.l.new(col,b.inputs['Base Color'])
        t.set(b,'Roughness',t.m('ADD',.30,t.m('MULTIPLY',t.noise(30,4,.6),.25)));wet(b,.6)
        dr=t.new('ShaderNodeTexVoronoi');dr.inputs['Scale'].default_value=95;t.l.new(t.new('ShaderNodeAttribute',attribute_name='rest').outputs['Vector'],dr.inputs['Vector'])
        h=t.m('ADD',t.m('MULTIPLY',t.noise(26,5,.62,scale=(1,1,1.8)),2.2),t.m('MULTIPLY',t.step(dr.outputs[0],.32,.16),.35));t.l.new(t.bump(h,.6,.005),b.inputs['Normal'])
    return f
def m_glove(t,b):
    tan=t.attr('a0');st=t.attr('a1');n=t.noise(70,5,.6);col=t.mix(n,C(.012,.012,.013),C(.045,.043,.041));col=t.mix(t.m('MULTIPLY',tan,.95),col,t.mix(n,C(.40,.10,.010),C(.62,.19,.02)));col=t.mix(t.m('MULTIPLY',st,.8),col,C(.012,.012,.013))
    t.l.new(col,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.36;wet(b,.6);t.l.new(t.bump(t.m('ADD',t.noise(60,4,.6),t.m('MULTIPLY',t.noise(300,3),.3)),.6,.0028),b.inputs['Normal'])
def m_sea(t,b):
    fo=t.attr('a0');gl=t.attr('a1');n1=t.noise(.9,8,.68);n2=t.noise(3.2,7,.70,scale=(1.,2.6,1.));k=t.step(t.m('SUBTRACT',t.m('MULTIPLY',fo,1.25),t.m('ADD',t.m('MULTIPLY',n1,.9),t.m('MULTIPLY',n2,.5))),-.28,.16)
    st=t.m('MULTIPLY',t.step(t.noise(.35,9,.72,scale=(.5,2.4,1.)),.53,.68),.42);k=t.m('MAXIMUM',k,st)
    t.l.new(t.mix(k,C(.004,.017,.022),t.mix(t.noise(2.2,8,.72),C(.20,.27,.31),C(.66,.72,.75))),b.inputs['Base Color']);t.set(b,'Roughness',t.m('ADD',.07,t.m('MULTIPLY',k,.6)));b.inputs['IOR'].default_value=1.33
    b.inputs['Emission Color'].default_value=C(.010,.060,.058);t.set(b,'Emission Strength',t.m('MULTIPLY',gl,.55))
    t.l.new(t.bump(t.m('ADD',t.m('ADD',t.noise(1.1,8,.62),t.m('MULTIPLY',t.noise(6.,5,.6),.16)),t.m('MULTIPLY',k,.30)),1.,.9),b.inputs['Normal'])
def emis(c,e):
    def f(t,b): x=t.new('ShaderNodeEmission');x.inputs[0].default_value=C(*c);x.inputs[1].default_value=e;return x.outputs[0]
    return f
def ball(r,c,n=8):
    th=np.linspace(0,np.pi,n);ph=np.arange(n*2)/(n*2)*2*np.pi;A,B=np.meshgrid(th,ph,indexing='ij');return np.stack([np.sin(A)*np.cos(B),np.sin(A)*np.sin(B),np.cos(A)],-1).reshape(-1,3)*r+np.array(c),geo.grid_faces(n,2*n)
def build(sky):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;np.random.seed(1);O={};DF={};DR=[]          # DR = things that drift with the walker
    ms=mat('acier',m_steel);PN=mk('panel',*panel(),ms,False);BG=mk('bridge',*bridge(),ms)
    BG.set_sharp_from_angle(angle=math.radians(40)) if hasattr(BG,'set_sharp_from_angle') else None
    TORN=4;PA=[]
    for k in range(-20,38): PA.append((ob('pan',PN),k))
    for k in range(-6,10): ob('br',BG,Tr((0,4.8*k,0)))
    # torn panel : bent, hanging from its left edge
    v,f,a=panel();n=np.clip((v[:,0]+.35)/.7,0,1);an=np.radians(35+95*n);dx=.70*np.array([np.trapezoid(np.cos(np.radians(35+95*np.linspace(0,q,12))),np.linspace(0,q,12)) for q in n]);dz=-.70*np.array([np.trapezoid(np.sin(np.radians(35+95*np.linspace(0,q,12))),np.linspace(0,q,12)) for q in n])
    tv=np.stack([-.35+dx+v[:,2]*np.sin(an),v[:,1]+.10*n*np.sin(v[:,1]*3),dz+v[:,2]*np.cos(an)],1);TP=ob('torn',mk('torn',tv,f,a,ms,False))
    (rv,LP,WN)=rig();R_=ob('rig',mk('rig',*rv,ms,False));DR.append((R_,Matrix()))
    for kind,(c,e) in enumerate((((1.,.60,.24),26.),((.75,.88,1.),24.),((1.,.03,.015),40.))):
        V=[];F=[];o=0
        for x,y,z,r_,kd in LP:
            if kd==kind: v,f=ball(r_,(x,y,z));V.append(v);F.append(f+o);o+=len(v)
        DR.append((ob('lampes%d'%kind,mk('lampes%d'%kind,np.concatenate(V),np.concatenate(F),None,mat('lampe%d'%kind,emis(c,e)))),Matrix()))
    b=Bag();[b.box(w,(.06,1.15,1.0),0) for w in WN];DR.append((ob('fen',mk('fen',*b.get(),mat('fen',emis((1.,.66,.32),2.6)),False)),Matrix()))
    # walkway lamps
    ml=mat('amp',emis((1.,.78,.50),38.));LV=ball(.036,(0,0,0),10)
    lm=mk('amp',LV[0]*np.array([1,2.6,1]),LV[1],None,ml)
    for k in range(-5,8):
        ob('amp',lm,Tr((-RX+.20,4.8*k+2.7,2.115)))
        if -3<k<6: l=bpy.data.lights.new('amp','POINT');l.energy=19;l.color=(1.,.72,.42);l.shadow_soft_size=.05;ob('ampl',l).location=(-RX+.22,4.8*k+2.7,2.05)
    def light(kind,e,c,loc,aim=None,size=.5,**k):
        l=bpy.data.lights.new(kind,kind);l.energy=e;l.color=c
        for a_,b_ in k.items(): setattr(l,a_,b_)
        if kind!='SUN': l.shadow_soft_size=size
        o=ob(kind,l);M=Tr(loc)
        if aim is not None: M=M@(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_matrix().to_4x4()
        DR.append((o,M));return l
    for x,z in((-9,5),(5,5),(14,11),(-6,12)): light('POINT',900,(1.,.70,.42),(x,31.5,z))
    light('POINT',500,(1.,.72,.45),(13,-20,4.5))
    PRJ=light('SPOT',90000,(.80,.90,1.),(3,29,10),(26,14,-14),.4,spot_size=math.radians(76),spot_blend=.7)
    light('SPOT',50000,(.80,.90,1.),(2,31,-1.5),(0,6,-16),.4,spot_size=math.radians(80),spot_blend=.7)
    # flare
    FC=np.array([-20.,40.,23.8]);nf=34;sg_=28;FV,FF=np.zeros((nf*sg_,3)),geo.grid_faces(nf,sg_)
    def flame(t):
        z=np.linspace(0,1,nf);a=np.arange(sg_)/sg_*2*np.pi;A,Z=np.meshgrid(a,z);c=2*np.pi*t/T
        q=np.stack([np.cos(A)*1.1+3*math.cos(c*3),np.sin(A)*1.1+3*math.sin(c*3),Z*3.2-0*t],-1).reshape(-1,3);ph=t*1.0
        n=.5*np.sin(Z*9-W2*2.2*t+A*2)+.35*np.sin(Z*17-W2*3.5*t-A*3)+geo.fbmv(q,3).reshape(nf,sg_)*1.5
        r=(1.25*np.sin(np.pi*Z**.62)**.8+.10)*(1+.42*n*Z**.5)*(1+.12*math.sin(W2*1.3*t));G=gust(t)
        x=np.cos(A)*r-(4.6+1.8*(G-1))*Z**1.35;y=np.sin(A)*r-1.0*Z;return np.stack([x,y,Z*(6.6-1.4*(G-1))],-1).reshape(-1,3)+FC
    def fm(t,b):
        z=t.attr('a0');lw=t.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.35;x=t.new('ShaderNodeEmission');t.l.new(t.mix(z,C(1.,.50,.13),C(1.,.17,.018)),x.inputs[0]);t.set(x,'Strength',t.m('ADD',4.,t.m('MULTIPLY',t.m('SUBTRACT',1.,z),20.)))
        tr=t.new('ShaderNodeBsdfTransparent');mx=t.new('ShaderNodeMixShader');t.l.new(t.m('MINIMUM',t.m('MULTIPLY',lw.outputs[1],t.m('ADD',.8,t.m('MULTIPLY',z,.8))),1.),mx.inputs[0]);t.l.new(x.outputs[0],mx.inputs[1]);t.l.new(tr.outputs[0],mx.inputs[2]);return mx.outputs[0]
    fz=np.repeat(np.linspace(0,1,nf),sg_);FM=mk('flamme',flame(0),FF,np.stack([fz,fz],1),mat('flamme',fm));DR.append((ob('flamme',FM),Matrix()))
    TL=light('POINT',26000,(1.,.42,.11),(-22,38,28),None,2.5)
    RL=light('POINT',160,(1.,.04,.02),(0.,29.3,3.4),None,.2)
    DR.append((ob('gyro',mk('gyro',*ball(.16,(0,29.6,3.4)),None,mat('gyro',emis((1.,.03,.012),45.)))),Matrix()))
    # hands, arms, body
    mg=mat('gant',m_glove);HM={}
    for s,sg in(('R',1),('L',-1)):
        HINFO[s]=[];HM[s]=[]
        for i in range(NC): v,f,a,wb=geo.hand(i/(NC-1),sg);HM[s].append(mk('h%s%d'%(s,i),v,f,a,mg));HINFO[s].append(wb)
        O['hand'+s]=ob('hand'+s,HM[s][0]);O['boot'+s]=ob('boot'+s,mk('boot'+s,*geo.boot2(),mg))
    ye=((.50,.24,.004),(.80,.46,.012));m1=mat('manche',m_cloth(*ye,[(.085,.145),(.30,.36)]),rest=1);m2=mat('veste',m_cloth(*ye,[(.02,.055),(.36,.41)]),rest=1);m3=mat('pant',m_cloth((.012,.018,.035),(.04,.055,.09),[(.10,.15),(.33,.38)]),rest=1);m4=mat('patte',m_cloth((.02,.02,.02),(.05,.05,.05),[]),rest=1)
    ar=[(0,.047),(.45,.068),(.55,.074),(1,.088)];lg=[(0,.068),(.12,.078),(.5,.086),(1,.110)]
    LB.update(armR=geo.Limb(.66,ar,1.3),armL=geo.Limb(.66,ar,5.1),legR=geo.Limb(.90,lg,21.3),legL=geo.Limb(.90,lg,25.1),torso=geo.Limb(.80,[(0,.150),(.10,.146),(.2,.138),(.6,.152),(1,.14)],3.3,120,.008,1.3),tailR=geo.Ribbon(.105,.017,1.),tailL=geo.Ribbon(.115,.017,2.6))
    for n in('armR','armL'): q=LB[n];q.R=q.R*np.sqrt(np.clip(1-np.clip((q.Z-(q.L-.10))/.10,0,1)**2,.0004,1))     # closed shoulder
    MM=dict(arm=m1,torso=m2,leg=m3,tail=m4)
    def deform(n,v,f,a,m,rest=None):
        me=mk(n,v,f,a,m)
        if rest is not None: me.attributes.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',rest.astype(np.float32).ravel())
        o=ob(n,me);o.shape_key_add(name='B');ka=o.shape_key_add(name='P');kb=o.shape_key_add(name='N');DF[n]=(o,me,ka,kb);return o
    for n,l in LB.items(): deform(n,l.rest,l.f,l.a,next(v for k,v in MM.items() if n.startswith(k)),l.rest)
    # sea
    GR=mer.grid();P0,A0=mer.sea(GR,0.);SR=np.stack([GR[0],GR[1],0*GR[0]],1);SEA=deform('mer',P0,GR[3],A0,mat('mer',m_sea,rest=1),SR)
    LC=bpy.data.collections.new('sans_mer');LC.objects.link(SEA);LC.collection_objects[0].light_linking.link_state='EXCLUDE'      # the warm walkway lamps must not paint the foam brown
    for o in bpy.data.objects:
        if o.name.startswith('ampl') or (o.type=='LIGHT' and o.data.type=='POINT' and o.data.energy>20000): o.light_linking.receiver_collection=LC
    # rain, bubbles
    def sm(t,b): b.inputs['Base Color'].default_value=C(.8,.88,1.);b.inputs['Emission Color'].default_value=C(.45,.55,.75);b.inputs['Emission Strength'].default_value=.34;b.inputs['Roughness'].default_value=.2
    mr=mat('pluie',sm,False);RN=[];rm=[]
    for q,(dn,k_) in enumerate(((130,1.0),(70,1.6))):
        v_,f_,_=geo.flakes(3.2,dn);cn=v_.reshape(-1,6,3).mean(1,keepdims=True);rm.append(mk('pluie%d'%q,((v_.reshape(-1,6,3)-cn)*k_+cn).reshape(-1,3),f_,None,mr))
    for i in(-1,0,1):
        for j in(-1,0,1):
            for k in(-1,0,1): RN+=[(ob('p',rm[q]),np.array([i,j,k]),q) for q in(0,1)]
    v_,f_,_=geo.flakes(1.6,1500);cn=v_.reshape(-1,6,3).mean(1,keepdims=True);rg=np.random.default_rng(8);v_=((v_.reshape(-1,6,3)-cn)*rg.uniform(.6,3.4,(len(cn),1,1))**1.3+cn).reshape(-1,3)
    def bm(t,b): b.inputs['Base Color'].default_value=C(.75,.88,.9);b.inputs['Emission Color'].default_value=C(.30,.50,.52);b.inputs['Emission Strength'].default_value=.10;b.inputs['Roughness'].default_value=.1
    bme=mk('bulles',v_,f_,None,mat('bulles',bm));BU=[(ob('b',bme),np.array([i,j,k])) for i in(-1,0) for j in(-1,0) for k in(-1,0)]
    # shell that closes the view under water
    SHL=ob('fond',mk('fond',*ball(26,(0,0,0),20),None,mat('fond',lambda t,b:t.new('ShaderNodeBsdfTransparent').outputs[0])))
    TU=[]
    for q,(r_,sc_) in enumerate(((.62,1.5),(1.5,1.3),(3.2,.8))):
        def tm(t,b,q=q,sc_=sc_):
            co=t.new('ShaderNodeTexCoord');mp=t.new('ShaderNodeMapping');mp.name='M';mp.inputs[3].default_value=(sc_,sc_*2.6,sc_*1.4);t.l.new(co.outputs['Object'],mp.inputs[0]);n=t.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.6;n.inputs['Detail'].default_value=9;n.inputs['Roughness'].default_value=.68;n.inputs['Distortion'].default_value=1.3;t.l.new(mp.outputs[0],n.inputs['Vector'])
            v=t.new('ShaderNodeValue');v.name='A';e=t.new('ShaderNodeEmission');t.l.new(t.mix(t.step(n.outputs[0],.45,.75),C(.05,.12,.13),C(.42,.52,.54)),e.inputs[0]);tr=t.new('ShaderNodeBsdfTransparent');x=t.new('ShaderNodeMixShader')
            t.l.new(t.m('MULTIPLY',t.new('ShaderNodeLightPath').outputs['Is Camera Ray'],t.m('MULTIPLY',t.step(n.outputs[0],.43,.72),v.outputs[0])),x.inputs[0]);t.l.new(tr.outputs[0],x.inputs[1]);t.l.new(e.outputs[0],x.inputs[2]);return x.outputs[0]
        m=mat('remous%d'%q,tm,False);TU.append((ob('remous',mk('remous%d'%q,*ball(r_,(0,0,0),24),None,m)),m))
    # spray cards
    N=256;yy,xx=np.mgrid[0:N,0:N]/N*2-1.;rr=np.hypot(xx,yy);PF=[]
    for q in range(4):
        n=geo.fbmv(np.stack([xx*3.0+q*9,yy*3.0,0*xx+q],-1).reshape(-1,3),7).reshape(N,N);n2=geo.fbmv(np.stack([xx*14+q*5,yy*14,0*xx+q],-1).reshape(-1,3),4).reshape(N,N)
        al=np.clip((1-rr*1.15+1.3*n)*1.1,0,1)**1.7*np.clip(.75+1.3*n2,0,1.4)*np.clip((1-rr)*4,0,1);im=bpy.data.images.new('emb%d'%q,N,N,float_buffer=True,is_data=True);im.pixels.foreach_set(np.repeat(np.clip(al,0,1)[...,None],4,-1).astype(np.float32).ravel());PF.append(im)
    SP=[];rs=np.random.default_rng(21)
    ev=[(1.6,3,1.),(4.9,3,1.),(7.7,3,.8),(11.3,4,1.),(13.4,3,.8),(19.6,5,1.2),(20.12,16,2.),(20.30,16,2.4),(22.0,9,1.3),(24.6,3,.9),(27.6,4,1.),(31.0,3,.9),(35.0,3,1.),(38.0,2,.7)]
    for te,n,pw in ev:
        for q in range(n):
            nm='emb_%d'%len(SP)
            def pm(t,b,q=q):
                tx=t.new('ShaderNodeTexImage',image=PF[q%4]);t.l.new(t.new('ShaderNodeTexCoord').outputs['Generated'],tx.inputs[0]);v=t.new('ShaderNodeValue');v.name='A';e=t.new('ShaderNodeEmission');e.inputs[0].default_value=C(.150,.185,.215);ad=t.new('ShaderNodeAddShader');t.l.new(e.outputs[0],ad.inputs[1])
                tr=t.new('ShaderNodeBsdfTransparent');x=t.new('ShaderNodeMixShader');t.l.new(t.m('MULTIPLY',t.new('ShaderNodeLightPath').outputs['Is Camera Ray'],t.m('MULTIPLY',tx.outputs[0],v.outputs[0])),x.inputs[0]);t.l.new(tr.outputs[0],x.inputs[1]);t.l.new(ad.outputs[0],x.inputs[2]);return x.outputs[0]
            m=mat(nm,pm,False);big=pw>1.1
            SP.append((ob(nm,mk(nm,[[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],np.array([[0,1,2,3]]),None,m)),m,te+rs.uniform(0,.45 if not big else .2),np.array([rs.uniform(1.6,3.2) if not big else rs.uniform(1.4,4.5),rs.uniform(-.2,3.6),rs.uniform(-2.2,-.6) if not big else rs.uniform(-3,1.)]),np.array([rs.uniform(-4.2,-2.6),rs.uniform(-1,0),rs.uniform(2.8,4.6)])*(1 if not big else 1.5),rs.uniform(.5,.9)*pw,rs.uniform(0,6.28),min(pw,1.4)))
    # camera, headlamp, moon, flashes
    cd=bpy.data.cameras.new('cam');cd.sensor_fit='VERTICAL';cd.sensor_height=24;cd.lens=12/math.tan(math.radians(94)/2);cd.clip_start=.02;cd.clip_end=2000;co=ob('cam',cd);sc.camera=co;O['cam']=co
    hl=bpy.data.lights.new('head','SPOT');hl.energy=16.;hl.color=(1.,.95,.86);hl.spot_size=math.radians(80);hl.spot_blend=.9;hl.shadow_soft_size=.02;O['head']=ob('head',hl)
    def sun(d,e,c,an): l=bpy.data.lights.new('s','SUN');l.energy=e;l.color=c;l.angle=an;ob('s',l).rotation_quaternion=Vector(d).to_track_quat('-Z','Y');return l
    sun((-.5,-.7,-.55),.10,(.55,.70,1.),.3);fls=[sun((-.75,-.45,-.40),0,(.78,.85,1.),.35),sun((.5,.6,-.5),0,(.75,.82,1.),.35)]
    a=np.load(sky)[::-1];a=np.roll(a,a.shape[1]//2,1);h,w=a.shape[:2];ims=[]
    for n,ch in(('base',a[...,:3]),('fl',np.repeat(a[...,3:6].sum(-1,keepdims=True),3,-1))):
        im=bpy.data.images.new(n,w,h,float_buffer=True,is_data=True);px=np.ones((h,w,4),np.float32);px[...,:3]=ch;im.pixels.foreach_set(px.ravel());ims.append(im)
    wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;t=NT(wd.node_tree);t.n.clear();bg=t.new('ShaderNodeBackground');ou=t.new('ShaderNodeOutputWorld');t.l.new(bg.outputs[0],ou.inputs[0])
    e1=t.new('ShaderNodeTexEnvironment',image=ims[0]);e2=t.new('ShaderNodeTexEnvironment',image=ims[1]);vm=t.new('ShaderNodeVectorMath',operation='SCALE');t.l.new(e2.outputs[0],vm.inputs[0]);va=t.new('ShaderNodeVectorMath',operation='ADD');t.l.new(e1.outputs[0],va.inputs[0]);t.l.new(vm.outputs[0],va.inputs[1]);t.l.new(va.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.42
    sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.max_bounces=3;c.diffuse_bounces=1;c.glossy_bounces=2;c.transparent_max_bounces=24;c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_light_tree=True
    c.caustics_reflective=False;c.caustics_refractive=False;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.sample_clamp_indirect=2;c.sample_clamp_direct=10
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.5;sc.render.use_persistent_data=True;sc.render.fps=FPS;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.75;sc.render.image_settings.file_format='PNG'
    def setkeys(o,Ms):
        o.animation_data_clear()
        for fr,M in Ms:
            l,q_,s_=M.decompose()
            if fr>Ms[0][0] and q_.dot(o.rotation_quaternion)<0:q_=-q_
            o.location=l;o.rotation_quaternion=q_;o.scale=s_
            for p in('location','rotation_quaternion','scale'): o.keyframe_insert(p,frame=fr)
    drift=lambda x:np.array([0,RISE*x/T,0])
    def goto(f):
        fs=(f-1,f,f+1);P=[pose(x/FPS) for x in fs];t=f/FPS;cy=math.floor(t/T+1e-9);t-=cy*T;up=np.array([0,RISE*cy,0]);e=eye(t)
        for n in O:
            if n!='head': setkeys(O[n],[(x,p[0][n]) for x,p in zip(fs,P)])
        SW=[]
        for x in fs:
            q=(x/FPS)%T
            if abs(x-f/1)>0 and abs(q-t)>1: q=t+(x-f)/FPS          # keep the rogue wave continuous over the seam
            v,a=mer.sea(GR,q);SW.append(v+up+drift(t)+drift((x-f)/FPS))
            if x==f: at=a
        for k,n in enumerate(('a0','a1')): SEA.data.attributes[n].data.foreach_set('value',at[:,k].astype(np.float32))
        for n,(o,me,ka,kb) in DF.items():
            a_,b_,c_=(np.asarray(q,np.float32).ravel() for q in(SW if n=='mer' else [p[2][n] for p in P]));k0=me.shape_keys.key_blocks[0];me.vertices.foreach_set('co',b_);k0.data.foreach_set('co',b_);ka.data.foreach_set('co',a_);kb.data.foreach_set('co',c_);me.shape_keys.animation_data_clear()
            for K,vals in((ka,(1,0,0)),(kb,(0,0,1))):
                for x,v in zip(fs,vals): K.value=v;K.keyframe_insert('value',frame=x)
            me.update()
        setkeys(O['head'],[(x,p[0]['cam']@Tr((0,.16,.10))@Rot(-.12,4,'X')) for x,p in zip(fs,P)])
        for s in'RL': O['hand'+s].data=HM[s][P[1][1][s]]
        for o,M in DR: o.matrix_world=Tr(up+drift(t))@M
        FM.vertices.foreach_set('co',flame(t).astype(np.float32).ravel());FM.update()
        TL.energy=26000*(1+.16*math.sin(W2*1.3*t)+.10*math.sin(W2*3.1*t+1)+.07*math.sin(W2*5.3*t));RL.energy=30+300*max(0,math.sin(W2*t/1.25))**3
        torn=t>=20.5
        for o,k in PA: o.location=(0,1.2*k+up[1],0);o.hide_render=bool((k==TORN and torn) or (k==TORN-8 and False))
        TP.hide_render=not torn;TP.matrix_world=Tr(up+np.array([0,4.8,0]))@Tr((-.35,0,0))@Rot(.10*math.sin(t*3.1)*math.exp(-max(0,t-22)*.12)-.05,4,'Y')@Tr((.35,0,0))
        under=IMP+.02<t<OUT;L=3.2
        for q,V in enumerate((WV,WV2)):
            b_=((V*tau(t)+q*1.37-e)%L)+e-L/2
            for o,ijk,qq in RN:
                if qq==q:
                    o.hide_render=under
                    if not under: setkeys(o,[(x,Tr(up+b_+ijk*L-L/2+V*(tau(t+(x-f)/FPS)-tau(t)))) for x in fs])
        BV=lambda q:np.array([-3.4*math.sin(q*3.1)-1.5*q,1.2*math.sin(q*4.3),1.6*q+.8*math.sin(q*5.)])
        for o,ijk in BU:
            o.hide_render=not under
            if under: b_=((BV(t-IMP)-e)%1.6)+e;setkeys(o,[(x,Tr(up+b_+ijk*1.6+BV(t-IMP+(x-f)/FPS)-BV(t-IMP))) for x in fs])
        SHL.hide_render=not under;SHL.location=e+up
        for q,(o,m) in enumerate(TU):
            o.hide_render=not under;o.location=e+up;x=t-IMP;m.node_tree.nodes['M'].inputs[1].default_value=(3.1*x+q*4,1.3*math.sin(x*4+q),-2.2*x);m.node_tree.nodes['A'].outputs[0].default_value=min(1,max(1-S(t,IMP+.15,IMP+.75),S(t,OUT-.35,OUT))*.75+.30)
            setkeys(o,[(z,Tr(e+up)@Rot(.9*(x+(z-f)/FPS)*(1+q),4,'Y')@Rot(.7*(x+(z-f)/FPS)*(2-q),4,'X')) for z in fs])
        # fog : night haze / white water / deep water
        d=1/75.;c=np.array([.013,.019,.031])+np.array([.16,.19,.25])*flash(t)*.35
        if under:
            w1=1-S(t,IMP+.10,IMP+.45);w2=S(t,OUT-.32,OUT);k=max(w1,w2);d=(1/2.2)*(1-k)+(1/.8)*k;c=np.array([.006,.034,.038])*(1-k)+np.array([.085,.135,.15])*k
        for v,cc in FOG.values(): v.default_value=-d;cc.default_value=(*c,1.)
        for o,m,te,p,v,sz,ro,pw in SP:
            dt=(t-te)%T;life=1.25;o.hide_render=not(0<dt<life) or under
            if o.hide_render: continue
            ex=np.array([e[0]*0,walk(te%T)+ (0 if te<=t+1e-6 else -RISE),0]);q=ex+p+v*dt+np.array([-2.2,0,-4.])*dt*dt/2;s_=sz*(.45+1.5*dt**.7);M=P[1][0]['cam'].to_3x3().to_4x4();M.translation=Vector(q+up);o.matrix_world=M@Rot(ro+dt*.5,4,'Z')@Matrix.Diagonal((s_*1.25,s_,s_,1))
            dist=np.linalg.norm(q-e);m.node_tree.nodes['A'].outputs[0].default_value=.60*pw*min(dt/.12,1)*max(0,1-dt/life)**1.1*min(1,max(0,(dist-.25)/.9))
        fa=flash(t);vm.inputs['Scale'].default_value=fa*.75;fls[0].energy=fa*1.1;fls[1].energy=fa*.5
        sc.frame_set(f)
    return sc,goto
if __name__=='__main__':
    import argparse,time
    A=argparse.ArgumentParser();A.add_argument('--range',default='1:960');A.add_argument('--out',required=True);A.add_argument('--w',type=int,default=int(os.environ.get('LARGEUR',720)))
    A.add_argument('--sky');A.add_argument('--list');a=A.parse_args();sp=int(os.environ.get('ECHANTILLONS',32));N=os.environ.get('CIEL','2048');H1=os.path.join(_H,'..','ep1_pylone');sk=a.sky or os.path.join(H1,'sky_%s.npy'%N)
    if not os.path.exists(sk):
        import subprocess;subprocess.check_call([sys.executable,os.path.join(H1,'sky.py'),N],cwd=H1)
    d,f_=map(int,a.range.split(':'));fr=eval(a.list) if a.list else range(d,f_+1);os.makedirs(a.out,exist_ok=True)
    sc,goto=build(sk);sc.render.resolution_x=a.w;sc.render.resolution_y=a.w*16//9;sc.cycles.samples=sp
    for f in fr:
        p=os.path.join(os.path.abspath(a.out),'f_%04d.png'%f)
        if os.path.exists(p):continue
        t0=time.time();E1.render(sc,goto,f,p);print('Saved FRAME',f,round(time.time()-t0,1),flush=True)
