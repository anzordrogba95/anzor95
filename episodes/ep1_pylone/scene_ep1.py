import sys,os,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
try: import numba,skimage
except ImportError:
    import subprocess;subprocess.check_call([sys.executable,'-m','pip','install','-q','numba','scikit-image','scipy','pillow'])
import bpy,numpy as np
from mathutils import Matrix,Vector,Euler
import geo
FPS=24;T=40.0
S=lambda t,a,b:(lambda x:x*x*x*(x*(x*6-15)+10))(min(max((t-a)/(b-a),0),1))
def track(t,keys):
    v=np.array(keys[0][1],float)*1.0
    for (ta,va),(tb,vb) in zip(keys,keys[1:]):
        if t>=ta: v=np.array(va,float)+(np.array(vb,float)-np.array(va,float))*S(t,ta,tb)
    return v
# ---- choreography, locked to the voice. rung k is at z=.3k ; everything has period T while climbing 3.6 m => perfect loop
W2=2*math.pi
RISE=3.6
MOV={'R':[(None,0),(3.3,4.0,2),(10.9,11.6,4),(15.2,15.9,6),(19.65,20.35,8),(30.55,31.25,8),(34.0,34.7,10),(38.0,38.7,12)],
     'L':[(None,-1),(1.55,2.25,1),(5.1,5.8,3),(13.3,14.0,5),(17.3,18.0,7),(32.2,32.9,9),(35.95,36.6,11)]}
SLIP=(20.92,21.30);T0S=21.05
CRK=(20.45,20.70,20.92);CATCH=21.48     # cracks, break, lanyard catches the fall
win=lambda t,a,b,c,d:S(t,a,b)*(1-S(t,c,d))
hang=lambda t:win(t,21.02,21.45,26.6,28.2)
pend=lambda t:0. if t<CATCH-.1 else math.exp(-.50*(t-CATCH))*math.sin(2.5*(t-CATCH+.1))*(1-S(t,25.5,27.8))
door=lambda t:0. if t<21.0 else 1.25*math.exp(-.42*(t-21.0))*math.sin(2.05*(t-21.0))*S(t,21.0,21.5)*(1-S(t,26.0,28.2))
def shake(t):
    a=sum(k*math.exp(-(t-t0)*d) for t0,k,d in((CRK[0],1.7,8),(CRK[1],2.8,7),(CRK[2],4.2,4),(CATCH,7.6,1.9),(22.25,3.2,2.4)) if t>=t0)
    return 0. if t>31 else (a+.85*S(t,21.5,21.8))*(1-S(t,27,30))
jolt=lambda t,s:sum(math.sin((t-20.45)*W2*f+s*2.3+f)*a for f,a in((4.3,.5),(6.7,.4),(9.1,.25)))
_e=lambda n:.3*n-.12
EYE=[(0,_e(0))]
for t0,n in((2.25,1),(4.0,2),(5.8,3),(11.6,4),(14.0,5),(15.9,6),(18.0,7),(20.35,7.35)): EYE+=[(t0-.05,EYE[-1][1]),(t0+.75 if n!=7.35 else 20.85,_e(n))]
EYE+=[(21.0,_e(7.33)),(21.48,_e(5.85)),(21.84,_e(6.32)),(22.24,_e(5.95)),(22.65,_e(6.16)),(24.6,_e(6.12)),(26.6,_e(6.5)),(30.2,_e(6.75)),(31.4,_e(7)),(32.0,_e(8))]
for t0,n in((32.9,9),(34.7,10),(36.6,11),(38.7,12)): EYE+=[(t0-.05,EYE[-1][1]),(t0+.75,_e(n))]
EYE+=[(40,_e(12))]
LOOK=[(0,(-15,-58,4)),(.8,(-14,-60,2)),(1.75,(-4,16,-2)),(2.8,(3,24,2)),(3.8,(4,20,-3)),(4.7,(0,26,1)),(5.8,(-3,18,2)),(6.7,(0,12,0)),(7.5,(25,8,-4)),(9.4,(29,11,-3)),(10.7,(21,14,-2)),(11.5,(5,20,-2)),(12.8,(0,16,1)),(13.9,(-4,22,2)),(15.7,(4,20,-2)),(16.6,(0,2,0)),(17.9,(-3,16,2)),(19.2,(0,13,0)),(20.25,(4,25,-3)),(20.95,(6,26,-4)),(21.12,(7,33,-9)),(21.48,(0,2,16)),(21.80,(-6,12,12)),(22.75,(-17,-55,7)),(24.3,(-13,-60,2)),(25.5,(-8,-52,0)),(26.2,(3,-36,-2)),(29.9,(5,-34,2)),(30.75,(2,-2,0)),(31.4,(4,18,-2)),(32.0,(0,13,1)),(32.9,(-20,12,-3)),(33.8,(-22,14,-4)),(34.8,(4,23,2)),(35.7,(0,16,0)),(36.8,(-3,24,2)),(37.5,(11,30,4)),(38.0,(10,30,3)),(38.7,(2,16,-1)),(39.55,(-14,-55,4)),(40,(-15,-58,4))]
def noise(t,s): return sum(math.sin(t*W2*f+s*7.1+f*9)*a for f,a in((.275,.5),(.625,.28),(1.325,.14),(2.4,.07)))
def buzz(t,s): return sum(math.sin(t*W2*f+s*5.3+f*3)*a for f,a in((3.7,.45),(5.3,.35),(7.6,.25),(9.9,.15)))
w1,w2_=W2*.3,W2*.85
gust=lambda t:1+.42*math.cos(w1*t+1)+.32*math.cos(w2_*t)
tau=lambda t:t+.42/w1*math.sin(w1*t+1)+.32/w2_*math.sin(w2_*t)
def eye(t):
    z=float(track(t,[(a,[b]) for a,b in EYE])[0]);G=gust(t)
    sway=.03*math.sin(z*W2/1.2+.6);sh=math.exp(-max(0,t-T0S)*1.6)*(t>T0S)
    dn=S(-float(track(t,LOOK)[1]),20,55)
    return np.array([sway-.09*pend(t)+.20*door(t)+.005*shake(t)*jolt(t,1)+.007*noise(t,1)-.07*sh*math.sin((t-T0S)*7)-.020*(G-1)+.0022*G*buzz(t,1),-.52-.085*max(door(t),0)+.004*shake(t)*jolt(t,7)+.008*noise(t,2)+.02*sh-.06*dn+.0016*G*buzz(t,2),z+.007*noise(t,3)+.0022*G*buzz(t,3)+.006*shake(t)*jolt(t,3)])
