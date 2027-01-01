"""episode 3 : window cleaner, 80th floor. World : facade = plane y=GY, camera on the platform looks +Y, street at z=-GZ"""
import sys,os,math
_H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(_H,'..','ep2_plateforme'),os.path.join(_H,'..','ep1_pylone')]
import scene_ep2 as E2
import scene_ep1 as E1
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
import geo
from scene_ep1 import mk,ob,NT,C,S,track,ik,gust,tau,noise,buzz
from scene_ep2 import Bag,mat,wet,ball,emis,m_steel,m_cloth,m_glove,FOG,Tr,Rot,win,W2
FPS=24;T=48.;WRAP=47.2;GY=.66;GZ=290.;FLH=3.6
SNAP=18.25;CATCH=20.4;BRK=(14.3,16.3,17.6)        # the cut of the loop is hidden in the black-out at WRAP
wrap=lambda t:(lambda u:u-T if u>WRAP else u)(t%T)
PIV=np.array([-2.1,0,1.25])
# ------------------------------------------------------------------ choreography
ZH=-2.05                     # eye height once hanging : one floor lower, level with the empty office
EYE=[(0,(0,-.06,1.62)),(4.0,(0,-.06,1.62)),(5.2,(-.15,-.20,1.60)),(8.4,(-.15,-.20,1.60)),(10.0,(1.50,-.13,1.66)),(13.3,(1.46,-.13,1.66)),(17.0,(1.62,-.13,1.70)),(18.15,(.70,-.10,1.60)),(19.45,(.70,-.14,1.52)),(20.4,(.20,-.44,ZH-.38)),(20.85,(.05,-.52,ZH+.20)),(21.35,(.05,-.50,ZH-.12)),(22.0,(.0,-.50,ZH)),(38.6,(.0,-.50,ZH)),(40.4,(.0,-.20,ZH)),(48,(0,-.20,ZH))]
LOOK=[(0,(3,-3,0)),(3.9,(-3,-2,0)),(5.2,(152,-52,3)),(8.3,(146,-58,-2)),(10.0,(78,14,2)),(11.7,(80,18,0)),(12.7,(-78,10,-4)),(13.3,(-80,13,-2)),(14.15,(77,15,3)),(15,(78,15,3)),(17.0,(79,17,-2)),(18.1,(84,-4,-2)),(18.5,(87,-10,-6)),(18.8,(88,-30,-9)),(19.1,(86,-58,-8)),(19.5,(84,-70,-4)),(20.35,(62,-58,16)),(20.95,(85,-62,-12)),(22.4,(138,-58,5)),(25.6,(150,-55,0)),(26.8,(-62,2,-5)),(28.2,(-58,8,2)),(29.3,(-14,64,6)),(31.0,(-8,66,-3)),(33.2,(60,-20,2)),(34.6,(135,-60,-3)),(38.4,(148,-63,3)),(40.3,(6,-3,-3)),(44,(2,-5,3)),(48,(0,-16,12))]
BODY=[(0,(0,)),(4.1,(0,)),(5.2,(125,)),(8.4,(125,)),(10.0,(25,)),(11.7,(25,)),(12.7,(-15,)),(13.3,(-15,)),(14.1,(25,)),(17.0,(40,)),(18.1,(82,)),(19.5,(82,)),(21,(90,)),(22.4,(140,)),(25.6,(150,)),(27.0,(-40,)),(29.5,(0,)),(31.0,(0,)),(34.6,(140,)),(38.4,(148,)),(40.3,(0,)),(48,(0,))]
def shake(t):
    a=sum(k*math.exp(-(t-t0)*d) for t0,k,d in((BRK[0],1.4,6),(BRK[1],2.0,6),(BRK[2],2.8,5),(SNAP,5.,2.6),(CATCH,6.5,2.2)) if t>=t0);return a
jolt=lambda t,s:sum(math.sin((t-SNAP)*W2*f+s*2.3+f)*a for f,a in((4.3,.5),(6.7,.4),(9.1,.25)))
hang=lambda t:S(t,19.5,20.3)*(t>0)
def tilt(t):
    if t<SNAP: return .012*noise(t,30)+.004*shake(t)*jolt(t,12)+.035*S(t,16.3,17.9)
    x=t-SNAP;return math.radians(80)*(1-math.exp(-x*1.5)*math.cos(x*2.6))*S(t,SNAP-.1,SNAP+1.35)+.035
def plat(t): a=tilt(t);return Tr((0,-.03*(gust(t)-1),0))@Tr(PIV)@Rot(a,4,'Y')@Tr(-PIV)
def eye(t):
    G=gust(t);q=shake(t);h=hang(t)
    b=track(t,EYE)
    if SNAP<t<20.3:                                   # first carried down by the platform, then thrown off it
        u=1-S(t,19.45,20.1);b=b+(np.array(plat(t)@Vector((.70,-.14,1.50)))-b)*u
    return b+np.array([.012*noise(t,1)+.004*q*jolt(t,1)+.07*h*math.sin(t*1.3)+.002*G*buzz(t,1),.010*noise(t,2)+.03*h*math.sin(t*1.7+1)-.03*(G-1)*(1-h),.008*noise(t,3)+.004*q*jolt(t,3)+.002*G*buzz(t,3)])
def cam(t):
    y,p,r=track(t,LOOK);G=gust(t);b=.36*G**1.4;q=shake(t);h=hang(t)
    y+=noise(t,4)+b*buzz(t,4)+.8*q*jolt(t,4)+4*h*math.sin(t*1.1);p+=.8*noise(t,5)+b*buzz(t,5)+.7*q*jolt(t,5);r+=.9*noise(t,6)+1.1*b*buzz(t,6)+1.1*q*jolt(t,6)+4*h*math.sin(t*1.3)
    return Tr(eye(t))@(Rot(math.radians(-y),4,'Z')@Rot(math.radians(90+p),4,'X')@Rot(math.radians(r),4,'Z'))
