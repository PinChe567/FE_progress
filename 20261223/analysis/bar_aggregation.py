"""Concentration summaries for the 12/23 report. Each animal contributes at most one value per window."""
from report_paths import bar_folder
import re
from weekly_inputs import ROOT, PRIOR, notebook_one, CACHE, pack
import json
import numpy as np
from quality import roster
import contrasts as stats

LABELS = ('全時 R₁', '行走 R₁', '軸向 R₂', '行走比例', '平移速率', '角速率')


def fly_values(folder, light):
    # Use the notebook's time masks and walking bouts. The R panels only use
    # unsmoothed angles, so the trajectory LOWESS passes are unnecessary here.
    import pandas as pd
    cfg = notebook_one.definitions()
    meta = cfg['metadata'](folder)
    assert meta['bar_count']==1 and meta['origin_deg']==0
    states = [[], []]
    files = sorted(folder.glob('*_trial_??.csv'))
    assert [int(f.stem[-2:]) for f in files] == list(range(1,11))
    for f in files:
        raw = pd.read_csv(f).rename(columns={'delta_time':'delta_time_s','time':'time_s','z_az':'z_az_deg'})
        t, state, heading, x, y = raw[['time_s','state','z_az_deg','x_mm','y_mm']].to_numpy(float).T
        gap = np.diff(t, prepend=np.nan)
        dt = raw.delta_time_s.to_numpy(float) if 'delta_time_s' in raw else gap
        good = np.isfinite([t,state,heading,x,y,dt,gap]).all(axis=0)
        good &= (gap>0)&(dt>0)&(gap<=cfg['MAX_GAP_S'])&(dt<=cfg['MAX_GAP_S'])&(np.abs(dt-gap)<=.001)
        good &= np.r_[False, np.isfinite(heading[:-1]) & (state[1:]==state[:-1])]
        turn = np.abs(cfg['wrap'](np.diff(heading,prepend=np.nan)))
        for k in (1,2):
            ix = np.flatnonzero(good & (state==k))
            start = t[np.flatnonzero(state==k)[0]]
            elapsed = t[ix]-start
            w = np.minimum(dt[ix],elapsed)
            active = y[ix]/dt[ix] > cfg['FORWARD_THRESHOLD_MM_S']
            edges = np.r_[0, 1+np.flatnonzero((np.diff(ix)!=1)|(active[1:]!=active[:-1]))]
            duration = np.add.reduceat(w,edges)
            walk = active & np.repeat(duration>=cfg['MIN_BOUT_S'], np.diff(np.r_[edges,ix.size]))
            states[k-1].append(pd.DataFrame(dict(bar=cfg['wrap'](-heading[ix]),dt=w,
                walking=walk, speed=np.hypot(x[ix],y[ix])/dt[ix],angular_speed=turn[ix]/dt[ix],
                elapsed=elapsed,time=t[ix]-t[0])))

    def moments(q, w):
        z = np.exp(1j * np.deg2rad(q.bar.to_numpy()))
        ww = w * q.walking.to_numpy()
        return np.array([(w*z).sum(), (ww*z).sum(), (w*z*z).sum(), w.sum(), ww.sum(),
                         (w*q.speed.to_numpy()).sum(), (w*q.angular_speed.to_numpy()).sum()])

    def summarize(rows, match=None):
        v = np.stack(rows)
        n, walk = v[:, 3].real, v[:, 4].real
        valid = n > 0
        active = walk > 0
        if match is not None:
            active &= np.array([m[4].real > 0 for m in match])
        def r(i, dt, mask):
            if not mask.any():
                return None
            values = v[mask, i]
            if light:
                return float(np.mean(abs(values) / dt[mask]))
            return float(abs(values.sum()) / dt[mask].sum())
        def angle(i, mask):
            z = v[mask, i].sum()
            return float(np.angle(z, deg=True)) if abs(z) > 1e-10 else None
        motion = [float(np.mean(v[valid, i].real/n[valid])) for i in (4, 5, 6)]
        return dict(y=[r(0,n,valid), r(1,walk,active), r(2,n,valid), *motion],
                    angles=[angle(0,valid), angle(1,active)], n=[int(valid.sum()), int(active.sum())])

    limits = [min(on.elapsed.max(), off.elapsed.max()) for on, off in zip(*states)]
    result, matched = {}, []
    for j, (name, trials) in enumerate(zip(('on', 'off'), states)):
        def window(start, stop):
            return summarize([moments(q, q.dt.to_numpy() * ((q.elapsed.to_numpy() >= start) &
                              (q.elapsed.to_numpy() < stop))) for q in trials])
        pair = []
        transition = []
        bins = [[] for _ in range(10)]
        for q, limit, off in zip(trials, limits, states[1]):
            t = q.elapsed.to_numpy()
            dt = q.dt.to_numpy()
            def clip(start, end):
                return np.maximum(0, np.minimum(t, end) - np.maximum(t-dt, start))
            pair.append(moments(q, clip(0, limit)))
            # The transition window ends at the recorded onset of state 2.
            edge = float(off.time.iloc[0] - off.elapsed.iloc[0])
            origin = float(q.time.iloc[0] - q.elapsed.iloc[0])
            left = edge-origin-20 if j==0 else 0
            transition.append(moments(q, clip(left,left+20)))
            for i,rows in enumerate(bins):
                duration = clip(left+2*i,left+2*i+2)
                if duration.sum()>=1.8:
                    rows.append(moments(q,duration))
        matched.append(pair)
        result[name] = dict(full=summarize([moments(q,q.dt.to_numpy()) for q in trials]),
                            win=summarize(transition), two=[summarize(b) if b else None for b in bins],
                            ten=[window(t,t+10) for t in range(0, 60 if j==0 else 20, 10)],
                            half=[window(0,30), window(30,60) if j==0 else None])
    def motion_ratio(j):
        def value(t):
            return round(float(t[j].real/t[3].real),5)
        values = [value(b)/value(a)-1 for a,b in zip(*matched) if value(a)>1e-6]
        return float(np.mean(values)) if values else None
    result['movement_ratio'] = [motion_ratio(i) for i in (4,5)]
    for j,name in enumerate(('on','off')):
        result[name]['pair'] = summarize(matched[j], matched[1-j])
    return result


