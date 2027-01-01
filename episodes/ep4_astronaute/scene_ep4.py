"""episode 4 : astronaut outside the station. Metres for the station, kilometres for the Earth (drawn 1:1000, no parallax).
The worker faces +Y at the end of the truss, Earth is at -Z. After the shock he drifts towards -Y."""
import sys,os,math
_H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[_H,os.path.join(_H,'..','ep2_plateforme'),os.path.join(_H,'..','ep1_pylone')]
import scene_ep2 as E2
import scene_ep1 as E1
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
import geo
from scene_ep1 import mk,ob,NT,C,S,track,ik,noise,buzz
from scene_ep2 import Bag,mat,ball,emis,Tr,Rot,win,W2,lattice
FPS=24;T=50.;WRAP=49.2;RE=6371.;ALT=420.;HZ=math.degrees(math.acos(RE/(RE+ALT)))
HITS=(16.6,17.7,18.5);H1=19.0;H2=19.95;TAUT=20.45          # far impacts, near impact, thrown off, tether snaps
wrap=lambda t:(lambda u:u-T if u>WRAP else u)(t%T)
S1=lambda t,K:float(track(t,[(a,(b,)) for a,b in K])[0])
# ------------------------------------------------------------------ choreography
LOOK=[(0,(5,-21,0)),(2.2,(5,-21,0)),(2.95,(3,-68,3)),(4.7,(-4,-64,-2)),(5.5,(6,-25,0)),(9.2,(6,-23,0)),(9.9,(-58,-27,-4)),(11.6,(-52,-24,-3)),(12.6,(-38,-42,-4)),(14.3,(-46,-32,-3)),(15.0,(3,2,0)),(18.9,(1,4,0)),(19.3,(-3,-16,3)),(19.95,(0,-10,0)),(20.5,(0,4,0)),(22.9,(0,-6,0)),(23.5,(-6,-36,0)),(25.3,(-4,-33,0)),(26.0,(0,-7,0)),(28.9,(2,-8,0)),(29.6,(4,-70,0)),(31.4,(-3,-66,0)),(32.1,(0,-5,0)),(34.5,(0,-6,0)),(35.2,(25,-15,3)),(37.0,(26,-16,3)),(37.7,(-12,-50,0)),(38.9,(-10,-48,0)),(39.5,(0,-8,0)),(41.9,(0,-6,0)),(42.6,(8,24,6)),(44.0,(4,20,5)),(44.8,(0,-7,0)),(49.1,(0,-9,3))]
PI=[(0,0),(20.0,0),(24.0,360),(31,354),(40,363),(50,357)];YA=[(0,0),(20.0,0),(22.,-34),(24.6,4),(34,-5),(42,4),(50,-3)];RO=[(0,0),(20.,0),(22.,48),(24.8,-9),(33,10),(41,-7),(50,9)]
SUNEL=[(0,34),(21.4,34),(21.6,15),(26,12),(33,-9),(37.3,-21.6),(41,-34),(49.15,-34),(49.25,34)]
night=lambda t:1-S(S1(t,SUNEL),-22,-8) if t>=0 else 0.
def sundir(t):
    el=math.radians(S1(t,SUNEL));x,y=(-.62,-.78) if t<21.5 or t>49.2 else (.47,.88);n=math.hypot(x,y);return np.array([x/n*math.cos(el),y/n*math.cos(el),math.sin(el)])
def shake(t): return sum(k*math.exp(-(t-t0)*d) for t0,k,d in((HITS[0],1.0,5),(HITS[1],1.8,5),(HITS[2],2.8,4),(H1,6.5,2.2),(H2,7.5,2.4),(TAUT,5.,3.)) if t>=t0)
jolt=lambda t,s:sum(math.sin((t-H1)*W2*f+s*2.3+f)*a for f,a in((4.3,.5),(6.7,.4),(9.1,.25)))
free=lambda t:S(t,H2,H2+.35)
QB=lambda t:(Rot(-math.radians(S1(t,YA)),3,'Z')@Rot(math.radians(S1(t,PI)),3,'X')@Rot(math.radians(S1(t,RO)),3,'Y'))
def eye(t):
    x=max(0.,t-H2);d=x-.18*(1-math.exp(-x/.18));q=shake(t);f=free(t);w=.55+.45*win(t,5.3,6,9,9.6)
    return np.array([.02-.16*d+.03*w*noise(t,1)+.005*q*jolt(t,1),-.04-2.35*d+.022*w*noise(t,2)+.004*q*jolt(t,2),.26*d+.022*w*noise(t,3)+.02*math.sin(t*1.5)*(1-f)+.005*q*jolt(t,3)])
def cam(t):
    y,p,r=track(t,LOOK);q=shake(t);f=free(t);b=.10+.25*f*math.exp(-max(0,t-23)*.12)
    y+=1.3*noise(t,4)+b*buzz(t,4)+.85*q*jolt(t,4);p+=1.0*noise(t,5)+b*buzz(t,5)+.75*q*jolt(t,5)+.55*math.sin(t*2.6)*(.5+f);r+=1.3*noise(t,6)+b*buzz(t,6)+1.2*q*jolt(t,6)
    return Tr(eye(t))@QB(t).to_4x4()@(Rot(math.radians(-y),4,'Z')@Rot(math.radians(90+p),4,'X')@Rot(math.radians(r),4,'Z'))
# the ratchet on the stuck bolt
BOLT=np.array([-.02,.60,-.34]);RAIL=(.50,-.47)
def turn(t):
    if t>18.9: return .22
    k=win(t,5.2,5.6,9.2,9.6);a=.16*math.sin(W2*t/1.25)*(1-k)+k*(.20*S((t-5.3)%1.15,0,.35)-.17+.012*math.sin(t*61)*S((t-5.3)%1.15,.3,.5));return a*(1-S(t,9.4,9.9))
