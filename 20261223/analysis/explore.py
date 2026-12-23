"""12/20 control and exploratory charts for the 12/23 report."""
import json
import numpy as np
from peak_panels import Plot,txt,dot,ln,box,ink,sea,rust
from grid_response import epochs
def load(k):
 return json.loads((base/(k+'.json')).read_text('utf-8-sig'))
def setup(folder,new):
 global base,data,groups,rows,subjects
 base=folder;subjects=new
 data=load('chartdata');groups=data['groups'];rows=data['records']
 Plot.number=9000
def val(x):return f'{x:.3f}' if x is not None and np.isfinite(x) else '—'
def mean(k,name,i=None):
 a=np.array([v[name]for v in rows[k]],float)
 return np.nanmean(a if i is None else a[:,i],axis=0)
def duo(*pics):return '<div class="exgrid">'+''.join(pics)+'</div>'
def label(key,title,n,note,pics,caption):
 review='' if key=='DG' else f'<div class="exfeed" data-key="{key}"><button type="button" data-v="保留">保留</button><button type="button" data-v="不要">不要</button><input type="text" maxlength="500" aria-label="{key} 意見" placeholder="寫下 {key} 的意見"></div>'
 return f'<section class="excard" id="chart-{key}" data-fig="{key}"><div class="exhead"><div><b>{key}</b><h3>{title}</h3></div><span>{n}</span></div><p>{note}</p>{pics}<p class="exresult">{caption}</p>{review}</section>'
def table(header,body):
 return '<div class="extable"><table><thead><tr>'+''.join('<th>'+t+'</th>'for t in header)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(t)+'</td>'for t in row)+'</tr>'for row in body)+'</tbody></table></div>'
def legend(labels):
 return '<div class="exlegend">'+''.join(f'<span style="color:{c}">● {k}</span>'for k,c,_ in labels)+'</div>'
names={'grid':'光柵','sweep':'開迴路亮條','light':'閉迴路亮條','dark-front':'固定 F','dark-back':'固定 A','random-front':'隨機 F','random-back':'隨機 A','bright':'全亮','black':'全暗'}
cols=dict(zip(names,['#4267ac','#6d5bb3','#2269a4','#007e70','#c05632','#309882','#ad542c','#947116','#485565']))
keys=list(names)[2:]
def dots(title,assays,measure,yname,ylim,yt=None,dec=2):
 n=len(assays)
 v=Plot((-.54,n-.46),ylim,'實驗條件',yname,[(i,names[g])for i,g in enumerate(assays)],yt,W=580,H=296,left=65,bt=53,top=30,right=16)
 for i,g in enumerate(assays):
  ids=groups[g];c=cols[g];z=np.array([measure(k)for k in ids])
  for k,x,y in zip(ids,np.linspace(i-.24,i+.24,len(ids)),z):
   v.g+=dot(v.X(x),v.Y(y),c,4.4,f'{k}　{y:+.4f}',.93)
  mu=z.mean()
  v.g+=ln(v.X(i-.28),v.Y(mu),v.X(i+.28),v.Y(mu),ink,2.3)
  v.err([i],[mu],[np.std(z,ddof=1)/np.sqrt(len(z))])
  v.fg+=txt(v.X(i),16,f'{mu:.{dec}f}',12,c,bold=700)
 return v.draw(title)
def lines(title,labs,x,xname,yname,lim,xt,phase=None):
 v=Plot((min(x[0]-.22,min(xt)),max(x[-1]+.22,max(xt))),lim,xname,yname,xt,W=505,H=255,left=62,bt=49,top=19,right=22)
 if phase:
  x0=v.X(phase);v.bg=box(x0,v.u,v.r-x0,v.b-v.u,'#eff2f5')+v.bg+ln(x0,v.u,x0,v.b,'#8d9099',1.2,'3 3')
  v.fg+=txt((x0+v.r)/2,13,'末暗期',11)
 for name,c,ys in labs:
  a=np.array(ys,float);mu=np.nanmean(a,0) if a.ndim==2 else a
  if a.ndim==2:v.err(x,mu,np.nanstd(a,0,ddof=1)/np.sqrt(len(a)),c)
  v.line(x,mu,c,2,.95,name);v.dots(x,mu,c,3.2,name)
 return v.draw(title)
