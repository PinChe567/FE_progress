"""Build the three-chapter weekly report from the saved fly-level and trial-level results."""
import json
import os
from html import escape
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile

from assay_diagrams import definitions, stimulus_guide
from initial_figures import compile_plates
from plate_data import light_peak_rows, oi_heatmap_flies, oi_colormap, oi_scale

REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / 'data'
ASSAYS = {
    'grid': ('Light grid','移動光柵','果蠅是否順著光柵轉向？','36° 週期，左右各六種速率。五秒靜止與五秒移動交替，每隻三個 trial。'),
    'light': ('Light bar','單亮條','每次 trial 是否選擇並維持一個方向？熄燈後還維持多久？','18° 亮條，固定起始角 0°。每次閉迴路呈現 60 秒，再全暗 20 秒。'),
    'dark': ('Dark bar','固定起始單暗條','暗條從正前方開始時，前方停留是否超過起點能解釋的程度？','18° 暗條，固定從正前方開始。前方停留與保留同一起始角的打亂對照配對。'),
    'random': ('Dark bar · random start','隨機起始單暗條','起點改變後，果蠅是否仍把暗條帶回正前方？','18° 暗條，每個 trial 在 ±90° 內抽一次起始角，再維持閉迴路 60 秒。'),
}
SELECTION_RULE = {
    'grid': '五秒移動期的實測平均順向轉速 > 0°/s',
    'light': '亮條末 20 秒的行走 R₁ 高於熄燈首 20 秒',
    'dark': '前方 ±30° 的實測佔時高於同起點打亂值',
    'random': '前方 ±30° 的實測佔時高於同起點打亂值',
}


def read(name):
    return json.loads((DATA / name).read_text(encoding='utf8'))


def assay_tabs(chapter):
    links = []
    for i,(key,(title,*_)) in enumerate(ASSAYS.items()):
        current = 'true' if i == 0 else 'false'
        links.append(f'<a role="tab" href="#{chapter}-{key}" id="tab-{chapter}-{key}" aria-controls="{chapter}-{key}" aria-selected="{current}" tabindex="{0 if i==0 else -1}" data-assay-tab="{key}">{title}</a>')
    return '<nav class="assay-tabs" role="tablist" aria-label="切換實驗">' + ''.join(links) + '</nav>'


