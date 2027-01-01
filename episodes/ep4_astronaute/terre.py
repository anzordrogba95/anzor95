"""the Earth under the station : square patch (azimuthal, half size HA degrees around the point below) -> two png
terre_N_c : colour (ground + clouds)     terre_N_m : R open water, G cloud height, B city lights"""
import sys,os,math,numpy as np
_H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(_H,'..','ep1_pylone'))
import numba as nb
from nz import fbm
from scipy.ndimage import gaussian_filter as GF
from PIL import Image
HA=24.;KM=HA*111.2          # the patch covers +-KM kilometres
S=lambda x,a,b:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
@nb.njit(parallel=True)
def fields(n,km):
    o=np.empty((n,n,5),np.float32)
    for i in nb.prange(n):
        y=(i+.5)/n*2*km-km
        for j in range(n):
            x=(j+.5)/n*2*km-km
            # land : warped low frequencies
            wx=fbm(x/900+3,y/900+8,1.,4)*520;wy=fbm(x/900+31,y/900+4,2.,4)*520
            o[i,j,0]=fbm((x+wx)/1500+5.2,(y+wy)/1500+1.7,4.,10)
            o[i,j,1]=fbm(x/240+9,y/240+2,7.,9)
            # clouds : swirl around the storm, then warped twice
            dx=x-420.;dy=y-900.;r=math.sqrt(dx*dx+dy*dy);a=3.4*math.exp(-r/210.)+1.6*math.exp(-r/520.);c=math.cos(a);s=math.sin(a);u=dx*c-dy*s;v=dx*s+dy*c
            qx=fbm(u/420+1,v/420+6,3.,5);qy=fbm(u/420+12,v/420+3,5.,5)
            o[i,j,2]=fbm(u/560+2.1*qx,v/560+2.1*qy,9.,11)
            a*=.35;c=math.cos(a);s=math.sin(a);u2=dx*c-dy*s;v2=dx*s+dy*c;o[i,j,3]=fbm(u2/60+2.*qx,v2/60+2.*qy,11.,8)
            th=math.atan2(dy,dx);arm=.5+.5*math.cos(2*th+math.log(r/30.+.3)*3.4+2.*qx)
            o[i,j,4]=math.exp(-(r/330.)**2)*(.35+.65*arm)*(1-math.exp(-(r/17.)**4))+.6*math.exp(-((r-48.)/34.)**2)
    return o
def make(n):
    f=fields(n,KM);L,D,c1,c2,cy=(f[...,k] for k in range(5))
    lv=L+.045*D;land=S(lv,.030,.036);sh=S(lv,-.02,.032)
    mix=lambda a,b,k:np.asarray(a,np.float32)*(1-k[...,None])+np.asarray(b,np.float32)*k[...,None]
    oc=mix((.006,.022,.070),(.030,.150,.190),sh**4);dr=S(D+1.2*(L-.15),-.18,.22)
    gr=mix(mix((.030,.055,.018),(.075,.085,.030),S(D,-.25,.2)),mix((.20,.125,.060),(.36,.25,.14),S(D,-.1,.3)),dr);gr*=(1+.9*f[...,1:2]);col=mix(oc,gr,land)
    cov=np.maximum(S(c1*1.25+.33*c2+.07,.06,.46),S(c2+.55*c1,.16,.34)*.55);hu=np.clip(cy*(1.05+.9*c2),0,1);cov=np.maximum(cov*(1-.55*S(cy,.03,.35)),hu)
    col=mix(col,(.84,.86,.88),cov**.85);h=np.clip(cov*(.62+.75*c2+.25*c1),0,1)
    # city lights : towns scattered on land, denser near the coast, joined by roads
    r=np.random.default_rng(5);sc=n/8192;P=r.integers(int(40*sc)+9,n-int(40*sc)-9,(26000,2));a=land[P[:,0],P[:,1]];P=P[r.random(len(P))<a*(.9*np.exp(-np.clip(lv[P[:,0],P[:,1]]-.03,0,1)/.10)+.02)]
    w=np.minimum(r.pareto(1.25,len(P))+.25,40);B=np.zeros((n,n),np.float32)
    def dots(c,v):
        c=np.round(c).astype(int);c=c[(c>=0).all(1)&(c<n).all(1)];np.add.at(B,(c[:,0],c[:,1]),v)
    k=(90*w).astype(int);I=np.repeat(np.arange(len(P)),k);dots(P[I]+r.normal(0,1,(len(I),2))*(2.6*w[I]**.60*sc+.25)[:,None]*(r.random((len(I),1))**.7*1.7),.45)
    big=P[np.argsort(-w)[:900]]
    for p in big:
        for q in big[np.argsort(np.hypot(*(big-p).T))[1:4]]:
            m=int(np.hypot(*(q-p))*.55);u=np.linspace(0,1,m+2)[:,None];e=14*sc*np.sin(u[:,0]*math.pi);dots(p+(q-p)*u+np.stack([np.sin(u[:,0]*9+p[0])*e,np.cos(u[:,0]*7+p[1])*e],1)+r.normal(0,.6,(m+2,2)),.22)
    B*=land;B=GF(B,.45+.75*sc)*(1+1.1*sc)+.35*GF(B,2.6*sc+.3);B=(1-np.exp(-B*.9))*(1-.80*cov)
    Image.fromarray((np.clip(col[::-1],0,1)**(1/2.2)*255+.5).astype(np.uint8)).save(os.path.join(_H,'terre_%d_c.png'%n),compress_level=1)
    Image.fromarray((np.clip(np.stack([(1-land)*(1-cov),h,B],-1),0,1)*255+.5).astype(np.uint8)[::-1]).save(os.path.join(_H,'terre_%d_m.png'%n),compress_level=1)
if __name__=='__main__': make(int(sys.argv[1]))
