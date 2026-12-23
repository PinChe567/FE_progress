"""Light grid: align the moving-period KDE modes independently of stationary baselines."""
import json
import re

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import minimize_scalar
from report_paths import subject


def moving_velocity(path):
    # Same 1 s centred window and motion/validity masks as grid_response.extract.
    d = pd.read_csv(path)
    dt = d.time_s.diff().fillna(.016).replace(0, .016)
    width = max(1, round(1/dt.median()))
    def smooth(s):
        return s.rolling(width, center=True, min_periods=1).mean()
    head = pd.Series(np.rad2deg(np.unwrap(np.deg2rad(d.z_az_deg))))
    v = smooth(head.diff()/dt)
    acc = smooth(v.diff()/dt)
    stim = 2.25*d.sti_speed*d.sti_dir.where(d.sti_dir.isin([-1, 1]), 0)
    use = (~d.block_id.isin([0, 5, 9]) & d.z_deg.notna() & v.notna()
           & acc.notna() & stim.notna())
    return v[use].to_numpy()


def density(values, axis, step):
    # Approximate the Gaussian KDE on a fine grid for plotting, refine the
    # continuous maximum and height using the exact original Gaussian kernels.
    curves, kernels = [], []
    for v in values:
        h = np.std(v, ddof=1)*len(v)**(-.2)  # Scott, one dimension
        if h <= 0:
            raise ValueError('Missing velocity spread')
        kernels.append((v, h))
        z = (v-axis[0])/step
        i = np.floor(z).astype(int)
        assert i.min() >= 0 and i.max()+1 < len(axis)
        bins = np.bincount(i, 1-(z-i), minlength=len(axis)) + np.bincount(i+1, z-i, minlength=len(axis))
        curves.append(gaussian_filter1d(bins/(len(v)*step), h/step, mode='constant', truncate=7))
    curve = np.mean(curves, axis=0)
    def exact(x):
        return np.mean([np.exp(-.5*((v-x)/h)**2).mean()/(h*np.sqrt(2*np.pi)) for v, h in kernels])
    center = axis[np.argmax(curve)]
    opt = minimize_scalar(lambda x: -exact(x), bounds=(center-.1, center+.1),
                          method='bounded', options={'xatol': 1e-8})
    if not opt.success or abs(opt.x-center) > 2*step:
        raise ValueError('Could not refine the velocity peak')
    # Re-estimate the maximum on the translated samples to verify the alignment.
    kernels = [(v-opt.x, h) for v,h in kernels]
    recentered = minimize_scalar(lambda x: -exact(x), bounds=(-.1,.1),
                                method='bounded', options={'xatol': 1e-8})
    assert recentered.success and abs(recentered.x) < 1e-5
    assert abs(recentered.fun-opt.fun) < 1e-10
    return curve, float(opt.x), float(-opt.fun), float(recentered.x)


def measure(members, reader=moving_velocity):
    values = {}
    for k in members:
        files = sorted(subject(k).glob('*_trial_??.csv'))
        assert [q.stem[-2:] for q in files] == ['01', '02', '03']
        values[k] = [reader(path) for path in files]
    pooled = np.concatenate([v for trials in values.values() for v in trials])
    step = .025
    axis = np.arange(np.floor(pooled.min())-100, np.ceil(pooled.max())+100, step)
    out = {}
    for key, rows in values.items():
        line, peak, height, residual = density(rows, axis, step)
        y = np.concatenate(rows)
        out[key] = dict(line=line, residual=residual, peak=peak, height=height, cut=float(np.percentile(abs(y), 95)),
                        n=len(y), lo=float(y.min()), hi=float(y.max()))
    return axis, out


def number(v, digits=3):
    return (f'{v:+.{digits}f}' if abs(v) >= .5*10**(-digits) else f'{0:.{digits}f}').replace('-', '−')


