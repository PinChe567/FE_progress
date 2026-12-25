"""Update selected cross-fly analyses and standardise report heatmaps. Run from 20261223/analysis."""
from pathlib import Path
import sys,os,re,json,itertools,math,html as h,io,base64
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[name]='1'
here=Path(__file__).resolve().parent
p=here if (here/'report_paths.py').exists() else Path('20261223/analysis').resolve()
sys.path.insert(0,str(p))
cache=p/'_final'
stage=cache/'revision20' if p==here else here
stage.mkdir(exist_ok=True)
import numpy as np
from peak_grid import density as kde
import grid_response as gr
from dark_groups import MEMBERS
from scipy.ndimage import gaussian_filter1d
from matplotlib.ticker import MaxNLocator
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image
from lxml import html
ids0={'yg':'A02 A03 C01 E01 E02 E03 E04 I04'.split(),'sw':'I02 I08 J05 J06 J07 J08 L03 L11'.split()}
def quadratic_top(values):
 # Estimate a single baseline per fly. The fit is restricted to the connected
 # 80%-of-maximum region around the highest peak, without pooling distinct modes.
 y=np.hstack(values)
 x=np.arange(np.floor(y.min())-100,np.ceil(y.max())+100,.025)
 curve,mode,_,_=kde(values,x,.025)
 i=int(curve.argmax());h=float(curve[i]);low=i;high=i
 while low>0 and curve[low-1]>=.8*h:low-=1
 while high+1<len(x) and curve[high+1]>=.8*h:high+=1
 if high-low<2:raise ValueError('Insufficient points on peak')
 span=slice(low,high+1)
 a,b,c=np.polyfit(x[span]-mode,curve[span],2)
 v=mode-b/(2*a) if a<0 else np.nan
 if not (x[low]<=v<=x[high]):raise ValueError('No concave vertex on peak')
 coeff=[a,2*a*(v-mode)+b,np.polyval([a,b,c],v-mode)]
 residual=-coeff[1]/(2*coeff[0])
 return x,curve,float(v),dict(walking=float(v),window=[float(x[low]),float(x[high])],height=float(coeff[2]),curvature=float(a),post=float(residual))
def peak_data(name):
 forward_samples=dict(np.load(stage/'forward_samples.npz'))
 flies=[]; waves=[];oi=[];table=[];traces=[];B=[];groups=[]
 sp=gr.SPEEDS;tl=np.linspace(-1,5,121)
 def stat(gs):
  return np.array([[[*gr.coefficients(x,v),gr.corr(x,v)**2] for v in (y,c)] for x,y,c,a in [np.hstack(s)for s in zip(*gs)]])
 for k in ids0[name]:
  records=[dict(np.load(cache/f'{k}-{i}.npz'))for i in (1,2,3)]
  combined=np.concatenate([a['static'] for a in records])
  raw=[forward_samples[k+str(j)] for j in (1,2,3)]
  all_forward=np.hstack(raw)
  axis,curve,base,fitted=quadratic_top(raw)
  peakval=fitted['height'];zero=fitted['post']
  assert abs(zero)<.00001
  e=np.vstack([gr.epochs(a,j) for j,a in enumerate(records,1)])
  assert e.shape==(72,7) and np.allclose(np.sort(e[:,2]),np.repeat(sp,6))
  x,y,acc=np.hstack([r['frame'] for r in records]); assert not (x==0).any()
  q95=np.percentile(abs(y),95);fast=abs(y)>q95
  tr=np.repeat([1,2,3],[r['frame'].shape[1] for r in records])
  frame=np.stack([x,y,acc,np.full(len(x),base),fast,tr])
  rowoi=[];dynam=[];ee=[];bm=[];runs=[]
  for j,r in enumerate(records,1):
   b,t,v,w,speed=[r[m] for m in ('block','rel','yaw','dt','sv')]
   signed=np.sign(speed);a=[]
   for sub in (t<.5,t>=1):
    use=(abs(speed)==36)&sub
    rot=(v[use]-base)*w[use]
    assert abs(rot).sum()>0 and len(np.unique(b[use]))==4
    a.append((rot*signed[use]).sum()/abs(rot).sum())
   rowoi.append(a)
   a=[];rows=e[e[:,0]==j]
   for it,rec in enumerate(rows):
    idx=2*(it+1);sel=(b==idx)|(b==idx-1)
    tt=t[sel]-5*(b[sel]==idx-1)
    wave=np.interp(tl,tt,v[sel])
    dynam.append([rec[2],wave,np.gradient(gaussian_filter1d(wave,1.5),tl)])
    a.append((wave[-1]-wave[20])/5)
   ee.append([rows[:,2],rows[:,4],np.array(a)])
   bm.append([(rows[rows[:,2]==s,4].mean()-rows[rows[:,2]==-s,4].mean())/2 for s in sp[6:]])
   sv,fv,step,idx=r['runs'];runs.extend(zip(*[np.split(a,np.flatnonzero(np.diff(idx)!=1)+1)for a in (sv,fv,step)]))
  oi.append(np.mean(rowoi,axis=0));B.append(bm)
  traces.append([np.mean([[a[1],a[2]]for a in dynam if a[0]==s],axis=0) for s in sp])
  x1,y1,a1=np.hstack(ee);ep=np.stack([x1,y1,y1-base,a1]);fr=np.stack([x,y,y-base,acc])
  groups.append([ep,fr,fr[:,fast]])
  wv=np.concatenate([a['waves']for a in records]);freq=np.hstack([a['speeds']for a in records])
  wave=np.stack([wv[freq==s].mean(0) for s in sp])
  item=dict(id=k,segments=np.column_stack([e,np.full(72,base)]),frame=frame,fixed=np.stack([combined,np.full(len(combined),base)]),base=base,lag=gr.lag_curve(runs),wave=wave)
  flies.append(item)
  print(k,'static n',len(combined),'old',round(e[:,3].mean(),3),'mode',round(base,3),'zero',round(zero,6),'oi',np.round(oi[-1],3),flush=True)
  waves.append((axis,curve,base,peakval,zero))
 pooled=dict(id='pool',frame=np.hstack([f['frame']for f in flies]),fixed=np.hstack([f['fixed']for f in flies]),segments=np.vstack([f['segments']for f in flies]),base=np.mean([v['base']for v in flies]))
 x,y,acc,offs,*_=pooled['frame'];ye=np.histogram_bin_edges(np.r_[y,y-offs],bins=50);ae=np.histogram_bin_edges(acc,bins=50)
 pool=gr.describe(pooled,ye,ae)
 desc=[dict(gr.describe(f,ye,ae),segments=f['segments'],lag=f['lag'])for f in flies]
 for j in (0,1):
  pool['pair'][j]['stacked']=gr.fit_stacked([d['pair'][j]['fit']for d in desc])
 equal=dict(wave=np.mean([f['wave']for f in flies],axis=0),pair=[gr.mean_tree([d['pair'][j]for d in desc])for j in (0,1)])
 data=dict(flies=desc,pool=pool,equal=equal,speeds=sp,ye=ye,ae=ae,lags=gr.LAGS,times=gr.TIMES)
 pf=stat(groups);each=np.array([stat([f])for f in groups]);N=len(groups)
 jk=np.array([stat(groups[:i]+groups[i+1:])for i in range(N)])
 se=np.sqrt((N-1)/N*((jk-jk.mean(0))**2).sum(axis=0))
 tables=[];aggregate=[]
 for row in [0,1]:
  def means(a):return np.stack([a[1:,a[0]==s].mean(axis=1) for s in sp],axis=1)
  tables.append([means(g[row]) for g in groups]);aggregate.append(means(np.hstack([g[row]for g in groups])))
 lim=120 if max(abs(item[2])for item in waves)>54 else 80
 z=np.linspace(-lim,lim,int(lim*25)+1)
 dens=np.array([[np.interp(z+b*base,ax,curve)for ax,curve,base,mx,v in waves]for b in (0,1)])
 assert max(abs(v[-1])for v in waves)<1e-6
 np.savez_compressed(stage/(name+'_calc.npz'),B=B,oi=oi,traces=traces,tl=tl,each=each,se=se,pool=pf,table=tables,aggregate=aggregate,z=z,density=dens,post=[v[-1]for v in waves])
 (stage/(name+'_stats.json')).write_text(json.dumps(gr.clean(data),default=lambda x:x.tolist(),allow_nan=False),'utf8')
 print('done',name,lim, np.mean(oi,0),flush=True)

