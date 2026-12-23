"""Closed-loop light bar: one observation per trial and phase from the notebook."""
import math
import re
from html import escape

from report_paths import COHORT


# Use identical circles for every sample. Only the colour encodes the test.
SYMBOLS = tuple((color, '<circle r="1"/>') for color in
                ('#275BAF', '#CB5518', '#007E70', '#8147AC', '#BC2C58', '#907000'))
ASSIGNED = dict(zip(('B03', 'B06', 'C02', 'F01', 'I06', 'I07'), SYMBOLS))


def styles_for(samples):
    styles = ASSIGNED.copy()
    for key in samples:
        if key not in styles:
            i = len(styles)
            styles[key] = (f'hsl({i*137%360} 70% 36%)', SYMBOLS[i % len(SYMBOLS)][1])
    return styles


def test_name(key):
    meta = COHORT[key]
    date = meta['date']
    return f"{key} · {date[:4]}/{date[4:6]}/{date[6:]} · test {meta['test']}"


def trial_metrics(books, keys, samples):
    rows = {'on': {}, 'off': {}}
    for key in samples:
        if COHORT[key]['condition'] != 'light':
            raise ValueError(f'Unexpected assay for {key}')
        for phase, points in rows.items():
            for t in books[key]['states'][phase]['trials']:
                pair = key, int(t['trial'])
                if pair in points:
                    raise ValueError(f'Duplicate {phase} trial {pair}')
                points[pair] = dict(zip(keys, t['metrics']))
    if not rows['on'] or rows['on'].keys() != rows['off'].keys():
        raise ValueError('Expected paired ON/OFF trials')
    return rows


def radius(fraction):
    return 2.8 + 4.4 * math.sqrt(fraction)


def legend(samples, styles):
    buttons = []
    if len(samples) > 1:
        buttons.append('<button type="button" data-pick="" aria-pressed="true">全部</button>')
    for key in samples:
        color, shape = styles[key]
        icon = (f'<svg width="18" height="18" viewBox="-9 -9 18 18" aria-hidden="true">'
                f'<g transform="scale(5.7)" fill="{color}">{shape}</g></svg>')
        if len(samples) == 1:
            buttons.append(f'<span>{icon}{key}</span>')
        else:
            buttons.append(f'<button type="button" data-pick="{key}" aria-pressed="false" '
                           f'title="{test_name(key)}">{icon}{key}</button>')
    sizes = ''.join(f'<span><svg width="18" height="18" viewBox="-9 -9 18 18" aria-hidden="true">'
                    f'<circle r="{radius(f):.2f}" fill="#55736d"/></svg>{f:.0%}</span>'
                    for f in (0, .25, 1))
    return ('<div class="cl-key"><div class="cl-tests" role="group" aria-label="選擇 test">'
            + ''.join(buttons) + '</div><div class="cl-sizes"><span>每點 1 個 trial</span>'
            + '<span>有效行走</span>' + sizes + '</div></div>')


def panel(phase, walking, points, styles):
    state = 'ON 顯示條紋 60 s' if phase == 'on' else 'OFF 全暗 20 s'
    title = ('有效行走' if walking else '全部有效時間') + ' · ' + state
    ylabel = ('行走' if walking else '全時') + ' R₁'
    angle_key, r_key = ('mean_walking_deg', 'R1_walking') if walking else ('mean_deg', 'R1')
    x0, x1, y0, y1 = 43, 476, 29, 201
    def x(angle):
        return x0 + (angle + 180) * (x1 - x0) / 360
    def y(value):
        return y1 - value * (y1 - y0)
    svg = [f'<svg viewBox="0 0 500 255" role="group" aria-label="{title}">',
           f'<text x="{x0}" y="15" font-size="14">{ylabel}</text>']
    for v in (0, .25, .5, .75, 1):
        svg.append(f'<path d="M{x0} {y(v)}H{x1}" stroke="#d6e0dc"/>'
                   f'<text x="{x0-8}" y="{y(v)+4}" text-anchor="end">{v:g}</text>')
    svg.append(f'<path d="M{x0} {y0}V{y1}H{x1}" stroke="#647c75" fill="none"/>'
               f'<path d="M{x(0)} {y0}V{y1}" stroke="#95a9a3" stroke-dasharray="3 4"/>')
    for angle in (-180, -90, 0, 90, 180):
        tick = str(angle).replace('-', '−')
        svg.append(f'<path d="M{x(angle)} {y1}v5" stroke="#647c75"/>'
                   f'<text x="{x(angle)}" y="{y1+21}" text-anchor="middle">{tick}°</text>')
    svg.append(f'<text x="{x(0)}" y="247" font-size="14" text-anchor="middle">'
               f'{phase.upper()} 圓周平均方位</text>')
    count = 0
    # Larger symbols go behind smaller ones. Never impute a missing direction.
    for (key, num), m in sorted(points.items(), key=lambda row: -row[1]['activity_fraction']):
        angle, r = m[angle_key], m[r_key]
        if angle is None or r is None or (walking and not m['walking_s']):
            continue
        frac = m['activity_fraction']
        if not (-180 <= angle <= 180 and 0 <= r <= 1 and 0 <= frac <= 1):
            raise ValueError(f'Invalid metric for {key}, trial {num}')
        color, shape = styles[key]
        desc = (f'{test_name(key)} · trial {num:02d}\n{title}\n'
                f'偏好角 {angle:+.2f}°　R₁ {r:.3f}\n'
                f'有效行走 {frac:.1%}（{m["walking_s"]:.2f} / {m["valid_s"]:.2f} s）')
        svg.append(f'<g class="cl-point" data-sample="{key}" data-trial="{num}" '
                   f'data-angle="{angle}" data-r="{r}" data-walk="{frac}" '
                   f'transform="translate({x(angle):.4f} {y(r):.4f})" tabindex="0" '
                   f'role="img" aria-label="{escape(desc)}">'
                   '<circle r="10" class="cl-ring"/>'
                   f'<g transform="scale({radius(frac):.3f})" fill="{color}">{shape}</g></g>')
        count += 1
    svg.append('</svg>')
    mode = 'walking' if walking else 'all'
    return (f'<div class="read-panel" data-phase="{phase}" data-mode="{mode}">'
            f'<h6 class="sized"><span>{title}</span><span class="sample-size">n = {count}</span></h6>'
            + ''.join(svg) + '</div>')


