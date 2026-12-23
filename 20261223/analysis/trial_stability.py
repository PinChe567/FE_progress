"""Per-fly stability and orientation summaries for the 20261223 single-file report."""
import json
import re
from html import escape
from pathlib import Path
from statistics import mean
import numpy as np
from quality import traj
from report_paths import COHORT, subject
import sector_stats as sectors

BAR_TYPES = ('light', 'dark', 'random')
PHASES = ('first', 'mid', 'late', 'off')


def window(state, start, end):
    w = state['dt'] if start is None else traj.clip_weights(state['t'], state['dt'], start, end)
    walk = w*state['walk']
    if w.sum() <= 0:
        raise ValueError("No valid time in window")
    ang = state['bar']
    vec = np.exp(1j*np.deg2rad(ang))
    front,back=sectors.occupancy(state,w)
    return dict(r=float(abs(np.average(vec,weights=w))),
                rw=float(abs(np.average(vec,weights=walk))) if walk.sum()>0 else None,
                sec=float(walk.sum()), valid=float(w.sum()),
                front=float(front),back=float(back))


def collect_bar(key):
    from report_paths import archive
    if archive(key):
        from preserved import bar_records
        return bar_records(subject(key),key)
    paths = sorted(subject(key).glob('*_trial_??.csv'))
    assert len(paths)==COHORT[key]['n_trials']
    rows = []
    for j,path in enumerate(paths,1):
        assert int(path.stem[-2:])==j
        d = traj.load(path)
        end = float(d.loc[d.state==2,'time_s'].iloc[0])
        on = traj.state(d,1,False,0.)
        # z_az_deg already contains the initial position. Do not add it again.
        origin = float(d.initial_bar_angle_deg.iloc[0])
        assert np.allclose(d.initial_bar_angle_deg,origin)
        rec = dict(trial=j, start=(origin+180)%360-180)
        if COHORT[key]['condition']=='light':
            off = traj.state(d,2,False,0.)
            for label,lo in zip(PHASES,(-60,-40,-20,0)):
                rec[label] = window(off if label=='off' else on,end+lo,end+lo+20)
            rec['delta'] = rec['late']['r']-rec['off']['r']
        else:
            rec['all'] = window(on,None,None)
            from preserved import distribution
            rec['all']['hist'] = distribution(on['bar'],on['dt'])
            tail = window(on,end-20,end)
            rec['all']['tail'] = (tail['front'],tail['back'])
        rows.append(rec)
    return rows


def collect_bars(groups):
    return {kind: {k:collect_bar(k) for k in groups[kind]} for kind in BAR_TYPES}


def half_diff(seg):
    left,right = (seg[seg[:,2]*s>0,4] for s in (-1,1))
    if len(left)==0 or len(left)!=len(right):
        raise ValueError('Unbalanced directions')
    return float((right.mean()-left.mean())/2)


def turning(page,code):
    raw = json.loads(page.split(f'id="{code}-payload">',1)[1].split('</script>',1)[0])
    out = {}
    speeds = sorted({abs(int(v)) for v in raw['speeds']})
    for fly in raw['flies']:
        key = fly['id']
        seg = np.array(fly['segments'])
        trials = sorted(set(seg[:,0].astype(int)))
        assert COHORT[key]['condition']==('grid' if code=='yg' else 'sweep')
        assert len(trials)==COHORT[key]['n_trials']
        assert np.isfinite(seg[:,[0,2,4]]).all()
        for j in trials:
            for v in speeds:
                for sign in (-1,1):
                    assert np.sum((seg[:,0]==j)&(seg[:,2]==v*sign))==2
        speed_vals = [half_diff(seg[abs(seg[:,2])==v]) for v in speeds]
        trial_vals = [half_diff(seg[seg[:,0]==j]) for j in trials]
        np.testing.assert_allclose([mean(speed_vals),mean(trial_vals)],half_diff(seg),atol=1e-7)
        out[key] = dict(speed=speed_vals,trial=trial_vals,total=half_diff(seg))
    return speeds,trials,out