def walking_check():
 forward_samples={}
 import pandas as pd
 from quality import traj
 from report_paths import subject
 out={}
 for k in ids0['yg']+ids0['sw']+['I01']:
  trials=[];allv=[];nb=[];tot=[]
  for j,file in enumerate(sorted(subject(k).glob('*_trial_??.csv')),1):
   d=traj.load(file)
   q=traj.state(d,1,False,0.)
   plan=pd.read_csv(file.with_name(file.stem+'_schedule.csv'))
   dt=d.time_s.diff().fillna(.016).replace(0,.016)
   win=max(1,round(1/dt.median()))
   head=pd.Series(np.rad2deg(np.unwrap(np.deg2rad(d.z_az_deg))))
   yaw=(head.diff()/dt).rolling(win,center=True,min_periods=1).mean()
   sv=2.25*d.sti_speed*d.sti_dir.where(d.sti_dir.isin([-1,1]),0)
   st=((d.state==1)&d.segment_idx.isin(plan.segment_idx.iloc[1::2])&d.z_deg.notna()&yaw.notna()&sv.notna()).to_numpy()
   with np.load(cache/f'{k}-{j}.npz') as z:
    np.testing.assert_allclose(yaw[st].to_numpy(),z['static'],atol=1.e-6)
    np.testing.assert_allclose(q['dt'],z['dt'],atol=1.e-6)
   ix=np.searchsorted(d.time_s.to_numpy(),q['t'])
   assert (d.time_s.to_numpy()[ix]==q['t']).all()
   mask=st[ix]&(q['vf']>=.5)
   trials.append(yaw.to_numpy()[ix[mask]])
   assert len(trials[-1])>1
   forward_samples[k+str(j)]=trials[-1]
   allv.append(yaw.to_numpy()[st])
   nb.append(q['dt'][mask].sum());tot.append(q['dt'][st[ix]].sum())
  assert len(trials)==3
  def peak(ls):
   a=np.hstack(ls)
   return float(kde(ls,np.arange(np.floor(a.min())-100,np.ceil(a.max())+100,.025),.025)[1])
  out[k]=dict(**quadratic_top(trials)[3],all=peak(allv),fraction=sum(nb)/sum(tot))
  print(k,out[k],flush=True)
 (stage/'walking.json').write_text(json.dumps(out),'utf8')
 np.savez_compressed(stage/'forward_samples.npz',**forward_samples)
def cnt(n,t):return f'N = {n} · n = {t}'
def note(s):return '<p class="rv-note">'+s+'</p>' if s else ''
def label(s):return '<div class="rv-sub">'+s+'</div>'
def row(items,n=2,css=''):
 return f'<div class="rv-row {css}" style="--rv-n:{n}">'+''.join(items)+'</div>'
def wrap(k,title,count,content,desc='',fold=False,anchor=''):
 if not anchor:anchor='rv-'+k.lower().replace('–','-').replace(' · ','-')
 top=f'<span class="rv-title"><b>{k}</b> {title}</span><span class="rv-n">{count}</span>'
 mid='<div class="rv-main">'+content+note(desc)+'</div>'
 if fold:return f'<details id="{anchor}" data-fig="{k}" class="rv-panel rv-fold"><summary>{top}</summary>{mid}</details>'
 return f'<section id="{anchor}" class="rv-panel" data-fig="{k}"><h4 class="rv-head">{top}</h4>{mid}</section>'
def tip(t):return f'<title>{h.escape(str(t))}</title>' if t else ''
ink='#1c4343';sea='#08796f';blue='#2666a5';rust='#af5729';plum='#9664a5';gray='#a0b2b3'
pal=['#11588e','#be6223','#008581','#754ea5','#509635','#b93763','#0189ba','#716a4d']
def fnum(v):return f'{v:.4g}'.replace('-','−') if abs(v)>1e-8 else '0'
def txt(x,y,v,size=12,color=ink,anchor='middle',bold=500,extra=''):
 return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" font-weight="{bold}" text-anchor="{anchor}" {extra}>{h.escape(str(v))}</text>'
