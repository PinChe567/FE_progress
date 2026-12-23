"""One independent observation per fly. Trial comparisons within a single recording are exploratory."""
from collections import defaultdict
from itertools import combinations,product
from pathlib import Path
from html import escape
import math,re,csv,json
import numpy as np
from weekly_inputs import lit,PRIOR,CACHE
from functools import lru_cache

@lru_cache(None)
def signs(n):
    # A simultaneous reversal of all pairs leaves the two-sided statistic unchanged.
    return np.array([(1.,)+q for q in product((-1.,1.),repeat=n-1)])

def paired(diff):
    d=np.asarray(diff,float)
    d=d.reshape(len(d),-1)
    d=d[np.isfinite(d).all(axis=1)]
    if len(d)<2:return None
    assert len(d)<=16
    # Mean difference, or squared Euclidean length of the mean difference
    # between two complete normalised distributions. Never test pixels as replicates.
    H=d@d.T
    S=signs(len(d))
    val=np.einsum('ij,ij->i',S@H,S)
    obs=val[-1]
    return float(np.mean(val>=obs-1e-11*max(1.e-14,float(val.max()))))

def independent(x,y):
    x,y=np.array(x,float),np.array(y,float)
    if not np.isfinite(np.r_[x,y]).all():return None
    z=np.r_[x,y]; idx=range(len(z)); n=len(x)
    obs=abs(x.mean()-y.mean())
    vals=[abs(z[list(a)].sum()/n-(z.sum()-z[list(a)].sum())/len(y)) for a in combinations(idx,n)]
    return float(np.mean(np.array(vals)>=obs-1e-12))

def mark(p):
    return '—' if p is None else '***' if p<.001 else '**' if p<.01 else '*' if p<.05 else 'ns'
def fmt(p):
    if p is None:return '無法估計'
    return 'p < 0.0001' if p<.0001 else 'p = '+format(p,'.4g')
def holm(ps):
    valid=[i for i,x in enumerate(ps) if x is not None]
    ret=[None]*len(ps)
    if valid:
        for i,q in zip(valid,lit.multiple_testing([ps[j] for j in valid],'holm')):ret[i]=float(q)
    return ret

def invert():
    with (PRIOR/'data/fig1_inverted.csv').open(encoding='utf-8-sig') as fp:
        rows=[r for r in csv.DictReader(fp) if r['matched_27']=='1']
    def group(k):
        return independent(*[[float(r[k]) for r in rows if r['posture']==p] for p in ('upright','inverted')])
    return holm([group('median_walking_pct'),group('axis_excess_walking_pp'),
                 paired([float(r['mean_R2_all'])-float(r['mean_R2_walking']) for r in rows]),
                 paired([float(r['paired_R2_on_walking'])-float(r['paired_R2_off_walking']) for r in rows if r['paired_R2_on_walking']])])