INK = '#183d38'
AVG = '#0e6659'
POST = '#bf592a'
PALETTE = ('#275BAF','#CB5518','#007E70','#8147AC','#BC2C58','#907000','#467fa2','#795244')


def day(k):
    d = COHORT[k]['date']
    return d[4:6]+'/'+d[6:8]


def number(v, decimals=2, signed=False):
    if v is None:
        return '—'
    return (f'{v:+.{decimals}f}' if signed else f'{v:.{decimals}f}').replace('-','−')


def label(x,y,value,anchor='middle',color='#475f59',size=12,weight=400,extra=''):
    return (f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" fill="{color}" '
            f'font-size="{size}" font-weight="{weight}" {extra}>{escape(str(value))}</text>')


def stroke(x,y,u,v,col='#d7e3de',width=1,attr=''):
    return f'<path d="M{x:.2f} {y:.2f}L{u:.2f} {v:.2f}" stroke="{col}" stroke-width="{width}" {attr}/>'


def dot(x,y,c,r=3.6):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{c}" stroke="white" stroke-width=".9"/>'


def start(fid, title, n, trials):
    return (f'<figure class="read-figure stb" id="{fid}"><h5 class="sized"><span>{title}</span>'
            f'<span class="sample-size">N = {n} · n = {trials}</span></h5>')


def keys_for(keys, note):
    buttons = ['<button type="button" data-pick-st="" aria-pressed="true">全部</button>']
    for k,clr in zip(keys,PALETTE):
        title = f'{day(k)} · test {COHORT[k]["test"]}'
        buttons.append(f'<button type="button" data-pick-st="{k}" aria-pressed="false" title="{title}">'
                       f'<i style="background:{clr}"></i>{k}</button>')
    return ('<div class="st-tools"><div class="st-keys" role="group" aria-label="查看個別果蠅">'
            + ''.join(buttons)+'</div><div class="st-info"><span class="st-main">平均</span>'
            f'<span>{note}</span></div></div>')


def by_column(values):
    return [[row[j] for row in values.values() if row[j] is not None]
            for j in range(len(next(iter(values.values()))))]