tool=lambda t:Tr(BOLT)@Rot(turn(t),4,'Y')
QX=Quaternion();QG=Rot(-.10,3,'X').to_quaternion();QU=Rot(.55,3,'X').to_quaternion()
RW=lambda t:np.array(tool(t)@Vector((.235,-.052,0)));RQ=lambda t:tool(t).to_quaternion()
rl=lambda x:(x,*RAIL)
HK={'R':[(0,'w',RW,RQ,1),(18.95,'w',RW,RQ,1),(19.22,'e',(.30,.46,-.16),QG,.1),(19.45,'w',rl(.30),QX,1),(H2+.02,'w',rl(.30),QX,1),(H2+.22,'e',(.34,.56,-.06),QG,.1),(21.5,'e',(.46,.38,.06),QG,0),(23.2,'e',(.34,.40,-.30),QG,.3),(25.5,'e',(.32,.40,-.34),QG,.4),(26.3,'e',(.20,.60,-.10),QU,0),(28.9,'e',(.22,.58,-.12),QU,0),(29.8,'e',(.40,.34,-.34),QG,.3),(31.6,'e',(.36,.36,-.34),QG,.3),(32.4,'e',(.24,.60,-.16),QU,0),(34.6,'e',(.26,.58,-.20),QU,.1),(35.6,'e',(.34,.38,-.40),QG,.5),(39.8,'e',(.30,.36,-.40),QG,.5),(41.0,'e',(.13,.27,-.10),QU,.15),(43.,'e',(.14,.28,-.13),QU,.2),(44.6,'e',(.30,.44,-.28),QG,.35),(50,'e',(.34,.42,-.40),QG,.5)],
    'L':[(0,'w',rl(-.27),QX,1),(9.7,'w',rl(-.27),QX,1),(11.6,'w',rl(-.27),QX,1),(12.5,'e',(-.34,.36,-.42),QX,.9),(14.2,'e',(-.34,.38,-.42),QX,.9),(15.0,'w',rl(-.27),QX,1),(H2+.02,'w',rl(-.27),QX,1),(H2+.30,'e',(-.34,.54,-.08),QG,.1),(21.6,'e',(-.46,.36,.10),QG,0),(23.2,'e',(-.24,.44,-.26),QG,.5),(25.4,'e',(-.22,.45,-.24),QG,.7),(26.5,'e',(-.24,.56,-.14),QU,.05),(28.9,'e',(-.22,.60,-.10),QU,0),(29.9,'e',(-.42,.32,-.34),QG,.3),(31.6,'e',(-.38,.34,-.34),QG,.3),(32.6,'e',(-.24,.56,-.20),QU,.05),(34.6,'e',(-.26,.56,-.24),QU,.1),(35.6,'e',(-.34,.38,-.40),QG,.5),(37.6,'e',(-.20,.40,-.34),QX,.8),(39.0,'e',(-.20,.40,-.34),QX,.8),(40.2,'e',(-.32,.38,-.38),QG,.4),(50,'e',(-.34,.40,-.42),QG,.5)]}
def handpose(t,s):
    def ev(k):
        a,fr,p,q,c=k;p=np.array(p(t) if callable(p) else p,float);q=q(t) if callable(q) else q
        if fr=='w': return p,q,c
        e=eye(t);B=QB(t);k=free(t)*math.exp(-max(0,t-20.8)*.55)+.30*win(t,26,26.6,28.6,29.2)+.25*win(t,32.2,32.8,34.2,34.8);sg=1. if s=='R' else -1.
        p=p+k*np.array([.07*math.sin(t*6.1+len(s)),.06*math.cos(t*5.3+sg),.13*math.sin(t*5.6+sg*1.5)])+.012*np.array([noise(t,40+sg),noise(t,43+sg),noise(t,46+sg)]);return e+np.array(B@Vector(p)),B.to_quaternion()@q,c
    K=HK[s]
    for a,b in zip(K,K[1:]):
        if t<=b[0]:
            u=S(t,a[0],b[0]);p,q,c=ev(a);p2,q2,c2=ev(b);return p+(p2-p)*u,q.slerp(q2,u),c+(c2-c)*u
    return ev(K[-1])
def puff(v,f,h,n=7):
    """thicken a glove in small smoothed steps : no triangle is turned over (those gave black dots)"""
    f=np.asarray(f);e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);e=np.concatenate([e,e[:,::-1]]);c=np.maximum(np.bincount(e[:,0],minlength=len(v)),1)[:,None]
    def sm(x,w): return x+w*(np.stack([np.bincount(e[:,0],x[e[:,1],i],len(v)) for i in range(3)],1)/c-x)
    for _ in range(3): v=sm(sm(v,.5),-.53)
    for _ in range(n):
        m=geo.vnorm(v,f)
        for _ in range(4): m=sm(m,.6)
        v=v+m/(np.linalg.norm(m,axis=1,keepdims=True)+1e-9)*h/n;v=sm(sm(v,.5),-.53)
    return v
def GRIP(t,s):
    K=HK[s];f=lambda k:1. if k[1]=='w' else 0.
    for a,b in zip(K,K[1:]):
        if t<=b[0]: return f(a)+(f(b)-f(a))*S(t,a[0],b[0])
    return f(K[-1])
NC=9;HINFO={};LB={};NT_=110
ANCH=np.array([-1.02,.66,-.30])
def tether(t):
    """centre line of the steel tether, hook -> hip ; once cut, a loose end that floats in front of the worker"""
    e=eye(t);B=QB(t);h=e+np.array(B@Vector((-.17,.13,-.66)));u=np.linspace(0,1,NT_)[:,None]
    if t<TAUT:
        k=1-S(t,H2+.05,TAUT-.05);L=ANCH;s=np.array([0,-.24+.05*noise(t,20),.10+.05*noise(t,21)])*k;c1=L+np.array([.16,-.42,.34+.06*noise(t,22)])*k+(h-L)*.33*(1-k);c2=h+np.array([-.44,.20,.22+.05*noise(t,23)])*k+(L-h)*.33*(1-k)
        p=(1-u)**3*L+3*(1-u)**2*u*c1+3*(1-u)*u*u*c2+u**3*h+4*u*(1-u)*s;return p+np.array([0,.018,.025])*k*np.sin(u*14+t*1.3)*u*(1-u)*4
    x=t-TAUT;r=u[::-1];wv=math.exp(-x*.45);a0=np.array([-.17,.10,-.66]);E_=np.array([-.10+.10*math.sin(t*.63),.52+.05*math.sin(t*.9),-.20+.07*math.sin(t*.47+1)])
    c1=a0+np.array([-.30,.42,-.12+.08*math.sin(t*.8)]);c2=E_+np.array([.30,.06,-.34]);q=(1-r)**3*a0+3*(1-r)**2*r*c1+3*(1-r)*r*r*c2+r**3*E_
    q=q+r*(.035+.20*wv)*np.concatenate([np.sin(r*13-t*(1.2+7*wv)),.5*np.cos(r*9-t*(1+6*wv)),np.cos(r*13-t*(1.2+7*wv))],1);return e+q@np.array(B).T