def cam(t):
    y,p,r=track(t,LOOK);sh=1+2.6*math.exp(-abs(t-T0S-.1)*2.0);G=gust(t);b=.40*G**1.4
    y+=1.0*noise(t,4)*sh+b*buzz(t,4)-1.3*(G-1);p+=.8*noise(t,5)*sh+b*buzz(t,5);r+=.9*noise(t,6)*sh+1.2*b*buzz(t,6)+1.9*(G-1)
    q=shake(t);y+=.85*q*jolt(t,4)+7*pend(t)+24*door(t);p+=.75*q*jolt(t,5);r+=1.15*q*jolt(t,6)+14*pend(t)+7*door(t)
    return Matrix.Translation(eye(t))@(Matrix.Rotation(math.radians(-y),4,'Z')@Matrix.Rotation(math.radians(90+p),4,'X')@Matrix.Rotation(math.radians(r),4,'Z'))
HX={'R':.085,'L':-.085}
def handpose(t,s):
    mv=MOV[s];pos=np.array([HX[s],0,.3*mv[0][1]]);curl=1.
    for a,b,k in mv[1:]:
        if t<a: break
        tgt=np.array([HX[s],0,.3*k]);u=S(t,a,b);arc=math.sin(math.pi*min(max((t-a)/(b-a),0),1))
        pos=pos+(tgt-pos)*u+np.array([.05*(1 if s=='R' else -1),-.12,.05])*arc
        curl=1-S(t,a-.05,a+.14)+S(t,b-.13,b+.03)
        if s=='R' and k==8 and a<25 and t>SLIP[0]:
            e=eye(t);u=S(t,*SLIP);w=S(t,22.2,23.0)*(1-S(t,30.0,30.5));q=S(t,25.4,26.3)*(1-S(t,30.0,30.5))
            fl=np.array([e[0]+.25+.03*noise(t,8),-.15+.03*noise(t,9),e[2]-.14-.10*w+.03*noise(t,7)])
            rc=1-S(t,21.45,22.2);fl=fl*(1-rc)+np.array([max(.10,e[0]+.21)+.02*jolt(t,2),-.20,e[2]+.30])*rc;fk=math.exp(-max(0,t-21.7)*.8)*S(t,21.4,21.7);fl=fl+np.array([.10*math.sin(t*8.2),.07*math.cos(t*7.1),.15*math.cos(t*8.2)])*fk     # still reaching for the rung while falling
            fl=fl*(1-q)+np.array([.21,-.10,e[2]-.30])*q      # holds the lanyard side rail
            pos=pos+(fl-pos)*u;curl=1-.75*S(t,SLIP[0],SLIP[0]+.15)+.35*S(t,22.4,23.0)+.35*q
    return pos,min(max(curl,0),1)
def ik(a,b,l1,l2,pole):
    a=np.array(a);b=np.array(b);d=b-a;D=np.linalg.norm(d);n=d/D
    if D>=l1+l2-.004: return a+n*D*l1/(l1+l2)
    x=(l1*l1-l2*l2+D*D)/(2*D);h=math.sqrt(max(l1*l1-x*x,0));p=np.array(pole,float);p-=n*(p@n);p/=np.linalg.norm(p);return a+n*x+p*h
NC=9
WINDV=np.array([-9.04,2.56,-1.59]);WIND2=np.array([-4.48,1.2,-1.19]);WD=WINDV/np.linalg.norm(WINDV)
HOOKS=[(0,1),(1,0)]
def hookz(t,i,e):
    """rung index of hook i : climbs two rungs at a time, only while the climber looks up"""
    if 20.6<t<32.1: e=max(e,_e(7.6))          # hooks stay clipped during the fall
    n=(e+.12)/.3;u=(n-1.6-i)/2;k=math.floor(u);return .3*(2*(k+S(u-k,.55,1.))+i)
LB={}
def pose(t):
    c=math.floor(t/T+1e-9);t-=c*T;P,m,D=_pose(t);dz=RISE*c
    if c:
        for k in P: P[k]=Matrix.Translation((0,0,dz))@P[k]
        for k in D: D[k]=D[k]+np.array([0,0,dz])
    return P,m,D