def figure(fid, books, samples, keys, styles):
    rows = trial_metrics(books, keys, samples)
    panels = ''.join(panel(phase, walking, points, styles)
                     for walking in (False, True) for phase, points in rows.items())
    return (f'<figure class="read-figure cl-trials" id="{fid}">'
            '<h5 class="sized"><span>偏好角、集中度與有效行走比例</span>'
            f'<span class="sample-size">N = {len(samples)} · n = {len(rows["on"])}</span></h5>'
            + legend(samples, styles)
            + '<div class="read-panels" style="--cols: 2;">' + panels + '</div>'
            + '<div class="cl-tip" role="tooltip" hidden></div></figure>')


CSS = """<style>
.cl-trials .cl-key,.cl-tests,.cl-sizes,.cl-key span,.cl-tests button {
  display:flex;align-items:center;gap:.25rem
}
.cl-trials .cl-key {flex-wrap:wrap;justify-content:space-between;gap:.55rem;margin:.5rem 0 1rem;
  color:var(--muted);font-size:.85rem;font-variant-numeric:tabular-nums}
.cl-tests,.cl-sizes {flex-wrap:wrap;gap:.35rem}
.cl-tests button,.cl-tests span {font:inherit;font-weight:600;border-radius:5px;line-height:1.45;
  padding:.19rem .4rem;color:var(--ink);background:none;border:1px solid transparent}
.cl-tests button {cursor:pointer}
.cl-tests button:hover,.cl-tests button:focus-visible {background:var(--tint);border-color:var(--rule)}
.cl-tests button[aria-pressed=true] {background:#e6f1ee;color:#195c51;border-color:#afc9c2}
.cl-sizes span:first-child {border-right:1px solid var(--rule);margin-right:.4rem;padding-right:.7rem}
.cl-key svg {flex:none;display:block;width:18px;height:18px;margin:0}
.cl-trials .read-panel>svg {max-width:100%;max-height:none;font-size:13px;overflow:visible}
.cl-trials .read-panel>svg text {font-family:inherit;fill:var(--muted)}
.cl-trials .cl-point {cursor:crosshair;outline:none}
.cl-trials .cl-ring {fill:transparent;stroke:none}
.cl-trials .cl-point>g>* {stroke:white;stroke-width:.8;vector-effect:non-scaling-stroke;fill-opacity:.8}
.cl-trials .cl-point.cl-active .cl-ring {stroke:#193f37;stroke-width:1.6;fill:white}
.cl-trials .cl-point.cl-active>g>* {fill-opacity:1}
.cl-trials.cl-tracking .cl-point:not(.cl-active) {opacity:.27}
.cl-trials .cl-point.cl-away {display:none}
.cl-trials .cl-tip {position:fixed;pointer-events:none;z-index:5000;color:#fafffe;background:#163831;
  font-size:13px;line-height:1.65;font-weight:400;letter-spacing:normal;border-radius:6px;
  padding:9px 13px;box-shadow:0 4px 14px #112f292b;white-space:pre-line;max-width:calc(100vw - 24px)}
.cl-trials .cl-tip[hidden] {display:none}
@media(max-width:740px){.cl-trials .read-panels {grid-template-columns:minmax(0,1fr)}}
@media(max-width:480px){.cl-trials .read-panel>svg text {font-size:15px}}
@media print{.cl-trials .cl-tip {display:none}}
</style>"""

