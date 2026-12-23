"""Paired per-analysis rows; each column and each daily plate use one assigned target."""
import re
from statistics import mean
import numpy as np
from dark_fixation import (signed, star, dl, main_svg, csv_text, parts, table, COL, TINT, TITLE,
    RANGE, COND, cell_color, TXT, daily)
from trial_stability import start
import dark_reference, rear_comparisons, rear_axes

FIG=re.compile(r'<figure\b.*?</figure>',re.S)
HEAD=re.compile(r'<h5 class="sized"><span>(.*?)</span>(.*?)</h5>',re.S)
KEYS={'前方停留與同起點打亂對照':'shuffle','隨機起始後是否靠近正前方？':'distance',
      '重複 trial 後的前方定位':'progress','條在正前方時的停留與前後位移':'movement'}
TITLES={'前方停留與同起點打亂對照':'目標區停留與同起點打亂對照','隨機起始後是否靠近正前方？':'隨機起始後是否靠近目標方向？',
        '重複 trial 後的前方定位':'重複 trial 後的目標定位','條在正前方時的停留與前後位移':'目標區內外的停留與前後位移',
        '目標區佔時差｜這隻的數值和拿掉牠後的平均':'逐隻排除後的平均佔時差'}
def intro(g,key=None):
    z=g['zone']
    if key:
        r=g['rows'][key]
        vals=r['values']
        labels=[f'T{i}' for i in range(1,11)]
        return start(g['code']+'-effect-'+key,'各次目標區佔時超過打亂對照多少？',1,10)+dark_reference.chart(z,labels,vals,r['effect'],100)+'</figure>'
    values=[v['effect'] for v in g['rows'].values()]
    body=dark_reference.chart(z,g['ids'],values,g['effect'],50)
    n=g['n']
    return (start(g['code']+'-effect','目標區佔時超過打亂對照多少？',n,n*10)+
       f'<div class="duo-stats"><span>實測 <b>{g["obs"]:.2f}%</b></span><span>打亂 <b>{g["null"]:.2f}%</b></span>'
       f'<span>平均差 <b>{signed(g["effect"])} pp</b></span></div>'+body+
       f'<div class="duo-below">{g["positive"]}/{n} 隻高於對照　p = {g["p"]:.4f}　Holm p = {g["adj"]:.4f}{star(g["adj"])}</div>'
       f'<div class="duo-download">{dl(g,main_svg(g),"svg")}{dl(g,csv_text(g),"csv")}</div></figure>')