def _pose(t):
    P={};D={};e=eye(t);P['cam']=cam(t);mesh={};G=gust(t);dn=S(-float(track(t,LOOK)[1]),20,55)
    for s,sg in(('R',1),('L',-1)):
        p,c=handpose(t,s);hg=hang(t) if s=='L' else 0.;sh=np.array([e[0]*.7+sg*.25-.07*hg,-.66-.10*dn*(1-hg)+.10*hg+(min(0,e[1]+.52) if s=='R' else 0),e[2]-.40+.20*dn*(1-hg)+.25*hg]);ci=int(round(c*(NC-1)));mesh[s]=ci
        pl=(sg*(.9+.9*hg),-.15-.35*hg,-.75+.65*hg);W,B=HINFO[s][ci];el=ik(sh,p+np.array([0,-.09,-.10]),.33,.33,pl)
        v=el-p;ang=math.atan2(v[2],v[1]);b0=math.atan2(B[2],B[1]);ro=(ang-b0+math.pi)%(2*math.pi)-math.pi;ro=max(-.6,min(.9,ro))
        yw=max(-.5,min(.5,math.atan2(v[0],max(.05,math.hypot(v[1],v[2])))))*(.45+.4*(1-c))
        M=Matrix.Translation(p)@Matrix.Rotation(ro,4,'X')@Matrix.Rotation(yw,4,Vector((0,math.sin(1.15),-math.cos(1.15))))
        P['hand'+s]=M;w=np.array(M@Vector((np.array(W)*.25+np.array(B)*.75)));ax=np.array(M@Vector(np.array(B)*1.0))-w
        el=ik(sh,w,.33,.31,pl);D['arm'+s]=LB['arm'+s].at(w,el,sh,t,G,WD,(sg*.9,.3,.1))
        d=(el-w)/np.linalg.norm(el-w);D['tail'+s]=LB['tail'+s].at(w+d*.055+WD*.045,t,G,WD);D['tb'+s]=LB['tb'+s].at(w+d*.21+WD*.052,t+.37,G,WD)
    dr=door(t);kq=0. if t<21.02 else math.exp(-max(0,t-21.5)*.42)*win(t,21.02,21.3,26.0,28.0);hip=np.array([e[0]*.5+.20*dr+.05*kq*math.sin(t*4.9),-.53-.10*max(dr,0)+.05*kq*math.sin(t*4.1+1),e[2]-.86+.03*kq*math.sin(t*6.3)]);hf=win(t,21.02,21.35,26.4,28.0);fz=(max(e[2],_e(7.35)) if 20.9<t<31.9 else e[2])-1.62
    for s,sg,ph in(('R',1,0),('L',-1,.5)):
        u=fz/.6+ph;k=math.floor(u);fr=S(u-k,.55,1.);zf=round((k-ph)*2)*.3+.6*fr+.015;ft=np.array([sg*.095,-.04-.10*math.sin(math.pi*fr),zf])
        kc=.62+.38*math.exp(-max(0,t-21.5)*.5);dg=hip+np.array([sg*(.13+.10*kc)-.16*pend(t)+.13*dr+.10*kc*math.sin(t*5.3+sg),.10*kc+.46*kc*math.sin(t*6.6+sg*1.57),-1.02+.30*kc*abs(math.sin((t*6.6+sg*1.57)/2+.8))]);ft=ft*(1-hf)+dg*hf
        P['boot'+s]=Matrix.Translation(ft)@Matrix.Rotation(-.45*hf,4,'X')@Matrix.Rotation(-sg*.12,4,'Z')
        an=ft+np.array([sg*.008,-.077,.19]);h=hip+np.array([sg*.088,0,0]);kn=ik(h,an,.45,.42,(sg*.50,.85,.1))
        D['leg'+s]=LB['leg'+s].at(an,kn,h,t,G,WD,(sg,.2,.1),amp=.0075)
    D['torso']=LB['torso'].at(hip+np.array([0,.0,-.07]),(e[0]*.6,-.70,e[2]-.58),(e[0]*.7,-.98,e[2]-.28),t,G,WD,(1,0,0),amp=.012)
    for q,(i,_) in enumerate(HOOKS):
        z=hookz(t,i,e[2]);x=(-.045,.150)[q];P['hook%d'%q]=Matrix.Translation((x,0,z))@Matrix.Rotation(.10*noise(t,20+q),4,'X')
        a=P['hook%d'%q]@Vector((0,-.026,-.139));b=hip+np.array([(-.03,.03)[q],.145,.17]);D['rope%d'%q]=LB['rope%d'%q].at(a,b,t,G,WD,(.13-.05*q)*(1-.75*hf),q*2.)
    for k in range(3): D['tape%d'%k]=LB['tape%d'%k].at((-.235,-.02,1.02+3.6*(k-1)),t+.13,G,WD)
    return P,mesh,D
_F=dict(a=[(1.95,.9,.09),(2.2,.5,.2),(9.2,.5,.12),(12.1,.7,.1),(12.35,.4,.2),(18.2,.8,.09),(18.4,.4,.2),(30.7,.6,.1),(33.42,1.5,.07),(33.62,.7,.06),(33.86,1.3,.09),(34.1,.5,.3)],
 b=[(5.4,.8,.09),(5.65,.5,.2),(8.0,.7,.1),(8.3,.4,.25),(15.9,.6,.12),(28.1,.5,.15),(36.0,.6,.1),(37.52,2.0,.08),(37.72,1.3,.06),(37.95,1.6,.10),(38.2,.7,.3)],
 c=[(.38,1.0,.09),(.62,.7,.18),(22.9,1.1,.09),(23.15,.7,.08),(23.5,.5,.25),(27.2,.5,.2)])
def flash(t): return [sum(g*math.exp(-((t-c)/w)**2) for c,g,w in _F[k]) for k in'abc']
HINFO={}
def mk(name,v,f,a=None,mat=None,smooth=True):
    m=bpy.data.meshes.new(name);f=np.asarray(f)
    m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v,np.float32).ravel())
    if f.shape[1]==4:
        tri=f[:,2]==f[:,3];tot=np.where(tri,3,4);loops=f[~(np.stack([np.zeros_like(tri)]*3+[tri],1))]
    else: tot=np.full(len(f),3);loops=f.ravel()
    m.loops.add(len(loops));m.loops.foreach_set('vertex_index',loops.astype(np.int32))
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',(np.cumsum(tot)-tot).astype(np.int32))
    m.update(calc_edges=True)
    m.polygons.foreach_set('use_smooth',np.full(len(f),smooth))
    if a is not None:
        for k,n in enumerate(('a0','a1')):
            q=m.attributes.new(n,'FLOAT','POINT');q.data.foreach_set('value',a[:,k].astype(np.float32))
    if mat: m.materials.append(mat)
    return m
def ob(name,me,M=None):
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.rotation_mode='QUATERNION'
    if M is not None:o.matrix_world=M
    return o