def pose(t):
    t=wrap(t);P={};D={};e=eye(t);B=QB(t);P['cam']=cam(t);mesh={};f=free(t);rb=lambda v:np.array(B@Vector(v));dn=S(-float(track(t,LOOK)[1]),25,58);Wd=rb([0,-.6,.8]);G=.20+.10*math.sin(t*2.6)+.55*math.exp(-abs(t-20.6)*1.4)
    for s,sg in(('R',1),('L',-1)):
        p,q,c=handpose(t,s);ci=int(round(c*(NC-1)));mesh[s]=ci;W,Bk=(np.array(k) for k in HINFO[s][ci]);sh=e+rb([sg*.235,-.12-.03*dn,-.33]);pl=rb([sg*.9,-.35,-.55]);al=(Bk-W)/np.linalg.norm(Bk-W);w0=W*.45+Bk*.55
        # the hand always continues the forearm : turn around the bar first, then sideways (limited while it grips)
        R0=q.to_matrix().to_4x4();g=GRIP(t,s);w=p;M=Tr(p)@R0
        for _ in range(4):
            el=ik(sh,w,.34,.34,pl);d=np.array(R0.inverted().to_3x3()@Vector(el-w));ro=(math.atan2(d[2],d[1])-math.atan2(al[2],al[1])+math.pi)%(2*math.pi)-math.pi;R1=R0@Rot(ro,4,'X');a1=(R1.to_3x3()@Vector(al)).normalized();dq=a1.rotation_difference(Vector(el-w).normalized());an=dq.angle;mx=.5*g+math.pi*(1-g)
            if an>1e-5: dq=Quaternion(dq.axis,min(an,mx))
            M=Tr(p)@dq.to_matrix().to_4x4()@R1;w=np.array(M@Vector(w0))
        P['hand'+s]=M;ax=(M.to_3x3()@Vector(al)).normalized();el=w+np.array(ax)*.34
        D['arm'+s]=LB['arm'+s].at(w,el,sh,t,G,Wd,rb([sg*.3,.9,.1]),amp=.004);P['ring'+s]=Tr(w)@ax.to_track_quat('Z','Y').to_matrix().to_4x4()
    hip=e+rb([0,-.05,-.84]);k=math.exp(-max(0,t-21)*.16)
    for s,sg in(('R',1),('L',-1)):
        a=t*3.6+sg*1.57;ft=np.array([.02+sg*.125,.0,-1.60]);dg=hip+rb([sg*(.16+.06*k)+.03*math.sin(t*1.1+sg),.22+.34*k*math.sin(a)+.05*math.sin(t*.9+sg),-.92+.20*k*abs(math.sin(a/2+.8))]);ft=ft*(1-f)+dg*f
        P['boot'+s]=Tr(ft)@B.to_4x4()@Rot(-.45*f,4,'X')@Rot(-sg*.12,4,'Z');an=np.array(P['boot'+s]@Vector((0,-.077,.20)));hp=hip+rb([sg*.10,0,0]);D['leg'+s]=LB['leg'+s].at(an,ik(hp,an,.45,.42,rb([sg*.25,1,.1])),hp,t,G,Wd,rb([sg,.2,.1]),amp=.004)
    D['torso']=LB['torso'].at(hip+rb([0,0,-.07]),e+rb([0,-.19,-.52]),e+rb([0,-.24,-.26]),t,G,Wd,rb([1,0,0]),amp=.004)
    P['dcu']=Tr(e)@B.to_4x4()@Tr((0,.005,-.56))@Rot(.10,4,'X');P['head']=P['cam']@Tr((0,.12,-.02))
    R=np.full((NT_,8),.0072)*(1+.12*np.sin(np.arange(NT_)[:,None]*2.1+np.arange(8)/8*W2*2));D['tether']=geo.sweep(tether(t),R,(0,.3,1))[0].reshape(-1,3);D['eclats']=shards(t)
    P['outil']=tool(t) if t<H1 else tool(t)@Tr((.0+.5*(t-H1),-.95*(t-H1),.35*(t-H1)))@Rot(2.6*(t-H1),4,'Z')@Rot(1.7*(t-H1),4,'X')
    P['crochet']=Tr(ANCH);P['corps']=Tr(e)@B.to_4x4();Bn=np.array(B)          # soft parts live in the frame of the body : same motion blur as the camera
    for n in D:
        if n!='eclats': D[n]=(np.asarray(D[n])-e)@Bn
    return P,mesh,D
# ------------------------------------------------------------------ debris : one mesh of flat plates
_r=np.random.default_rng(21);WU=np.array([0,.62,.785])       # width direction of the solar wings
def wing(x,y,w): return np.array([x,y,2.2])+WU*w
SP=[wing(-10.5,14,2.0),wing(9.0,14,-1.6),wing(-6.2,14,-1.2),wing(4.6,14,1.8)]
def _mk():
    t0=[];p=[];v=[];s=[];z=[];n=230
    for k in range(n):                                         # the incoming cloud : crosses y=0 at time t0
        near=k<16;r=_r.uniform(.9,2.6) if near else _r.uniform(2.5,13);a=_r.uniform(-.5,3.6);t0.append(_r.uniform(18.9,20.6) if near else _r.uniform(17.2,21.6));p.append((r*math.cos(a),0,r*math.sin(a)*.8));v.append((_r.normal(0,1.2),-30*_r.uniform(.85,1.15),_r.normal(0,.8)));s.append((.018+.05*_r.random()) if near else .05+.30*_r.random()**1.6);z.append(0)
    for k in range(16):                                        # wreckage, seen from far away
        a=_r.uniform(.2,2.9);q=_r.uniform(2.8,6.5);t0.append(_r.uniform(18.7,21.) if k<11 else _r.uniform(17.4,18.4));p.append((q*math.cos(a),0,q*math.sin(a)));v.append((_r.normal(0,.5),-29*_r.uniform(.9,1.1),_r.normal(0,.4)));s.append(_r.uniform(.4,.85));z.append(0)
    for c,h in zip(SP+[np.array([.5,1.3,.1]),np.array([-.9,.9,-.2])],(*HITS,H1,H1,H2)):
        for k in range(120): d=_r.normal(0,1,3);d/=np.linalg.norm(d);t0.append(h);p.append(c+d*.2);v.append(d*_r.uniform(.5,5.5)+np.array([0,-2.6*_r.random(),.3]));s.append((.04+.24*_r.random()**2) if c[1]>5 else .006+.035*_r.random()**2);z.append(1)
    return [np.array(q,float) for q in(t0,p,v,s,z)]
SH=_mk();_n=len(SH[0]);_ax=_r.normal(0,1,(_n,3));_ax/=np.linalg.norm(_ax,axis=1,keepdims=True);_om=_r.uniform(1,11,_n);_as=_r.uniform(.35,1,_n);_u=np.cross(_ax,_r.normal(0,1,(_n,3)));_u/=np.linalg.norm(_u,axis=1,keepdims=True);_w=np.cross(_ax,_u)
def shards(t):
    t0,p,v,s,z=SH;x=t-t0;c=p+v*x[:,None];on=np.where(z>0,(x>=0)&(t<48.9),(t>14.9)&(t<23.5));a=_om*t;tl=.75
    U=_u*np.cos(a)[:,None]+(_ax*math.sin(tl)+_w*math.cos(tl))*np.sin(a)[:,None];V=np.cross(_ax*math.cos(tl)-_w*math.sin(tl),U);sz=(s*on)[:,None]
    return np.stack([c-U*sz-V*sz*_as[:,None],c+U*sz-V*sz*_as[:,None]*.6,c+U*sz*.7+V*sz*_as[:,None],c-U*sz*.8+V*sz*_as[:,None]*.8],1).reshape(-1,3)