def chart(name, heading, values, labels, caption, ticks, width, *,
          decimals=2, signed=False, gap=None, separate=False,
          counts=None, footer='正向', off=False, tiplabels=None):
    """Keep the population reference visible when a fly is selected."""
    cols = by_column(values)
    if not all(cols):
        raise ValueError(f'Missing observations for {name}')
    averages = [mean(c) for c in cols]
    if counts is None:
        counts = [f'{sum(v>0 for v in c)}/{len(c)}' for c in cols]
    assert len(cols)==len(counts)==len(labels)
    lo,hi = ticks[0],ticks[-1]
    x0,x1,top,base = 37, width-12, 19, 180
    l,r = x0+24,x1-23
    spaces = len(labels)-1 + (.42 if gap else 0)
    x = [l+(r-l)*(i+(.42 if gap and i>=gap else 0))/spaces for i in range(len(labels))]
    def y(v):
        assert lo-1e-7 <= v <= hi+1e-7,(name,v)
        return base-(base-top)*(v-lo)/(hi-lo)
    def fmt(v):
        return number(v,decimals,signed)
    out = [f'<div class="st-panel" data-plot="{name}"><h6>{heading}</h6>'
           f'<svg viewBox="0 0 {width} 280" role="group" aria-label="{heading}，{caption}">']
    if off:
        edge = (x[-2]+x[-1])/2
        out.append(f'<rect x="{edge}" y="8" width="{x1-edge}" height="{base-8}" fill="#eef2f7" rx="3"/>')
    if gap:
        xm = (x[gap]+x[gap-1])/2
        out.append(stroke(xm,top,xm,base,'#b5c5c0',1,'stroke-dasharray="3 4"'))
    for v in ticks:
        out.append(stroke(x0,y(v),x1,y(v),'#8da29c' if v==0 else '#dae4e0'))
        out.append(label(x0-6,y(v)+4,f'{v+0.:g}'.replace('-','−'),'end'))
    out.append(stroke(x0,top,x0,base,'#839b93'))
    for i,txt in enumerate(labels):
        out.append(label(x[i],base+18,txt,color='#354e48',size=12,weight=500))
    def trace(k,arr,color,summary):
        out.append(f'<g class="st-curve" data-trace="{k}">')
        if not separate:
            for i in range(1,len(arr)):
                if i==gap or arr[i-1] is None or arr[i] is None:
                    continue
                out.append(stroke(x[i-1],y(arr[i-1]),x[i],y(arr[i]),color,3 if summary else 1.4,
                                  'stroke-dasharray="4 3"' if off and i==len(arr)-1 else ''))
        for i,v in enumerate(arr):
            if v is None:
                continue
            tip = f'{k or "平均"} · {(tiplabels or labels)[i]}　{fmt(v)}'
            if summary:
                tip += f'　N = {len(cols[i])}'
            out.append(f'<g class="st-mark" data-value="{v:.12g}" data-index="{i}" aria-label="{tip}"><title>{tip}</title>'
                       +dot(x[i],y(v),color,(3.5 if summary else 5.6) if separate else (4.6 if summary else 3.8))+'</g>')
        out.append('</g>')
    for i,(k,arr) in enumerate(values.items()):
        trace(k,arr,PALETTE[i%len(PALETTE)],False)
    trace('',averages,AVG,True)
    out.append(f'<rect x="0" y="207" width="{width}" height="24" rx="3" fill="#edf5f1"/>')
    for key,row in [('',averages),*values.items()]:
        hidden = ' hidden' if key else ''
        out.append(f'<g data-numbers="{key}"{hidden}>')
        out.append(label(4,223,key or '平均','start',AVG,11.5,600))
        out.extend(label(xx,223,fmt(v),color=AVG,size=12.3,weight=650) for xx,v in zip(x,row))
        out.append('</g>')
    out.append(label(4,248,footer,'start',size=11.4))
    for xx,val in zip(x,counts):
        out.append(label(xx,248,val,size=12))
    out.append(label((x0+x1)/2,273,caption,color='#374f49',size=13))
    out.append('</svg></div>')
    return ''.join(out)


def turn_figure(page, kind):
    grid = kind=='grid'
    speeds,trials,flies = turning(page,'yg' if grid else 'sw')
    byspeed = {k:d['speed'] for k,d in flies.items()}
    bytrial = {k:d['trial'] for k,d in flies.items()}
    name = '光柵' if grid else '開迴路亮條'
    title = name+'轉向反應的穩定度'
    vals = [v for d in flies.values() for m in ('speed','trial') for v in d[m]]
    step = 20 if grid else 10
    ticks = np.arange(min(0,np.floor(min(vals)/step))*step, (np.ceil(max(vals)/step)+1)*step, step)
    n = len(flies)
    ns = n*len(trials)
    out = [start(kind+'-stability',title,n,ns),keys_for(flies,'轉速半差（°/s）＝（右移 − 左移）／2'),
           '<div class="st-grid '+('st-three' if grid else 'st-two')+'">']
    out.append(chart(kind+'-speed','各速度 · 左右配對',byspeed,[str(v) for v in speeds],
                     name+'速率 (°/s)',ticks,410 if grid else 495,
                     tiplabels=[f'±{v} °/s' for v in speeds]))
    out.append(chart(kind+'-trials','各 trial · 六種速度合併',bytrial,[f'T{v}' for v in trials],
                     'Trial',ticks,277 if grid else 460))
    if grid:
        dates = sorted(set(map(day,flies)))
        bydate = {k:[d['total'] if day(k)==date else None for date in dates] for k,d in flies.items()}
        out.append(chart('grid-dates','各實驗日 · 每隻一點',bydate,dates,'實驗日期',ticks,325,separate=True))
    out.append('</div>')
    totals = [d['total'] for d in flies.values()]
    ss = [v for row in byspeed.values() for v in row]
    tt = [v for row in bytrial.values() for v in row]
    out.append('<div class="st-strip">'
               f'<b>平均半差 {number(mean(totals),2,True)} °/s</b>'
               f'<span>個體 × 速率　{sum(v>0 for v in ss)}/{len(ss)} 正向</span>'
               f'<span>trial　{sum(v>0 for v in tt)}/{ns} 正向</span>')
    if grid:
        loo = [mean(totals[:i]+totals[i+1:]) for i in range(n)]
        out.append(f'<span>逐一略去一隻　{min(loo):.2f}–{max(loo):.2f} °/s</span>')
    out.append('</div><div class="st-note">正向表示右移時的平均轉速高於左移，未必左右都跟隨。分數為半差為正的果蠅數／該欄總隻數。</div></figure>')
    return ''.join(out)