class NT:
    """tiny node-expression helper"""
    def __init__(s,nt): s.t=nt;s.n=nt.nodes;s.l=nt.links
    def new(s,ty,**k):
        n=s.n.new(ty)
        for a,b in k.items(): setattr(n,a,b)
        return n
    def set(s,n,i,v):
        if hasattr(v,'is_output') : s.l.new(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    def m(s,op,a,b=0.,c=0.):
        n=s.new('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b,c)): s.set(n,i,v)
        return n.outputs[0]
    def step(s,x,a,b):
        n=s.new('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');s.set(n,0,x);n.inputs[1].default_value=a;n.inputs[2].default_value=b;return n.outputs[0]
    def mix(s,f,a,b):
        n=s.new('ShaderNodeMix',data_type='RGBA');s.set(n,0,f);s.set(n,6,a);s.set(n,7,b);return n.outputs[2]
    def attr(s,name): return s.new('ShaderNodeAttribute',attribute_name=name).outputs['Fac']
    def noise(s,sc,det=4,rough=.55,vec=None,scale=None):
        co=s.new('ShaderNodeAttribute',attribute_name='rest').outputs['Vector'] if getattr(s,'rest',0) else s.new('ShaderNodeTexCoord').outputs['Object']
        if scale: 
            mp=s.new('ShaderNodeMapping');s.l.new(co,mp.inputs[0]);mp.inputs[3].default_value=scale;co=mp.outputs[0]
        n=s.new('ShaderNodeTexNoise');s.l.new(co,n.inputs['Vector']);n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;return n.outputs[0]
    def bump(s,h,st,d):
        n=s.new('ShaderNodeBump');n.inputs['Strength'].default_value=st;n.inputs['Distance'].default_value=d;s.l.new(h,n.inputs['Height']);return n.outputs[0]
C=lambda *a:(*a,1.)
def mat(name,build,fog=True,rest=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=NT(m.node_tree);t.rest=rest;t.n.clear();out=t.new('ShaderNodeOutputMaterial')
    b=t.new('ShaderNodeBsdfPrincipled');sh=build(t,b) or b.outputs[0]
    if fog:
        lp=t.new('ShaderNodeLightPath');d=lp.outputs['Ray Length'];f=t.m('SUBTRACT',1.,t.m('EXPONENT',t.m('MULTIPLY',d,-1/17.)))
        f=t.m('MULTIPLY',f,lp.outputs['Is Camera Ray']);e=t.new('ShaderNodeEmission');e.inputs[0].default_value=C(.030,.042,.075)
        x=t.new('ShaderNodeMixShader');t.l.new(f,x.inputs[0]);t.l.new(sh,x.inputs[1]);t.l.new(e.outputs[0],x.inputs[2]);sh=x.outputs[0]
    t.l.new(sh,out.inputs[0]);return m
def m_tower(t,b):
    ice=t.attr('a0');p=t.attr('a1');n=t.noise(55,5,.65);n2=t.noise(9,4)
    red=t.mix(n2,C(.30,.008,.006),C(.50,.022,.012));wht=t.mix(n2,C(.42,.43,.44),C(.62,.62,.62));gal=t.mix(n,C(.16,.17,.18),C(.36,.37,.38))
    col=t.mix(t.step(p,.4,.6),wht,red);col=t.mix(t.step(p,1.4,1.6),col,gal);col=t.mix(t.step(p,2.4,2.6),col,C(.012,.012,.014))
    k=t.step(t.m('ADD',ice,t.m('MULTIPLY',t.m('SUBTRACT',n,.5),1.5)),.40,.52)
    col=t.mix(k,col,t.mix(n,C(.40,.49,.61),C(.72,.79,.87)))
    t.l.new(col,b.inputs['Base Color']);t.set(b,'Roughness',t.m('ADD',t.m('MULTIPLY',k,.42),.38))
    t.l.new(t.bump(t.m('ADD',t.m('ADD',t.m('MULTIPLY',t.noise(210,6,.78),1.7),t.m('MULTIPLY',t.noise(60,5,.7),1.1)),t.m('MULTIPLY',k,.8)),.85,.005),b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value=.05;b.inputs['Coat Roughness'].default_value=.2
    b.inputs['Subsurface Weight'].default_value=0
def snowmask(t,lo,hi,sc=16):
    g=t.new('ShaderNodeNewGeometry');z=t.new('ShaderNodeSeparateXYZ');t.l.new(g.outputs['Normal'],z.inputs[0])
    return t.step(t.m('ADD',t.noise(sc,6,.68),t.m('MULTIPLY',z.outputs[2],.07)),lo,hi)
def m_glove(t,b):
    tan=t.attr('a0');st=t.attr('a1');n=t.noise(70,5,.6)
    col=t.mix(n,C(.010,.010,.011),C(.045,.042,.040));col=t.mix(t.m('MULTIPLY',tan,.95),col,t.mix(n,C(.26,.105,.022),C(.50,.23,.06)));col=t.mix(t.m('MULTIPLY',st,.8),col,C(.012,.012,.013))
    k=t.m('MULTIPLY',snowmask(t,.55,.68,26),.85);col=t.mix(k,col,C(.66,.71,.77));t.l.new(col,b.inputs['Base Color'])
    t.set(b,'Roughness',t.m('ADD',t.m('MULTIPLY',k,.3),.48))
    v=t.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=420;co=t.new('ShaderNodeTexCoord');t.l.new(co.outputs['Object'],v.inputs['Vector'])
    h=t.m('ADD',t.m('ADD',t.m('MULTIPLY',v.outputs[0],.25),t.m('MULTIPLY',t.noise(60,4,.6),1.2)),t.m('MULTIPLY',k,1.))
    t.l.new(t.bump(h,.6,.0028),b.inputs['Normal'])
def m_sleeve(orange,refl):
    def f(t,b):
        z=t.attr('a0');n=t.noise(11,4,.6);n3=t.noise(420,2)
        col=t.mix(n,C(.30,.050,.004),C(.62,.125,.010)) if orange else t.mix(n,C(.014,.015,.019),C(.045,.047,.055))
        band=0
        for a,c in refl:
            band=t.m('MAXIMUM',band,t.m('MULTIPLY',t.step(z,a-.0015,a+.0015),t.m('SUBTRACT',1.,t.step(z,c-.0015,c+.0015))))
        if orange:
            dk=t.m('SUBTRACT',1.,t.step(z,.018,.021));col=t.mix(dk,col,C(.014,.014,.016))
        col=t.mix(band,col,C(.36,.39,.43));k=t.m('MULTIPLY',snowmask(t,.56,.64,15),.80)
        col=t.mix(k,col,C(.55,.62,.70));t.l.new(col,b.inputs['Base Color'])
        t.set(b,'Roughness',t.m('SUBTRACT',.68,t.m('MULTIPLY',band,.25)));b.inputs['Sheen Weight'].default_value=.12
        h=t.m('ADD',t.m('ADD',t.m('MULTIPLY',n3,.10),t.m('MULTIPLY',t.noise(26,5,.62,scale=(1,1,1.8)),2.2)),t.m('MULTIPLY',k,.9))
        t.l.new(t.bump(h,.6,.005),b.inputs['Normal'])
    return f
def build(sky='sky_4096.npy'):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    np.random.seed(1)
    # tower
    mt=mat('tower',m_tower);tw=mk('tower',*geo.tower(),mt)
    for k in range(-14,10): ob('tw%d'%k,tw,Matrix.Translation((0,0,3.6*k-.15-.0)))
    # hands / arms
    mg=mat('glove',m_glove);HM={'R':[],'L':[]}
    for s,sg in(('R',1),('L',-1)):
        HINFO[s]=[]
        for i in range(NC):
            v,f,a,wb=geo.hand(i/(NC-1),sg);HM[s].append(mk('h%s%d'%(s,i),v,f,a,mg));HINFO[s].append(wb)
    O={};DF={}
    ms=mat('sl',m_sleeve(True,[(.085,.145),(.30,.36)]),rest=1);mu=mat('sl2',m_sleeve(True,[(.02,.055),(.36,.41)]),rest=1);mp=mat('pants',m_sleeve(False,[(.10,.15),(.33,.38)]),rest=1)
    def m_plain(c,ro,me=0.):
        def f(t,b): t.l.new(t.mix(t.m('MULTIPLY',snowmask(t,.58,.66,40),.6),t.mix(t.noise(60),C(*[x*.6 for x in c]),C(*c)),C(.6,.66,.74)),b.inputs['Base Color']);b.inputs['Roughness'].default_value=ro;b.inputs['Metallic'].default_value=me
        return f
    mt_=mat('tailm',m_plain((.62,.60,.10),.6),rest=1);mrp=mat('rope',m_plain((.60,.045,.02),.65),rest=1);mst=mat('steel',m_plain((.55,.56,.58),.28,1.));mta=mat('tape',m_plain((.75,.10,.02),.6),rest=1)
    LB.update(armR=geo.Limb(.66,[(0,.045),(.45,.064),(.55,.070),(1,.082)],1.3),armL=geo.Limb(.66,[(0,.045),(.45,.064),(.55,.070),(1,.082)],5.1),
      legR=geo.Limb(.90,[(0,.064),(.12,.074),(.5,.082),(1,.108)],21.3),legL=geo.Limb(.90,[(0,.064),(.12,.074),(.5,.082),(1,.108)],25.1),torso=geo.Limb(.80,[(0,.150),(.10,.146),(.2,.136),(.6,.150),(1,.14)],3.3,120,.008,1.3),
      tailR=geo.Ribbon(.105,.017,1.),tailL=geo.Ribbon(.115,.017,2.6),tbR=geo.Ribbon(.075,.012,4.),tbL=geo.Ribbon(.08,.012,5.),rope0=geo.Rope(),rope1=geo.Rope(),**{'tape%d'%k:geo.Ribbon(.34,.030,0.7) for k in range(3)})
    MM=dict(arm=ms,leg=mp,torso=mu,tail=mt_,tb=mt_,rope=mrp,tape=mta)
    for n,l in LB.items():
        me=mk(n,l.rest,l.f,l.a,next(v for k,v in MM.items() if n.startswith(k)));q=me.attributes.new('rest','FLOAT_VECTOR','POINT');q.data.foreach_set('vector',l.rest.astype(np.float32).ravel())
        o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);o.shape_key_add(name='B');ka=o.shape_key_add(name='P');kb=o.shape_key_add(name='N');DF[n]=(o,me,ka,kb)
        for K,vals in((ka,(1,0,0)),(kb,(0,0,1))): K.slider_max=1
    for s in'RL':
        O['hand'+s]=ob('hand'+s,HM[s][0]);O['boot'+s]=ob('boot'+s,mk('boot'+s,*geo.boot2(),mg))
    hk=mk('hook',*geo.hook(),mst)
    for q in(0,1): O['hook%d'%q]=ob('hook%d'%q,hk)
    def bm(t,b): e=t.new('ShaderNodeEmission');e.inputs[0].default_value=C(.80,.87,1.);e.inputs[1].default_value=22.;return e.outputs[0]
    mbo=mat('bolt',bm,False);BO=[]
    for (p0,p1,sd,r0),tt in((((-88,120,74),(-70,128,-16),3,.45),(33.38,33.52)),(((-88,120,74),(-62,120,-6),5,.40),(33.82,33.92)),(((78,92,110),(66,96,-22),11,.75),(37.46,37.62)),(((78,92,110),(74,88,-26),12,.65),(37.90,38.02))): BO.append((ob('bolt',mk('bolt',*geo.bolt(p0,p1,sd,r0),mbo)),tt,p0))
    # beacon
    def bl(t,b):
        co=t.new('ShaderNodeTexCoord');s=t.new('ShaderNodeSeparateXYZ');t.l.new(co.outputs['Object'],s.inputs[0])
        w=t.m('ADD',.55,t.m('MULTIPLY',.45,t.m('SINE',t.m('MULTIPLY',s.outputs[2],520.))))
        fr=t.new('ShaderNodeLayerWeight');e=t.new('ShaderNodeEmission');e.inputs[0].default_value=C(1.,.028,.012)
        t.l.new(t.m('MULTIPLY',t.m('MULTIPLY',w,t.m('SUBTRACT',1.25,fr.outputs[1])),3.4),e.inputs[1]);return e.outputs[0]
    def cyl(n,r,z0,z1,m,x,y,z,seg=40):
        a=np.arange(seg)/seg*2*np.pi;V=[];
        for zz,rr in((z0,.001),(z0,r*.96),(z0+.004,r),(z1-.004,r),(z1,r*.96),(z1,.001)): V.append(np.stack([rr*np.cos(a),rr*np.sin(a),0*a+zz],1))
        i,j=np.meshgrid(range(5),range(seg),indexing='ij');j2=(j+1)%seg
        F=np.stack([i*seg+j,i*seg+j2,(i+1)*seg+j2,(i+1)*seg+j],-1).reshape(-1,4);return ob(n,mk(n,np.concatenate(V),F,np.zeros((6*seg,2)),m,False),Matrix.Translation((x,y,z)))
    mbk=mat('blk',m_glove);mbe=mat('beacon',bl,False)
    bx,by,bz=.43,-.04,.52
    for dz in(3.6,0,-3.6,7.2):
        cyl('bl',.062,0,.13,mbe,bx,by,bz+dz);cyl('bt',.068,.13,.155,mbk,bx,by,bz+dz);cyl('bb',.07,-.04,0,mbk,bx,by,bz+dz)
        for q in range(6):
            a=q*math.pi/3;cyl('br',.004,0,.13,mbk,bx+.067*math.cos(a),by+.067*math.sin(a),bz+dz,8)
        l=bpy.data.lights.new('bl','POINT');l.energy=1.7;l.color=(1,.045,.02);l.shadow_soft_size=.06;lo=ob('blp',l);lo.location=(bx-.09,by-.10,bz+dz+.07)
    # breath cards
    N=256;yy,xx=np.mgrid[0:N,0:N]/N*2-1.;rr=np.hypot(xx,yy);PF=[]
    for q in range(4):
        n=geo.fbmv(np.stack([xx*2.1+q*9,yy*2.1,0*xx+q],-1).reshape(-1,3),6).reshape(N,N)
        al=np.clip((1-rr*1.12+1.1*n)*1.1,0,1)**1.6*np.clip((1-rr)*5,0,1)
        im=bpy.data.images.new('puff%d'%q,N,N,float_buffer=True,is_data=True);im.pixels.foreach_set(np.repeat(al[...,None],4,-1).astype(np.float32).ravel());im.pack() if 0 else None
        PF.append(im)
    PO=[]
    for q in range(10):
        def pm(t,b,q=q):
            tx=t.new('ShaderNodeTexImage',image=PF[q%4]);uv=t.new('ShaderNodeTexCoord');t.l.new(uv.outputs['Generated'],tx.inputs[0])
            v=t.new('ShaderNodeValue');v.name='A';e=t.new('ShaderNodeEmission');e.inputs[0].default_value=C(.36,.38,.42);e.inputs[1].default_value=.40
            tr=t.new('ShaderNodeBsdfTransparent');lp=t.new('ShaderNodeLightPath')
            x=t.new('ShaderNodeMixShader');t.l.new(t.m('MULTIPLY',lp.outputs['Is Camera Ray'],t.m('MULTIPLY',tx.outputs[0],v.outputs[0])),x.inputs[0]);t.l.new(tr.outputs[0],x.inputs[1]);t.l.new(e.outputs[0],x.inputs[2]);return x.outputs[0]
        m=mat('puff%d'%q,pm,False);me=mk('pf%d'%q,[[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],np.array([[0,1,2,3]]),None,m);o=ob('pf%d'%q,me);PO.append((o,m))
    # snow
    def sm(t,b): b.inputs['Base Color'].default_value=C(.85,.9,1.);b.inputs['Emission Color'].default_value=C(.5,.6,.8);b.inputs['Emission Strength'].default_value=.30
    MS=mat('snow',sm,False);SN=[];SL=[]
    for q,(dn_,k_) in enumerate(((62,1.35),(46,2.0))):
        v_,f_,_=geo.flakes(3.2,dn_);cn=v_.reshape(-1,6,3).mean(1,keepdims=True);v_=((v_.reshape(-1,6,3)-cn)*k_+cn).reshape(-1,3);SL.append(mk('snow%d'%q,v_,f_,None,MS))
    for i in(-1,0,1):
        for j in(-1,0,1):
            for k in(-1,0,1):
                    for q in(0,1): SN.append((ob('s',SL[q]),np.array([i,j,k]),q))
    # ice sheath on rung 8 : whole -> cracked -> shattered
    def m_i(t,b):
        n=t.noise(16,6,.62);k=t.step(n,.36,.68);t.l.new(t.mix(k,C(.40,.50,.62),C(.74,.80,.87)),b.inputs['Base Color']);t.set(b,'Roughness',t.m('ADD',.10,t.m('MULTIPLY',k,.45)))
        t.set(b,'Transmission Weight',t.m('MULTIPLY',t.m('SUBTRACT',1.,k),.45));b.inputs['IOR'].default_value=1.31
        t.l.new(t.bump(t.m('ADD',t.noise(90,5,.7),t.m('MULTIPLY',t.noise(300,3,.6),.35)),.5,.004),b.inputs['Normal'])
    mi8=mat('ice8',m_i);(iv,if_),sh_=geo.ice8();im8=mk('ice8',iv,if_,None,mi8);IC=[(ob('ice8',im8,Matrix.Translation((0,0,2.4))),1),(ob('ice8b',im8,Matrix.Translation((0,0,6.0))),0)]
    IS=[];ri=np.random.default_rng(5)
    for v_,f_,m_ in sh_:
        me=mk('shard',v_,f_,None,mi8,False);stuck=m_[0]<-.075 or (m_[0]<-.02 and ri.random()<.4) or m_[0]>.19
        if stuck: IC.append((ob('left',me,Matrix.Translation(np.array([0,0,-1.2])+m_)),0))
        IS.append((ob('shard',me),m_,stuck,np.array([(m_[0]-.085)*7+ri.normal(-.2,.35),ri.normal(-1.25,.45),ri.normal(.55,.5)]),ri.normal(0,8,3)))
    for o,k in IC: o['z0']=o.location[2]
    # ice chips
    CH=[];r=np.random.default_rng(7);mi=tw.materials[0]
    ev=[(b,s,k,12) for s in'RL' for a,b,k in MOV[s][1:]]+[(CRK[0],'R',8,14),(CRK[1],'R',8,26),(20.93,'R',8,130)]
    q=0
    for te,s,k,n in ev:
        for i in range(n):
            u=r.normal(size=(8,3));u=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)])*r.uniform(.5,1.2,(8,3))*(r.uniform(.002,.0065) if n<50 else r.uniform(.003,.013))
            f=np.array([[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])
            o=ob('chip',mk('chip',u,f,np.tile([1.5,0.],(8,1)),mi,False))
            CH.append((o,te,np.array([HX[s]+r.normal(0,.05),r.normal(0,.02),.3*k+r.uniform(-.02,.02)]),np.array([r.normal(-.9,.5),r.normal(-.45,.35),r.normal(.35,.5)]),r.normal(0,9,3)));q+=1
    for i in range(90):       # lumps torn off, falling into the void under the boots
        u=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)])*r.uniform(.5,1.2,(8,3))*r.uniform(.005,.022)
        v_,f_,_m=sh_[i%len(sh_)];v_=v_*(np.ptp(u,0).max()/max(np.ptp(v_,0).max(),1e-4))
        o=ob('chip',mk('chip',v_,f_,None,mi8,False));CH.append((o,r.uniform(21.9,23.7),np.array([r.normal(.12,.22),r.normal(-.30,.16),1.75]),np.array([r.normal(0,.3),r.normal(0,.2),-1.5]),r.normal(0,7,3)))
    # camera + headlamp
    cd=bpy.data.cameras.new('cam');cd.sensor_fit='VERTICAL';cd.sensor_height=24;cd.lens=12/math.tan(math.radians(94)/2);cd.clip_start=.02;co=ob('cam',cd);sc.camera=co;O['cam']=co
    cd.dof.use_dof=True;cd.dof.focus_distance=.66;cd.dof.aperture_fstop=14
    hl=bpy.data.lights.new('head','SPOT');hl.energy=10.;hl.color=(1.,.93,.80);hl.spot_size=math.radians(84);hl.spot_blend=.9;hl.shadow_soft_size=.02
    ho=ob('head',hl);O['head']=ho
    sn=bpy.data.lights.new('moon','SUN');sn.energy=.34;sn.color=(.55,.70,1.);sn.angle=.12;so=ob('moon',sn);so.rotation_quaternion=Vector((.62,.52,-.60)).to_track_quat('-Z','Y')
    fls=[]
    for d in((.5,-.85,-.1),(-.6,-.78,-.12),(.1,-.5,.85)):
        s_=bpy.data.lights.new('fl','SUN');s_.color=(.78,.84,1.);s_.angle=.35;x=ob('fl',s_);x.rotation_quaternion=Vector(d).to_track_quat('-Z','Y');fls.append(s_)
    # world
    a=np.load(sky)[::-1];a=np.roll(a,a.shape[1]//2,1);h,w=a.shape[:2];ims=[]
    for n,ch in(('base',a[...,:3]),('fl',a[...,3:6])):
        im=bpy.data.images.new(n,w,h,float_buffer=True,is_data=True);px=np.ones((h,w,4),np.float32);px[...,:3]=ch;im.pixels.foreach_set(px.ravel());ims.append(im)
    wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;t=NT(wd.node_tree);t.n.clear();bg=t.new('ShaderNodeBackground');ou=t.new('ShaderNodeOutputWorld');t.l.new(bg.outputs[0],ou.inputs[0])
    e1=t.new('ShaderNodeTexEnvironment',image=ims[0]);e2=t.new('ShaderNodeTexEnvironment',image=ims[1]);sp=t.new('ShaderNodeSeparateColor');t.l.new(e2.outputs[0],sp.inputs[0])
    FV=[];tot=0.
    for i in range(3):
        v=t.new('ShaderNodeValue');FV.append(v);tot=t.m('ADD',tot,t.m('MULTIPLY',sp.outputs[i],v.outputs[0]))
    vm=t.new('ShaderNodeVectorMath',operation='SCALE');vm.inputs[0].default_value=(.72,.78,1.);t.l.new(tot,vm.inputs['Scale'])
    va=t.new('ShaderNodeVectorMath',operation='ADD');t.l.new(e1.outputs[0],va.inputs[0]);t.l.new(vm.outputs[0],va.inputs[1]);t.l.new(va.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.55
    # settings
    sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.max_bounces=3;c.diffuse_bounces=2;c.glossy_bounces=2;c.transparent_max_bounces=10;c.use_adaptive_sampling=True;c.adaptive_threshold=.03
    c.caustics_reflective=False;c.caustics_refractive=False;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.sample_clamp_indirect=3;c.sample_clamp_direct=12
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.5;sc.render.use_persistent_data=True;sc.render.fps=FPS
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.75
    sc.render.image_settings.file_format='PNG'
    BR=[2.23,3.99,5.76,7.41,9.08,10.69,12.3,14.03,16.11,18.01,19.86,22.23,23.99,25.76,27.41,29.08,30.69,32.3,34.03,36.11,38.01,39.86]
    def setkeys(o,Ms):
        o.animation_data_clear()
        for fr,M in Ms:
            l,q_,s_=M.decompose()
            if fr>Ms[0][0] and q_.dot(o.rotation_quaternion)<0:q_=-q_
            o.location=l;o.rotation_quaternion=q_;o.scale=s_
            for p in('location','rotation_quaternion','scale'): o.keyframe_insert(p,frame=fr)
    def goto(f):
        fs=(f-1,f,f+1);P=[pose(x/FPS) for x in fs]
        for n in O:
            if n=='head':continue
            setkeys(O[n],[(x,p[0][n]) for x,p in zip(fs,P)])
        for n,(o,me,ka,kb) in DF.items():
            a_,b_,c_=(p[2][n].astype(np.float32).ravel() for p in P);kb0=me.shape_keys.key_blocks[0]
            me.vertices.foreach_set('co',b_);kb0.data.foreach_set('co',b_);ka.data.foreach_set('co',a_);kb.data.foreach_set('co',c_)
            me.shape_keys.animation_data_clear()
            for K,vals in((ka,(1,0,0)),(kb,(0,0,1))):
                for x,v in zip(fs,vals): K.value=v;K.keyframe_insert('value',frame=x)
            me.update()
        setkeys(O['head'],[(x,p[0]['cam']@Matrix.Translation((.0,.17,.10))@Matrix.Rotation(-.10,4,'X')) for x,p in zip(fs,P)])
        for s in'RL': O['hand'+s].data=HM[s][P[1][1][s]]
        t=f/FPS;cy=math.floor(t/T+1e-9);t-=cy*T;up=np.array([0,0,RISE*cy]);e=eye(t);L=3.2
        for q,V in enumerate((WINDV,WIND2)):
            b_=(V*tau(t)+q*1.37)%L-L/2+np.array([0,.3,0]);b_[2]=((V[2]*tau(t)-e[2])%L)+e[2]-L/2
            for o,ijk,qq in SN:
                if qq==q: setkeys(o,[(x,Matrix.Translation(up+b_+ijk*L-L/2+V*(tau(t+(x-f)/FPS)-tau(t)))) for x in fs])
        for o,te,p,v,w in CH:
            dt=t-te;o.hide_render=not(0<=dt<1.3)
            if not o.hide_render:
                g=lambda d:Matrix.Translation(up+p+v*d+np.array([-3.2,.9,-9.8])*d*d/2)@Euler(w*d).to_matrix().to_4x4()
                setkeys(o,[(x,g(max(dt+(x-f)/FPS,0))) for x in fs])
        sc.render.motion_blur_shutter=.5-.27*win(t,20.3,20.5,22.0,22.6)     # crisper while everything breaks
        for o,k in IC: o.hide_render=bool(k and t>=CRK[0]);o.location[2]=o['z0']+up[2]
        for o,m_,stuck,v,w in IS:
            o.hide_render=t<CRK[0] or (not stuck and t>CRK[2]+1.2)
            if o.hide_render: continue
            op=.0010+.0022*(t>=CRK[1]);d0=np.array([(m_[0]-.085)*.10,m_[1]*.6,m_[2]*.6]);d0=m_+d0/(np.linalg.norm(d0)+.004)*op
            def sg_(d):
                d=0 if stuck else max(d,0);return Matrix.Translation(up+np.array([0,0,2.4])+d0+v*d+np.array([-3.2,.9,-9.8])*d*d/2)@Euler(w*d).to_matrix().to_4x4()
            setkeys(o,[(x,sg_(t-CRK[2]+(x-f)/FPS)) for x in fs])
        for o,(ta,tb),p0 in BO: o.hide_render=not(ta<=t<=tb);o.location=(0,0,e[2]+up[2]-0.)
        for o,m in PO: o.hide_render=True
        for q,t0 in enumerate(BR):
            dt=(t-t0)%T
            if 0<dt<1.5:
                o,m=PO[q%len(PO)];o.hide_render=False;c0=t0+.1;M0=cam(c0%T);G=gust(t)
                p=M0@Vector((-.0,-.11,-.33))+Vector((-.42*dt-.55*dt*dt,.13*dt+.16*dt*dt,.07*dt));sz=.055+.20*dt**.8
                if t<t0-1: p.z-=RISE
                M=P[1][0]['cam'].to_3x3().to_4x4();M.translation=p+Vector(up);o.matrix_world=M@Matrix.Rotation(.25,4,'Z')@Matrix.Diagonal((sz*(1.25+.9*dt),sz,sz,1))
                m.node_tree.nodes['A'].outputs[0].default_value=.62*min(dt/.18,1)*max(0,1-dt/1.5)**1.15
        fa=flash(t)
        for i in range(3): FV[i].outputs[0].default_value=fa[i]*(2.6,2.6,1.6)[i];fls[i].energy=fa[i]*(1.3,1.3,.7)[i]
        sc.frame_set(f)
    return sc,goto
def render(sc,goto,f,path): goto(f);sc.render.filepath=path;sc.cycles.seed=f;bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    import argparse,time
    A=argparse.ArgumentParser();A.add_argument('--range',default='1:960');A.add_argument('--out',required=True);A.add_argument('--w',type=int,default=int(os.environ.get('LARGEUR',720)))
    A.add_argument('--sky');A.add_argument('--list');a=A.parse_args();sp=int(os.environ.get('ECHANTILLONS',32))
    H=os.path.dirname(os.path.abspath(__file__));sk=a.sky or os.path.join(H,'sky_4096.npy')
    if not os.path.exists(sk):
        import subprocess;subprocess.check_call([sys.executable,os.path.join(H,'sky.py'),'4096'],cwd=H)
    d,f_=map(int,a.range.split(':'));fr=eval(a.list) if a.list else range(d,f_+1);os.makedirs(a.out,exist_ok=True)
    sc,goto=build(sk);sc.render.resolution_x=a.w;sc.render.resolution_y=a.w*16//9;sc.cycles.samples=sp
    for f in fr:
        p=os.path.join(os.path.abspath(a.out),'f_%04d.png'%f)
        if os.path.exists(p):continue
        t0=time.time();render(sc,goto,f,p);print('Saved FRAME',f,round(time.time()-t0,1),flush=True)