def calculate(samples):
    values = {}
    for sample, day, test, kind in roster():
        if sample in samples:
            file=CACHE/(sample+'_moments.json')
            if file.is_file():
                values[sample]=json.loads(file.read_text('utf8'))
            else:
                values[sample]=fly_values(bar_folder(day,test), kind=='light')
                file.write_text(pack(values[sample]),encoding='utf8')
    if set(values) != set(samples):
        raise ValueError(set(samples)-set(values))
    return values

def compare(records, light):
    # Keep motion statistics on their original paired-trial scale.
    # The first 3 columns use the pooled within-animal moments for dark bars.
    def family(diff):
        raw = [stats.paired(col) for col in diff.T]
        return [dict(raw=r, p=p,total=len(raw)) for r,p in zip(raw,stats.holm(raw))]
    def window(ph, key, i=None):
        rows = [v[ph][key] for v in records]
        return np.array([(x if i is None else x[i])['y'] for x in rows], float)
    full = window('on','full') - window('off','full')
    tests = {'full':family(full)}
    if light:
        return tests
    a,b = window('on','pair')[:,:5],window('off','pair')[:,:5]
    with np.errstate(divide='ignore',invalid='ignore'):
        ratios = np.where(a>1e-6,b/a-1,np.nan)
    # Activity and speed ratios are means of ratios, not ratios of means.
    ratios[:,3:] = [rec['movement_ratio'] for rec in records]
    tests.update(win=family((window('on','win')-window('off','win'))[:,:2]),
                 ten=family(window('on','ten',5)-window('off','ten',0)),
                 half=family((window('on','half',0)-window('on','half',1))[:,:2]),
                 pair=family(a-b), ratio=family(ratios))
    return tests

def render(jobs,data):
    from pathlib import Path
    from playwright.sync_api import sync_playwright
    from matched_scales import reading_style
    source = Path(__file__).with_name('bar_summary.js').read_text('utf8')
    figures = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome',args=['--disable-gpu'])
        page = browser.new_page()
        page.set_content('<script type="application/json" id="population-cohort">{"flies":[]}</script>')
        for script in ('figure-keys','notebook-plots','assay-figures','reading-figures'):
            s = (PRIOR/'assets'/(script+'.js')).read_text('utf-8-sig')
            page.add_script_tag(content=reading_style(s) if script=='reading-figures' else s)
        for plate,(kind,samples,daily) in jobs.items():
            records = {k:data[k] for k in samples}
            light = kind=='light'
            figures[plate] = (records, page.evaluate(source,dict(rows=records,light=light)),
                              compare(list(records.values()),light))
        browser.close()
    return figures