def ln(x,y,u,v,c=gray,sw=1,dash='',op=1):
 dashstr=f' stroke-dasharray="{dash}"' if dash else ''
 return f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{u:.2f}" y2="{v:.2f}" stroke="{c}" stroke-width="{sw}" opacity="{op}"{dashstr}/>'
def dot(x,y,c,r=3,t='',op=1):
 return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{c}" stroke="white" stroke-width=".7" opacity="{op}">{tip(t)}</circle>'
def box(x,y,w,hg,c,t='',op=1):
 return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{hg:.2f}" fill="{c}" opacity="{op}">{tip(t)}</rect>'
def path(xs,ys,c,sw=1.4,op=1,t='',dash='',jump=1e9):
 s=[];cmd='M';prev=None
 for x,y in zip(xs,ys):
  if not np.isfinite(x+y):cmd='M';prev=None;continue
  if prev is not None and abs(prev-y)>jump:cmd='M'
  s.append(f'{cmd}{x:.2f},{y:.2f}');cmd='L';prev=y
 d=''.join(s);ss=f' stroke-dasharray="{dash}"' if dash else ''
 return f'<path fill="none" d="{d}" stroke="{c}" stroke-linejoin="round" stroke-linecap="round" opacity="{op}" stroke-width="{sw}"{ss}>{tip(t)}</path>'
def svg(w,hg,s,desc):
 return f'<svg class="rv-svg" viewBox="0 0 {w} {hg}" role="img" aria-label="{h.escape(desc,quote=True)}" xmlns="http://www.w3.org/2000/svg">{s}</svg>'
def card(head,pic,foot=''):
 return '<div class="rv-card"><h6>'+head+'</h6>'+pic+('<div class="rv-foot">'+foot+'</div>' if foot else '')+'</div>'
def ticks(a,b,n=4):
 return [v for v in MaxNLocator(nbins=n,min_n_ticks=3).tick_values(a,b) if a-1e-9<=v<=b+1e-9]
def extent(v,zero=True,pad=.12):
 a,b=np.nanmin(v),np.nanmax(v)
 if zero:a=min(0,a);b=max(0,b)
 d=(b-a or 1)*pad
 return (a-d if a else 0,b+d)
def se(a):return np.nanstd(a,axis=0,ddof=1)/np.sqrt(np.sum(np.isfinite(a),axis=0))
def avg(a):return np.asarray(np.ma.masked_invalid(np.asarray(a)).mean(axis=0).filled(np.nan)) if np.ndim(a)>1 else np.nanmean(a,axis=0)
def pv(a):
 a=np.array(a,float);a=a[np.isfinite(a)]
 return float(np.mean(abs(np.array(list(itertools.product([-1,1],repeat=len(a))))@a)>=abs(a.sum())-1e-10))
def holm(p):
 order=np.argsort(p);r=np.zeros(len(p));r[order]=np.minimum(1,np.maximum.accumulate(np.array(p)[order]*np.arange(len(p),0,-1)));return r
def star(p):return '***' if p<.001 else '**' if p<.01 else '*' if p<.05 else 'ns'
class Plot:
 number=0
 def __init__(self,xlim,ylim,xname,yname,xt=None,yt=None,W=380,H=262,top=20,left=66,bt=53,right=17):
  self.w=W;self.h=H;self.l=left;self.r=W-right;self.u=top;self.b=H-bt;self.labels=(xname,yname)
  x1,x2=xlim;y1,y2=ylim
  self.X=lambda v:self.l+(v-x1)/(x2-x1)*(self.r-self.l)
  self.Y=lambda v:self.b-(v-y1)/(y2-y1)*(self.b-self.u)
  self.bg='';self.fg='';self.g='';self.yl=ylim
  if xt is None:xt=ticks(x1,x2,5)
  if yt is None:yt=ticks(y1,y2)
  for z in yt:
   val,lab=z if isinstance(z,tuple) else (z,fnum(z));y=self.Y(val)
   self.bg+=ln(self.l,y,self.r,y,'#d9e3e1',.9)
   self.fg+=txt(self.l-7,y+4,lab,11.7,anchor='end')
  for z in xt:
   val,lab=z if isinstance(z,tuple) else (z,fnum(z));xx=self.X(val)
   self.fg+=ln(xx,self.b,xx,self.b+3)+txt(xx,self.b+17,lab,11.6)
  self.fg+=ln(self.l,self.u,self.l,self.b)+ln(self.l,self.b,self.r,self.b)
  if y1<0<y2:self.bg+=ln(self.l,self.Y(0),self.r,self.Y(0),'#92a7a2',1,'4 3')
  self.fg+=txt((self.l+self.r)/2,H-9,xname,13.2,bold=600,extra='data-axis="x"')
  self.fg+=txt(0,0,yname,12.8,bold=600,extra=f'data-axis="y" transform="translate(15 {(self.b+self.u)/2}) rotate(-90)"')
 def line(self,x,y,c=sea,width=1.5,op=1,t='',dash='',jump=1e9):
  self.g+=path(self.X(np.asarray(x)),self.Y(np.asarray(y)),c,width,op,t,dash,jump)
 def dots(self,x,y,c=sea,r=3,t='',op=1):
  for a,b in zip(x,y):
   if np.isfinite(b):self.g+=dot(self.X(a),self.Y(b),c,r,f'{t}  {b:.4g}',op)
 def err(self,x,y,e,c=ink):
  for a,b,d in zip(x,y,e):
   if not np.isfinite(d):continue
   xx=self.X(a);aa,bb=self.Y(b-d),self.Y(b+d)
   self.g+='<g>'+tip(f'{b:.4g} ± {d:.4g}')+ln(xx,aa,xx,bb,c,1.55)+ln(xx-4,aa,xx+4,aa,c,1.55)+ln(xx-4,bb,xx+4,bb,c,1.55)+'</g>'
 def bracket(self,lo,hi,p,lev=0):
  u,v=self.X(lo),self.X(hi);y=self.u-9-lev*21
  self.fg+='<g>'+tip(f'p = {p:.6g}')+ln(u,y,v,y,ink,1.3)+ln(u,y,u,y+5,ink)+ln(v,y,v,y+5,ink)+txt((u+v)/2,y-4,star(p),14 if p<.05 else 12,bold=700)+'</g>'
 def draw(self,title,foot=''):
  Plot.number+=1;idx='peak20-clip-'+str(Plot.number)
  defs=f'<defs><clipPath id="{idx}"><rect x="{self.l-1}" y="{self.u-1}" width="{self.r-self.l+2}" height="{self.b-self.u+2}"/></clipPath></defs>'
  return card(title,svg(self.w,self.h,defs+self.bg+f'<g clip-path="url(#{idx})">'+self.g+'</g>'+self.fg,title+'。X 軸 '+self.labels[0]+'，Y 軸 '+self.labels[1]),foot)
