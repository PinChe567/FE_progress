"""Closed-loop bar analysis. Run in 20261223/analysis with FE data as project root."""
import sys,os,math,json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
project=Path('20261223/analysis').resolve() if not (here/'report_paths.py').exists() else here
sys.path.insert(0,str(project))
from quality import traj
from report_paths import subject
from dark_groups import MEMBERS
hd=here/'heading23' if here!=project else project/'_final'/'heading23'
hd.mkdir(parents=True,exist_ok=True)
light=('B03','B06','C02','F01','J01','I06','I07')
groups={'light':light,**{a+'-'+b:ids for a,pair in MEMBERS.items() for b,ids in pair.items()}}
def wrap(x):return (x+180)%360-180
def process(k):
 files=sorted(subject(k).glob('*_trial_??.csv'))
 assert len(files)==10
 codes=[];mats=[];totals=[];measured=[];durations=[]
 for file in files:
  d=traj.load(file)
  initial=d.initial_bar_angle_deg.iloc[0]
  assert np.allclose(d.initial_bar_angle_deg,initial) and abs(initial)<=90.01
  codes.append(initial)
  seg1=d[d.state==1]
  assert abs(wrap(seg1.z_az_deg.iloc[0]+initial))<20
  assert abs(d.time_s[d.state==2].iloc[0]-63)<1
  # Honor the 3/60/20 acquisition schedule. Sample at the centers of 20-ms bins.
  ph=[];nv=[];time=[]
  for phase,zero,seconds in [(1,3.,60),(2,63.,20)]:
   q=traj.state(d,phase,False,0.)
   clock=zero+(np.arange(seconds*50)+.5)*.020
   t=q['t']
   ind=np.searchsorted(t,clock).clip(1,len(t)-1); ii=ind-1
   valid=(clock>=t[ii])&(clock<=t[ind])&(q['seg'][ii]==q['seg'][ind])&(t[ind]-t[ii]<=.05)
   frac=(clock-t[ii])/(t[ind]-t[ii])
   # Already includes the random start setting. Do not add the offset twice.
   theta=wrap(q['bar_raw'][ii]+frac*wrap(q['bar_raw'][ind]-q['bar_raw'][ii]))
   vf=q['vf'][ii]+frac*(q['vf'][ind]-q['vf'][ii])
   use=valid&(vf>=.5)
   vectors=np.where(use,np.exp(1j*np.deg2rad(theta)),0j)
   def series(a):
    c=np.r_[0,np.cumsum(a)]
    return (c[750:]-c[:-750])[::50]
   n=series(use);length=series(valid)
   points=series(vectors)/np.maximum(1,n)
   points[n==0]=np.nan
   ph.append(points);nv.append(n);time.append(length)
   if phase==1:
    # Signed net virtual turn is kept unwrapped even after rotations over 180 deg.
    time1=d.time_s[d.state==1].to_numpy()-zero
    yaw=d.z_az_deg[d.state==1].to_numpy()
    turn=np.interp(clock-zero,time1,yaw)+initial
    err=np.max(abs(wrap(initial-turn[valid]-theta[valid])))
    assert err<.01,err
    turn[~valid]=np.nan
    def endpoint(seconds):
     ix=np.argmin(abs(time1-seconds));assert abs(time1[ix]-seconds)<.12,(k,file,seconds)
     return yaw[ix]+initial
    measured.append(np.r_[endpoint(5),endpoint(10),t[0]-zero,turn])
  mats.append(np.r_[*ph]);totals.append(np.r_[*nv]);durations.append(np.r_[*time])
 a=np.array(mats);n=np.array(totals);v=np.array(durations)
 assert a.shape==(10,52) and np.nanmax(abs(a))<=1.00000001
 np.savez_compressed(hd/(k+'.npz'),angle=np.array(codes),point=a,n=n,valid=v,track=np.array(measured))
 print(k,'start',np.round(codes).astype(int).tolist(),'windows',np.sum(n[:,:46]>0),np.sum(n[:,46:]>0),flush=True)
def run():
 for key in ['random-front','random-back','light','dark-front','dark-back']:
  for k in groups[key]:
   if not (hd/(k+'.npz')).exists():process(k)

from itertools import product
def exact(v):
 v=np.array(v);return float(np.mean(abs(np.array(list(product([-1,1],repeat=len(v))))@v)>=abs(v.sum())-1e-9))
def holm(p):
 p=np.asarray(p);order=p.argsort();u=np.zeros(len(p));u[order]=np.minimum(1,np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)));return u