OLD = '把 trial 合在一起，集中度改變多少？'
TRIPLE = '逐次平均與合併軌跡的三種 R₁'
DARK = '合併軌跡的方向集中度 R₁'
LIGHT = '逐 trial 平均的方向集中度 R₁'
HEAT = '熄燈前後：每隻果蠅的十秒時程'
ANGLE = '偏好角、集中度與有效行走比例'
TEN = '刺激到熄燈的十秒窗'
HALF = '同一階段的前、後三十秒'
PAIR = '從 ON、OFF 各自的起點算起｜R 與活動量'
CHANGE = '從 ON、OFF 各自的起點算起｜比值與配對差'
METHOD = '每隻在同一時間窗內，依有效秒數合併各 trial 的方向向量，再取向量長度。'
BRIGHT = '每隻先算各 trial 的 R₁，再將可估的 trial 等權平均。'


def bracket(svg, kind, i, test):
    """Use the same fly-level test for the plotted pair and the methods table."""
    p = test['p']
    if p is None:
        return svg
    svg = re.sub(r'<g class="sig-bracket".*?</g>', '', svg)
    svg = svg.replace('viewBox="0 0 348 207"','viewBox="0 -24 348 231"')
    svg = svg.replace('<text x="44" y="13"', '<text x="44" y="-10"')
    ticks = re.findall(r'<text x="([^"]+)" y="174"[^>]*>([^<]+)</text>',svg)
    (a,l),(b,r) = ticks
    mid = (float(a)+float(b))/2
    label = f'{l} ↔ {r} · Holm {stats.fmt(p)}'
    size = 18 if p<.05 else 11.5
    return svg[:-6]+(
        f'<g class="sig-bracket" role="img" aria-label="{label}" data-test="{kind}{i}" data-p="{p:.12g}">'
        f'<title>{label}</title><rect x="{a}" y="-4" height="23" width="{float(b)-float(a)}" fill="transparent"/>'
        f'<line x1="{a}" x2="{b}" y1="15" y2="15" stroke="#111" stroke-width="1.55"/>'
        f'<text x="{mid:g}" y="{14 if p<.05 else 11}" text-anchor="middle" font-size="{size}" font-weight="700">'
        f'{stats.mark(p)}</text></g></svg>')


def caption(result,method):
    return (f'<figcaption><p class="read-result"><b>結論</b><span>{result}</span></p>'
            f'<p class="read-method"><b>做法</b><span>{method}</span></p></figcaption>')


def size(n,t):
    return f'<span class="sample-size"><span>N = {n} · n = {t}</span></span>'


def summary(block, light):
    records, charts, tests = block
    n = len(records)
    title = LIGHT if light else DARK
    mode = 'trial-mean' if light else 'pooled'
    html = [f'<figure class="read-figure" data-aggregation="{mode}"><h5 class="sized"><span>{title}</span>'
            f'{size(n,n*10)}</h5><div class="read-panels" style="--cols: 2;">']
    results = []
    for key in (['full'] if light else ['full','win']):
        period = '完整階段' if key=='full' else '熄燈前後各 20 秒'
        items = []
        for i in range(2):
            fields = [[r[ph][key] for r in records.values()] for ph in ('on','off')]
            counts = [sum(x['n'][i] for x in phase) for phase in fields]
            values = [np.mean([x['y'][i] for x in phase]) for phase in fields]
            label = '全時' if not i else '有效行走'
            items.append(f'{label} {values[0]:.3f} → {values[1]:.3f}')
            sample = size(n,counts[0]) if counts[0]==counts[1] else (
                f'<span class="sample-size"><span>N = {n} · n = {counts[0]}（ON）／{counts[1]}（OFF）</span></span>')
            chart = bracket(charts[key][i],key,i,tests[key][i])
            html.append(f'<div class="read-panel"><h6 class="sized"><span>{period} · {label}</span>{sample}</h6>{chart}</div>')
        results.append(f'{period}（ON → OFF）'+ '，'.join(items)+'。')
    method = (BRIGHT if light else METHOD) + '行走 R₁ 只計有效行走時間。'
    method += ('細線連接同一隻的 ON、OFF，粗線為各隻等權平均。' if n>1 else
               '每個條件只有這隻果蠅的一個合併值，僅作描述。')
    return ''.join(html)+'</div>'+caption(''.join(results),method)+'</figure>'


