from pathlib import Path
import sys,os,re,json,pickle,warnings
for k in ['MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
here=Path(__file__).resolve().parent
p=here.parent if (here.parent/'report_paths.py').exists() else Path('20261223/analysis').resolve()
sys.path.insert(0,str(p));cache=here/'outputs' if (here/'outputs').is_dir() else p/'_final'
from report_paths import subject,ALL_SUBJECTS
if (here/'new.json').exists():ALL_SUBJECTS.update(json.loads((here/'new.json').read_text()))
from quality import traj,omega
from sector_stats import shuffle
from all_trials import stability
from light_compare import read_trial
from light_preference import peak_bearing,angle_bin,relative
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore',category=RuntimeWarning)
out=here/'results';out.mkdir(exist_ok=True)
prior=here/'outputs'
read=lambda a:json.loads(a.read_text('utf-8-sig'))
groups=read(cache/'chartdata.json')['groups']
wrap=lambda a:(a+180)%360-180
def circ(a):return np.exp(1j*np.deg2rad(a))
def avg(a,dim=0):return np.nanmean(a,axis=dim)
def histogram(a,w,m=36,center=False):
 j=((a+180+(180/m if center else 0))%360*m/360).astype(int).clip(0,m-1)
 return np.bincount(j,weights=w,minlength=m)*100/w.sum()
def cut(a,l,u):return traj.clip_weights(a['t'],a['dt'],l,u)
def measures(a,w):
 v=circ(a['angle']);wa=w*a['walk']
 z=np.sum(v*w)/w.sum();y=np.sum(v*wa)/wa.sum()if wa.sum()>0 else np.nan
 return np.array([abs(z),abs(y),abs(np.sum(v*v*w)/w.sum()),100*wa.sum()/w.sum(),w@a['speed']/w.sum(),np.angle(z,deg=True),np.angle(y,deg=True),w@np.abs(a['omega'])/w.sum()])
def basic(d,num,anchor):
 q=traj.state(d,num,False,0.)
 idx=np.searchsorted(d.time_s.to_numpy(),q['t'])
 xx=d.x_mm.to_numpy()[idx];yy=d.y_mm.to_numpy()[idx];phi=np.deg2rad(d.z_az_deg.to_numpy()[idx])
 return dict(t=q['t']-anchor,dt=q['dt'],angle=q['bar'],raw=q['bar_raw'],vf=q['vf'],speed=q['speed'],walk=q['walk'],seg=q['seg'],dx=xx*np.cos(phi)-yy*np.sin(phi),dy=xx*np.sin(phi)+yy*np.cos(phi),lat=xx,fw=yy,omega=omega(q))
def resample(a,zero,n,off=0):
 clock=(np.arange(n*50)+.5)*.02;t=a['t']+zero
 j=np.searchsorted(t,clock).clip(1,len(t)-1);l=j-1
 valid=(clock>=t[l])&(clock<=t[j])&(a['seg'][l]==a['seg'][j])&(t[j]-t[l]<=.05)
 frac=(clock-t[l])/(t[j]-t[l]);vf=a['vf'][l]+frac*(a['vf'][j]-a['vf'][l])
 theta=wrap(a['raw'][l]+frac*wrap(a['raw'][j]-a['raw'][l])+off)
 theta[~valid]=np.nan
 mask=valid&(vf>=.5);vec=np.where(mask,circ(theta),0j)
 def series(x):
  c=np.r_[0,np.cumsum(x)];return (c[750:]-c[:-750])[::50]
 counts=series(mask);points=series(vec)/np.maximum(1,counts);points[counts==0]=np.nan
 return points,theta
def align(a,lo,n,pk):
 w=cut(a,lo,lo+n)
 if pk is None:pk=peak_bearing(a['angle'],w)
 rel=relative(a['angle'],pk);ix=angle_bin(rel);d=circ(pk)
 xy=[0j];pos=0j;hrs=[];vec=[]
 for j in range(2*n):
  weight=cut(a,lo+j/2,lo+(j+1)/2)
  mask=weight>0;fraction=weight[mask]/a['dt'][mask]
  pos+=d*(fraction@(a['dx'][mask]+1j*a['dy'][mask]))
  xy.append(pos if weight.sum()>=.45 and len(np.unique(a['seg'][mask]))==1 else np.nan+1j*np.nan)
  if j%2:
   wt=weight+prev
   if wt.sum()>=.9:
    hrs.append(np.bincount(ix,weights=wt,minlength=36)*100/wt.sum());vec.append(circ(rel[wt>0])@wt[wt>0]/wt.sum())
   else:hrs.append(np.full(36,np.nan));vec.append(np.nan+1j*np.nan)
  prev=weight
 h=np.histogram2d(a['speed'],ix,bins=(np.arange(31),np.arange(37)),weights=w)[0]
 return np.asarray(xy),np.asarray(vec),np.array(hrs).T,h*100/h.sum(),pk
def top(v,w):
 if not len(v) or w.sum()==0:return np.array([np.nan]*3)
 i=np.argsort(-v);t=np.cumsum(w[i]);s=t[-1]
 return [np.dot(v[i],np.clip(q*s-t+w[i],0,w[i]))/(q*s)for q in [1,.5,.2]]
def get_features(k):
 dest=out/(k+'.pkl')
 if dest.exists():return
 files=sorted(subject(k).glob('*trial_??.csv'));assert len(files)==10
 cached=(prior/(k+'.pkl')).exists()
 traces=pickle.load((prior/(k+'.pkl')).open('rb'))if cached else []
 light=k in groups['light']+groups['black']+['L01']
 random=k in groups['random-front']+groups['random-back']
 blank=k in groups['bright']
 sessions=[]
 for j,file in enumerate(files):
  d=pd.read_csv(file)
  beg,end=[d.time_s[d.state==s].iloc[0] for s in (1,2)]
  if not cached:traces.append([basic(d,s,anchor)for s,anchor in [(1,beg),(2,end)]])
  a,b=traces[j];L=end-beg;initial=float(d.initial_bar_angle_deg.iat[0])if random else 0.
  D={'initial':initial};phases=[a,b]
  pts,theta=resample(a,beg-3,60);pts2,theta2=resample(b,end-63,20)
  D['vectors']=np.r_[pts,pts2]
  D['theta']=theta
  D['w']=np.array([measures(a,cut(a,L+q,L+q+20))for q in (-60,-40,-20)]+[measures(b,cut(b,0,20))])
  D['all']=np.stack([measures(q,q['dt'])for q in phases])
  D['first']=np.stack([measures(q,cut(q,0,min(20,b['t'][-1])))for q in phases])
  D['ten']=np.array([measures(a,cut(a,L+i,L+i+10))if i<0 else measures(b,cut(b,i,i+10))for i in range(-60,20,10)])
  raw=read_trial(file)
  D['sc']=np.array([[[raw[mode][s][key]for key in ('R','angle','Rwalk','walkAngle','walk')]for s in ('on','off')]for mode in ('matched','full')],float)
  prof=[]
  for index,(q,length) in enumerate([(a,60),(b,20)]):
   ix=(d.state.to_numpy()==index+1);t=d.time_s.to_numpy()[ix]-(3 if not index else 63);dt=d.delta_time_s.to_numpy()[ix]
   ok=(dt>0)&(dt<=.05)
   speed=np.hypot(d.x_mm.to_numpy()[ix],d.y_mm.to_numpy()[ix]);turn=abs(d.z_deg.to_numpy()[ix])
   for sec in range(length):
    use=ok&(t>=sec)&(t<sec+1)
    w0=cut(q,sec+(3-beg if not index else 63-end),sec+1+(3-beg if not index else 63-end))
    prof.append([speed[use].sum()/dt[use].sum(),turn[use].sum()/dt[use].sum(),w0@q['speed']/w0.sum(),w0@abs(q['omega'])/w0.sum()])
  D['prof']=np.array(prof)
  if light:
   def stab(q,lo,n):
    result=stability(dict(t=q['t'],dt=q['dt'],bar=q['angle']),lo,n)
    return [result['score'],result['drift']]
   D['cv']=np.array([stab(a,0,60),stab(a,L-20,20),stab(b,0,20)])
   peak=None
   for i,(q,l,n)in enumerate([(a,L-60,60),(a,L-20,20),(b,0,20),(b,0,20)]):
    xx,ang,dens,hs,peak0=align(q,l,n,peak if i==3 else None)
    if i==1:peak=peak0
    for name,obj in zip(['xy','ang','dens','sp'],[xx,ang,dens,hs]):D[name+str(i)]=obj
  else:
   # Store raw step arrays for the two coordinate systems. Time origin is the first state-1 or state-2 frame.
   D['ph']=[]
   for num,q in enumerate(phases):
    y=abs(q['omega']);speed=q['speed'];step=np.rad2deg(np.arctan2(q['lat'],q['fw']))
    ratio=np.divide(speed,y,out=np.full_like(speed,np.nan),where=y>1e-6)
    D['ph'].append(np.array([q['dt'],q['angle'],step,speed,y,ratio,q['fw'],q['walk'],cut(q,0,20),q['raw']]))
   a0=a['t'];g=(np.arange(400)+.5)/20
   rr=np.searchsorted(a0,g).clip(1,len(a0)-1);ll=rr-1
   take=(a0[ll]<=g)&(g<=a0[rr])&(a['seg'][ll]==a['seg'][rr]);ll,rr=ll[take],rr[take]
   D['hz']=wrap(a['raw'][ll]+(g[take]-a0[ll])/(a0[rr]-a0[ll])*wrap(a['raw'][rr]-a['raw'][ll]))
   if blank:
    for tag in ['dark-front','dark-back','random-front','random-back']:
     shifts=[read(cache/(m+'_two_sectors.json'))['trials'][j]['start']for m in groups[tag]] if tag.startswith('random')else [0]
     for offset in shifts:
      sk='null'+str(offset)
      if sk in D:continue
      z=shuffle(dict(t=a['t'],dt=a['dt'],bar=wrap(a['angle']+offset)),int(ALL_SUBJECTS[k]['date'])*10000+int(ALL_SUBJECTS[k]['test'])*100+j+1)
      D[sk]=100*z.mean(1)
  sessions.append(D)
 speed=[]
 for num in [0,1]:
  series=[q[num]for q in traces];parts=[]
  for a in series:
   dt=a['dt'];walk=a['walk'];yaw=abs(a['omega']);turn=traj.bouts(yaw>20,dt,a['seg'],.1)
   parts.append([(a['vf'][walk],dt[walk]),(yaw[turn],dt[turn]),(a['speed'],dt),(yaw,dt)])
  speed.append([top(*[np.concatenate([row[j][i]for row in parts])for i in (0,1)])for j in range(4)])
 with dest.open('wb')as ff:pickle.dump((sessions,np.array(speed)),ff,protocol=5)
 print('done',k,flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 keys=sum([groups[g]for g in ['bright','black','light','dark-front','dark-back','random-front','random-back']],[])
 with ProcessPoolExecutor(4)as pool:list(pool.map(get_features,sys.argv[1:] or keys))