def ave(y,axis=0):
 return np.ma.masked_invalid(y).mean(axis=axis).filled(np.nan)
def sem(y,axis=0):
 return np.nanstd(y,axis=axis,ddof=1)/np.sqrt(np.isfinite(y).sum(axis=axis))
def density(d,threshold=1):
 M=21;edges=np.linspace(-1,1,M+1);res={}
 for name,keys in groups.items():
  points=np.stack([d[k]['point']for k in keys])
  n=np.stack([d[k]['n']for k in keys])
  points[n<threshold]=np.nan
  conds={}
  for phase,sl in [('on',slice(0,46)),('end',slice(40,46)),('off',slice(46,52))]:
   values=points[:,:,sl]
   h=[];R=[];counts=[]
   for fly in values:
    z=fly[np.isfinite(fly)]
    assert len(z)>0
    mat=np.histogram2d(-z.real,z.imag,bins=[edges,edges])[0] # top is 0, right +90
    assert int(mat.sum())==len(z)
    h.append(mat/mat.sum())
    counts.append(len(z));R.append(np.abs(z).mean())
   mean=np.mean(h,axis=0);assert abs(mean.sum()-1)<1e-7
   conds[phase]=dict(hist=mean,N=len(keys),n=int(np.isfinite(values).any(axis=2).sum()),windows=sum(counts),flycounts=counts,meanR=np.mean(R),R=R,
    bytrial=ave(np.abs(values),2),peak=mean.max())
  a,b=[conds[g]['bytrial'] for g in ['end','off']]
  delta=a-b;dv=ave(delta,1)
  assert np.isfinite(dv).all()
  conds['test']=dict(delta=dv,mean=dv.mean(),n=int(np.isfinite(delta).sum()),p=exact(dv))
  res[name]=conds
 for key,val in zip(groups,holm([d['test']['p']for d in res.values()])):res[key]['test']['holm']=val
 return res
def steering(d):
 # Exact assignment null for each fly, 10! relabelings. Generate indices once in lexicographic order.
 reps=math.factorial(10)
 import itertools
 permidx=np.fromiter(itertools.chain.from_iterable(itertools.permutations(range(10))),dtype=np.uint8,count=reps*10).reshape(-1,10)
 assert np.all(permidx[0]==np.arange(10)) and np.all(permidx[-1]==np.arange(10)[::-1])
 out={}
 times=(np.arange(3000)+.5)/50
 for side in ('front','back'):
  sign=1 if side=='front' else -1
  group={}
  for k in groups['random-'+side]:
   rec=d[k];a=rec['angle'];tr=rec['track'];turn=tr[:,3:]
   v=np.exp(-1j*np.deg2rad(turn));orig=np.exp(1j*np.deg2rad(a))
   z=orig[:,None]*v
   # For each real turn trajectory attach all 10 of this animal's starts, keeping all turns and times.
   matrix=np.abs(wrap(a[None,:,None]-turn[:,None,:]-(0 if sign==1 else 180)))
   obs=matrix[np.arange(10),np.arange(10)]
   fake=matrix.mean(axis=1)
   assert np.allclose(obs,np.rad2deg(np.arccos(np.clip(sign*z.real,-1,1))),equal_nan=True,atol=1e-5)
   def error(a):
    return [ave(a[:,m],1).mean()for m in [times<5,(times>=5)&(times<10),times>=10]]
   def timecourse(a):return ave(ave(a.reshape((10,30,100)),2))
   # Circular concentration of the mean vector in the late phase, agnostic to front/back labels.
   trial=ave(v[:,times>=10],1)
   real=abs((orig*trial).mean())
   null=np.empty(reps)
   for idx in range(0,reps,48000):
    perm=orig[permidx[idx:idx+48000]]
    null[idx:idx+48000]=np.abs((perm*trial[None,:]).mean(1))
   assert np.allclose((orig*trial).mean(),ave(z[:,times>=10],1).mean())
   raw=np.sum(null>=real-1e-12)/reps
   early=[]
   for i,t in enumerate([5,10]):
    y=tr[:,i]/t
    slope,intercept=np.polyfit(a,y,1)
    corr=np.corrcoef(a,y)[0,1]
    early.append(dict(y=y,slope=slope,intercept=intercept,r=corr))
   group[k]=dict(a=a,delay=tr[:,2],early=early,late=[real,null.mean(),raw],angleLate=np.angle((orig*trial).mean(),deg=True),error=error(obs),shuffled=error(fake),obs=timecourse(obs),fake=timecourse(fake))
  out[side]=group
 records=[o for group in out.values()for o in group.values()]
 for rec,p in zip(records,holm([u['late'][2]for u in records])):rec['late'].append(p)
 return out
