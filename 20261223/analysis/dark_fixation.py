"""One target per fly. Each declared set of flies is a separate statistical unit group."""
import base64,csv,io,re,hashlib
from itertools import product
from statistics import mean
from html import escape
import numpy as np
from trial_stability import label, stroke, number
from dark_groups import MEMBERS,verify
from report_paths import COHORT
from sector_stats import TARGETS,holm

TITLE={'front':'Fixation','back':'Anti-fixation'}
ZONE={'front':'前方','back':'虛擬後方'}
RANGE={'front':'|θ| < 30°','back':'135° ≤ |θ| ≤ 180°'}
COL={'front':'#087468','back':'#b74a1c'}
TINT={'front':'#e5f3ee','back':'#fceee3'}
COND={'dark':'固定起始','random':'隨機起始'}
INK='#183b39'
TXT='#465f5b'
def signed(v,d=2):
    return number(v,d,True) if abs(v)>=.5*10**-d else '0'
def star(p):
    return '***' if p<.001 else '**' if p<.01 else '*' if p<.05 else ''
def analyze(one,j):
    name=TARGETS[j]
    t=one['trials']
    def arr(field):return np.array([r[name][field] for r in t],float)
    e=arr('excess')
    assert len(e)==10 and np.allclose(e,arr('obs')-arr('null'))
    return dict(values=e,obs=arr('obs').mean(),null=arr('null').mean(),effect=e.mean(),
                train=e[:5].mean(),test=e[5:].mean(),pos=int((e>0).sum()),
                odd=e[::2].mean(),even=e[1::2].mean(),tail=arr('tail_excess')[5:].mean(),
                walk=np.nanmean(arr('walk')),p=one['p'][j],adj=one['adj'][j],
                hist=np.mean([r['hist'] for r in t],axis=0))
def summarize(groups,data):
    verify(groups)
    out={}
    for kind,pair in MEMBERS.items():
        for zone,ids in pair.items():
            code=kind+'-'+zone
            rows={k:analyze(data[k],TARGETS.index(zone)) for k in ids}
            def vals(field):return np.array([r[field] for r in rows.values()])
            eff=vals('effect')
            signs=np.array(list(product([-1,1],repeat=len(eff))))
            p=float((signs@eff>=eff.sum()-1.e-10).mean())
            g=out[code]=dict(code=code,kind=kind,zone=zone,ids=ids,rows=rows,n=len(ids),p=p,
                              trials={k:data[k]['trials'] for k in ids},
                              hist=vals('hist').mean(axis=0),trial=vals('values').mean(axis=0),
                              positive=int((eff>0).sum()),held=int((vals('test')>0).sum()),
                              both=int(((vals('train')>0)&(vals('test')>0)).sum()),
                              hit=sum(r['pos'] for r in rows.values()))
            for f in ('obs','null','effect','train','test','tail','walk'):
                g[f]=float(vals(f).mean())
            np.testing.assert_allclose(g['obs']-g['null'],g['effect'],atol=1e-7)
            np.testing.assert_allclose(g['hist'].sum(),100,atol=1e-6)
    for g,v in zip(out.values(),holm([g['p'] for g in out.values()])):g['adj']=v
    return out

def txt(x,y,v,sz=14,ink=TXT,b=500,anchor='start'):
    return label(x,y,v,anchor,ink,sz,b)
def rect(x,y,w,h,c,r=0):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{c}"/>'
def dot(x,y,color,r=5,edge='white',w=1.3):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{color}" stroke="{edge}" stroke-width="{w}"/>'
def panel(x,y,letter,title):
    return txt(x,y,letter,17,INK,750)+txt(x+25,y,title,16,INK,650)
def angle_tick(v,zone):
    if zone=='back':
        if abs(v)==180:return '0°'
        v=v+180 if v<=0 else v-180
    return str(v).replace('-','−')+'°'