def draw(axis, rows, shifted, zoom=False):
    # Insert all the individual peaks into the curves, including the exact zero.
    lo = np.floor(min(d['lo']-max(d['peak'],0) for d in rows.values()))
    hi = np.ceil(max(d['hi']-min(d['peak'],0) for d in rows.values()))
    if zoom:
        lo, hi = -3., 3.
    cut = np.mean([d['cut'] for d in rows.values()])
    x = lambda v: 50+(v-lo)*427/(hi-lo)
    fine = axis[(axis>=lo) & (axis<=hi)]
    offsets = [d['peak'] if shifted else 0. for d in rows.values()]
    def samples(grid):
        return np.array([np.interp(grid+offset,axis,d['line'])
                         for d,offset in zip(rows.values(),offsets)])
    mean = samples(fine).mean(0)
    i = np.argmax(mean)
    if shifted:
        peak = 0.
        height = np.mean([v['height'] for v in rows.values()])
    else:
        left, center, right = mean[i-1:i+2]
        dx = .5*(left-right)/(left-2*center+right)
        peak = fine[i]+dx*(fine[1]-fine[0])
        height = center-.25*(left-right)*dx
    top = np.ceil(max(d['height'] for d in rows.values())*100)/100
    y = lambda v: 205-v*165/top
    grid = np.unique(np.r_[np.linspace(lo,hi,245 if zoom else 460),
                          np.arange(max(lo,-45),min(hi,45),.25), 0.,
                          peak, [d['peak']-b for d,b in zip(rows.values(), offsets)]])
    curves = samples(grid)
    for i,(d,b) in enumerate(zip(rows.values(),offsets)):
        curves[i,grid==d['peak']-b] = d['height']
    label = '校正後 · 逐隻主峰歸零' if shifted else '校正前'
    out = [f'<div class="read-panel"><h6 class="sized"><span class="yg-label yg-{"after" if shifted else "before"}">{label}</span>'
           f'<span class="sample-size">平均曲線峰位 {number(peak)} °/s</span></h6>',
           f'<svg viewBox="0 0 500 264" role="img" aria-label="{label}，轉速密度">'
           '<text x="50" y="16">機率密度 (s/°)</text>']
    for v in np.linspace(0, top, 4):
        out.append(f'<path d="M50 {y(v)}H477" stroke="#d8e2de" />'
                   f'<text x="42" y="{y(v)+4}" text-anchor="end">{v:.2f}</text>')
    out.append(f'<path d="M50 40V205H477" fill="none" stroke="#70847e"/>')
    if zoom:
        out.append(f'<path d="M{x(0)} 40V205" stroke="#7a9992" stroke-dasharray="4 3"/>')
    for v in (range(-3,4) if zoom else (lo,0,hi)):
        out.append(f'<path d="M{x(v)} 205v5" stroke="#607771"/>'
                   f'<text x="{x(v)}" y="225" text-anchor="middle">{int(v)}</text>')
    out.append('<text x="264" y="252" text-anchor="middle">果蠅轉速 (°/s)</text>')
    for v in (() if zoom else (-cut,cut)):
        out.append(f'<path d="M{x(v)} 40V205" stroke="#906141" stroke-dasharray="4 3"/>'
                   f'<text x="{x(v)}" y="32" text-anchor="middle" fill="#885937">{number(v,1)}</text>')
    for key,line in [*zip(rows,curves), ('mean',curves.mean(0))]:
        coords = ' '.join(f'{u:.3f},{v:.3f}' for u,v in zip(x(grid),y(line)))
        lab = '等權平均' if key=='mean' else key
        out.append(f'<polyline data-peak="{key}" points="{coords}" fill="none"><title>{lab}</title></polyline>')
    if zoom:
        for (k,d),off in zip(rows.items(),offsets):
            v = d['peak']-off
            color = '#2d776c' if shifted else '#466392'
            out.append(f'<circle cx="{x(v):.4f}" cy="{y(d["height"]):.4f}" r="3.6" fill="{color}" stroke="white">'
                       f'<title>{k}　{number(v)} °/s</title></circle>')
    out.append(f'<circle cx="{x(peak):.4f}" cy="{y(height):.4f}" r="3.6" fill="#126754" stroke="#fff"/>'
               f'<path d="M{x(peak)+3} {y(height)-2}l53 -21h20" fill="none" stroke="#126754"/>'
               f'<text x="{x(peak)+80}" y="{y(height)-18}" fill="#126754" font-weight="600">{height:.4f}</text>'
               '</svg></div>')
    return ''.join(out)