def paper(audit):
    from matplotlib.colors import to_hex
    behavior = read('fig1_behavior.json')
    motor = read('fig1_motor.json')['summary']['primary']
    all_grid = [r for r in audit['flies'] if r['condition']=='grid']
    light=light_peak_rows(DATA,[r for r in audit['flies'] if r['condition']=='light'])
    evaluable=[f for f in light if f['n_cv']]
    rows = oi_heatmap_flies(all_grid)
    cmap = oi_colormap()
    norm,ticks=oi_scale(rows)
    oi_values=[]
    tiles = ['<span></span><span>Trial 1</span><span>Trial 2</span><span>Trial 3</span>']
    for row in rows:
        tiles.append(f'<b>{row["sample"]}</b>')
        for t in row['trials']:
            value = t['oi']
            if value is None or not isfinite(value):
                tiles.append('<span class="oi-cell" style="background:#d9dee0" aria-label="無資料">—</span>')
                continue
            oi_values.append(value)
            color = cmap(norm(value))
            ink = '#ffffff' if sum(v*w for v,w in zip(color,(.299,.587,.114))) < .52 else '#252e2a'
            tiles.append(f'<span class="oi-cell" data-value="{value:.9f}" style="background:{to_hex(color)};color:{ink}">{value:+.2f}</span>')
    n=len(all_grid); ng=len(rows)
    if len(ticks)>1:
        ramp='linear-gradient(90deg in srgb,#245797,#fff6db,#ad301e)'
        tick_html=''.join(f'<span>{v:.3f}</span>' for v in ticks)
        reading='藍＝本圖較低 OI　紅＝本圖較高 OI。OI 大於零表示順向。'
        mode='signed' if ticks[0]<0<ticks[-1] else 'linear'
    else:
        ramp=to_hex(cmap(norm(ticks[0]))) if ticks else '#d9dee0'
        tick_html=f'<span>{ticks[0]:.3f}</span>' if ticks else '<span>無可估格值</span>'
        reading='全圖使用單一格值。' if ticks else '灰色表示無資料。'
        mode='constant' if ticks else 'empty'
    limits=f'data-min="{ticks[0]}" data-max="{ticks[-1]}"' if ticks else ''
    return f'''<figure class="read-figure paper-whole">
<h5>球上行走與視覺導引</h5><img src="figures/paper/figure1.svg" width="1830" height="2020" loading="lazy" alt="圖 1。a–b 裝置與刺激流程，c 步態與雙向轉動，d 光柵，e 亮條，f–g 暗條，h 歷史正立與倒立。">
<figcaption><p class="read-result"><b>結論</b>{motor["any_bidirectional_by_excursion_deg"]["10"]}/{motor["n_flies"]} 隻曾在同一暗窗向兩側各轉至少 10°。光柵移動時，實測平均轉速有 {audit["groups"]["grid"]["positive"]}/{n} 隻順著光柵方向。亮條行走 R₁ 有 {audit["groups"]["light"]["positive"]}/{len(light)} 隻在 ON 較高。用後半窗檢查果蠅是否仍朝前半窗選出的峰位，有 {sum(f["on"]>f["off"] for f in evaluable)}/{len(evaluable)} 隻在 ON 較高（{sum(f["n_cv"] for f in evaluable)} 個可配對 trial）。完整亮條組的行走 R₁ 平均差為 {audit["groups"]["light"]["mean"]:+.3f}，以果蠅為單位的四項比較校正後 p = {audit["groups"]["light"]["holm4"]:.3f}。</p>
<p class="read-method"><b>做法</b>c–g 使用本批 {behavior["counts"]["all"]["n_flies"]} 隻、{behavior["counts"]["all"]["n_trials"]} 個 trial。各刺激分別分析。h 使用 10 月的正立、倒立紀錄。</p></figcaption></figure>
<figure class="read-figure paper-oi" id="figure-1d-oi"><h5>圖 1d 局部 · 各 trial 的視動指數</h5>
<div class="oi-inner"><div class="oi-grid" aria-label="{ng} 隻果蠅各三個 trial 的視動指數">{''.join(tiles)}</div>
<div class="heat-key" aria-label="視動指數 OI 色階" {limits} data-scale="{mode}" data-units="OI"><strong class="heat-key-name">視動指數 OI（無單位）</strong><div class="heat-ramp" style="background:{ramp}"></div><div class="heat-ticks">{tick_html}</div><div class="heat-key-notes">{reading}</div></div></div>
<figcaption><p class="read-result"><b>結論</b>圖中 {ng} 隻共有 {sum(v>0 for v in oi_values)}/{len(oi_values)} 個可估 trial 的 OI 為正。</p>
<p class="read-method"><b>做法</b>每格為同一個 trial 的順向淨轉角除以總絕對轉角。右側熱圖略去 B07，呈現 {ng} 隻。圖 1d 左、中兩張曲線使用全部 {n} 隻。</p></figcaption></figure>
<footer class="report-files"><a href="figures/paper/figure1.svg">Figure 1 原尺寸 SVG</a><a href="figures/paper/figure1.pdf">Figure 1 PDF</a><a href="HANDOFF.md">分析交接、文獻與逐隻檢定</a></footer>'''