def area_estimates(d):
 # Continuous angular overlap with the 270-degree LED screen, before pixel rounding.
 values={}
 for group,ids in groups.items():
  a=[]
  for k in ids:
   th=np.abs(wrap(d[k]['angle'][:,None]-d[k]['track'][:,3:]))
   portion=np.clip((144-th)/18,0,1)*(8/120)
   a.append(np.nanmean(portion,axis=1).mean())
  values[group]=float(np.mean(a) if group=='light' else 1-np.mean(a))
 return values
def compute():
 d={i:dict(np.load(hd/(i+'.npz')))for ids in groups.values() for i in ids}
 results={'full':density(d),'strict':density(d,150),'steering':steering(d),'areas':area_estimates(d)}
 for key in ['full','strict']:
  for k,c in results[key].items():
   print(key,k,[(v,round(c[v]['meanR'],3),round(c[v]['peak'],3),c[v]['n'],c[v]['windows'])for v in ('on','end','off')],c['test']['mean'].round(3),c['test']['holm'])
 for k,v in results['steering'].items():
  print(k)
  for id,rec in v.items():print(id,np.round(rec['late'],4),np.round(rec['error'],2),np.round(rec['shuffled'],2))
  for val in ['error','shuffled','late']:
   print(k,val,np.mean([r[val] for r in v.values()],0).round(3))
 def convert(o):
  if isinstance(o,np.ndarray):return o.tolist()
  return float(o)
 (hd/'data.json').write_text(json.dumps(results,default=convert).replace('NaN','null'),'utf8')
# Standalone display helpers
import html as h, re, math
from matplotlib.ticker import MaxNLocator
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
  Plot.number+=1;idx='gh-clip-'+str(Plot.number)
  defs=f'<defs><clipPath id="{idx}"><rect x="{self.l-1}" y="{self.u-1}" width="{self.r-self.l+2}" height="{self.b-self.u+2}"/></clipPath></defs>'
  return card(title,svg(self.w,self.h,defs+self.bg+f'<g clip-path="url(#{idx})">'+self.g+'</g>'+self.fg,title+'。X 軸 '+self.labels[0]+'，Y 軸 '+self.labels[1]),foot)

def note(s):return '<p class="gh-note">'+s+'</p>'
def detail(s,body):return '<details class="gh-info"><summary>'+s+'</summary>'+body+'</details>'
def anchor(url,label):return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'
green=anchor('https://www.nature.com/articles/s41593-019-0444-x#Sec9','Green et al. 2019 · Supplementary Fig. 2')
methods=anchor('https://pmc.ncbi.nlm.nih.gov/articles/PMC7688015/','Green 等人原文')
bahl=anchor('https://doi.org/10.1038/nn.3386','Bahl et al. 2013')
bmethod=anchor('https://edoc.ub.uni-muenchen.de/18047/1/Bahl_Armin.pdf','隨機起始與佔時方法')
driver=anchor('https://www.analog.com/media/en/technical-documentation/data-sheets/max7219-max7221.pdf','MAX7219 亮度表')
def startfigure(uid,title,right,kind=''):
 return f'<section class="gh-feature {kind}" id="heading-{uid.lower()}" data-fig="{uid}"><h4 class="gh-h4"><span><b>{uid}</b>　{title}</span><small>{right}</small></h4>'
def intro(side,group):
 back=side=='back';color=rust if back else sea;name='Anti-fixation' if back else 'Fixation'
 return f'<div class="gh-mat" style="--gh-color:{color}"><div class="gh-cap"><strong>{name}　{("後方 180°" if back else "前方 0°")}</strong><span>N = 4 · n = 40</span></div>'