def render(axis, rows, original, bases):
    assert set(rows)==set(bases)
    n = len(rows)
    title = '移動時的轉速分布'
    out = [f'<figure class="read-figure pg" id="grid-velocity-peaks"><h5 class="sized"><span>{title}</span>'
           f'<span class="sample-size">N = {n} · n = {3*n}</span></h5>',
           '<div class="pg-toolbar"><button type="button" aria-pressed="false">放大峰頂 ±3 °/s</button></div>',
           '<div class="read-panels" data-pg="wide" style="--cols: 2;">', draw(axis,rows,False), draw(axis,rows,True), '</div>',
           '<div class="read-panels" data-pg="near" style="--cols: 2;" hidden>', draw(axis,rows,False,True), draw(axis,rows,True,True), '</div>',
           '<div class="pg-key"><span>每隻</span><span>平均</span><span>原始高速門檻</span>'
           '<b>每隻 3 個 trial 共用同一位移</b></div>',
           '<div class="pg-wrap"><table><thead><tr><th>果蠅</th><th>校正前 (°/s)</th>']
    lim = max(.5,np.ceil(max(abs(d['peak']) for d in rows.values())*2)/2)
    out.append(f'<th><div class="pg-zoom"><span>−{lim:g}</span><span>0</span><span>+{lim:g}</span></div></th>'
               '<th>校正後 (°/s)</th><th>峰高 (s/°)</th><th>高速門檻 (°/s)</th></tr></thead><tbody>')
    for key,d in rows.items():
        peak = d['peak']
        zero = d["residual"]
        u = 120+108*peak/lim
        out.append(f'<tr tabindex="0" data-who="{key}"><th>{key}</th><td>{number(peak)}</td>'
                   '<td><svg viewBox="0 0 240 22" aria-hidden="true">'
                   '<path d="M12 11H228" stroke="#d6deda"/><path d="M120 0V22" stroke="#9cb8ac"/>'
                   f'<path d="M{u} 11H120" stroke="#85a59d" stroke-width="2.3"/>'
                   f'<circle cx="{u}" cy="11" r="4.4" fill="#486799"/>'
                   '<circle cx="120" cy="11" r="4.6" fill="#167461" stroke="white" stroke-width="1.3"/></svg></td>'
                   f'<td>{number(zero)}</td><td>{d["height"]:.4f}</td><td>±{d["cut"]:.2f}</td></tr>')
    out.append('</tbody></table></div>')
    # Preserve the previous view, which uses a different, stationary-period reference.
    previous = original.split('</h5>',1)[1].rsplit('</figure>',1)[0]
    out.append('<details><summary>原靜止期平均轉速校正 · 後續分析沿用此基線</summary>'+previous+
               '<div class="pg-wrap"><table><thead><tr><th>果蠅</th><th>移動期峰位 (°/s)</th>'
               '<th>靜止基線 (°/s)</th><th>扣除基線後峰位 (°/s)</th></tr></thead><tbody>')
    for k,d in rows.items():
        out.append(f'<tr><th>{k}</th><td>{number(d["peak"])}</td><td>{number(bases[k])}</td>'
                   f'<td>{number(d["peak"]-bases[k])}</td></tr>')
    out.append('</tbody></table></div></details></figure>')
    return ''.join(out)