def build():
    cohort=read('combined.json')
    audit=read('literature_audit.json')
    flies=cohort['flies']
    evidence={f['sample']:f for f in audit['flies']}
    audit['flies']=[{**f,**evidence[f['sample']]} for f in flies]
    from audit_views import studies
    audit['references']={p['id']:[p['authors']+' ('+str(p['year'])+')',p['url']] for p in studies()}
    audit['fitCategories']={s:[t['category'] for t in trials] for s,trials in read('landmark_fits.json').items()}
    audit['tests']=cohort['tests']
    today=[f for f in flies if f['date']>='2026-12-02']
    responders=[f for f in audit['flies'] if f['effect'] is not None and f['effect']>0]
    latest=max(f['date'] for f in flies)[5:].replace('-','/')
    jobs={}
    for kind in ASSAYS:
        for f in today:
            if f['condition']==kind: jobs['daily-'+kind+'-'+f['sample']]=[kind,[f['sample']],True]
        selected=[f['sample'] for f in responders if f['condition']==kind]
        if selected:
            jobs['population-'+kind]=[kind,selected,False]
    plates=compile_plates(REPORT,audit,jobs)
    sections=[]
    for chapter,heading,date,group in [('daily','逐 test 分析','12/02',today),('population','跨果蠅總整理','11/30',responders)]:
        daily=chapter=='daily';nt=sum(f['n_trials'] for f in group)
        description=(f'{len(group)} 筆紀錄 · {nt} 個 trial。點選日期與 test 即可展開該隻結果。' if daily else
                     f'符合預期方向的 {len(group)} 隻 · {nt} 個 trial。以下各圖皆使用入選個體，先算每隻，再對果蠅等權平均。')
        parts=[f'<section id="{chapter}" class="chapter" aria-labelledby="{chapter}-heading"><header class="chapter-head"><p class="period">{date} — {latest}</p><h2 id="{chapter}-heading">{heading}</h2><p>{description}</p></header>',assay_tabs(chapter)]
        for key,(title,name,question,design) in ASSAYS.items():
            samples=sorted((f for f in group if f['condition']==key),key=lambda f:(-int(f['date'].replace('-','')),f['test']))
            hidden=' hidden' if key!='grid' else ''
            if daily:
                intro=question
            else:
                trials=sum(f['n_trials'] for f in samples)
                intro=f'入選 {len(samples)} 隻 · {trials} 個 trial。納入條件為{SELECTION_RULE[key]}。'
            parts.append(f'<div role="tabpanel" id="{chapter}-{key}" aria-labelledby="tab-{chapter}-{key}" data-assay-pane="{key}"{hidden}><header class="assay-head"><h3>{name}</h3><p>{intro}</p></header>')
            if daily:
                reading={
                    'grid':'先看光柵的移動方向，再看同一時段果蠅往哪一側轉。',
                    'light':'看每次 trial 朝哪個角度停留最久，再看後半段是否仍朝那個方向。',
                    'dark':'方位 0° 代表暗條位於正前方。兩個扇形標出計算前方停留的範圍。',
                    'random':'每次的起始角可不同，判讀時要把末段方位與該次自己的起點配對。',
                }[key]
                guide=stimulus_guide(key).replace('class="stimulus-guide"','class="read-figure stimulus-guide"')
                guide=guide.replace('實驗示意">','實驗示意"><h5>刺激外觀與時間軸</h5><div class="stimulus-panels">')
                parts.append(guide.replace('</figure>',f'</div><figcaption><p class="read-result"><b>圖意</b>{reading}</p><p class="read-method"><b>做法</b>{design}</p></figcaption></figure>'))
                for f in samples:
                    id_=f'daily-{key}-{f["sample"]}'
                    operator=' · '+escape(f['operator']) if f.get('operator') else ''
                    parts.append(f'<details class="test" id="{id_}"><summary class="test-head"><h4><span>{f["date"][5:].replace("-","/")} · test {escape(f["test"])}</span><span class="test-meta">{f["sample"]} · {f["n_trials"]} 個 trial{operator} · 行走比例中位數 {f["median_walking_pct"]:.1f}%</span></h4></summary>{plates[id_]}</details>')
            elif samples:
                parts.append(plates['population-'+key])
            else:
                parts.append('<p>本條件尚無符合納入標準的個體。</p>')
            parts.append('</div>')
        parts.append('</section>');sections.append(''.join(parts))
    return f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>2026.12.09｜果蠅浮球行為進度報告</title><link rel="stylesheet" href="assets/flow.css"><script defer src="assets/flow.js"></script>
<noscript><style>[data-assay-pane][hidden]{{display:block!important}}.assay-tabs{{display:none}}</style></noscript></head><body>
{definitions()}<main><header class="mast"><p class="edition">2026.12.09</p><h1>果蠅浮球行為進度報告</h1><nav class="contents" aria-label="三個章節"><a href="#daily">逐 test 分析</a><a href="#population">跨果蠅總整理</a><a href="#paper-figure1">Paper Figure 1</a></nav></header>
{''.join(sections)}
<section id="paper-figure1" class="chapter"><header class="chapter-head"><h2>Paper Figure 1</h2></header>{paper(audit)}</section>
</main></body></html>'''


def main():
    markup=build()
    with NamedTemporaryFile(dir=REPORT,suffix='.tmp',delete=False) as target:
        pending=Path(target.name)
    try:
        pending.write_text(markup,encoding='utf8')
        os.replace(pending,REPORT/'index.html')
        from audit_views import refresh_handoff
        refresh_handoff(REPORT,read('fig1_behavior.json'),read('fig1_motor.json')['summary']['primary'])
    finally:
        pending.unlink(missing_ok=True)


if __name__=='__main__':
    main()