# ------------------------------------------------------------------ geometry    0 white 1 alu 2 dark 3 gold foil 4 rail 5 quilt 6 red 7 light
def station():
    b=Bag();r=np.random.default_rng(2)
    # work site : a box of blankets and bolts at the end of the truss
    b.box((.0,.95,-.62),(1.50,.50,.86),5);b.box((.0,.685,-.34),(.62,.03,.30),1);b.box((-.50,.69,-.25),(.26,.02,.22),3);b.box((.52,.69,-.80),(.34,.03,.36),3);b.box((.55,.685,-.30),(.28,.05,.24),0);b.box((.55,.655,-.30),(.20,.02,.05),2);b.box((-.30,.69,-.86),(.50,.03,.24),0)
    for x in(-.26,-.14,.10,.22):
        for z in(-.23,-.45): b.tube((x,.66,z),(x,.675,z),.011,2,6)
    b.tube((BOLT[0],.62,BOLT[2]),(BOLT[0],.675,BOLT[2]),.030,1,6);b.tube((BOLT[0],.655,BOLT[2]),(BOLT[0],.672,BOLT[2]),.046,2,20)
    def rail(a,c,n=(0,.17,0)):
        a,c,n=(np.array(q,float) for q in(a,c,n));b.tube(a,c,.0135,4,12,.2)
        for q in(a,c): b.tube(q,q+n,.011,1,8);b.box(q+n,(.05,.02,.05),1)
    rail((-.62,*RAIL),(.62,*RAIL));rail((-1.3,.55,-.95),(-1.3,.55,.1));rail((1.25,.55,-1.1),(1.25,.55,0.));b.box((ANCH[0],.74,ANCH[2]),(.14,.10,.14),1);b.box((-1.10,.84,-.45),(.55,.14,1.1),0);b.box((1.10,.84,-.50),(.55,.14,1.2),0)
    b.box((.02,-.04,-1.64),(.52,.40,.025),1);b.box((.02,.45,-1.66),(.07,.75,.05),1);b.tube((.02,.80,-1.66),(.02,.80,-1.0),.035,1)
    for s in(-1,1): b.tube((.02+s*.125-.075,.03,-1.60),(.02+s*.125-.03,.03,-1.505),.012,4,8);b.tube((.02+s*.125-.03,.03,-1.505),(.02+s*.125+.03,.03,-1.505),.012,4,8);b.tube((.02+s*.125+.075,.03,-1.60),(.02+s*.125+.03,.03,-1.505),.012,4,8)
    # truss, running away along +Y
    lattice(b,(0,1.3,-1.35),(0,46,-1.35),2.5,2.5,18,.055,1)
    for y in np.arange(2,45,2.4):
        for s in(-1,1):
            if r.random()<.75: b.box((s*r.uniform(.5,.9),y,-.10+r.uniform(-.1,.15)),(r.uniform(.4,.9),r.uniform(.6,1.6),r.uniform(.25,.6)),r.choice([5,5,3,5,0]))
        for q in range(3): b.tube((-.25+.12*q,y,-.02),(-.25+.12*q,y+2.5,-.02),.028,[2,0,4][q],8,3)
    for y in np.arange(1.5,44,3.1): rail((1.32,y,-.05),(1.32,y+1.5,-.05),(-.12,0,-.1));rail((-1.32,y,-.05),(-1.32,y+1.5,-.05),(.12,0,-.1))
    # pressurised modules below
    def module(y0,y1,x,z,R,p=0):
        b.tube((x,y0+.7,z),(x,y1-.7,z),R,p,48,.5)
        for y in(y0+.7,y1-.7): b.tube((x,y-.10,z),(x,y+.10,z),R*1.035,1,48)
        b.tube((x,y0,z),(x,y0+.72,z),R*.62,5,32);b.tube((x,y1-.72,z),(x,y1,z),R*.62,5,32)
        for a in np.arange(0,W2,W2/12):
            for y in np.arange(y0+1,y1-1.4,1.25): c=np.array([x+math.cos(a)*(R+.02),y+.6,z+math.sin(a)*(R+.02)]);M=np.array(Rot(a,3,'Y').transposed());b.box(c,(.05,1.12,R*.47),r.choice([0,0,5,5,0]),M)
    module(6,15,0,-5.2,2.15);module(15,26,0,-5.2,2.15);module(27,38,0,-5.2,2.1,5)
    for s in(-1,1): b.tube((s*2,17.5,-5.2),(s*9,17.5,-5.2),1.9,0,40,.5);b.tube((s*8.9,17.5,-5.2),(s*9.3,17.5,-5.2),1.5,1,32)
    b.tube((0,13,-3.2),(0,13,-2.4),.7,1,24);b.tube((0,30,-3.2),(0,30,-2.4),.7,1,24)
    for y in(14,32):                                            # wing masts and rotary joints
        b.tube((-2.6,y,2.2-.0),(2.6,y,2.2),.34,0,24);b.tube((0,y,-.2),(0,y,2.2),.26,1,18)
        for s in(-1,1): lattice(b,(s*2.6,y,2.2),(s*27,y,2.2),.42,.42,34,.022,1);b.box((s*2.9,y,2.2),(.35,5.6,.35),0,np.array(Rot(math.atan2(WU[2],WU[1]),3,'X')))
    for s in(-1,1):                                             # radiators
        for q in range(5): b.box((s*3.4,21+q*2.0,-.4-.0*q),(4.2,1.85,.06),0)
    for k in range(4): b.tube((2.1,24,-3.5),(5.5+k,24-3*k,-1+2*k),.0001,1,3) if 0 else None
    d=Bag();a=np.linspace(0,1.25,8);
    for q,w in zip(a,a[1:]): d.tube((math.sin(q)*1.1,0,-math.cos(q)*1.1),(math.sin(w)*1.1,0,-math.cos(w)*1.1),.03,0,6)
    b.tube((1.1,9,.1),(1.1,9,2.6),.05,1,10);v,f=ball(.75,(0,0,0),14);m=v[:,2]<.05;v=v*np.array([1,1,.45]);v[~m]=v[~m]*np.array([1,1,0])+np.array([0,0,.02]);b.put(v@np.array(Rot(.9,3,'X')).T+np.array([1.1,9,2.9]),f,0)
    return b.get()
def wings():
    """blankets of cells, cut in segments ; those that are hit fly away"""
    ok=Bag();bad=[];hit={}
    for j,y in enumerate((14,32)):
        for s in(-1,1):
            for side in(-1,1):
                for k in range(8):
                    x0=3.3+k*2.95;c=wing(s*(x0+1.42),y,side*1.55);M=np.array(Rot(math.atan2(WU[2],WU[1]),3,'X'))
                    d=min((np.linalg.norm(c-q),i) for i,q in enumerate(SP)) if j==0 else (99,0)
                    if d[0]<2.3: b=Bag();b.box((0,0,0),(2.84,2.5,.02),0);bad.append((b.get(),c,M,(*HITS,H1)[d[1]],SP[d[1]]))
                    else: ok.box(c,(2.84,2.5,.02),0,M)
    return ok.get(),bad
def ratchet():
    b=Bag();b.tube((0,-.055,0),(0,.045,0),.034,1,20,.02);b.tube((0,-.075,0),(0,-.05,0),.040,2,20);b.tube((.02,-.052,0),(.14,-.052,0),.013,1,12);b.tube((.14,-.052,0),(.34,-.052,0),.0205,2,18,.02);b.tube((.335,-.052,0),(.355,-.052,0),.024,6,18);b.box((.085,-.052,0),(.05,.035,.04),4);return b.get()
def dcu():
    b=Bag();b.box((0,-.02,0),(.27,.15,.20),5);b.box((0,.045,.01),(.25,.04,.17),1);b.box((-.055,-.02,.102),(.11,.07,.012),2);b.tube((.075,-.02,.10),(.075,-.02,.125),.021,6,18);b.box((-.070,-.005,.110),(.055,.010,.004),7);b.box((-.060,-.030,.110),(.075,.008,.004),7);b.box((0,.068,.03),(.16,.01,.07),2);b.box((0,.0755,.03),(.13,.006,.045),7);b.box((0,0,-.115),(.27,.11,.02),1)
    for x in(-.11,.11): b.tube((x,.06,.05),(x,.095,.05),.018,6 if x>0 else 1,14);b.tube((x,.06,-.03),(x,.085,-.03),.013,2,12)
    for x in(-.06,-.02,.02,.06): b.box((x,.072,-.055),(.018,.03,.03),1)
    b.tube((-.15,.02,-.04),(-.27,-.06,-.12),.022,0,12);b.tube((.15,.02,-.04),(.27,-.06,-.12),.022,0,12);return b.get()
