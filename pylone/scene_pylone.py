import sys,os,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
try: import numba,skimage
except ImportError:
    import subprocess;subprocess.check_call([sys.executable,'-m','pip','install','-q','numba','scikit-image','scipy','pillow'])
import bpy,numpy as np
from mathutils import Matrix,Vector,Euler
import geo
FPS=24;T=12.0
S=lambda t,a,b:(lambda x:x*x*x*(x*(x*6-15)+10))(min(max((t-a)/(b-a),0),1))
def track(t,keys):
    v=np.array(keys[0][1],float)*1.0
    for (ta,va),(tb,vb) in zip(keys,keys[1:]):
        if t>=ta: v=np.array(va,float)+(np.array(vb,float)-np.array(va,float))*S(t,ta,tb)
    return v
# ---- choreography. rung k is at z=.3k
RM=[(1.0-9,0,0)];
MOV={'R':[(None,0),(2.15,2.85,2),(4.35,4.95,4),(7.15,7.85,3),(8.5,9.2,4),(10.95,11.55,6)],
     'L':[(None,-1),(.95,1.65,1),(3.25,3.95,3),(9.75,10.4,5)]}
SLIP=(5.12,5.55)
EYE=[(0,-.02),(1.0,-.02),(2.2,.16),(2.5,.16),(3.3,.44),(3.6,.46),(4.6,.74),(5.12,.80),(5.36,.62),(7.3,.66),(8.4,.80),(9.4,1.02),(9.9,1.06),(10.8,1.34),(11.1,1.36),(12,1.48)]
# yaw (+right), pitch(+up), roll
LOOK=[(0,(-24,4,-3)),(.55,(-22,5,-2)),(1.35,(-4,17,2)),(2.0,(3,-3,1)),(2.7,(5,24,-3)),(3.2,(2,6,-1)),(3.8,(-3,25,3)),(4.4,(2,20,0)),(5.05,(4,27,-3)),(5.16,(4,27,-3)),(5.42,(-7,-14,11)),(6.0,(-21,-62,6)),(7.0,(-16,-66,2)),(7.75,(3,-12,-3)),(8.4,(4,3,0)),(9.05,(5,22,-3)),(9.7,(1,5,1)),(10.3,(-4,24,3)),(10.9,(2,10,0)),(11.5,(7,27,-2)),(12,(13,20,-1))]
def noise(t,s): return sum(math.sin(t*f*1.0+s*7.1+f)*a for f,a in((1.7,.5),(3.9,.28),(8.3,.14),(15.1,.07)))
def eye(t):
    z=float(track(t,[(a,[b]) for a,b in EYE])[0])
    sway=.03*math.sin(z*5.2+.6);sh=math.exp(-max(0,t-5.2)*2.2)*(t>5.2)
    x=sway+.006*noise(t,1)-.05*sh*math.sin((t-5.2)*9)*1.0
    return np.array([x,-.52+.008*noise(t,2)+.02*sh-.05*S(t,5.5,6)*(1-S(t,7.1,7.7)),z+.007*noise(t*1.2,3)])
def cam(t):
    y,p,r=track(t,LOOK);sh=1+3.0*math.exp(-abs(t-5.3)*2.5)
    y+=1.0*noise(t,4)*sh;p+=.8*noise(t*1.1,5)*sh;r+=.9*noise(t*.9,6)*sh
    return Matrix.Translation(eye(t))@(Matrix.Rotation(math.radians(-y),4,'Z')@Matrix.Rotation(math.radians(90+p),4,'X')@Matrix.Rotation(math.radians(r),4,'Z'))
HX={'R':.085,'L':-.085}
def handpose(t,s):
    """returns pos (bar centre), curl, reachphase"""
    mv=MOV[s];pos=np.array([HX[s],0,.3*mv[0][1]]);curl=1.
    for a,b,k in mv[1:]:
        if t<a: break
        tgt=np.array([HX[s],0,.3*k]);u=S(t,a,b);arc=math.sin(math.pi*min(max((t-a)/(b-a),0),1))
        p0=pos
        pos=p0+(tgt-p0)*u+np.array([.05*(1 if s=='R' else -1),-.12,.05])*arc
        curl=1-S(t,a-.05,a+.14)+S(t,b-.13,b+.03)
        if s=='R' and k==4 and a<5 and t>SLIP[0]:
            e=eye(t);u=S(t,*SLIP);fl=np.array([e[0]+.27+.02*noise(t,8),-.13+.02*noise(t,9),e[2]-.16+.03*noise(t,7)])
            pos=pos+(fl-pos)*u;curl=1-.75*S(t,SLIP[0],SLIP[0]+.15)+.25*S(t,6,6.6)
    return pos,min(max(curl,0),1)