def rotate_hist(h,z):
    return np.roll(h,-len(h)//2) if z=='back' else h
def parts(g):
    zone=g['zone']; color=COL[zone]; tint=TINT[zone]; n=g['n']
    header=[rect(0,0,1040,98,'#fff'),rect(18,16,5,26,color,2),
            txt(36,37,TITLE[zone],24,color,750),txt(224,36,COND[g['kind']]+'暗條   ·   '+ZONE[zone]+'   '+RANGE[zone],17,INK,600),
            txt(1016,36,f'N = {n} 隻   ·   n = {10*n} trials',16,INK,600,'end'),
            rect(18,55,1004,41,tint,5),
            txt(33,81,f'實測  {g["obs"]:.2f}%',16,INK,600),txt(207,81,f'打亂  {g["null"]:.2f}%',16,INK,600),
            txt(378,81,f'平均差  {signed(g["effect"])} 個百分點',17,color,700),
            txt(1005,81,f'群體 p = {g["p"]:.4f}     Holm p = {g["adj"]:.4f}',15,INK,550,'end')]
    a=[panel(23,130,'A','各隻的目標區佔時'),dot(269,125,color,5),txt(281,130,'實測',13),
       dot(341,125,'white',4.5,'#6a8081',1.9),txt(353,130,'打亂',13),
       txt(507,130,'差值 (pp)',13,TXT,600,'end')]
    x=lambda v:84+v*320/70
    for v in range(0,71,10):
        u=x(v)
        a.extend([stroke(u,148,u,318,'#e1eae7',1),txt(u,339,str(v),13,TXT,500,'middle')])
    for i,(k,r) in enumerate(g['rows'].items()):
        y=148+(i+.5)*170/n
        a.extend([f'<g data-fly="{k}"><title>{k}　實測 {r["obs"]:.2f}%　打亂 {r["null"]:.2f}%　差 {signed(r["effect"])} pp　Holm p = {r["adj"]:.5f}</title>',
                  txt(26,y+5,k,15,INK,650),stroke(x(r['null']),y,x(r['obs']),y,'#9cb1ab',3),
                  dot(x(r['null']),y,'#fff',5.4,'#667e7d',2),dot(x(r['obs']),y,color,6.7),
                  txt(505,y+5,signed(r['effect'])+star(r['adj']),14,color,650,'end'),'</g>'])
    a.append(txt(244,361,'有效時間佔比 (%)',13,TXT,550,'middle'))
    b=[panel(548,130,'B','暗條方位分布'),rect(794,119,16,12,tint),txt(816,130,'目標區',13),
       stroke(899,125,925,125,color,3),txt(932,130,'組平均',13)]
    x=lambda v:590+(v+180)*402/360
    y=lambda v:318-v*164/15
    for l,r in ([(-30,30)] if zone=='front' else [(-45,45)]):
        b.append(rect(x(l),154,x(r)-x(l),164,tint))
    for v in (0,3,6,9,12,15):
        b.extend([stroke(590,y(v),992,y(v),'#dce8e5',1),txt(580,y(v)+4,str(v),12,TXT,500,'end')])
    b.append(txt(550,238,'佔時 (%)',13,TXT,500,'middle').replace('<text ','<text transform="rotate(-90 550 238)" '))
    for v in range(-180,181,45):
        b.append(txt(x(v),339,angle_tick(v,zone),12.5,TXT,500,'middle'))
    def line(hist,col,w,alpha):
        hist=rotate_hist(hist,zone)
        coords=' '.join(f'{x(v):.2f},{y(z):.2f}' for v,z in zip(range(-180,181,10),np.r_[hist,hist[0]]))
        return f'<polyline points="{coords}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" opacity="{alpha}"/>'
    for k,r in g['rows'].items():
        b.append(f'<g><title>{k}</title>'+line(r['hist'],color,1.2,.25)+'</g>')
    b.append(line(g['hist'],color,2.7,1))
    for i,v in enumerate(rotate_hist(g['hist'],zone)):
        b.append(f'<g><title>{angle_tick(i*10-180,zone)}　{v:.2f}%</title>'+dot(x(i*10-180),y(v),color,2.9,'white',.8)+'</g>')
    b.append(txt(790,361,'虛擬條紋角度（每格 10°，細線為單隻）',13,TXT,500,'middle'))
    return [''.join(header),''.join(a),''.join(b)]

def cell_color(v):
    a=min(1,abs(v)/100)**.64
    end=(7,86,80) if v>0 else (94,56,140)
    return '#%02x%02x%02x'%tuple(round(u*(1-a)+b*a) for u,b in zip((248,249,247),end))
def heat(g,uid):
    zone=g['zone'];n=g['n']; color=COL[zone]
    out=[stroke(20,378,1020,378),panel(23,408,'C','每次的實測佔時減打亂對照'),
         txt(338,408,'＋ 高於對照',14,'#085b56',650),txt(456,408,'− 低於對照',14,'#643c90',650),
         txt(1016,408,f'高於對照  {g["hit"]}/{10*n} 次',14,INK,600,'end')]
    cx=lambda j:94+58*j+(10 if j>=5 else 0)
    for j in range(10):out.append(txt(cx(j)+28,439,f'T{j+1}',13,TXT,600,'middle'))
    for u,t in [(52,'個體'),(735,'前五次'),(826,'後五次'),(912,'正值次數'),(989,'百分點')]:
        out.append(txt(u,439,t,13,TXT,600,'middle'))
    for i,(k,r) in enumerate(list(g['rows'].items())+[('平均',g)]):
        y=448+35*i+(5 if i==n else 0)
        if i==n:out.append(rect(18,y-2,932,36,TINT[zone],4))
        out.append(txt(52,y+21,k,14,INK,700,'middle'))
        for j,v in enumerate(r['values'] if i<n else g['trial']):
            if i<n:
                t=g['trials'][k][j][zone]
                tip=f'{k} · T{j+1}　實測 {t["obs"]:.2f}%　打亂 {t["null"]:.2f}%　差 {signed(v)} pp'
            else:tip=f'T{j+1}　組平均 {signed(v)} pp'
            u=cx(j)
            out.extend([f'<g data-animal="{k}" data-trial="{j+1}" data-delta="{v:.10f}"><title>{tip}</title>',
                        rect(u,y,56,32,cell_color(v),2),
                        txt(u+28,y+21,signed(v,1),13.3,'#fff' if abs(v)>48 else '#132f2d',650 if i==n else 550,'middle'),'</g>'])
        for u,f in [(735,'train'),(826,'test')]:
            out.append(txt(u,y+21,signed(r[f]),14,'#075d57' if r[f]>0 else '#643c90',650,'middle'))
        count=f'{r["pos"]}/10' if i<n else f'{g["hit"]}/{10*n}'
        out.append(txt(912,y+21,count,14,INK,650,'middle'))
    h=35*(n+1)+2
    stops=''.join(f'<stop offset="{i}%" stop-color="{cell_color(100-2*i)}"/>' for i in range(0,101,2))
    out.append(f'<defs><linearGradient id="{uid}" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient></defs>')
    out.append(rect(964,448,11,h,'url(#'+uid+')'))
    for v in (100,50,0,-50,-100):
        out.append(txt(980,453+(100-v)/200*h,signed(v,0),12))
    bottom=448+h
    out.extend([txt(24,bottom+28,f'前後五次均高於對照  {g["both"]}/{n} 隻',14,INK,650),
                txt(1018,bottom+28,'個體 Holm p     * < 0.05     ** < 0.01     *** < 0.001',13,TXT,500,'end'),
                txt(24,bottom+53,'ON 60 秒，含停步。每隻 10 次等權，組內每隻等權。分組參考過同批資料，統計結果供探索。',13),
                txt(24,bottom+74,'後方位於 270° LED 的缺口，僅代表虛擬條紋中心進入該區。' if zone=='back' else '前方取虛擬條紋中心與正前方夾角小於 30°。',13)])
    return ''.join(out),bottom+90

def main_svg(g):
    head,a,b=parts(g)
    heatmap,h=heat(g,'scale-'+g['code'])
    title=COND[g['kind']]+'暗條 · '+TITLE[g['zone']]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="sg-chart" width="1040" height="{h}" viewBox="0 0 1040 {h}" '
        f'role="group" aria-label="{title}" font-family="Arial, Microsoft JhengHei, sans-serif">'
        f'<title>{title}</title>'+rect(0,0,1040,h,'white')+head+a+b+heatmap+'</svg>')