def controls():
 gs=['bright','black'];body=[]
 for g in gs:
  for k in groups[g]:
   a=mean(k,'total');b=mean(k,'post')
   body.append([f'<a href="#daily-control-{k}">{k}</a>',names[g],len(rows[k]),f'{a[1]:.1f}',f'{a[0]:.2f}',f'{a[2]:.1f}',val(mean(k,'R15')),val(mean(k,'r')),f'{b[0]:.2f}'])
 plots=[]
 for i,title,yname in [(0,'平移速率','平移速率（mm/s）'),(1,'有效行走比例','行走時間比例（%）')]:
  labs=[(names[g],cols[g],np.stack([mean(k,'profile')[:,i] for k in groups[g]]))for g in gs]
  ymax=103 if i else max(12,np.ceil(max(np.nanmax(a) for _,_,a in labs)*1.05))
  plots.append(lines(title,labs,np.arange(2.5,80,5),'實驗開始後時間（s）',yname,(0,ymax),[0,15,30,45,60,80],60))
 t=table(['個體','條件','試次','行走（%）','平移（mm/s）','角速率（°/s）','前進 R₁₅','全時 R₆₀','末暗平移（mm/s）'],body)
 return label('DG','全亮與全暗下的自發行走','各 N = 2 · n = 20','先全暗 3 秒，接著 60 秒無條紋，最後全暗 20 秒。每 5 秒一點，先平均每隻的 10 次試驗，再畫跨隻平均 ± SEM。R 為方向集中度（0–1），越高越集中。',legend(labs)+duo(*plots)+t,'全亮組平均行走 67.8%，全暗組 50.0%。計入停步時，兩組 60 秒的方向集中度均約 0.32。兩組各只有兩隻，僅作描述。<a href="#chart-DH">DH 另比較前進時的方向集中度</a>。')
def day(k):
 g='bright' if k in groups['bright'] else 'black'
 meta=load(k);v=rows[k];pics=[]
 for i,name,yl in [(0,'平均平移速率','平移速率（mm/s）'),(1,'有效行走時間','行走時間比例（%）')]:
  a=[m['total'][i] for m in v];b=[m['post'][i] for m in v]
  labs=[('實驗 60 秒',cols[g],a),('末暗 20 秒','#9a849a' if g=='black' else '#617289',b)]
  pics.append(lines(name,labs,np.arange(1,11),'試次編號',yl,(0,104 if i else 1.1*max(a+b)),list(range(1,11))))
 t=[]
 for j,(rec,mt) in enumerate(zip(v,meta),1):
  a=rec['total'];b=rec['post']
  t.append([j,f'{mt["on"]["valid"]:.1f}',f'{a[1]:.1f}',f'{a[0]:.2f}',f'{a[2]:.1f}',val(rec['R15']),val(a[3]),f'{b[1]:.1f}',f'{b[0]:.2f}'])
 body=table(['試次','有效（s）','行走（%）','平移（mm/s）','角速率（°/s）','前進 R₁₅','全時 R₆₀','末暗行走（%）','末暗平移（mm/s）'],t)
 return f'<details class="test" id="daily-control-{k}"><summary class="test-head"><h4><span>12/20 · {names[g]} · test {subjects[k]["test"]}</span><span class="test-meta">{k} · N = 1 · n = 10 · 行走中位數 {np.median([a["on"]["walk"]for a in meta]):.1f}%</span></h4></summary>'+legend(labs)+duo(*pics)+body+'</details>'