def heat_group(src, raw):
    from heat_layout import vertical_keys
    start = src.index('<div class="heat-set shared"')
    end = src.index('<div class="heat-set"',start)
    old = src[start:end]
    headings = iter(re.findall('<h6.*?</h6>',old))
    raw = re.sub('<h6>.*?</h6>',lambda m:next(headings),raw)
    key = re.search(r'id="(heat-scale-\d+)"',old)[1]
    new = vertical_keys('</head>'+raw).split('</head>',1)[1].replace('heat-scale-1',key)
    assert new.count('class="heat-key"')==1 and new.count('class="matrix-plot"')==2
    return src[:start]+new+src[end:]


def single_changes(record):
    rows=[]
    on,off=record['on']['pair'],record['off']['pair']
    for i in range(3):
        x,y=on['y'][i],off['y'][i]
        count=on['n'][int(i==1)]
        diff=y-x if x is not None and y is not None else None
        ratio=y/x if diff is not None and x>1e-6 else None
        values=''.join('<td>—</td>' if v is None else f'<td>{v:.3f}</td>' for v in (x,y,ratio,diff))
        rows.append(f'<tr><th scope="row">{LABELS[i]}</th><td>{count}</td>{values}</tr>')
    return ('<div class="bar-values"><table><caption>合併軌跡 · ON、OFF 起始等長窗</caption>'
            '<thead><tr><th>指標</th><th>n</th><th>ON</th><th>OFF</th><th>OFF/ON</th>'
            '<th>OFF−ON</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')