def basis(x,yh):
    x=np.array(x,float);x/=np.linalg.norm(x);y=np.array(yh,float);y-=x*(x@y);y/=np.linalg.norm(y);z=np.cross(x,y);return Matrix([[x[i],y[i],z[i]] for i in range(3)]).to_quaternion()
SQ=np.array([0,.20,.16]);SQ=SQ/np.linalg.norm(SQ)
QS=basis(-SQ,(0,.16,-.20)) if 0 else basis(-SQ,(0,1,-1));QX=Quaternion();QZ=basis((0,0,-1),(0,1,0));QG=Rot(-.10,3,'X').to_quaternion();QB=basis((-1,0,0),(0,-1,0))
sw=lambda t:np.array([.20+.17*math.sin(W2*t/2.),GY-.265,1.70+.04*math.sin(W2*t)])
# (time, frame, position, orientation, curl)   frames : p platform, w world, e eye
HK={'R':[(0,'p',sw,QS,1),(4.1,'p',sw,QS,1),(5.0,'p',(-.42,-.37,1.05),QB,1),(8.3,'p',(-.42,-.37,1.05),QB,1),(9.6,'p',(1.38,.36,.78),QX,1),(17.1,'p',(1.38,.36,.78),QX,1),(17.9,'p',(1.16,-.37,1.05),QB,1),(19.5,'p',(1.16,-.37,1.05),QB,1),(19.72,'e',(.42,.46,-.10),QG,.1),(20.5,'e',(.40,.44,.02),QG,0),(21.6,'e',(.34,.38,-.20),QG,.3),(27,'e',(.30,.36,-.34),QG,.5),(38.6,'e',(.30,.36,-.34),QG,.5),(40.3,'w',(.19,GY-.012,ZH+.02),QG,0),(44,'w',(.19,GY-.012,ZH-.03),QG,0),(46.6,'w',(.20,GY-.03,ZH-.42),QG,.15),(48,'w',(.20,GY-.05,ZH-.5),QG,.2)],
    'L':[(0,'p',(-.30,.36,.78),QX,1),(4.1,'p',(-.30,.36,.78),QX,1),(5.2,'p',(.12,-.37,1.05),QB,1),(8.3,'p',(.12,-.37,1.05),QB,1),(9.6,'p',(.62,.36,.78),QX,1),(17.1,'p',(.62,.36,.78),QX,1),(17.9,'p',(1.10,.36,.78),QX,1),(19.6,'p',(1.10,.36,.78),QX,1),(19.82,'e',(-.40,.46,-.12),QG,.15),(20.5,'e',(-.38,.44,.0),QG,0),(21.6,'e',(-.32,.40,-.20),QG,.2),(27,'e',(-.28,.36,-.34),QG,.5),(38.6,'e',(-.28,.36,-.34),QG,.5),(48,'e',(-.27,.30,-.44),QG,.6)]}
def handpose(t,s):
    def ev(k):
        a,fr,p,q,c=k;p=np.array(p(t) if callable(p) else p,float)
        if fr=='p': M=plat(t);return np.array(M@Vector(p)),M.to_quaternion()@q,c
        if fr=='e': e=eye(t);fl=math.exp(-max(0,t-20.6)*.8)*hang(t);p=p+fl*np.array([.05*math.sin(t*8+len(s)),.05*math.cos(t*7),.07*math.sin(t*9+(s=='R'))]);Bq=Rot(-math.radians(float(track(t,BODY)[0])),3,'Z');return e+np.array(Bq@Vector(p)),Bq.to_quaternion()@q,c
        return p,q,c
    K=HK[s]
    for a,b in zip(K,K[1:]):
        if t<=b[0]:
            u=S(t,a[0],b[0]);p,q,c=ev(a);p2,q2,c2=ev(b);return p+(p2-p)*u,q.slerp(q2,u),c+(c2-c)*u
    return ev(K[-1])
NC=9;HINFO={};LB={};WD=np.array([-.93,-.22,.10]);WD=WD/np.linalg.norm(WD);WV=np.array([-3.4,-.8,-9.2]);WV2=np.array([-2.4,-.4,-8.])
def pose(t):
    t=wrap(t);P={};D={};e=eye(t);P['cam']=cam(t);mesh={};G=gust(t);h=hang(t);by=math.radians(float(track(t,BODY)[0]));Bm=Rot(-by,3,'Z');rb=lambda v:np.array(Bm@Vector(v));dn=S(-float(track(t,LOOK)[1]),25,58)
    for s,sg in(('R',1),('L',-1)):
        p,q,c=handpose(t,s);ci=int(round(c*(NC-1)));mesh[s]=ci;W,B=HINFO[s][ci];sh=e+rb([sg*.215,-.10-.04*dn,-.33+.06*h]);pl=rb([sg*.9,-.45,-.6])
        R0=q.to_matrix().to_4x4();iv=R0.inverted();el=ik(sh,p+rb([0,-.07,-.03]),.33,.33,pl);v=np.array(iv@Vector(el-p))
        ang=math.atan2(v[2],v[1]);b0=math.atan2(B[2],B[1]);ro=(ang-b0+math.pi)%(2*math.pi)-math.pi;lim=(-.35,.25) if c<.3 else (-1.5,1.5);ro=max(lim[0],min(lim[1],ro));yw=max(-.7,min(.7,math.atan2(v[0],max(.05,math.hypot(v[1],v[2])))))*.8
        M=Tr(p)@R0@Rot(ro,4,'X')@Rot(yw,4,Vector((0,math.sin(1.15),-math.cos(1.15))));P['hand'+s]=M
        w=np.array(M@Vector(np.array(W)*.25+np.array(B)*.75));el=ik(sh,w,.33,.31,pl);D['arm'+s]=LB['arm'+s].at(w,el,sh,t,G,WD,(sg*.3,.9,.1));d=(el-w)/np.linalg.norm(el-w);D['tail'+s]=LB['tail'+s].at(w+d*.055+WD*.045,t,G,WD)
    bk=.24*win(t,18.45,18.85,20.2,20.9);hip=e+rb([0,-.08-.06*h-bk,-.84+.03*h]);M=plat(t)
    for s,sg in(('R',1),('L',-1)):
        x=float(track(t,[(a,b[:1]) for a,b in EYE])[0]) if t<SNAP else .70;ft=np.array(M@Vector(np.array([x,-.05,.017])+rb([sg*.115,0,0])));k=math.exp(-max(0,t-20.4)*.35)
        dg=hip+rb([sg*(.14+.04*k)-.05*math.sin(t*2.1),.34+.05*math.sin(t*1.7+sg)+.30*k*math.sin(t*5.2+sg*1.57),-.95+.22*k*abs(math.sin((t*5.2+sg*1.57)/2+.8))]);u=S(t,19.5,20.0);ft=ft*(1-u)+dg*u
        P['boot'+s]=Tr(ft)@Rot(-by,4,'Z')@Rot(-.5*u,4,'X')@Rot(-sg*.12,4,'Z');an=np.array(P['boot'+s]@Vector((0,-.077,.19)));hp=hip+rb([sg*.09,0,0]);D['leg'+s]=LB['leg'+s].at(an,ik(hp,an,.45,.42,rb([sg*.25,1,.1])),hp,t,G,WD,rb([sg,.2,.1]),amp=.0075)
    D['torso']=LB['torso'].at(hip+np.array([0,0,-.07]),e+rb([0,-.13-bk,-.52]),e+rb([0,-.17-bk,-.20]),t,G,WD,rb([1,0,0]),amp=.010)
    P['tete']=P['cam'];P['head']=P['cam']@Tr((0,.19,-.06))@Rot(-.10,4,'X');P['corde']=Tr(e+rb([0,-.30,-.30]))
    return P,mesh,D