def legend(ids):return '<div class="rv-legend">'+''.join(f'<span style="color:{pal[j%8]}">● {k}</span>'for j,k in enumerate(ids))+'</div>'
def diffs(ids,val,yname,title,color=sea):
 a=np.array(val);v=Plot((-.45,len(ids)-.55),extent(a), '果蠅個體編號',yname,list(enumerate(ids)),W=535,H=249,top=22)
 for i,(k,b) in enumerate(zip(ids,a)):
  v.g+=ln(v.X(i),v.Y(0),v.X(i),v.Y(b),color,3,op=.65)+dot(v.X(i),v.Y(b),color,4.5,k)
  v.fg+=txt(v.X(i),v.Y(b)-9,f'{b:+.3f}' if max(abs(a))<1 else f'{b:+.2f}',12,color,bold=650)
 return v.draw(title)
def pair(a,labels,xname,yname,title,ids,P=None,lim=None,bars=False,small=False,prec=3,foot=''):
 a=np.array(a);mn=avg(a);sem=se(a);n=a.shape[1];xx=np.arange(n)
 hull=np.r_[a.ravel(),mn+sem,mn-sem]
 v=Plot((-.41,n-.59),lim or extent(hull),xname,yname,list(enumerate(labels)),yt=[-1,-.5,0,.5,1] if yname.startswith("視動指數") else None,W=305 if small else 358,H=265,top=40 if P!=None else 21,left=64,bt=52,right=14)
 if bars:
  wid=(v.r-v.l)/n*.58
  for i,b in enumerate(mn):v.g+=box(v.X(i)-wid/2,v.Y(b),wid,v.Y(0)-v.Y(b),[sea,rust][i],op=.25)
 for j,vals in enumerate(a):
  v.line(xx,vals,'#769695',1.15,.58,ids[j]);v.dots(xx,vals,'#628282',2.75,ids[j],.8)
 if not bars:v.line(xx,mn,sea,2.8)
 v.err(xx,mn,sem);v.dots(xx,mn,sea,4.3,'平均')
 if P!=None:v.bracket(0,n-1,P)
 info='　→　'.join(f'{b:.{prec}f}' for b in mn) if not bars else '　'.join(f'{b:.1f}%'for b in mn)
 return v.draw(title,foot or info+('　p = '+f'{P:.4f}' if P!=None else ''))
def fitline(x,y):
 a,b=np.polyfit(x,y,1);return a,b,np.corrcoef(x,y)[0,1]**2
def trend_curve(ids,v,xx,lines,color=sea):
 for j,a in enumerate(lines):v.line(xx,a,pal[j%8],1.05,.4,ids[j])
 v.line(xx,avg(lines),color,2.6);v.err(xx,avg(lines),se(lines));v.dots(xx,avg(lines),color,4)
def contrast(rgb):
 rgb=np.array(rgb)/255.
 L=np.where(rgb<=0.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)@np.array([.2126,.7152,.0722])
 return '#fff' if L<.177 else '#10222e'
from collections import defaultdict
from PIL import Image
import io,base64
cmaps={k:['#174783','#529bd1','#fff3d5','#f49449','#a51231'] for k in ('prob','div','pos')}
luts={k:(LinearSegmentedColormap.from_list(k,v)(np.linspace(0,1,256))[:,:3]*255).astype('uint8') for k,v in cmaps.items()}
from median_heatmaps import cuts_for,scaled_image,scale_bar,scale_note
def heat(A,head,xl,yl,xt,yt,limit,dims=(370,252),numbers=False,mode='prob',nonlin=False,cb=False,vert=None,stops=None):
 a=np.asarray(A);m,n=a.shape;lo,hi=limit
 w,hg=dims;l=61 if m!=3 and n!=30 else (68 if n==30 else 62);bottom=hg-51;r=w-((71 if stops is not None else 55) if cb else 14);u=15
 cw,ch=(r-l)/n,(bottom-u)/m
 z=np.clip((a-lo)/(hi-lo),0,1)
 if nonlin=="log":z=np.log1p(5000*z)/np.log1p(5000)
 elif nonlin:z=np.sqrt(z)
 im=luts[mode][np.nan_to_num(z*255).astype(int)];im[~np.isfinite(a)]=[225,229,230]
 if stops is not None:im=scaled_image(a,stops)
 pic=''
 if numbers or m*n<300:
  for i in range(m):
   for j in range(n):
    col='#'+bytes(im[i,j]).hex()
    val=a[i,j];v=f'{val:.1f}' if numbers==1 else f'{val:.2f}'
    pic+=box(l+j*cw,u+i*ch,cw+.12,ch+.12,col,f'{v}')
    if numbers:
     pic+=txt(l+(j+.5)*cw,u+(i+.5)*ch+4,v,12.2 if n<5 else 11.2,contrast(im[i,j]),bold=600)
 else:
  buf=io.BytesIO();Image.fromarray(im).save(buf,format='PNG')
  pic+=f'<image x="{l}" y="{u}" width="{r-l}" height="{bottom-u}" preserveAspectRatio="none" style="image-rendering:pixelated" href="data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()+'"/>'
 if vert!=None:pic+=ln(l+vert*(r-l),u,l+vert*(r-l),bottom,ink,1.1,'4 3')
 for xx,lab in xt:pic+=txt(l+xx*(r-l),bottom+16,lab,11)
 for yy,lab in yt:pic+=txt(l-6,u+yy*(bottom-u)+3.8,lab,11.5,anchor='end')
 pic+=txt((l+r)/2,hg-9,xl,13,bold=600,extra='data-axis="x"')
 pic+=txt(0,0,yl,12.8,bold=600,extra=f'data-axis="y" transform="translate(16 {(bottom+u)/2}) rotate(-90)"')
 if cb and stops is not None:
  pic+=scale_bar(stops,r,u,bottom)
 elif cb:
  for i in range(72):
   c='#'+bytes(luts[mode][round(255*i/71)]).hex()
   pic+=box(r+8,bottom-(bottom-u)*(i+1)/72,9,(bottom-u)/72+.35,c)
  for z in np.linspace(0,1,5):pic+=txt(r+20,bottom-(bottom-u)*z+4,f'{lo+(hi-lo)*(np.expm1(z*np.log1p(5000))/5000 if nonlin=="log" else z*z if nonlin else z):.3g}',10.1,anchor='start')
 graph=svg(w,hg,pic,head+'。X 軸 '+xl+'，Y 軸 '+yl)
 if stops is not None:
  labels=','.join(f'{v:.14g}' for v in stops)
  graph=graph.replace('<svg ',f'<svg data-heat-palette="blue-red" data-nonzero-stops="{labels}" data-median="{stops[2]:.14g}" ',1)
 return card(head,graph)