def stability(g):
    z=g['zone']; n=g['n']; ids=g['ids']
    early=[i for i,r in g['rows'].items() if r['train']>0]
    held=[i for i in early if g['rows'][i]['test']>0]
    significant=[k for k,r in g['rows'].items() if r['adj']<.05 and r['effect']>0]
    tails=sum(g['rows'][i]['tail']>0 for i in early)
    agree=sum(r['odd']*r['even']>0 for r in g['rows'].values())
    def names(m):return '、'.join(m) or '無'
    out=[start(g['code']+'-repeat','逐次反應與前後半重現性',n,10*n),
         '<div class="duo-heat-note"><span>實測 − 打亂（pp）</span><span>高於對照 <b>'+str(g['hit'])+'/'+str(10*n)+' 次</b></span></div>',
         '<div class="duo-heat"><table><thead><tr><th>個體</th>']
    for i in range(1,11):out.append(f'<th>T{i}</th>')
    out+=['</tr></thead><tbody>']
    for k in (*ids,'平均'):
        row=g['rows'][k]['values'] if k!='平均' else g['trial']
        out.append(f'<tr data-subject="{k}"><th>{k}</th>')
        for i,v in enumerate(row):
            t=g['trials'][k][i][z] if k!='平均' else {f:mean(g['trials'][q][i][z][f] for q in ids) for f in ('obs','null')}
            tip=f'{k} · T{i+1}　實測 {t["obs"]:.2f}%　打亂 {t["null"]:.2f}%　差 {signed(v)} pp'
            ink='#fff' if abs(v)>44 else '#122927'
            out.append(f'<td title="{tip}" data-trial="{i+1}" data-delta="{v:.10f}" style="background:{cell_color(v)};color:{ink}">{signed(v,1)}</td>')
        out.append('</tr>')
    out+=['</tbody></table><table class="duo-halves"><thead><tr><th>個體</th><th>T1–5</th><th>T6–10</th><th>後五次末 20 s</th><th>正值次數</th><th>Holm p</th></tr></thead><tbody>']
    for k,r in g['rows'].items():
        p=r['adj']
        out.append(f'<tr><th>{k}</th><td>{signed(r["train"])}</td><td>{signed(r["test"])}</td><td>{signed(r["tail"])}</td><td>{r["pos"]}/10</td><td>{("&lt;.001" if p<.001 else f"{p:.3f}")}{star(p)}</td></tr>')
    out.append('</tbody></table></div>')
    test=('前五次的差值都在同一側，無法做組內置換比較。' if g['rep'] is None else
          f'後五次組間差 {signed(g["gap"])} pp，雙尾 p = {g["rep"]:.4f}，Holm p = {g["rep_adj"]:.4f}。')
    out.extend([f'<div class="duo-check">前五次高於對照　{names(early)}<br>前後半皆高於對照　<b>{names(held)}</b><br>十次合併達顯著　<b>{names(significant)}</b></div>',
                dark_reference.profile(g),'<details class="sg-detail"><summary>逐隻數值、移除單隻後的平均與檢定</summary>',table(g),
                f'<p>依組內前五次平均差是否為正，比較後五次的平均差。{test}前五次為正的個體中，有 {tails} 隻在後五次末段仍為正。奇數與偶數次同向 {agree}/{n} 隻。</p></details></figure>'])
    return ''.join(out)

def occupancy(g):
    _,a,b=parts(g)
    n=g['n']
    out=[start(g['code']+'-sectors','目標區佔時與條紋方位分布',n,10*n)]
    for box,piece,title in [('10 105 510 270',a,'目標區佔時'),('530 105 510 270',b,'條紋方位分布')]:
        out.append(f'<svg class="duo-obs" viewBox="{box}" role="group" aria-label="{title}">{piece}</svg>')
    angles=[t['start'] for ts in g['trials'].values() for t in ts]
    if g['kind']=='random':
        out.append(f'<div class="duo-below">起始角 {signed(min(angles))}° 至 {signed(max(angles))}°　左側 {sum(v<0 for v in angles)} 次　右側 {sum(v>0 for v in angles)} 次</div>')
    out.append('<details class="sg-detail"><summary>各隻在目標區內外的佔時</summary><div class="sg-scroll"><table><thead><tr><th>個體</th><th>區內</th><th>區外</th><th>打亂預期</th></tr></thead><tbody>')
    for k,r in [*g['rows'].items(),('平均',g)]:
        out.append(f'<tr><th>{k}</th><td>{r["obs"]:.2f}%</td><td>{100-r["obs"]:.2f}%</td><td>{r["null"]:.2f}%</td></tr>')
    return ''.join(out)+'</tbody></table></div></details></figure>'

def literature(f,z):
    # The histograms cover the full circle. Only the shaded target and its legend change.
    if z=='front':return f
    for x,width,part in [(164,48,36),(180,16,8)]:
        old=f'<rect x="{x}" y="24" width="{width}" height="133" fill="#e6f0eb"></rect>'
        assert f.count(old)==1
        f=f.replace(old,f'<rect x="{188-part}" y="24" width="{2*part}" height="133" fill="#f7dfcc"></rect>')
    return (f.replace('暗條方位（°，0° 為前方）','暗條方位（°，±180° 為後方）')
             .replace('前方 ±30°','後方 ±45°').replace('前方 ±10°','後方 ±10°')
             .replace('#e6f0eb','#f7dfcc').replace('#97aaa1','#bc875f')
             .replace('#08796f',COL['back']))

