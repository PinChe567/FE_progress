"""Use the weekly plots as the primary report, with matching stationary-yaw comparisons."""
import re
from itertools import count
import numpy as np
from quality import direction_plot


def simplify(page):
    """Edit markup only. Preserve SVG case, embedded image data and chart scripts."""
    def tidy(text):
        text=re.sub(r'<nav class="contents".*?</nav>|<footer class="report-files".*?</footer>','',text,flags=re.S)
        text=re.sub(r'<figcaption\b.*?</figcaption>','',text,flags=re.S)
        text=text.replace('<p id="gc-read" class="gc-reading" aria-live="polite"></p>',
                          '<div id="gc-read" class="gc-reading" aria-live="polite"></div>')
        text=re.sub(r'<p\b(?! class="(?:edition|period)").*?</p>','',text,flags=re.S)
        text=re.sub(r'(id="repetitions".*?</table>).*?</div>',r'\1</div>',text,flags=re.S)
        text=re.sub(r'<span class="sample-size same-count"><span>[^<]+</span></span>','',text)
        text=re.sub(r'(<div class="heat-key-notes")><span>(藍＝[^<]*)</span>(?:<span>(縱軸用 [^<]*)</span>)?',
                    lambda m:m[1]+' title="'+m[2]+(' · '+m[3] if m[3] else '')+'">',text)
        text=text.replace('查看原有的反向比值 OFF/ON 與配對差 OFF−ON','OFF/ON · OFF−ON')
        text=text.replace('查看校正前的六個等寬方向區間','校正前 · 六個方向區間')
        text=text.replace('查看角度定義、門檻敏感度與靜止段重抽結果','門檻敏感度與靜止段重抽')
        text=text.replace('點選編號查看該隻的分布','')
        text=text.replace('<nav class="assay-tabs"', '<div class="assay-tabs"').replace('</nav>','</div>')
        text=re.sub(r'<a role="tab" href="#[^"]+"(.*?)</a>',r'<button type="button" role="tab"\1</button>',text,flags=re.S)
        return re.sub(r'</?a\b[^>]*>','',text)
    chunks=re.split(r'(<script\b.*?</script>|<style\b.*?</style>)',page,flags=re.S)
    for i in range(0,len(chunks),2):
        chunks[i]=tidy(chunks[i])
    page=''.join(chunks)
    if '.assay-tabs a{' in page:
        page=page.replace('.assay-tabs a{color:', '.assay-tabs a{appearance:none;cursor:pointer;background:none;border:0;font:inherit;color:')
        page=page.replace('.assay-tabs a','.assay-tabs [role="tab"]')
        page=page.replace('.loo-wrap{display:grid;','.loo-wrap{display:block;max-width:760px;')
        page=page.replace("const record=element.closest('details.test');","const record=element.closest('details');")
        page=page.replace("if(location.hash!==a.hash)history.pushState(null,'',a.hash);",
                          "const hash='#'+a.getAttribute('aria-controls');if(location.hash!==hash)history.replaceState(null,'',hash);")
    return page


_SERIES=r'<g aria-label="([^"]*)"[^>]*class="read-series"[^>]*>.*?</g>'
_POINT=r'([ML])([-.\d]+),([-.\d]+)'


def density(svg,flies):
    # Translation preserves each KDE. Re-sample on the original velocity grid
    # before averaging so a large offset cannot move another fly's curve.
    ticks=re.findall(r'<line x1="([\d.]+)" [^>]*stroke="#916548"',svg)
    assert len(ticks)==2
    pixels_per_unit=(float(ticks[1])-float(ticks[0]))/(2*np.mean([f['cut'] for f in flies.values()]))
    shifted=[]
    def move(match):
        series=match[0]
        points=re.findall(_POINT,series)
        x,y=np.array([(float(px),float(py)) for _,px,py in points]).T
        key=match[1]
        if key in flies:
            new_x=x-flies[key]['base']*pixels_per_unit
            shifted.append((new_x,y))
            grid=np.unique(np.clip(np.r_[x[0],new_x,x[-1]],x[0],x[-1]))
            y=np.interp(grid,new_x,y,left=157.,right=157.)
            x=grid
        else:
            assert len(shifted)==len(flies)
            # Merge the shifted knots for an equal-weight mean of the original polylines.
            x=np.unique(np.clip(np.concatenate([x]+[u for u,_ in shifted]),x[0],x[-1]))
            y=np.mean([np.interp(x,u,v,left=157.,right=157.) for u,v in shifted],axis=0)
        path='M'+'L'.join(f'{u:.3f},{v:.3f}' for u,v in zip(x,y))
        return re.sub(r' d="M[^"]+"',' d="'+path+'"',series)
    return re.sub(_SERIES,move,svg,flags=re.S)