def vectors(data,name):
 code={'light':'DB','dark':'DC','random':'DD'}[name];single=name=='light';sets=[name] if single else [name+'-front',name+'-back']
 title='15 秒平均方向向量分布'
 body=startfigure(code,title,green,'gh-vectors')
 body+='''<div class="gh-tools"><div role="group" aria-label="圖左側的亮燈時窗" class="gh-buttons"><button data-gh-on="on" aria-pressed="true">ON 全 60 s</button><button data-gh-on="end" aria-pressed="false">ON 末 20 s</button></div><label><input type="checkbox" data-gh-walk> 每窗至少前進 3 s</label><label><input type="checkbox" data-gh-max> 色階上限改為 0.06</label></div>'''
 body+=note('角度是條紋相對果蠅的方位，越靠外圈表示 15 秒內的方向越穩定。白虛線夾住後方 90° 的顯示缺口。<b>OFF 是條紋消失後的全暗期，12/20 的獨立無條紋試次見 DG，跨條件比較見 DH。</b>')
 body+='<div class="gh-grid'+(' gh-one' if single else '')+'">'
 for key in sets:
  side=key.split('-')[-1]
  if single:body+='<div class="gh-mat" style="--gh-color:#066e65"><div class="gh-cap"><strong>Light bar　閉迴路</strong><span>N = 7 · n = 70</span></div>'
  else:body+=intro(side,groups[key])
  body+='<div class="gh-plots">'
  for mode in ['on','off']:
   body+=f'<div class="gh-cell" data-gh-group="{key}" data-gh-phase="{mode}"></div>'
  body+='</div><div class="gh-compare" data-gh-delta="'+key+'"></div></div>'
 body+='''<div class="gh-scale"><b>每格<br>比例</b><div class="gh-track"><div></div><span></span></div></div></div>'''
 body+='<p class="gh-readout" aria-live="polite">R₁₅ 為平均向量長度（0–1），顏色表示每格的平均視窗比例。將游標停在格子上可看數值。</p>'
 if single:
  body+=note('亮條若能穩定個體各自的方向，亮點可分散在外圈，不必集中於 0°。')
 else:
  body+=note('前方集中會落在上緣，後方集中會落在下緣。暗條中心進入缺口時，兩側仍可能露出部分條紋。')
 body+=detail('取樣、對照與統計方法',f'''<p>{green}　{methods}。每 20 ms 取一次條紋相對方位 θ，每 15 s 視窗前進 1 s。每窗只取前進速率 ≥ 0.5 mm/s 的樣本，將 (sin θ, cos θ) 取平均，在單位圓內畫出終點。沒有前進樣本的窗略過，視窗不跨試次或 ON/OFF。前進速率採本報告 0.5 s 平滑估計，方位取原始虛擬角度後做圓形插值。OFF 沿用原座標，不重設零點。</p>
 <p>每隻將各格計數除以納入的總窗數，再跨隻等權平均。這裡採 21 × 21 格，亮度上限預設為 0.02。N 是隻數，n 是有有效窗的試次數。重疊窗只用於描繪分布。原研究補圖為 330°，本圖用實際 270°。僅有少量前進的窗也可能有很高的 R₁₅，可切換至至少 3 s 檢查。</p>
 <p>切到 ON 末 20 s 會顯示等長配對檢定。每次先平均各窗向量長度，對同次 ON、OFF 都可用者取差，再逐隻平均。雙尾精確符號翻轉檢定，五組做 Holm 校正。切換前進門檻時重新計算。標在圓圖下的 R₁₅ 是每隻所有有效窗平均再跨隻平均，與只用成對試次的 ΔR₁₅ 權重不同。</p>''')
 return body+control_details(data['areas'],name)+'</section>'
def control_details(areas,name):
 msg='全暗對照保留無條紋、低背景光的條件。' if name=='light' else '全亮對照保留亮背景與 270° 顯示邊界。當 18° 寬暗條中心達到 ±144°，整條已離開顯示區，後方佔時不代表能精準追蹤不可見的 180°。'
 return detail('12/20 無條紋對照與解讀',f'''<div class="gh-protocol"><p>{msg} 全亮與全暗各 2 隻，均為不同個體，不能當作同隻配對。末 20 秒暗期反映先前刺激消失後的行為。</p><p><a href="#population-control">DG　對照試次</a>　<a href="#chart-DH">DH　不同時窗的方向集中度</a>。圖中 15 秒窗另可限定至少 3 秒前進，以檢查停步影響。</p><p>{green} 圖說僅稱 blank screen，未列亮度。{methods} 在 Supplementary Fig. 1b–d 明確描述全暗條件。</p></div>''')