def same_histogram_axes(left,right):
    """Use the larger percentage axis for the four 5° plots without changing the original bins."""
    plot=re.compile(r'<svg viewBox="0 0 348 207"[^>]*>.*?</svg>',re.S)
    ticks=re.compile(r'<line x1="44" x2="332" y1="157".*?(?=<path d="M44,24V157H332")',re.S)
    def top(f):return float(re.search(r'<text x="39" y="27"[^>]*>([\d.]+)</text>',f)[1])
    charts=plot.findall(left+right)
    assert len(charts)==4
    largest=max(charts,key=top)
    axis=ticks.search(largest)[0]
    def align(m):
        svg=m[0]
        ratio=top(svg)/top(largest)
        if ratio==1:return svg
        svg=ticks.sub(lambda _:axis,svg)
        def move(path):
            # SVG series coordinates are absolute, plotting y = 157 - 133 * pct / upper.
            return re.sub(r'([ML][\d.]+,)([\d.]+)',lambda q:q[1]+format(157+(float(q[2])-157)*ratio,'.4f'),path[0])
        return re.sub(r'<path d="M[\d.]+,[^"]+"',move,svg)
    return plot.sub(align,left),plot.sub(align,right)

def targets(g,source,windows,key=None):
    source=re.sub(r'<figcaption>.*?</figcaption>','',source,flags=re.S)
    additions=rear_comparisons.supplements(g,windows,key)
    plots=[]
    for f in FIG.findall(source):
        title=HEAD.search(f)[1]
        code=KEYS.get(title)
        if code in additions:f=additions.pop(code)
        if title=='暗條方位分布與兩種文獻取樣法':f=literature(f,g['zone'])
        if g['zone']=='back':
            f=rear_axes.recenter(f.replace('米白＝正前方','米白＝0°'),f"rear-{g['kind']}-{key or 'all'}-{len(plots)}")
        plots.append((TITLES.get(title,title),f))
    assert not additions
    return plots

def group_plots(g,source,windows):
    plots=[('目標區佔時超過打亂對照多少？',intro(g)),('逐次反應與前後半重現性',stability(g)),
           ('目標區佔時與條紋方位分布',occupancy(g))]+targets(g,source,windows)
    assert len(plots)==25+(g['kind']=='random')
    return plots

def daily_body(g,k,body,windows):
    plots=targets(g,body.split('</figure>',1)[1],windows,k)
    assert len(plots)==24+(g['kind']=='random')
    return daily(g,k)+intro(g,k)+''.join(f for _,f in plots)

def group_head(g):
    z=g['zone']
    return (f'<div id="{g["kind"]}-{TITLE[z].lower()}" class="duo-side {z}"><div><b>{TITLE[z]}</b> <span>{RANGE[z]}</span></div>'
            f'<div class="duo-ids">{"、".join(g["ids"])}　·　N = {g["n"]}　n = {g["n"]*10}</div></div>')

def cell(g,f,title,index):
    z=g['zone']; h=HEAD.search(f)
    size=h[2]
    head=(f'<h5 class="sized"><span class="duo-kind">{TITLE[z]}</span>{size}'
          f'<button type="button" class="duo-enlarge" aria-label="放大 {TITLE[z]} 的{title}">放大</button></h5>')
    f=f[:h.start()]+head+f[h.end():]
    text=re.sub(r'data:[^\"]+','',f)
    assert ('後方' if z=='front' else '前方') not in text,(title,z)
    assert not (set(re.findall(r'\b[A-J]0\d\b',text))-set(g['ids'])),(title,z)
    uid=g['kind']+'-'+TITLE[z].lower()+'-plot-'+str(index)
    return f'<div class="duo-cell {z}" id="{uid}" data-set="{g["code"]}">{f}</div>'

