"""One-line results from individual records. Chart values take priority over inferred endpoints."""
import re
import numpy as np
from lib import get as dataset,groups,cache,read
from streamline import span,replace,take
from curate import cap,fold,get,sub,tidy,many
from functools import lru_cache
@lru_cache(None)
def data(tag):return dataset(tag)
def nums(g):
    return [[float(tidy(x).replace('−','-')) for x in row[4:6]] for row in [re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)for r in re.findall(r'<tr[^>]*>(.*?)</tr>',g,re.S)] if len(row)>=8]
def results(tag,k,fig,records,trial):
    if tag in ('grid','sweep'):
        if k=='K06':return ['第三次試驗的轉速半差達 +12.96 °/s，前兩次為 +0.01 和 −3.01 °/s。','三次行走比例依序為 0.16%、13.01% 和 55.84%。']
        a=np.array(nums(fig[0]));assert a.shape==(3,2),(k,a)
        half=f'{sum(a[:,0]>0)}/3 次右移時轉速高於左移，平均半差 {a[:,0].mean():+.2f} °/s。'
        if tag=='sweep':
            return [half,f'各次亮條速度與轉速的 Pearson r 介於 {a[:,1].min():.3f} 和 {a[:,1].max():.3f}，扣除固定偏移後數值相同。']
        return [half,'光柵移動時行走比例為 68.5%，靜止時為 64.2%。','72 個移動段的刺激速度和平均轉速呈正相關（r = 0.538，ρ = 0.487）。','相同試次內也有大幅變化，第一次試驗的首段由靜止時 −10.6 變為移動時 −141.3 °/s。','光柵起動後，左移和右移的平均轉速往相反方向分開。','視動指數 OI 由第一次的 0.315 升至第三次的 0.558。','全移動期逐幀 r 為 0.372，快速轉向時為 0.490。','左移時有 61.9% 的時間向左轉，右移時有 51.7% 向右轉。','轉速集中在低速區，兩側都能見到高速轉向。','分箱後，較快的左移光柵通常伴隨較負的轉速。','同一光柵速度下仍出現多種轉速，刺激速度只能解釋部分變異。','三次試驗的逐幀 r 依序為 0.25、0.33 和 0.53。','轉速和轉向加速度的波形相似度隨刺激條件改變。','由慢至快，追隨增益由 5.65 降至 1.81。','平均絕對轉速為 45.77 °/s，最快 20% 的平均為 138.38 °/s。']
    rec=records[k]
    tot,end,post=[np.array([o[ph]for o in rec]) for ph in ['total','end','post']]
    m,e,p=map(lambda a:np.nanmean(a,axis=0),(tot,end,post))
    walk=f'實驗期行走佔 {m[1]:.1f}%，末暗期佔 {p[1]:.1f}%。'
    if tag=='control':return [f'實驗期與末暗期的平均平移速率分別為 {m[0]:.2f} 和 {p[0]:.2f} mm/s。',walk]
    if k=='L06':return [f'全期、末 20 秒及末暗的平均 R₁ 依序為 {m[3]:.3f}、{e[3]:.3f} 和 {p[3]:.3f}。',walk]
    tr=trial[k]
    g=next(j for j in groups if k in groups[j]);back=g.endswith('back')
    d=data(g);i=d['ids'].index(k)
    h={n:z[i]for n,z in d.items() if isinstance(z,np.ndarray)}
    bubble=f'各次 R₁ 介於 {tot[:,3].min():.2f} 與 {tot[:,3].max():.2f}，行走比例中位數為 {np.median(tot[:,1]):.1f}%。'
    cat=f'{sum(o["category"].startswith("uni")for o in tr)}/{len(tr)} 次判定為單峰。'
    off=f'熄燈前後各 20 秒的平均平移速率分別為 {e[0]:.2f} 和 {p[0]:.2f} mm/s。'
    start=f'實驗和末暗各自開始後的前 20 秒，R₁ 分別為 {h["m"][0,2,0]:.2f} 和 {h["m"][1,2,0]:.2f}。'
    dist=np.array([o['displacement'] for o in rec])
    last=[f'全期平均平移速率 {m[0]:.2f} mm/s，絕對轉向速率 {m[2]:.1f} °/s。',f'第 {tot[:,1].argmax()+1} 次行走最多，佔有效時間的 {tot[:,1].max():.1f}%。',f'第 {dist.argmax()+1} 次起終點距離最大，為 {dist.max():.1f} mm。']
    if tag=='light':
        ca,cb=h['cv'][:,1:,0].mean(0)
        y=h['sp1'][:,16:21]
        cv=re.findall(r'全時 · (?:5|60) s；1 隻，\d+ 個有效窗 · ([\d.]+)',tidy(fig[7]))
        win=f'觀察窗為 5 秒和 60 秒時，平均 R₁ 分別為 {cv[0]} 和 {cv[1]}。' if len(cv)>=2 else f'全期平均 R₁ 為 {m[3]:.3f}。'
        return [bubble,f'前 10 秒預測後 10 秒的平均分數，亮條末段為 {ca:.2f}，末暗為 {cb:.2f}。',f'{sum(end[:,3]>post[:,3])}/10 次的亮條末段 R₁ 高於同次末暗。',f'峰位對齊後，亮條末 20 秒的平均路徑終點距原點 {abs(h["xy1"][-1]):.1f} mm。',f'亮條末段在峰位 ±25° 內的逐秒平均佔時為 {h["dens1"][16:21].sum(0).mean():.1f}%。',f'亮條末段停在峰位 ±25° 內的時間中，有 {100*y[:5].sum()/y.sum():.1f}% 的速率低於 5 mm/s。',f'完整 60 秒對齊後，平均路徑終點距原點 {abs(h["xy0"][-1]):.1f} mm。',win,cat,off,start]+last
    err=h['err'].mean(0);val=h['target'][:,0];width=45 if back else 30
    occ=h['bf'][0,abs(np.arange(-177.5,180,5))<width].sum()
    a=h['m'][:,0,0];deg=(np.argmax(h['polar'][0])*30+(180 if back else 0))%360-180
    bw=h['bw'][0,0]
    heat=[]
    for j,measure in enumerate(['平移速率','角速率','平移與轉向速率比']):
        h0=h['hist'+str(j)][0];n=h0.shape[-1]
        angle=((np.argmax(h0.sum(0))+.5)*360/n+(180 if back else 0))%360-180
        c=h0.sum(1).cumsum();idx=np.searchsorted(c,c[-1]*.5)
        limit=(idx+1)*[1.125,10.5,0][j] if j<2 else np.geomspace(.01,10.01,41)[idx+1]-.01
        heat.append(f'實驗期至少一半時間的{measure}低於 {limit:.3g} '+['mm/s','°/s','mm/°'][j]+f'，佔時最多的方位區間以 {angle:.0f}° 為中心。')
    return [f'最初和最後 2 秒的平均目標角距分別為 {err[0]:.1f}° 和 {err[-1]:.1f}°。',f'{sum(h["target"][:,2]>0)}/10 次的目標佔時高於同起點打亂值。',f'前 20 秒按時間加權，目標中心 ±{width}° 內的佔時為 {occ:.1f}%。',f'平均目標佔時為 {val.mean():.1f}%，與打亂值相差 {h["target"][:,2].mean():+.1f} 個百分點。']+([f'第 10–60 秒，重配起點的角距減實測角距平均為 {np.nanmean(h["sherr"][:,5:]-h["err"][:,5:]):+.1f}°。'] if tag=='random' else [])+[f'前 3 次與末 3 次的平均目標佔時分別為 {val[:3].mean():.1f}% 和 {val[-3:].mean():.1f}%。',f'合併軌跡所得的實驗期與末暗 R₁ 分別為 {a[0]:.2f} 和 {a[1]:.2f}。',cat,off,bubble]+heat+[start,f'以 30° 分箱，實驗期佔時最高的方向是 {deg:.0f}°。',f'實驗期在目標區內平均前進 {bw[2]:.1f} mm、後退 {bw[3]:.1f} mm。']+last
