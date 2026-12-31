import numpy as np, numba as nb
from math import floor
@nb.njit(inline='always')
def h(i,j,k):
    n=(i*374761393+j*668265263+k*2147483647)&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff
    return ((n^(n>>16))&0xffff)/32767.5-1.0
@nb.njit
def vn(x,y,z):
    i=int(floor(x));j=int(floor(y));k=int(floor(z));x-=i;y-=j;z-=k
    x=x*x*x*(x*(x*6-15)+10);y=y*y*y*(y*(y*6-15)+10);z=z*z*z*(z*(z*6-15)+10)
    a=h(i,j,k)*(1-x)+h(i+1,j,k)*x;b=h(i,j+1,k)*(1-x)+h(i+1,j+1,k)*x
    c=h(i,j,k+1)*(1-x)+h(i+1,j,k+1)*x;d=h(i,j+1,k+1)*(1-x)+h(i+1,j+1,k+1)*x
    return (a*(1-y)+b*y)*(1-z)+(c*(1-y)+d*y)*z
@nb.njit
def fbm(x,y,z,o):
    s=0.;a=.5
    for q in range(o):
        s+=a*vn(x,y,z);a*=.5
        x,y,z=1.6*x+1.2*y+3.1,-1.2*x+1.6*y+7.7,z*2.03+5.3
    return s
@nb.njit
def billow(x,y,z,o):
    s=0.;a=.5
    for q in range(o):
        s+=a*(2.6*abs(vn(x,y,z))-.75);a*=.5
        x,y,z=1.6*x+1.2*y+3.1,-1.2*x+1.6*y+7.7,z*2.03+5.3
    return s
@nb.njit(parallel=True)
def fbmv(p,o):
    r=np.empty(len(p))
    for i in nb.prange(len(p)): r[i]=fbm(p[i,0],p[i,1],p[i,2],o)
    return r