def table(g):
    html=['<div class="sg-scroll"><table><thead><tr>']
    for heading in ['個體','實測 (%)','打亂 (%)','差值 (pp)','移除該隻後 (pp)','行走時 (%)','後五次末 20 s (pp)','個體 p','Holm p']:
        html.append(f'<th>{heading}</th>')
    html.append('</tr></thead><tbody>')
    for k,r in g['rows'].items():
        rest=mean(a['effect'] for i,a in g['rows'].items() if i!=k)
        html.append(f'<tr><th>{k}</th><td>{r["obs"]:.2f}</td><td>{r["null"]:.2f}</td><td>{signed(r["effect"])}</td>'
                    f'<td>{signed(rest)}</td><td>{r["walk"]:.2f}</td><td>{signed(r["tail"])}</td><td>{r["p"]:.5f}</td><td>{r["adj"]:.5f}{star(r["adj"])}</td></tr>')
    html.append('</tbody></table></div><p>移除該隻後，重新計算同組其他個體的平均差。行走時只計有效行走期間的目標區佔時。末段另外保留每次最後 20 秒的起始角做打亂。</p>')
    return ''.join(html)

def csv_text(g):
    buf=io.StringIO(newline='')
    c=csv.writer(buf)
    c.writerow(['fly','date','test','start_type','trial','start_deg','valid_s','walk_s','target','obs_pct','shuffle_pct','excess_pp','last20_obs_pct','last20_shuffle_pct','last20_excess_pp','walking_pct_in_zone','fly_mean_excess_pp','fly_p','fly_holm34_p'])
    for k in g['ids']:
        summary=g['rows'][k]
        for t in g['trials'][k]:
            r=t[g['zone']]
            c.writerow([k,COHORT[k]['date'],COHORT[k]['test'],g['kind'],t['trial'],t['start'],t['valid_s'],t['walk_s'],TITLE[g['zone']],r['obs'],r['null'],r['excess'],r['tail'],r['tail_null'],r['tail_excess'],r['walk'],summary['effect'],summary['p'],summary['adj']])
    return buf.getvalue()

