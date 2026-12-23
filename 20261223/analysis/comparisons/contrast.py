from lib import *
import re,html
from functools import lru_cache
def adjust(vals):
 vals=np.asarray(vals);good=np.isfinite(vals);res=np.full_like(vals,np.nan,dtype=float)
 if np.any(good):res[good]=holm(vals[good]) if good.sum()>1 else vals[good]
 return res
def complete(a,b):
 z=np.concatenate([a,b]).reshape(len(a)+len(b),-1)
 if z.shape[1]>1:z=z[:,np.isfinite(z).all(0)]
 z=z[np.isfinite(z).all(1)] if not z.shape[1] else z
 return z
def mult(a,b):
 z=complete(a,b);n=len(a)
 if not z.shape[1]:return np.nan
 if z.shape[1]==1:
  z=z.ravel();x=z[:n];y=z[n:];x=x[np.isfinite(x)];y=y[np.isfinite(y)]
  return perm(x,y) if min(len(x),len(y))>=2 else np.nan
 w=weights(n,len(b))
 # Preserve the Euclidean statistic without expanding permutations x flies x bins.
 z=z-z.mean(0)
 gram=z@z.conj().T
 dist=np.sqrt(np.maximum(0,np.real(((w@gram)*w).sum(1))))
 return np.mean(dist>=dist[0]-1e-10)
def paired(a,b):
 z=(np.asarray(a)-np.asarray(b)).reshape(len(a),-1)
 if z.shape[1]==1:return exact(z.ravel())
 z=z[:,np.isfinite(z).all(0)]
 if not z.shape[1]:return np.nan
 sg=np.array(list(itertools.product([-1,1],repeat=len(z))))
 dist=np.linalg.norm(sg@z,axis=1)
 return np.mean(dist>=dist[0]-1e-10)
