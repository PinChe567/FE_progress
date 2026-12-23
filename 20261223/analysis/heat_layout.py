"""Group adjacent report matrices without reserializing their SVGs or changing their scales."""
import re

# These are the two static markup templates produced by the pinned renderer.
PANEL = re.compile(
    r'<div class="(?P<kind>read-panel heat-panel|oi-inner)">'
    r'(?P<plot>.*?)<div class="heat-key" (?P<attrs>[^>]+)>'
    r'<strong class="heat-key-name">(?P<name>.*?)</strong>'
    r'(?P<ramp><div class="heat-ramp".*?</div><div class="heat-ticks.*?</div>)'
    r'(?P<notes><div class="heat-key-notes">.*?</div>)</div></div>', re.S)
OBSERVED = re.compile(r' data-observed-(?:min|max)="[^"]+"')


def scale_key(panel):
    # The renderer pools Pearson and Spearman correlations. The observed ranges
    # belong to each matrix, while min/max, knots and transfer function belong to the key.
    attrs = OBSERVED.sub('', panel['attrs'])
    attrs = re.sub(r'data-units="[rρ]"', 'data-units="r / ρ"', attrs)
    return panel['kind'], attrs, panel['ramp'], panel['notes']


def unit_label(name):
    if 'R₁' in name:
        return 'R₁'
    if 'OI' in name:
        return 'OI'
    unit = re.search(r'\(([^)]+)\)$', name)
    return unit[1] if unit else name.removeprefix('相關係數 ').removeprefix('Pearson ')


def group_markup(group, number):
    kind, attrs, ramp, notes = scale_key(group[0])
    oi = kind == 'oi-inner'
    count = len(group)
    cols = 3 if count == 3 else min(count, 2)
    rows = (count + cols - 1) // cols
    name = group[0]['name']
    if 'data-units="r / ρ"' in attrs:
        name = '相關係數 r / ρ'
    ref = f'heat-scale-{number}'
    plots = []
    for panel in group:
        plot = panel['plot'].replace('下方標示色階。', '右側標示色階。')
        target = 'class="oi-grid"' if oi else 'class="matrix-plot"'
        plot = plot.replace(target, f'{target} aria-describedby="{ref}"', 1)
        if not oi:
            observed = ''.join(OBSERVED.findall(panel['attrs']))
            plot = f'<div class="{kind}"{observed}>{plot}</div>'
        plots.append(plot)
    # The stops remain in ascending order. CSS places the first tick at the bottom.
    ramp = ramp.replace('linear-gradient(90deg', 'linear-gradient(0deg')
    css_class = 'oi-inner heat-set' if oi else 'heat-set' + (' shared' if count > 1 else '')
    return (
        f'<div class="{css_class}" data-panels="{count}" '
        f'style="--nc:{cols};--nr:{rows};--total:{count}">'
        + ''.join(plots)
        + '<div class="heat-rail"><div class="heat-range">'
        + f'<div class="heat-key" id="{ref}" {attrs}>'
        + f'<span class="heat-unit">{unit_label(name)}</span>{ramp}</div></div></div>'
        + f'<div class="heat-meta"><strong class="heat-key-name">{name}</strong>{notes}</div></div>')


def vertical_keys(page):
    if 'id="vertical-heat-keys"' in page:
        return page
    head, body = page.split('</head>', 1)
    # Remove the horizontal layout inherited from the older stylesheet.
    head = re.sub(r'(?m)^(?:\.heat-(?:key\{|ramp\{|ticks)|\.paper-oi \.heat-ramp\{|'
                  r'@container .*?\.heat-ticks).*?\n', '', head)
    head = head.replace('.paper-oi .heat-key{width:100%;max-width:100%}', '')
    groups = []
    for panel in PANEL.finditer(body):
        if not groups or groups[-1][-1].end() != panel.start() or scale_key(groups[-1][-1]) != scale_key(panel):
            groups.append([])
        groups[-1].append(panel)
    if sum(map(len, groups)) != body.count('class="heat-key"'):
        raise ValueError('Unrecognized heatmap markup')
    parts = [head, CSS, '</head>']
    end = 0
    for n, group in enumerate(groups, 1):
        parts.extend((body[end:group[0].start()], group_markup(group, n)))
        end = group[-1].end()
    parts.append(body[end:])
    return ''.join(parts)


