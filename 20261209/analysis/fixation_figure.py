"""Render dark-bar fixation across trials for the four-day cohort."""
from collections import defaultdict
from html import escape
from statistics import mean


def chart_html(payload, scope):
    scope_note = {
        'all': '兩圖納入這四天所有正式暗條 test，包含低活動個體。',
        'pass': '兩圖納入這四天各 trial 行走比例中位數達 30% 的正式暗條 test。'
    }[scope]
    sessions = {s['id']: s for s in payload['sessions']}
    groups = {g['condition']: g for g in payload['groups']
              if g['scope'] == scope and g['metric'] == 'front'}
    labels = {'fixed': '固定起始暗條', 'random_start': '隨機起始暗條'}
    plots = ''.join(_panel(condition, label, groups[condition], sessions)
                    for condition, label in labels.items() if condition in groups)
    title_id = f'fix-trends-title-{scope}'
    return (f'<figure id="fixation-trend-figure-{scope}" class="fix-trends" aria-labelledby="{title_id}">'
            f'<div class="fix-trends-heading"><h3 id="{title_id}">每個 trial 的暗條前方停留比例</h3>'
            '<div class="fix-trends-key"><span>單隻果蠅</span><span>個體等權平均</span></div></div>'
            f'<div class="fix-trends-panels">{plots}</div>'
            '<figcaption>每個點取該次 60 秒刺激中，暗條位於正前方 ±30° 的有效時間比例。'
            '圖頂分別列出 trial 1–3、4–7、8–10 的跨隻平均。'
            f'{scope_note}'
            '<a href="data/fixation_recent_trials.csv" download>下載四日逐 trial 資料</a>。</figcaption></figure>')


def _panel(condition, label, group, sessions):
    # Group membership comes from the same paired-fly analysis as the summary.
    traces = {}
    for effect in group['fly_effects']:
        by_trial = defaultdict(list)
        for session_id in effect['sessions']:
            for trial in sessions[session_id]['trials']:
                if trial['front'] is not None:
                    by_trial[trial['trial']].append(trial['front'])
        traces[effect['fly']] = {i: mean(values) for i, values in by_trial.items()}
    trial_ids = range(1, 11)
    observed = {i: [series[i] for series in traces.values() if i in series] for i in trial_ids}
    means = {i: mean(values) for i, values in observed.items() if values}
    plot_id = f'fix-trend-{condition}-{group["scope"]}'
    desc = '各試次的跨個體平均前方停留比例依序為' + '、'.join(
        f'{means[i]:.1f}%' if i in means else '無可用資料' for i in trial_ids) + '。'

    # Both panels use the same plot area, trial spacing and 0–100% scale.
    def x(i):
        return 42 + (i - 1) * 40

    def y(value):
        return 203 - value * 1.60

    def line(series):
        commands = []
        for i in trial_ids:
            if i in series:
                command = 'L' if i - 1 in series else 'M'
                commands.append(f'{command}{x(i):.1f},{y(series[i]):.2f}')
        return ' '.join(commands)

    parts = [f'<div class="fix-trends-panel"><h4>{label}<span>{group["n_flies"]} 隻</span></h4>',
             f'<svg viewBox="0 0 420 250" role="img" aria-labelledby="{plot_id}-title {plot_id}-desc">',
             f'<title id="{plot_id}-title">{label}各 trial 的前方停留比例</title>',
             f'<desc id="{plot_id}-desc">{desc}</desc>',
             '<text class="fix-trends-axis" x="4" y="15">前方停留（%）</text>']
    for tick in (0, 25, 50, 75, 100):
        parts.append(f'<path class="fix-trends-grid" d="M42 {y(tick)} H402"/>'
                     f'<text class="fix-trends-tick" x="33" y="{y(tick)+5}" text-anchor="end">{tick}</text>')
    for boundary in (3.5, 7.5):
        parts.append(f'<path class="fix-trends-divider" d="M{x(boundary):.1f} 39 V203"/>')
    for middle, name, stage in ((2, '前期', 'early'), (5.5, '中期', 'mid'), (9, '晚期', 'late')):
        value = group[stage]
        average = f' {value:.1f}%' if value is not None else ''
        parts.append(f'<text class="fix-trends-stage" x="{x(middle):.1f}" y="35" text-anchor="middle">{name}{average}</text>')
    for i in trial_ids:
        parts.append(f'<text class="fix-trends-tick" x="{x(i)}" y="222" text-anchor="middle">{i}</text>')
    parts.append('<text class="fix-trends-axis" x="222" y="244" text-anchor="middle">Trial</text>')
    for fly, series in traces.items():
        parts.append(f'<g class="fix-trends-fly" data-fly="{escape(fly)}"><title>{escape(fly)}</title>'
                     f'<path d="{line(series)}"/>')
        for i, value in series.items():
            parts.append(f'<circle cx="{x(i)}" cy="{y(value):.2f}" r="1.8"/>')
        parts.append('</g>')
    parts.append(f'<path class="fix-trends-mean-line" d="{line(means)}"/>')
    for i, value in means.items():
        parts.append(f'<circle class="fix-trends-mean-dot" cx="{x(i)}" cy="{y(value):.2f}" r="3.4">'
                     f'<title>Trial {i} · 平均 {value:.1f}%（{len(observed[i])} 隻）</title></circle>')
    parts.append('</svg></div>')
    return ''.join(parts)