def light_figure(data):
    windows, halves, sensitivity = {}, {}, {}
    cutoffs = [0,2,5,10]
    counts = [0]*len(cutoffs)
    for k,rows in data.items():
        assert len(rows)==10
        windows[k] = [mean(row[phase]['r'] for row in rows) for phase in PHASES]
        halves[k] = [mean(t['delta'] for t in part)
                     for part in (rows[:5],rows[5:],rows[::2],rows[1::2])]
        sensitivity[k] = []
        for i,s in enumerate(cutoffs):
            pairs = [r['late']['rw']-r['off']['rw'] for r in rows
                     if min(r['late']['sec'],r['off']['sec'])>s]
            counts[i] += len(pairs)
            sensitivity[k].append(mean(pairs) if pairs else None)
    deltas = [[arr[i]-arr[-1] for arr in windows.values()] for i in range(3)]
    denom = len(data)
    n = sum(map(len,data.values()))
    def diff_ticks(values):
        v = [x for col in by_column(values) for x in col]
        return np.arange(min(-.1,np.floor(min(v)*10)/10),max(.5,np.ceil(max(v)*10)/10)+.05,.1).round(2)
    out = [start('light-window-stability','亮條每 20 秒的方向集中度與 trial 穩定度',denom,n),
           keys_for(data,'ΔR₁ ＝ ON − OFF　·　配對取 ON 末 20 秒與 OFF 首 20 秒'),
           '<div class="st-grid st-light">']
    out.append(chart('light-windows','每 20 秒 · 全時 R₁',windows,
                     ['0–20','20–40','40–60','OFF'],'ON 時間 (s) 與 OFF 20 s',
                     [0,.25,.5,.75,1],356,decimals=3,off=True,
                     counts=[f'{sum(v>0 for v in col)}/{denom}' for col in deltas]+['基準'],
                     footer='> OFF',tiplabels=['ON 0–20 s','ON 20–40 s','ON 40–60 s','OFF 0–20 s']))
    out.append(chart('light-repeat','前後與奇偶 trial · 全時 ΔR₁',halves,
                     ['前 5 次','後 5 次','奇數','偶數'],'Trial 分組',
                     diff_ticks(halves),336,decimals=3,gap=2))
    out.append(chart('light-duration','行走時間門檻 · 行走 ΔR₁',sensitivity,
                     ['>0','>2','>5','>10'],'ON、OFF 各自行走秒數',
                     diff_ticks(sensitivity),333,decimals=3,
                     counts=[f'{len(c)} / {count}' for c,count in zip(by_column(sensitivity),counts)],
                     footer='N / n',tiplabels=[f'兩期行走均 >{v} s' for v in cutoffs]))
    out.append('</div><div class="st-strip"><b>各時窗相對 OFF 的 ΔR₁</b>')
    for t,arr in zip(['0–20 s','20–40 s','40–60 s'],deltas):
        out.append(f'<span>{t}　{number(mean(arr),3,True)}</span>')
    out.append('</div><div class="st-note">全時 R₁ 含停步。前兩圖的分數為 ON 高於 OFF 的果蠅數／總隻數。行走圖的 N / n 為可配對的果蠅數／trial 數。</div></figure>')
    return ''.join(out)