def waveform_axes(svg):
    # A corrected trough falls below the original -25 tick. Expand both panels.
    grid=''
    for tick in (-50,-25,0,25,50):
        y=157-133*(tick+50)/100
        grid+=f'<line x1="44" x2="332" y1="{y}" y2="{y}" stroke="#dce4e0" stroke-width="0.8"></line>'
        grid+=f'<text x="39" y="{y+3}" text-anchor="end" class="read-axis-text">{tick}</text>'
    grid+='<line x1="44" x2="332" y1="90.5" y2="90.5" stroke="#84968e" stroke-dasharray="3 3"></line>'
    return svg[:svg.index('<line')]+grid+svg[svg.index('<path d="M44,24V157H332"'):]


def replot(svg,idx,data,after):
    """Retain original marks and styles. Change the data coordinates of the series only."""
    flies={f['id']:f for f in data['flies']}
    if idx==7:
        return density(svg,flies) if after else svg
    if idx!=13 and not after:
        return svg
    ticks=[float(x.replace("−","-")) for x in re.findall(r'<text x="39"[^>]*>(.*?)</text>',svg)]
    lo,hi=min(ticks),max(ticks)
    if idx==13:
        hi=50
    ymin=-50 if idx==13 else lo
    if idx==13:
        svg=waveform_axes(svg)
    def series(match):
        label=match[1]
        f=flies.get(label[:3],data['equal'])
        if f is data['equal']:
            assert '平均' in label or '等權' in label or idx==13, label
        def value(y,i):
            orig=lo+(157-float(y))*(hi-lo)/133
            if idx==1:
                return f['pair'][1][('L','R')[i]]
            if idx==5:
                return f['oi'][1]
            if idx==14:
                return f['pair'][1]['gain'][i]
            if idx==13:
                speed=int(label.split('°')[0])
                orig=f['wave'][data['speeds'].index(speed)][0][i]
            return orig-(f['base'] if after else 0)
        def pos(v):
            assert ymin-.01<=v<=hi+.01,(idx,label,v)
            return 157-(v-ymin)*133/(hi-ymin)
        def path(m):
            coords=count()
            def point(p):
                v=value(p[3],next(coords))
                return f'{p[1]}{p[2]},{pos(v):.4f}'
            return re.sub(_POINT,point,m[0])
        dots=count()
        def circle(m):
            v=value(re.search(r' cy="([^"]+)"',m[0])[1],next(dots))
            mark=re.sub(r' cy="[^"]+"',f' cy="{pos(v):.6f}"',m[0])
            num=(f'{v:.3f}' if idx==5 else f'{v:.2f}').replace('-','−')
            return re.sub(r' · [−\-.\d]+ (?="|</title>)',' · '+num+' ',mark)
        out=re.sub(r' d="M[^"]+"',path,match[0])
        return re.sub(r'<circle\b.*?</circle>',circle,out,flags=re.S)
    return re.sub(_SERIES,series,svg,flags=re.S)


SAME='<span class="yg-same">校正前後相同</span>'
def paired(figure,idx,data):
    def panel(div):
        heading,svg=div[1] or '',div[2]
        if div.start()!=selected.start():
            return div[0].replace('</h6>',SAME+'</h6>',1)
        title=re.search('<span>([^<]+)</span>',heading)
        key=(title[1]+'　') if title else ''
        group=''
        for k,(c,name) in enumerate([('before','校正前'),('after','校正後')]):
            graph=replot(svg,idx,data,k)
            group+=f'<div class="read-panel yg-paired"><h6 class="sized">{key}<span class="yg-label yg-{c}">{name}</span></h6>{graph}</div>'
        return group
    pat=r'<div class="read-panel">(<h6\b.*?</h6>)?(<svg\b.*?</svg>)</div>'
    found=list(re.finditer(pat,figure,re.S))
    assert len(found)==(1 if idx==7 else 2),idx
    selected=found[int(idx==5)]
    figure=re.sub(pat,panel,figure,flags=re.S)
    cols=len(found)+1
    return re.sub(r'class="read-panels" style="--cols: \d;"',
                  f'class="read-panels{" yg-triple" if cols==3 else ""}" style="--cols: {cols};"',figure,1)


def directional(f):
    q=f['pair'][1]
    l,r=q['L'],q['R']
    category=('左右皆跟隨' if l<0<r else '兩側均右轉' if min(l,r)>0 else
              '兩側均左轉' if max(l,r)<0 else '兩側皆反向' if r<0<l else '含零轉速')
    return dict(name=f['id'],L=l,R=r,effect=q['half'],left=q['nL'],right=q['nR'],
                repeat=q['repeat'],both=l<0<r,category=category)