def cats(labels):return [((i+.5)/len(labels),v)for i,v in enumerate(labels)]
def cont(vals,a=None,b=None):
 a=vals[0] if a is None else a;b=vals[-1] if b is None else b
 return [((v-a)/(b-a),fnum(v))for v in vals]
def metarow(head,pics,legend=''):
 return '<div class="rv-matrix"><div class="rv-rowtitle">'+head+('<span>'+legend+'</span>' if legend else '')+'</div>'+row(pics,len(pics))+'</div>'

log={}

def overview(fl,stim):
 n=len(fl);h0=60+40*n
 g=''
 for j in range(n):
  if j%2==0:g+=box(0,51+40*j,1140,40,'#f2f7f5')
 for x,a,b in [(32,'果蠅','個體'),(110,'擬合峰位','°/s'),(896,'半差','°/s'),(985,'雙向試次','前 → 後'),(1087,'校正後','方向判讀')]:
  g+=txt(x,17,a,14,bold=660)+txt(x,40,b,12.5)
 for i,x in enumerate([328,681]):
  g+=txt(x,17,['校正前','扣除同隻擬合峰位後'][i],15,[blue,sea][i],bold=650)
  for v in [-60,-30,0,30,60]:
   xx=x+2.0*v
   g+=ln(xx,50,xx,h0-9,'#7a8a86' if not v else '#dbe5df',1.1)+txt(xx,40,str(v),12)
 for j,f in enumerate(fl):
  y=71+j*40;raw,post=f['pair']
  g+=txt(32,y+4,f['id'],14,bold=650)+txt(110,y+4,f"{f['base']:+.3f}",13)
  for i,x in enumerate([328,681]):
   a=f['pair'][i];l,r=a['L'],a['R']
   lx,rx=x+2*l,x+2*r
   g+=ln(lx,y,rx,y,'#7e9b91',2)+dot(lx,y,blue,5,f"{f['id']} 左移 {l:+.3f}°/s")+box(rx-4.2,y-4.2,8.4,8.4,rust,f"{f['id']} 右移 {r:+.3f}°/s")
   g+=txt(lx-9,y+4,f'{l:+.1f}',12.5,blue,'end')+txt(rx+9,y+4,f'{r:+.1f}',12.5,rust,'start')
  why='左右皆跟隨' if l<0<r else '兩側都右轉' if l>=0 and r>=0 else '兩側都左轉' if l<=0 and r<=0 else '兩側皆反向'
  g+=txt(896,y+4,f"{post['half']:+.2f}",13,bold=650)+txt(985,y+4,f"{raw['repeat']} → {post['repeat']}",13)+txt(1087,y+4,why,13,sea if l<0<r else rust)
 g+=txt(505,h0+15,stim+'向左、向右移動時的平均有號轉速（°/s）',14,bold=650)
 return '<div class="rv-scroll">'+svg(1140,h0+25,g,'橫軸為左右刺激時平均有號轉速（°/s），縱軸為果蠅個體。')+'</div>'

