"""Render identical analyses for the assigned angular window only."""
import json,re
import numpy as np
from trial_stability import label,stroke,dot,start,POST,AVG,INK,number
from sector_stats import CACHE
import contrasts, compact_bars
from rear_panels import load

def windows(summary):
    records=load()
    for k,r in records.items():
        path=CACHE/(k+'_extra.json')
        if path.exists():
            points=json.loads(path.read_text('utf8'))['points']
            for t,p in zip(r['first'],points,strict=True):
                np.testing.assert_allclose([t['front'],t['front10']],[p['wide'],p['bahl10']],rtol=0,atol=1e-5)
                t['origin']=180-abs(p['start'])
                t['end']=180-p['late']
        path=CACHE/(k+'_book.json')
        if path.exists():
            book=json.loads(path.read_text('utf8'))
            for ph in ['on','off']:
                for a,b in zip(r[ph],book['states'][ph]['trials'],strict=True):
                    np.testing.assert_allclose(a['ref'],b['sector'],atol=.00001)
    from weekly_inputs import PRIOR
    src=(PRIOR/'assets/assay-readouts.js').read_text('utf8')
    historical=json.loads(src.split('=',1)[1].strip().rstrip(';'))['flies']
    for g in summary.values():
        if g['zone']!='front':continue
        for k in g['ids']:
            path=CACHE/(k+'_extra.json')
            points=json.loads(path.read_text('utf8'))['points'] if path.exists() else historical[k]
            rows=records[k]={'first':[]}
            for p,t in zip(points,g['trials'][k],strict=True):
                np.testing.assert_allclose([p['obs'],p['null']],[t['front']['obs'],t['front']['null']],atol=1e-4)
                rows['first'].append(dict(narrow=p['bahl10'],wide=p['wide'],origin=p.get('start'),end=p.get('late')))
    return records

def sig(v):
    return ('—' if v is None else f'p = {v:.4f}  '+contrasts.mark(v))

def panel(title,values,labels,test,ref=None,top=100):
    x=(107,291)
    y=lambda v:214-143*v/top
    out=['<svg class="rear-plot" viewBox="0 0 380 273" role="img" aria-label="'+title+'">',
         label(190,17,title,color=INK,weight=650,size=14)]
    for v in np.linspace(0,top,5):
        out += [label(34,y(v)+4,f'{v:g}','end'),stroke(40,y(v),362,y(v))]
    for i,name in enumerate(labels):
        out.append(label(x[i],234,name,weight=600))
        if ref:
            out.append(stroke(x[i]-50,y(ref[i]),x[i]+50,y(ref[i]),'#876340',1.6,'stroke-dasharray="4 3"'))
            out.append(label(x[i],50,sig(test[i]),size=11.5,color=INK,weight=600))
    if not ref:
        out.extend([stroke(x[0],55,x[1],55,INK,1.5),label(199,48,sig(test),size=12,color=INK,weight=650)])
    for key,(a,b) in values.items():
        out.extend([f'<g><title>{key}　{labels[0]} {a:.2f}　{labels[1]} {b:.2f}</title>',
                    stroke(x[0],y(a),x[1],y(b),'#92aaa4',1.6),
                    dot(x[0],y(a),'#799a92',4),dot(x[1],y(b),'#799a92',4),'</g>'])
    a,b=np.mean(list(values.values()),axis=0)
    out.extend([stroke(x[0],y(a),x[1],y(b),POST,3.2),dot(x[0],y(a),POST,5.5),dot(x[1],y(b),POST,5.5),
                label(x[0],254,f'{a:.2f}',color=POST,weight=650,size=14),label(x[1],254,f'{b:.2f}',color=POST,weight=650,size=14)])
    return ''.join(out)+'</svg>'

def curve(title,values,p,delta):
    a=np.array(list(values.values()),float)
    floor=-50 if "(pp)" in title else 0
    high=100
    x=lambda j:43+29*j
    y=lambda v:202-139*(v-floor)/(high-floor)
    out=[f'<svg class="rear-plot" viewBox="0 0 327 267" role="img" aria-label="{title}">',
         label(165,17,title,size=13,weight=650,color=INK),stroke(x(1),48,x(8),48,INK,1.4),
         label(174,41,'首末三次  '+sig(p),size=11.5,color=INK,weight=600)]
    for v in np.arange(floor,101,25):
        out.extend([label(32,y(v)+4,f'{v:g}','end'),stroke(38,y(v),310,y(v),'#a0b1ac' if v==0 else '#dbe3df')])
    for i in range(10):out.append(label(x(i),219,i+1))
    for k,row in [*values.items(),('平均',a.mean(0))]:
        main=k=='平均'
        c=POST if main else '#91a9a2'
        path=' '.join(f'{x(i)},{y(v):.2f}' for i,v in enumerate(row))
        out.append(f'<polyline points="{path}" fill="none" stroke="{c}" stroke-width="{2.6 if main else 1.4}"><title>{k}</title></polyline>')
        for i,v in enumerate(row):
            out.append(f'<g><title>{k} · T{i+1}　{v:.2f}</title>'+dot(x(i),y(v),c,4 if main else 3)+'</g>')
    out.extend([label(170,236,'Trial'),label(170,256,'末三次 − 首三次    '+number(delta,2,True)+' pp',color=POST,size=12,weight=650)])
    return ''.join(out)+'</svg>'