def targetPlot(data):
 g=data['steering']
 s=startfigure('DF','保留實際轉動，打亂起始角後還能靠近目標嗎？','隨機起始 · 以果蠅為比較單位')
 s+='''<div class="gh-linekey"><span>━━ 實際配對</span><span>┄┄ 同隻起始角打亂</span>每 2 s 一點，陰影為跨隻 ±1 SEM。誤差越小越接近目標。</div><div class="gh-pair">'''
 comparisons=[]
 for side,animals in g.items():
  diff=np.array([a['shuffled'][2]-a['error'][2]for a in animals.values()])
  comparisons.append(exact(diff))
 adjusted=holm(comparisons)
 for h0,(side,animals) in enumerate(g.items()):
  col=sea if side=='front' else rust
  s+=intro(side,animals)
  v=Plot((0,60),(0,180),'相對排定條紋起始時間（s）','距組別目標的最短角距（°）',np.arange(0,61,10),np.arange(0,181,30),W=510,H=300,top=17,left=60,right=19)
  v.bg+=box(v.X(10),v.u,v.r-v.X(10),v.b-v.u,col,op=.047)
  v.bg+=ln(v.X(10),v.u,v.X(10),v.b,gray,1,'4 3')
  xx=np.arange(1,60,2)
  for key,c in [('fake','#737d89'),('obs',col)]:
   D=np.array([row[key] for row in animals.values()]);mu=D.mean(0);err=sem(D)
   poly=' '.join(f'{u:.2f},{vv:.2f}'for u,vv in zip(v.X(np.r_[xx,xx[::-1]]),v.Y(np.r_[mu-err,(mu+err)[::-1]])))
   v.bg+=f'<polygon points="{poly}" fill="{c}" opacity=".135"/>'
   v.line(xx,mu,c,2.1,1,'同隻起始角重配' if key=='fake' else '實際','5 4' if key=='fake' else '')
   for tm,z,er in zip(xx,mu,err):v.g+=dot(v.X(tm),v.Y(z),c,2.8,f'{tm-1}–{tm+1} s　{z:.1f}° ± {er:.1f}°')
  actual,sim=np.mean([[a[k][2]for k in ['error','shuffled']]for a in animals.values()],0)
  p=adjusted[h0]
  v.fg+=txt(v.X(35),v.Y(159),f'10–60 s　{star(p)}　Holm p = {p:.3f}',12.5,ink,bold=650)
  s+=v.draw('距正前方 0°'if side=='front'else '距正後方 180°')
  s+=f'<div class="gh-errsum">10–60 s　實測 <b>{actual:.1f}°</b>　打亂 {sim:.1f}°　平均接近 <b>{sim-actual:.1f}°</b></div></div>'
 s+='</div>'
 rows='';significant=[]
 for side,animals in g.items():
  for k,a in animals.items():
   real,null0,p,adj=a['late'];phi=a['angleLate']
   if adj<.05:significant.append(f'{k}（{phi:+.1f}°，Holm p = {adj:.4f}）')
   rows+=f'<tr><th>{k}</th><td>{phi:+.1f}°</td><td>{real:.3f}</td><td>{null0:.3f}</td><td>{p:.5f}</td><td>{adj:.5f}　<b>{star(adj)}</b></td></tr>'
 s+=note('兩組的平均誤差都比打亂小，但組內檢定未達顯著。分組來自同批行為，僅供探索。另以不指定目標方向的個體檢定，<b>'+'、'.join(significant)+'</b> 的跨試次方向一致性高於打亂。H05 的均向落在前方 ±30° 以外。')
 s+=detail('如何打亂？查看 8 隻不預設目標的方向一致性檢定',f'''<p>保留逐次完整累積轉角與時間順序，把同一隻的十種起始角逐一配回每條軌跡。虛線是所有配法下的期望。實線和虛線先各自算每次的最短角距，再逐隻等權平均。首個時間點只使用有紀錄的部分。以 10–60 s 兩者之差做組內雙尾精確符號翻轉檢定，兩組做 Holm 校正。每組只有四隻，雙尾最小原始 p 為 0.125。組別來自同批行為，只作探索。</p>
 <p><b>個體檢定不使用分組或目標角。</b> 各試次先取 10–60 s 全部有效追蹤樣本的平均方向向量，再對十次向量等權平均取長度。檢驗實際配對是否比同隻的全部 10! 種配對更集中，單尾精確置換，8 隻做 Holm 校正。平均方向不一定落在預先指定的目標區。試次間起始角必須隨機可交換，數據為事後探索。</p><p>{bahl} 的閉迴路實驗也在試次前隨機設定暗條位置（{bmethod}）。這裡測試從不同起點建立方向的能力。{green} 的中途跳動則測試能否回到原來的方向。</p>
 <div class="gh-twrap"><table><thead><tr><th>果蠅</th><th>平均條紋方位</th><th>實測向量長度</th><th>打亂均值</th><th>原始 p</th><th>Holm p</th></tr></thead><tbody>{rows}</tbody></table></div>''')
 return s+'</section>'