def figures(original,data):
    fs=re.findall(r'<figure\b.*?</figure>',original,re.S)
    assert len(fs)==17
    def heading(i):
        return fs[i].split('</h5>',1)[0].replace('id="raw-grid-','id="grid-')+'</h5>'
    def body(i):
        return fs[i].split('</h5>',1)[1].split('</figure>')[0]
    def selector(view):
        return f'<select class="yg-source" data-view="{view}" aria-label="資料範圍"></select>'
    def same(i):
        note=SAME.replace('校正前後相同','逐隻計算 · 校正前後相同') if i in (3,10) else SAME
        return fs[i].replace('</span><span class="sample-size">','</span>'+note+'<span class="sample-size">',1)
    parts=[]
    after=direction_plot([directional(f) for f in data['flies']])
    parts.append(heading(0)+'''
<div class="yg-row">
 <div class="yg-key"><span><i class="left"></i>光柵左移</span><span><i class="right"></i>光柵右移</span><span>平均轉速（°/s）</span></div>
 <div class="yg-control"><select id="yg-sideview" aria-label="左右轉速圖">
 <option value="both">校正前後</option><option value="pre">校正前</option><option value="post">校正後</option></select></div>
</div>
<div id="yg-side-both" class="yg-dynamic"><div id="yg-lines" class="yg-scroll"></div></div>
<div id="yg-side-pre" hidden>'''+body(0)+'''</div>
<div id="yg-side-post" class="wide-plot" hidden><div style="min-width:750px">'''+after+'''</div></div>
<details><summary>靜止平均轉速 · 三次 trial 共用基線</summary><div id="yg-bases"></div>
<button type="button" id="yg-export">逐段 CSV</button></details></figure>''')
    parts.extend([paired(fs[1],1,data),same(2),same(3)])
    parts.append('''<figure class="read-figure" id="grid-correlation"><h5>Pearson 與 Spearman · 光柵速度 × 轉速</h5>
<div class="yg-row"><div class="yg-key"><span><i></i>校正前</span><span><i class="after"></i>校正後</span></div>
<div class="yg-control">'''+selector('bars')+'''</div></div>
<div id="yg-bars" class="yg-plot yg-dynamic"></div>
<details><summary>左移、右移與轉向加速度</summary><div id="yg-cordetail"></div></details></figure>''')
    parts.extend([paired(fs[i],i,data) for i in [4,5]])
    parts.append(heading(6)+'<div class="yg-quad yg-dynamic" id="yg-matrix-pairs"></div></figure>')
    parts.append(paired(fs[7],7,data))
    fit=paired(fs[8],8,data).replace('id="raw-grid-','id="grid-')
    parts.append(fit.replace('</figure>','''
<div class="yg-fits"><div class="yg-row"><h6>分箱迴歸</h6><div class="yg-control">'''+selector('fit')+'''
<select id="yg-fitmode" aria-label="分箱方式"></select></div></div>
<div id="yg-fitplots" class="yg-two yg-dynamic"></div><div id="yg-fitresult"></div></div></figure>'''))
    parts.append(heading(9)+'''<div class="yg-control">'''+selector('conditional')+'''
<select id="yg-matrix" aria-label="條件機率">
<option value="heat">P（轉速｜光柵速度）</option><option value="givenStim">P（果蠅轉向｜光柵方向）</option>
<option value="givenTurn">P（光柵方向｜果蠅轉向）</option><option value="heatA">P（轉向加速度｜光柵速度）</option>
<option value="original">原圖 · 轉速與加速度（逐隻等權）</option></select></div>
<div id="yg-maps" class="yg-dynamic"></div><div id="yg-original" hidden>'''+body(9)+'''</div></figure>''')
    parts.append(same(10).replace('</figure>','''<div class="yg-row yg-compact"><h6>各 trial · 校正前 → 校正後</h6>
<div class="yg-control">'''+selector('trial')+'''</div></div><div id="yg-trialtable"></div></figure>'''))
    acc=body(11)
    acc=acc[acc.index('<div class="heat-set"',acc.index('<div class="heat-set"')+1):].removesuffix('</div>')
    parts.append(heading(11)+'''<div class="yg-control">
<select id="yg-waveview" aria-label="轉向時程"><option value="speed">轉速</option>
<option value="acc">轉向加速度 · 校正前後相同</option></select></div>
<div id="yg-timeheat" class="yg-dynamic"></div><div id="yg-accplot" class="yg-mid" hidden>'''+acc+'''</div></figure>''')
    parts.extend([same(12),paired(fs[13],13,data).replace('不同光柵速度下的原始波形','不同光柵速度下的波形'),paired(fs[14],14,data)])
    parts.append('<details><summary>原始行走資料</summary>'+fs[15]+fs[16]+'</details>')
    return '\n'.join(parts)
