"""Exploratory within-fly comparisons for the closed-loop light-bar trial figure."""
from itertools import product

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from report_paths import subject


PHASES = ('on', 'off')


def moments(angle, w, active, half):
    z = np.exp(-1j*np.deg2rad(angle))
    def vector(weight):
        if weight.sum() <= 0:
            return None
        return (weight*z).sum()/weight.sum()
    v = vector(w)
    walked = vector(w*active)
    a, b = vector(half), vector(w-half)
    if v is None or a is None or b is None:
        raise ValueError('Incomplete trial window')
    return dict(R=float(abs(v)), angle=float(np.angle(v, deg=True)),
                Rwalk=float(abs(walked)) if walked is not None else None,
                walkAngle=float(np.angle(walked, deg=True)) if walked is not None else None,
                walk=float(w[active].sum()/w.sum()), valid=float(w.sum()),
                a=float(np.angle(a)), b=float(np.angle(b)))


def read_trial(path):
    # Match the notebook scatter's raw azimuth, valid steps and forward walking bouts.
    d = pd.read_csv(path)
    t, state, theta, x, y, dt = d[['time_s','state','z_az_deg','x_mm','y_mm','delta_time_s']].to_numpy(float).T
    gap = np.diff(t, prepend=np.nan)
    valid = (np.isfinite([t,state,theta,x,y,dt,gap]).all(0) & (gap>0) & (gap<=.05)
             & (dt>0) & (dt<=.05) & (abs(gap-dt)<=.001)
             & np.r_[False, (state[1:]==state[:-1]) & np.isfinite(theta[:-1])])
    end = t[state==2][0]
    result = {'full': {}, 'matched': {}}
    for j, phase in enumerate(PHASES, 1):
        ix = np.flatnonzero((state==j) & valid)
        start = t[state==j][0]
        tt = t[ix]
        original = np.minimum(dt[ix], tt-start)
        forward = y[ix]/dt[ix] > .5
        active = np.zeros(len(ix), dtype=bool)
        for bout in np.split(np.flatnonzero(forward), 1+np.flatnonzero(np.diff(ix[forward])!=1)):
            if original[bout].sum() >= .2:
                active[bout] = True
        def weights(lo, hi):
            return np.maximum(0, np.minimum(tt,hi)-np.maximum(tt-original,lo))
        lo = end-20 if j==1 else end
        result['matched'][phase] = moments(theta[ix], weights(lo,lo+20), active, weights(lo,lo+10))
        mid = (start+end)/2 if j==1 else (start+tt[-1])/2
        result['full'][phase] = moments(theta[ix], original, active, np.minimum(original,weights(start,mid)))
    return result


def measure(members):
    data = {'matched': {}, 'full': {}}
    for key in members:
        for view in data:
            data[view][key] = {ph: [] for ph in PHASES}
        for j, path in enumerate(sorted(subject(key).glob('*_trial_??.csv')),1):
            assert int(path.stem[-2:])==j
            for view, pair in read_trial(path).items():
                for phase, rec in pair.items():
                    data[view][key][phase].append(dict(rec, trial=j))
    return data


def stats(trials):
    # Same and different trials use the identical halves, within fly and phase.
    angles = np.radians([q['angle'] for q in trials])
    first, last, r, walk = (np.array([q[k] for q in trials]) for k in ('a','b','R','walk'))
    cosines = np.cos(first[:,None]-last[None,:])
    same = cosines.diagonal().mean()
    cross = cosines[~np.eye(len(trials),dtype=bool)].mean()
    rho = spearmanr(r,walk).statistic if np.ptp(walk) and np.ptp(r) else np.nan
    return [r.mean(), 1-abs(np.exp(1j*angles).mean()), same-cross, rho, same, cross]


def summarize(view):
    flies = list(view)
    summary = np.array([[stats(view[k][ph]) for ph in PHASES] for k in flies])
    def exact(d):
        d = d[np.isfinite(d)]
        if not len(d):
            return np.nan
        flips = np.array(list(product((-1,1),repeat=len(d))))
        return float(np.mean(abs(flips@d)>=abs(d.sum())-1e-12))
    diffs = summary[:,0]-summary[:,1]
    tests = [diffs[:,0], diffs[:,1], summary[:,0,2], summary[:,1,2],
             summary[:,0,3], summary[:,1,3]]
    p = np.array([exact(d) for d in tests])
    order = np.argsort(p)
    holm = np.empty_like(p)
    holm[order] = np.minimum(1, np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)))
    return summary, p, holm


def fmt(v, signed=False):
    if not np.isfinite(v):
        return '—'
    return (f'{v:+.3f}' if signed else f'{v:.3f}').replace('-', '−')