FL=[(6.1,.9,.10),(6.4,.5,.2),(12.9,.6,.12),(16.5,1.,.1),(18.9,1.3,.12),(19.2,.7,.2),(24.1,.9,.12),(30.1,1.1,.12),(37.2,.7,.15),(42.9,.9,.12)]
flash=lambda t:sum(g*math.exp(-((t-c)/w)**2) for c,g,w in FL)
# ------------------------------------------------------------------ geometry
def platform():
    b=Bag();L=4.0
    b.box((0,-.01,-.02),(L,.70,.03),3)
    for k in range(-26,27): b.box((k*.075,-.01,-.002),(.012,.66,.007),2)
    for y in(-.37,.36):
        b.box((0,y,.045),(L,.012,.15),1);b.tube((-L/2,y,1.05 if y<0 else .78),(L/2,y,1.05 if y<0 else .78),.020,0,18,.2);b.tube((-L/2,y,.45),(L/2,y,.45),.016,0,14,.4);b.box((0,y,-.07),(L,.05,.07),2)
        for x in np.linspace(-L/2,L/2,5): b.box((x,y,.45),(.035,.035,1.02 if y<0 else .75),0)
    for s in(-1,1):
        x=s*2.1
        for y in(-.37,.36): b.box((x-.0*s,y,.62),(.05,.05,1.30),2);b.tube((x,y,1.25),(x,0,1.62),.022,2)
        b.box((x,0,1.25),(.05,.74,.05),2);b.box((x,0,.05),(.05,.74,.05),2)
        b.box((x,0,.82),(.24,.30,.42),0);b.box((x-s*.125,0,.86),(.012,.20,.20),5);b.box((x-s*.135,.03,.90),(.012,.05,.05),4);b.tube((x,0,1.03),(x,0,1.18),.055,1);b.tube((x,-.20,.80),(x,.20,.80),.09,1,24);b.box((x,0,1.64),(.09,.12,.10),3);b.tube((x,0,1.66),(x,0,1.74),.028,2)
    return b.get()
def outils():
    b=Bag();b.tube((0,0,0),(0,0,.27),.130,4,28,.05);b.tube((0,0,.255),(0,0,.285),.138,4,28);b.tube((0,0,.27),(0,0,.30),.118,6,28)
    for k in range(9): v,f=ball(.045+.01*(k%3),(.07*math.cos(k*2.3),.07*math.sin(k*2.3),.30),7);b.put(v,f,6)
    a=np.linspace(0,np.pi,14);p=np.stack([.135*np.cos(a),0*a,.27+.15*np.sin(a)],1)
    for q,r in zip(p,p[1:]): b.tube(q,r,.004,2,6)
    return b.get()
def raclette():
    """handle along -X (hand grips the origin), blade at x=-.245"""
    b=Bag();b.tube((.06,0,0),(-.09,0,0),.0165,5,16,.02);b.tube((-.09,0,0),(-.235,0,0),.008,2,12)
    return b
def cable(z0,z1,broken=0,seed=1):
    """steel rope from its own strands ; broken strands curl out around z=0"""
    b=Bag();r=np.random.default_rng(seed)
    b.tube((0,0,z0),(0,0,z1),.0055,3,8,.2)
    zz=np.arange(z0,z1,.012) if z1-z0<6 else np.arange(z0,z1,.06);tw=W2/.11 if z1-z0<6 else 0
    for k in range(8):
        cut=k<broken;ph=k*W2/8
        for side in((-1,1) if cut else (0,)):
            z=zz if side==0 else (zz[zz<-.02-.03*r.random()] if side<0 else zz[zz>.02+.03*r.random()][::-1])
            if len(z)<3: continue
            c=np.stack([.0098*np.cos(ph+tw*z),.0098*np.sin(ph+tw*z),z],1)
            if side:                                    # the free end : flares outwards in a loose curl
                n=26;u=np.linspace(0,1,n)[1:];o=np.array([math.cos(ph),math.sin(ph),0]);ln=r.uniform(.09,.24);cu=r.uniform(1.,3.5);R=ln/cu
                q=c[-1]+o*(R*(1-np.cos(cu*u)))[:,None]+np.array([0,0,-side])*(R*np.sin(cu*u))[:,None]+np.cross(o,[0,0,1])*(.03*np.sin(u*7+k)*u)[:,None];c=np.concatenate([c,q])
            V,_=geo.sweep(c,np.full((len(c),6),.0040),(1,0,.2));b.put(V.reshape(-1,3),geo.grid_faces(len(c),6),2)
    return b.get()