def per_test(s,folder):
    records=read(cache/'chartdata.json')['records'];trial=read(cache/'all_trials.json')
    changes=[]
    for m in re.finditer(r'<details class="test" id="daily-(\w+)-(\w+)">',s):
        a,b=span(s,m[0],m.start());g=s[a:b];tag,k=m.groups()
        mark='<figure ' if '<figure ' in g else '<div class="rv-card"'
        figs=list(many(g,mark))
        lines=results(tag,k,figs,records,trial)
        assert len(lines)==len(figs),(k,len(figs),len(lines))
        parts=[];i=0
        for j,(f,note) in enumerate(zip(figs,lines)):
            l,r=span(g,mark,i);i=r
            if tag=='light' and k!='L06' and j==1:
                f=take(f,'<div class="read-panel">',[1,2],3).replace('--cols: 3','--cols: 2').replace('--cols:3','--cols:2')
            if '</h5>'in f:f=f.replace('</h5>','</h5>'+cap(note),1)
            else:f=f[:-6]+cap(note)+'</div>'
            parts.append((l,r,f))
        g=replace(g,parts)
        if '<div class="extable">'in g:
            old=get(g,'<div class="extable">');g=g.replace(old,fold('各次數值',old))
        changes.append((a,b,g))
    assert len(changes)==42,len(changes)
    s=replace(s,changes)
    s=s.replace('每次取亮條期 60 秒內的有效追蹤時間，包含停步。', '亮條期 60 秒含停步。')
    s=s.replace('每次 60 秒</span></div>','每次 60 秒</span></div>'+cap('五次平均平移 1.13 mm/s、絕對轉向 15.59 °/s，第一次兩者皆最高。'),1)
    return s