css='''<style id="heading-style">
#population .gh-feature{margin:1.2rem 0 1.8rem;padding:16px 0 0;border-top:1px solid #adc6c1;scroll-margin-top:86px;font-variant-numeric:tabular-nums}
#population .gh-h4{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:6px 20px;font-size:1.1rem;line-height:1.5;margin:0 0 13px;color:#1b3935}
#population .gh-h4 b{color:#08796f}
.gh-h4 small{font-size:.84rem;color:#4e6a67;font-weight:500}
.gh-feature a{color:#086b61;text-decoration-color:#9bbfb9;text-underline-offset:3px}
.gh-tools,.gh-linekey{display:flex;align-items:center;justify-content:center;gap:8px 22px;flex-wrap:wrap;font-size:.87rem;color:#435b55;margin:.85rem auto}
.gh-buttons{display:flex;border:1px solid #b0c9c4;border-radius:6px;overflow:hidden}
.gh-buttons button{padding:7px 16px;border:0;cursor:pointer;color:#335956;background:white;font:inherit;font-weight:600}
.gh-buttons button[aria-pressed="true"]{background:#155d56;color:white}
.gh-buttons button:focus-visible{outline:2px solid #d49555;outline-offset:-3px}
.gh-tools label{cursor:pointer;display:flex;align-items:center;gap:.3rem}
.gh-tools input{accent-color:#08796f}
.gh-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) 63px;gap:21px;max-width:1300px;margin:1rem auto 0}
.gh-grid.gh-one{max-width:835px;grid-template-columns:minmax(0,1fr) 63px}
.gh-cell,.gh-mat{min-width:0}
.gh-cap{font-size:.94rem;display:flex;align-items:baseline;justify-content:space-between;gap:4px;flex-wrap:wrap;border-bottom:2px solid var(--gh-color);color:var(--gh-color);padding:4px 0 6px}
.gh-cap span{font-size:.83rem;color:#49635b}
.gh-plots,.gh-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.gh-pair{gap:28px}
.gh-pair .rv-card{padding:0}
.gh-pair .rv-card h6{margin:10px 0 .2rem}
.gh-cell{text-align:center}
.gh-cell h6{font-size:.9rem;color:#233d3b;line-height:1.5;margin:.7rem 0 .1rem}
.gh-svg{width:100%;height:auto;display:block;margin:auto;overflow:visible}
.gh-scale{display:flex;align-items:start;justify-content:center;flex-direction:column;gap:12px;font-size:.75rem;color:#3c5651}
.gh-scale b{line-height:1.35;font-weight:600}
.gh-track{display:flex;height:50%;width:100%;gap:5px;min-height:134px;max-height:265px;margin:3px 0 14px}
.gh-track>div{width:12px;background:linear-gradient(to top,#080302,#410807 22%,#9d1d15 44%,#e65021 63%,#fca637 80%,#fff38a 94%,#fffddb);border-radius:2px}
.gh-track>span{display:flex;flex-direction:column;justify-content:space-between;align-items:start;font-family:Arial,sans-serif;font-size:12px;line-height:1.1;margin:-4px 0;white-space:nowrap}
.gh-track i{font-style:normal}
.gh-scale small{font-size:12px}
.gh-metric{font-size:.94rem;color:#214844;font-weight:600}
.gh-small{font-size:.79rem;color:#536963}
.gh-compare,.gh-errsum{text-align:center;margin-top:.7rem;font-size:.86rem;padding:7px 5px;background:#f1f6f5;color:#2a514d;border-radius:5px}
.gh-errsum b{color:var(--gh-color)}
.gh-note,.gh-readout{font-size:.87rem;line-height:1.7;color:#385752;margin:.6rem auto;text-align:center;max-width:110ch;text-wrap:pretty}
.gh-readout{font-size:.81rem;color:#5d716e;margin-top:1.1rem}
.gh-feature .gh-info{padding:5px 11px;border:1px solid #dbe6e4;border-radius:6px;margin:8px auto;color:#324d48;font-size:.88rem;max-width:1130px;background:#fff}
.gh-info>summary{cursor:pointer;font-weight:600;color:#285d56;padding:3px 0}
.gh-info p{line-height:1.66;margin:.6rem 0}
.gh-info table{width:100%;border-collapse:collapse;text-align:left;font-size:.87rem}
.gh-info :is(th,td){border-bottom:1px solid #dce8e5;padding:6px 10px;vertical-align:top}
.gh-info thead{background:#eff6f4}
.gh-twrap{overflow:auto}
.gh-twrap :is(th,td){white-space:nowrap;text-align:right}
.gh-protocol td:first-child{width:24%}
.gh-info a{white-space:normal}
.gh-rlegend{display:flex;gap:6px 16px;justify-content:center;flex-wrap:wrap;font-size:.83rem;line-height:1.5;font-weight:600}
.gh-linekey span{font-weight:650;color:#244c44}
.gh-linekey span+span{color:#65747d}
@media(max-width:720px){.gh-pair{grid-template-columns:1fr}.gh-grid.gh-one{gap:6px;grid-template-columns:minmax(0,1fr) 53px}.gh-tools{gap:6px}.gh-compare,.gh-small{font-size:12px}.gh-cell h6{font-size:13px}.gh-track>div{width:8px}.gh-tools button{font-size:13px;padding:6px 10px}}
@media print{.gh-tools,.gh-readout{display:none}.gh-grid,.gh-pair{break-inside:avoid}.gh-track{print-color-adjust:exact}}
</style>'''
script=r'''<script id="heading-interaction">
(()=>{
const D=JSON.parse(document.getElementById('gh-model').textContent);
const stops=[[0,8,3,2],[.22,65,8,7],[.44,157,29,21],[.63,230,80,33],[.80,252,166,55],[.94,255,243,138],[1,255,253,219]];
function color(q){
  q=Math.max(0,Math.min(q,1));let j=1;
  while(j<stops.length-1&&q>stops[j][0])j++;
  const a=stops[j-1],b=stops[j],f=(q-a[0])/(b[0]-a[0]);
  return 'rgb('+[1,2,3].map(i=>Math.round(a[i]+(b[i]-a[i])*f)).join(',')+')';
}
let num=0;
function formatPanel(panel,arr,limit,mode){
  const d=arr[mode],M=d.hist.length,side=230/M,tag='ghc-'+(++num),center=151;
  const stage={on:'ON　全 60 s',end:'ON　末 20 s',off:'OFF　後 20 s 全暗'}[mode];
  let html='<h6>'+stage+'</h6><svg class="gh-svg" role="img" aria-label="'+stage+'，條紋相對方位與 15 秒向量長度的分布" viewBox="0 0 302 302"><defs><clipPath id="'+tag+'"><circle cx="151" cy="151" r="115"/></clipPath></defs><g clip-path="url(#'+tag+')" shape-rendering="crispEdges"><rect x="36" y="36" width="230" height="230" fill="#080302"/>';
  for(let j=0;j<M;j++)for(let i=0;i<M;i++){
    const p=d.hist[j][i],x=36+i*side,y=36+j*side,t=(p*100).toFixed(3)+'%';
    if(p>0)html+='<rect data-gh-val="'+t+'" x="'+x+'" y="'+y+'" width="'+(side+.06)+'" height="'+(side+.06)+'" fill="'+color(p/limit)+'"><title>此格占 '+t+'</title></rect>';
  }
  html+='</g><circle cx="151" cy="151" r="115" fill="none" stroke="#302923" stroke-width="1"/><g pointer-events="none"><path d="M69.68 232.32 L151 151 L232.32 232.32" stroke="white" stroke-width="1.7" stroke-dasharray="5 5" fill="none"/><circle cx="151" cy="151" r="2" fill="white" stroke="#563927" stroke-width=".8"/><g fill="#2a4240" font-family="Arial,Microsoft JhengHei,sans-serif" font-size="13" text-anchor="middle"><text x="151" y="24">0° 前</text><text x="151" y="287">180° 後</text><text x="17" y="156">−90°</text><text x="285" y="156">+90°</text></g></g></svg>';
  panel.innerHTML=html+'<div class="gh-metric">平均 R₁₅　'+d.meanR.toFixed(3)+'</div><div class="gh-small">N = '+d.N+'　n = '+d.n+'　'+d.windows.toLocaleString('en-US')+' 窗</div>';
}
function update(){
  const data=D[options.walk?'strict':'full'],max=options.hi ? .06 : .02;
  for(const box of document.querySelectorAll('.gh-vectors')){
    for(const b of box.querySelectorAll('[data-gh-on]'))b.setAttribute('aria-pressed',String(b.dataset.ghOn===options.mode));
    box.querySelector('[data-gh-walk]').checked=options.walk;
    box.querySelector('[data-gh-max]').checked=options.hi;
    box.querySelector('.gh-track span').innerHTML=[4,3,2,1,0].map(i=>'<i>'+(i===4?'≥':'')+(i?(max*i/4).toFixed(3):'0')+'</i>').join('');
    for(const el of box.querySelectorAll('.gh-cell'))formatPanel(el,data[el.dataset.ghGroup],max,el.dataset.ghPhase==='on'?options.mode:'off');
    for(const el of box.querySelectorAll('[data-gh-delta]')){
      const g=data[el.dataset.ghDelta],t=g.test;
      let diff=g.on.meanR-g.off.meanR;
      el.innerHTML=options.mode==='on'?'全期 R₁₅ 差（ON − OFF）　<b>'+(diff>=0?'+':'')+diff.toFixed(3)+'</b>　時長不同，僅作描述':'等長配對 ΔR₁₅　<b>'+(t.mean>=0?'+':'')+t.mean.toFixed(3)+'</b>　n = '+t.n+'　Holm p = '+t.holm.toFixed(4)+'　<b>'+(t.holm<.001?'***':t.holm<.01?'**':t.holm<.05?'*':'ns')+'</b>';
    }
  }
}
const options={walk:false,hi:false,mode:'on'};
for(const box of document.querySelectorAll('.gh-vectors')){
 const tip=box.querySelector('.gh-readout'),s=tip.textContent;
 box.querySelectorAll('[data-gh-on]').forEach(el=>el.onclick=()=>{options.mode=el.dataset.ghOn;update()});
 box.querySelector('[data-gh-walk]').onchange=e=>{options.walk=e.target.checked;update()};
 box.querySelector('[data-gh-max]').onchange=e=>{options.hi=e.target.checked;update()};
 box.querySelector('.gh-grid').onpointerover=e=>{
   const val=e.target.dataset.ghVal;
   tip.textContent=val?e.target.closest('.gh-cell').querySelector('h6').innerText+'　此格占 '+val+'　各隻等權平均':s;
 };
 box.querySelector('.gh-grid').onpointerleave=()=>tip.textContent=s;
}
update();
})();
</script>'''
def embed(source,data):
 Plot.number=0
 def mark(part,body):
  return '<!--green23-'+part+'-->'+body+'<!--/green23-'+part+'-->'
 source=re.sub(r'<!--green23-([a-z]+)-->.*?<!--/green23-\1-->','',source,flags=re.S)
 page=source
 for name,token in [('light','<section id="rv-v"'),('dark','<section class="duo-row tp-row" data-analysis="trajectory" id="dark-trajectory"'),('random','<section class="duo-row tp-row" data-analysis="trajectory" id="random-trajectory"')]:
  assert page.count(token)==1
  body=vectors(data,name)
  if name=='random':body+=targetPlot(data)
  page=page.replace(token,mark(name,body)+token)
 state={}
 for option in ['full','strict']:
  state[option]={}
  for g,val in data[option].items():
   state[option][g]={k:{j:vv for j,vv in row.items()if j not in ('bytrial','R','flycounts','delta')} for k,row in val.items()}
 token='<section id="paper-figure1"'
 tail=page.index(token);loc=page.rindex('</section>',0,tail)
 tools=css+'<script type="application/json" id="gh-model">'+json.dumps(state,allow_nan=False,separators=(',',':'))+'</script>'+script
 return page[:loc]+mark('setup',tools)+page[loc:]
def build_file(target,base):
 source=base.read_text('utf8')
 data=json.loads((hd/'data.json').read_text('utf8'))
 if 'areas' not in data:
  data['areas']=area_estimates({i:dict(np.load(hd/(i+'.npz')))for ids in groups.values()for i in ids})
 updated=embed(source,data)
 assert updated.split('<section id="population"')[0]==source.split('<section id="population"')[0]
 assert updated.split('<section id="paper-figure1"')[1]==source.split('<section id="paper-figure1"')[1]
 assert all(updated.count('data-fig="'+k+'"')==1 for k in ('DB','DC','DD','DF'))
 target.write_text(updated,encoding='utf8',newline='\n')
 print('Generated',target,len(updated))
if __name__=='__main__':
 # Input file is the curated cross-fly review. Regenerate only the Green-style additions.
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--render-only',action='store_true')
 parser.add_argument('--output',type=Path,default=project.parent/'index.html')
 args=parser.parse_args()
 if not args.render_only:
  for members in groups.values():
   for k in members:process(k)
  compute()
 build_file(args.output,project.parent/'index.html')