CSS = """<style>
.stb {font-variant-numeric:tabular-nums}
.stb [hidden]{display:none!important}
.stb .st-tools,.stb .st-keys,.stb .st-keys button,.stb .st-info,.stb .st-strip,
.stb .st-sector-key,.stb .st-sector-key span,.stb .st-main {display:flex;align-items:center;flex-wrap:wrap;gap:.4rem}
.stb .st-tools,.stb .st-sector-key {margin:.6rem 0 .85rem;color:var(--muted);font-size:.85rem}
.stb .st-tools {justify-content:space-between}
.stb .st-info,.stb .st-sector-key {gap:.5rem 1rem}
.stb .st-keys {gap:.18rem}
.stb .st-keys button {color:var(--ink);font:inherit;font-weight:600;border:1px solid transparent;cursor:pointer;
  border-radius:5px;background:transparent;padding:4px 7px;line-height:1.35}
.stb .st-keys button:hover,.stb .st-keys button[aria-pressed=true]{color:#15594f;background:#e7f2ef;border-color:#b4cec5}
.stb .st-keys i,.stb .st-sector-key span:before{display:inline-block;width:11px;height:11px;border-radius:50%}
.stb .st-main {color:#0e6659;font-weight:600}
.stb .st-main:before {content:"";width:23px;border-top:3px solid #0e6659}
.stb .st-grid {display:grid;gap:1.15rem}
.stb .st-three {grid-template-columns:410fr 277fr 325fr}
.stb .st-light {grid-template-columns:356fr 336fr 333fr}
.stb .st-two {grid-template-columns:495fr 460fr}
.stb .st-panel {min-width:0}
.stb .st-panel h6 {margin:.2rem 0 .35rem;color:var(--muted);font-size:.86rem;font-weight:650;line-height:1.45}
.stb .st-panel svg,.stb .st-side {display:block;width:100%;height:auto;margin:0;max-width:none;max-height:none;overflow:visible}
.stb svg text {font-family:inherit;letter-spacing:0}
.stb .st-curve {stroke-linecap:round}
.stb .st-curve path {opacity:.62}
.stb .st-curve[data-trace=""] path {opacity:1}
.stb .st-curve.st-faint {opacity:.1}
.stb .st-curve.st-picked path {opacity:1;stroke-width:2.6}
.stb .st-curve.st-picked circle {stroke-width:1.2;r:4.4}
.stb .st-mark {cursor:help}
.stb .st-mark:hover circle {stroke-width:1.8;stroke:#24423a;r:5}
.stb .st-strip {color:var(--muted);font-size:.87rem;gap:.35rem 1.4rem;
  background:#f1f6f4;margin:.65rem 0 .3rem;padding:.47rem .8rem}
.stb .st-strip b {font-weight:650;color:#165c51}
.stb .st-note {font-size:.81rem;line-height:1.55;color:var(--muted);margin:.45rem 0}
.stb .st-wide {overflow-x:auto}
.stb .st-side {min-width:700px}
.stb .st-narrow {display:none}
@media screen and (max-width:820px) {
 .stb .st-wide {display:none}
 .stb svg.st-narrow {display:block;width:100%;height:auto;max-width:465px;max-height:none;margin:auto}
}
.stb .st-sector:hover rect {opacity:1;fill:#e5f1ef}
.stb .st-sector-key .st-a:before {content:"";background:#0e6659}
.stb .st-sector-key .st-b:before {content:"";background:#bf592a;transform:rotate(45deg);width:9px;height:9px;border-radius:0}
.stb .st-sector-key span:last-child {margin-left:auto}
@media(max-width:950px){
 .stb .st-three,.stb .st-light {grid-template-columns:1fr 1fr}
 .stb .st-three .st-panel:first-child,.stb .st-light .st-panel:first-child {grid-column:1/-1}
 .stb .st-panel svg {max-width:480px;margin:auto}
 .stb .st-panel h6 {max-width:480px;margin:.25rem auto}
}
@media(max-width:680px){
 .stb .st-grid {grid-template-columns:minmax(0,1fr)}
 .stb .st-sector-key span:last-child {margin-left:0}
 .stb .st-three .st-panel:nth-child(2) svg {max-width:345px}
 .stb .st-panel svg {max-width:420px}
}
</style>"""

