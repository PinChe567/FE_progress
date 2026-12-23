"""Independent open-loop single-bar sweeps. Display the same yaw metrics as gratings."""
from pathlib import Path
import json, re
import numpy as np
from weekly_inputs import CACHE, pack
from dec17 import sessions
from report_paths import COHORT
from quality import direction_plot
from grid_layout import directional
import grid_response as gr

def header(title,n,extra=''):
    return (f'<h5 class="sized"><span>{title}</span><span class="sample-size">'
            +f'<span>N = {n} · n = {3*n}</span>{extra}</span></h5>')

def num(x,d=2):
    return f'{x:+.{d}f}'.replace('-','−')

def table(head,rows):
    def row(a,t):
        return '<tr>'+''.join(f'<{t}>{v}</{t}>' for v in a)+'</tr>'
    return ('<div class="sw-table"><table><thead>'+row(head,'th')+'</thead><tbody>'+
            ''.join(row(r,'td') for r in rows)+'</tbody></table></div>')

def heading_for_test(f,stim):
    raw=np.array(f['segments'])
    trial,_,speed,still,yaw=raw[:,:5].T
    rows=[]
    for i in (1,2,3):
        m=trial==i
        a=yaw[m&(speed<0)].mean()
        b=yaw[m&(speed>0)].mean()
        tests=f['pair'][0]['trials'][i-1]
        rows.append([f'T{i}',num(still[m].mean()),num(a)+' → '+num(a-f['base']),num(b)+' → '+num(b-f['base']),
                   num((b-a)/2),f"{tests['epoch'][0]:.3f}",f"{tests['epoch'][1]:.3f}",f"{tests['r2']:.3f}"])
    head=['Trial','靜止 °/s','左移 °/s','右移 °/s','半差 °/s','逐段 r','逐段 ρ','分箱 R²']
    return ('<figure class="read-figure">'+header(stim+'左移與右移 · 校正前 → 校正後',1,f'<span>共用基線 {num(f["base"])} °/s</span>')+
            table(head,rows)+'</figure>')