def matrix(d,key):
 t=d['tag'];m=d['m'];w=d['w'];s=d.get('sectors');dark=t!='light'
 if key=='unit':return [(x+' · 15 s 向量分布',d['unit'][:,i]) for i,x in enumerate(['全期','末段','末暗'])]
 if key in ('w','win'):
  ys=[('目標佔時（%）',avg(d['windows'],1))] if dark else []
  ys+=[('R₁',avg(w[:,:,:,0],1))]
  return [(name+'　'+x,y[:,i])for name,y in ys for i,x in enumerate(['0–20 s','20–40 s','40–60 s','末暗 20 s'])]
 if key=='v':return [('全期 R₁',avg(d['all'][:,:,0,0],1)),('末段 R₁',avg(w[:,:,2,0],1)),('末暗 R₁',avg(w[:,:,3,0],1))]
 if key=='x':return [('末段 − 末暗 ΔR₁',avg(w[:,:,2,0]-w[:,:,3,0],1))]
 if key=='y':
  ss=d['sc'][:,:,1]
  return [(q+' · '+lab,avg(ss[:,:,j,i],1)*scale) for i,scale,lab in [(0,1,'全時 R₁'),(2,1,'行走 R₁'),(4,100,'行走比例（%）')]for j,q in enumerate(['全期','末暗'])]
 if key=='z':return [(q+' − 末暗 ΔR₁',avg(d['sc'][:,:,i,0,0]-d['sc'][:,:,i,1,0],1))for i,q in enumerate(['末段','全期'])]
 if key=='ab':
  y=avg(d['cv'],1)
  return [('30→30 s 分數',y[:,0,0]),('10→10 s 分數',y[:,1,0]),('末暗 10→10 s 分數',y[:,2,0]),('兩半峰位差（°）',y[:,1,1]),('末暗峰位差（°）',y[:,2,1])]
 if key in ['ac','bi']:return [(lab+' · '+q+' R₁',m[:,ph,k,i])for k,ph,lab in [(0,0,'全期'),(1,0,'末段'),(1,1,'末暗')]for i,q in enumerate(['全時','行走'])]
 if key in ('xy','ang','sp','dens'):
  return [(q+' · '+{'xy':'平面路徑','ang':'平均方向向量','sp':'速率分布','dens':'逐秒分布'}[key],d[key+str(i)])for i,q in enumerate(['全期','末段','末暗自身峰','末暗沿用峰'])]
 if key=='ak':return [(lab+' · 8 個時窗',d['ten'][:,:,j])for j,lab in [(0,'全時 R₁'),(1,'行走 R₁'),(3,'行走比例')]]
 if key=='ap':return [(lab+' · 80 s 時程',avg(d['prof'][:,:,:,j],1))for j,lab in enumerate(['原始平移','原始轉向','平滑平移','平滑轉向'])]
 if key=='speed':return [(lab+' · '+q,d['speed'][:,ph,j])for j,lab in enumerate(['行走時前進','轉向時旋轉','全時平移','全時旋轉'])for ph,q in enumerate(['全期','末暗'])]
 if key=='trace':return [('距目標角距（°）',avg(d['err'],(1,2))),('每秒圓形向量',avg(d['trace'],1))]
 if key=='df':return [('原序角距（°）',avg(d['err'][:,:,5:],(1,2))),('重配角距（°）',avg(d['sherr'][:,:,5:],(1,2))),('10–60 s 改善（°）',df(d))]
 if key in ('bc','be','bb','bd','bh'):
  z=d['target'];full=avg(z,1)
  if key=='bc':return [('前五次 Δ 佔時（pp）',avg(z[:,:5,2],1)),('後五次 Δ 佔時（pp）',avg(z[:,5:,2],1))]
  if key=='be':return [('實測 − 打亂（pp）',full[:,2])]
  if key=='bd':return [('全期 · 10° 方位分布',d['hd'])]
  if key=='bh':return [('十次 · '+lab,z[:,:,k])for k,lab in [(2,'相對增量'),(0,'目標佔時'),(3,'行走目標佔時')]]
  return [('全期目標佔時（%）',full[:,0]),('打亂目標佔時（%）',full[:,1]),('實測 − 打亂（pp）',full[:,2])]
 if key=='bf':
  out=[]
  for i,r in enumerate([45 if d['back'] else 30,10]):
   v=d['bf'][:,i,abs(np.arange(-177.5,180,5))<r].sum(1)
   out.extend([(f'±{r}° 區內（%／°）',v/(2*r)),(f'±{r}° 區外（%／°）',(100-v)/(360-2*r))])
  return out
 if key=='bl':return [(q+' · 方位分布',d['h10'][:,j,k])for j,k,q in [(0,0,'全期'),(0,1,'末段'),(1,0,'末暗')]]
 if key.startswith('hist'):return [(lab+' · '+q,d['hist'+str(3*j+int(key[-1]))][:,ph])for j,lab in enumerate(['方位','身體方向'])for ph,q in enumerate(['全期','末暗'])]
 if key=='bu':return [(lab,m[:,0,2,k])for k,lab in enumerate(['全時 R₁','行走 R₁','軸向 R₂','行走比例（%）','平移速率（mm/s）'])]
 if key=='bw':return [(q+' · '+lab,d['bw'][:,0,i,j])for j,lab in enumerate(['佔時（%）','淨前進（mm）','前進距離（mm）','後退距離（mm）'])for i,q in enumerate(['區內','區外'])]
 if key in ['bv','fold']:
  z=d['polar']
  if key=='fold':
   alt=get(t.replace('front','back'),d['ctl'])['polar']
   z=(z+alt)/2 if d['ctl']else np.concatenate((z,alt))
   z=z[:,:,:6]+z[:,:,6:]
  return [(q+' · '+('180° 軸向'if key=='fold'else '360° 方位'),z[:,ph])for ph,q in enumerate(['全期','末暗'])]
 if key=='bx':return [(q+' · '+lab,d[k][:,:,i])for i,q in enumerate(['方位','身體方向'])for k,lab in [('velocity','速度曲線'),('duration','觀察時間')]]
 raise KeyError(key)