def ik(a,b,l1,l2,pole):
    a=np.array(a);b=np.array(b);d=b-a;D=np.linalg.norm(d);n=d/D
    if D>=l1+l2-.01: return a+n*D*l1/(l1+l2)
    x=(l1*l1-l2*l2+D*D)/(2*D);h=math.sqrt(max(l1*l1-x*x,0));p=np.array(pole,float);p-=n*(p@n);p/=np.linalg.norm(p);return a+n*x+p*h
def zto(a,b,up=(0,0,1)):
    d=Vector(b)-Vector(a);m=d.to_track_quat('Z','Y').to_matrix().to_4x4();m.translation=Vector(a);return m
NC=9
def pose(t):
    P={};e=eye(t);P['cam']=cam(t);mesh={}
    yaw=float(track(t,LOOK)[0]);dn=S(-float(track(t,LOOK)[1]),20,55)
    for s,sg in(('R',1),('L',-1)):
        p,c=handpose(t,s);sh=np.array([e[0]*.7+sg*.27,-.60-.12*dn,e[2]-.46+.30*dn]);ci=int(round(c*(NC-1)));mesh[s]=ci
        W,B=HINFO[s][ci]
        # rotate the grip about the bar so the cuff points at the elbow
        el=ik(sh,p+np.array([0,-.09,-.10]),.30,.42,(sg*.9,-.15,-.75))
        v=el-p;ang=math.atan2(v[2],v[1]);b0=math.atan2(B[2],B[1]);ro=(ang-b0+math.pi)%(2*math.pi)-math.pi
        ro=max(-.55,min(.65,ro))
        yw=max(-.5,min(.5,math.atan2(v[0],-(v[1]*math.cos(ang)*-1+0) if 0 else max(.05,math.hypot(v[1],v[2])))))*(.45+.4*(1-c))
        M=Matrix.Translation(p)@Matrix.Rotation(ro,4,'X')@Matrix.Rotation(yw,4,Vector((0,math.sin(1.15),-math.cos(1.15))))
        P['hand'+s]=M
        w=np.array(M@Vector((np.array(W)*.25+np.array(B)*.75)));el=ik(sh,w,.30,.42,(sg*.9,-.15,-.75))
        P['fore'+s]=zto(w,el);P['upper'+s]=zto(el,sh)
    hip=np.array([e[0]*.5,-.44,e[2]-.80])
    fz=e[2]-1.62
    for s,sg,ph in(('R',1,0),('L',-1,.5)):
        u=fz/.6+ph;k=math.floor(u);fr=S(u-k,.55,1.);zf=(k+fr-ph)*.6
        zf=round((math.floor(u)-ph)*2)*.3+.6*fr+.015-.0;ft=np.array([sg*.095,-.03-.10*math.sin(math.pi*fr),zf])
        P['boot'+s]=Matrix.Translation(ft)@Matrix.Rotation(-sg*.12,4,'Z')
        an=ft+np.array([0,-.075,.22]);h=hip+np.array([sg*.10,0,0]);kn=ik(h,an,.44,.40,(sg*.55,.8,.1))
        P['shin'+s]=zto(an,kn);P['thigh'+s]=zto(kn,h)
    P['torso']=Matrix.Translation((e[0]*.7,-.80,e[2]-1.0))@Matrix.Rotation(-.10,4,'X')
    return P,mesh