def supplements(g,windows,key=None):
    ids=[key] if key else g['ids']
    n=len(ids)
    z=g['zone']
    back=z=='back'
    zone='後方' if back else '前方'
    angle='45°' if back else '30°'
    color=POST if back else AVG
    prefix=g['code']+('-'+key if key else '')
    def header(code,title):return start(prefix+'-'+code,title,n,10*n).replace('read-figure stb','read-figure stb rear-panel')
    def pairs(fun):
        a={k:np.array([fun(w,t[z]) for w,t in zip(windows[k]['first'],g['trials'][k],strict=True)]) for k in ids}
        if key:return {f'T{i+1}':v for i,v in enumerate(a[key])}
        return {k:v.mean(0) for k,v in a.items()}
    first=pairs(lambda w,t:(w['narrow'],w['wide']))
    main=pairs(lambda w,t:(t['null'],t['obs']))
    ref=[100/18,25 if back else 100/6]
    tests=contrasts.holm([contrasts.paired([row[j]-ref[j] for row in first.values()]) for j in range(2)])
    p=(g['rows'][key] if key else g)['adj']
    def colorize(html):
        return html.replace(POST,color).replace('後方',zone) if not back else html
    out={}
    out['shuffle']=colorize(header('shuffle','後方停留與同起點打亂對照')+'<div class="rear-grid">'+
        panel('前 20 秒 · 後方佔時 (%)',first,['20 Hz · 後方 ±10°','時間加權 · 後方 ±'+angle],tests,ref)+
        panel('全 60 秒 · 後方佔時 (%)',main,['同起點打亂','實測'],p)+'</div>'+
        '<div class="st-note">窄窗僅供文獻取樣比較。虛線為均勻參照 5.6% 和 '+('25%' if back else '16.7%')+'。粗線為平均，細線為'+('各次試驗' if key else '各隻果蠅')+'。前 20 秒兩窗各與均勻值比較，完整 60 秒沿用主檢定，均列 Holm 校正後的 p 值。</div></figure>')
    if g['kind']=='random':
        dist=pairs(lambda w,t:(w['origin'],w['end']))
        pt=contrasts.paired([b-a for a,b in dist.values()])
        out['distance']=colorize(header('distance','隨機起始後是否靠近正後方？')+'<div class="rear-grid">'+
                panel('距正後方的平均角距 (°)',dist,['起始','末 20 s'],pt,top=180)+'</div>'+
                '<div class="st-note">正後方的角距為 0°。末段以 '+('180° − |θ|' if back else '|θ|')+' 按有效時間加權，與起始角距做雙尾配對符號翻轉檢定。</div></figure>')
    curves=[]
    for field,title in [('excess','超過後方打亂的佔時 (pp)'),('obs','全有效時間的後方佔時 (%)'),('walk','有效行走的後方佔時 (%)')]:
        values={k:[t[z][field] for t in g['trials'][k]] for k in ids}
        a=np.array(list(values.values()),float)
        assert np.isfinite(a).all() and a.min()>=-50
        change=a[:,-3:].mean(1)-a[:,:3].mean(1)
        p=contrasts.independent(a[0,:3],a[0,-3:]) if key else contrasts.paired(change)
        curves.append((title,values,p,change.mean()))
    lines=[header('progress','重複 trial 後的後方定位'),'<div class="rear-grid trend">']
    for (title,values,p,delta),adj in zip(curves,contrasts.holm([c[2] for c in curves])):
        lines.append(curve(title,values,adj,delta))
    lines+=['</div><div class="st-note">粗線為'+('這隻果蠅的逐次數值' if key else '每隻等權的平均，細線為個體')+'。比較第 1–3 次與第 8–10 次，三項 p 值做 Holm 校正。</div></figure>']
    out['progress']=colorize(''.join(lines))
    if back:
        books={k:{'states':{ph:{'trials':windows[k][ph]} for ph in ('on','off')}} for k in ids}
        sector=compact_bars.sectors(header('movement','條在後方區時的停留與前後位移'),books,rear=True)
        out['movement']=re.sub(r'<figcaption>.*?</figcaption>','',sector,flags=re.S)
    return out