def facade():
    fr=Bag();gl=[];r=np.random.default_rng(3);X=np.arange(-16.5,16.6,1.5);z0=-GZ;z1=43.2+FLH
    for x in X: fr.box((x+.75,GY+.035,(z0+z1)/2),(.055,.13,z1-z0),3);fr.box((x+.75,GY-.036,(z0+z1)/2),(.03,.016,z1-z0),1)
    fl=range(-80,13)
    for k in fl:
        z=k*FLH-.35;fr.box((0,GY+.035,z),(33,.12,.06),3);fr.box((0,GY+.035,z+.62),(33,.12,.05),3);fr.box((0,GY+.10,z+.31),(33,.02,.60),5)
    V=[];F=[]
    for k in fl:
        for x in X[:-1]:
            for za,zb in((k*FLH-.35,k*FLH+.27),(k*FLH+.27,(k+1)*FLH-.35)):
                a,c=r.normal(0,.0016,2);n=len(V);cx,cz=x+1.5,(za+zb)/2
                for xx,zz in((x+.75,za),(x+2.25,za),(x+2.25,zb),(x+.75,zb)): V.append((xx,GY+(xx-cx)*a+(zz-cz)*c,zz))
                F.append((n,n+1,n+2,n+3))
    return fr.get(),(np.array(V),np.array(F))
def office():
    b=Bag();lamps=[];scr=[];r=np.random.default_rng(9)
    for k in range(-4,5):
        z=k*FLH;b.box((0,6.2+GY,z-.20),(33,12,.30),1);b.box((0,6.2+GY,z-.42),(33,11.6,.03),6);b.box((0,12.2+GY,z+1.6),(33,.1,3.6),6)
        for x in np.arange(-15,16,3.):
            for y in(2.2,5.2,8.2): 
                if r.random()<(.30 if k else .34): lamps.append((x,y+GY,z+FLH-.445))
        for x in np.arange(-13.5,14,6.): b.box((x+.75,7+GY,z+1.6),(.5,.5,3.5),6)
        if abs(k)>1: continue
        for x in np.arange(-14,15,2.4):
            for y in(1.9,4.4,7.2):
                xx=x+r.uniform(-.1,.1);b.box((xx,y+GY,z+.70),(1.6,.75,.04),6);[b.box((xx+q,y+GY,z+.32),(.04,.7,.72),1) for q in(-.75,.75)]
                b.box((xx,y+GY+.2,z+1.02),(.50,.025,.28),1);b.box((xx,y+GY+.2,z+.78),(.05,.05,.16),5)
                cx=xx+r.uniform(-.3,.3);cy=y+GY-.62;b.box((cx,cy,z+.46),(.44,.44,.06),1);b.box((cx,cy-.24,z+.72),(.42,.05,.42),1);b.tube((cx,cy,z),(cx,cy,z+.44),.03,2)
                if r.random()<.10 : scr.append((xx,y+GY+.182,z+1.02))
    return b.get(),lamps,scr