def crochet():
    b=Bag();a=np.linspace(0,W2,22);p=np.stack([.020*np.cos(a)-.0,-.06+.010*0*a,.045*np.sin(a)],1)
    for q,r in zip(p,p[1:]): b.tube(q,r,.0062,1,8)
    b.tube((.0,-.06,0),(.055,-.085,.03),.011,6,10);b.tube((0,0,.0),(0,.08,0),.008,1,8);a=np.linspace(0,W2,18);p=np.stack([0*a,.0-.0+.03*np.cos(a)-.035,.03*np.sin(a)],1)
    for q,r in zip(p,p[1:]): b.tube(q,r,.006,1,8)
    return b.get()
# ------------------------------------------------------------------ materials
def m_sta(t,b):
    p=t.attr('a0');n=t.noise(2.2,6,.6);n2=t.noise(24,5,.65);col=t.mix(n,C(.50,.50,.49),C(.72,.72,.70));is_=lambda k:t.m('MULTIPLY',t.m('GREATER_THAN',p,k-.5),t.m('LESS_THAN',p,k+.5))
    for k,(a,c) in {1:(C(.28,.29,.31),C(.46,.47,.49)),2:(C(.018,.019,.022),C(.05,.05,.055)),3:(C(.55,.25,.03),C(.95,.55,.14)),4:(C(.62,.36,.03),C(.80,.50,.07)),5:(C(.52,.51,.48),C(.76,.75,.71)),6:(C(.45,.02,.012),C(.62,.05,.03)),7:(C(.01,.02,.01),C(.01,.02,.01))}.items(): col=t.mix(is_(k),col,t.mix(n2,a,c))
    ge=t.new('ShaderNodeTexCoord');br=t.new('ShaderNodeTexBrick');br.inputs['Scale'].default_value=1.;br.inputs['Mortar Size'].default_value=.008;br.inputs['Brick Width'].default_value=.62;br.inputs['Row Height'].default_value=.42
    sp=t.new('ShaderNodeSeparateXYZ');t.l.new(ge.outputs['Object'],sp.inputs[0]);cb=t.new('ShaderNodeCombineXYZ');t.l.new(t.m('ADD',sp.outputs[0],sp.outputs[1]),cb.inputs[0]);t.l.new(sp.outputs[2],cb.inputs[1]);t.l.new(cb.outputs[0],br.inputs['Vector']);se=t.m('SUBTRACT',1.,br.outputs['Fac'])
    wh=t.m('ADD',is_(0),is_(5));col=t.mix(t.m('MULTIPLY',t.m('MULTIPLY',br.outputs['Fac'],wh),.55),col,C(.16,.16,.16));st=t.step(t.noise(5,7,.72,scale=(1,.35,1)),.50,.72);col=t.mix(t.m('MULTIPLY',st,.32),col,C(.24,.20,.15));t.l.new(col,b.inputs['Base Color'])
    t.set(b,'Metallic',t.m('MULTIPLY',t.m('ADD',is_(1),is_(3)),.85));t.set(b,'Roughness',t.m('ADD',t.m('SUBTRACT',.55,t.m('MULTIPLY',t.m('ADD',is_(1),is_(3)),.22)),t.m('MULTIPLY',n2,.12)))
    qu=t.m('MULTIPLY',t.m('ADD',is_(5),is_(3)),t.noise(9,5,.68));t.l.new(t.bump(t.m('ADD',t.m('ADD',t.m('MULTIPLY',qu,2.6),t.m('MULTIPLY',t.m('MULTIPLY',se,wh),.25)),t.m('MULTIPLY',n2,.12)),.8,.02),b.inputs['Normal']);b.inputs['Emission Color'].default_value=C(.15,1.,.35);t.set(b,'Emission Strength',t.m('MULTIPLY',is_(7),.9))
