"""Assemble the four fly-level assay views of the weekly report."""
import json
from pathlib import Path
from assay_diagrams import stimulus_guide
from audit_views import audit, prob, fmt, primary, decision


DATA = Path(__file__).resolve().parents[1] / 'data'
ASSAYS = {
    'grid': ('Light grid', '果蠅是否順著移動的光柵轉向？', 'aligned_delta_deg_s',
             '每段移動 5 秒的有號轉速，減去移動前最後 1 秒的靜止基線，再對齊刺激方向。每隻先平均重複刺激，正值代表順著光柵轉。'),
    'light': ('Light bar', '亮條熄滅後，航向集中度如何改變？', 'paired_walking_delta',
              '同一 trial 配對亮條最後 20 秒與熄燈最初 20 秒，先算兩窗有效行走的 R₁，再在每隻內平均 ON − OFF。正值代表有亮條時航向較集中。'),
    'dark': ('Dark bar', '從正前方開始，果蠅是否持續把暗條維持在前方？', 'front_excess_pp',
             '每個 trial 的暗條都從 0° 開始。先算實測前方 ±30° 停留比例減去同起點打亂平均，再取每隻十次的平均。正值代表超過起始位置與自身轉動可解釋的前方停留。'),
    'random': ('Dark bar · random initial start', '改變起始角後，暗條仍比打亂對照更常出現在前方嗎？', 'front_excess_pp',
               '每個 trial 開始時在 ±90° 內抽取一次暗條位置。以同一次起點的打亂平均作為對照，再取每隻十次的平均前方停留差。正值代表實測前方停留較高。'),
}


def population_section(table):
    cohort = json.loads((DATA / 'combined.json').read_text(encoding='utf-8'))
    evidence = {f['sample']:f for f in audit()['flies']}
    flies = []
    for fly in cohort['flies']:
        if fly['sample'] != fly['independent_id']:
            raise ValueError('Aggregate repeated sessions within each fly before displaying the population.')
        record = {key: fly[key] for key in ('sample','condition','date','test','n_trials','activity_pass','median_walking_pct')}
        record['effect'] = fly[ASSAYS[fly['condition']][2]]
        record['supported'] = evidence[fly['sample']]['supported']
        record['holm'] = evidence[fly['sample']]['holm20']
        flies.append(record)
    if len({f['sample'] for f in flies}) != len(flies):
        raise ValueError('Duplicate flies in the population section')
    payload = json.dumps({'flies':flies, 'tests':cohort['tests']}, ensure_ascii=False,
                         separators=(',',':'), allow_nan=False).replace('<',r'\u003c')
    out = ['<div class="assay-tabs" role="tablist" aria-label="跨日分析的刺激種類">']
    for i,(key,(name,*_)) in enumerate(ASSAYS.items()):
        selected = 'true' if i == 0 else 'false'
        out.append(f'<a id="tab-population-{key}" href="#population-{key}" role="tab" '
                   f'aria-selected="{selected}" aria-controls="population-{key}" tabindex="{0 if i==0 else -1}">{name}</a>')
    out.append('</div>')
    for i,(key,(_,question,_,method)) in enumerate(ASSAYS.items()):
        hidden = '' if i == 0 else ' hidden'
        group = [f for f in flies if f['condition'] == key]
        selected = [f for f in group if f['effect'] is not None and f['effect'] > 0]
        g = audit()['groups'][key]
        number = 3 if key=='light' else 1
        unit = {'grid':' °/s','light':'','dark':' 個百分點','random':' 個百分點'}[key]
        full = (f'全體 {g["positive"]}/{g["n"]} 隻方向相符。平均效應 {fmt(g["mean"],number,True)}{unit}，'
                f'四組比較的 Holm p = {prob(g["holm4"])}。')
        interpretation = ('全體的順向轉向達顯著。' if g['holm4'] < .05 else
                          '本組尚無顯著的群體效應。')
        out.append(f'<div id="population-{key}" class="population-assay" data-assay="{key}" role="tabpanel" '
                   f'aria-labelledby="tab-population-{key}"{hidden}><h3>{question}</h3>'
                   f'{stimulus_guide(key)}<p class="cohort-verdict"><strong>{full}</strong> {interpretation}</p>'
                   f'<div class="pop-scope-mount"><p>預設顯示方向相符的 {len(selected)} 隻。每隻等權。</p></div>'
                   f'<div class="pop-primary"></div><div class="assay-figures" data-plate="population-{key}"></div>')
        out.append('<section class="legacy-group"><h4>本期原有的群體分析</h4><label>選擇圖組 <select class="legacy-picker" aria-label="原有群體圖組"></select></label><div class="legacy-mount"></div></section>')
        rows=[]
        for fly in group:
            f=evidence[fly['sample']]
            rows.append([f['sample'],f['date'][5:].replace('-','/')+' · '+f['test'],primary(f),
                         f'{f["consistent_trials"]}/{f["effective_trials"]}',prob(f['raw_p']),prob(f['holm20']),decision(f)])
        out.append('<details class="methods cohort-numbers"><summary>完整名單與檢定數值（含未入選）</summary>'
                   +table(['果蠅','日期 · test','主要效應','同向／可用 trial','單尾 p','個體 Holm p','判讀'],rows)
                   +f'<p>{method} 個體 Holm 涵蓋全部 {len(flies)} 隻，{g["strict"]}/{g["n"]} 隻通過。'
                    f'全部個體同向比例的二項精確 95% 區間為 {100*g["ci95"][0]:.1f}–{100*g["ci95"][1]:.1f}%。'
                    '群體檢定以每隻效應作一次正負翻轉，四種刺激共同校正。</p></details></div>')
    out.append(f'<script id="population-cohort" type="application/json">{payload}</script>')
    return ''.join(out)