def city():
    r=np.random.default_rng(12);bl=Bag();cars=([],[]);lp=[];red=[];P=78.;W=22.
    for i in range(-15,16):
        for j in range(-26,12):
            cx=i*P;cy=-19-P/2+j*P
            if -1<=i<=1 and 0<=j+0<=1: 
                if i==0: continue
            d=math.hypot(cx,cy);n=r.choice([1,2,4]);s=P-W
            for q in range(n):
                ox,oy,w,dd=((0,0,s,s) if n==1 else ((q-.5)*s/2,0,s/2-3,s) if n==2 else ((q%2-.5)*s/2,(q//2-.5)*s/2,s/2-3,s/2-3))
                h=r.uniform(18,70)+(r.random()<.42)*r.uniform(40,170)
                if d<130: h=min(h,95)
                w*=r.uniform(.75,1);dd*=r.uniform(.75,1);bl.box((cx+ox,cy+oy,-GZ+h/2),(w,dd,h),r.random());bl.box((cx+ox+w*.1,cy+oy,-GZ+h+2),(w*.4,dd*.4,4),r.random())
                if h>120: bl.box((cx+ox,cy+oy,-GZ+h+9),(w*.62,dd*.62,18),r.random());red.append((cx+ox,cy+oy,-GZ+h+19))
    for i in range(-15,16):
        for ax in(0,1):
            o=(i*P+P/2) if ax==0 else (-19-P+i*P+0)
            for k in range(150 if abs(i)<5 else 60):
                u=r.uniform(-900,900);la=r.choice([-6.5,-3,3,6.5]);x,y=(o+la,u) if ax==0 else (u,o+la);sd=np.sign(la)*(1 if ax==0 else -1)
                for g in(-.8,.8):
                    q=np.array([x+(g if ax==0 else 2.1*sd),y+(g if ax else 2.1*sd),-GZ+.9]);cars[0].append(q);q2=np.array([x+(g if ax==0 else -2.1*sd),y+(g if ax else -2.1*sd),-GZ+.9]);cars[1].append(q2)
            for u in np.arange(-900,900,26): 
                for la in(-10,10): lp.append((o+la,u,-GZ+8) if ax==0 else (u,o+la,-GZ+8))
    return bl.get(),cars,lp,red
# ------------------------------------------------------------------ materials
def m_glass(t,b):
    ge=t.new('ShaderNodeNewGeometry');xyz=t.new('ShaderNodeSeparateXYZ');t.l.new(ge.outputs['Position'],xyz.inputs[0]);X,Z=xyz.outputs[0],xyz.outputs[2]
    def vor(sc,sq): 
        v=t.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=sc;m=t.new('ShaderNodeMapping');m.inputs[3].default_value=(1,1,sq);t.l.new(ge.outputs['Position'],m.inputs[0]);t.l.new(m.outputs[0],v.inputs['Vector']);return v
    v1=vor(42,.8);v2=vor(16,.55);sp=t.new('ShaderNodeSeparateColor');t.l.new(v2.outputs['Color'],sp.inputs[0]);dr=t.m('ADD',t.m('MULTIPLY',t.step(v1.outputs[0],.34,.10),.35),t.m('MULTIPLY',t.step(v2.outputs[0],.30,.12),t.step(sp.outputs[0],.55,.6)))
    # soap : a patch in front of the worker, with the clean lane left by the squeegee
    n=t.noise(9,6,.65);n2=t.noise(38,5,.7);swl=t.noise(3.2,6,.55,scale=(1.,1.,2.6));bub=vor(150,1.);box=lambda v,a,b_,s:t.m('MULTIPLY',t.step(v,a-s,a+s),t.m('SUBTRACT',1.,t.step(v,b_-s,b_+s)))
    nx=t.m('ADD',X,t.m('MULTIPLY',t.m('SUBTRACT',n,.5),.22));nz=t.m('ADD',Z,t.m('MULTIPLY',t.m('SUBTRACT',n,.5),.30));soap=t.m('MULTIPLY',box(nx,-.62,.66,.03),box(nz,.85,2.45,.06));lane=t.m('MULTIPLY',box(X,-.36,.44,.004),box(Z,.98,1.93,.012));soap=t.m('MULTIPLY',soap,t.m('SUBTRACT',1.,lane))
    runs=t.m('MULTIPLY',box(nx,-.60,.64,.03),t.m('MULTIPLY',box(Z,.2,1.1,.12),t.step(t.noise(20,4,.6,scale=(1,1,.06)),.56,.62)));foam=t.m('MULTIPLY',t.m('MAXIMUM',soap,t.m('MULTIPLY',runs,.6)),t.m('ADD',.50,t.m('MULTIPLY',t.step(t.m('ADD',t.m('MULTIPLY',swl,.75),t.m('MULTIPLY',n2,.35)),.40,.66),.48)))
    gs=t.new('ShaderNodeBsdfGlossy');gs.inputs['Roughness'].default_value=.012;gs.inputs[0].default_value=C(.74,.86,.95);t.l.new(t.bump(dr,.55,.0022),gs.inputs['Normal'])
    tr=t.new('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=C(.80,.88,.88);fr=t.new('ShaderNodeFresnel');fr.inputs[0].default_value=1.75;x=t.new('ShaderNodeMixShader');t.l.new(t.m('MINIMUM',t.m('ADD',t.m('MULTIPLY',fr.outputs[0],1.3),.14),1.),x.inputs[0]);t.l.new(tr.outputs[0],x.inputs[1]);t.l.new(gs.outputs[0],x.inputs[2])
    df=t.new('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=C(.74,.86,.95);t.l.new(t.bump(t.m('ADD',t.m('MULTIPLY',t.step(bub.outputs[0],.55,.05),.8),t.m('MULTIPLY',swl,1.4)),.9,.006),df.inputs['Normal']);y=t.new('ShaderNodeMixShader');t.l.new(t.m('MINIMUM',foam,1.),y.inputs[0]);t.l.new(x.outputs[0],y.inputs[1]);t.l.new(df.outputs[0],y.inputs[2]);return y.outputs[0]
def m_city(t,b):
    ge=t.new('ShaderNodeNewGeometry');xyz=t.new('ShaderNodeSeparateXYZ');t.l.new(ge.outputs['Position'],xyz.inputs[0]);nn=t.new('ShaderNodeSeparateXYZ');t.l.new(ge.outputs['Normal'],nn.inputs[0]);p=t.attr('a0')
    u=t.m('ADD',xyz.outputs[0],xyz.outputs[1]);cu=t.m('DIVIDE',u,3.1);cz=t.m('DIVIDE',xyz.outputs[2],3.7);wn=t.new('ShaderNodeTexWhiteNoise',noise_dimensions='3D');cb=t.new('ShaderNodeCombineXYZ');t.l.new(t.m('FLOOR',cu),cb.inputs[0]);t.l.new(t.m('FLOOR',cz),cb.inputs[1]);t.l.new(t.m('MULTIPLY',p,77.),cb.inputs[2]);t.l.new(cb.outputs[0],wn.inputs['Vector'])
    fx=t.m('FRACT',cu);fz=t.m('FRACT',cz);w=t.m('MULTIPLY',t.m('MULTIPLY',t.m('GREATER_THAN',fx,.18),t.m('LESS_THAN',fx,.82)),t.m('MULTIPLY',t.m('GREATER_THAN',fz,.25),t.m('LESS_THAN',fz,.78)))
    lit=t.m('MULTIPLY',w,t.m('GREATER_THAN',wn.outputs['Value'],t.m('ADD',.76,t.m('MULTIPLY',p,.20))));side=t.m('LESS_THAN',nn.outputs[2],.5)
    t.l.new(t.mix(p,C(.035,.040,.05),C(.10,.10,.105)),b.inputs['Base Color']);b.inputs['Roughness'].default_value=.45;t.l.new(t.mix(wn.outputs['Value'],C(1.,.62,.28),C(.85,.88,1.)) if 0 else t.mix(t.m('FRACT',t.m('MULTIPLY',wn.outputs['Value'],37.)),C(1.,.56,.22),C(.95,.86,.70)),b.inputs['Emission Color']);t.set(b,'Emission Strength',t.m('MULTIPLY',t.m('MULTIPLY',lit,side),1.5))
def m_ground(t,b):
    n=t.noise(.02,5,.6);b.inputs['Base Color'].default_value=C(.02,.021,.024);b.inputs['Roughness'].default_value=.22;t.l.new(t.mix(n,C(1.,.42,.12),C(1.,.60,.28)),b.inputs['Emission Color']);t.set(b,'Emission Strength',t.m('MULTIPLY',t.step(n,.25,.75),.10))
def build(sky):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;np.random.seed(1);O={};DF={}
    ms=mat('acier',m_steel);PLT=[ob('nacelle',mk('nacelle',*platform(),ms))]
    try: PLT[0].data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    BK=ob('seau',mk('seau',*outils(),ms));rb=raclette();q=Bag();RAC=ob('raclette',mk('raclette',*rb.get(),ms))
    b=Bag();b.box((-.236,0,0),(.030,.026,.40),0);b.box((-.256,0,0),(.020,.006,.41),5);O_l=ob('lame',mk('lame',*b.get(),ms,False))
    CB=[ob('cableL',mk('cableL',*cable(-.35,45),ms)),]+[ob('cab%d'%n,mk('cab%d'%n,*cable(-.42,3.,n,4+n),ms)) for n in(0,2,5,7)];CU=ob('cableR',mk('cableR',*cable(2.95,45),ms))
    (fr,gl)=facade();ob('cadres',mk('cadres',*fr,ms,False));GL=ob('vitres',mk('vitres',*gl,None,mat('vitre',m_glass),False));GL.visible_shadow=False
    of,la,scr=office();ob('bureau',mk('bureau',*of,ms,False))
    def quads(n,L,d,m,ax=(0,1)):
        b=Bag();[b.box(p,d,0) for p in L];o=ob(n,mk(n,*b.get(),m,False));return o
    quads('plafonniers',la,(1.2,.6,.02),mat('plaf',emis((.80,.92,1.),7.)));quads('ecrans',scr,(.46,.01,.25),mat('ecran',emis((.25,.55,1.),3.)));quads('sortie',[(3.,12.1+GY,2.4),(-9,12.1+GY,2.4)],(.5,.04,.2),mat('sortie',emis((.05,1.,.25),4.)))
    b=Bag()
    for za,zb in((-GZ,-4*FLH-.6),(5*FLH,60)): b.box((0,GY+.9,(za+zb)/2),(33,.05,zb-za),.5)
    b.box((0,GY+30,-GZ/2+25),(36,34,GZ+50),.9);cm=mat('ville',m_city);ob('fond',mk('fond',*b.get(),cm,False))
    bl,cars,lp,red=city();ob('ville',mk('ville',*bl,cm,False));g=6000.;ob('sol',mk('sol',[[-g,-g,-GZ],[g,-g,-GZ],[g,g,-GZ],[-g,g,-GZ]],np.array([[0,1,2,3]]),None,mat('sol',m_ground),False))
    quads('phares',cars[0],(1.1,1.1,.7),mat('phare',emis((1.,.88,.66),34.)));quads('feux',cars[1],(1.0,1.0,.7),mat('feu',emis((1.,.05,.02),18.)));quads('lampad',lp,(1.0,1.0,.5),mat('lampad',emis((1.,.50,.16),30.)));quads('balise',red,(1.3,1.3,1.3),mat('balise',emis((1.,.03,.015),26.)))
    for n in('phare','feu','lampad','balise','ville','sol','ecran','sortie'):
        try: bpy.data.materials[n].cycles.emission_sampling='NONE'
        except Exception as x: print(x)
    mg=mat('gant',m_glove);HM={}
    for s,sg in(('R',1),('L',-1)):
        HINFO[s]=[];HM[s]=[]
        for i in range(NC): v,f,a,wb=geo.hand(i/(NC-1),sg);HM[s].append(mk('h%s%d'%(s,i),v,f,a,mg));HINFO[s].append(wb)
        O['hand'+s]=ob('hand'+s,HM[s][0]);O['boot'+s]=ob('boot'+s,mk('boot'+s,*geo.boot2(),mg))
    # head seen only in the reflections : balaclava, goggles, helmet
    hd=Bag();v,f=ball(1.,(0,0,0),18);hd.put(v*np.array([.082,.105,.098])+np.array([0,-.02,.075]),f,5);h=v.copy();h[:,1]=np.maximum(h[:,1],-.12);hd.put(h*np.array([.112,.118,.132])+np.array([0,.055,.090]),f,6);hd.tube((0,.062,.085),(0,.050,.085),.150,6,30);hd.put(v*np.array([.080,.040,.034])+np.array([0,.012,-.022]),f,3)
    O['tete']=ob('tete',mk('tete',*hd.get(),ms));O['tete'].visible_camera=False;O['tete'].visible_shadow=False
    co_=((.42,.030,.010),(.70,.075,.020));m1=mat('manche',m_cloth(*co_,[(.085,.145),(.30,.36)]),rest=1);m2=mat('veste',m_cloth(*co_,[(.02,.055),(.36,.41)]),rest=1);m3=mat('pant',m_cloth((.012,.018,.035),(.04,.055,.09),[(.10,.15),(.33,.38)]),rest=1);m4=mat('patte',m_cloth((.02,.02,.02),(.05,.05,.05),[]),rest=1)
    ar=[(0,.047),(.45,.068),(.55,.074),(1,.088)];lg=[(0,.068),(.12,.078),(.5,.086),(1,.110)]
    LB.update(armR=geo.Limb(.66,ar,1.3),armL=geo.Limb(.66,ar,5.1),legR=geo.Limb(.90,lg,21.3),legL=geo.Limb(.90,lg,25.1),torso=geo.Limb(.80,[(0,.150),(.10,.146),(.2,.138),(.6,.152),(1,.11)],3.3,120,.008,1.3),tailR=geo.Ribbon(.105,.017,1.),tailL=geo.Ribbon(.115,.017,2.6))
    for n in('armR','armL'): q=LB[n];q.R=q.R*np.sqrt(np.clip(1-np.clip((q.Z-(q.L-.10))/.10,0,1)**2,.0004,1))
    MM=dict(arm=m1,torso=m2,leg=m3,tail=m4)
    for n,l in LB.items():
        me=mk(n,l.rest,l.f,l.a,next(v for k,v in MM.items() if n.startswith(k)));me.attributes.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',l.rest.astype(np.float32).ravel());o=ob(n,me);o.shape_key_add(name='B');DF[n]=(o,me,o.shape_key_add(name='P'),o.shape_key_add(name='N'))
    def m_rope(t,b): t.l.new(t.mix(t.step(t.m('FRACT',t.m('MULTIPLY',t.attr('a0'),6.)),.45,.55),C(.75,.10,.02),C(.75,.72,.62)),b.inputs['Base Color']);b.inputs['Roughness'].default_value=.6;wet(b,.3)
    z=np.arange(0,45,.012);z=z[(z<5)|(np.arange(len(z))%20==0)];p=np.stack([0*z,0*z,z],1);V,_=geo.sweep(p,np.full((len(z),10),.0125)*(1+.10*np.sin(np.arange(len(z))[:,None]*2.4+np.arange(10)/10*6.283*2)),(1,0,0));O['corde']=ob('corde',mk('corde',V.reshape(-1,3),geo.grid_faces(len(z),10),np.stack([np.repeat(z,10)]*2,1),mat('corde',m_rope)))
    def sm(t,b): b.inputs['Base Color'].default_value=C(.8,.88,1.);b.inputs['Emission Color'].default_value=C(.45,.55,.75);b.inputs['Emission Strength'].default_value=.30;b.inputs['Roughness'].default_value=.2
    mr=mat('pluie',sm,False);rm=[];RN=[]
    for q,(dn,k_) in enumerate(((110,1.0),(60,1.5))): v_,f_,_=geo.flakes(3.2,dn);cn=v_.reshape(-1,6,3).mean(1,keepdims=True);rm.append(mk('pluie%d'%q,((v_.reshape(-1,6,3)-cn)*k_+cn).reshape(-1,3),f_,None,mr))
    for i in(-1,0,1):
        for j in(-2,-1,0):
            for k in(-1,0,1): RN+=[(ob('p',rm[q]),np.array([i,j,k]),q) for q in(0,1)]
    cd=bpy.data.cameras.new('cam');cd.sensor_fit='VERTICAL';cd.sensor_height=24;cd.lens=12/math.tan(math.radians(94)/2);cd.clip_start=.02;cd.clip_end=9000;co=ob('cam',cd);sc.camera=co;O['cam']=co
    def light(kind,e,c,loc,aim,size=.5,**k):
        l=bpy.data.lights.new(kind,kind);l.energy=e;l.color=c
        for a_,b_ in k.items(): setattr(l,a_,b_)
        if kind in('POINT','SPOT'): l.shadow_soft_size=size
        o=ob(kind,l);o.visible_glossy=False;o.matrix_world=Tr(loc)@(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_matrix().to_4x4();return l
    light('SUN',.30,(1.,.55,.28),(6,-10,3.2),(0,0,0),angle=.25);light('SUN',.35,(.55,.70,1.),(-3,-5,9),(0,0,0),angle=.8)
    light('AREA',2600,(1.,.55,.25),(0,-26,-34),(0,0,0),size=30.);light('AREA',60,(.80,.92,1.),(.5,3.4,2.9),(0,-.3,0.),size=2.2);[light('AREA',420,(.80,.92,1.),(x,5.5,-.9),(x,5.5,-5),size=5.) for x in(-5,4)];light('AREA',110,(.80,.92,1.),(0,6.5,2.7),(0,6.5,-5),size=5.)
    hl=bpy.data.lights.new('head','SPOT');hl.energy=9.;hl.color=(1.,.95,.86);hl.spot_size=math.radians(95);hl.spot_blend=.9;hl.shadow_soft_size=.02;O['head']=ob('head',hl)
    fls=[light('SUN',0,(.78,.85,1.),(5,-7,5),(0,0,0),angle=.3)]
    a=np.load(sky)[::-1];a=np.roll(a,a.shape[1]//2,1);h,w=a.shape[:2];ims=[]
    el=np.linspace(-90,90,h)[:,None];az=np.linspace(-180,180,w)[None];gl_=np.exp(-((el-2)/7.)**2)*(.45+.55*np.cos(np.radians(az+60))**2);base=a[...,:3]*1.6+np.array([.020,.030,.048])*np.exp(-np.clip(el,0,90)/40)[...,None]+gl_[...,None]*np.array([.62,.25,.085]);base[el[:,0]<-4]*=.12
    for n,ch in(('base',base),('fl',np.repeat(a[...,3:6].sum(-1,keepdims=True),3,-1))):
        im=bpy.data.images.new(n,w,h,float_buffer=True,is_data=True);px=np.ones((h,w,4),np.float32);px[...,:3]=ch;im.pixels.foreach_set(px.ravel());ims.append(im)
    wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;t=NT(wd.node_tree);t.n.clear();bg=t.new('ShaderNodeBackground');ou=t.new('ShaderNodeOutputWorld');t.l.new(bg.outputs[0],ou.inputs[0])
    e1=t.new('ShaderNodeTexEnvironment',image=ims[0]);e2=t.new('ShaderNodeTexEnvironment',image=ims[1]);vm=t.new('ShaderNodeVectorMath',operation='SCALE');t.l.new(e2.outputs[0],vm.inputs[0]);va=t.new('ShaderNodeVectorMath',operation='ADD');t.l.new(e1.outputs[0],va.inputs[0]);t.l.new(vm.outputs[0],va.inputs[1]);t.l.new(va.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.75
    sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.max_bounces=4;c.diffuse_bounces=1;c.glossy_bounces=2;c.transparent_max_bounces=24;c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_light_tree=True
    c.caustics_reflective=False;c.caustics_refractive=False;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.sample_clamp_indirect=2;c.sample_clamp_direct=10
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.5;sc.render.use_persistent_data=True;sc.render.fps=FPS;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.75;sc.render.image_settings.file_format='PNG'
    def setkeys(o,Ms):
        o.animation_data_clear()
        for fr,M in Ms:
            l,q_,s_=M.decompose()
            if fr>Ms[0][0] and q_.dot(o.rotation_quaternion)<0:q_=-q_
            o.location=l;o.rotation_quaternion=q_;o.scale=s_
            for p in('location','rotation_quaternion','scale'): o.keyframe_insert(p,frame=fr)
    def sq(t,P):                       # squeegee : in the hand, later left on its hook, lost in the fall
        if t<4.4: p,q,c=handpose(t,'R');return Tr(p)@q.to_matrix().to_4x4()
        if t<SNAP+.1: return plat(t)@Tr((-.75,.34,.70))@Rot(math.pi/2,4,'Y')
        x=t-SNAP-.1;return Tr((-.75+.6*x,.1-.5*x,.7-4.9*x*x))@Rot(5*x,4,'X')@Rot(math.pi/2,4,'Y')
    def seau(t):
        if t<SNAP+.12: return plat(t)@Tr((1.72,.14,.0))@Rot(.05*noise(t,33),4,'X')
        x=t-SNAP-.12;return Tr((1.72-.9*x,.14-1.0*x,-.1+.8*x-4.9*x*x))@Rot(3.2*x,4,'Y')@Rot(2.1*x,4,'X')
    def goto(f):
        fs=(f-1,f,f+1);P=[pose(x/FPS) for x in fs];t=wrap(f/FPS);e=eye(t)
        for n in O: setkeys(O[n],[(x,p[0][n]) for x,p in zip(fs,P)])
        for n,(o,me,ka,kb) in DF.items():
            a_,b_,c_=(np.asarray(p[2][n],np.float32).ravel() for p in P);k0=me.shape_keys.key_blocks[0];me.vertices.foreach_set('co',b_);k0.data.foreach_set('co',b_);ka.data.foreach_set('co',a_);kb.data.foreach_set('co',c_);me.shape_keys.animation_data_clear()
            for K,vals in((ka,(1,0,0)),(kb,(0,0,1))):
                for x,v in zip(fs,vals): K.value=v;K.keyframe_insert('value',frame=x)
            me.update()
        for s in'RL': O['hand'+s].data=HM[s][P[1][1][s]]
        tt=[wrap(x/FPS) for x in fs];setkeys(PLT[0],[(x,plat(q)) for x,q in zip(fs,tt)]);setkeys(BK,[(x,seau(q)) for x,q in zip(fs,tt)])
        for o in(RAC,O_l): setkeys(o,[(x,sq(q,P)) for x,q in zip(fs,tt)])
        CB[0].matrix_world=Tr((-2.1,0,1.74));n=sum(t>=x for x in BRK)
        for i,o in enumerate(CB[1:]): o.hide_render=i!=n or t>=SNAP
        z=1.95
        for o in CB[1:]: o.matrix_world=Tr((2.1,0,z+.0))@Rot(.6,4,'Z')
        CU.matrix_world=Tr((2.1,0,z))
        if t>=SNAP: CB[4].hide_render=t>SNAP+1.2;x=t-SNAP;setkeys(CB[4],[(y,Tr((2.1+.5*x,-.6*x,z+6*(q-SNAP)))@Rot(1.2*(q-SNAP),4,'Y')@Rot(3*(q-SNAP),4,'X')) for y,q in zip(fs,tt)]);CU.hide_render=True
        else: CU.hide_render=False
        for q,V in enumerate((WV,WV2)):
            L=3.2;b_=((V*tau(t)+q*1.37-e)%L)+e-L/2
            for o,ijk,qq in RN:
                if qq==q: setkeys(o,[(x,Tr(b_+ijk*L-L/2+V*(tau(t+(x-f)/FPS)-tau(t)))) for x in fs])
        fa=flash(t);d=1/620.;c=np.array([.060,.062,.078])+np.array([.10,.12,.16])*fa
        for v,cc in FOG.values(): v.default_value=-d;cc.default_value=(*c,1.)
        vm.inputs['Scale'].default_value=fa*.8;fls[0].energy=fa*1.4;sc.frame_set(f)
    return sc,goto
if __name__=='__main__':
    import argparse,time
    A=argparse.ArgumentParser();A.add_argument('--range',default='1:1152');A.add_argument('--out',required=True);A.add_argument('--w',type=int,default=int(os.environ.get('LARGEUR',720)))
    A.add_argument('--sky');A.add_argument('--list');a=A.parse_args();sp=int(os.environ.get('ECHANTILLONS',32));N=os.environ.get('CIEL','2048');H1=os.path.join(_H,'..','ep1_pylone');sk=a.sky or os.path.join(H1,'sky_%s.npy'%N)
    if not os.path.exists(sk):
        import subprocess;subprocess.check_call([sys.executable,os.path.join(H1,'sky.py'),N],cwd=H1)
    d,f_=map(int,a.range.split(':'));fr=[int(x) for x in a.list.split(',')] if a.list else range(d,f_+1);os.makedirs(a.out,exist_ok=True)
    sc,goto=build(sk);sc.render.resolution_x=a.w;sc.render.resolution_y=a.w*16//9;sc.cycles.samples=sp
    for f in fr:
        p=os.path.join(os.path.abspath(a.out),'f_%04d.png'%f)
        if os.path.exists(p):continue
        t0=time.time();E1.render(sc,goto,f,p);print('Saved FRAME',f,round(time.time()-t0,1),flush=True)