def epochs_for(k,t):return epochs(dict(np.load(base/f'{k}-{t}.npz')),t)
def sweep():
 trial=load('K06');t=[];labs=[]
 for j,mt in enumerate(trial,1):
  a,b,h,n,secs=data['k6'][j-1];arr=epochs_for('K06',j)
  c=['#6b7b93','#cc6336','#047f70'][j-1]
  speeds=np.unique(arr[:,2]);mu=np.array([arr[arr[:,2]==s,4].mean()for s in speeds])
  labs.append(('T'+str(j),c,mu))
  t.append([f'T{j}',f'{mt["on"]["walk"]:.2f}',f'{secs:.1f}',f'{a:+.2f}',f'{b:+.2f}',f'{h:+.2f}'])
 lim=max(20,10*np.ceil(1.15*np.max(np.abs([a[2]for a in labs]))/10))
 left=lines('各速度的原始轉向反應',labs,speeds,'亮條有號速度（°/s）','平均有號轉速（°/s）',(-lim,lim),[-36,-24,-12,0,12,24,36])
 right=lines('行走比例隨試次增加',[('行走','#146e75',[t['on']['walk']for t in trial])],np.arange(1,4),'試次編號','有效行走時間比例（%）',(0,65),[1,2,3])
 body=legend(labs)+duo(left,right)+table(['試次','行走（%）','靜止刺激前進（s）','左移轉速（°/s）','右移轉速（°/s）','半差（°/s）'],t)
 return '<details class="test" id="daily-sweep-K06"><summary class="test-head"><h4><span>12/20 · test 01</span><span class="test-meta">K06 · 3 個 trial · 僅逐隻 · 行走量低</span></h4></summary>'+body+'<p class="exnote">第 1 次在刺激靜止時沒有達到前進門檻的樣本，無法按三次等權估計主峰，因此顯示原始轉速。半差為（右移 − 左移）÷ 2，不受同隻共用的常數校正影響。</p></details>'
def qc():
 stats=load('revision20/walking');t=[]
 for k in ['I01','I02','I08','J05','J06','J07','J08','K06']:
  m=load(k+'_session');q=m['qc'];vs=[]
  for j in (1,2,3):
   a=epochs_for(k,j)
   vs.append((a[a[:,2]>0,4].mean()-a[a[:,2]<0,4].mean())/2)
  status=('保留'+(' · '+'、'.join(q['flags']) if q['flags']else ''))if q['keep']else '僅逐隻 · '+'、'.join(q['reasons'])
  t.append([k,m['fly']['test'],str(q['good'])+'/3',str(q['high'])+'/3',f"{q['walk']:.1f}",f"{stats[k]['walking']:+.2f}" if k in stats else '—',f'{np.mean(vs):+.2f}',status])
 return '<details><summary>品質篩選 · 8 隻保留 6 隻</summary>'+table(['個體','Test','追蹤合格','末暗期重度偏側','行走中位數（%）','前進主峰（°/s）','半差（°/s）','群體分析'],t)+'</details><p class="exnote">K06 的行走比例中位數為 13.0%，低於 20% 門檻。見 <a href="#daily-sweep-K06">逐隻結果</a> 與 <a href="#chart-DL">加入 K06 後的比較（DL）</a>。</p>'

def stability():
 def ok(t):return t['R15'] is not None and t['R60'] is not None
 def calc(k,m):return np.mean([t[m]for t in rows[k]if ok(t)])
 n=sum(ok(t)for g in keys for k in groups[g]for t in rows[k])
 pics=[dots(title,keys,lambda k:calc(k,m),'平均方向向量長度（0–1）',(-.015,1.06),np.arange(0,1.01,.2))for m,title in [('R15','15 秒滑動窗 · R₁₅'),('R60','同一批試次的完整 60 秒 · R₆₀')]]
 return label('DH','觀察時間拉長，方向還能維持嗎？',f'N = 27 · n = {n}/270','兩圖只取前進速度 ≥ 0.5 mm/s 的時間。每 15 秒窗至少前進 3 秒，窗距 1 秒。先平均同一次試驗的窗，再平均同隻試次。兩圖使用相同試次。',duo(*pics),'全亮組平均 R 從 0.62 降至 0.29，全暗組從 0.41 降至 0.23，閉迴路亮條從 0.82 降至 0.63。R 越高，方向越集中，單看 R 無法判斷是否朝向條紋。')
