"""storm sea + rogue wave, exact period 40 s. everything is in the frame that drifts with the walker"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ep1_pylone'))
import numpy as np, numba as nb
from nz import fbmv
from math import *
T=40.;Z0=-14.
IMP=20.42                                   # crest front reaches the walker
r=np.random.default_rng(11);N=54
lam=np.exp(np.linspace(log(3.2),log(95.),N))*r.uniform(.95,1.05,N);K=2*pi/lam
w=np.sqrt(9.81*K);w=np.maximum(np.round(w*T/2/pi),1)*2*pi/T
th=r.normal(0,.55,N)+pi+.30                 # travels towards -x
AMP=.0225*lam**.93*np.exp(-(lam/75.)**2)*(1+.9*np.exp(-lam/9.))*r.uniform(.7,1.3,N);PH=r.uniform(0,2*pi,N)
KX=K*np.cos(th);KY=K*np.sin(th)
S=lambda t,a,b:(lambda x:x*x*x*(x*(x*6-15)+10))(min(max((t-a)/(b-a),0.),1.))
def grid(n=430,a=16.,u=4.1):
    q=a*np.sinh(np.linspace(-u,u,n));x,y=np.meshgrid(q,q,indexing='ij');d=np.gradient(q);dx,dy=np.meshgrid(d,d,indexing='ij')
    i,j=np.meshgrid(np.arange(n-1),np.arange(n-1),indexing='ij');f=np.stack([i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1],-1).reshape(-1,4)
    return x.ravel(),y.ravel(),np.maximum(dx,dy).ravel(),f,n
@nb.njit(parallel=True,fastmath=True)
def base(x,y,h,t,KX,KY,K,w,A,P):
    o=np.empty((len(x),3))
    for i in nb.prange(len(x)):
        a=0.;b=0.;c=0.
        for k in range(len(K)):
            f=6.283/K[k]/(h[i]*3.);f=min(max(f-.6,0.),1.)
            if f==0: continue
            p=KX[k]*x[i]+KY[k]*y[i]-w[k]*t+P[k];s=sin(p);q=A[k]*f
            c+=q*cos(p);a-=.95*q*s*KX[k]/K[k];b-=.95*q*s*KY[k]/K[k]
        o[i,0]=x[i]+a;o[i,1]=y[i]+b;o[i,2]=c
    return o
DX,DY=-cos(.30),-sin(.30)                    # rogue wave direction
SPEED=15.
def rogue(x,y,t):
    """height, forward throw, foam of the giant wave ; s>0 = still in front of the crest"""
    if not 14.<t<30.: z=np.zeros_like(x);return z,z,z,z
    s=(x*DX+y*DY)-SPEED*(t-IMP)-2.5;l=-x*DY+y*DX
    s=s+3.5*np.sin(l*.045+1.)+1.6*np.sin(l*.13)      # crest line is not straight
    a=S(t,14.6,18.6)*(1-S(t,22.5,29.));lat=np.exp(-(l/110.)**2)
    fr=1/(1+np.exp((s-3.6)/2.7));bk=np.exp(-np.clip(-s-4,0,None)**2/(2*21.**2))
    h=20.5*a*lat*fr*bk
    low=-6.5*S(t,14.4,17.4)*(1-S(t,20.3,24.))*np.exp(-((x*x+y*y)/95.**2))*(1-fr)
    top=np.clip(h/19.,0,1);thr=5.5*top**3*np.exp(-(s/7.)**2)
    foam=np.clip((top-.70)/.22,0,1)*np.exp(-np.clip(np.abs(s-1)-2,0,None)/7.)+.55*top**2*np.exp(-np.clip(s-1,0,None)/6.)*(s>0)
    return h+low,thr,foam,top*np.exp(-(s/6.)**2)
def sea(G,t):
    x,y,h,f,n=G;P=base(x,y,h,t,KX,KY,K,w,AMP,PH)
    jx=P[:,0].reshape(n,n);jy=P[:,1].reshape(n,n);ax=x.reshape(n,n)[:,0];ay=y.reshape(n,n)[0]
    J=np.gradient(jx,ax,axis=0)*np.gradient(jy,ay,axis=1)-np.gradient(jx,ay,axis=1)*np.gradient(jy,ax,axis=0)
    fo=np.clip((.62-J.ravel())/.45,0,1);fo=np.maximum(fo,.65*np.clip((P[:,2]-1.7)/2.2,0,1))
    H,thr,fr,gl=rogue(x,y,t);k=1-.45*np.clip(H/18,0,1)
    m=np.flatnonzero((np.abs(H)>.8)&(np.hypot(x,y)<130))      # the giant wave is torn, streaked and lumpy, not a smooth wall
    if len(m):
        X,Y=x[m],y[m];s=X*DX+Y*DY;l=-X*DY+Y*DX;u=np.clip(H[m]/16,0,1);q=SPEED*(t-IMP)
        a=fbmv(np.stack([l*.16,(s-q*.35)*.10,0*l+t*.5],1),4);b=fbmv(np.stack([l*.55,(s-q*.55)*.30,0*l+t*1.1],1),4);c=fbmv(np.stack([l*1.3,(s-q*.55)*.22+H[m]*.10,0*l+t*.9],1),4)
        H[m]+=u*(3.4*a+1.3*b);thr[m]*=1+1.6*a+.9*b
        fr[m]=np.clip(fr[m]*(.55+1.9*np.clip(c+.35,0,1.2))+u*np.clip(c*2.6-.42,0,.75),0,1.2)
    H=H-8.*S(t,21.70,21.93)*(1-S(t,23.6,26.))*np.exp(-(np.hypot(x,y)/30.)**2)      # drops clear of the walkway while the head is still under
    P[:,2]=Z0+P[:,2]*k+H;P[:,0]+=DX*thr;P[:,1]+=DY*thr
    return P,np.stack([np.clip(fo+fr,0,1.3),gl],1)
def level(x,y,t):
    """approx. water height at a point (used to decide when the head is under)"""
    X=np.array([x-DX*0.]);Y=np.array([y]);return Z0+rogue(X,Y,t)[0][0]
if __name__=='__main__':
    G=grid();a=sea(G,0.)[0];b=sea(G,40.)[0];print('boucle',np.abs(a-b).max(),'hauteur std',(a[:,2]).std(),a[:,2].min(),a[:,2].max())
    for t in np.arange(15,25,.5): print(t,round(level(0,0,t),1),end=' | ')