def fits(points, pair):
    """Fit the displayed trials only, using the horizontal axis's actual units."""
    labels, paths = [], []
    scale = 1 if pair else 100
    pooled = [p for trials in points.values() for p in trials]
    for key, trials in [('',pooled), *points.items()]:
        # Original data, before any SVG coordinate rounding.
        sample = np.asarray(trials, float).reshape(-1,2)
        x,y = sample[np.isfinite(sample).all(axis=1)].T
        x = x*scale
        scope = f'data-scope="{key}"' + (' hidden' if key else '')
        r = rho = r2 = np.nan
        equation = '無法擬合'
        if x.size>=2 and np.ptp(x)>0:
            dx,dy = x-x.mean(),y-y.mean()
            slope = (dx@dy)/(dx@dx)
            intercept = y.mean()-slope*x.mean()
            if np.ptp(y)>0:
                r = float(np.corrcoef(x,y)[0,1])
                rho = float(spearmanr(x,y).statistic)
                r2 = float(1-((y-intercept-slope*x)**2).sum()/(dy@dy))
            op = '−' if slope<0 else '+'
            decimals = 3 if pair else 5
            equation = f'ŷ = {fmt(intercept)} {op} {abs(slope):.{decimals}f}x'
            # Intersect the fitted line with the R1 scale, without extrapolating.
            lo,hi = x.min(),x.max()
            if slope:
                a,b = sorted((-intercept/slope,(1-intercept)/slope))
                lo,hi = max(lo,a),min(hi,b)
            if hi>=lo:
                def vertex(v):
                    return f'{40+282*v/scale:.4f} {195-166*(intercept+slope*v):.4f}'
                line = f'M{vertex(lo)} L{vertex(hi)}'
                paths.append(f'<g class="lc-fit-path" {scope} aria-hidden="true">'
                             f'<path d="{line}" class="lc-fit-edge"/><path d="{line}" class="lc-fit-line"/></g>')
        identity = '<span class="lc-equality">ON = OFF</span>' if pair else ''
        labels.append(f'<div class="lc-fit" {scope}>'
                      f'<div class="lc-eq"><span class="lc-trend">{equation}</span>{identity}</div>'
                      '<div class="lc-coef">'
                      f'<span>Pearson r <b>{fmt(r)}</b></span>'
                      f'<span>Spearman ρ <b>{fmt(rho)}</b></span>'
                      f'<span>R² <b>{fmt(r2)}</b></span></div></div>')
    return ''.join(labels), ''.join(paths)


def plot(view, styles, mode):
    pair = mode=='pair'
    title = '同一 trial 的 R₁ 配對' if pair else mode.upper()+' · 有效行走比例與 R₁'
    n = sum(len(z['on']) for z in view.values())
    label = 'OFF R₁' if pair else '有效行走比例 (%)'
    out = [f'<div class="read-panel" data-chart="{mode}"><h6 class="sized"><span>{title}</span>'
           f'<span class="sample-size">n = {n}</span></h6>',
           f'<svg viewBox="0 0 344 249" role="group" aria-label="{title}">',
           '<text x="40" y="15">'+('ON R₁' if pair else '全時 R₁')+'</text>']
    for tick in [0,.25,.5,.75,1]:
        x,y = 40+282*tick,195-166*tick
        out.append(f'<path d="M40 {y}H322" stroke="#d8e2de"/>'
                   f'<text x="33" y="{y+4}" text-anchor="end">{tick:g}</text>'
                   f'<path d="M{x} 195v4" stroke="#6f837c"/>'
                   f'<text x="{x}" y="214" text-anchor="middle">{tick if pair else 100*tick:g}</text>')
    out.append('<path d="M40 29V195H322" fill="none" stroke="#647c75"/>'
               f'<text x="181" y="240" text-anchor="middle">{label}</text>')
    if pair:
        out.append('<path d="M40 195L322 29" stroke="#72847f" stroke-dasharray="4 3" stroke-width="1.3"/>')
    samples = {key: [] for key in view}
    for key, points in view.items():
        for a,b in zip(points['on'],points['off'],strict=True):
            assert a['trial']==b['trial']
            q = a if mode=='on' else b
            x,y = (b['R'],a['R']) if pair else (q['walk'],q['R'])
            samples[key].append((x,y))
            desc = (f'{key} · trial {a["trial"]:02d}\n'
                    f'ON　R₁ {a["R"]:.3f}　行走 {a["walk"]:.1%}\n'
                    f'OFF　R₁ {b["R"]:.3f}　行走 {b["walk"]:.1%}\n'
                    f'ON − OFF　ΔR₁ {fmt(a["R"]-b["R"],True)}')
            out.append(f'<g class="cl-point" data-sample="{key}" data-trial="{a["trial"]}" '
                       f'transform="translate({40+282*x:.4f} {195-166*y:.4f})" tabindex="0" '
                       f'role="img" aria-label="{desc}"><circle r="8" class="cl-ring"/>'
                       f'<g fill="{styles[key][0]}"><circle r="4.35"/></g></g>')
    annotations,lines = fits(samples, pair)
    out.insert(1,annotations)
    out.append(lines+'</svg></div>')
    return ''.join(out)