def offset():
 def change(k,i):return mean(k,'post',i)-mean(k,'end',i)
 pics=[]
 for i,title,yname in [(0,'平移速率的變化','末暗期 − 實驗末段（mm/s）'),(2,'絕對角速率的變化','末暗期 − 實驗末段（°/s）')]:
  z=[change(k,i)for g in keys for k in groups[g]]
  pics.append(dots(title,keys,lambda k:change(k,i),yname,(min(z)*1.25,max(z)*1.2),dec=1))
 return label('DI','熄燈後，哪些果蠅走得更快、轉得更多？','N = 27 · n = 270','同一次試驗的末暗 20 秒減去實驗最後 20 秒，正值代表增加。全暗對照的前後兩段都沒有亮燈。角速率取絕對值。',duo(*pics),'固定與隨機起始暗條的後方組共 8 隻，每隻的平移與轉向速率都上升。全亮對照兩隻也都上升，亮度切換可能影響這項反應。')
def turn():
 def rho(k):return np.nanmedian(np.array([t['rho']for t in rows[k]],float))
 n=sum(t['rho'] is not None for g in names for k in groups[g]for t in rows[k])
 count=sum(rho(k)<0 for g in names for k in groups[g])
 pics=[dots(title,gs,rho,'側移速度與轉速的 Spearman ρ',(-1,.5),[-1,-.75,-.5,-.25,0,.25,.5])for title,gs in [('光柵、亮條與對照',['grid','sweep','light','bright','black']),('暗條分組',keys[1:5])]]
 return label('DJ','側移與轉向的方向有關嗎？',f'N = 41 · n = {n}/312','將實驗期切成不重疊的 0.5 秒片段，保留有效時間 ≥ 0.45 秒且平均前向速度 ≥ 0.5 mm/s 者。每次至少 8 段，計算側移速度（Δx/Δt）與有號轉速的相關，逐隻取試次中位數。',duo(*pics),f'{count}/41 隻呈負相關。光柵與開迴路亮條的 14 隻，即使只看刺激靜止段也全為負。步態或球面追蹤都可能產生這種關聯，尚無法直接歸因於視覺反應。')
def repeat():
 pics=[]
 for mode in ('dark','random'):
  v=Plot((-1,1),(-1,1),'前 5 次平均 cos θ（無單位）','後 5 次平均 cos θ（無單位）',[-1,-.5,0,.5,1],[-1,-.5,0,.5,1],W=451,H=322,top=17,left=60,right=25)
  v.bg+=ln(v.X(0),v.u,v.X(0),v.b,'#91a6a5',1,'4 3')
  v.g+=ln(v.X(-1),v.Y(-1),v.X(1),v.Y(1),'#cbd4d5',1.2,'3 4')
  agree=0
  for g in [mode+'-front',mode+'-back']:
   for k in groups[g]:
    vals=[t['cosine']for t in rows[k]]
    a,b=np.mean(vals[:5]),np.mean(vals[5:]);agree+=int(a*b>0)
    v.g+=dot(v.X(a),v.Y(b),cols[g],4.3,f'{k}　{a:+.3f} → {b:+.3f}')
    shift={'H03':(-8,-9),'B05':(8,4),'G03':(-9,10),'I05':(8,-7),'H05':(9,16),'C04':(8,-9),'B01':(7,-9),'G02':(-7,-9),'B04':(-7,-8),'J04':(8,13),'H01':(8,-9),'H02':(-8,14),'C03':(10,14),'D02':(-8,3)}
    dx,dy=shift.get(k,(7,-9))
    if k in ('H05','C04'):v.g+=ln(v.X(a),v.Y(b),v.X(a)+dx*.83,v.Y(b)+dy*.68,cols[g],.9)
    v.fg+=txt(v.X(a)+dx,v.Y(b)+dy,k,11.5,cols[g],anchor='end' if dx<0 else 'start',bold=650)
  pics.append(v.draw(('固定起始' if mode=='dark' else '隨機起始')+f' · {agree}/8 隻前後同號'))
 return label('DK','前五次的方向偏好，後五次還一致嗎？','各 N = 8 · n = 80','θ 為暗條相對正前方的角度。每次取第 10–60 秒，依有效時間加權平均 cos θ。正值偏前，負值偏後。綠色與橘色標出原先的前方組與後方組，斜虛線代表前後相等。',duo(*pics),'固定起始 8/8 隻前後同號，隨機起始 5/8 隻。接近零時，微小的改變也會換號。這項比較反映偏好的重現性，尚無法判斷是否主動重新定位。')