def dl(g,content,fmt):
    svg=fmt=='svg'
    mime='image/svg+xml' if svg else 'text/csv'
    payload=base64.b64encode(content.encode('utf8' if svg else 'utf-8-sig')).decode('ascii')
    filename=g['kind']+'_'+TITLE[g['zone']]+'.'+fmt
    return f'<a download="{filename}" href="data:{mime};base64,{payload}">'+('下載圖檔 SVG' if svg else '下載逐次 CSV')+'</a>'

def daily(g,key):
    name=g['zone'];r=g['rows'][key];d=g['trials'][key];color=COL[name]
    x=lambda i:90+90*i
    y=lambda v:212-1.7*v
    out=[f'<figure class="read-figure sg-daily" id="{g["kind"]}-targets-{key}" data-target="{TITLE[name]}">',
        '<h5 class="sized">'+f'<span style="color:{color}">{key} · {TITLE[name]}　{RANGE[name]}</span><span class="sample-size">N = 1 · n = 10</span></h5>',
        '<div class="sg-scroll"><svg class="sg-line" viewBox="0 0 1000 256" role="group" aria-label="逐次目標佔時與打亂對照">',
        txt(10,21,'佔時 (%)',14),dot(740,16,color),txt(753,21,'實測',14),dot(849,16,'#fff',4.5,TXT),txt(862,21,'打亂',14)]
    for v in range(0,101,25):
        out.extend([stroke(48,y(v),963,y(v),'#dce5e1',1),txt(39,y(v)+4,v,14,TXT,500,'end')])
    for i,t in enumerate(d):
        a=t[name]
        out.extend([f'<g data-trial="{i+1}"><title>T{i+1}　實測 {a["obs"]:.2f}%　打亂 {a["null"]:.2f}%　差 {signed(a["excess"])} pp</title>',
                    stroke(x(i),y(a['obs']),x(i),y(a['null']),'#aabbb6',2),
                    dot(x(i),y(a['null']),'#fff',5.2,TXT,1.6),dot(x(i),y(a['obs']),color,6),
                    txt(x(i),237,f'T{i+1}',14,TXT,600,'middle'),'</g>'])
    out.append(f'</svg></div><div class="sg-stat">實測 {r["obs"]:.2f}%　打亂 {r["null"]:.2f}%　平均差 <b>{signed(r["effect"])} 個百分點</b>　高於對照 {r["pos"]}/10 次　Holm p = {r["adj"]:.5f}{star(r["adj"])}</div></figure>')
    return ''.join(out)

