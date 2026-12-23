"""Group comparable ON/OFF measurements on common axes in the static report."""
from html import escape
from math import ceil, floor, isfinite, log10
from statistics import fmean
import re

PHASES = ('on', 'off')
ON, OFF = '#08796f', '#ae531f'
R_LABELS = ('全時 R₁', '行走 R₁', '軸向 R₂')
LIGHT_WIN = '同一個 trial，亮著和熄燈時的方向各有多集中？'
SECTOR = '條在正前方時的停留與前後位移'
MOTION = '平移與轉動的原始、平滑時程'
POLAR = '條的方向與軸向偏好'
ANGLES = '不同角度下的行走速度與觀察時長'
CSS = """<style>
.phase-layout{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.9rem 1.25rem;align-items:start}
.phase-layout.starts{grid-template-columns:2.6232fr 1fr 1fr;gap:.65rem}
.phase-layout svg{display:block;width:100%;height:auto;max-height:300px;margin:auto;font-variant-numeric:tabular-nums}
.phase-layout .solo{max-height:245px}
.phase-layout .pair-mark:hover{opacity:1}
.phase-layout .pair-mark:hover line{stroke:#355956;stroke-width:2}
.phase-layout .pair-mark:hover circle{r:3.6px}
.phase-layout .pair-mark{cursor:help}
.phase-detail{border-top:1px solid var(--rule);margin-top:.8rem}
.phase-detail>summary{cursor:pointer;color:var(--accent);font-weight:600;padding:.65rem 0;font-size:.91rem}
.phase-detail[open]>summary{margin-bottom:.55rem}
.phase-detail .phase-notes{max-width:95ch;margin-top:.5rem}
.phase-detail .phase-notes p{display:grid;grid-template-columns:max-content 1fr;gap:.65rem;margin:.2rem 0;line-height:1.62}
.phase-layout .cluster{min-width:0;break-inside:avoid}
.phase-layout .cluster svg text{font-family:Arial,"Microsoft JhengHei",sans-serif}
.phase-layout .cluster svg .sig-bracket text{fill:#14251e}
.phase-layout .phase-dot{cursor:help}
.phase-layout .phase-dot:hover{stroke:#173f38;stroke-width:1.3}
@media(max-width:950px){
 .phase-layout.starts{grid-template-columns:repeat(2,minmax(0,1fr))}
 .phase-layout.starts .cluster:first-child{grid-column:1/-1}
 .phase-layout.starts svg{max-height:262px}
}
@media(max-width:720px){
 .phase-layout:not(.starts){grid-template-columns:minmax(0,1fr)}
 .phase-layout{gap:.75rem}
}
@media(max-width:500px){
 .phase-layout.starts .cluster:first-child text{font-size:14px}
 .phase-layout.starts .cluster:first-child text[font-weight="700"]{font-size:16px}
}
@media print{
 .phase-layout:not(.starts){grid-template-columns:repeat(2,minmax(0,1fr))}
 .phase-detail:not([open]){display:none}
}
</style>"""


def valid(x):
    return x is not None and isfinite(x)


def mean(xs):
    items = [x for x in xs if valid(x)]
    return fmean(items) if items else None


def averages(rows):
    return tuple(mean(col) for col in zip(*rows))


def fmt(x, digits=3):
    if not valid(x):
        return '—'
    return f'{x:.{digits}f}'.replace('-', '−')


def ratio(a, b):
    if not valid(a) or not valid(b) or abs(b) <= 1e-6:
        return '—'
    x = a / b
    return fmt(x, 3 if 0 < abs(x) < .1 else 2)