WINDV=np.array([-5.2,1.6,-1.7])
def flash(t):
    g=lambda c,w:math.exp(-((t-c)/w)**2)
    a=1.0*g(.25,.10)+.7*g(.48,.06)+.35*g(.7,.25)+.8*g(3.0,.07)+.4*g(3.2,.2)+1.0*g(8.25,.08)+.6*g(8.5,.2)
    b=.9*g(1.95,.08)+.5*g(2.15,.2)+.8*g(4.7,.09)+1.6*g(11.45,.07)+1.3*g(11.65,.06)+.7*g(11.85,.2)+.5*g(9.6,.15)
    c=1.0*g(6.25,.08)+.7*g(6.45,.06)+.5*g(6.7,.25)
    return a,b,c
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
        co=s.new('ShaderNodeTexCoord').outputs['Object']
        if scale: 
            mp=s.new('ShaderNodeMapping');s.l.new(co,mp.inputs[0]);mp.inputs[3].default_value=scale;co=mp.outputs[0]
        n=s.new('ShaderNodeTexNoise');s.l.new(co,n.inputs['Vector']);n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;return n.outputs[0]
    def bump(s,h,st,d):
        n=s.new('ShaderNodeBump');n.inputs['Strength'].default_value=st;n.inputs['Distance'].default_value=d;s.l.new(h,n.inputs['Height']);return n.outputs[0]