STYLE = """<style>
.pg [hidden] {display:none!important}
.pg .pg-toolbar {text-align:right;margin:0 0 .4rem}
.pg-toolbar button {border-radius:5px;background:white;border:1px solid var(--rule);padding:4px 9px;color:var(--muted);font:inherit;font-size:.83rem;cursor:pointer}
.pg-toolbar button[aria-pressed=true] {background:#e6f1ee;color:#195c51}
.pg .read-panel>svg {max-width:100%;max-height:none;font-size:13px}
.pg .read-panel>svg text:not([fill]) {fill:var(--muted)}
.pg .read-panel>svg polyline {stroke:#9caeb0;stroke-width:1.5;opacity:.77}
.pg .read-panel>svg polyline[data-peak=mean] {stroke:#1b7162;stroke-width:2.9;opacity:1}
.pg .read-panel>svg polyline.pg-focus {stroke:#284e91;stroke-width:2.4;opacity:1}
.pg.pg-trace polyline:not(.pg-focus) {opacity:.24!important}
.pg-key,.pg-key span,.pg-zoom {display:flex;align-items:center;gap:.45rem}
.pg-key {font-size:.86rem;color:var(--muted);flex-wrap:wrap;gap:1.2rem;margin:.45rem 0 .8rem}
.pg-key span:before {content:"";width:24px;border-top:2px solid #9caeb0}
.pg-key span:nth-child(2):before {border-top:3px solid #1b7162}
.pg-key span:nth-child(3):before {border-top:1.7px dashed #906141}
.pg-key b {margin-left:auto;font-weight:500}
.pg-wrap {overflow:auto}
.pg .pg-wrap table {font-variant-numeric:tabular-nums;border-collapse:collapse;width:100%;white-space:nowrap;font-size:.88rem}
.pg .pg-wrap tr>th,.pg .pg-wrap tr>td {text-align:center!important;padding:5px 8px;border-bottom:1px solid #dde6e2}
.pg .pg-wrap tr>th:first-child {position:sticky;left:0;background:#f3f7f5}
.pg .pg-wrap thead th {font-weight:600;background:#f3f7f5}
.pg .pg-wrap tr[data-who]>:nth-child(2) {color:#385781}
.pg .pg-wrap tr[data-who]>:nth-child(4) {color:#126754}
.pg .pg-wrap tr[data-who]:is(:hover,:focus) {background:#e8f3ee}
.pg .pg-wrap td svg,.pg-zoom {display:block;width:220px;margin:0 auto}
.pg .pg-zoom {box-sizing:border-box;padding:0 4px;display:flex;justify-content:space-between;color:var(--muted);font-weight:400;font-size:.8rem}
.pg.pg-near .pg-key span:nth-child(3) {display:none}
.pg details {margin-top:.8rem}
.pg details summary {cursor:pointer;color:var(--muted);font-size:.86rem}
@media(max-width:520px){.pg .pg-wrap tr[data-who]>td:nth-child(3),.pg .pg-wrap th:has(.pg-zoom) {display:none}}
@media(max-width:740px){.pg .read-panels {grid-template-columns:minmax(0,1fr)}.pg-key b {margin-left:0}}
</style>"""
SCRIPT = """<script>
(() => {
 const fig = document.getElementById('grid-velocity-peaks');
 const button = fig.querySelector('.pg-toolbar button');
 button.addEventListener('click',()=>{
   const near = fig.classList.toggle('pg-near');
   button.setAttribute('aria-pressed', String(near));
   button.textContent = near ? '回到完整範圍' : '放大峰頂 ±3 °/s';
   fig.querySelector('[data-pg=wide]').hidden=near;
   fig.querySelector('[data-pg=near]').hidden=!near;
 });
 const lines = fig.querySelectorAll('polyline[data-peak]');
 function trace(key) {
   fig.classList.toggle('pg-trace',!!key);
   lines.forEach(l=>l.classList.toggle('pg-focus',l.dataset.peak===key));
 }
 for (const row of fig.querySelectorAll('[data-who]')) {
   for (const name of ['pointerenter','focus']) row.addEventListener(name,()=>trace(row.dataset.who));
   for (const name of ['pointerleave','blur']) row.addEventListener(name,()=>trace(''));
 }
})();
</script>"""


def apply(page, members, measured=None):
    page = re.sub(r'<!--velocity-plot-->.*?<!--/velocity-plot-->', '', page, flags=re.S)
    data = json.loads(page.split('id="yg-payload">',1)[1].split('</script>',1)[0])
    bases = {d['id']:d['base'] for d in data['flies']}
    axis, rows = measure(members) if measured is None else measured
    for fly in data['flies']:
        d = rows[fly['id']]
        assert d['n']==fly['n'] and abs(d['cut']-fly['cut'])<1e-5
    start = page.index('id="population-grid"')
    anchor = page.index('移動時的轉速分布', start, page.index('<!--yaw-original-->',start))
    pos = page.rindex('<figure ',start,anchor)
    end = page.index('</figure>',anchor)+len('</figure>')
    original = page[pos:end]
    if 'id="grid-velocity-peaks"' in original:
        saved = page.index('<!--yaw-original-->',start)
        where = page.index('移動時的轉速分布',saved)
        raw = page[page.rindex('<figure ',saved,where):page.index('</figure>',where)+len('</figure>')]
        from grid_layout import paired
        original = paired(raw,7,data)
    def mark(s):
        return '<!--velocity-plot-->'+s+'<!--/velocity-plot-->'
    out = page[:pos]+render(axis,rows,original,bases)+page[end:]
    return out.replace('</head>',mark(STYLE)+'</head>',1).replace('</body>',mark(SCRIPT)+'</body>',1)
