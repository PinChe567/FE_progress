"""Figure 1: historical upright and inverted, closed-loop double-bright-stripe tests.

One row per independently identified historical animal. The instrument settings,
including nominal width, take precedence over the free-text description. Outputs
are trial means within animal; they do not pool I1's 30 trials with other flies.
"""
import csv
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

import numpy as np


REPORT = Path(__file__).resolve().parents[1]
WORKSPACE = REPORT.parent
sys.path.insert(0, str(WORKSPACE / 'AI Outputs/code/core'))
import traj

RAW = WORKSPACE / 'data/one dimensional experiment'
SESSIONS = {
    'B1': ('20261005', 'one_d_test_01'), 'B2': ('20261005', 'one_d_test_02'),
    'B3': ('20261006', 'one_d_test_01'), 'B4': ('20261006', 'one_d_test_02'),
    'I1': ('20261006', 'inverse_one_d_test_01'), 'I2': ('20261007', 'inverse_one_d_test_00'),
}


def field(text, label):
    item = re.search(r'(?m)^' + re.escape(label) + r':\s*([^\r\n]+)', text)
    if not item:
        raise ValueError(f'Missing README field: {label}')
    return item[1].strip()


def summarize_trial(job):
    sample, trial, path, inverted, origin = job
    frames = traj.load(path)
    on = traj.state(frames, 1, inverted, origin)
    off = traj.state(frames, 2, inverted, origin)
    dark_start = float(frames.loc[frames.state == 2, 'time_s'].iloc[0])
    weight = on['dt']
    walking = weight * on['walk']
    valid_s = weight.sum()
    if valid_s < 54:
        raise ValueError(f'{path}: less than 90% of the planned ON window is tracked')
    # Distance to either real stripe, 180 degrees apart. The orthogonal virtual
    # axis lies at 90 degrees in this folded coordinate. This is bar bearing,
    # not the freely walking animal's direction of travel in Yen et al. (2019).
    distance = np.abs(traj.wrap(on['bar'], 180))
    real = distance < 30
    virtual = (90 - distance) < 30
    def sector_difference(w):
        return 100 * (w[real].sum() - w[virtual].sum()) / w.sum()

    walk_ok = walking.sum() >= 5
    # Heading unwrapping is reset after dropped frames, so no angular
    # displacement is attributed to steps crossing a tracking gap.
    net_yaw = np.diff(on['hs'])[np.diff(on['seg']) == 0].sum()
    row = dict(sample=sample, trial=trial, valid_s=valid_s, walking_s=walking.sum(),
               walking_pct=100 * walking.sum()/valid_s, mean_R2_all=traj.R(on['bar'], weight, 2),
               mean_R2_walking=traj.R(on['bar'], walking, 2) if walk_ok else None,
               axis_excess_all_pp=sector_difference(weight),
               axis_excess_walking_pp=sector_difference(walking) if walk_ok else None,
               net_yaw_deg_min=60 * net_yaw/valid_s)

    weights = [traj.clip_weights(q['t'], q['dt'], start, start + 20)
               for q, start in ((on, dark_start - 20), (off, dark_start))]
    tracked_pair = all(w.sum() >= 18 for w in weights)
    walking_weights = [w * q['walk'] for q, w in zip((on, off), weights)]
    walk_pair = tracked_pair and all(w.sum() >= 3 for w in walking_weights)
    for i, (phase, q) in enumerate((('on', on), ('off', off))):
        row[f'paired_R2_{phase}'] = traj.R(q['bar'], weights[i], 2) if tracked_pair else None
        row[f'paired_R2_{phase}_walking'] = traj.R(q['bar'], walking_weights[i], 2) if walk_pair else None
    return row


def main():
    jobs, metadata = [], {}
    for sample, (date, folder_name) in SESSIONS.items():
        folder = RAW / date / folder_name
        text = (folder / 'README.txt').read_text(encoding='utf-8-sig')
        assert field(text, 'INVERT_BAR') == 'False' and field(text, 'BAR_COUNT') == '2'
        assert field(text, 'Bar separation') == '180 deg'
        width = int(field(text, 'Nominal full bar width').split()[0])
        inverted = folder_name.startswith('inverse_')
        paths = sorted(folder.glob(f'{date}_trial_[0-9][0-9].csv'))
        n = int(field(text, 'Total trials'))
        assert [int(p.stem[-2:]) for p in paths] == list(range(1, n + 1))
        origin = traj.origin_deg(folder)
        jobs.extend((sample, i, p, inverted, origin) for i, p in enumerate(paths, 1))
        room_light_on = '開燈' in text
        metadata[sample] = dict(sample=sample, date=date, folder=folder_name,
                                raw_sample=field(text, 'Sample ID / number'),
                                posture='inverted' if inverted else 'upright', width_deg=width,
                                matched_27=int(width == 27), n_trials=n,
                                room_light_on_for_film=int(room_light_on),
                                age_days=int(field(text, 'Age').split()[0]),
                                starved_h=float(field(text, 'Starvation duration').split()[0]),
                                sex=field(text, 'Sex'), wings=field(text, 'Wing condition'),
                                room_temp_c=float(field(text, 'Room/local temperature').split()[0]),
                                origin_deg=origin)
    by_sample = defaultdict(list)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row in pool.map(summarize_trial, jobs):
            by_sample[row['sample']].append(row)

    results = []
    for sample, record in metadata.items():
        trials = by_sample[sample]
        for key in ('valid_s', 'walking_s', 'walking_pct', 'mean_R2_all', 'mean_R2_walking',
                    'axis_excess_all_pp', 'axis_excess_walking_pp', 'paired_R2_on', 'paired_R2_off',
                    'paired_R2_on_walking', 'paired_R2_off_walking'):
            values = [t[key] for t in trials if t[key] is not None]
            record[key] = round(mean(values), 7) if values else None
        record.update(median_walking_pct=round(median(t['walking_pct'] for t in trials), 7),
                      first10_walking_pct=round(mean(t['walking_pct'] for t in trials[:10]), 7),
                      n_walking_R2=sum(t['mean_R2_walking'] is not None for t in trials),
                      n_tracked_pairs=sum(t['paired_R2_on'] is not None for t in trials),
                      n_walking_pairs=sum(t['paired_R2_on_walking'] is not None for t in trials),
                      n_positive_net_yaw=sum(t['net_yaw_deg_min'] > 0 for t in trials),
                      n_large_net_yaw=sum(abs(t['net_yaw_deg_min']) > 360 for t in trials))
        # For I2 the room lights were switched on for filming. A dark LED
        # command cannot provide a darkness control under that condition.
        if record['room_light_on_for_film']:
            for key in ('paired_R2_on', 'paired_R2_off', 'paired_R2_on_walking', 'paired_R2_off_walking'):
                record[key] = None
            record.update(n_tracked_pairs=0, n_walking_pairs=0)
        results.append(record)
    with (REPORT / 'data/fig1_inverted.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)


if __name__ == '__main__':
    main()
