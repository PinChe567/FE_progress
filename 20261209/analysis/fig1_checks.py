"""Additional validation for Figure 1 using the recorded schedule and original fly identities."""
import argparse
import csv
import json
from collections import defaultdict
from statistics import mean

import numpy as np
import pandas as pd

from combine import DATA, PREVIOUS, REPORT, decode_csv, pinned_reader, prior_tables
from grid import acknowledged_speed, interval, load, omega, state, weighted


def display_and_turning(flies):
    results = []
    for fly in flies:
        if fly['condition'] != 'grid':
            continue
        day = fly['date'].replace('-', '')
        folder = REPORT.parent/'data'/'light grid'/day/('light_grid_optomotor_test_'+fly['test'])
        epochs = []
        for path in sorted(folder.glob(day+'_trial_[0-9][0-9].csv')):
            raw = load(path)
            schedule = pd.read_csv(path.with_name(path.stem+'_schedule.csv'))
            q = state(raw, 1, False, 0.0)
            t, dt, yaw = q['t'], q['dt'], omega(q)
            for seg in schedule.loc[schedule.kind.eq('motion')].itertuples(index=False):
                start = float(seg.t_start_trial_s)
                cmd = float(seg.direction * seg.speed_deg_s)
                frames = raw.loc[raw.state.eq(1) & raw.segment_idx.eq(seg.segment_idx)]
                if frames.empty or not np.allclose(frames.grating_velocity_deg_s, cmd):
                    raise ValueError(f'{path}: command differs from schedule')
                ack = acknowledged_speed(frames)
                def aligned(left, right):
                    return np.sign(cmd)*weighted(yaw, dt, interval(t,start+left,start+right))
                epochs.append((cmd, ack, aligned(0,.5), aligned(1,5)))
        if len(epochs)!=fly['n_trials']*24 or not np.isfinite(epochs).all():
            raise ValueError(f'Missing display or response windows for {fly["sample"]}')
        cmd, ack, early, late = np.array(epochs).T
        one_hz = np.isclose(np.abs(cmd),36)
        ratios = np.abs(ack/cmd)
        results.append(dict(sample=fly['sample'], n=len(epochs), direction_match=int(np.sum(cmd*ack>0)),
                            gain_min=float(ratios.min()), gain_median=float(np.median(ratios)),
                            gain_max=float(ratios.max()), early_deg_s=float(early.mean()),
                            late_deg_s=float(late.mean()), one_hz_n=int(one_hz.sum()),
                            one_hz_early=float(early[one_hz].mean()),one_hz_late=float(late[one_hz].mean())))
    return results


def angular_retention(flies, state_rows):
    results = []
    for fly in flies:
        if fly['condition'] != 'light':
            continue
        angles = defaultdict(dict)
        for row in state_rows:
            if (row['sample']==fly['sample'] and row['test']==fly['test'] and row['window']=='win'
                    and str(row.get('walking_pair_eligible','')).lower() in ('1','true','1.0')
                    and float(row['walking_R1'])>0):
                angles[int(row['trial'])][row['state']] = float(row['walking_bearing_deg'])
        pairs = [a for a in angles.values() if set(a)=={'on','off'}]
        if not pairs:
            continue
        on, off = np.array([(p['on'],p['off']) for p in pairs]).T
        distance = np.abs((off[None,:]-on[:,None]+180)%360-180)
        # Each OFF trial is equally likely for each ON trial over all permutations.
        results.append(dict(sample=fly['sample'],active=fly['activity_pass'], n=len(pairs),
                            measured_deg=float(np.diag(distance).mean()), perm_expected_deg=float(distance.mean())))
    return results


def matched_activity(flies, recent, former):
    by_sample = defaultdict(list)
    for row in recent:
        by_sample[row['sample']].append(100*float(row['walk_s'])/float(row['valid_s']))
    labels = {'light':'bright_fixed','dark':'dark_fixed','random':'dark_random'}
    results = []
    for condition, previous_label in labels.items():
        current = {f['sample']:mean(by_sample[f['sample']]) for f in flies if f['condition']==condition}
        old = {r['sample']:float(r['mean_walk_pct']) for r in former
               if r['condition']==previous_label and r['holder']=='old'}
        results.append(dict(condition=condition,recent=current,historical=old))
    return results


def main(refresh_date=None):
    flies = json.loads((DATA/'combined.json').read_text(encoding='utf8'))['flies']
    prior, _ = prior_tables(None)
    read = pinned_reader()
    with (DATA/'bar_states.csv').open(encoding='utf-8-sig',newline='') as f:
        states = prior['bar_states.csv']+list(csv.DictReader(f))
    with (DATA/'bar_trials.csv').open(encoding='utf-8-sig',newline='') as f:
        trials = decode_csv(read(PREVIOUS+'/trials.csv'))+list(csv.DictReader(f))
    controls = decode_csv(read(PREVIOUS+'/holder_matched_activity_inputs.csv'))
    destination = DATA/'fig1_checks.json'
    grid_flies = [f for f in flies if f['condition']=='grid']
    display = {}
    if refresh_date:
        if refresh_date not in {f['date'] for f in flies}:
            raise ValueError(f'No formal recordings on {refresh_date}')
        previous = {r['sample']: r for r in json.loads(destination.read_text(encoding='utf8'))['display']}
        for fly in grid_flies:
            if fly['date'] != refresh_date:
                cached = previous.get(fly['sample'], {})
                if cached.get('n') != 24 * fly['n_trials']:
                    raise ValueError(f"Missing cached display checks for {fly['sample']}; rebuild without --date")
                display[fly['sample']] = cached
    display.update((r['sample'], r) for r in display_and_turning([f for f in grid_flies if f['sample'] not in display]))
    result = dict(display=[display[f['sample']] for f in grid_flies],light_retention=angular_retention(flies,states),
                  matched_activity=matched_activity(flies,trials,controls))
    destination.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', help='Refresh YYYY-MM-DD and reuse other recordings’ display checks.')
    main(parser.parse_args().date)