def sensitivity():
 st=load('revision20/sw_stats')['flies']
 vals=np.array([a['pair'][0]['half']for a in st]);kk=np.mean(data['k6'],0)[2]
 after=np.r_[vals,kk]
 v=Plot((-.53,1.53),(0,36),'開迴路亮條納入範圍','轉速半差（°/s）',[(0,'原篩選 6 隻'),(1,'加入 K06 共 7 隻')],W=450,H=257,top=25)
 for i,xx in enumerate([vals,after]):
  for j,va in enumerate(xx):v.g+=dot(v.X(i+np.linspace(-.22,.22,len(xx))[j]),v.Y(va),rust if j==6 else sea,4.5,('K06' if j==6 else st[j]['id'])+f'　{va:.3f}')
  v.err([i],[xx.mean()],[xx.std(ddof=1)/np.sqrt(len(xx))])
  v.g+=ln(v.X(i-.23),v.Y(xx.mean()),v.X(i+.23),v.Y(xx.mean()),ink,2.5)
  v.fg+=txt(v.X(i),15,f'{xx.mean():+.2f}',12,ink,bold=700)
 fig=Plot((-.38,2.38),(-7,17),'K06 試次編號','轉速半差（°/s）',[(j,'T'+str(j+1))for j in range(3)],W=450,H=257,top=25)
 for i,rr in enumerate(data['k6']):
  y=rr[2];fig.g+=box(fig.X(i)-21,min(fig.Y(y),fig.Y(0)),42,max(abs(fig.Y(0)-fig.Y(y)),1),sea if y>=0 else rust)
  fig.fg+=txt(fig.X(i),fig.Y(y)+(-8 if y>=0 else 15),f'{y:+.2f}',12,bold=650)
 return label('DL','低行走量的 K06 對群體結果影響多大？','N = 6 → 7 · n = 18 → 21','半差 =（右移時轉速 − 左移時轉速）÷ 2。左圖每個長條代表一次試驗。右圖每點一隻，橘點為 K06，兩欄共用原有六隻。',duo(fig.draw('K06 的三次反應'),v.draw('加入前後的平均半差')),f'K06 的行走比例從 0.16% 升到 55.84%，三次平均半差為 {kk:+.2f}°/s。加入後，群體平均由 {vals.mean():+.2f} 降至 {after.mean():+.2f}°/s，方向維持不變。')
def extras():
 return '''<section class="chapter" id="explore"><header class="chapter-head"><p class="period">12/20　探索分析</p><h2>其他行為觀察</h2><p>DH–DL 為候選圖。散點圖每點一隻，橫線為平均，誤差棒為 ± SEM。N 為果蠅數，n 為試次數。這些探索性比較未另作顯著性檢定。</p></header>
 <div class="exnav"><a href="#chart-DH">DH　方向穩定度</a><a href="#chart-DI">DI　熄燈反應</a><a href="#chart-DJ">DJ　側移與轉向</a><a href="#chart-DK">DK　偏好重現</a><a href="#chart-DL">DL　低行走量</a></div>
 <div class="exnote">F 為 fixation，A 為 anti-fixation。固定與隨機起始各組 N = 4，閉迴路亮條 N = 7，全亮與全暗各 N = 2。光柵 N = 8，開迴路亮條 N = 6。<a href="#population-control">查看對照試次 DG</a></div>'''+stability()+offset()+turn()+repeat()+sensitivity()+'''<div class="exexport"><button type="button" id="excopy">複製選圖與意見</button><span id="exmsg">意見儲存在本機瀏覽器，請複製後貼回對話。</span><textarea id="extext" hidden readonly aria-label="選圖內容"></textarea></div></section>'''