def caption(view, key, avg):
    data = list(view.items())
    pairs = [(t,u) for _,z in data for t,u in zip(z['on'],z['off'],strict=True)]
    won = sum(t['R']>u['R'] for t,u in pairs)
    walk_pairs = [[(t['Rwalk'],u['Rwalk']) for t,u in zip(z['on'],z['off'],strict=True)
                   if t['Rwalk'] is not None and u['Rwalk'] is not None] for _,z in data]
    walk_pairs = [np.mean(v,0) for v in walk_pairs if v], sum(map(len,walk_pairs))
    stat = np.mean(walk_pairs[0],0) if walk_pairs[0] else [np.nan,np.nan]
    scope = key if key else '每隻等權平均'
    hidden = ' hidden' if key else ''
    return (f'<div class="lc-caption" data-scope="{key}"{hidden}><span>{scope}</span>'
            f'<b>ON &gt; OFF　{won}/{len(pairs)} 個 trial</b>'
            f'<b>ΔR₁　{fmt(avg[0,0]-avg[1,0],True)}</b>'
            f'<span>ON、OFF 都有行走的 {walk_pairs[1]} 對，行走 R₁　'
            f'ON {fmt(stat[0])}　OFF {fmt(stat[1])}</span></div>')


def report(view, styles):
    summary, p, adj = summarize(view)
    avg = np.nanmean(summary,axis=0)
    labels = ('全時 R₁','偏好角圓周變異','前後半相似度差','R₁ 與行走比例 ρ')
    titles = ('同一 trial 內的方位集中度，愈高愈集中',
              '每隻跨 trial 的偏好角圓周變異，愈高愈分散',
              '前後半方位的餘弦相似度，同一次減去同隻的不同次',
              '同隻不同 trial 之間的 Spearman 相關')
    out = [caption(view,'',avg)]
    for key, row in zip(view,summary):
        out.append(caption({key:view[key]},key,row))
    out.append('<div class="lc-table"><table><thead><tr><th>ON ／ OFF</th>')
    def cell(row,j):
        sign = j in (2,3)
        return f'<span>{fmt(row[0,j],sign)}</span> / <span>{fmt(row[1,j],sign)}</span>'
    for k in view:
        out.append(f'<th data-rowkey="{k}"><i style="background:{styles[k][0]}"></i>{k}</th>')
    out.append('<th>平均</th></tr></thead><tbody>')
    for j,label in enumerate(labels):
        out.append(f'<tr><th title="{titles[j]}">{label}</th>')
        for k,row in zip(view,summary):
            out.append(f'<td data-rowkey="{k}">{cell(row,j)}</td>')
        out.append(f'<td>{cell(avg,j)}</td></tr>')
    out.append('</tbody></table></div>')
    out.append('<div class="lc-def">圓周變異越高，跨 trial 的偏好角越分散。前後半相似度差為同一 trial 減去同隻果蠅的不同 trial。圖中係數按顯示的 trial 合併計算，表中 ρ 先逐隻計算再平均。</div>')
    out.append('<details><summary>配對計算與統計檢定</summary>'
               '<div class="lc-def">實線為含截距的最小平方法擬合，左圖虛線為 ON = OFF。'
               '行走比例以百分點作為 x。R² 為線性擬合的決定係數。合併圖中的相關包含個體間差異，每隻果蠅的多次 trial 為重複測量。'
               '方位和行走判定沿用上圖的原始角度與前進速度，以有效時間加權，與前面主分析的平滑軌跡略有差異。全時 R₁ 包含停步。'
               '角度分散以 1 − |平均單位方向向量| 計算，每個 trial 的偏好角等權。'
               '每段平分後，計算前、後半圓周平均角差的餘弦，再與同隻同條件所有不同次配對比較。'
               f'ON 同次 {fmt(avg[0,4])}、跨次 {fmt(avg[0,5])}，OFF 同次 {fmt(avg[1,4])}、跨次 {fmt(avg[1,5])}。'
               '每隻先算統計量，再以果蠅為單位做雙尾精確符號翻轉。每個時窗內的六項探索檢定採 Holm 校正。</div>'
               '<div class="lc-table"><table><thead><tr><th>比較</th><th>估計值</th><th>雙尾 p</th><th>Holm p</th></tr></thead><tbody>')
    tests = [('全時 R₁ · ON − OFF',avg[0,0]-avg[1,0]), ('圓周變異 · ON − OFF',avg[0,1]-avg[1,1]),
             ('前後半相似度差 · ON',avg[0,2]), ('前後半相似度差 · OFF',avg[1,2]),
             ('R₁ 與行走比例 ρ · ON',avg[0,3]), ('R₁ 與行走比例 ρ · OFF',avg[1,3])]
    for (name,value),pv,pa in zip(tests,p,adj):
        out.append(f'<tr><th>{name}</th><td>{fmt(value,True)}</td><td>{pv:.5f}</td><td>{pa:.5f}</td></tr>')
    out.append('</tbody></table></div></details>')
    return ''.join(out)