def overview(page,summary):
    start=page.index('<tr><th scope="row">固定起始暗條</th>',page.index('id="repetitions"'))
    end=page.index('</tbody></table>',start)
    rows=[]
    for g in summary.values():
        n=g['n']
        zone=g['zone']
        title=TITLE[zone]
        sig=sum(r['adj']<.05 for r in g['rows'].values())
        rows.append(f'<tr><th scope="row"><a style="color:{COL[zone]}" href="#{g["kind"]}-{title.lower()}">{COND[g["kind"]]}暗條 · {title}</a></th>'
                    f'<td><b>{n} 隻</b></td><td>{g["positive"]} / {n}</td><td>{sig}</td>'
                    f'<td><b>{g["hit"]} / {10*n}</b></td><td class="qmean"><b>{signed(g["effect"])}</b> pp</td></tr>')
    prefix=page[:start].replace('果蠅<br>保留／全部','果蠅<br>保留／全部或組內隻數').replace('個體差值的平均<br>全體 → 保留','個體差值的平均<br>全體 → 保留或組內平均')
    suffix=page[end:].replace('</tbody></table>','</tbody></table><small>暗條依品質篩選後的名單分組。固定起始保留 8/9 隻，隨機起始保留 8/8 隻。各列只計該組目標區，pp 為百分點。點組名可看同一條件的左右對照。</small>',1)
    return prefix+''.join(rows)+suffix