CSS = """<style id="vertical-heat-keys">
.heat-set{
  --gap:12px;--rail:84px;container-type:inline-size;display:grid;min-width:0;
  grid-template-columns:repeat(var(--nc),minmax(0,1fr)) var(--rail);
  grid-template-rows:repeat(var(--nr),auto auto) auto;column-gap:var(--gap);
  max-width:calc(var(--nc) * (485px + var(--gap)) + var(--rail));
}
.heat-set.shared{grid-column:1/-1}
.heat-set .heat-panel{display:grid;grid-template-rows:subgrid;grid-row:span 2;padding:0}
.heat-set .heat-panel h6{padding-top:.6rem;align-self:end}
.read-panels:has(>.read-panel) .heat-panel h6{padding-top:0}
.heat-set .matrix-plot{align-self:start}
.heat-rail{
  grid-column:-2;grid-row:2/-2;position:relative;
  /* In the 346-unit SVG, the top and bottom margins are 20 and 41 units. */
  --u:calc(((100cqw - var(--rail)) / var(--nc) - var(--gap)) / 346);
}
.heat-range{position:absolute;inset:calc(20 * var(--u)) 0 calc(41 * var(--u))}
.heat-key{
  display:flex;height:100%;max-height:clamp(180px,48vh,350px);min-height:60px;
  position:sticky;top:25vh;color:#223b33;font-size:.8rem;line-height:1;
}
.heat-unit{position:absolute;bottom:calc(100% + .65rem);font-weight:650;white-space:nowrap}
.heat-ramp{width:12px;height:100%;flex:none;box-shadow:inset 0 0 0 1px #223b3340}
.heat-ticks{display:flex;flex-direction:column-reverse;justify-content:space-between}
.heat-ticks>span{height:0;display:flex;align-items:center;white-space:nowrap}
.heat-ticks>span::before{content:"";width:4px;margin-right:5px;border-top:1px solid #53665f}
.heat-ticks>span:nth-child(2):nth-last-child(2),.heat-ticks>span:nth-child(3):nth-last-child(3){font-weight:650}
.heat-meta{
  grid-column:1/-1;grid-row:-2/-1;display:flex;gap:.15rem 1rem;align-items:baseline;
  justify-content:center;flex-wrap:wrap;margin:.35rem 0 .5rem;
}
.heat-meta .heat-key-notes{justify-content:center}
.paper-oi .oi-inner.heat-set{
  grid-template-columns:minmax(0,1fr) 65px;grid-template-rows:auto auto;
  gap:.45rem .9rem;max-width:580px;
}
.oi-inner .heat-rail{grid-row:1}
.oi-inner .heat-range{inset:calc(1.65 * .85rem + 2px) 0 0}
.oi-inner .heat-unit{bottom:calc(100% + .5rem)}
@media (min-width:761px){
  .heat-set.shared+.heat-set[data-panels="1"]:last-child{
    grid-column:1/-1;width:calc((100% + var(--rail)) / 2);justify-self:start;
  }
}
@media screen and (max-width:960px){
  .heat-set[data-panels="3"],.heat-set:has(.matrix-plot[viewBox="0 0 346 113"]){
    --nc:1!important;--nr:var(--total)!important;width:100%;justify-self:center;
  }
}
@media screen and (max-width:760px){
  .read-panels:has(.heat-set){grid-template-columns:minmax(0,1fr)}
  .heat-set{--nc:1!important;--nr:var(--total)!important;--gap:6px;--rail:76px;width:100%;justify-self:center}
  .heat-key{font-size:.72rem}
  .heat-ramp{width:10px}
  .heat-meta{gap:.16rem .7rem;text-align:center}
}
@media screen and (max-width:440px){
  .paper-oi .oi-inner.heat-set{grid-template-columns:minmax(0,1fr) 54px;column-gap:.48rem}
  .oi-inner .oi-grid{font-size:.77rem;grid-template-columns:2.25em repeat(3,minmax(0,1fr))}
  .oi-inner .heat-range{inset:calc(1.65 * .77rem + 2px) 0 0}
}
@media print{
  .heat-key{position:relative;top:auto;max-height:none}
  .heat-set{break-inside:avoid}
}
</style>"""