def revise_figure(src,block,light):
    records,charts,tests = block
    n = len(records)
    title = re.search(r'<h5 class="sized"><span>(.*?)</span>',src)
    if not title:
        return src
    t = title[1]
    if t==TRIPLE or t==OLD and light:
        return summary(block,light)
    if t==OLD:
        return ''
    if light:
        return src.replace('兩圖合併的中位數','兩圖所有格子的中位數').replace('各窗先算同隻每個 trial，再平均可估的 trial。','各窗的 R₁ 採逐 trial 平均，再按隻呈現。')
    if t=='熄燈前後：每兩秒的行走與方位':
        item=next(iter(records.values()))
        windows=item['on']['two']+item['off']['two']
        body=heat_group(src,charts['heat']).split('<figcaption>')[0]
        for i,label in enumerate(('全時方向集中度','有效行走方向集中度')):
            amounts=[b['n'][i] if b else 0 for b in windows]
            value=(str(max(amounts)) if min(amounts)==max(amounts) else f'{min(amounts)}–{max(amounts)}')
            body=re.sub(r'<h6 class="sized"><span>'+label+r'</span>.*?</h6>',
                        f'<h6 class="sized"><span>{label}</span><span class="sample-size">各窗 N = 1 · n = {value}</span></h6>',body)
        valid=sum(x>0 for x in amounts)
        return body+caption(f'合併軌跡後，{valid}/20 個時間窗可估計行走 R₁。',
            '以熄燈對齊，每 2 秒一格。每次在該窗須有至少 1.8 秒有效追蹤，行走 R₁ 只取行走時間。上方兩圖依有效秒數合併各次方向向量，灰格為缺測。下方行走比例每列為一個 trial。')+'</figure>'
    if t==HEAT:
        return heat_group(src,charts['heat']).replace('各窗先算同隻每個 trial，再平均可估的 trial。',
            '每格的 R₁ 採合併軌跡，依同一隻在該窗的有效秒數加權。行走比例維持各次平均。')
    if t=='條在正前方時的停留與前後位移':
        return src.replace('停留比例 (%)逐 trial 平均為','平均停留比例（%）為')
    if t not in (ANGLE, TEN, HALF, PAIR, CHANGE):
        return src
    def avg(ph,key,i,j=None):
        windows = [r[ph][key] for r in records.values()]
        return np.mean([(v if j is None else v[j])['y'][i] for v in windows])
    def report(key):
        return '，'.join(f'{LABELS[i]} 為 ON {avg("on",key,i):.3f}、OFF {avg("off",key,i):.3f}' for i in (0,1))+'。'
    def replace_panels(content,key):
        idx = iter(range(10))
        def swap(m):
            i = next(idx)
            if i>=len(charts[key]):
                if key=='pair' and n>1:
                    return bracket(m[0],key,i,tests[key][i])
                return m[0]
            new = charts[key][i]
            if key in ('pair','half'):
                new = bracket(new,key,i,tests[key][i])
            return new
        return re.sub(r'<svg viewBox="0 (?:0|-24) 348 [^>]*>.*?</svg>',swap,content,flags=re.S)
    body = src.split('<figcaption>')[0]
    if t==ANGLE:
        body = replace_panels(body,'bearing')
        result = report('full')
        method = '每點代表一隻果蠅。橫軸和縱軸分別為合併軌跡的圓周平均角和 R₁，點大小表示行走比例。±180° 是同一方位。'
    elif t==TEN:
        body = replace_panels(body,'ten')
        return body+'<figcaption>'+src.split('<figcaption>',1)[1].replace('有效行走採','R₁ 和 R₂ 在同隻、同窗內合併軌跡後計算。有效行走採')
    elif t==HALF:
        body = replace_panels(body,'half')
        result = f'ON 前、後 30 秒的全時 R₁ 分別為 {avg("on","half",0,0):.3f}、{avg("on","half",0,1):.3f}。'
        method = '將同一隻各次 ON 的前 30 秒、後 30 秒分開合併軌跡。OFF 只有 20 秒，未納入此比較。'
        body = body.split('<div class="figure-key"')[0]
        if n>1:method+='細線為個體，粗線為等權平均。'
    elif t==PAIR:
        body = replace_panels(body,'pair')
        result = report('pair')
        method = '由 ON、OFF 各自的起點取等長片段（約 20 秒）。R₁、R₂ 分別合併同一隻的軌跡再計算。行走 R₁ 僅納入兩期都有行走的配對。'
        if n==1:method+='行走比例和速率保留逐次配對。'
    else:
        if n==1:
            first=body.index('<div class="read-panels"')
            movement=body.index('<div class="read-panel"><h6 class="sized"><span>行走比例 · OFF/ON')
            body=(body[:first]+single_changes(next(iter(records.values())))+
                  '<div class="read-panels" style="--cols: 2;">'+body[movement:])
        else:
            body = replace_panels(body,'change')
        ratio = [np.mean([f['off']['pair']['y'][i]/f['on']['pair']['y'][i] for f in records.values()
                          if f['on']['pair']['y'][i] is not None and f['on']['pair']['y'][i]>1e-6]) for i in (0,1)]
        result = f'OFF/ON 比值為全時 R₁ {ratio[0]:.3f}、行走 R₁ {ratio[1]:.3f}。'
        method = '每隻先在 ON、OFF 各自的起始窗合併軌跡，再用兩期的 R 算比值和差值。行走比例及速率先在各 trial 求比或差。分母 ≤10⁻⁶ 的比值留空。'
        if n>1:method+='各隻等權平均。'
    if n==1 and t in (PAIR, CHANGE):
        body=body.replace('>同一 trial<','>行走比例、速率的同一 trial<').replace('>每個 trial<','>行走比例、速率的各 trial<')
    return body+caption(result,method)+'</figure>'


def revise_html(page,figures):
    current=None
    token = re.compile(r'<details class="test" id="(daily-\w+-\w+)"|<div role="tabpanel" id="(population-\w+)"|<section id="(paper-figure1)"|<figure\b.*?</figure>',re.S)
    def update(m):
        nonlocal current
        if not m[0].startswith('<figure'):
            current=next(x for x in m.groups() if x)
            return m[0]
        if current not in figures:
            return m[0]
        return revise_figure(m[0],figures[current],(current=='population-light' or current.startswith('daily-light-')))
    revised = token.sub(update,page)
    assert all(t not in revised for t in (OLD,TRIPLE,'逐次取 R','等權合成','按秒合成'))
    assert revised.count('data-aggregation=') == len(figures)
    return revised.replace('</head>',"""<style>
.bar-values{max-width:760px;margin:.8rem auto 1.4rem;overflow-x:auto}
.bar-values table{width:100%;border-collapse:collapse;font-size:.88rem;font-variant-numeric:tabular-nums}
.bar-values caption,.bar-values th{font-weight:650;color:#355449}
.bar-values caption{text-align:left;padding-bottom:.35rem}
.bar-values th,.bar-values td{padding:.36rem .5rem;text-align:right;white-space:nowrap;border-bottom:1px solid var(--rule)}
.bar-values th:first-child{text-align:left}
.bar-values thead{background:var(--tint)}
@media(max-width:500px){.bar-values table{font-size:.73rem}.bar-values th,.bar-values td{padding:.32rem .14rem}}
</style></head>""",1)