def apply(page,groups,data,panels):
    summary=summarize(groups,data)
    import dark_reference, rear_comparisons, paired_dark
    dark_reference.checks(summary)
    windows=rear_comparisons.windows(summary)
    page=overview(page,summary)
    for kind,pair in MEMBERS.items():
        # Leave the period, condition tab and other assays in place.
        where=page.index('id="population-'+kind+'"')
        first=page.index('</header>',where)+len('</header>')
        last=page.index('<!--endreadplate-->',first)
        block=paired_dark.paired(kind,summary,panels,windows)
        block+=('<details class="sg-help"><summary>分組與統計方法</summary>'
            '<p>前方為 |θ| &lt; 30°。後方為 −180° 至 −135° 及 135° 至 180°，含兩側 135°，±180° 算同一方向。'
            '原有個體分組沿用實驗者名單。12/18 的 J02（固定）及 J04（隨機）後方佔時高於同起點打亂，前方佔時低於打亂，暫列 Anti-fixation。分組不代表達顯著。每隻只進入一組。各項指標均以所屬組的目標區計算。後方是 270° LED 顯示器的缺口，佔時增加無法單獨證明主動背向。</p>'
            '<p>每隻各取十次 ON 60 秒的有效時間，含停步。每次保留起始角，重排 2 秒角位移區塊並隨機翻轉各區塊方向，做 1,000 次打亂。'
            '每次以該組目標區的實測佔時減去打亂平均。先將十次等權平均，再以果蠅為單位取組平均。pp 代表百分點。</p>'
            '<p>個體檢定沿用 99,999 次打亂的單尾 p 值及原先篩選前 17 隻 × 2 區的 Holm 校正。'
            '群體在每組內做單尾精確符號翻轉檢定，固定與隨機起始的四組合計做四項 Holm 校正。'
            '這批資料曾用於分組，p 值供探索。熱圖單位為百分點，綠色為高於打亂，紫色為低於打亂。個體星號依 Holm p 標示，* &lt; 0.05，** &lt; 0.01，*** &lt; 0.001。前後五次的數值只用來看組內變化，不用來重新分組。</p></details>')
        page=page[:first]+'<!--readplate population-'+kind+' '+hashlib.sha256(block.encode()).hexdigest()+'-->'+block+page[last:]
    for code,g in summary.items():
        for k in g['ids']:
            anchor='id="daily-'+g['kind']+'-'+k+'"'
            if anchor not in page:
                assert COHORT[k]['date']<'20261215'
                continue
            i=page.index('<figure ',page.index(anchor))
            j=page.index('<!--endreadplate-->',i)
            body=page[i:j]
            daily_body=paired_dark.daily_body(g,k,body,windows)
            prefix=page[:i].replace(f'<span class="test-meta">{k} · ',f'<span class="test-meta">{k} · {TITLE[g["zone"]]} · ')
            page=prefix+daily_body+page[j:]
    import dark_literature
    page=page.replace('</head>',paired_dark.STYLE+'</head>',1).replace('</body>',paired_dark.SCRIPT+'</body>',1)
    return dark_literature.apply(page)

def update_handoff(md,groups,data):
    start=md.index('## 12/15 至 12/18 單暗條')
    end=md.index('## 11/30 至 12/18',start)
    pos=md.index('## 正立實驗的反應穩定度')
    walks={k:v for k,v in re.findall(r'\|\[([GHIJ]\d\d)\]\(index.html#daily-.*?\)\|[^|]+\|([^|]+)\|',md[start:end])}
    summary=summarize(groups,data)
    lines=['## 12/15 至 12/18 單暗條','',
           '每隻依指定組別設定主要目標區，十次等權。逐隻分析只列該個體所屬組的目標區。原分組不變。12/18 的 J02 和 J04 依後方佔時差為正、前方為負，暫列 Anti-fixation。個體採 99,999 次打亂及 34 項 Holm 校正。完整分組統計見文末。','']
    for g in summary.values():
        lines.extend([f'### [{COND[g["kind"]]} · {TITLE[g["zone"]]}](index.html#{g["kind"]}-{TITLE[g["zone"]].lower()})','',
                 '|日期|Test|個體|行走中位數|實測|打亂|差值 (pp)|高於打亂次數|原始 p|Holm p|',
                 '|---|---|---|---:|---:|---:|---:|---:|---:|---:|'])
        for k,r in g['rows'].items():
            m=COHORT[k]
            if m['date']<'20261215':continue
            lines.append(f'|12/{m["date"][-2:]}|{m["test"]}|[{k}](index.html#daily-{g["kind"]}-{k})|{walks[k]}|{r["obs"]:.2f}%|{r["null"]:.2f}%|{signed(r["effect"])}|{r["pos"]}/10|{r["p"]:.5f}|{r["adj"]:.5f}|')
        lines.append('')
    return (md[:start]+'\n'.join(lines)+'\n'+md[end:pos].replace('## 11/30 至 12/18','## 11/30 至 12/18 全體資料與原始主分析\n\n以下保留未分組的跨實驗比較及 Figure 1 記錄，暗條一律以原前方指標計算。分組後的結果另見文末「暗條分組分析」。',1)+md[pos:]+notes(groups,data))

