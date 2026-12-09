"""Section 1: the current week's formal recordings, inspected one test at a time."""
import csv
from html import escape
from pathlib import Path
from assay_diagrams import stimulus_guide
from audit_views import audit, one_fly


DATA = Path(__file__).resolve().parents[1] / 'data'
ASSAYS = (
    ('grid', 'Light grid', '每個 trial 先看 15 秒靜止光柵，再做 24 組靜止 5 秒、移動 5 秒。順向轉速可檢查這隻果蠅是否跟著光柵轉。'),
    ('light', 'Light bar', '亮條從正前方開始。比較亮條最後 20 秒與關燈後最初 20 秒，觀察同一隻果蠅的航向集中度。'),
    ('dark', 'Dark bar', '暗條從正前方開始。將實測的前方停留與保留相同起點的打亂對照配對，比較偏向前方的程度。'),
    ('random', 'Dark bar · random initial start', '每個 trial 開始時在 ±90° 內抽取一次暗條起始角。比較同起點打亂與實測前方停留，並觀察末段方位。'),
)


def read_rows(name):
    with (DATA / name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def number(value, places=1):
    return '—' if value in (None, '') else f'{float(value):.{places}f}'.replace('-', '−')


def grid_record(record, trials, phases, table):
    same, total = record['same_direction_segments'], record['n_segments']
    delta = float(record['aligned_delta_deg_s'])
    lead = (f'光柵移動時，{same}/{total} 段的平均轉向與光柵同向。'
            f'扣除每段起動前最後 1 秒的基線並對齊刺激方向後，平均反應為 {delta:+.2f} °/s。')
    static = phases[record['sample'], 'pre_static']
    motion = phases[record['sample'], 'motion']
    activity = (f'每段 5 秒的靜止期與移動期，行走時間分別占 {number(static["walk_pct"])}% 與 '
                f'{number(motion["walk_pct"])}%，平均絕對轉速為 {number(static["abs_deg_s"])} 與 '
                f'{number(motion["abs_deg_s"])} °/s。')
    def coefficients(row):
        return [f'{number(row["raw_"+key],3)} ／ {number(row["delta_"+key],3)}'
                for key in ('pearson_r', 'spearman_rho', 'r2')]
    entries = [[r['trial'], number(r['walking_pct'])+'%', f'{r["same_direction"]}/{r["n_epochs"]}',
                f'{r["baseline_adjusted_same_direction"]}/{r["n_epochs"]}', *coefficients(r)]
               for r in trials if r['sample'] == record['sample']]
    entries.append(['全場', '—', f'{same}/{total}',
                    f'{record["baseline_adjusted_same_direction_segments"]}/{total}', *coefficients(record)])
    return (f'<p class="result-lead">{lead}</p><p>{activity}</p>'
            '<details class="methods"><summary>逐 trial 的跟隨比例與相關係數</summary>'
            + table(['Trial','行走比例','原始同向段','扣基線同向段','Pearson r','Spearman ρ','R²'], entries)
            + '<p class="report-note">相關係數與 R² 每格為原始轉速／扣靜止基線轉速。每個 trial 用該次 24 個移動段，全場用全部移動段計算。</p></details>')


def bar_record(r, table):
    if r['condition'] == 'light':
        on, off = r['paired_walking_R1_on'], r['paired_walking_R1_off']
        lead = (f'有效行走的 R₁ 由亮條末 20 秒的 {number(on,3)} 變為關燈後前 20 秒的 {number(off,3)}，'
                f'共 {r["walking_pair_n"]}/{r["n_trials"]} 個 trial 的兩窗均可配對。')
    else:
        diff = float(r['front_pct']) - float(r['shuffle_front_pct'])
        lead = (f'暗條在前方 ±30° 的時間占 {number(r["front_pct"])}%，同起點打亂平均為 {number(r["shuffle_front_pct"])}%，'
                f'差 {diff:+.1f} 個百分點（單尾 p = {number(r["front_p"],3)}，當日 BH 校正 p = {number(r["front_p_BH"],3)}）。')
    body = [
        ['60 秒 ON · 逐 trial 算，再平均', number(r['mean_trial_R1'],3),number(r['mean_trial_walking_R1'],3),
         f'{r["n_R1"]} ／ {r["n_walking_R1"]}'],
        ['60 秒 ON · 合併各 trial 的時間', number(r['pooled_R1'],3),number(r['pooled_walking_R1'],3),'—'],
        ['ON 末 20 秒 · 配對平均',number(r['paired_R1_on'],3),number(r['paired_walking_R1_on'],3),
         f'{r["walking_pair_n"]} ／ {r["walking_pair_n"]}'],
        ['OFF 首 20 秒 · 配對平均',number(r['paired_R1_off'],3),number(r['paired_walking_R1_off'],3),
         f'{r["walking_pair_n"]} ／ {r["walking_pair_n"]}'],
    ]
    return (f'<p class="result-lead">{lead}</p>'
            f'<p>刺激期間每個 trial 平均有效行走 {number(r["mean_walk_s"])} 秒。</p>'
            '<details class="methods"><summary>全時段與有效行走的 R₁</summary>'
            +table(['時窗與彙整方式','全時段 R₁','有效行走 R₁','可用 trial（全時段／行走）'],body)
            +'<p class="report-note">逐 trial 的行走 R₁ 要求走滿 5 秒。此表的 ON／OFF 配對使用相同 trial，兩個窗各需追蹤滿 18 秒並走滿 3 秒。'
             'R₁ 越高，代表方位越集中；是否朝前請看偏好角與前方停留。</p></details>')


def daily_section(table):
    records = read_rows('grating_session.csv') + read_rows('bar_sessions.csv')
    records = [r for r in records if r['date'] >= '2026-12-02']
    trials = read_rows('grating_by_trial.csv')
    evidence = {f['sample']:f for f in audit()['flies']}
    phases = {(r['sample'],r['phase']): r for r in read_rows('grating_phases.csv') if r['trial']=='all'}
    tabs, panels = [], []
    for key, label, prompt in ASSAYS:
        subset = sorted((r for r in records if r['condition']==key), key=lambda r:(-int(r['date'].replace('-','')), r['test']))
        first_tab = key == 'grid'
        state = 'aria-selected="true"' if first_tab else 'aria-selected="false" tabindex="-1"'
        tabs.append(f'<a id="tab-daily-{key}" href="#daily-{key}" role="tab" aria-controls="daily-{key}" {state}>{label}</a>')
        options, summaries = [], []
        for i, r in enumerate(subset):
            sample = escape(r['sample'])
            date = escape(r['date'][5:].replace('-','/'))
            test = escape(r['test'])
            options.append(f'<option value="{sample}">{date} · test {test}（{sample}）</option>')
            operator = r.get('operator') or ''
            raw_id = r.get('raw_sample') or r['source_sample_id']
            metadata = [f'原始 Sample {escape(raw_id)}', f'{r["n_trials"]} 個 trial']
            if operator:
                metadata.append(f'操作者 {escape(operator)}')
            metadata.append(f'行走比例中位數 {number(r["median_walking_pct"])}%')
            if float(r['median_walking_pct']) < 30:
                metadata.append('低於 30% 活動門檻')
            summary = grid_record(r, trials, phases, table) if key == 'grid' else bar_record(r, table)
            primary = one_fly(evidence[r['sample']], table)
            hidden = ' hidden' if i else ''
            summaries.append(f'<div data-daily-summary="{sample}"{hidden}><p class="report-note">{" · ".join(metadata)}</p>'
                             f'<div class="assay-figures" data-plate="daily-{key}-{sample}"></div>{primary}{summary}</div>')
        hidden = '' if first_tab else ' hidden'
        panels.append(f'<div id="daily-{key}" role="tabpanel" aria-labelledby="tab-daily-{key}" class="daily-assay"{hidden}>'
                      f'<p>{prompt}</p><label class="daily-picker">實驗紀錄 <select data-daily-test="{key}">{"".join(options)}</select></label>'
                      + stimulus_guide(key) + ''.join(summaries) + '</div>')
    return ('<div class="assay-tabs" role="tablist" aria-label="逐 test 分析的刺激條件">' + ''.join(tabs) + '</div>'
            + ''.join(panels) + '<div id="daily-workbench"><div id="new-grid"></div><div id="new-bars" hidden></div>'
            '<section id="daily-speed"><h3>這隻果蠅的行走與轉向速度</h3><div id="new-speed"></div></section></div>')