def motion(name):
 sw=name=='sw';d=json.loads((stage/(name+'_stats.json')).read_text('utf8'))
 calc=dict(np.load(stage/(name+'_calc.npz')));fl=d['flies'];N=len(fl);ids=[u['id'] for u in fl];count=cnt(N,N*3)
 keys={'A':'AR','B':'AS','C':'AS.1','D':'AS.2','F':'AU','G':'AT','H':'AT.1','I':'AX','J':'AX.1','K':'AV＋AW','N':'AY','O':'AY.1','Q':'AY.2','S':'AY.3'}
 base=np.array([a['base']for a in fl]);sp=np.array(d['speeds']);xx=sp[6:];stim='亮條' if sw else '光柵';vel=stim+'有號速度（°/s）';yaw='果蠅有號轉速（°/s）';acc='轉向角加速度（°/s²）'
 info=log[name]={};out=[]
 def add(k,title,s,note='',fold=False):
  code=keys[k] if sw else ('K＋L' if k=='K' else k)
  out.append(wrap(code,title,count,s,note,fold,anchor='rv-'+name+'-'+k))
 add('A',stim+'換向與左右轉速',overview(fl,stim),'藍圓為左移，橘方為右移。每隻以 3 次 trial 共 72 個刺激前靜止段中，果蠅前進（≥ 0.5 mm/s）時的轉速主峰校正。雙向試次指左移時平均左轉且右移時平均右轉的次數。')
 vals=calc['B'];mean=avg(vals.mean(1));err=se(vals.mean(1));m,b,r=fitline(xx,mean)
 v=Plot((4,38),extent(vals),stim+'速率（°/s）','左右轉速半差（°/s）',xx,W=636,H=290)
 for k,flylines in enumerate(vals):
  for j,y in enumerate(flylines):v.line(xx,y,pal[k],1.6,.22,ids[k]+f' T{j+1}')
 v.line(xx,xx*m+b,rust,1.7,1,'六個平均點的線性迴歸','6 4')
 v.line(xx,mean,sea,2.8);v.err(xx,mean,err);v.dots(xx,mean,sea,4)
 add('B','各速率下的追隨反應',v.draw(f'轉速半差＝（右移－左移）／2　·　R² = {r:.3f}'),'淡線每次試驗一條，綠線為逐隻等權平均 ± SEM。橘虛線只擬合六個速率平均值。')
 info['B']=dict(mean=mean,sem=err,r2=r)
 lr=np.array([[[u['L'],u['R']]for u in a['pair']]for a in fl]);delta=np.diff(lr[:,0,:],axis=1)[:,0]/2
 assert np.allclose(delta,vals.mean((1,2)))
 if not sw:assert pv(delta)==.0078125
 pc=pv(delta) if sw else .015625 # Original Holm p, the within-fly contrast is invariant to centering.
 add('C','左右移動的配對轉速',row([pair(lr[:,i],['左移','右移'],stim+'移動方向','平均有號轉速（°/s）',t,ids,pc,extent(lr),prec=2) for i,t in enumerate(['校正前','校正後'])]),'同一隻扣除相同基線，左右差值不變。'+('開迴路為探索性雙尾配對檢定。' if sw else '沿用原群體主檢定的 Holm 校正。'))
 add('D','各隻的左右轉速半差',diffs(ids,delta,'左右轉速半差（°/s）','（右移－左移）／2'),fold=True)
 F=calc['each'];metrics=['Pearson r','Spearman ρ','R²'];pan=[]
 for view in range(2):
  pieces=[]
  for j,title in enumerate(['逐段平均（每 5 秒一點）','逐幀取樣（每幀一點）','逐幀取樣（轉速最快 5%）']):
   data=F[:,j];ave=calc['pool'][j] if view==0 else avg(data);err=calc['se'][j] if view==0 else se(data)
   lo=min(0,np.min(ave-err),data.min() if view else 0)
   v=Plot((-.55,2.55),(lo-.025 if lo<0 else 0,1.145),'相關與迴歸指標','係數值（無單位）',list(enumerate(metrics)),np.arange(0,1.01,.25),left=53,W=376,H=245)
   for h0,col in enumerate(['#7c8fb2',sea]):
    point=np.arange(3)+(h0-.5)*.34
    for ix,x0 in enumerate(point):
     y=ave[h0,ix];uper=err[h0,ix]
     v.g+=box(v.X(x0)-14,min(v.Y(y),v.Y(0)),28,abs(v.Y(0)-v.Y(y)),col,f'{y:.4f} ± {uper:.4f}',.68)
     v.fg+=txt(v.X(x0),v.Y(max(y+uper,data[:,h0,ix].max() if view else y))-8,f'{y:.3f}',10.4,col,bold=700)
    if view:
     for i,jj in enumerate(data):v.dots(point+(i-N/2)*.028,jj[h0],col,2.55,ids[i],.78)
    v.err(point,ave[h0],err[h0])
   pieces.append(v.draw(title))
  pan.append(metarow(['全部合併','逐隻計算再平均'][view],pieces,['逐隻留一法估計標準誤','每點一隻，誤差棒為跨隻 SEM'][view]))
 info['F']=dict(pool=calc['pool'],equal=avg(F),se=calc['se'],frames=d['pool']['n'],fast=d['pool']['nHigh'])
 add('F','校正前後的相關性與決定係數','<div class="rv-key"><b style="color:#6077a2">■ 校正前</b>　<b style="color:#08796f">■ 校正後</b></div>'+''.join(pan),f'逐幀取樣只計{stim}移動時的 {d["pool"]["n"]:,} 個有效幀，排除適應和靜止段。逐段平均則將每個 5 秒移動段按時間加權成一點，每隻共 72 點。高速轉向取各隻原始絕對轉速最高的 5%。R² 為同一批資料含截距線性迴歸的決定係數，等於 Pearson r²。')
 # time course by signed velocity
 T=calc['tl'];wv=calc['traces'];pre=wv[:,:,0].mean(0);post=(wv[:,:,0]-base[:,None,None]).mean(0);aa=wv[:,:,1].mean(0)
 colors=['#153d86','#2055a0','#3072bd','#4f90d3','#76aee7','#9bc8ec','#f1bf91','#ed9e65','#db8044','#cb6226','#ad461d','#853216']
 panels=[]
 for j,(y,ttl) in enumerate(zip([pre,post,aa],['有號轉速 · 校正前','有號轉速 · 校正後','轉向角加速度'])):
  lim=max(abs(aa).max() if j==2 else max(abs(pre).max(),abs(post).max()),1)*1.08
  v=Plot((-1,5),(-lim,lim),'相對'+stim+'起動時間（s）',acc if j==2 else yaw,xt=np.arange(-1,6),W=380,H=244)
  v.bg+=ln(v.X(0),v.u,v.X(0),v.b,ink,1.15,'4 3')
  if sw:v.bg+=ln(v.X(2.5),v.u,v.X(2.5),v.b,gray,1.1,'2 4')
  for i in np.argsort(abs(sp)):v.line(T,y[i],colors[i],1.9,.95,f'{sp[i]:+g}°/s')
  panels.append(v.draw(ttl))
 key='<div class="rv-legend">'+''.join(f'<span style="color:{c}">━ {v:+g}</span>'for v,c in zip(sp,colors))+' °/s</div>'
 add('G',stim+'起動前後的速度與加速度',row(panels,3)+key,'藍色左移、橘色右移，顏色越深代表刺激越快。'+('灰點線為亮條通過正前方（2.5 s）。'if sw else '')+'黑虛線為起動，角加速度取平滑轉速對時間的變化率，扣除固定基線不影響結果。')
 ey=np.array([[a['pair'][1][v]for v in ['early','late']]for a in fl]);oi=calc['oi']
 pp=holm([pv(y[:,1]-y[:,0])for y in [ey,oi]])
 info['early']=dict(speed=avg(ey),oi=avg(oi),p=pp)
 add('H','起動早晚的順向轉速與視動指數',row([pair(y,['0–0.5','1–5'],'起動後時窗（s）',lab,title,ids,float(pp[i]),(-1.05,1.05)if i else None)for i,(y,lab,title)in enumerate([(ey,'順向轉速（°/s）','順向轉速'),(oi,'視動指數 OI（無單位）','視動指數 OI')])]),f'只取 ±36°/s 刺激。每次 trial 分別算早期 0–0.5 s 和晚期 1–5 s，略過中間 0.5 s。OI 由 {avg(oi)[0]:+.3f} 變為 {avg(oi)[1]:+.3f}（Holm p = {pp[1]:.4f}）。'+
  '</p><p class="rv-note"><b>OI ＝（順向總轉角 − 逆向總轉角）／（順向總轉角 ＋ 逆向總轉角）</b>。+1 全順向，0 表示兩者抵銷，−1 全逆向。'+
  '</p><details class="rv-raw"><summary>怎麼從轉速算 OI？</summary><p class="rv-note">有號轉速扣除各隻前進主峰，乘上有效時間間隔換成轉角，再依刺激方向把順向記為正、逆向記為負。每次 trial 合併左右各兩段相同時窗的轉角，算出一個 OI。每隻取 3 次 trial 的平均，跨隻等權。若總轉角為零則無法定義 OI。兩個時窗以果蠅配對，順向轉速與 OI 兩項做 Holm 校正。</p></details><p hidden>')
 iy=['左轉','停轉','右轉'];ix=['左移','靜止','右移'];tables=[]
 for j,kind in enumerate(['givenStim','givenTurn']):
  tables.append(metarow(['給定刺激方向的轉向機率','給定轉向的刺激方向機率'][j],[heat(np.array(d['equal']['pair'][i][kind]).T[::-1],['校正前','校正後'][i],stim+'運動狀態','果蠅轉向類別',cats(ix),cats(iy[::-1]),(0,100),numbers=1,cb=i==1,dims=(374+41*i,240)) for i in range(2)],'條件機率（%） · 0–100'))
 add('I',stim+'方向與轉向的條件機率',''.join(tables),'每隻等權。上排每一欄加總 100%，下排每一列加總 100%。絕對轉速 ≤3°/s 為停轉。')
 z=calc['z'];density=calc['density'];posterr=calc['post']
 walk=json.loads((stage/'walking.json').read_text('utf8'))
 np.testing.assert_allclose(base,[walk[k]['walking']for k in ids],atol=1.e-6)
 panels=[]
 for i,tag in enumerate(['刺激靜止、果蠅前進 · 原始轉速','同一批前進樣本 · 扣除擬合峰位後']):
  lim=60 if max(abs(base))<=54 else int(z[-1])
  v=Plot((-lim,lim),(0,density.max()*1.10),yaw,'轉速機率密度（s/°）',np.arange(-lim,lim+1,20 if lim<=80 else 40),W=485,H=280,left=72)
  v.bg+=ln(v.X(0),v.u,v.X(0),v.b,ink,1.15,'4 3')
  m=abs(z)<=lim
  for j,lny in enumerate(density[i]):
   v.line(z[m],lny[m],pal[j],1.7,.88,ids[j])
  for j,lny in enumerate(density[i]):
   pk=base[j] if i==0 else 0
   fit=walk[ids[j]];a0,b0=np.array(fit['window'])-i*base[j]
   xx0=np.linspace(a0,b0,41)
   v.line(xx0,fit['height']+fit['curvature']*(xx0-pk)**2,pal[j],2.7,1,ids[j]+' · 局部二次擬合')
   v.g+=dot(v.X(pk),v.Y(fit['height']),pal[j],3.4,ids[j]+f'　擬合峰位 {pk:+.3f} °/s')
  panels.append(v.draw(tag))
 tab='<div class="rv-scroll"><table class="rv-table"><thead><tr><th>有號轉速（°/s）</th>'+''.join(f'<th>{k}</th>'for k in ids)+'</tr></thead><tbody>'
 avgs=[np.mean(np.array(a['segments'])[:,3]) for a in fl]
 for n,vec,focus in [('含停步的原均值',avgs,False),('擬合峰位 · 扣除量',base,True),('校正後擬合頂點',posterr,True),('含停步的原主峰',[walk[k]['all']for k in ids],False)]:
  tab+='<tr'+(' style="background:#e7f5f2;font-weight:650"' if focus else '')+'><th>'+n+'</th>'+''.join(f'<td>{(v if abs(v)>=.0005 else 0):+.3f}</td>'for v in vec)+'</tr>'
 info['baseline']=dict(ids=ids,offset=base,old=avgs,post=posterr)
 add('J','刺激靜止、果蠅前進時的轉速校正 · 局部二次擬合',row(panels)+legend(ids)+tab+'</tbody></table></div>','每色一隻，粗線為局部二次擬合，圓點為頂點，虛線為 0°/s。每隻取 72 個刺激靜止段內前進速率 ≥ 0.5 mm/s 的樣本。3 次 trial 的轉速密度曲線等權平均後，在最高點周圍的連續 ≥80% 峰高區間擬合二次曲線，以頂點的轉速為校正量。'+
  '</p><p class="rv-note">每隻 3 次 trial 的全部有號轉速都減去這一個值。表中含停步的均值與主峰僅供比較。'+
  '</p><details class="rv-raw"><summary>取樣與校正方法</summary><p class="rv-note">每次取 24 個移動前的 5 秒靜止段，排除最初 15 秒適應期。逐幀轉速用 1 秒置中滑動平均，每次以高斯核密度估計及 Scott 頻寬找出分布，再對三次等權平均密度的主峰頂部做局部二次擬合。舊均值為各段先依有效時間加權再將 72 段等權平均。前進速率取身體前向分量。歸零只約束擬合頂點，這個偏移也可能含個體的自然轉向。</p></details><p hidden>')

 titles=['轉速 · 校正前','轉速 · 校正後','轉向角加速度'];names=[yaw,yaw,acc];matrix=[]
 check=[]
 for method,mode,desc in [('stack','fit','逐幀取樣 · 合併各隻的 12 個速度均值'),('pool','fit','逐幀取樣 · 合併後依刺激速度分箱'),('equal','fit','逐幀取樣 · 逐隻擬合再平均'),('pool','segmentFit','逐段平均（5 秒一點）· 合併後分箱'),('equal','segmentFit','逐段平均（5 秒一點）· 逐隻擬合再平均')]:
  pics=[];vdata=[];slopes=[]
  for i in range(3):
   field=mode if i<2 else 'fitA'
   indiv=[u['pair'][i%2][field] for u in fl]
   xv=np.array(indiv[0]['x'])
   ys=np.array([u['y']for u in indiv]) if not (mode=='segmentFit' and i==2) else calc['table'][0,:,2,:]
   if method=='stack':
    a1,b1,r1=fitline(np.tile(xv,N),ys.flatten());yy=ys
    if i<2:np.testing.assert_allclose(r1,d['pool']['pair'][i]['stacked']['r2'],atol=1e-8)
   elif i==2 and mode=='segmentFit':
    if method=='pool':yy=calc['aggregate'][0,i];a1,b1,r1=fitline(xv,yy)
    else:yy=avg(ys);a1,b1,r1=avg(np.array([fitline(xv,v)for v in ys]))
   else:
    old=d[method]['pair'][i%2][field]
    yy=np.array(old['y']);a1,b1,r1=[old[t]for t in ('slope','intercept','r2')]
    if method=='pool':np.testing.assert_allclose(r1,fitline(xv,yy)[2],atol=1e-7)
    if method=='equal':np.testing.assert_allclose(r1,np.mean([fitline(xv,v)[2]for v in ys]),atol=1e-7)
   spread=se(ys) if method=='equal' else None
   vdata.append((yy,a1,b1,r1,spread,ys))
  check.append([u[3]for u in vdata])
  for i,(yy,a1,b1,r1,err,ys) in enumerate(vdata):
   dims=np.concatenate([np.r_[vdata[j][0].ravel(),vdata[j][1]*xv+vdata[j][2],vdata[j][-1].ravel() if method!='pool' else []]for j in ([0,1] if i<2 else [2])])
   v=Plot((-39,39),extent(dims),vel,names[i],[-36,-24,-12,0,12,24,36],W=375,H=226)
   if method=='stack':
    for k0,val in enumerate(ys):
     m0,b0,_=fitline(xv,val);v.line(xv,m0*xv+b0,pal[k0],1.2,.53,ids[k0]);v.dots(xv,val,pal[k0],2.7,ids[k0],.67)
   elif method=='equal':
    for k0,val in enumerate(ys):v.line(xv,val,pal[k0],1.1,.32,ids[k0])
    v.err(xv,yy,err);v.dots(xv,yy,sea,3.3)
   else:v.dots(xv,yy,sea,4)
   v.line(xv,a1*xv+b1,rust,2.1,1,'線性迴歸','5 3')
   pics.append(v.draw(titles[i]+('　平均' if method=='equal' else '　')+f' R² = {r1:.4f}',f'斜率 {a1:.3f}　截距 {b1:+.2f} '+('°/s²' if i==2 else '°/s')))
  matrix.append(metarow(desc,pics,'橘虛線為回歸線'+(' · 誤差棒為跨隻 SEM' if method=='equal' else '')))
 info['regression']=check
 matrix.insert(1,legend(ids))
 for how,scope in [('pool','逐幀取樣 · 全部合併'),('equal','逐幀取樣 · 逐隻計算再平均')]:
  mats=[np.array(d[how]['pair'][i%2]['heatA' if i==2 else 'heat']).T[::-1]for i in range(3)]
  stops=cuts_for(mats);pics=[]
  for i,M in enumerate(mats):
   edge=d['ae' if i==2 else 'ye']
   pics.append(heat(M,titles[i],vel,names[i],cats(sp),cont(ticks(edge[0],edge[-1]),edge[-1],edge[0]),(0,stops[-1]),(390+57*(i==2),254),mode='pos',stops=stops,cb=i==2))
  matrix.append(metarow(scope+' · 條件分布',pics,scale_note('每欄合計 100%')))
 add('K',stim+'速度與轉向反應的迴歸及分布',''.join(matrix),'每排色條由下往上為非零格的最小值、Q1、中位數、Q3、最大值，橘至紅採對數。白色為零，灰色為無資料。</p><p class="rv-note">逐幀取樣時每一有效幀算一點。逐段平均時每個 5 秒刺激移動段算一點，各段等權。兩者都排除刺激靜止期。逐幀用 1 秒置中平均的轉速，逐段先以 0.5 秒 LOWESS 平滑航向，再求轉速並按有效時間平均。沿用原分箱中心。平均 R² 為逐隻擬合的平均。5 秒段的角加速度以段末減起動轉速再除以 5 秒。')
 wave=np.array(d['equal']['wave']);waves=[wave[:,0],wave[:,0]-base.mean(),wave[:,1]]
 pictures=[]
 for i,wavei in enumerate(waves):
  lim=math.ceil(np.max(abs(wavei) if i==2 else np.abs(waves[:2])))
  pictures.append(heat(wavei,titles[i]+'（'+('°/s²'if i==2 else '°/s')+'）',stim+'起動後時間（s）',vel,cont([0,1,2,3,4,5]),cats(sp),(-lim,lim),(388+41*(i!=0),267),mode='div',cb=i!=0))
 add('N',stim+'起動後的轉向時程',row(pictures,3),'逐隻等權。前兩圖共用轉速色階，第三圖為角加速度。藍色為負，米白為零，紅色為正。')
 add('O','不同刺激速度的波形相似度',row([heat(np.corrcoef(wave[:,i]),t,stim+'速度 A（°/s）',stim+'速度 B（°/s）',cats(sp),cats(sp),(-1,1),(394+41*i,300),mode='div',cb=i==1)for i,t in enumerate(['有號轉速','轉向角加速度'])]),'色階為起動後 5 秒的波形相關 Pearson r，範圍 −1 至 1。扣除固定基線不影響相關。')
 gain=np.array([[g['gain'] for g in a['pair']]for a in fl]);pics=[]
 for i in range(2):
  v=Plot((4,38),extent(gain),stim+'速率（°/s）','轉向增益（無單位）',xx)
  trend_curve(ids,v,xx,gain[:,i]);pics.append(v.draw(['校正前','校正後'][i]))
 lag=np.array([u['lag']for u in fl]);t=np.array(d['lags'])
 v=Plot((t.min(),t.max()),extent(lag),'反應相對刺激時差（s）','轉速相關 r（無單位）')
 trend_curve(ids,v,t,lag);pics.append(v.draw('時差與相關'))
 add('Q','追隨增益與反應時差',row(pics,3)+legend(ids),'增益＝平均絕對轉速／刺激速率。正時差代表反應較晚。',True)
 return ''.join(out)