def notes(groups,data):
    result=summarize(groups,data)
    lines=['','## 暗條分組分析','',
        '固定起始依實驗者指定名單，隨機起始沿用原先分組。每隻只進一組。Fixation 的主要目標為前方 |θ| < 30°。Anti-fixation 的主要目標為後方 −180° 至 −135° 及 135° 至 180°，兩側邊界均含，±180° 只計一次。後方位於 270° LED 缺口，結果表示虛擬條紋中心的佔時。','',
        '每次取 ON 60 秒含停步的有效時間，按逐幀有效秒數加權。保留起始角，將 2 秒角位移區塊重排並隨機翻轉方向。每次實測佔比扣除同區 1,000 次打亂平均，單位為百分點。先逐隻平均 10 次，再於組內等權平均。每組可下載摘要圖與逐次 CSV。角度分布以 10° 分箱，僅標示該組目標。','',
        '個體單尾檢定沿用 99,999 次打亂及原有 34 項 Holm 校正。群體單尾精確符號翻轉檢定在各組內各自計算，四項合併做 Holm 校正。分組參考過本批資料，p 值供探索。前後五次與奇偶次比較不改變名單。前文跨實驗彙總及 Paper Figure 1 保留原全體分析，與本節分組結果分開解讀。','',
        '各組均保留原版每項分析（固定起始 25 張，隨機起始 26 張）。每項分析左側為 Fixation，右側為 Anti-fixation，各自只分析指定目標。逐次熱圖、前後半及奇偶次重現性、逐隻移除、文獻取樣、同起點打亂、逐次定位、R₁、明暗及速度等只計該組個體。隨機起始另含起始角與末 20 秒的偏角。四組的目標區群體檢定合併做四項 Holm 校正。','',
        '兩組分別以自己的目標方向計算文獻取樣、實測與打亂、重複試次、區內外位移。Anti-fixation 以 180° 為中心，主窗半寬 45°，同時呈現前 20 秒以 20 Hz 取樣的窄窗（半寬 10°）。隨機起始的後方偏角為 180° − |θ|。','',
        '|起始|組別|名單|N / n|實測|打亂|差值 (pp)|高於對照次數|前五次|後五次|群體 p|Holm p|',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for g in result.values():
        n=g['n'];title=TITLE[g['zone']]
        lines.append(f'|{COND[g["kind"]]}|[{title}](index.html#{g["kind"]}-{title.lower()})|{"、".join(g["ids"])}|{n} / {n*10}|{g["obs"]:.2f}%|{g["null"]:.2f}%|{signed(g["effect"])}|{g["hit"]}/{n*10}|{signed(g["train"])}|{signed(g["test"])}|{g["p"]:.4f}|{g["adj"]:.4f}|')
    for g in result.values():
        lines+=['',f'### {COND[g["kind"]]} · {TITLE[g["zone"]]}','',
               '|個體|實測|打亂|差值 (pp)|T1–5|T6–10|奇數次|偶數次|高於打亂次數|個體 p|Holm p|',
               '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for k,r in g['rows'].items():
            lines.append(f'|{k}|{r["obs"]:.2f}%|{r["null"]:.2f}%|{signed(r["effect"])}|{signed(r["train"])}|{signed(r["test"])}|{signed(r["odd"])}|{signed(r["even"])}|{r["pos"]}/10|{r["p"]:.5f}|{r["adj"]:.5f} {star(r["adj"])}|')
    lines+=['','### 資料來源','',
           'C03（12/02）、D02（12/03）、G02（12/15）均已補回原始 test 02。每組含 10 份行為 CSV、10 份軟體時間 CSV、10 份攝影時間 CSV、10 份相機設定、10 張虛擬地圖及原版 README，未含影片。三組共 30 次 ON/OFF 的有效時間權重及平滑方位已逐幀核對。暗條分析由 sector_stats.py 讀取原始行為 CSV，dark_groups.py 指定名單，dark_fixation.py 計算組內結果。品質篩選沿用原標準，B02 不納入分組。','']
    return '\n'.join(lines)