def curve(f):
    raw=np.array(f['segments'])
    t,_,s,_,y=raw[:,:5].T
    x=np.unique(s)
    vals=np.array([[y[(s==v)&(t==i)].mean() for v in x] for i in range(1,4)])
    before_after=[vals,vals-f['base']]
    limit=max(20,int(np.ceil(np.abs(before_after).max()/20))*20)
    colors=['#476a9e','#ad6226','#8463a1','#08796f']
    tags=['T1','T2','T3','平均']
    def X(v):return 245+v*5.2
    def Y(v):return 113-82*v/limit
    svg=[]
    for k,vs in enumerate(before_after):
        label=['校正前','校正後'][k]
        p=[f'<div class="read-panel"><h6 style="color:{["#526a96","#007469"][k]}">{label}</h6>',
        f'<svg role="img" aria-label="{label}亮條速度對轉速" viewBox="0 0 452 246" font-family="Arial,Microsoft JhengHei" fill="#304f4a" font-size="12">',
        '<text x="2" y="15">果蠅轉速 (°/s)</text>']
        for tick in [-limit,-limit//2,0,limit//2,limit]:
            p.append(f'<path d="M54 {Y(tick)}H435" stroke="{("#dce6e1" if tick else "#7d9990")}"/><text x="47" y="{Y(tick)+4}" text-anchor="end">{tick}</text>')
        p.append('<path d="M245 31V195" stroke="#aab8b4" stroke-dasharray="3 3"/>')
        for tick in [-36,-24,-12,0,12,24,36]:
            p.append(f'<text x="{X(tick)}" y="214" text-anchor="middle">{tick}</text>')
        for name,color,vy in zip(tags,colors,[*vs,vs.mean(axis=0)]):
            w=2.8 if name=='平均' else 1.1
            path='M'+'L'.join(f'{X(v):.2f},{Y(z):.2f}' for v,z in zip(x,vy))
            p.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{w}"/>')
            for v,z in zip(x,vy):
                p.append(f'<circle cx="{X(v)}" cy="{Y(z)}" r="{w+1}" fill="{color}"><title>{name} · 亮條 {num(v,0)} °/s · 果蠅 {num(z)} °/s</title></circle>')
        p.append('<text x="245" y="240" text-anchor="middle">亮條速度 (°/s)</text></svg></div>')
        svg.append(''.join(p))
    key=''.join(f'<span class="figure-key-item" style="color:{c}">● {name}</span>' for c,name in zip(colors,tags))
    return ('<figure class="read-figure">'+header('亮條速度 × 五秒平均轉速',1)+
            '<div class="read-panels" style="--cols: 2;">'+''.join(svg)+'</div><div class="figure-key">'+key+'</div></figure>')

def trial_views(full,items):
    out=[]
    for f in full['flies']:
        key=f['id']; item=items[key];q=item['qc']
        state=('群體保留'+(' · 複查' if q['flags'] else '')) if q['keep'] else '僅逐隻 · '+'、'.join(q['reasons'])
        out.append(f'<details class="test" id="daily-sweep-{key}"><summary class="test-head"><h4><span>{COHORT[key]["date"][4:6]}/{COHORT[key]["date"][6:]} · test {item["fly"]["test"]}</span>'
                   f'<span class="test-meta">{key} · 3 個 trial · {state}</span></h4></summary>'+
                   heading_for_test(f,'亮條')+curve(f)+'</details>')
    return ''.join(out)

def cross_time(flies):
    x=gr.TIMES
    all_curves=np.asarray([[r[0] for r in f['wave']] for f in flies])
    base=np.mean([f['base'] for f in flies])
    vals=np.stack([all_curves[:,:6].mean((0,1)),all_curves[:,6:].mean((0,1))])
    limit=max(10,int(np.ceil(np.max(np.abs([vals,vals-base]))/10))*10)
    a=['<figure class="read-figure">'+header('亮條掃過正前方 · 依移動方向分組',len(flies)),
       '<div class="read-panels" style="--cols: 2;">']
    for i,shift in enumerate([0,base]):
        label=['校正前','校正後'][i]
        a.append(f'<div class="read-panel"><h6 style="color:{["#526a96","#007469"][i]}">{label}</h6><svg role="img" aria-label="{label}掃過正前方的轉速" viewBox="0 0 452 245" font-size="12" fill="#28443d"><text x="1" y="14">果蠅轉速 (°/s)</text>')
        Y=lambda z:111-82*z/limit
        for z in [-limit,-limit//2,0,limit//2,limit]:
            a.append(f'<text x="41" y="{Y(z)+4}" text-anchor="end">{z}</text><path d="M48 {Y(z)}H440" stroke="{("#dae6df" if z else "#849d95")}"/>')
        for tick in [0,1,2,2.5,3,4,5]:
            a.append(f'<text x="{48+78.4*tick}" y="211" text-anchor="middle">{tick}</text>')
        a.append('<path d="M244 22V193" stroke="#748d87" stroke-dasharray="4 3"/><text x="244" y="15" text-anchor="middle">正前方</text>')
        for name,c,arr in zip(['左移','右移'],['#235989','#ac5125'],vals-shift):
            path='M'+'L'.join(f'{48+78.4*t:.2f},{Y(z):.2f}' for t,z in zip(x,arr))
            a.append(f'<path d="{path}" fill="none" stroke="{c}" stroke-width="2.2"><title>{name} · 平均 {num(arr.mean())} °/s</title></path>')
        a.append('<text x="244" y="236" text-anchor="middle">亮條開始移動後 (s)</text></svg></div>')
    return ''.join(a)+'</div><div class="yg-key"><span><i class="left"></i>亮條左移</span><span><i class="right"></i>亮條右移</span><span>預定通過 0° · 2.5 s</span></div></figure>'


def group_views(main,items):
    # Use the grid renderer with independent identifiers, data and controls.
    template=Path(__file__).with_name('grid_response.html').read_text('utf8')
    fs=main['flies']; n=len(fs)
    def selector(key):
        return f'<select class="yg-source" aria-label="資料範圍" data-view="{key}"></select>'
    def figure(key,title,inside):
        return f'<figure class="read-figure" id="grid-{key}">'+header(title,n)+inside+'</figure>'
    def key(name):
        return ('<div class="yg-row"><div class="yg-key"><span><i></i>校正前</span><span><i class="after"></i>校正後</span></div>'
                '<div class="yg-control">'+selector(name)+'</div></div>')
    def outcome(f,k):
        q=f['pair'][k]
        return directional(dict(f,pair=[q,q]))
    charts=[figure('sides','亮條左移與右移 · 平均轉速（°/s）',
        '<div class="yg-row"><div class="yg-key"><span><i class="left"></i>左移</span><span><i class="right"></i>右移</span></div>'
        '<div class="yg-control"><select id="yg-sideview" aria-label="左移與右移"><option value="both">校正前後</option><option value="pre">校正前</option><option value="post">校正後</option></select></div></div>'
        '<div class="yg-dynamic" id="yg-side-both"><div class="yg-scroll" id="yg-lines"></div></div>'+
        ''.join(f'<div id="yg-side-{mode}" class="wide-plot" hidden><div style="min-width:750px">'+direction_plot([outcome(f,k) for f in fs])+'</div></div>' for k,mode in enumerate(['pre','post']))+
        '<details><summary>亮條靜止時的平均轉速 · 三次 trial 共用基線</summary><div id="yg-bases"></div><button id="yg-export" type="button">逐段 CSV</button></details>'),
        cross_time(fs),
        figure('correlation','Pearson 與 Spearman · 亮條速度 × 轉速',key('bars')+
        '<div id="yg-bars" class="yg-plot yg-dynamic"></div><details><summary>左移、右移與轉向加速度</summary><div id="yg-cordetail"></div></details>'),
        figure('regression','亮條速度對轉速與轉向加速度的分箱迴歸','<div class="yg-control">'+selector('fit')+
        '<select id="yg-fitmode" aria-label="分箱方式"></select></div><div class="yg-two yg-dynamic" id="yg-fitplots"></div><div id="yg-fitresult"></div>'),
        figure('conditional','亮條運動與果蠅轉向的條件機率','<div class="yg-control">'+selector('conditional')+
        '<select id="yg-matrix" aria-label="條件機率"><option value="heat">P（轉速｜亮條速度）</option><option value="givenStim">P（果蠅轉向｜亮條方向）</option>'
        '<option value="givenTurn">P（亮條方向｜果蠅轉向）</option><option value="heatA">P（轉向加速度｜亮條速度）</option></select></div>'
        '<div id="yg-maps" class="yg-dynamic"></div><div id="yg-original" hidden></div>'),
        figure('direction','亮條方向與果蠅轉向 · 逐隻等權','<div class="yg-quad yg-dynamic" id="yg-matrix-pairs"></div>'),
        figure('time','亮條起動後五秒的轉速 · 逐隻等權','<div id="yg-timeheat" class="yg-dynamic"></div>'),
        figure('trials','各 trial · 校正前 → 校正後','<div class="yg-control">'+selector('trial')+'</div><div id="yg-trialtable"></div>')]
    template=template[:template.index(" el('waveview').onchange")]+template[template.index(" el('export').onclick"):]
    template=template.replace('@@CHARTS@@',''.join(charts)).replace('@@DATA@@',pack(main))
    return (template.replace('yg-','sw-').replace('id="yg"','id="sw"').replace('#yg','#sw')
            .replace("getElementById('yg')","getElementById('sw')").replace('id="grid-','id="sweep-')
            .replace('light_grid_yaw','light_bar_openloop_yaw').replace('grating_deg_s','bar_deg_s')
            .replace('光柵','亮條').replace('全部合併','保留組合併'))

def tab(chapter,body):
    name=chapter+'-sweep'
    btn=f'<button type="button" role="tab" id="tab-{name}" aria-controls="{name}" aria-selected="false" tabindex="-1" data-assay-tab="sweep">Light bar · open loop</button>'
    panel=f'<div role="tabpanel" id="{name}" aria-labelledby="tab-{name}" data-assay-pane="sweep" hidden><header class="assay-head"><h3>單亮條 · 開迴路</h3></header>{body}</div>'
    return btn,panel

def add_views(page,full,main,items):
    style="""<style>
.sw-table{overflow-x:auto;margin:.65rem 0 1rem}
.sw-table table{width:100%;border-collapse:collapse;text-align:right;white-space:nowrap;font-size:.89rem;font-variant-numeric:tabular-nums}
.sw-table th,.sw-table td{padding:.5rem .67rem;border-bottom:1px solid #d7e4de}
.sw-table th{color:#315449;background:#f2f7f5}
.sw-table :is(th,td):first-child{text-align:left;font-weight:600}
#population-sweep .assay-head{margin-bottom:.4rem}
#sw .read-panel svg,#sw .read-panel svg text,#daily-sweep .read-panel svg{font-family:Arial,"Microsoft JhengHei",sans-serif}
#sw .read-panel svg{width:100%}
#sw .yg-row,#sw .sw-row{display:flex;justify-content:space-between;align-items:center}
</style>"""
    page=page.replace('</head>',style+'</head>')
    def effects(dataset):
        halves=[];positive=0
        for f in dataset['flies']:
            halves.append(f['pair'][0]['half'])
            tr,_,v,_,y=np.asarray(f['segments'])[:,:5].T
            positive+=sum(y[(tr==t)&(v>0)].mean()>y[(tr==t)&(v<0)].mean() for t in [1,2,3])
        return len(halves),sum(h>0 for h in halves),positive,num(np.mean(halves))
    count,_,_,unfiltered=effects(full)
    n,yes,tr_yes,mean=effects(main)
    sweep_row=(f'<tr><th scope="row" title="亮條右移與左移的平均轉速半差">單亮條 · 開迴路</th><td><b>{n} / {count}</b></td>'
               f'<td>{yes} / {n}</td><td title="獨立描述，未納入原四組的 Holm 檢定">—</td>'
               f'<td><b>{tr_yes} / {3*n}</b></td><td class="qmean">{unfiltered} → <b>{mean}</b> °/s</td></tr>')
    page=page.replace('四種實驗的品質篩選與重複次數','五種實驗的品質篩選與重複次數')
    target='<tr><th scope="row">固定起始暗條</th>'
    assert page.count(target)==1
    page=page.replace(target,sweep_row+target).replace('<th scope="row">單亮條</th>','<th scope="row">單亮條 · 閉迴路</th>')
    summary=[]
    for k,f in items.items():
        q=f['qc'];r=next(t for t in full['flies'] if t['id']==k)
        summary.append([k,f['fly']['test'],f"{q['good']}/3",f"{q['high']}/3",num(r['base']),num(r['pair'][0]['half']),
                        ('保留 · '+ '、'.join(q['flags']) if q['flags'] else '保留') if q['keep'] else '排除 · '+'、'.join(q['reasons'])])
    qc=f'<details><summary>品質篩選 · {count} 隻保留 {n} 隻</summary>'+table(['果蠅','Test','追蹤合格','末暗期重度偏側','基線 °/s','半差 °/s','群體分析'],summary)+'</details>'
    for chapter,block in [('daily',trial_views(full,items)),('population',qc+group_views(main,items))]:
        button,panel=tab(chapter,block)
        pos=page.index(f'id="tab-{chapter}-light"')
        end=page.index('</button>',pos)+len('</button>')
        page=page[:end]+button+page[end:]
        pos=page.index(f'<div role="tabpanel" id="{chapter}-dark"')
        page=page[:pos]+panel+page[pos:]
    page=page.replace('data-assay-tab="light">Light bar</button>','data-assay-tab="light">Light bar · closed loop</button>')
    page=page.replace('<h3>單亮條</h3>','<h3>單亮條 · 閉迴路</h3>')
    gs=json.loads(page.split('id="yg-payload">')[1].split('</script>')[0])
    for f in gs['flies']:
        if not f['id'].startswith('I'):continue
        pos=page.index(f'id="daily-grid-{f["id"]}"')
        start=page.index('</summary>',pos)+len('</summary>')
        stop=page.index('<!--endreadplate-->',start)
        old=page[start:stop]
        def revise(m):
            if 'Pearson 與 Spearman' in m[0][:238]:
                return single_bars(f)
            return m[0]
        revised=re.sub(r'<figure\b.*?</figure>',revise,old,flags=re.S)
        page=page[:start]+heading_for_test(f,'光柵')+revised+page[stop:]
    return page

def single_bars(f):
    q=f['pair'][0]
    series=[q['epoch'],q['correlations']['all'],q['correlations']['fast']]
    p=['<figure class="read-figure">'+header('Pearson 與 Spearman · 光柵速度 × 轉速',1,'<span>逐隻校正前後相同</span>'),
       '<div style="max-width:810px;margin:auto"><svg viewBox="0 0 700 230" role="img" aria-label="逐段和逐幀的相關係數" style="width:100%" text-anchor="middle" font-size="13" fill="#28483e">']
    bottom=-1 if any(v<0 for t in series for v in t[:2]) else 0
    Y=lambda v:175-140*(v-bottom)/(1-bottom)
    for v in np.arange(bottom,1.1,.5):
        p.append(f'<text x="22" y="{Y(v)+4}">{v:g}</text><path stroke="#c5d6d0" d="M45 {Y(v)}H695"/>')
    for i,values in enumerate(series):
        cx=150+217*i
        p.append(f'<text x="{cx}" y="18">{["每段 5 秒","全部移動幀","高速轉向幀"][i]}</text>')
        for j,v in enumerate(values[:2]):
            x=cx-46+92*j
            p.append(f'<rect x="{x-25}" width="50" y="{min(Y(0),Y(v))}" height="{abs(Y(0)-Y(v))}" fill="{["#57729d","#06796c"][j]}"/><text x="{x}" y="198">{["Pearson r","Spearman ρ"][j]}</text><text x="{x}" y="218">{v:.3f}</text>')
    return ''.join(p)+'</svg></div></figure>'

def update(stage):
    source=stage/'index.html'
    page=source.read_text(encoding='utf8')
    items={k:v for k,v in sessions().items() if v['fly']['condition']=='sweep'}
    retained=[k for k,row in items.items() if row['qc']['keep']]
    full=gr.clean(gr.evaluate(list(items),sweeps=True))
    main=gr.clean(gr.evaluate(retained,sweeps=True))
    page=add_views(page,full,main,items)
    assert page.count('class="test" id="daily-')==sum(v["date"]>="20261215" for v in COHORT.values())
    source.write_text(page,encoding='utf8')
    info=['','## 12/17–18 單亮條開迴路','',
          '18° 亮條在暗背景上以 ±6、12、18、24、30、36 °/s 掃過正前方，每次移動 5 秒。排程起點為 −2.5 × 有號速度，2.5 秒時預定越過 0°。每個 trial 六速率、兩方向，各重複兩次。依排程分析，未以光學實測位置代替命令。','',
          '每隻以三次試驗內 72 個移動前靜止段的平均有號轉速為共用基線。靜止段的亮條位置隨條件改變。採用原追蹤、活動和末暗窗偏側門檻。獨立呈現開迴路描述統計，未併入光柵或閉迴路亮條，原四組的 Holm 比較與 Figure 1、S1–S4 維持相同實驗範圍。','',
          '|個體|test|基線 °/s|左移前 → 後|右移前 → 後|半差 °/s|末暗期重度同側|群體分析|','|---|---|---:|---|---|---:|---:|---|']
    for f in full['flies']:
        k=f['id'];q=items[k]['qc'];a,z=f['pair']
        info.append(f"|{k}|{items[k]['fly']['test']}|{num(f['base'])}|{num(a['L'])} → {num(z['L'])}|{num(a['R'])} → {num(z['R'])}|{num(a['half'])}|{q['high']}/3|"+('保留' if q['keep'] else '排除')+'|')
    info+=['', '依實驗者確認，12/17 開迴路 test 02 的 README 已由 Sample ID 1 更正為 2。','']
    with (stage/'HANDOFF.md').open('a',encoding='utf8') as file:file.write('\n'.join(info))