def m_solar(t,b):
    co=t.new('ShaderNodeTexCoord');sp=t.new('ShaderNodeSeparateXYZ');t.l.new(co.outputs['Object'],sp.inputs[0]);u=sp.outputs[0];v=t.attr('a1') if 0 else t.m('ADD',t.m('MULTIPLY',sp.outputs[1],WU[1]),t.m('MULTIPLY',sp.outputs[2],WU[2])) if getattr(t,'flat',0)==0 else sp.outputs[1]
    g=0.
    for q,sc,w in((u,2.84/12,.05),(v,2.5/10,.05)): f=t.m('FRACT',t.m('DIVIDE',q,sc));g=t.m('MAXIMUM',g,t.m('MAXIMUM',t.m('LESS_THAN',f,w),t.m('GREATER_THAN',f,1-w)))
    n=t.noise(1.1,4,.6);ge=t.new('ShaderNodeNewGeometry');col=t.mix(n,C(.012,.016,.055),C(.035,.030,.085));col=t.mix(g,col,C(.40,.30,.20));col=t.mix(ge.outputs['Backfacing'],col,col);t.l.new(col,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.22;b.inputs['Coat Weight'].default_value=.6;b.inputs['Coat Roughness'].default_value=.08
def m_suit(red):
    def f(t,b):
        z=t.attr('a0');n=t.noise(11,4,.6);col=t.mix(n,C(.60,.60,.58),C(.78,.78,.76));bd=lambda a,c:t.m('MULTIPLY',t.step(z,a-.0015,a+.0015),t.m('SUBTRACT',1.,t.step(z,c-.0015,c+.0015)))
        for a,c in red: col=t.mix(bd(a,c),col,C(.55,.022,.015))
        di=t.step(t.noise(5,6,.7),.50,.72);col=t.mix(t.m('MULTIPLY',di,.28),col,C(.30,.28,.25));t.l.new(col,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.82;b.inputs['Sheen Weight'].default_value=.15
        sm=0.
        for k in range(1,9): sm=t.m('MAXIMUM',sm,bd(.11*k,.11*k+.004))
        t.l.new(t.bump(t.m('ADD',t.m('ADD',t.m('MULTIPLY',t.noise(24,6,.66,scale=(1,1,2.1)),2.6),t.m('MULTIPLY',t.noise(330,2),.18)),t.m('MULTIPLY',sm,-.7)),.75,.007),b.inputs['Normal'])
    return f
def m_eva(t,b):
    tip=t.attr('a0');st=t.attr('a1');n=t.noise(60,5,.6);col=t.mix(n,C(.55,.55,.53),C(.76,.76,.74));col=t.mix(t.m('MULTIPLY',tip,.95),col,t.mix(n,C(.10,.13,.17),C(.20,.24,.29)));col=t.mix(t.m('MULTIPLY',st,.85),col,C(.10,.10,.11));t.l.new(col,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.7
    v=t.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=260;t.l.new(t.new('ShaderNodeTexCoord').outputs['Object'],v.inputs['Vector']);t.l.new(t.bump(t.m('ADD',t.m('MULTIPLY',t.noise(45,4,.55),.9),t.m('MULTIPLY',t.m('MULTIPLY',v.outputs[0],tip),.8)),.28,.0026),b.inputs['Normal'])
VAL={}
def m_earth(ic,im):
    """everything is computed here (no lamp) : clean, and the night side can keep its towns"""
    def f(t,b):
        uv=t.new('ShaderNodeUVMap').outputs[0];a=t.new('ShaderNodeTexImage',image=ic,interpolation='Cubic');m=t.new('ShaderNodeTexImage',image=im,interpolation='Cubic');t.l.new(uv,a.inputs[0]);t.l.new(uv,m.inputs[0]);s=t.new('ShaderNodeSeparateColor');t.l.new(m.outputs[0],s.inputs[0]);wat,hi,cit=s.outputs
        ge=t.new('ShaderNodeNewGeometry');sun=t.new('ShaderNodeCombineXYZ');VAL['sun']=sun;bp=t.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=3.2;t.l.new(hi,bp.inputs['Height'])
        def dot(x,y): d=t.new('ShaderNodeVectorMath',operation='DOT_PRODUCT');t.l.new(x,d.inputs[0]);t.l.new(y,d.inputs[1]);return d.outputs['Value']
        nl=dot(bp.outputs[0],sun.outputs[0]);n0=dot(ge.outputs['Normal'],sun.outputs[0]);nv=dot(ge.outputs['Normal'],ge.outputs['Incoming']);hv=t.new('ShaderNodeVectorMath',operation='ADD');t.l.new(sun.outputs[0],hv.inputs[0]);t.l.new(ge.outputs['Incoming'],hv.inputs[1]);hn=t.new('ShaderNodeVectorMath',operation='NORMALIZE');t.l.new(hv.outputs[0],hn.inputs[0]);nh=t.m('MAXIMUM',dot(ge.outputs['Normal'],hn.outputs[0]),0.)
        day=t.step(n0,-.06,.16);li=t.m('MULTIPLY',t.m('ADD',t.m('MULTIPLY',t.m('MAXIMUM',nl,0.),1.25),.05),day);lc=t.mix(t.step(n0,-.02,.34),C(1.,.36,.12),C(1.,.97,.92))
        def mul(c,k): x=t.new('ShaderNodeVectorMath',operation='SCALE');t.l.new(c,x.inputs[0]);t.set(x,3,k);return x.outputs[0]
        def cm(c,d): x=t.new('ShaderNodeVectorMath',operation='MULTIPLY');t.l.new(c,x.inputs[0]);t.l.new(d,x.inputs[1]);return x.outputs[0]
        def add(c,d): x=t.new('ShaderNodeVectorMath',operation='ADD');t.l.new(c,x.inputs[0]);t.l.new(d,x.inputs[1]);return x.outputs[0]
        K=lambda c:(lambda n:(setattr(n.outputs[0],'default_value',c),n.outputs[0])[1])(t.new('ShaderNodeRGB'))
        sp=t.m('MULTIPLY',t.m('MULTIPLY',t.m('ADD',t.m('POWER',nh,260.),t.m('MULTIPLY',t.m('POWER',nh,40.),.16)),wat),t.m('MULTIPLY',day,1.5))
        gr=t.m('SUBTRACT',1.,t.m('MAXIMUM',nv,0.));hz=t.m('ADD',.09,t.m('MULTIPLY',t.m('POWER',gr,3.2),.80));hc=t.mix(t.step(n0,-.04,.24),C(.75,.24,.07),C(.16,.36,.80))
        c=mul(cm(a.outputs[0],lc),li);c=add(c,mul(lc,sp));x=t.new('ShaderNodeMix',data_type='RGBA');t.l.new(hz,x.inputs[0]);t.l.new(c,x.inputs[6]);t.l.new(mul(hc,t.m('MULTIPLY',day,t.m('ADD',.25,t.m('MULTIPLY',t.m('MAXIMUM',n0,0.),.75)))),x.inputs[7])
        ci=t.m('MULTIPLY',t.m('MULTIPLY',cit,t.m('SUBTRACT',1.,t.step(n0,-.14,.02))),t.m('MULTIPLY',t.m('SUBTRACT',1.,t.m('MULTIPLY',gr,.6)),1.7));c=add(x.outputs[2],mul(K(C(1.,.56,.20)),ci));nt=t.m('MULTIPLY',t.m('SUBTRACT',1.,day),.012);c=add(c,mul(cm(a.outputs[0],K(C(.45,.65,1.))),nt))
        e=t.new('ShaderNodeEmission');t.l.new(c,e.inputs[0]);e.inputs[1].default_value=1.;return e.outputs[0]
    return f
def skies(w=4096):
    """equirectangular backgrounds : stars, blue rim of the air, sunset rim"""
    h=w//2;el=(np.arange(h)+.5)/h*180-90;ph=-((np.arange(w)+.5)/w-.5)*W2;r=np.random.default_rng(8);st=np.zeros((h,w,3),np.float32);d=90+el;b=(RE+ALT)*np.sin(np.radians(np.minimum(d,90)));H=np.where(d<90,b-RE,900.)
    n=15000;z=r.uniform(-.36,1,n);e=np.degrees(np.arcsin(z));i=((e+90)/180*h).astype(int);j=r.integers(0,w,n);m=np.minimum(.05*r.pareto(1.5,n)+.03,5.);c=np.array([[1,.82,.65],[1,.95,.9],[.75,.86,1.]])[r.integers(0,3,n)];np.add.at(st,(i,j),c*m[:,None]/np.cos(np.radians(e))[:,None]**.5)
    lx,ly=np.meshgrid(ph,np.radians(el));v=np.stack([np.cos(ly)*np.cos(lx),np.cos(ly)*np.sin(lx),np.sin(ly)],-1);ga=v@np.array([.55,-.62,.56]);q=E1.geo.fbmv((v.reshape(-1,3)*6.).astype(float),6).reshape(h,w);st+=(np.exp(-(ga/.17)**2)*np.clip(.45+1.9*q,0,1)**2)[...,None]*np.array([.012,.013,.017]);st*=(H>0)[:,None,None]
    k=(H>=-30)[:,None];Hc=np.maximum(H,0)[:,None];g=lambda s:np.exp(-Hc/s)*k;day=np.concatenate([.34*g(14)+.10*g(30),.62*g(15)+.22*g(30),1.15*g(18)+.55*g(34)],1)[:,None]*np.ones((1,w,1))
    az=np.cos(ph-math.atan2(.88,.47));cr=np.exp(-((1-az)/.16)**1)+.25*np.exp(-((1-az)/.7));ss=np.concatenate([2.2*g(9)+.25*g(26),.75*g(11)+.30*g(26),.16*g(12)+.75*g(30)],1)[:,None]*cr[None,:,None];return [x.astype(np.float32) for x in(st,day,ss)]
def build(tex):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;np.random.seed(1);O={};DF={};ms=mat('station',m_sta,False);sharp=lambda o:o.data.set_sharp_from_angle(angle=math.radians(38))
    sta=ob('station',mk('station',*station(),ms));sharp(sta);ok,bad=wings();mp=mat('solaire',m_solar,False);ob('ailes',mk('ailes',*ok,mp,False));mq=mat('solaire2',lambda t,b:(setattr(t,'flat',1),m_solar(t,b))[1],False);BD=[(ob('seg%d'%i,mk('seg%d'%i,*q[0],mq,False)),)+q[1:] for i,q in enumerate(bad)]
    for n,g in(('outil',ratchet),('dcu',dcu),('crochet',crochet)): O[n]=ob(n,mk(n,*g(),ms));sharp(O[n])
    def lamp(n,L,d,c,e):
        b=Bag();[b.box(p,d,0) for p in L];return ob(n,mk(n,*b.get(),mat(n,emis(c,e),False),False))
    lamp('projo',[(1.2,7,.5),(-1.2,16,.5),(1.2,25,.5),(-2.3,9,-4.),(2.3,20,-4.),(-9.4,17.5,-5.2),(9.4,17.5,-5.2)],(.26,.26,.14),(1.,.93,.80),42.);bal=lamp('balise',[(0,14,3.0),(27.3,14,2.2),(-27.3,14,2.2),(0,32,3.)],(.42,.42,.42),(1.,.03,.015),60.)
    v,f=ball(1.,(0,0,0),10);EC=ob('eclair',mk('eclair',v,f,None,mat('eclair',emis((1.,.80,.55),40.),False)));EL=bpy.data.lights.new('el','POINT');EL.color=(1,.8,.55);ELo=ob('el',EL)
    mg=mat('gant',m_eva,False);HM={}
    for nd in mg.node_tree.nodes:                             # thick woven fabric on gloves and boots
        if nd.type=='BUMP': nd.inputs['Strength'].default_value=.75;nd.inputs['Distance'].default_value=.0065
    for s,sg in(('R',1),('L',-1)):
        HINFO[s]=[];HM[s]=[]
        for i in range(NC): v,f,a,wb=geo.hand(i/(NC-1),sg);v=puff(v,f,.0042);HM[s].append(mk('h%s%d'%(s,i),v,f,a,mg));HINFO[s].append(wb)
        O['hand'+s]=ob('hand'+s,HM[s][0]);v,f,a=geo.boot2();v=v+geo.vnorm(v,f)*.012;O['boot'+s]=ob('boot'+s,mk('boot'+s,v,f,a*np.array([0,1.]),mg));b=Bag();b.tube((0,0,-.016),(0,0,.016),.064,1,36,.01);b.tube((0,0,.012),(0,0,.030),.069,6 if s=='R' else 2,36,.01);O['ring'+s]=ob('ring'+s,mk('ring'+s,*b.get(),ms));sharp(O['ring'+s])
    m1=mat('manche',m_suit([(.36,.40)]),False,1);m3=mat('pant',m_suit([(.44,.49)]),False,1);m2=mat('torse',m_suit([]),False,1);ar=[(0,.058),(.12,.070),(.45,.083),(.55,.088),(1,.108)];lg=[(0,.082),(.12,.096),(.5,.106),(1,.132)]
    LB.update(armR=geo.Limb(.67,ar,1.3),armL=geo.Limb(.67,ar,5.1),legR=geo.Limb(.90,lg,21.3),legL=geo.Limb(.90,lg,25.1),torso=geo.Limb(.78,[(0,.165),(.2,.165),(.6,.170),(.9,.15),(1,.11)],3.3,120,.008,1.1))
    for n in('armR','armL'): q=LB[n];q.R=q.R*np.sqrt(np.clip(1-np.clip((q.Z-(q.L-.10))/.10,0,1)**2,.0004,1))
    def shape(n,v,f,a,m,rest=None):
        me=mk(n,v,f,a,m)
        if rest is not None: me.attributes.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',rest.astype(np.float32).ravel())
        o=ob(n,me);o.shape_key_add(name='B');DF[n]=(o,me,o.shape_key_add(name='P'),o.shape_key_add(name='N'));return o
    for n,l in LB.items(): shape(n,l.rest,l.f,l.a,{'a':m1,'l':m3,'t':m2}[n[0]],l.rest)
    def m_rope(t,b): z=t.attr('a0');t.l.new(t.mix(t.step(t.m('FRACT',t.m('MULTIPLY',z,90.)),.3,.6),C(.30,.31,.33),C(.62,.63,.65)),b.inputs['Base Color']);b.inputs['Metallic'].default_value=.8;b.inputs['Roughness'].default_value=.35
    z=np.repeat(np.arange(NT_)*.011,8);shape('tether',np.zeros((NT_*8,3)),geo.grid_faces(NT_,8),np.stack([z,0*z],1),mat('filin',m_rope,False))
    def m_shard(t,b): t.l.new(t.mix(t.attr('a0'),C(.60,.60,.62),C(.60,.38,.14)),b.inputs['Base Color']);b.inputs['Metallic'].default_value=.55;b.inputs['Roughness'].default_value=.28;t.l.new(t.mix(t.attr('a0'),C(1.,.95,.9),C(1.,.7,.35)),b.inputs['Emission Color']);VAL['shard']=b.inputs['Emission Strength']
    sh=shape('eclats',np.zeros((_n*4,3)),np.arange(_n*4).reshape(-1,4),np.stack([np.repeat(SH[4]*(_r.random(_n)<.7),4)]*2,1),mat('eclat',m_shard,False));sh.data.polygons.foreach_set('use_smooth',np.zeros(_n,bool))
    # Earth
    nr,ns=150,256;th=np.r_[0.,np.linspace(.05,1,nr)]*math.radians(23.9);ps=np.arange(ns)/ns*W2;V=np.stack([np.sin(th)[:,None]*np.cos(ps),np.sin(th)[:,None]*np.sin(ps),np.cos(th)[:,None]*np.ones(ns)],-1).reshape(-1,3)*RE;F=geo.grid_faces(nr+1,ns);ims=[bpy.data.images.load(os.path.abspath(p)) for p in tex];ims[1].colorspace_settings.name='Non-Color'
    me=mk('terre',V,F,None,mat('terre',m_earth(*ims),False));rr=np.degrees(np.repeat(th,ns))/24.;uvv=np.stack([.5+.5*rr*np.tile(np.cos(ps),nr+1),.5+.5*rr*np.tile(np.sin(ps),nr+1)],1);ix=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',ix);me.uv_layers.new(name='uv').data.foreach_set('uv',uvv[ix].astype(np.float32).ravel());TE=ob('terre',me)
    if me.polygons[500].normal.z<0: me.flip_normals()
    TE.visible_diffuse=False;TE.visible_shadow=False;v,f=ball(48.,(0,0,0),12);SU=ob('soleil',mk('soleil',v,f,None,mat('soleil',emis((1.,.93,.82),260.),False)))
    for a in('visible_diffuse','visible_glossy','visible_shadow'): setattr(SU,a,False)
    for n in('projo','balise','soleil','terre','eclat','station'): bpy.data.materials[n].cycles.emission_sampling='NONE'
    cd=bpy.data.cameras.new('cam');cd.sensor_fit='VERTICAL';cd.sensor_height=24;cd.lens=12/math.tan(math.radians(94)/2);cd.clip_start=.02;cd.clip_end=30000;co=ob('cam',cd);sc.camera=co;O['cam']=co
    def sunl(e,c,an): l=bpy.data.lights.new('s','SUN');l.energy=e;l.color=c;l.angle=an;o=ob('s',l);return l,o
    KEY,ko=sunl(4.6,(1,.97,.92),.0093);ES,eo=sunl(.9,(.55,.75,1.),2.2);eo.matrix_world=Rot(math.pi,4,'X');MO,mo=sunl(.13,(.6,.75,1.),.05);mo.matrix_world=Tr((0,0,0))@Vector((.5,.45,.75)).to_track_quat('Z','Y').to_matrix().to_4x4()
    hl=bpy.data.lights.new('head','SPOT');hl.color=(1.,.95,.86);hl.spot_size=math.radians(100);hl.spot_blend=.9;hl.shadow_soft_size=.02;O['head']=ob('head',hl)
    wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;t=NT(wd.node_tree);t.n.clear();bg=t.new('ShaderNodeBackground');ou=t.new('ShaderNodeOutputWorld');t.l.new(bg.outputs[0],ou.inputs[0]);acc=None;W_=[]
    for n,a in zip(('et','jour','soir'),skies()):
        h,w=a.shape[:2];im=bpy.data.images.new(n,w,h,float_buffer=True,is_data=True);px=np.ones((h,w,4),np.float32);px[...,:3]=a;im.pixels.foreach_set(px.ravel());e=t.new('ShaderNodeTexEnvironment',image=im);vm=t.new('ShaderNodeVectorMath',operation='SCALE');t.l.new(e.outputs[0],vm.inputs[0]);W_.append(vm.inputs['Scale'])
        if acc is None: acc=vm.outputs[0]
        else: q=t.new('ShaderNodeVectorMath',operation='ADD');t.l.new(acc,q.inputs[0]);t.l.new(vm.outputs[0],q.inputs[1]);acc=q.outputs[0]
    t.l.new(acc,bg.inputs[0]);wd.cycles.sampling_method='NONE'
    sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.max_bounces=3;c.diffuse_bounces=2;c.glossy_bounces=2;c.transparent_max_bounces=4;c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.caustics_reflective=False;c.caustics_refractive=False;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.sample_clamp_indirect=2;c.sample_clamp_direct=12
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.5;sc.render.use_persistent_data=True;sc.render.fps=FPS;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.render.image_settings.file_format='PNG'
    def setkeys(o,Ms):
        o.animation_data_clear()
        for fr,M in Ms:
            l,q_,s_=M.decompose()
            if fr>Ms[0][0] and q_.dot(o.rotation_quaternion)<0:q_=-q_
            o.location=l;o.rotation_quaternion=q_;o.scale=s_
            for p in('location','rotation_quaternion','scale'): o.keyframe_insert(p,frame=fr)
    def goto(f):
        fs=(f-1,f,f+1);t=wrap(f/FPS);tt=[t+(x-f)/FPS for x in fs]
        global wrap_;P=[pose(x if -1<x<WRAP else x) for x in tt];[setkeys(O[n],[(x,p[0][n]) for x,p in zip(fs,P)]) for n in O];[setkeys(DF[n][0],[(x,p[0]['corps']) for x,p in zip(fs,P)]) for n in DF if n!='eclats']
        for n,(o,me,ka,kb) in DF.items():
            a_,b_,c_=(np.asarray(p[2][n],np.float32).ravel() for p in P);k0=me.shape_keys.key_blocks[0];me.vertices.foreach_set('co',b_);k0.data.foreach_set('co',b_);ka.data.foreach_set('co',a_);kb.data.foreach_set('co',c_);me.shape_keys.animation_data_clear()
            for K,vals in((ka,(1,0,0)),(kb,(0,0,1))):
                for x,v in zip(fs,vals): K.value=v;K.keyframe_insert('value',frame=x)
            me.update()
        for s in'RL': O['hand'+s].data=HM[s][P[1][1][s]]
        def seg(c,M,h,sp,q):
            x=max(0.,q-h);d=c-sp;ax=Vector(np.cross(d,(0,1,.3))).normalized();return Tr(c+x*(d*.35+np.array([0,-.55,.12])))@Rot(.55*x+.5*(1-math.exp(-x*3)),4,ax)@Matrix(M).to_4x4()
        for o,c,M,h,sp in BD: setkeys(o,[(x,seg(c,M,h,sp,q)) for x,q in zip(fs,tt)])
        setkeys(TE,[(x,Tr((0,0,-(RE+ALT)))@Rot(math.radians(.069*q*1.6),4,'X')) for x,q in zip(fs,tt)])
        sd=sundir(t);el=S1(t,SUNEL);nt=night(t);SU.location=sd*9000;ko.matrix_world=Vector(sd).to_track_quat('Z','Y').to_matrix().to_4x4();low=S(el,-HZ-.2,-8);vis=S(el,-HZ-.6,-HZ+2.5);KEY.energy=4.6*vis;KEY.color=(1.,.45+.52*low,.16+.76*low)
        for i in range(3): VAL['sun'].inputs[i].default_value=sd[i]
        k=max(((math.exp(-(t-h)*11),q,w) for h,q,w in zip((*HITS,H1,H2),[*SP[:4],np.array([-1.5,2.4,.8])],(1.,1.1,1.3,1.5,.7)) if t>=h),default=(0,SP[0],1),key=lambda z:z[0]);EC.hide_render=k[0]<.06 or k[2]<1;EC.matrix_world=Tr(k[1])@Matrix.Scale(k[2]*.55*(.2+.8*k[0]),4);EL.energy=5200*k[0]*k[2];ELo.location=k[1]+np.array([0,-.9,.3]);dy=S(el,-24,20);ES.energy=.85*S(el,-16,24)+.012;W_[0].default_value=.10+.9*nt;W_[1].default_value=.62*dy;W_[2].default_value=.95*win(el,-33,-22,-6,10);hl.energy=(.15+3.2*nt)*(1-.72*S(-float(track(t,LOOK)[1]),25,55));VAL['shard'].default_value=.10+.65*win(t,14.5,15,19.2,20.6)*1. ;bal.hide_render=(t%1.5)>.35;sc.view_settings.exposure=.35+.75*nt;sc.frame_set(f)
    return sc,goto
if __name__=='__main__':
    import argparse,time,subprocess
    A=argparse.ArgumentParser();A.add_argument('--range',default='1:1200');A.add_argument('--out',required=True);A.add_argument('--w',type=int,default=int(os.environ.get('LARGEUR',720)));A.add_argument('--sky');A.add_argument('--list');a=A.parse_args();sp=int(os.environ.get('ECHANTILLONS',32));N=os.environ.get('CIEL','2048');tex=[os.path.join(_H,'terre_%s_%s.png'%(N,k)) for k in'cm']
    if not all(map(os.path.exists,tex)): subprocess.check_call([sys.executable,os.path.join(_H,'terre.py'),N],cwd=_H)
    d,f_=map(int,a.range.split(':'));fr=[int(x) for x in a.list.split(',')] if a.list else range(d,f_+1);os.makedirs(a.out,exist_ok=True);sc,goto=build(tex);sc.render.resolution_x=a.w;sc.render.resolution_y=a.w*16//9;sc.cycles.samples=sp
    for f in fr:
        p=os.path.join(os.path.abspath(a.out),'f_%04d.png'%f)
        if os.path.exists(p):continue
        t0=time.time();E1.render(sc,goto,f,p);print('Saved FRAME',f,round(time.time()-t0,1),flush=True)