def pp(q):return f'{star(q)}　p = {q:.4f}' if np.isfinite(q) else '資料不足'
def pname(g):return ('全暗'if g['tag']=='light'else '全亮')if g['ctl']else ('亮條'if g['tag']=='light'else '暗條')
def small(title,a,b,pv,ds):
 # Each SVG shows the experimental and independent control flies on one y scale.
 t=f'<div class="ct-single"><strong>{title}</strong>'
 if np.ndim(a)>1:
  return t+f'<svg class="ct-dist" viewBox="0 0 238 48"><path d="M 30 33 V 26 H 208 V 33" stroke="#37454d" fill="none"/><text x="119" y="18" text-anchor="middle" font-size="14">{pp(pv)}</text><circle cx="30" cy="40" r="4" fill="{ds[0]["color"]}"/><circle cx="208" cy="40" r="4" fill="{ds[1]["color"]}"/></svg></div>'
 t+='<svg class="ct-dots" viewBox="0 0 240 142" role="img" aria-label="'+title+' '+pp(pv)+'">'
 aa=[u[np.isfinite(u)]for u in (a,b)]
 lo=min(0,min([min(v.min(),avg(v)-se(v))for v in aa]));hi=max(0,max([max(v.max(),avg(v)+se(v))for v in aa]))
 if 'R₁'in title and lo==0 and hi<=1:hi=1
 if '（%）'in title and lo==0 and hi<=100:hi=100
 if hi==lo:hi=lo+1
 def y(z):return 109-64*(z-lo)/(hi-lo)
 def txt(x,y,s,c='#293c43',size=12):return f'<text x="{x}" y="{y}" fill="{c}" text-anchor="middle" font-size="{size}">{s}</text>'
 t+=f'<path d="M88 31 V25 H187 V31" fill="none" stroke="#344348" stroke-width="1.1"/>'+txt(138,17,pp(pv),size=13)
 for g in (lo,hi):
  t+=f'<path d="M49 {y(g)} H229" stroke="#dae3e2"/>'+txt(25,y(g)+4,f'{g:.3g}')
 if lo<0 and hi>0:t+=f'<path d="M49 {y(0)} H229" stroke="#96aba9" stroke-dasharray="2 2"/>'+txt(25,y(0)+4,'0')
 for x,vals,d in zip([88,187],[a,b],ds):
  col=d['color'];n=len(vals);mu=avg(vals);e=se(vals)
  for j,z in enumerate(vals):
   if np.isfinite(z):t+=f'<circle cx="{x+((j+.5)/n-.5)*42}" cy="{y(z)}" r="3.6" fill="{col}" opacity=".66"><title>{d["ids"][j]}　{z:.5g}</title></circle>'
  if np.isfinite(e):
   t+=f'<path d="M{x-5} {y(mu+e)}h10 M{x} {y(mu+e)}V{y(mu-e)} M{x-5} {y(mu-e)}h10 M{x-11} {y(mu)}h22" stroke="#162927" fill="none" stroke-width="1.7"/>'
  t+=txt(x,133,pname(d)+' '+f'{mu:.3g}',col,12.8)
 return t+'</svg></div>'
def grid(title,records,ds,kind=None):
 ps=[mult(a,b)for name,a,b in records];adj=adjust(ps)
 tag='Holm 校正' if len(ps)>1 else '單一比較，原始 p'
 if kind=='ab':
  adj=np.r_[adjust(ps[:3]),adjust(ps[3:])];tag='預測分數 3 項、角差 2 項分別做 Holm'
 if kind=='ac':
  adj[2]=ps[2]
  adj[[0,1,3,4,5]]=adjust(np.asarray(ps)[[0,1,3,4,5]])
  tag='末段全時 R₁ 用原始 p，另 5 項做 Holm'
 if kind=='bb':
  raw=[perm(score(x),score(y))for x,y in (pair(k)for k in tags[1:])]
  adj[0]=holm(raw)[tags[1:].index(ds[0]['tag'])]
  adj[1:]=adjust(ps[1:]);tag='目標佔時跨 4 組做 Holm，另 2 項分開校正'
 if kind=='bf':
  adj=adjust(np.asarray(ps)[::2]).repeat(2);tag='區內外互補，按 2 個角寬做 Holm'
 if kind=='y':
  adj=np.concatenate([adjust(ps[j:j+2])for j in range(0,len(ps),2)]);tag='各指標的兩時期做 Holm'
 cols=3 if len(ps) in (5,6) else min(len(ps),4)
 t=f'<div class="ct" data-ct="{title}"><div class="ct-head">{title}<span>精確置換檢定 · {tag}</span></div><div class="ct-set" style="--ct:{cols}">'
 for (lab,a,b),pv in zip(records,adj):t+=small(lab,a,b,pv,ds)
 t+='</div>'
 if any(np.ndim(a)>1 for lab,a,b in records):t+='<div class="ct-note">曲線或分布比較整組平均值的歐氏距離。每隻提供一組數值，未逐格檢定。</div>'
 return t+'</div>'