JS = """<script>
(() => {
  for (const fig of document.querySelectorAll('.cl-trials')) {
    const buttons = [...fig.querySelectorAll('button[data-pick]')];
    const panels = [...fig.querySelectorAll('.read-panel')];
    const points = [...fig.querySelectorAll('.cl-point')];
    const tip = fig.querySelector('.cl-tip');
    const heading = fig.querySelector('h5 .sample-size, .lc-n');
    const allCount = heading.textContent;
    let current = null;
    const clear = () => {
      if (!current) return;
      current = null;
      tip.hidden = true;
      fig.classList.remove('cl-tracking');
      for (const p of fig.querySelectorAll('.cl-active')) p.classList.remove('cl-active');
    };
    function highlight(point) {
      if (point===current) return;
      current = point;
      const {sample,trial} = point.dataset;
      for (const p of points) {
        p.classList.toggle('cl-active',p.dataset.sample===sample && p.dataset.trial===trial);
      }
      fig.classList.add('cl-tracking');
      tip.textContent = point.getAttribute('aria-label');
      tip.hidden = false;
      const rect = point.getBoundingClientRect();
      const left = rect.right + 8 + tip.offsetWidth < innerWidth
        ? rect.right + 8 : rect.left - 8 - tip.offsetWidth;
      const top = Math.min(rect.top,innerHeight-tip.offsetHeight-8);
      tip.style.left = Math.max(8,left)+'px';
      tip.style.top = Math.max(8,top)+'px';
    }
    // Pick the nearest centre even where several markers overlap.
    for (const svg of fig.querySelectorAll('.read-panel > svg')) {
      const marks = [...svg.querySelectorAll('.cl-point')];
      function nearest(event) {
        const pos = new DOMPoint(event.clientX,event.clientY).matrixTransform(svg.getScreenCTM().inverse());
        let best = 11, match;
        for (const p of marks) {
          if (p.classList.contains('cl-away')) continue;
          const m = p.transform.baseVal.getItem(0).matrix;
          const d = Math.hypot(pos.x-m.e,pos.y-m.f);
          if (d < best) {best=d; match=p}
        }
        match ? highlight(match) : clear();
      }
      svg.addEventListener('pointermove',nearest);
      svg.addEventListener('pointerdown',nearest);
      svg.addEventListener('pointerleave',clear);
    }
    for (const p of points) {
      p.addEventListener('focus',e=>{if (e.target.matches(':focus-visible')) highlight(p)});
      p.addEventListener('blur',clear);
    }
    fig.addEventListener('keydown', e => {if(e.key==='Escape') clear()});
    window.addEventListener('scroll',()=>{if(!tip.hidden) clear()}, {passive:true});
    for (const button of buttons) button.addEventListener('click', () => {
      clear();
      const key = button.getAttribute('aria-pressed')==='true' ? '' : button.dataset.pick;
      for (const b of buttons) b.setAttribute('aria-pressed',String(b.dataset.pick===key));
      for (const p of points) p.classList.toggle('cl-away',!!key && p.dataset.sample!==key);
      for (const panel of panels) {
        const n = panel.querySelectorAll('.cl-point:not(.cl-away)').length;
        panel.querySelector('.sample-size').textContent = 'n = '+n;
      }
      const part = fig.closest('[data-period]');
      if (part) for(const item of part.querySelectorAll('[data-scope]')) {
        item.toggleAttribute('hidden',item.dataset.scope!==key);
      }
      if (part) for(const cell of part.querySelectorAll('[data-rowkey]')) {
        cell.classList.toggle('lc-selected',cell.dataset.rowkey===key);
      }
      heading.textContent = key ? 'N = 1 · '+panels[0].querySelector('.sample-size').textContent : allCount;
    });
  }
})();
</script>"""


def apply(page, books, members, keys, comparisons=None):
    """Insert the same four panels into the population and daily closed-loop sections."""
    def mark(html):
        return '<!--cl-trials-->' + html + '<!--/cl-trials-->'
    import light_compare
    if comparisons is None:
        comparisons = light_compare.measure(members)
    page = re.sub(r'<!--cl-trials-->.*?<!--/cl-trials-->', '', page, flags=re.S)
    daily = re.findall(r'id="daily-light-([A-Z]\d+)"', page)
    styles = styles_for(list(members) + daily)
    sections = [('population-light', '', members)]
    sections.extend(('daily-light-' + key, '-' + key, [key]) for key in daily)
    for section, suffix, samples in sections:
        start = page.index(f'id="{section}"')
        end = page.index('<!--endreadplate-->', start)
        anchor = page.index('每個 trial 有自己的偏好方向嗎？', start, end)
        pos = page.rindex('<figure ', start, anchor)
        block = figure('light-trial-scatter' + suffix, books, samples, keys, styles)
        if not suffix:
            block += light_compare.render(comparisons, styles, legend)
        page = page[:pos] + mark(block) + page[pos:]
    return page.replace('</head>', mark(CSS + light_compare.CSS) + '</head>', 1).replace('</body>', mark(JS + light_compare.JS) + '</body>', 1)