C=lambda *a:(*a,1.)
def mat(name,build,fog=True):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=NT(m.node_tree);t.n.clear();out=t.new('ShaderNodeOutputMaterial')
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
    t.l.new(col,b.inputs['Base Color']);t.set(b,'Roughness',t.m('ADD',t.m('MULTIPLY',k,.30),.38))
    t.l.new(t.bump(t.m('ADD',t.noise(160,4,.7),t.m('MULTIPLY',k,.8)),.55,.004),b.inputs['Normal'])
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
    for k in range(-14,5): ob('tw%d'%k,tw,Matrix.Translation((0,0,3.6*k-.15-.0)))
    # hands / arms
    mg=mat('glove',m_glove);HM={'R':[],'L':[]}
    for s,sg in(('R',1),('L',-1)):
        HINFO[s]=[]
        for i in range(NC):
            v,f,a,wb=geo.hand(i/(NC-1),sg);HM[s].append(mk('h%s%d'%(s,i),v,f,a,mg));HINFO[s].append(wb)
    O={}
    ms=mat('sl',m_sleeve(True,[(.085,.145),(.30,.36)]));mu=mat('sl2',m_sleeve(True,[(.10,.16)]));mp=mat('pants',m_sleeve(False,[(.14,.19)]))
    for s,q in(('R',1.3),('L',5.1)):
        O['hand'+s]=ob('hand'+s,HM[s][0]);O['fore'+s]=ob('fore'+s,mk('fore'+s,*geo.sleeve(.044,.066,.485,q),ms))
        O['upper'+s]=ob('upper'+s,mk('up'+s,*geo.sleeve(.056,.072,.36,q+9),mu))
        O['boot'+s]=ob('boot'+s,mk('boot'+s,*geo.boot(),mg))
        O['shin'+s]=ob('shin'+s,mk('shin'+s,*geo.sleeve(.070,.078,.46,q+20),mp));O['thigh'+s]=ob('thigh'+s,mk('th'+s,*geo.sleeve(.076,.10,.50,q+30),mp))
    O['torso']=ob('torso',mk('torso',*geo.sleeve(.17,.17,.62,3.3,140),mu))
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
    bx,by,bz=.50,-.06,.33
    for dz in(0,-3.6):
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
    def sm(t,b): b.inputs['Base Color'].default_value=C(.85,.9,1.);b.inputs['Emission Color'].default_value=C(.5,.6,.8);b.inputs['Emission Strength'].default_value=.22
    fl=mk('snow',*geo.flakes(),mat('snow',sm,False));SN=[]
    for i in(-1,0,1):
        for j in(-1,0,1):
            for k in(-1,0,1): SN.append((ob('s',fl),np.array([i,j,k])))
    # ice chips
    CH=[];r=np.random.default_rng(7);mi=tw.materials[0]
    ev=[(1.65,'L',1,10),(2.85,'R',2,12),(3.95,'L',3,12),(4.95,'R',4,12),(5.13,'R',4,60),(9.2,'R',4,12),(10.4,'L',5,14),(11.55,'R',6,16)]
    q=0
    for te,s,k,n in ev:
        for i in range(n):
            u=r.normal(size=(8,3));u=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)])*r.uniform(.5,1.2,(8,3))*(r.uniform(.002,.0065) if n<50 else r.uniform(.003,.013))
            f=np.array([[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])
            o=ob('chip',mk('chip',u,f,np.tile([1.5,0.],(8,1)),mi,False))
            CH.append((o,te,np.array([HX[s]+r.normal(0,.05),r.normal(0,.02),.3*k+r.uniform(-.02,.02)]),np.array([r.normal(-.5,.5),r.normal(-.45,.35),r.normal(.35,.5)]),r.normal(0,9,3)));q+=1
    # camera + headlamp
    cd=bpy.data.cameras.new('cam');cd.angle=math.radians(88);cd.clip_start=.02;co=ob('cam',cd);sc.camera=co;O['cam']=co
    cd.dof.use_dof=True;cd.dof.focus_distance=.62;cd.dof.aperture_fstop=14;cd.lens=cd.lens
    hl=bpy.data.lights.new('head','SPOT');hl.energy=8.5;hl.color=(1.,.93,.80);hl.spot_size=math.radians(66);hl.spot_blend=.9;hl.shadow_soft_size=.02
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
    BR=[(.15,0),(2.5,1),(4.1,2),(5.35,3),(6.35,4),(7.5,5),(9.35,6),(11.0,7)]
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
        setkeys(O['head'],[(x,p[0]['cam']@Matrix.Translation((.0,.17,.10))@Matrix.Rotation(-.10,4,'X')) for x,p in zip(fs,P)])
        for s in'RL': O['hand'+s].data=HM[s][P[1][1][s]]
        t=f/FPS;e=eye(t);L=3.2
        base=(WINDV*t)%L-L/2+np.array([0,.3,0]);ez=math.floor(e[2]/L)*0+e[2]
        base[2]=((WINDV[2]*t-ez)%L)+ez-L/2
        for o,ijk in SN: setkeys(o,[(x,Matrix.Translation(base+ijk*L-L/2+WINDV*(x-f)/FPS)) for x in fs])
        for o,te,p,v,w in CH:
            dt=t-te;o.hide_render=not(0<=dt<1.3)
            if not o.hide_render:
                g=lambda d:Matrix.Translation(p+v*d+np.array([-1.2,.3,-9.8])*d*d/2)@Euler(w*d).to_matrix().to_4x4()
                setkeys(o,[(x,g(max(dt+(x-f)/FPS,0))) for x in fs])
        for q,(o,m) in enumerate(PO):
            o.hide_render=True
            if q>=len(BR)*1: continue
            dt=t-BR[q][0]
            if 0<dt<2.1:
                o.hide_render=False;M0=cam(BR[q][0]+.15);p=M0@Vector((-.03,-.10,-.34))+Vector((-.13,.07,.10))*dt;sz=.05+.17*dt**.7
                M=P[1][0]['cam'].to_3x3().to_4x4();M.translation=p;o.matrix_world=M@Matrix.Rotation(dt*.4+q,4,'Z')@Matrix.Scale(sz,4)
                m.node_tree.nodes['A'].outputs[0].default_value=.5*min(dt/.25,1)*max(0,1-dt/2.1)**1.2
        fa=flash(t)
        for i in range(3): FV[i].outputs[0].default_value=fa[i]*(2.6,2.6,1.6)[i];fls[i].energy=fa[i]*(1.3,1.3,.7)[i]
        sc.frame_set(f)
    return sc,goto
def render(sc,goto,f,path): goto(f);sc.render.filepath=path;sc.cycles.seed=f;bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    import argparse,time
    A=argparse.ArgumentParser();A.add_argument('--range',default='1:288');A.add_argument('--out',required=True);A.add_argument('--w',type=int,default=int(os.environ.get('LARGEUR',1280)))
    A.add_argument('--sky');A.add_argument('--list');a=A.parse_args();sp=int(os.environ.get('ECHANTILLONS',32))
    H=os.path.dirname(os.path.abspath(__file__));sk=a.sky or os.path.join(H,'sky_4096.npy')
    if not os.path.exists(sk):
        import subprocess;subprocess.check_call([sys.executable,os.path.join(H,'sky.py'),'4096'],cwd=H)
    d,f_=map(int,a.range.split(':'));fr=eval(a.list) if a.list else range(d,f_+1);os.makedirs(a.out,exist_ok=True)
    sc,goto=build(sk);sc.render.resolution_x=a.w;sc.render.resolution_y=a.w*9//16;sc.cycles.samples=sp
    for f in fr:
        p=os.path.join(os.path.abspath(a.out),'f_%04d.png'%f)
        if os.path.exists(p):continue
        t0=time.time();render(sc,goto,f,p);print('Saved FRAME',f,round(time.time()-t0,1),flush=True)
