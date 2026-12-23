"""Local linear LOWESS, one pass, no delta. Only the sorted k-neighbour window is traversed."""
import numpy as np
from numba import njit

@njit(cache=True)
def local_linear(x,y,k):
    out=y.copy()
    w=np.empty(k)
    left=0
    for i,u in enumerate(x):
        while left+k<len(x) and u>(x[left]+x[left+k])*.5:
            left+=1
        radius=max(u-x[left],x[left+k-1]-u)
        if radius<=0:continue
        total=0.
        for j in range(k):
            d=abs(x[left+j]-u)/radius
            r=1.-d*d*d
            w[j]=r*r*r
            total+=w[j]
        if total<=0:continue
        xm=0.
        for j in range(k):
            w[j]/=total
            xm+=w[j]*x[left+j]
        v=0.
        for j in range(k):
            a=x[left+j]-xm
            v+=w[j]*a*a
        v=max(v,1.e-12)
        pred=0.
        for j in range(k):
            pred+=w[j]*(1.+(u-xm)*(x[left+j]-xm)/v)*y[left+j]
        out[i]=pred
    return out

def install(traj):
    if getattr(traj._lw,'fast',False):return
    original=traj._lw
    def smooth(x,y):
        n=len(x)
        if n<5 or not np.isfinite(y).all() or not np.all(np.diff(x)>0):return original(x,y)
        frac=min(1.,max(5/n,traj.SPAN_S/(x[-1]-x[0])))
        return local_linear(np.ascontiguousarray(x,dtype=float),np.ascontiguousarray(y,dtype=float),min(n,int(frac*n+1.e-10)))
    smooth.fast=True
    traj._lw=smooth