def report(ds,key):
 a,b=[matrix(d,key) for d in ds]
 rows=[(n,x,y)for (n,x),(q,y)in zip(a,b)]
 assert len(rows)==len(a)==len(b)
 s=grid('同期組間比較' if key in ['w','win','v']else '獨立對照比較 · 實驗期' if key in ['bu','bw'] else '獨立對照比較',rows,ds,key)
 ix=[]
 if key in ['w','win']:ix=[(i,i//4*4+3)for i in range(len(a))if i%4!=3]
 if key in ['unit','v','bl']:ix=[(0,2),(1,2)]
 if key in ['ac','bi']:ix=[(i,4+i%2)for i in range(4)]
 if key in ['y','speed','bv','fold']:ix=[(i,i+1)for i in range(0,len(a),2)]
 if key in ['xy','dens','ang','sp']:ix=[(1,2),(1,3)]
 if key in ['hist0','hist1','hist2']:ix=[(0,1),(2,3)]
 if key=='df':ix=[(1,0)]
 if key=='ab':ix=[(0,2),(1,2),(3,4)]
 if key=='ak':
  ix=[(i+7*j,6+7*j)for j in range(3) for i in range(6)]
  a,b=[sum(([ (f'{lab} {10*i}–{10*i+10} s',d['ten'][:,i,q])for i in range(6)]+[('末暗 20 s',d['m'][:,1,1,q])]for q,lab in [(0,'全時'),(1,'行走'),(3,'行走比例')]),[])for d in ds]
 if key=='win':s=grid('同期組間比較 · 目標佔時',rows[:4],ds)+grid('同期組間比較 · 方向集中度',rows[4:],ds)
 if ix and key not in ['w','win','ac','bi','ab']:
  names=[a[i][0]+(' 對 '+a[j][0] if key in ['xy','dens','ang','sp','df']else '')for i,j in ix]
  head='重配與原順序'if key=='df'else '各時窗對末暗 20 s' if key=='ak'else '同隻配對 · 各項對末暗 20 s'
  if key=='ak':head='全時 R₁、行走 R₁ 與行走比例 · 10 秒窗對末暗 20 秒，窗長不同，供參考'
  if key=='ak':s+='<details class="ct-more"><summary>各 10 秒窗對末暗 20 秒的配對檢定</summary>'
  s+='<div class="ct-in"><b>'+head+(' · 原始 p' if len(ix)==1 else ' · Holm 校正')+'</b>'
  for data,d in zip((a,b),ds):
   raw0=[paired(data[i][1],data[j][1]) for i,j in ix]
   val=adjust(raw0) if key!='ak' else np.concatenate([adjust(raw0[j:j+6])for j in range(0,18,6)])
   s+=f'<div><strong style="color:{d["color"]}">{pname(d)}</strong>'+''.join(f'<span>{n}　{pp(p)}</span>'for n,p in zip(names,val))+'</div>'
  s+='</div>'
  if key=='ak':s+='</details>'
 return s

def extra(s,code,db):
 vals=[{n:float(val) for n,val in re.findall(r'<title>([A-Z]\d{2})\s+([+-]?\d+\.?\d*)</title>',q)}for q in s.split('</svg>')[:2]]
 labs=['15 s 窗 R₁','60 s 全期 R₁'] if code=='DH'else ['Δ 平移（mm/s）','Δ 轉向（°/s）']
 labels=['亮條','固定起始 · 前方','固定起始 · 後方','隨機起始 · 前方','隨機起始 · 後方']
 rows=[]
 for i,tag in enumerate(tags):
  ds=db[tag]
  for lab,q in zip(labs,vals):
   a,b=[np.array([q[k]for k in d['ids']]) for d in ds]
   rows.append((labels[i]+' · '+lab,a,b,ds))
 ps=adjust([mult(u,v)for t,u,v,g in rows])
 out='<div class="ct"><div class="ct-head">獨立對照比較<span>按圖內逐隻數值做置換檢定 · 10 項 Holm 校正</span></div><div class="ct-set" style="--ct:2">'
 for (t,u,v,g),pv in zip(rows,ps):out+=small(t,u,v,pv,g)
 return s.replace('</section>',out+'</div></div></section>')
