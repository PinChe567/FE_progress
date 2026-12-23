"""Common summaries and fly-level statistics. Quantities are in degrees, seconds and mm."""
import sys,os,json,math,itertools
from pathlib import Path
for k in ['MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
import numpy as np
import warnings
warnings.filterwarnings('ignore',category=RuntimeWarning)
here=Path(__file__).resolve().parent
p=here.parent if (here.parent/'report_paths.py').exists()else Path('20261223/analysis').resolve()
cache=here/'outputs' if (here/'outputs').is_dir() else p/'_final'
out=here/'results'
pics=here/'pics';pics.mkdir(exist_ok=True)
read=lambda a:json.loads(a.read_text('utf-8-sig'))
groups=read(cache/'chartdata.json')['groups']
tags=['light','dark-front','dark-back','random-front','random-back']
avg=lambda a,axis=0:np.nanmean(a,axis=axis)
se=lambda a:np.nanstd(a,axis=0,ddof=1)/np.sqrt(np.sum(np.isfinite(a),0))
def wrap(a):return (a+180)%360-180
def circ(a):return np.exp(1j*np.deg2rad(a))
def get(tag,ctl=False):
 source=('black' if tag=='light'else 'bright')if ctl else tag
 members=groups[source]
 ds=[dict(np.load(out/(('black' if source=='black'else tag)+'_'+k+'.npz')))for k in members]
 z={k:np.stack([d[k]for d in ds])for k in ds[0]}
 z.update(ids=members,tag=tag,ctl=ctl,back=tag.endswith('back'),color=('#566880' if ctl else '#b3532b' if tag.endswith('back')else '#116c9a' if tag=='light'else '#067965'))
 return z
def pair(tag):return [get(tag,i) for i in (False,True)]
def exact(a):
 y=np.asarray(a);y=y[np.isfinite(y)]
 if len(y)<2:return np.nan
 return np.mean(np.abs(np.array(list(itertools.product([-1,1],repeat=len(y))))@y)>=abs(y.sum())-1e-9)
from functools import lru_cache
@lru_cache(maxsize=40)
def weights(n,m):
 idx=np.array(list(itertools.combinations(range(n+m),n)))
 w=np.full((len(idx),n+m),-1./m)
 w[np.arange(len(idx))[:,None],idx]=1./n
 return w
def perm(a,b):
 y=np.r_[a,b];d=abs(np.mean(a)-np.mean(b))
 return np.mean(abs(weights(len(a),len(b))@y)>=d-1e-10)
def endpoints(raw):
 # The single bright-bar outcome and the four related dark-bar comparisons.
 return np.r_[raw[0],holm(raw[1:])]
def holm(p):
 p=np.array(p);o=np.argsort(p);ans=np.empty_like(p,dtype=float);ans[o]=np.minimum(1,np.maximum.accumulate(p[o]*np.arange(len(p),0,-1)));return ans
def star(p):return '***'if p<.001 else '**'if p<.01 else '*'if p<.05 else 'ns'
def openloop(q):
 d=read(cache/'revision20'/(q+'_stats.json'));flies=d['flies']
 w=np.stack([f['segments']for f in flies]);vel=w[:,:,2];yaw=w[:,:,4]-w[:,:,7]
 r=np.array([np.corrcoef(x,y)[0,1]for x,y in zip(vel,yaw)])
 half=[];curve=[];vs=np.unique(vel)
 for x,y in zip(vel,yaw):
  a=x.reshape(3,24);b=y.reshape(3,24)
  half.append([.5*(l[i>0].mean()-l[i<0].mean())for i,l in zip(a,b)])
  curve.append([y[x==speed].mean()for speed in vs])
 return dict(ids=[f['id']for f in flies],r=r,h=np.array(half),x=vs,y=np.array(curve),vel=vel,yaw=yaw,raw=w[:,:,4])
def score(a):
 if a['tag']=='light':return a['m'][:,0,1,0]
 return avg(a['target'][:,:,0],1)
def endtarget(d):
 # Region time is calculated on the raw trajectory for each trial, then averaged within fly.
 return d['bw'][:,:,0,0]
def df(d):return avg(d['sherr'][:,:,5:]-d['err'][:,:,5:],(1,2))
if __name__=='__main__':
 for tag in tags:
  a,b=pair(tag)
  for d in [a,b]:
   print(tag,d['ids'],np.round(avg(d['m'][:,:,[0,1],0]),3).tolist(),np.round(avg(d['r15']),2),'scores',np.round(score(d),3),'raw BW',np.round(avg(endtarget(d)),1))
   if tag!='light':print('target',np.round(avg(d['target'],(0,1)),2))
   if tag.startswith('random'):print('DF Δ',np.round(df(d),2))
  print('p',perm(score(a),score(b)))
  if tag=='light':
   print('within',exact(score(a)-a['m'][:,1,1,0]),'W',avg(a['w'][:,:,:,0],(0,1)),avg(b['w'][:,:,:,0],(0,1)))
 for q in ['yg','sw']:
  o=openloop(q);print(q,avg(o['r']),avg(o['h']),np.sum(o['h']>0),exact(o['r']),exact(avg(o['h'],1)))