JS = """<script>
(() => {
 for(const fig of document.querySelectorAll('.stb')) {
   const keys=[...fig.querySelectorAll('button[data-pick-st]')];
   for(const b of keys) b.addEventListener('click',()=>{
     const key=b.getAttribute('aria-pressed')==='true' ? '' : b.dataset.pickSt;
     keys.forEach(k=>k.setAttribute('aria-pressed',String(k.dataset.pickSt===key)));
     for(const series of fig.querySelectorAll('[data-trace]')){
       const code=series.dataset.trace;
       series.classList.toggle('st-picked',!!key && key===code);
       series.classList.toggle('st-faint',!!key && !!code && code!==key);
     }
     for(const row of fig.querySelectorAll('[data-numbers]')) row.toggleAttribute('hidden',row.dataset.numbers!==key);
   });
 }
})();
</script>"""


def apply(page, groups, bars=None):
    """Read the current grid/sweep membership from the embedded segment data."""
    page = re.sub(r'<!--trial-stability-->.*?<!--/trial-stability-->','',page,flags=re.S)
    def wrap(block):
        return '<!--trial-stability-->'+block+'<!--/trial-stability-->'
    if bars is None:
        bars = collect_bars(groups)
    for kind in BAR_TYPES:
        assert set(groups[kind])==set(bars[kind])
    figs = {'grid':turn_figure(page,'grid'), 'sweep':turn_figure(page,'sweep'),
            'light':light_figure(bars['light'])}
    for kind,fig in figs.items():
        pos = page.index(f'id="population-{kind}"')
        if kind=='light':
            pos = page.index('id="light-coverage"',pos)
        pos = page.index('</figure>',pos)+len('</figure>')
        page = page[:pos]+wrap(fig)+page[pos:]
    return page.replace('</head>',wrap(CSS)+'</head>',1).replace('</body>',wrap(JS)+'</body>',1)


METHODS = """
## 正立實驗的反應穩定度與暗條前後佔時

本期 11/30–12/18 五種實驗均為正立（upright），姿勢由實驗者補充確認。歷史雙亮條仍依原始姿勢分組。

- [光柵](index.html#grid-stability) 與 [開迴路亮條](index.html#sweep-stability) 使用原逐段有號轉速。每隻在各速率或各 trial 內各算一次（右移均值 − 左移均值）／2。共用靜止基線對半差沒有影響。各日期只平均當日的果蠅，日期點不代表同隻追蹤。圖中正向指半差大於零，並不要求兩個均值異號。不同速度與 trial 均為重複測量。
- [閉迴路亮條](index.html#light-window-stability) 沿用主分析的 LOWESS 方位和有效時間權重。以 OFF 開始為 0，ON 取 −60 到 −40、−40 到 −20、−20 到 0 秒，OFF 取 0 到 20 秒。各窗分別計算全時 R₁，逐次、逐隻等權平均。三個 ON 窗共用同一 OFF。前五、後五、奇數、偶數各取 ON 末窗減 OFF 首窗。行走圖只取兩窗有效行走都嚴格超過指定秒數的配對，再依行走幀計算 ΔR₁。沒有配對的個體在該門檻不畫點。
"""