def render(data, styles, legend):
    out = ['<figure class="read-figure lc" id="light-trial-comparison">'
           '<div class="lc-head"><h5>亮條開關前後的集中度、偏好角與行走比例</h5>'
           '<div class="lc-options" role="group" aria-label="比較時窗">'
           '<button type="button" data-window="matched" aria-pressed="true">ON 末 20 s ／ OFF 首 20 s</button>'
           '<button type="button" data-window="full" aria-pressed="false">ON 60 s ／ OFF 20 s</button></div></div>']
    for view, z in data.items():
        hide = ' hidden' if view=='full' else ''
        key = legend(list(z),styles).split('<div class="cl-sizes">',1)[0]
        n = sum(len(t['on']) for t in z.values())
        out.append(f'<div data-period="{view}"{hide}><div class="cl-trials lc-charts">'
                   +key+f'<span class="lc-n sample-size">N = {len(z)} · n = {n}</span></div>'
                   '<div class="read-panels" style="--cols: 3;">')
        for mode in ['pair','on','off']:
            out.append(plot(z,styles,mode))
        out.append('</div><div class="cl-tip" role="tooltip" hidden></div></div>')
        out.append(report(z,styles))
        out.append('</div>')
    out.append('</figure>')
    return ''.join(out)


CSS = """<style>
.lc [hidden] {display:none!important}
.lc .lc-fit {font-variant-numeric:tabular-nums;color:var(--muted);max-width:450px;margin:.4rem auto .5rem}
.lc .lc-eq,.lc .lc-coef {display:flex;align-items:center;justify-content:space-between;gap:4px}
.lc .lc-eq {font-size:.84rem;line-height:1.4;padding:.1rem 0 .4rem}
.lc .lc-trend,.lc .lc-equality {display:inline-flex;align-items:center;gap:.35rem}
.lc .lc-trend {font-weight:600;color:#133f46}
.lc .lc-trend:before,.lc .lc-equality:before {content:"";width:22px;border-top:2.5px solid #133f46}
.lc .lc-equality {font-size:.78rem}
.lc .lc-equality:before {border-top:1.5px dashed #72847f}
.lc .lc-coef {font-size:.8rem;background:#f2f6f5;line-height:1.45;padding:.28rem .6rem}
.lc .lc-coef span {display:flex;align-items:baseline;gap:.26rem;white-space:nowrap}
.lc .lc-coef b {font-size:.87rem;color:#153f41;font-weight:600}
.lc .lc-fit-path {fill:none;pointer-events:none;stroke-linecap:round}
.lc .lc-fit-edge {stroke:#fff;stroke-opacity:.84;stroke-width:4}
.lc .lc-fit-line {stroke:#133f46;stroke-width:2.35}
@media (min-width:851px) and (max-width:1100px),(max-width:375px) {
  .lc .lc-coef span {flex-direction:column;align-items:center;gap:0}
  .lc .lc-eq {flex-wrap:wrap}
}

.lc-head,.lc-options,.lc-caption {display:flex;align-items:center;flex-wrap:wrap;gap:.5rem}
.lc .lc-head {justify-content:space-between;margin-bottom:.5rem}
.lc .lc-head h5 {margin:0;font-size:1.02rem;font-weight:600;letter-spacing:.025em}
.lc .lc-options button {border-radius:5px;background:white;border:1px solid var(--rule);padding:5px 9px;
  color:var(--muted);font:inherit;font-size:.84rem;cursor:pointer}
.lc .lc-options button[aria-pressed=true] {background:#e6f1ee;color:#195c51;border-color:#afc9c2;font-weight:600}
.lc .lc-caption {font-size:.87rem;margin:.8rem 0;padding:.5rem .7rem;color:var(--muted);gap:.35rem 1.3rem;background:#f1f6f4}
.lc .lc-caption b {color:#165c51;font-weight:600}
.lc .lc-table {overflow:auto}
.lc .lc-table table {width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.81rem;white-space:nowrap}
.lc .lc-table th,.lc .lc-table td {padding:7px 5px;border-bottom:1px solid #dde6e2;text-align:center!important}
.lc .lc-table th {font-weight:600}
.lc .lc-table tr>:first-child {text-align:left!important;position:sticky;left:0;background:white}
.lc .lc-table tr>:last-child {background:#f1f6f4;font-weight:600;color:var(--ink)}
.lc .lc-table .lc-selected {background:#eaf1fb}
.lc .lc-table i {width:10px;height:10px;border-radius:50%;display:inline-block;margin-right:6px}
.lc .lc-table td span:first-child {color:#15574c}
.lc .lc-table td span:last-child {color:#465d79}
.lc .lc-def,.lc details summary {font-size:.84rem;color:var(--muted);margin:.55rem 0;line-height:1.65}
.lc details summary {cursor:pointer}
.lc .lc-n {font-size:.87rem;font-weight:600}
@media(max-width:850px){.lc .lc-charts .read-panels {grid-template-columns:minmax(0,1fr)}.lc .lc-charts .read-panel>svg {max-width:450px}}
</style>"""
JS = """<script>
(() => {
 const fig=document.getElementById('light-trial-comparison');
 for(const b of fig.querySelectorAll('[data-window]')) b.addEventListener('click',()=>{
   const key = fig.querySelector('[data-period]:not([hidden]) [data-pick][aria-pressed="true"]').dataset.pick;
   for(const tab of fig.querySelectorAll('[data-window]')) tab.setAttribute('aria-pressed',String(tab===b));
   for(const part of fig.querySelectorAll('[data-period]')) {
     part.hidden = part.dataset.period!==b.dataset.window;
     if(!part.hidden) {
       const target = [...part.querySelectorAll('[data-pick]')].find(el=>el.dataset.pick===key);
       if(target && target.getAttribute('aria-pressed')!=='true') target.click();
     }
   }
 });
})();
</script>"""


