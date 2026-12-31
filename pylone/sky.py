import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, numba as nb, sys
from math import *
from nz import fbm,billow,vn
from PIL import Image
W=int(sys.argv[1]);H=W//2
LP=np.array([[-1150.,1650.,230.],[1250.,1500.,280.],[-500.,900.,-560.]])
@nb.njit
def dens(x,y,z,o):
    r=sqrt(x*x+y*y)
    top=-420+620*max(0.,fbm(x/1500+9.3,y/1500+2.1,.5,2)+.12)*min(1.,r/2200)+ 60*fbm(x/500,y/500,3.3,2)
    for q in range(2):   # storm towers around the lightning cells
        dx=x-LP[q,0];dy=y-LP[q,1];top+=950*exp(-(dx*dx+dy*dy)/(2*620.**2))
    b=(top-z)/210.
    if b<-1.6: return 0.
    b=min(b,1.2)
    d=b+2.3*billow(x/420,y/420,z/360,o)-.35
    return min(max(d*1.6,0.),1.)
@nb.njit(parallel=True)
def go(W,H):
    out=np.zeros((H,W,7),np.float32);S=.05
    M=(-.80,-.30,.52)
    for j in nb.prange(H):
        el=(.5-(j+.5)/H)*pi
        for i in range(W):
            th=((i+.5)/W-.5)*2*pi
            dx=-cos(th)*cos(el);dy=sin(th)*cos(el);dz=sin(el)
            T=1.;C0=0.;C1=0.;C2=0.;G0=0.;G1=0.;G2=0.
            if dz<.55:
                t=60.+40*h01(i,j)
                while t<15000 and T>.02:
                    st=max(14.,t*.014)
                    x=dx*t;y=dy*t;z=dz*t
                    if z>1300 and dz>0: break
                    if z<-900: break
                    d=dens(x,y,z,6)
                    if d>0.01:
                        od=0.
                        for q in range(4):
                            s=25.*(1.9**q); od+=dens(x+M[0]*s,y+M[1]*s,z+M[2]*s,3)*s
                        li=.75*exp(-od*S*.42)+.25*exp(-od*S*.06)
                        am=(.25+.75*min(1.,max(0.,(z+700)/900)))*(1.25-d)
                        fog=exp(-t/6500)
                        a=1-exp(-d*S*st); w=T*a
                        C0+=w*fog*li; C1+=w*fog*am; C2+=w*(1-fog)
                        for q in range(3):
                            ex=LP[q,0]-x;ey=LP[q,1]-y;ez=LP[q,2]-z;r=sqrt(ex*ex+ey*ey+ez*ez)+1
                            o2=0.
                            for m in range(2):
                                s=30.+70*m; o2+=dens(x+ex/r*s,y+ey/r*s,z+ez/r*s,3)*60
                            g=w*fog*(.25+.75*exp(-o2*S*.5))*exp(-r/650.)*5./(1+(r/430.)**2)
                            if q==0:G0+=g
                            elif q==1:G1+=g
                            else:G2+=g
                        T*=1-a
                    t+=st if d>0.01 else st*1.5
            out[j,i]=(C0,C1,C2,T,G0,G1,G2)
    return out
@nb.njit
def h01(i,j): return (vn(i*1.37+.5,j*1.91+.5,.5)+1)*.5
o=go(W,H)
el=(.5-(np.arange(H)+.5)/H)*pi; th=((np.arange(W)+.5)/W-.5)*2*pi
E_,T_=np.meshgrid(el,th,indexing='ij');X=-np.cos(T_)*np.cos(E_);Y=np.sin(T_)*np.cos(E_);Z=np.sin(E_)
from nz import fbmv
hi=np.maximum(Z,.02)+.12
ov=fbmv(np.stack([X/hi*1.3,Y/hi*1.3,0*X+4],-1).reshape(-1,3),6).reshape(H,W)
az=np.arctan2(X,Y)   # 0 = facing ladder, + = right
def c(*a): return np.array(a,float)
sky=c(.010,.016,.034)*(1+.9*np.clip(ov+.25,0,1))[...,None]*(1+1.2*np.exp(-np.clip(Z,0,1)*5))[...,None]
st=fbmv(np.stack([az*3,Z*60,0*X],-1).reshape(-1,3),4).reshape(H,W)
glow=np.exp(-((az-1.0)/.42)**2)*np.exp(-((Z-.035)/.045)**2)*np.clip(.55+1.6*st,0,1.6)
sky+=glow[...,None]*c(.42,.13,.035)
haze=c(.012,.018,.036)+ (np.exp(-((az-1.0)/.5)**2)[...,None])*c(.05,.018,.006)
img=o[...,0:1]*c(.050,.068,.112)+o[...,1:2]*c(.012,.018,.035)+o[...,2:3]*haze+o[...,3:4]*sky
np.save('sky_%d.npy'%W,np.concatenate([img,o[...,4:7]],-1).astype(np.float32))
tm=lambda a:(np.clip(1-np.exp(-a*4),0,1)**(1/2.2)*255).astype('uint8')
v=np.concatenate([tm(img),tm(img+o[...,4:7].sum(-1,keepdims=True)*c(.75,.75,1.))],0)
Image.fromarray(v).resize((1400,1400)).save('sky.png')