def paired(kind,summary,panels,windows):
    a,b=[summary[kind+'-'+z] for z in ('front','back')]
    left,right=[group_plots(g,panels[g['code']],windows) for g in (a,b)]
    out=[f'<div class="duo" id="{kind}-targets"><div id="{kind}-sectors" class="duo-top">',
         group_head(a),group_head(b),'</div>']
    for i,((title,first),(match,second)) in enumerate(zip(left,right,strict=True),1):
        assert title==match,(title,match)
        if title=='暗條方位分布與兩種文獻取樣法':
            first,second=same_histogram_axes(first,second)
        note='<small>兩組各用右側色階，請依刻度比較</small>' if 'class="heat-set' in first else ''
        out.append(f'<section class="duo-row" data-analysis="{i}" id="{kind}-pair-{i}"><h4><span>{i:02d}</span>{title}{note}</h4><div class="duo-columns">')
        out.extend([cell(a,first,title,i),cell(b,second,title,i),'</div></section>'])
    out.append('</div>')
    return ''.join(out)


STYLE="""<style id="paired-target-groups">
#population-dark,#population-random{font-variant-numeric:tabular-nums}
@media screen and (min-width:1160px){
 :is(#population-dark,#population-random){width:min(calc(100vw - 76px),1640px);position:relative;left:50%;transform:translateX(-50%)}
}
.duo,.duo-cell,.duo-top,.duo-row,.duo-columns,.sg-daily{min-width:0;max-width:100%;box-sizing:border-box}
.duo{--gutter:clamp(24px,3vw,52px);margin:0 .05rem 1.5rem}
.duo-columns,.duo-top{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--gutter);position:relative}
.duo-top{position:sticky;top:0;background:white;z-index:8;padding:5px 0 8px;border-bottom:1px solid #bfcfc9}
.duo-side,.duo-cell,.duo-row{scroll-margin-top:95px}
.duo .front{--color:#086e62;--pale:#e7f4ef}
.duo .back{--color:#ac471d;--pale:#fcefe5}
.duo-side{background:var(--pale);color:var(--color);border-left:4px solid var(--color);padding:.58rem 1rem;line-height:1.55;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;column-gap:.6rem}
.duo-side b{font-size:1.12rem;font-weight:720}
.duo-side span{font-size:.94rem;margin-left:.42rem}
.duo-ids{font-size:.85rem;color:#354e4a}
.duo-row{padding:1.45rem 0 1.9rem;margin:0;border:0;border-bottom:1px solid #bdcdc8}
.duo-row>h4{display:flex;align-items:baseline;gap:.75rem;margin:0 0 .65rem;font-size:1.12rem;line-height:1.45;color:#1b3935;font-weight:650}
.duo-row>h4 span{font-size:.82rem;color:#5a776f;font-weight:600;letter-spacing:.07em}
.duo-row>h4 small{font-weight:450;font-size:.8rem;color:#526c65}
.duo-columns::before{content:"";position:absolute;top:.15rem;bottom:0;left:50%;width:1px;background:#e0e8e5}
.duo-cell{container-type:inline-size}
.duo-cell>.read-figure{margin:0;padding:0;border:0}
.duo-cell>.read-figure>h5.sized{margin:0 0 .72rem;display:flex;gap:.3rem .6rem;align-items:baseline;justify-content:start;line-height:1.45;font-size:.91rem}
.duo-cell .duo-kind{font-weight:680;color:var(--color)}
.duo-cell>figure>h5 .sample-size{font-size:.78rem;flex:1 0 auto;text-align:left}
.duo-enlarge,.duo-close{margin-left:auto;color:#305e55;font-size:.79rem;cursor:pointer;border:1px solid #cbdcd6;border-radius:4px;padding:.16rem .56rem;background:white;line-height:1.35}
.duo-enlarge:hover,.duo-close:hover{color:#124138;background:#edf5f1}
.duo-stats,.duo-below,.duo-download,.duo-heat-note{display:flex;flex-wrap:wrap;gap:.3em 1em;align-items:baseline;justify-content:center;color:#3c5550;line-height:1.6;font-size:.88rem}
.duo-stats{background:var(--pale);padding:.5rem;margin-bottom:.8rem;justify-content:space-around}
.duo-stats b{color:var(--color);font-size:1rem}
.duo-below{font-size:.87rem;margin-top:.4rem}
.duo-download{margin-top:.6rem;gap:1.5rem}
.duo-download a{font-size:.84rem;color:#116357;text-underline-offset:3px}
.duo-heat-note{justify-content:space-between;margin-bottom:.42rem;font-size:.83rem}
.duo-heat table{table-layout:fixed;width:100%;border-collapse:separate;border-spacing:2px;white-space:nowrap}
.duo-heat :is(td,th){text-align:center;padding:6px 0;font-size:clamp(11px,2.28cqw,14px);font-weight:500;line-height:1.35;border:none}
.duo-heat th{background:#f2f6f5;color:#34514b;font-weight:650}
.duo-heat tbody tr:last-child td{font-weight:650}
.duo-heat td[title]{cursor:help}
.duo-heat td[title]:hover{outline:2px solid #314841}
.duo-heat .duo-halves{margin:.55rem 0 .75rem;width:100%;table-layout:auto;border-spacing:0}
.duo-heat .duo-halves :is(td,th){border-bottom:1px solid #e3ebe7;font-size:.79rem;padding:.32rem 0}
.duo-heat .duo-halves tbody th{background:transparent}
#random-pair-2 .duo-heat table:first-child{height:202px}
#random-pair-2 .duo-heat .duo-halves{height:148px}
.duo-check{padding:.64rem .8rem;margin:.4rem 0 .8rem;background:var(--pale);font-size:.86rem;line-height:1.75;color:#37544f}
.duo-cell figure.stb>h6,#duo-view figure.stb>h6{font-size:.86rem;margin:1.1rem 0 .35rem;color:#37544f}
:is(.duo-cell,#duo-view,.test) .df-plot,:is(.duo-cell,#duo-view) .duo-obs{display:block;width:100%;max-width:560px;max-height:none;height:auto;margin:0 auto}
.duo-obs+.duo-obs{margin-top:.75rem;padding-top:.55rem;border-top:1px solid #dee6e2}
.duo-cell .loo-wrap{display:block;width:100%;max-width:none}
.duo-cell .loo-wrap>div{margin:auto;max-width:630px}
.duo-cell .loo-wrap svg{width:100%}
.duo-cell .read-panels{gap:1rem .8rem;grid-template-columns:repeat(2,minmax(0,1fr))}
.duo-cell .read-panels[style*="--cols: 1;"]{grid-template-columns:minmax(0,1fr)}
.duo-cell .read-panel>h6.sized{font-size:.83rem}
.duo-cell .phase-layout{gap:.9rem .8rem}
.duo-cell .phase-layout.starts{grid-template-columns:repeat(2,minmax(0,1fr))}
.duo-cell .phase-layout.starts .cluster:first-child{grid-column:1/-1}
.duo-cell .heat-set{--gap:8px;--rail:72px}
.duo-cell .heat-meta{font-size:.77rem}
.duo-cell .heat-set.shared+.heat-set[data-panels="1"]:last-child{width:100%;grid-column:auto}
.duo-cell .heat-set.shared+.heat-set.shared[data-panels="1"]:last-child{grid-column:1/-1}
.duo-cell .heat-panel .matrix-plot{width:100%}
.duo-cell .figure-key{margin-top:.5rem}
.duo-cell .figure-key-item{font-size:.78rem}
.sg-scroll{max-width:100%;overflow-x:auto;overscroll-behavior-x:contain}
.sg-daily .sg-line{display:block;width:100%;max-width:none;height:auto;max-height:none;min-width:620px}
.sg-stat{font-size:.85rem;line-height:1.6;color:#395b55;padding:.55rem;background:#f4f7f6;text-align:center}
.sg-detail>summary,.sg-help summary{cursor:pointer;font-size:.84rem;padding:.55em 0;font-weight:600;color:#2d5e53}
.sg-detail>p,.sg-help p{font-size:.84rem;color:#4f665e;line-height:1.65}
.sg-detail .sg-scroll table{font-size:.8rem;width:100%;white-space:nowrap;border-collapse:collapse}
.sg-detail .sg-scroll :is(th,td){padding:.35rem;text-align:right;border-bottom:1px solid #d4e1dc}
.rear-panel .rear-grid{display:flex;gap:.75rem;justify-content:center;flex-wrap:wrap;align-items:start}
.rear-panel .rear-grid svg.rear-plot{display:block;flex:1 1 255px;min-width:0;width:100%;height:auto;max-height:none;max-width:460px;margin:0}
.duo-cell .rear-panel .trend svg.rear-plot{flex:0 0 100%;max-width:385px}
.duo-cell .rear-panel .trend{gap:1.55rem}
#duo-view{width:min(1100px,94vw);max-height:90vh;max-width:96vw;border:1px solid #c8d8d2;border-radius:8px;padding:0 1.6rem 1.4rem;box-sizing:border-box;color:#223e39;overflow:auto}
#duo-view::backdrop{background:#132e2bac}
#duo-view .duo-dialog-title{position:sticky;top:0;display:flex;align-items:center;gap:1rem;z-index:6;background:white;padding:1rem 0;border-bottom:1px solid #c4d2cd}
#duo-view .duo-enlarge{display:none}
#duo-view .duo-cell{margin-top:1rem}
#duo-view .duo-cell .trend svg.rear-plot{flex:1 1 255px}
#duo-view .duo-cell :is(.duo-obs,.df-plot){max-width:800px}
@container(max-width:600px){
 .duo-cell .read-panels,.duo-cell .phase-layout:not(.starts){grid-template-columns:minmax(0,1fr)}
 .duo-cell .heat-set{--nc:1!important;--nr:var(--total)!important;width:100%;justify-self:center}
 .duo-cell .rear-grid svg.rear-plot{flex:0 0 100%;max-width:395px}
 .duo-cell .duo-stats{font-size:.78rem;column-gap:.6em}
 .duo-cell .duo-stats b{font-size:.9rem}
}
@media screen and (max-width:1035px){
 :is(#population-dark,#population-random){max-width:100%;overflow-x:auto;overscroll-behavior-x:contain}
 .duo{min-width:980px;--gutter:26px}
}
@media print{
 .duo{--gutter:15px}
 .duo-top{position:static}
 .duo-row{break-inside:avoid}
 .duo-enlarge,.duo-download{display:none}
 .duo-heat :is(td,th){font-size:7pt!important}
 .duo-cell .read-panels{grid-template-columns:minmax(0,1fr)}
}
</style>"""
SCRIPT="""<dialog id="duo-view" aria-labelledby="duo-caption"><div class="duo-dialog-title"><b id="duo-caption"></b><button type="button" class="duo-close">關閉</button></div></dialog>
<script>
(()=>{
 const dialog=document.getElementById('duo-view');
 let holder=null,active=null,focus=null;
 for(const button of document.querySelectorAll('.duo-enlarge')){
   button.addEventListener('click',()=>{
     focus=button;
     active=button.closest('.duo-cell');
     holder=document.createElement('div');
     holder.style.height=active.offsetHeight+'px';
     dialog.querySelector('b').textContent=active.closest('.duo-row').querySelector('h4').innerText;
     active.replaceWith(holder);
     dialog.append(active);
     dialog.showModal();
     dialog.scrollTop=0;
   });
 }
 dialog.querySelector('button').addEventListener('click',()=>dialog.close());
 dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();}});
 dialog.addEventListener('close',()=>{
   holder.replaceWith(active);
   focus.focus({preventScroll:true});
 });
})();
</script>"""