def revise_log(notes, figures):
    """Keep correction families and comparison labels consistent with displayed estimates."""
    method = ('### 各刺激的方向集中度\n\n'
        '固定起始與隨機起始單暗條採合併軌跡。'+METHOD+
        ' R₂ 使用二倍角。單亮條採逐 trial 平均。'+BRIGHT+
        ' R 的行走版依原始前進速率 >0.5 mm/s 且連續至少 0.2 秒判定。'
        '全期、熄燈前後各 20 秒、兩階段起始等長窗分開計算。起始窗的行走 R₁ 限兩期皆可估的 trial。'
        '暗條的比值和差值取自合併後的 R。跨果蠅以個體等權計算，對同一隻的兩個條件配對。'
        '單隻合併後只有一組 R 值，不作顯著性檢定。兩秒窗內先逐次要求有效追蹤至少 1.8 秒，再在同一隻內按秒合併。'
        '完整階段及十秒窗的六項比較各自校正，包含全時與行走 R₁、R₂、行走比例、平移與角速率。'
        '暗條熄燈前後各 20 秒的全時與行走 R₁ 為一組兩項探索比較。'
        '單隻行走比例和速度原先的逐次檢定與 Holm 校正範圍保持不變。\n\n')
    notes = notes.replace('### 檢定紀錄',method+'### 檢定紀錄')
    notes = notes.replace('跨果蠅每隻等權，同一隻的相同 trial 編號配對後才平均。','跨果蠅每隻等權。需要逐次配對的指標使用相同的 trial 編號。')
    notes = notes.replace('單隻二秒熱圖先將每期可估格平均。','單隻二秒熱圖的行走比例先將每期可估格平均。')
    sections = re.split(r'(?m)^### ((?:daily|population)-[\w-]+)\n',notes)
    for j in range(1,len(sections),2):
        name = sections[j]
        if name not in figures:
            continue
        records, _, tests = figures[name]
        daily = len(records)==1
        light = name=='population-light' or name.startswith('daily-light-')
        def row(title, description, family, key, i):
            t=tests[key][i]
            p=t['p']
            return f'|{title}|{description}|{family}（{t["total"]}）|{t["raw"]:.7g}|{p:.7g}|{stats.mark(p)}|'
        output=[]
        counters={}
        for line in sections[j+1].split('\n'):
            if not line.startswith('|') or line.count('|')!=7:
                output.append(line)
                continue
            _,title,desc,family,*_ = line.split('|')
            i=counters.get(title,0)
            counters[title]=i+1
            if title==TRIPLE:
                continue
            if title==OLD:
                if not daily:
                    output.append(row(LIGHT if light else DARK,desc,'完整 ON 與 OFF','full',i))
                    if i==1 and not light:
                        for k in (0,1):
                            output.append(row(DARK,LABELS[k]+' · ON 末 vs. OFF 首','熄燈前後各二十秒','win',k))
                continue
            if daily and title=='熄燈前後：每兩秒的行走與方位' and i<2:
                continue
            if not light and title in (HEAT,TEN,PAIR,CHANGE,HALF):
                key={HEAT:'ten', TEN:'ten',PAIR:'pair',CHANGE:'ratio',HALF:'half'}[title]
                pos=([0,1,3][i] if title==HEAT else [2,4,5][i] if title==TEN and not daily else i)
                if daily and pos<3:
                    continue
                if not daily:
                    line=row(title,LABELS[pos]+' · '+desc,family.split('（')[0],key,pos)
                else:
                    line=line.replace('|'+desc+'|','|'+LABELS[pos]+' · '+desc+'|')
            elif not light and not daily and family.startswith('完整 ON 與 OFF'):
                pos=3 if title==ANGLE else 4+i
                line=row(title,desc,'完整 ON 與 OFF','full',pos)
            output.append(line)
        sections[j+1]='\n'.join(output)
    return sections[0]+''.join('### '+sections[j]+'\n'+sections[j+1] for j in range(1,len(sections),2))


def apply(page,notes,jobs,books,audit):
    import compact_bars
    selected = {name:job for name,job in jobs.items() if job[0] in ('dark','random','light')}
    data = calculate({sample for _,names,_ in selected.values() for sample in names})
    figures = render(selected,data)
    return compact_bars.apply(revise_html(page,figures),revise_log(notes,figures),figures,books,audit)