REPORT_NOTES = """
## 轉速峰位與閉迴路亮條的逐次比較

- [光柵移動期峰位](index.html#grid-velocity-peaks) 採用原圖的 1 秒置中平滑轉速、移動幀遮罩與 Scott 頻寬的 Gaussian KDE。每隻先等權平均三條 trial 密度，再以連續密度最大值的轉速為峰位。各隻的三次 trial 共用同一位移。圖的校正後曲線為各隻扣除自己的峰位，重新估計峰位以確認對齊。歸零是平移的結果，不能作為跟隨改善的證據。原本的靜止基線比較保留於折疊圖，其他跟隨分析仍取靜止平均轉速。
- [閉迴路亮條](index.html#light-trial-comparison) 的散點與配對圖沿用 notebook 未平滑的方位與前進速度。每個有效步長的前進速率大於 0.5 mm/s 且連續達 0.2 秒才算行走。每期以有效時間加權平均單位方向向量，取向量長度為 R₁，取方向為偏好角。行走 R₁ 僅比較兩期都有行走的配對。等長版取 ON 末 20 秒、OFF 首 20 秒，完整期版依實際記錄，不以短窗代替完整期。數值和使用 LOWESS 的報告主分析可略有不同。
- 各隻跨 trial 偏好角的圓周變異是 1 減去各 trial 單位方向向量等權平均的長度。同次前後半方位的角差取餘弦，減掉同隻同條件跨次的所有非對角配對平均，檢查各次自己的方向能否延續。相關採同隻同條件各 trial 的全時 R₁ 與有效行走比例之 Spearman ρ。所有群體摘要以個體等權平均，各時窗內對六個探索問題做雙尾精確符號翻轉和 Holm 校正。兩時窗共享資料，並非獨立重複。較少行走時停留同一方向也會使 R₁ 上升。
- 三張配對與行走散點圖按畫面中的 trial 直接擬合含截距的最小平方直線。左圖以 OFF R₁ 預測 ON R₁，另兩圖以有效行走百分比（0–100）預測同階段的全時 R₁。實線僅涵蓋觀測到的 x 範圍，灰色虛線為 ON = OFF。Pearson r、Spearman ρ 和決定係數 R² 以未四捨五入的數據計算。全部視圖為合併描述，包含個體間差異。下表的 ρ 平均則先逐隻計算，統計檢定仍以果蠅為單位。
"""