def measure(stage,audit,jobs,distributions):
    def data(k):return json.loads((stage/'assets'/(k+'.js')).read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
    flies={f['sample']:f for f in audit['flies']}
    records=data('assay-readouts')['flies']
    book=data('notebook-one-data')['flies']
    progress={s['sample']:s['trials'] for s in data('fixation-learning-data')['sessions']}
    grid={s['sample']:s for s in data('cohort-grid-data')}
    gn=data('notebook-grid-data')['flies']
    poster=data('bar-poster-data')
    full=json.loads((CACHE/'all_trials.json').read_text(encoding='utf8'))
    pooled={r['sample']:r['phases'] for r in data('cohort-bars-data')}
    out={}
    for plate,(kind,names,daily) in jobs.items():
        group=[flies[k] for k in names]
        res={}
        def family(tag,values):
            ps=list(values.values())
            for label,p,q in zip(values,ps,holm(ps)):
                res[label]=dict(raw=p,p=q,family=tag,total=len(ps))
        def rows(fn):
            return np.array([[fn(t) for t in records[k]] for k in names],float)
        def units(diff):
            x=np.asarray(diff,float)
            return x[0] if daily else np.nanmean(x,axis=1)
        def test(diff):return paired(units(diff))
        if daily:
            r=group[0]
            res['primary']=dict(raw=r['raw_p'],p=r['holm20'],family='個體主檢定',total=len(audit['flies']))
        else:
            r=audit['main_groups'][kind]
            res['primary']=dict(raw=r['raw_p'],p=r['holm4'],family='群體主檢定',total=4)
        if kind=='grid':
            family('光柵次要指標',dict(walking=paired([grid[k]['motion']['walk_pct']-grid[k]['static']['walk_pct'] for k in names]),
              early=test(rows(lambda t:t['late']-t['early'])),oi=test(rows(lambda t:t['oi']))))
            trialstats={}
            for key in ('pearson','spearman','regress','slope'):
                def read(t):return t[key][0][2] if key in ('pearson','spearman') else t[key][0]
                trialstats[key]=paired([read(gn[k]['trials'][2])-read(gn[k]['trials'][0]) for k in names])
            family('光柵第 3 與第 1 次',trialstats)
            family('光柵分箱斜率',{'fit'+str(i):paired([gn[k]['regress'][i]['slope'] for k in names]) for i in (0,2)})
            # Third (right) versus first (left) row; keep each animal's full probability vector.
            pr=[]
            for k in names:
                m=np.array(grid[k]['matrix'],float)
                m/=m.sum(1,keepdims=True)
                pr.append(m)
            z=np.array(pr)
            family('光柵三種狀態的轉向分布',{'dir'+str(i)+str(j):paired(z[:,i]-z[:,j]) for i,j in [(0,1),(2,1),(2,0)]})
            out[plate]=res
            continue
        d=distributions[tuple(names)]
        if kind=='light':
            def pref(fn):return rows(lambda t:fn(t['preference']))
            family('亮條偏好維持',dict(
                cv=test(pref(lambda t:t['cvOn']['score']-t['cvOff']['score'])),
                drift=test(pref(lambda t:t['cvOn']['drift']-t['cvOff']['drift']))))
            family('亮條行走片段',dict(walkR=test(rows(lambda t:t['pair_walk'][0]-t['pair_walk'][1] if t['pair_walk'] else None))))
            family('亮條峰位對齊',dict(
                near=test(pref(lambda t:t['on']['near']-t['off']['near'])),
                transfer=test(pref(lambda t:t['on']['near']-t['transfer']['near'])),
                aligned=paired(d['light'][0]-d['light'][1]),carry=paired(d['light'][0]-d['light'][2]),
                slow=paired(d['slow'][0]-d['slow'][1])))
        else:
            family('暗條前方與均勻分布',dict(narrow=test(rows(lambda t:t['bahl10']-100/18)),
                                      wide=test(rows(lambda t:t['wide']-100/6))))
            if kind=='random':
                family('隨機起始角',dict(converge=test(rows(lambda t:t['late']-t['start']))))
            early={}
            for key in ('excess','front','walk'):
                z=np.array([[t[key] for t in progress[k]] for k in names],float)
                early['early'+key]=independent(z[0,:3],z[0,-3:]) if daily else paired(np.nanmean(z[:,-3:],axis=1)-np.nanmean(z[:,:3],axis=1))
            family('暗條首三次與末三次',early)
            for part in ('full','win'):
                vals={}
                for moving,field in (('all','R'),('walk','Rwalk')):
                    diff=np.array([[[r[part+'_'+ph][field] for ph in ('on','off')] for r in full[k]] for k in names],float)
                    vals[part+moving]=test(diff[:,:,0]-diff[:,:,1])
                    if not daily:
                        for stat in ('equal','pooled'):
                            vals[part+moving+stat]=paired([pooled[k][part+'_on'][moving][stat]-pooled[k][part+'_off'][moving][stat] for k in names])
                family('階段 R₁ '+part,vals)
            if daily:
                family('等長窗原始熱圖',{f'trial1{c}':paired(d[f'trial1{c}'][0]-d[f'trial1{c}'][1]) for c in (2,3)})
            else:
                family('暗條明暗方位',{'hist'+str(j):paired(d['angles'+str(j)][0]-d['angles'+str(j)][1]) for j in [0,1]})
            family('暗條方位與速度',{'bearing':paired(d['bearing'][0]-d['bearing'][1])})
            for m in ('speed','angular_speed','speed_ratio'):
                family('明暗聯合分布 '+m,{c+'_'+m:paired(d[c+'_'+m][0]-d[c+'_'+m][1]) for c in ('heading','bar','body_motion_angle')})
        # Pair corresponding trials before averaging inside an animal.
        def nb(fn):
            return np.array([[fn(t,u) for t,u in zip(book[k]['states']['on']['trials'],book[k]['states']['off']['trials'],strict=True)] for k in names],float)
        def diff(a,b):return a-b if a is not None and b is not None else None
        metric_order=(0,2,1,3,4,5)
        pairs={};ratio={};windows={};phase={}
        for i,k in enumerate(metric_order):
            if i<5:
                v=np.array([[[t[ph][k] for ph in ('on','off')] for t in book[name]['matched']] for name in names],float)
                pairs['pair'+str(i)]=test(v[:,:,0]-v[:,:,1])
                # Ratio is descriptive when the ON value is zero; only finite ratios enter.
                with np.errstate(invalid='ignore',divide='ignore'):
                    ratio['ratio'+str(i)]=test(np.where(v[:,:,0]>1e-6,v[:,:,1]/v[:,:,0]-1,np.nan))
            windows['ten'+str(i)]=test(nb(lambda t,u:diff(t['ten'][-1][k],u['ten'][0][k])))
            phase['phase'+str(i)]=test(nb(lambda t,u:diff(t['metrics'][k],u['metrics'][k])))
        family('ON 與 OFF 起始窗',pairs)
        family('OFF/ON 與 1',ratio)
        family('熄燈前後各十秒',windows)
        family('完整 ON 與 OFF',phase)
        family('ON 前後半段',{'half'+str(i):test(nb(lambda t,u:diff(t['half'][0][k],t['half'][1][k]))) for i,k in enumerate([0,2])})
        if daily:
            bins=np.array([t['cells'] for t in poster['flies'][names[0]]],float)
            def available(x):
                return np.ma.masked_invalid(x).mean(axis=1).filled(np.nan)
            family('熄燈前後各二十秒',{'bins'+str(i):paired(available(bins[:,:10,k])-available(bins[:,10:,k])) for i,k in enumerate((3,4,2))})
        if kind!='light':
            # Compare time-normalised movement, since 60 s ON and 20 s OFF have unequal durations.
            family('前方區域明暗比較',{'sector'+str(i):test(nb(lambda t,u:t['sector'][0][i]/(t['metrics'][-1] if i else 1)-u['sector'][0][i]/(u['metrics'][-1] if i else 1))) for i in range(4)})
            family('方位與軸向分布',dict(direction=test(nb(lambda t,u:np.subtract(t['directed'],u['directed']))),
                axis=test(nb(lambda t,u:(np.subtract(t['directed'],u['directed']).reshape(2,6)).sum(0)))))
        out[plate]=res
    return out


CSS="""<style>
.cmp-key{font-size:.85rem;line-height:1.65;color:#395d53;margin:.45rem 0 .6rem}
.sig-bracket{cursor:help;font-family:Arial,sans-serif}
.sig-bracket:hover line{stroke-width:2.25}
</style>"""
KEY="""<p class="cmp-key"><b>橫線連接比較的兩組</b>　* p &lt; 0.05　** p &lt; 0.01　*** p &lt; 0.001　ns 未達顯著。移到互動圖的橫線上可查看 p 值。<br>跨果蠅每隻等權。主要方向檢定採單尾，其他比較採雙尾，同組多項檢定採 Holm 校正。單隻檢定只描述該次紀錄。</p>"""

# A rule is bound to the two tick labels actually drawn. No annotations on time series,
# deltas, single-sample distributions or heatmaps. Preserve all tests in the methods log.
def draw_pairs(source,title,tests):
    rules=[
        ('光柵左右移動',('光柵左移','光柵右移'),['primary']),
        ('同樣是五秒',('靜止 5 s','移動 5 s'),['walking']),
        ('早晚反應',('0–0.5 s','1–5 s'),['early']),
        ('同一個 trial，亮著',('ON 末 20 s','OFF 首 20 s'),['primary','walkR']),
        ('前半段選',('ON 末 20 s','OFF 首 20 s'),['cv','drift']),
        ('前方停留與',('同起點打亂','實測'),['primary']),
        ('隨機起始後',('起始','末 20 s'),['converge']),
        ('從 ON、OFF 各自的起點算起｜R',('ON 首窗','OFF 首窗'),['pair'+str(i) for i in range(5)]),
        ('同一階段的',('前 30 s','30–60 s'),['half0','half1'])]
    rule=next((r for r in rules if title.startswith(r[0])),None)
    if not rule:return source
    _,labels,keys=rule
    found=[]
    def paired_graph(m):
        svg=m[0]
        ticks=re.findall(r'<text x="([^"]+)" y="174"[^>]*>([^<]*)</text>',svg)
        if tuple(txt for x,txt in ticks)!=labels:return svg
        key=keys[len(found)]
        found.append(key)
        st=tests[key]
        p=st['p']
        if p is None:return svg
        x1,x2=(float(x) for x,txt in ticks)
        x=(x1+x2)/2
        hint=('ON · ' if key.startswith('half') else '')+' ↔ '.join(labels)+' · '+('Holm ' if st['total']>1 else '')+fmt(p)
        sig=mark(p)
        size,baseline=(18,14.5) if p<.05 else (11.5,10.8)
        # Make space above the y-axis title, without changing the chart's domain or data coordinates.
        assert 'viewBox="0 -24 348 231"' in svg,title
        if key.startswith('half'):
            # OFF occupies the first window only, so explicitly identify the ON comparison.
            svg=svg.replace('>各階段時間窗</text>','>各階段時間窗（橫線僅比較 ON）</text>')
        group=(f'<g class="sig-bracket" role="img" aria-label="{escape(hint)}" data-test="{key}" data-p="{p:.12g}">'
          f'<title>{escape(hint)}</title><rect x="{x1-3:g}" y="-4" width="{x2-x1+6:g}" height="23" fill="transparent"/>'
          f'<line x1="{x1:.4f}" x2="{x2:.4f}" y1="15" y2="15" stroke="#111" stroke-linecap="round" stroke-width="1.55"/>'
          f'<text x="{x:.4f}" y="{baseline}" fill="#111" text-anchor="middle" font-size="{size}" font-weight="700">{sig}</text></g>')
        return svg[:-6]+group+'</svg>'
    # Reserve equal vertical space across a whole row, including the adjacent descriptive chart.
    source=source.replace('viewBox="0 0 348 207"','viewBox="0 -24 348 231"')
    source=source.replace('<text x="44" y="13"','<text x="44" y="-10"')
    source=re.sub(r'<svg [^>]*>.*?</svg>',paired_graph,source,flags=re.S)
    assert found==keys,(title,found,keys)
    return source

def annotate(page,results):
    current=None
    details=defaultdict(dict)
    scopes=re.compile(r'<details class="test" id="(daily-\w+-\w+)"|<div role="tabpanel" id="(population-\w+)"|<section id="(paper-figure1)"|<figure\b.*?</figure>',re.S)
    def draw(m):
        nonlocal current
        source=m[0]
        if not source.startswith('<figure'):
            current=next(x for x in m.groups() if x)
            return source
        if 'stimulus-guide' in source:return source
        if current=='paper-figure1':
            return source
        title=re.search('<h5 class="sized"><span>(.*?)</span>',source)[1]
        daily=current.startswith('daily-')
        tests=results[current]
        def add(key,name,at=-1):
            details[current].setdefault(key,(title,name))
        def primary(name='實測 vs. 打亂',at=-1):add('primary',name,at)
        if title.startswith(('光柵換方向','光柵左右移動','逐刺激段的','光柵起動','左右轉速半差')):
            primary('右移 vs. 左移 · 轉速')
        elif title.startswith('同樣是五秒'):
            add('walking','移動 vs. 靜止 · 行走比例',1)
            for code,tag in zip(('01','21','20'),('左移 vs. 靜止','右移 vs. 靜止','右移 vs. 左移')):add('dir'+code,tag+' · 轉向分布')
        elif title.startswith('已知刺激方向'):
            for code,tag in zip(('01','21','20'),('左移 vs. 靜止','右移 vs. 靜止','右移 vs. 左移')):add('dir'+code,tag+' · 轉向分布')
        elif title.startswith('早晚反應'):
            add('early','早期 vs. 晚期',0);add('oi','OI vs. 0',1)
        elif title.startswith('光柵速度對轉速與'):
            for j,i in enumerate((0,2)):add('fit'+str(i),'斜率 vs. 0',j)
        elif title.startswith('三次 trial'):
            for i,key in enumerate(('pearson','spearman','regress','slope')):add(key,'第 3 次 vs. 第 1 次',i)
        elif title.startswith(('亮條出現','熄燈前後的朝向','全時段集中度差')):
            primary('ON vs. OFF · 全時 R₁')
        elif title.startswith('同一個 trial，亮著'):
            primary('ON vs. OFF',0);add('walkR','ON vs. OFF',1)
        elif title.startswith('前半段選'):
            add('cv','ON vs. OFF',1);add('drift','ON vs. OFF',2)
        elif title.startswith(('把每次 trial','相對角度隨','峰值對齊後')):
            add('near','峰位 ±30° · ON vs. OFF')
            add('transfer','沿用 ON 峰 · ON vs. OFF')
        elif title.startswith('峰值附近的'):
            add('aligned','各自對齊 · ON vs. OFF 分布')
            add('carry','沿用 ON 峰 · ON vs. OFF 分布')
            add('slow','低於 1 mm/s 佔時')
        elif title.startswith(('本次紀錄的','固定起點後','隨機起點後','前方佔時差')):
            primary()
        elif title.startswith('前方停留與'):
            add('narrow','±10° vs. 均勻',0);add('wide','±30° vs. 均勻',0);primary(at=1)
        elif title.startswith('暗條方位分布與'):
            add('wide','±30° vs. 均勻',0);add('narrow','±10° vs. 均勻',1)
        elif title.startswith('隨機起始後'):
            add('converge','起始 vs. 末 20 秒')
            if not daily:
                source=source.replace('起始 43.5°，末 20 s 87.9°。','<strong>末段偏角較大，與靠近正前方的預期相反。</strong>起始 43.5°，末 20 s 87.9°。')
        elif title.startswith('重複 trial 後'):
            for i,k in enumerate(('excess','front','walk')):add('early'+k,'首三次 vs. 末三次',i)
        elif title.startswith('逐次平均與'):
            for j,ph in enumerate(('full','win')):
                for i,what in enumerate(('all','walk')):
                    for mode,text in [('','逐次'),('equal','等權'),('pooled','按秒')]:
                        if daily and mode:continue
                        add(ph+what+mode,('全期' if not j else '20 秒')+' · '+('全時' if not i else '行走')+text+' ON vs. OFF')
        elif title.startswith('熄燈前後：'):
            for i,j in enumerate((0,1,3)):
                add('bins'+str(i) if daily else 'ten'+str(j),'熄燈前後各 20 秒' if daily else '熄燈前後各 10 秒',i)
        elif title.startswith('完整刺激期與'):
            add('hist0','全期 ON vs. OFF 分布');add('hist1','等長 20 秒 ON vs. OFF 分布')
        elif title.startswith(('條紋方位與平移','不同方位與速率')):
            if title.startswith('不同方位'):
                add('trial12','20 秒條方位分布 · ON vs. OFF');add('trial13','20 秒航向分布 · ON vs. OFF')
            else:add('bearing','ON vs. OFF · 方位 × 速率分布')
        elif title.startswith('原版 Bin10'):
            add('phase4','原始平移均值 · ON vs. OFF');add('phase5','原始角速率均值 · ON vs. OFF')
        elif title.startswith('有效觀察時間落'):
            add('heading_speed','ON vs. OFF · 等比例化後的分布')
        elif title.endswith('與方向的時間分布'):
            j={'平移速率':0,'角速率':1,'平移／轉向比':2}[title.split('與')[0]]
            for axis,text in zip(('heading','bar','body_motion_angle'),('航向','條方位','移動方向')):
                add(axis+'_'+('speed','angular_speed','speed_ratio')[j],text+'分布 · ON vs. OFF')
        elif title.startswith(('把 trial 合','偏好角、集中度')):
            add('phase0','全時 R₁ · ON vs. OFF');add('phase1','行走 R₁ · ON vs. OFF')
            if title.startswith('偏好角'):
                add('phase3','全期行走比例 · ON vs. OFF')
        elif title.startswith('刺激到熄燈'):
            for i in range(6):add('ten'+str(i),'熄燈前後各 10 秒',i)
        elif title.startswith('同一階段的'):
            for i in range(2):add('half'+str(i),'ON 前 30 秒 vs. 後 30 秒',i)
        elif title.startswith('從 ON、OFF'):
            for i in range(5):
                if '比值' in title:
                    add('ratio'+str(i),'平均比值 vs. 1',2*i)
                    add('pair'+str(i),'平均差 vs. 0',2*i+1)
                else:add('pair'+str(i),'ON vs. OFF',i)
        elif title.startswith('條的方向與'):
            add('direction','360° 分布 · ON vs. OFF');add('axis','軸向分布 · ON vs. OFF')
        elif title.startswith('條在正前方'):
            for i,k in enumerate(('前方佔時','前區淨位移 / s','前區前進 / s','前區後退 / s')):add('sector'+str(i),k+' · ON vs. OFF')
        elif title.startswith(('平移與轉動','十次 trial 的運動')):
            add('phase4','平移均值 · ON vs. OFF');add('phase5','角速率均值 · ON vs. OFF')
        return draw_pairs(source,title,tests)
    page=scopes.sub(draw,page)
    page=page.replace('</head>',CSS+'</head>',1).replace('</p></header>','</p>'+KEY+'</header>',1)
    assert KEY in page
    return page,details



def paper_stats(results,audit):
    from timing import get_timing
    from history_timing import recent
    from supplementary import groups_for,timing_by_assay
    by=timing_by_assay(groups_for(audit),recent())
    stim=holm([independent(by[0][:,j],by[i][:,j]) for j in (0,1) for i in (1,2,3)])
    d=get_timing()['sessions']
    later=np.array([[np.median([r[k] if k!='q' else r[k][0] for r in rows]) for k in ('start','q','top')] for rows in d.values()])
    t=holm([paired(later[:,0]-later[:,i]) for i in (1,2)])
    main={k:results['population-'+k] for k in ['grid','light','dark','random']}
    groups={kind:[r for r in audit['flies'] if r['condition']==kind and audit['qc'][r['sample']]['keep']] for kind in ['dark','random','grid']}
    effects=[[r['effect'] for r in groups[k]] for k in ('dark','random')]
    pos=invert()
    return dict(primary={k:v['primary']['p'] for k,v in main.items()},
                walking=main['light']['walkR']['p'],cv=main['light']['cv']['p'],
                convergence=main['random']['converge']['p'],near=main['light']['near']['p'],
                threshold=[main[k]['wide']['p'] for k in ('dark','random')],
                learning=[main[k]['earlyexcess']['p'] for k in ('dark','random')],
                oi=paired([np.mean([t['oi'] for t in f['trials']]) for f in groups['grid']]),
                fixedrandom=independent(*effects),posture=pos,latency=t,stim=stim,
                gridturn=[main['grid'][k]['p'] for k in ('dir01','dir21','dir20')])

def bracket(ax,x1,x2,p,h=.88,size=5.65):
    if p is None:return
    tr=ax.get_xaxis_transform()
    ax.plot([x1,x2],[h,h],transform=tr,color='#111111',lw=.84,zorder=15,clip_on=False,solid_capstyle='round')
    ax.text((x1+x2)/2,h+.01,mark(p),transform=tr,ha='center',va='bottom',fontsize=size+(1.45 if p<.05 else 0),
            fontweight='bold',color='#111111',clip_on=False,zorder=16)

def label_main(fig,stats):
    ps=stats['primary']
    def axes(title):
        return [a for a in fig.axes if a.get_title(loc='left')==title]
    for title,p in [('Peak stability',stats['cv']),('27° dual bars',stats['posture'][0]),('Axis strength',stats['posture'][2]),('Convergence',stats['convergence'])]:
        ax,=axes(title)
        if title=='Peak stability':ax.set_ylim(-1.03,1.36)
        bracket(ax,0,1,p)
    axes('Convergence')[0].set_title('Bearing error',fontsize=5.9,loc='left',pad=3.5)
    ax,=axes('20-s paired windows')
    ax.set_ylim(0,1.22)
    for x,p in [(0,ps['light']),(2.6,stats['walking'])]:bracket(ax,x,x+1,p)
    for a,key in zip(axes('Full 60 s'),('dark','random'),strict=True):
        a.set(ylim=(0,58),yticks=[0,20,40]);bracket(a,0,1,ps[key])

def methods(results,details):
    text=['## 比較圖的色階與統計','',
    '每組可比較熱圖共用資料範圍、映色和分箱。白格為零、灰格為缺測時，色階由最小非零值起。帶正負值的圖以零為中點。色條依時間百分比、秒數、相關或 R 分開。使用原始幀重新分箱，包含最大值，沒有溢位箱或百分位截尾。若最大值超過第 99 百分位的 8 倍，改在 log(1 + v / s) 上等距分箱，s = P99 / 10，軸標為原始值。Bin10 保留原本每 10 幀與 LOWESS 處理。各自的量測與平滑方法會產生不同峰值。','',
    '主要方向假設沿用原本單尾檢定。四個跨果蠅主效應採精確符號翻轉並作 Holm 校正。單隻暗條主檢定用同起始角時間區塊打亂，與原四組全部 33 隻一起校正。所有其他比較均為探索性。配對採雙尾精確符號翻轉，統計量為平均差的絕對值。整體分布用配對比例向量的平均差平方長度，不逐格測試。跨果蠅每隻等權，同一隻的相同 trial 編號配對後才平均。單隻逐次檢定僅描述該隻，依賴配對差可翻轉的假設，trial 間的時間相依可能使 p 值失準。單隻首末各三次以 20 種時期分派作雙尾探索比較。跨果蠅首末各三次先按隻平均再配對。固定與隨機組、正立與倒立組分別按獨立個體置換組別。無法用實驗次數替代個體數。','',
    '次要比較在每一個體或每個群體的同一組問題內作 Holm 校正，重複呈現的比較沿用同一結果。未做全報告所有探索指標的統一校正，應作探索性解讀。比值檢定以平均 OFF/ON 對 1，差值以 0 為基準。總時間不同的熱圖以歸一化分布比較，前方區位移除以各期總秒數。完整期 R 仍受兩期時長影響，主要結論優先採等長比較。跨果蠅十秒時程採熄燈前後各 10 秒，單隻二秒熱圖先將每期可估格平均。個別窗無行走不會剔除主分析 trial。','',
    '只有圖中明確列出兩個比較條件時，才在資料上方連線標示。橫線跨越兩組的中心，星號依檢定結果標註，* p < 0.05，** p < 0.01，*** p < 0.001。ns 表示未達顯著。無對照的示意圖、排序後的速度分位、同資料的平滑版本和逐一移除敏感度曲線僅用於描述。','',
    'Figure 1d 呈現趨勢。光柵左移與右移的轉速比較見跨果蠅配對圖與 S4a。e 的兩條配對為 ON 與 OFF。f、g 的密度圖對照 ±30° 均勻佔時，主要配對圖為實測對打亂。S3d 先在每隻內取各次延遲的中位數，再比較首次與後續兩個摘要，兩項 Holm。S4g、h 使用共同色階。S4i、j 使用共同縱軸。姿態試驗按四個探索問題校正。圖 1d 的 OI 局部熱圖用 7 隻重新算與零的雙尾比較。','']
    text.extend(['網頁熱圖合併同組所有有效格，白色零格與缺測不參與映色。以中位數為中間色，另以第 25、75 百分位輔助分段映色。當最高值大於第 75 百分位的 4 倍、且橘色刻度為正值時，橘至紅段改以對數映色，保留原始端點，其他色段為線性。若分位重合，該段用兩端平均值。若中位數在端點則改用線性。正負兼有的圖保持零為中間色。單亮條 R₁、論文圖採兩段線性映色，中間色同樣依中位數或零設定。色條顯示原始單位。S3a、b 每隻先取各 trial 摘要的中位數，再以光柵為技術參照組對三種單條做獨立分組置換，比較這些個體摘要的組間平均差，六項一起 Holm 校正。各刺激的更新頻率不同，延遲差不能解讀成果蠅的反應。',''])
    text.extend(['### 檢定紀錄','','下列數值供核對。趨勢、分布與差值圖沒有加星號。下表也保留相關探索檢定，便於查核校正範圍。',''])
    for plate,items in details.items():
        text.extend(['### '+plate,'','| 圖 | 比較 | 校正群組 | 原始 p | 檢定 p | 判定 |','|---|---|---|---:|---:|---|'])
        for k,(title,name) in items.items():
            r=results[plate][k]
            def value(v):return '—' if v is None else f'{v:.7g}'
            text.append(f'|{title}|{name}|{r["family"]}（{r["total"]}）|{value(r["raw"])}|{value(r["p"])}|{mark(r["p"])}|')
        text.append('')
    return '\n'.join(text)