def label(x, y, value, size=11, color='#304a41', weight=400, anchor='middle'):
    return (f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>')


def line(x1, y1, x2, y2, stroke='#d9e2de', width=1, extra=''):
    return (f'<line x1="{x1:g}" x2="{x2:g}" y1="{y1:g}" y2="{y2:g}" '
            f'stroke="{stroke}" stroke-width="{width}" {extra}/>')


def axes(vals, fixed=None):
    if fixed:
        return [fixed*i/4 for i in range(5)]
    lo, hi = min(0, *vals), max(0, *vals)
    unit = 10 ** floor(log10((hi-lo or 1)/4))
    step = next(s*unit for s in (1, 2, 2.5, 5, 10) if s*unit >= (hi-lo)/5)
    return [step*i for i in range(floor(lo/step), ceil(hi/step)+1)] if lo < hi else [0, 1]


def axis(ticks, left, right, top, bottom, out):
    def y(z):
        return bottom-(z-ticks[0])/(ticks[-1]-ticks[0])*(bottom-top)
    for t in ticks:
        out.append(line(left, y(t), right, y(t), '#91a9a1' if t==0 else '#dbe5e1', .8))
        out.append(label(left-6, y(t)+3.5, f'{t:g}', 10.5, anchor='end'))
    out.append(line(left, top, left, bottom, '#8ca198'))
    return y


def svg(title, w, h, out, cls=''):
    return (f'<div class="cluster"><svg class="{cls}" role="group" aria-label="{escape(title)}" '
            f'viewBox="0 0 {w} {h}">'+''.join(out)+'</svg></div>')


def bracket(source, index, a, b, y):
    # Use the original test and its exact p value, repositioned over the actual pair.
    tests = re.findall(r'(<g class="sig-bracket"[^>]*><title>.*?</title>).*?<text [^>]*>([^<]+)</text></g>', source)
    if not tests or index is None:
        return ''
    start, mark = tests[index]
    return (start + f'<rect x="{a:g}" y="{y-16}" width="{b-a:g}" height="21" fill="transparent"/>'
            + line(a, y, b, y, '#172721', 1.45)
            + label((a+b)/2, y-(3 if mark=='ns' else 0), mark, 11 if mark=='ns' else 16, weight=700) + '</g>')


def paired_chart(source, groups, fixed=None, digits=3, compact=False):
    """One common scale for one or more pairs, with the ratio outside the plot scale."""
    cell = 168 if compact else (176 if len(groups)>1 else 222)
    left, right = 34, 34+cell*len(groups)
    has_stats = 'class="sig-bracket"' in source
    top = 59 if has_stats else 40
    bottom = top+113
    vals = [x for group in groups for pair in group['rows'].values() for x in pair if valid(x)]
    out = []
    y = axis(axes(vals, fixed), left, right, top, bottom, out)
    for j,group in enumerate(groups):
        center = left+cell*(j+.5)
        a, b = center-cell*.245, center+cell*.245
        if j:
            out.append(line(left+j*cell, 4, left+j*cell, bottom+33, '#cbd8d4', .8))
        title = group['title']
        out.append(label(center, 13, title, 12.5, weight=700))
        out.append(label(center, 28, group['n'], 10.5, '#526c62'))
        out.append(bracket(source, group.get('test'), a, b, top-10))
        if 'ref' in group:
            val = group['ref']
            out.append(line(a-16, y(val), b+16, y(val), '#937b69', 1.1, 'stroke-dasharray="3 2"'))
        rows = group['rows']
        avg = averages(rows.values())
        def curve(name, pair, bold=False):
            u, v = pair
            tip = f'{name} · {title} · ON {fmt(u,digits)} · OFF {fmt(v,digits)} · ON/OFF {ratio(u,v)}'
            out.append(f'<g class="pair-mark" opacity="{1 if bold else .72}" role="img" aria-label="{tip}"><title>{tip}</title>')
            if valid(u) and valid(v):
                out.append(line(a, y(u), b, y(v), '#244e46' if bold else '#90aaa4', 2.5 if bold else 1.05))
            for x,z,c in ((a,u,ON),(b,v,OFF)):
                if valid(z):
                    out.append(f'<circle cx="{x:g}" cy="{y(z):.5f}" fill="{c}" r="{3.9 if bold else 2.2}" '
                               f'stroke="white" stroke-width="{.9 if bold else .3}"/>')
            out.append('</g>')
        if len(rows)>1:
            for name,pair in rows.items():
                curve(name,pair)
        curve('平均' if len(rows)>1 else next(iter(rows)),avg,True)
        for x,phase,value,col in ((a,'ON',avg[0],ON),(b,'OFF',avg[1],OFF)):
            out.append(label(x,bottom+16,phase,11,col,700))
            out.append(label(x,bottom+31,fmt(value,digits),12,col,700))
        out.append(f'<g class="phase-quotient" data-on="{avg[0]}" data-off="{avg[1]}">'
                   f'<rect x="{center-cell/2+6:g}" y="{bottom+38}" width="{cell-12}" height="23" rx="3" fill="#edf4f0"/>')
        out.append(label(center-6,bottom+53,'ON/OFF',10.5,'#48685c',600,'end'))
        out.append(label(center+6,bottom+53,ratio(*avg),12.5,'#173f33',700,'start')+'</g>')
    return svg('、'.join(g['title'] for g in groups)+' 的 ON、OFF 與比值',right+5,bottom+64,out,
               'solo' if len(groups)==1 and not compact else 'paired-plot')


def heading(src):
    return src[:src.index('</h5>')+5]


def layout(plots, mode=''):
    return f'<div class="phase-layout {mode}">'+''.join(plots)+'</div>'


def caption(result,method):
    return (f'<figcaption><p class="read-result"><b>結論</b><span>{result}</span></p>'
            f'<p class="read-method"><b>做法</b><span>{method}</span></p></figcaption>')


def count(n,t):
    return f'N = {n} · n = {t}'


def concentration(src, records, light_pairs=None):
    n=len(records)
    plots=[]
    light='trial-mean' in src or light_pairs is not None
    keys=['win'] if light_pairs is not None else ['full'] if light else ['full','win']
    for i,metric in enumerate(R_LABELS[:2]):
        groups=[]
        for j,key in enumerate(keys):
            period='完整期' if key=='full' else '熄燈前後'
            if light_pairs is not None:
                rows={}
                trials=0
                for name in records:
                    fields=('on_r','off_r') if i==0 else ('walk_on','walk_off')
                    items=[[t[k] for k in fields] for t in light_pairs[name] if all(valid(t[k]) for k in fields)]
                    trials+=len(items)
                    rows[name]=averages(items)
                sizes=count(n,trials)
            else:
                rows={name:[v[ph][key]['y'][i] for ph in PHASES] for name,v in records.items()}
                c,d=[sum(r[ph][key]['n'][i] for r in records.values()) for ph in PHASES]
                sizes=count(n,c) if c==d else f'N = {n} · n = {c} ON / {d} OFF'
            groups.append(dict(title=f'{metric} · {period}',n=sizes,rows=rows,test=j*2+i))
        plots.append(paired_chart(src,groups,1))
    if light_pairs is not None:
        text=src[src.index('<figcaption>'):].replace('各隻內 trial 等權。','各隻內 trial 等權。ON/OFF 為圖中兩個平均值相除。')
    else:
        result=src.split('<p class="read-result"><b>結論</b><span>')[1].split('</span>')[0]
        method=('亮條先算每個 trial 的 R₁，再等權平均。' if light else '同隻、同一時窗內依有效秒數合併軌跡，再計算 R₁。')
        method+='完整期為 ON 60 秒、OFF 20 秒。'
        if not light:
            method+='熄燈前後比較 ON 末 20 秒與 OFF 首 20 秒。'
        method+=('細線為同一隻，粗線為各隻等權平均。ON/OFF 為兩期平均值之比。' if n>1 else
                 '每期只有一個合併值，ON/OFF 為兩者的比值，不做檢定。')
        text=caption(result,method)+'</figure>'
    return heading(src)+layout(plots,'concentration')+text


def start_windows(src, change, records, books, light):
    n=len(records)
    groups=[]
    for i,k in enumerate((0,2,1,3,4)):
        rows={}
        total=0
        for name,r in records.items():
            if i<3 and not light:
                rows[name]=[r[ph]['pair']['y'][i] for ph in PHASES]
                total+=r['on']['pair']['n'][int(i==1)]
            else:
                paired={f"T{t['trial']}":[t[ph][k]*(100 if i==3 else 1) for ph in PHASES]
                        for t in books[name]['matched'] if all(valid(t[ph][k]) for ph in PHASES)}
                total+=len(paired)
                if n==1:
                    rows=paired
                else:
                    rows[name]=averages(paired.values())
        title=(*R_LABELS,'行走比例 (%)','平移速率 (mm/s)')[i]
        groups.append(dict(title=title,n=count(n,total),rows=rows,test=i if n>1 or light else (i-3 if i>=3 else None)))
    plots=[paired_chart(src,groups[:3],1,compact=True),
           paired_chart(src,[groups[3]],100,1,True),paired_chart(src,[groups[4]],None,2,True)]
    a,b=[averages(g['rows'].values()) for g in groups[:2]]
    result=f'起始等長窗的 ON/OFF 比值為全時 R₁ {ratio(*a)}、行走 R₁ {ratio(*b)}。'
    method='ON、OFF 各取開頭約 20 秒，行走 R₁ 要求兩期皆有行走。'
    method+=('亮條在每隻內平均有效的 trial 配對。' if light else '暗條的 R₁、R₂ 在每隻內合併軌跡後計算。')
    method+=('細線為同一隻，粗線為各隻等權平均。' if n>1 else '行走比例與速率的細線為同一 trial，粗線為平均。')
    method+='ON/OFF 以圖中兩期的未四捨五入值相除，分母接近零時顯示「—」。'
    details=change.split('</h5>',1)[1].split('</figure>')[0]
    details=details.replace('<figcaption>','<div class="phase-notes">').replace('</figcaption>','</div>')
    return (heading(src)+layout(plots,'starts')+
            '<details class="phase-detail"><summary>查看原有的反向比值 OFF/ON 與配對差 OFF−ON</summary>'+
            details+'</details>'+caption(result,method)+'</figure>')


def sectors(src, books, rear=False):
    n=len(books)
    plots=[]
    labels=('後方區內','後方區外') if rear else ('±30° 內','±30° 外')
    for i,title in enumerate(('停留比例 (%)','淨前進位移 (mm)','前進距離 (mm)','後退距離 (mm)')):
        groups=[]
        for j,direction in enumerate(labels):
            rows={name:[mean(t['sector'][j][i] for t in b['states'][ph]['trials']) for ph in PHASES]
                  for name,b in books.items()}
            group=dict(title=direction+' · '+title,n='ON 60 s   /   OFF 20 s',rows=rows)
            if i==0:
                group['ref']=((25,75) if rear else (100/6,500/6))[j]
            groups.append(group)
        if not i:
            front=averages(groups[0]['rows'].values())
        plots.append(paired_chart(src,groups,100 if i==0 else None,1 if i==0 else 2))
    result=f'前方 ±30° 內的平均停留比例為 ON {fmt(front[0],1)}%、OFF {fmt(front[1],1)}%，ON/OFF 為 {ratio(*front)}。'
    method=('虛線為均勻分布的預期比例（區內 16.7%、區外 83.3%）。' + ('細線連接同一隻的兩期，粗線為各隻等權平均。' if n>1 else '每期取這隻果蠅的 trial 平均。')+
            'ON/OFF 為兩期平均值之比。位移與距離是每次的累計量，ON 時長為 OFF 的 3 倍，比值會受時長影響。淨位移保留正負號。')
    if rear:
        result=result.replace('前方 ±30° 內','後方 135° ≤ |θ| ≤ 180°')
        method=method.replace('16.7%、區外 83.3%','25%、區外 75%')
    return heading(src)+layout(plots,'sectors')+caption(result,method)+'</figure>'


def motion(src, books):
    plots=[]
    for k,title in enumerate(('平移速率 (mm/s)','角速率 (°/s)')):
        signals=[[averages([b['states'][ph]['motion'][k*2+j] for b in books.values()])
                  for j in range(2)] for ph in PHASES]
        levels=[mean(mean(t['metrics'][4+k] for t in b['states'][ph]['trials']) for b in books.values())
                for ph in PHASES]
        out=[f'<rect x="41" y="24" width="270" height="113" fill="#f3f9f6"/>',
             f'<rect x="311" y="24" width="90" height="113" fill="#fff5ee"/>',
             label(41,14,title,12,weight=700,anchor='start'),label(196,14,'ON',12,ON,700),label(356,14,'OFF',12,OFF,700)]
        vals=[v for phase in signals for row in phase for v in row if valid(v)]
        y=axis(axes(vals),41,401,24,137,out)
        for i in (0,10,20,30,40,50,60,70,80):
            x=41+4.5*i
            out.append(label(x,151,'60' if i==60 else i,10.5))
        out.extend([line(311,21,311,137,'#597367',1.1,'stroke-dasharray="4 3"'),
                    label(41,167,'自刺激開始 (s)',10.5,anchor='start'),label(311,167,'熄燈',10.5)])
        for phase,curves in enumerate(signals):
            for j,curve in enumerate(curves):
                path=''
                previous=False
                dots=[]
                color=['#94a9b2',ON][j]
                name=['原始','LOWESS'][j]
                for t,z in enumerate(curve):
                    if not valid(z):
                        previous=False
                        continue
                    x=(311 if phase else 41)+4.5*(t+.5)
                    path+=('L' if previous else 'M')+f'{x:.3f},{y(z):.3f}'
                    previous=True
                    tip=f'{name} · {PHASES[phase].upper()} {t}–{t+1} s · {fmt(z,2)}'
                    dots.append(f'<circle class="phase-dot" cx="{x:g}" cy="{y(z):.3f}" r="2.3" fill="transparent"><title>{tip}</title></circle>')
                out.append(f'<path d="{path}" stroke="{color}" stroke-width="{2 if j else 1.35}" stroke-linejoin="round" fill="none"/>')
                out.extend(dots)
        out.append(f'<g class="phase-quotient" data-on="{levels[0]}" data-off="{levels[1]}">'
                   '<rect x="10" y="176" width="396" height="26" rx="3" fill="#edf4f0"/>')
        out.extend([label(22,193,'原始平均',11,anchor='start'),
                    label(125,193,'ON  '+fmt(levels[0],2),12,ON,700),
                    label(220,193,'OFF  '+fmt(levels[1],2),12,OFF,700),
                    label(343,193,'ON/OFF  '+ratio(*levels),12,weight=700)+'</g>'])
        plots.append(svg(title+' · ON 60 秒，OFF 20 秒',416,205,out,'motion-curve'))
    legend=src[src.index('<div class="figure-key"'):src.index('<figcaption>')]
    text=src[src.index('<figcaption>'):].replace('首、末五秒的原始速率','ON 期首、末五秒的原始平移速率').replace('先按秒平均有效幀，再平均 trial 與果蠅。',
        '左為 ON 60 秒，右為 OFF 20 秒。曲線按秒平均，再平均 trial 與果蠅。下方以各期原始速率的平均值計算 ON/OFF。')
    return heading(src)+layout(plots,'motion')+legend+text


def polar(src, books):
    # Match radii across the two phases, including the 180-degree folded view.
    from math import sin, cos, pi
    plots=[]
    for folded, name in enumerate(('360° 方向','180° 軸向對折')):
        rows={}
        for ph in PHASES:
            phases={}
            for key,b in books.items():
                d=b['states'][ph]['directed']
                phases[key]=[d[i%6]+d[i%6+6] for i in range(12)] if folded else d
            rows[ph]=phases
        ref=100/(6 if folded else 12)
        limit=ceil(max(ref,*(z for phase in rows.values() for row in phase.values() for z in row)))
        out=[label(9,15,name,12,weight=700,anchor='start'),label(9,31,f'外圈 {limit}%',10.5,anchor='start')]
        def xy(i,z):
            return (174+72*sin(i*pi/6)*z/limit,100-72*cos(i*pi/6)*z/limit)
        for r,c,dash in ((limit,'#cbd9d3','none'),(ref,'#8b7160','3 3')):
            out.append(f'<circle cx="174" cy="100" r="{72*r/limit:g}" fill="none" stroke="{c}" stroke-dasharray="{dash}"/>')
        out.extend([line(102,100,246,100),line(174,28,174,172),label(174,19,'0° 前'),label(265,104,'90°'),
                    label(174,187,'180°'),label(80,104,'−90°')])
        for ph,c in zip(PHASES,(ON,OFF)):
            for key,row in rows[ph].items():
                if len(books)>1:
                    points=' '.join('%.2f,%.2f'%xy(i,v) for i,v in enumerate(row))
                    out.append(f'<polygon points="{points}" fill="none" stroke="{c}" opacity=".18" stroke-width=".9"><title>{key} · {ph.upper()}</title></polygon>')
        on,off=[averages(rows[ph].values()) for ph in PHASES]
        for ph,c,values in zip(PHASES,(ON,OFF),(on,off)):
            points=' '.join('%.2f,%.2f'%xy(i,v) for i,v in enumerate(values))
            dash='5 2' if ph=='off' else 'none'
            out.append(f'<polygon points="{points}" fill="none" stroke="{c}" stroke-width="2" stroke-dasharray="{dash}"/>')
            for i,v in enumerate(values):
                x,y=xy(i,v)
                tip=f'{(i*30+180)%360-180}° · ON {fmt(on[i],2)}% · OFF {fmt(off[i],2)}% · ON/OFF {ratio(on[i],off[i])}'
                out.append(f'<circle class="phase-dot" cx="{x:g}" cy="{y:g}" r="2.2" fill="{c}"><title>{tip}</title></circle>')
        for j,(ph,c) in enumerate(zip(PHASES,(ON,OFF))):
            out.append(line(276,12+j*17,297,12+j*17,c,2,'stroke-dasharray="5 2"' if j else ''))
            out.append(label(305,16+j*17,ph.upper(),11,c,700,'start'))
        plots.append(svg(name+' · ON 與 OFF',348,192,out,'phase-polar'))
    text=src[src.index('<figcaption>'):].replace('徑向距離為時間百分比。','兩期共用相同刻度，徑向距離為時間百分比，虛線圓為均勻分布。移到各角度的點可查看 ON/OFF。')
    return heading(src)+layout(plots,'polar')+text


def angle_tips(src, books):
    """These traces already share axes. Pair only points from the same 20° bin."""
    coords=iter((key,j) for key in ('heading','bar','body_motion_angle') for j in (0,1))
    def plot(m):
        key,metric=next(coords)
        def per_fly(b,ph,i):
            v=[t['curve'][key][metric][i] for t in b['states'][ph]['trials']]
            if metric==1:
                return sum(v)
            return mean(v) if sum(map(valid,v))>=3 else None
        def point(dot):
            phase,deg=dot[2],int(dot[3])
            i=(deg+170)//20
            pair=[mean(per_fly(b,ph,i) for b in books.values()) for ph in PHASES]
            value=pair[int(phase=='OFF')]
            assert abs(value-float(dot[1].split(' · ')[-1]))<=.00501
            tip=(dot[1].rstrip()+f' · ON {fmt(pair[0],2)} · OFF {fmt(pair[1],2)} · ON/OFF {ratio(*pair)}')
            return dot[0].replace(dot[1],tip)
        return re.sub(r'<circle [^>]*aria-label="((ON|OFF) · (-?\d+)° · [^"]+)"[^>]*><title>.*?</title></circle>',point,m[0])
    src=re.sub(r'<svg viewBox="0 0 348 207".*?</svg>',plot,src)
    return src.replace('右欄呈現各角度的實際取樣時間。','右欄為實際觀察秒數。移到點上可讀同一角度箱的 ON、OFF 和 ON/OFF，缺測時不計比值。')


def apply(page,notes,figures,books,audit):
    from bar_aggregation import DARK, LIGHT, PAIR, CHANGE
    light_members=figures['population-light'][0] if 'population-light' in figures else ()
    light_pairs={f['sample']:f['trials'] for f in audit['flies'] if f['sample'] in light_members}
    current=None
    active={}
    titles={DARK,LIGHT,PAIR,CHANGE,SECTOR,MOTION,LIGHT_WIN,POLAR,ANGLES}
    # Pair the two adjacent figures so their original detail can be expanded in place.
    token=re.compile(r'<details class="test" id="(daily-\w+-\w+)"|<div role="tabpanel" id="(population-\w+)"|<section id="(paper-figure1)"|<figure\b.*?</figure>',re.S)
    def render(m):
        nonlocal current,active
        if not m[0].startswith('<figure'):
            current=next(x for x in m.groups() if x)
            active={k:books[k] for k in figures[current][0]} if current in figures else {}
            return m[0]
        src=m[0]
        if not active:
            return src
        h=re.search(r'<h5 class="sized"><span>(.*?)</span>',src)
        if not h or h[1] not in titles:
            return src
        title=h[1]
        records=figures[current][0]
        if title==PAIR:
            return ''
        if title==CHANGE:
            prev=page.rfind('<figure ',0,m.start())
            initial=page[prev:m.start()]
            assert PAIR in initial and initial.endswith('</figure>')
            return start_windows(initial,src,records,active,(current=='population-light' or current.startswith('daily-light-')))
        if title in (DARK,LIGHT,LIGHT_WIN):
            return concentration(src,records,light_pairs if title==LIGHT_WIN else None)
        return {SECTOR:sectors,MOTION:motion,POLAR:polar,ANGLES:angle_tips}[title](src,active)
    revised=token.sub(render,page)
    assert revised.count('class="phase-detail"')==len(figures)
    assert revised.count('class="sig-bracket"')==page.count('class="sig-bracket"')
    notes=notes.replace('### 各刺激的方向集中度',
        '### 明暗配對圖與比值\n\n'
        '圖中同一指標左為 ON，右為 OFF。ON/OFF 以圖示的兩期數值相除，使用未格式化的值，分母絕對值 ≤10⁻⁶ 或缺值時留白。'
        '群體先在每隻內計算各期的值，再用個體等權平均值求比。這個比值只作描述，圖上橫線仍比較原值。'
        '起始等長窗的展開明細保留舊版 OFF/ON、OFF−ON 及其原有統計，與圖上 ON/OFF 分開解讀。'
        '方位區間的距離與位移是原始累計量，ON 60 秒、OFF 20 秒。平移與轉動圖的數字採完整期原始速率。'
        '極座標圖的兩期共用相同徑向刻度，比值取同一角度箱的佔時百分比。\n\n### 各刺激的方向集中度',1)
    return revised.replace('</head>',CSS+'</head>',1),notes
